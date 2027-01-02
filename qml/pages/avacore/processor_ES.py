"""
Copyright (C) 2022 Friedrich Mütschele and other contributors
This file is part of pyAvaCore.
pyAvaCore is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.
pyAvaCore is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
GNU General Public License for more details.
You should have received a copy of the GNU General Public License
along with pyAvaCore. If not, see <http://www.gnu.org/licenses/>.
"""

from datetime import date, datetime, time, timedelta
from io import BytesIO
import logging
import re
from typing import Dict, List, Optional
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import zipfile
from zoneinfo import ZoneInfo

from avacore import fpdf
from avacore.avabulletin import (
    AvaBulletin,
    AvalancheProblem,
    DangerRating,
    Elevation,
    Region,
    Tendency,
    Texts,
    ValidTime,
)
from avacore.avabulletins import Bulletins
from avacore.processor import Processor as AbstractProcessor

TZ = ZoneInfo("Europe/Madrid")

# The Aragonese Pyrenees are covered by ES-AR
es_regions = {
    "ES-NA": ("Pirineo_Nav", "Pirineo navarro"),
    "ES-PE": ("PN_Picos_Europa", "Picos de Europa"),
    "ES-CL": ("sierra_Cordel_PLabra", "Sierras del Cordel y Peña Labra"),
    "ES-GU": ("PN_Guadarrama", "Sierra de Guadarrama"),
}

MONTHS = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]

danger_levels = {
    "débil": 1,
    "limitado": 2,
    "notable": 3,
    "fuerte": 4,
    "muy fuerte": 5,
}

problem_types = {
    "nieve reciente": "new_snow",
    "placas de viento": "wind_slab",
    "capas débiles persistentes": "persistent_weak_layers",
    "nieve húmeda": "wet_snow",
    "deslizamientos basales": "gliding_snow",
    "sin problema evidente": "no_distinct_avalanche_problem",
}


class Processor(AbstractProcessor):
    """
    Processor for the PDF bulletins of AEMET

    Danger level, avalanche problem types and texts are available as text. Their
    elevation, aspects and size are only shown as images.
    """

    def process_bulletin(self, region_id: str) -> Bulletins:
        bulletins = Bulletins()
        raw_data = BytesIO()
        with zipfile.ZipFile(raw_data, "w") as archive:
            for region, (name, _) in es_regions.items():
                if not region.startswith(region_id):
                    continue
                url = self.url.format(micro_region=name)
                try:
                    pdf = self._fetch_pdf(url)
                except HTTPError as e:
                    if e.code != 404:
                        raise
                    logging.warning("Skipping %s: no bulletin (HTTP 404)", region)
                    continue
                archive.writestr(f"{region}.pdf", pdf)
                bulletin = self.parse_pdf(region, pdf)
                if bulletin:
                    bulletins.append(bulletin)
        self.raw_data = raw_data
        self.raw_data_format = "zip"
        return bulletins

    def _fetch_pdf(self, url: str) -> bytes:
        logging.info("Fetching %s", url)
        headers = {"User-Agent": "gitlab.com/albina-euregio/pyAvaCore"}
        with urlopen(Request(url, headers=headers)) as response:
            return response.read()

    def parse_pdf(self, region_id: str, pdf: bytes) -> Optional[AvaBulletin]:
        pages = fpdf.read_pages(pdf)
        sections = read_sections(pages[0])
        forecast = next((s for s in sections if s.title.startswith("Pronóstico")), None)
        if not forecast:
            # e.g. end-of-season notice ("se da por finalizada la campaña")
            logging.warning("Skipping %s: no forecast in bulletin", region_id)
            return None

        issued = parse_issue_date(pages[0])
        publication_time = datetime.combine(issued, time(), TZ)
        created = fpdf.read_creation_date(pdf)
        if created and created.startswith(issued.strftime("%Y%m%d")):
            publication_time = datetime.strptime(created, "%Y%m%d%H%M%S")
            publication_time = publication_time.replace(tzinfo=TZ)
        levels = forecast.danger_levels()
        if not levels:
            raise ValueError(f"No danger level found for {region_id}")

        texts = read_texts(pages)
        bulletin = AvaBulletin(
            bulletinID=f"{region_id}_{publication_time.isoformat()}",
            publicationTime=publication_time,
            validTime=valid_time(forecast.date(issued)),
            regions=[Region(region_id, es_regions[region_id][1])],
            dangerRatings=parse_danger_ratings(levels, forecast.distribution()),
            avalancheProblems=forecast.avalanche_problems(),
            snowpackStructure=Texts(comment=find_text(texts, "Estado del manto")),
            avalancheActivity=Texts(comment=find_text(texts, "Evolución del manto")),
            weatherForecast=Texts(comment=find_text(texts, "Predicción meteo")),
            tendency=[],
        )
        for section in sections:
            if section.title.startswith("Avance") and section.danger_levels():
                bulletin.tendency.append(section.tendency(issued, max(levels)))
        for title, text in texts.items():
            if title.startswith("Avance"):
                valid = valid_time(parse_day(title, issued))
                bulletin.tendency.append(Tendency(comment=text, validTime=valid))
            elif title.startswith("Evolución para los siguientes"):
                bulletin.tendency.append(Tendency(comment=text))
        return bulletin


class Section:
    """A table of the first page containing the forecast for one day"""

    def __init__(self, title: str):
        self.title = title
        self.texts: List[fpdf.Text] = []
        self.images: List[fpdf.Image] = []

    def date(self, issued: date) -> date:
        return parse_day(self.title, issued)

    def danger_levels(self) -> List[int]:
        names = [text.text.strip("()").lower() for text in self.texts]
        return [danger_levels[name] for name in names if name in danger_levels]

    def problem_titles(self) -> List[fpdf.Text]:
        return [t for t in self.texts if t.text.lower() in problem_types]

    def distribution(self) -> Optional[fpdf.Image]:
        """The colored mountain"""
        mountains = [i for i in self.images if is_mountain(i)]
        return next((i for i in mountains if not is_gray(i)), None)

    def avalanche_problems(self) -> List[AvalancheProblem]:
        problems = []
        for title in self.problem_titles():
            problem = AvalancheProblem(problemType=problem_types[title.text.lower()])
            for image in self.images:
                # the images of each problem are located below its title
                if not title.y - 65 < image.y < title.y or not image.rows:
                    continue
                if is_mountain(image) and is_gray(image):
                    problem.elevation = parse_problem_elevation(image)
                elif (image.width, image.height) == (200, 200):
                    problem.aspects = parse_aspects(image)
                elif (image.width, image.height) == (186, 120):
                    problem.avalancheSize = parse_avalanche_size(image)
            problems.append(problem)
        return problems

    def tendency(self, issued: date, current_level: int) -> Tendency:
        level = max(self.danger_levels())
        return Tendency(
            highlights=", ".join(
                [next(k.capitalize() for k, v in danger_levels.items() if v == level)]
                + [title.text for title in self.problem_titles()]
            ),
            tendencyType="increasing"
            if level > current_level
            else "decreasing"
            if level < current_level
            else "steady",
            validTime=valid_time(self.date(issued)),
        )


def read_sections(page: fpdf.Page) -> List[Section]:
    titles = [
        t
        for t in page.texts
        if t.bold and re.match(r"(Pronóstico|Avance) para .*\d+$", t.text)
    ]
    sections = []
    for i, title in enumerate(titles):
        bottom = titles[i + 1].y if i + 1 < len(titles) else 0
        section = Section(title.text)
        section.texts = [t for t in page.texts if bottom < t.y < title.y]
        section.images = [t for t in page.images if bottom < t.y < title.y]
        sections.append(section)
    return sections


def read_texts(pages: List[fpdf.Page]) -> Dict[str, str]:
    """Reads the texts below each heading"""
    result: Dict[str, str] = {}
    title = ""
    for page in pages:
        last_y = None
        for text in page.texts:
            # skip header, footer and tables
            if text.size != 12 or text.x > 46 or not text.text:
                continue
            if text.bold:
                # the sections with tables do not contain any text
                title = text.text
                last_y = None
                continue
            if not title:
                continue
            if title not in result:
                result[title] = text.text
            elif last_y is not None and last_y - text.y > 20:
                result[title] += "\n\n" + text.text
            else:
                result[title] += " " + text.text
            last_y = text.y
    return result


def find_text(texts: Dict[str, str], title: str) -> Optional[str]:
    return next((v for k, v in texts.items() if k.startswith(title)), None)


def parse_issue_date(page: fpdf.Page) -> date:
    for text in page.texts:
        match = re.search(r"(\d+) de (\w+) de (\d{4})$", text.text)
        if match:
            month = MONTHS.index(match.group(2).lower()) + 1
            return date(int(match.group(3)), month, int(match.group(1)))
    raise ValueError("No date found in bulletin")


def parse_day(title: str, issued: date) -> date:
    """Parses titles such as "Pronóstico para el viernes, día 1" """
    day = int(re.search(r"(\d+)$", title).group(1))
    days = [issued + timedelta(days=i) for i in range(8)]
    return next(d for d in days if d.day == day)


def valid_time(day: date) -> ValidTime:
    start = datetime.combine(day, time(), TZ)
    return ValidTime(startTime=start, endTime=start + timedelta(days=1, seconds=-1))


def is_mountain(image: fpdf.Image) -> bool:
    return bool(image.rows) and (image.width, image.height) == (150, 115)


def is_gray(image: fpdf.Image) -> bool:
    """Whether the mountain shows an avalanche problem instead of danger levels"""
    return len(set(image.pixel(34, 92))) == 1


def has_elevation(image: fpdf.Image) -> bool:
    """Whether the mountain is split by a horizontal line"""
    return all(max(image.pixel(x, 60)) < 0x40 for x in (112, 116, 120))


def parse_danger_ratings(
    levels: List[int], image: Optional[fpdf.Image]
) -> List[DangerRating]:
    """
    The danger level may be split by elevation (horizontally) or time (vertically)
    """
    fallback = [DangerRating().set_mainValue_int(max(levels))]
    if len(set(levels)) == 1:
        return fallback
    if not image:
        logging.warning("No distribution of danger levels %s found", levels)
        return fallback
    # left/right, above/below
    colors = [image.pixel(x, y) for x, y in ((34, 53), (78, 53), (14, 92), (100, 92))]
    # green, yellow, orange, red
    ordered = sorted(set(colors), key=lambda c: c[0] - c[1])
    elevation = parse_elevation(image, 95, 41) if has_elevation(image) else None
    if len(ordered) != len(set(levels)) or (has_elevation(image) and not elevation):
        logging.warning("Unknown distribution of danger levels %s", levels)
        return fallback
    ratings = [sorted(set(levels))[ordered.index(color)] for color in colors]
    by_time = ratings[0] != ratings[1] or ratings[2] != ratings[3]
    by_elevation = ratings[0] != ratings[2] or ratings[1] != ratings[3]
    if by_elevation and not elevation:
        logging.warning("Unknown distribution of danger levels %s", levels)
        return fallback
    return [
        DangerRating(
            elevation=bound if by_elevation else Elevation(),
            validTimePeriod=period,
        ).set_mainValue_int(ratings[2 * row + column])
        for column, period in enumerate(
            ["earlier", "later"] if by_time else ["all_day"]
        )
        for row, bound in enumerate(
            [Elevation(lowerBound=elevation), Elevation(upperBound=elevation)]
            if by_elevation
            else [Elevation()]
        )
    ]


def parse_problem_elevation(image: fpdf.Image) -> Optional[Elevation]:
    """The affected part of the mountain is black"""
    above = max(image.pixel(34, 53)) < 0x40
    below = max(image.pixel(14, 92)) < 0x40
    if above == below:
        return None
    elevation = parse_elevation(image, 86, 35)
    if not elevation:
        return None
    return Elevation(lowerBound=elevation) if above else Elevation(upperBound=elevation)


def parse_aspects(image: fpdf.Image) -> List[str]:
    """The affected aspects are black"""
    points = {
        "N": (100, 60),
        "NE": (135, 65),
        "E": (140, 107),
        "SE": (135, 135),
        "S": (100, 140),
        "SW": (65, 135),
        "W": (60, 107),
        "NW": (65, 65),
    }
    return [a for a, (x, y) in points.items() if max(image.pixel(x, y)) < 0x40]


def parse_avalanche_size(image: fpdf.Image) -> Optional[int]:
    """Counts the blue bars"""
    bars = [image.pixel(x, 110) for x in (16, 54, 92, 130, 170)]
    return sum(blue > red + 0x40 for red, _, blue in bars) or None


def parse_elevation(image: fpdf.Image, left: int, top: int) -> Optional[str]:
    """Reads the elevation consisting of four digits at the given position"""
    text = ""
    for x in range(left, left + 4 * DIGIT_WIDTH, DIGIT_WIDTH):
        cell = [
            (255 - max(image.pixel(x + i, top + j))) * 10 // 256
            for j in range(DIGIT_HEIGHT)
            for i in range(DIGIT_WIDTH)
        ]
        errors = sorted(
            (sum(abs(a - int(b)) for a, b in zip(cell, glyph)), digit)
            for digit, glyph in DIGITS.items()
        )
        # Reject unknown or ambiguous digits, since no elevation is better than a wrong one
        if errors[0][0] > 250 or errors[1][0] - errors[0][0] < 30:
            logging.warning("Failed to read elevation after %r", text)
            return None
        text += errors[0][1]
    if not 500 <= int(text) <= 3500:
        logging.warning("Ignoring implausible elevation %s", text)
        return None
    return text


DIGIT_WIDTH = 10
DIGIT_HEIGHT = 14
# Darkness (0 to 9) of each pixel. 0, 1, 2, 8 are taken from bulletins, the others are
# rendered using the font Carlito Bold 19.5px, which is similar to the one used by AEMET
DIGITS = {
    "0": (
        "0057862000"
        "1999999300"
        "6993289900"
        "9940039920"
        "9920019942"
        "9910009953"
        "9910009954"
        "9910009954"
        "9920009943"
        "9930029922"
        "9970069900"
        "5999999400"
        "0599994000"
        "0001100000"
    ),
    "1": (
        "0005750000"
        "0289970000"
        "4999970000"
        "5717970000"
        "0007970000"
        "0007970000"
        "0007970000"
        "0007970000"
        "0007970000"
        "0007970003"
        "0007970003"
        "4999999910"
        "4999999910"
        "0000000000"
    ),
    "2": (
        "0368861000"
        "7999999200"
        "8855999600"
        "2000399800"
        "0000299700"
        "0000599400"
        "0001998000"
        "0008991000"
        "0089920000"
        "0799300000"
        "6994000000"
        "9999999920"
        "9999999920"
        "0000000000"
    ),
    "3": (
        "0158985000"
        "0899999700"
        "5981039920"
        "4620009920"
        "0000049900"
        "0005998100"
        "0005999500"
        "0000049920"
        "0000008950"
        "7810008950"
        "8970049920"
        "2999999500"
        "0279983000"
        "0000000000"
    ),
    "4": (
        "0000299300"
        "0000999300"
        "0007999300"
        "0049879300"
        "0299179300"
        "0894079300"
        "6970079300"
        "9900079300"
        "9999999980"
        "8888899960"
        "0000079300"
        "0000079300"
        "0000079300"
        "0000000000"
    ),
    "5": (
        "0799999600"
        "0999998300"
        "1980000000"
        "2960000000"
        "4988861000"
        "6999999200"
        "0210289700"
        "0000039900"
        "0000029900"
        "0000049900"
        "6610189500"
        "9999998000"
        "1699850000"
        "0000000000"
    ),
    "6": (
        "0005994000"
        "0029970000"
        "0089800000"
        "0599200000"
        "1998774000"
        "7999999700"
        "9982169930"
        "9920009960"
        "9900008960"
        "9910009950"
        "8971069910"
        "2999999400"
        "0279972000"
        "0000000000"
    ),
    "7": (
        "9999999960"
        "8999999950"
        "0000029910"
        "0000079700"
        "0000299200"
        "0000697000"
        "0001993000"
        "0006980000"
        "0019930000"
        "0069800000"
        "0199400000"
        "0599000000"
        "0994000000"
        "0000000000"
    ),
    "8": (
        "0268874000"
        "3999999600"
        "8971069900"
        "9940039910"
        "8980069802"
        "3999799103"
        "0399994004"
        "2998899504"
        "9960069923"
        "9910009942"
        "9930029940"
        "9997799900"
        "2899997100"
        "0001100000"
    ),
    "9": (
        "0058984000"
        "0899999700"
        "5991029930"
        "8950006960"
        "8950006960"
        "7982039950"
        "1999999920"
        "0168789800"
        "0000399200"
        "0001995000"
        "0008980000"
        "0079910000"
        "0599300000"
        "0000000000"
    ),
}
