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

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from typing import List, TypedDict
from avacore.avabulletin import (
    AvaBulletin,
    DangerRating,
    AvalancheProblem,
    Region,
    ValidTime,
)
from avacore.avabulletins import Bulletins
from avacore.processor import JsonProcessor


# https://www.meteo.gov.ua/en/_attns-snigo.json (until 2026-11-01): UA-01..UA-05
ATTNS_AREAS = {
    1: "Western and central parts of Zakarpattia oblast",
    2: "Eastern part of Zakarpattia oblast",
    3: "Ivano-Frankivsk oblast",
    4: "Lviv oblast",
    5: "Chernivtsi oblast",
}
# https://www.meteo.gov.ua/en/_attns-snigolav.json (from 2026-11-01): UA-001..UA-008
# https://www.meteo.gov.ua/en/_attns-snigolav.js
ATTNS_REGIONS = {
    1: "Midlands of western and central parts of Zakarpattia oblast",
    2: "Highlands of western and central parts of Zakarpattia oblast",
    3: "Midlands of eastern part of Zakarpattia oblast",
    4: "Highlands of eastern part of Zakarpattia oblast",
    5: "Midlands of Ivano-Frankivsk oblast",
    6: "Highlands of Ivano-Frankivsk oblast",
    7: "Mountains of Chernivtsi region",
    8: "Mountains of Lviv region",
}
ATTNS_TYPES = {
    1: "Stable",  # new_snow https://www.meteo.gov.ua/_/img/5001.png
    2: "Snowstorm",  # wind_slab https://www.meteo.gov.ua/_/img/5001.png
    3: "Sleet, thaw",  # wet_snow https://www.meteo.gov.ua/_/img/5003.png
    4: "Old, settled",  # persistent_weak_layers https://www.meteo.gov.ua/_/img/5004.png
    5: "Ice-like snow",  # gliding_snow https://www.meteo.gov.ua/_/img/5005.png
}
avalancheProblemTypes = {
    1: "new_snow",
    2: "wind_slab",
    3: "wet_snow",
    4: "persistent_weak_layers",
    5: "gliding_snow",
}
ATTNS_CATS = [
    "Low danger",
    "Moderate danger",
    "Considerable danger",
    "High danger",
    "Very high danger",
]


class A(TypedDict):
    C: int  # ATTNS_CATS
    T: int  # ATTNS_TYPES
    P: str  # "17.01 09:34 &mdash; 23:59"
    D: None


class Obj(TypedDict):
    O: str  # noqa: E741
    U: str
    R: int  # ATTNS_AREAS (MAP=snigo) or ATTNS_REGIONS (MAP=snigolav)
    L: str
    A: List[A]


class Root(TypedDict):
    MAP: str  # "snigo" or "snigolav"
    UPD: str
    OBJ: List[List[Obj]]


class Processor(JsonProcessor):
    def parse_json(self, region_id, root: Root) -> Bulletins:
        """
        Builds the CAAML JSONs form the original JSON formats.
        """

        tzinfo = ZoneInfo("Europe/Kyiv")
        if root["MAP"] == "snigolav":
            region_format, region_names = "UA-%03d", ATTNS_REGIONS
        else:
            region_format, region_names = "UA-%02d", ATTNS_AREAS
        bulletins = Bulletins()
        # OBJ contains one list per day shown on the map (today and the following
        # days), so a warning spanning several days is listed several times
        seen = set()
        for obj in (j for i in root["OBJ"] for j in i):
            publicationTime = datetime.strptime(root["UPD"], "%d.%m.%Y, %H:%M")
            publicationTime = publicationTime.replace(tzinfo=tzinfo)
            for a in obj["A"]:
                key = (obj["R"], a["C"], a["T"], a["P"])
                if key in seen:
                    continue
                seen.add(key)
                [start, end] = a["P"].split(" &mdash; ")
                fmt = "%d.%m, %H:%M %Y" if "," in start else "%d.%m %H:%M %Y"
                year = publicationTime.year
                startTime = datetime.strptime(f"{start} {year}", fmt)
                startTime = startTime.replace(tzinfo=tzinfo)
                if len(end) < 8:
                    end = start.split()[0] + " " + end
                if startTime > publicationTime + timedelta(days=180):
                    # e.g. 31.12 published on 01.01
                    startTime = startTime.replace(year=year - 1)
                endTime = datetime.strptime(f"{end} {startTime.year}", fmt)
                endTime = endTime.replace(tzinfo=tzinfo)
                if endTime < startTime:
                    # e.g. 31.12 to 01.01
                    endTime = endTime.replace(year=endTime.year + 1)
                while startTime < endTime:
                    startTime2359 = startTime.replace(hour=23, minute=59, second=0)
                    bulletin = AvaBulletin(
                        publicationTime=publicationTime,
                        validTime=ValidTime(
                            startTime=startTime,
                            endTime=min(endTime, startTime2359),
                        ),
                        regions=[
                            Region(
                                regionID=region_format % obj["R"],
                                name=region_names[obj["R"]],
                            )
                        ],
                        dangerRatings=[DangerRating().set_mainValue_int(a["C"] + 1)],
                        avalancheProblems=[
                            AvalancheProblem(problemType=avalancheProblemTypes[a["T"]])
                        ],
                    )
                    bulletins.append(bulletin)
                    startTime = startTime2359 + timedelta(minutes=1)
        return bulletins
