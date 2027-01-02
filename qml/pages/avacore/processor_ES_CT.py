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

from datetime import date, datetime, timedelta
from urllib.error import HTTPError
from urllib.request import urlopen
from zoneinfo import ZoneInfo
import logging
import math
import re
from typing import Dict, List, Optional, Tuple

from avacore.avabulletin import (
    AvaBulletin,
    DangerRating,
    AvalancheProblem,
    Elevation,
    Region,
    Tendency,
    Texts,
)
from avacore.avabulletins import Bulletins
from avacore.processor import JsonProcessor
from avacore.png import png


code_dir = {
    "1": "ES-CT-L-04",
    "2": "ES-CT-RF",
    "3": "ES-CT-PA",
    "4": "ES-CT-PP",
    "5": "ES-CT-VN",
    "6": "ES-CT-PR",
    "7": "ES-CT-TF",
}


TEXT_KEYS = [
    "perill_text",
    "text_estat_mantell",
    "text_distribucio",
    "text_tendencia",
]

DISTRIBUTION_URL = "https://bpa.icgc.cat/butlletigenerator/assets/Distribucio_{date}_Zona_{zone}_Situacio_{situation}.png"

# Distribution diagram: 8 aspect sectors (N at top, clockwise) and 3 elevation rings,
# from the centre outwards: above 2400 m, 2100-2400 m, 1600-2100 m.
ASPECTS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
RINGS = [
    # (inner radius, outer radius, lowerBound, upperBound) in pixels of a 130x130 image
    (0, 16, "2400", None),
    (16, 32, "2100", "2400"),
    (32, 48, "1600", "2100"),
]


def parse_distribution(data: bytes) -> Tuple[List[str], Optional[Elevation]]:
    """
    Reads aspects and elevation of an avalanche problem from an ICGC distribution PNG.
    """
    width, height, rows, _ = png.Reader(bytes=data).asRGBA8()
    scale = width / 130
    cx, cy = width / 2, height / 2
    counts: Dict[Tuple[int, int], List[int]] = {}
    for y, row in enumerate(rows):
        for x in range(width):
            r, g, b, a = row[4 * x : 4 * x + 4]
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            distance = math.hypot(dx, dy) / scale
            ring = next(
                (
                    i
                    for i, (inner, outer, *_) in enumerate(RINGS)
                    if inner + 1.5 < distance < outer - 1.5
                ),
                None,
            )
            if ring is None:
                continue
            angle = (math.degrees(math.atan2(dx, -dy)) + 360 + 22.5) % 360
            if not 4 < angle % 45 < 41:
                continue  # skip sector boundary lines
            cell = counts.setdefault((int(angle // 45), ring), [0, 0])
            cell[1] += 1
            if a > 200 and r > 180 and g < 80 and b < 80:
                cell[0] += 1
    cells = {key for key, (red, total) in counts.items() if red / total > 0.5}
    aspects = [a for i, a in enumerate(ASPECTS) if any(s == i for s, _ in cells)]
    rings = sorted({ring for _, ring in cells})
    if not rings:
        return aspects, None
    elevation = Elevation(lowerBound=RINGS[rings[-1]][2])
    if rings[0] > 0:
        elevation.upperBound = RINGS[rings[0]][3]
    return aspects, elevation


_LEVEL = re.compile(
    r"\b(?:molt fort|feble|moderat|marcat|fort|d[eé]bil|limitado|notable|fuerte|muy fuerte)"
    r"\s*\(([1-5])\)",
    re.IGNORECASE,
)
_ABOVE = re.compile(
    r"(?:per (?:sobre|damunt)|a partir|por encima)\s*(?:de |dels? |els |del )?(\d[\d.]*)\s*m",
    re.IGNORECASE,
)
_BELOW = re.compile(
    r"(?:per sota|por debajo)\s*(?:de |dels? |del )?(\d[\d.]*)\s*m", re.IGNORECASE
)
_ABOVE_TREELINE = re.compile(
    r"(?:per (?:sobre|damunt)|por encima) del? (?:l[ií]mit|nivell|l[ií]mite|nivel) del? bos",
    re.IGNORECASE,
)
_BELOW_TREELINE = re.compile(
    r"(?:per sota|por debajo) del? (?:l[ií]mit|nivell|l[ií]mite|nivel) del? bos",
    re.IGNORECASE,
)
_REST = re.compile(
    r"^\W*(?:per sota|per (?:sobre|damunt)|a la resta|por debajo|por encima|en el resto)\W*$",
    re.IGNORECASE,
)


def _explicit_elevation(text: str) -> Optional[Elevation]:
    if m := _ABOVE.search(text):
        return Elevation(lowerBound=m.group(1).replace(".", ""))
    if m := _BELOW.search(text):
        return Elevation(upperBound=m.group(1).replace(".", ""))
    if _ABOVE_TREELINE.search(text):
        return Elevation(lowerBound="treeline")
    if _BELOW_TREELINE.search(text):
        return Elevation(upperBound="treeline")
    return None


def parse_danger_elevations(text: Optional[str]) -> Dict[int, Elevation]:
    """
    Reads an elevation split of two danger levels from the ICGC danger text, e.g.
    "MARCAT (3) per damunt de 2.200 m. MODERAT (2) per sota." -> {3: >2200, 2: <2200}.
    Other splits (time of day, following day, sub-region) are not recognized.
    """
    matches = list(_LEVEL.finditer(text or ""))
    if len(matches) != 2:
        return {}
    levels = [int(m.group(1)) for m in matches]
    if levels[0] == levels[1]:
        return {}
    segments = [
        text[m.end() : n.start() if n else len(text)]
        for m, n in zip(matches, matches[1:] + [None])
    ]
    elevations = [_explicit_elevation(segment) for segment in segments]
    for i, j in [(0, 1), (1, 0)]:
        if elevations[i] and not elevations[j] and _REST.match(segments[j]):
            bound = elevations[i].lowerBound or elevations[i].upperBound
            if elevations[i].lowerBound:
                elevations[j] = Elevation(upperBound=bound)
            else:
                elevations[j] = Elevation(lowerBound=bound)
    if not all(elevations):
        return {}
    return dict(zip(levels, elevations))


class Processor(JsonProcessor):
    def __init__(self):
        super().__init__()
        self.danger_texts: Dict[str, str] = {}
        self.distributions: Dict[Tuple[str, str, str], bytes] = {}

    def process_bulletin(self, region_id) -> Bulletins:
        headers = {"Content-Type": "application/json; charset=utf-8"}
        icgc_reports = self._fetch_json(self.url, headers)
        raw_data = self.raw_data

        # danger texts are only available in Catalan and Spanish
        url_ca = re.sub(r";\d+$", ";1", self.url)
        reports_ca = icgc_reports
        if url_ca != self.url:
            reports_ca = self._fetch_json(url_ca, headers)
            self.raw_data = raw_data
        self.danger_texts = {r["id_zona"]: r["perill_text"] for r in reports_ca}

        # all texts are missing in English, use Catalan instead
        by_zone = {r["id_zona"]: r for r in reports_ca}
        for icgc_report in icgc_reports:
            report_ca = by_zone.get(icgc_report["id_zona"], {})
            for key in TEXT_KEYS:
                icgc_report[key] = icgc_report[key] or report_ca.get(key)

        self.distributions = {}
        for icgc_report in icgc_reports:
            for problem in icgc_report["problems"]:
                if problem["id_tipus_situacio"] == "6":
                    continue
                key = (
                    icgc_report["databutlleti"],
                    icgc_report["id_zona"],
                    problem["id_tipus_situacio"],
                )
                url = DISTRIBUTION_URL.format(
                    date=key[0], zone=key[1], situation=key[2]
                )
                try:
                    logging.info("Fetching %s", url)
                    with urlopen(url) as response:
                        self.distributions[key] = response.read()
                except HTTPError as e:
                    logging.warning("Failed to fetch %s: %s", url, e)

        reports = self.parse_json(region_id, icgc_reports)
        return reports

    def parse_json(self, region_id, data) -> Bulletins:
        """
        Builds the CAAML JSONs form the ICGC JSON formats.
        """
        reports = Bulletins()
        report = AvaBulletin()

        for icgc_report in data:
            region_id = code_dir[icgc_report["id_zona"]]

            report = AvaBulletin()
            tzinfo = ZoneInfo("Europe/Madrid")

            report.publicationTime = datetime.fromisoformat(
                icgc_report["databutlleti"]
            ).replace(tzinfo=tzinfo)
            report.bulletinID = region_id + "_" + str(report.publicationTime)
            report.regions.append(Region(region_id))
            report.validTime.startTime = datetime.combine(
                date.fromisoformat(icgc_report["databutlleti"]) + timedelta(days=1),
                datetime.min.time(),
            ).replace(tzinfo=tzinfo)
            report.validTime.endTime = datetime.combine(
                date.fromisoformat(icgc_report["datavalidesabutlleti"]),
                datetime.max.time(),
            ).replace(tzinfo=tzinfo)

            report.avalancheActivity = Texts(
                highlights=icgc_report["perill_text"],
                comment=icgc_report["text_estat_mantell"],
            )
            report.snowpackStructure = Texts(comment=icgc_report["text_distribucio"])
            report.tendency = [Tendency(comment=icgc_report["text_tendencia"])]

            # The secondary danger level applies to an elevation band, time of day,
            # the following day, or a sub-region, as described in perill_text.
            # Only elevation splits are recognized; otherwise the maximum applies.
            levels = [icgc_report["grau_perill_primari"]]
            if icgc_report["grau_perill_secundari"] is not None:
                levels.append(icgc_report["grau_perill_secundari"])
            elevations = parse_danger_elevations(
                self.danger_texts.get(icgc_report["id_zona"])
                or icgc_report["perill_text"]
            )
            for level in levels:
                danger_rating = DangerRating()
                danger_rating.set_mainValue_int(int(level))
                if len(levels) == 2 and int(level) in elevations:
                    danger_rating.elevation = elevations[int(level)]
                report.dangerRatings.append(danger_rating)

            for problem in icgc_report["problems"]:
                problem_type = ""
                if problem["id_tipus_situacio"] == "1":
                    problem_type = "new snow"
                elif problem["id_tipus_situacio"] == "2":
                    problem_type = "drifting snow"
                elif problem["id_tipus_situacio"] == "3":
                    problem_type = "old snow"
                elif problem["id_tipus_situacio"] == "4":
                    problem_type = "wet snow"
                elif problem["id_tipus_situacio"] == "5":
                    problem_type = "gliding snow"
                elif problem["id_tipus_situacio"] == "6":
                    problem_type = "favourable situation"

                distribution = self.distributions.get(
                    (
                        icgc_report["databutlleti"],
                        icgc_report["id_zona"],
                        problem["id_tipus_situacio"],
                    )
                )
                mida = problem.get("mida")

                problem = AvalancheProblem()
                problem.add_problemType(problem_type)
                if mida and mida.isdigit() and 1 <= int(mida) <= 5:
                    problem.avalancheSize = int(mida)
                if distribution:
                    problem.aspects, problem.elevation = parse_distribution(
                        distribution
                    )
                report.avalancheProblems.append(problem)

            reports.append(report)

        return reports
