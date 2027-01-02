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

from datetime import datetime, timedelta, timezone
import json
import logging
from typing import Any, Dict, List

from avacore.avabulletin import (
    AvaBulletin,
    AvalancheProblem,
    DangerRating,
    Elevation,
    Region,
    Texts,
    ValidTime,
)
from avacore.avabulletins import Bulletins
from avacore.processor import JsonProcessor


class Processor(JsonProcessor):
    """
    Processor for the JSON API of https://www.vedur.is/snjoflod/en/

    The API provides one forecast per region covering several days.
    """

    def process_bulletin(self, region_id: str) -> Bulletins:
        forecasts = []
        for region in is_regions:
            if not region.startswith(region_id):
                continue
            url = self.url.format(micro_region=region.removeprefix("IS-"))
            # HTTP 204 if there is no forecast (e.g. off-season)
            data = self._fetch_url(url, {})
            forecast = json.loads(data) if data.strip() else None
            if not forecast:
                logging.warning("Skipping region %s: no forecast available", region)
                continue
            forecasts.append(forecast)
        self.raw_data = json.dumps(forecasts, ensure_ascii=False, indent=2)
        self.raw_data_format = "json"
        return self.parse_json(region_id, forecasts)

    def parse_json(self, region_id: str, data: List[Dict[str, Any]]) -> Bulletins:
        """
        Builds one bulletin per region and day, since the danger level may change daily
        """
        bulletins = Bulletins()
        for forecast in data:
            publication_time = parse_time(forecast["createdAt"]).replace(microsecond=0)
            valid_from = parse_time(forecast["validFrom"])
            valid_to = parse_time(forecast["validTo"])
            for day, danger in sorted(forecast["dangers"].items()):
                start_time = parse_time(day)
                # includes the past days, and the day of validTo
                if not valid_from <= start_time <= valid_to:
                    continue
                if danger not in danger_ratings:
                    logging.warning(
                        "Skipping region IS-%s on %s: %s",
                        forecast["regionId"],
                        start_time.date(),
                        danger,
                    )
                    continue
                region = "IS-" + forecast["regionId"]
                bulletins.append(
                    AvaBulletin(
                        bulletinID=f"{region}-{start_time.date()}",
                        publicationTime=publication_time,
                        validTime=ValidTime(
                            startTime=start_time,
                            endTime=start_time + timedelta(days=1, seconds=-1),
                        ),
                        regions=[Region(region, forecast["regionName"])],
                        dangerRatings=[DangerRating(danger_ratings[danger])],
                        avalancheProblems=[
                            parse_problem(p) for p in forecast["problems"] or []
                        ],
                        avalancheActivity=Texts(
                            highlights=forecast["keypoints"],
                            comment=forecast["recentAvalanches"],
                        ),
                        snowpackStructure=Texts(comment=forecast["snowpack"]),
                        weatherForecast=Texts(comment=forecast["weatherForecast"]),
                    )
                )
        return bulletins


def parse_time(time: str) -> datetime:
    # Iceland uses UTC all year
    return datetime.fromisoformat(time[:19]).replace(tzinfo=timezone.utc)


def parse_problem(data: Dict[str, Any]) -> AvalancheProblem:
    problem = AvalancheProblem(
        problemType=problem_types.get(data["type"]),
        avalancheSize=data["size"] or None,
        comment=data["description"] or None,
    )
    if data["aspectFrom"] and data["aspectTo"]:
        problem.add_aspects(data["aspectFrom"], data["aspectTo"])
    if data["height"] == "Above":
        problem.elevation = Elevation(lowerBound=str(data["heightMeters"]))
    elif data["height"] == "Below":
        problem.elevation = Elevation(upperBound=str(data["heightMeters"]))
    return problem


is_regions = ["IS-SV", "IS-VN", "IS-TN", "IS-EY", "IS-AF"]

danger_ratings = {
    "Stable": "low",
    "StableToModerate": "moderate",
    "ModerateToPoor": "considerable",
    "Poor": "high",
    "Unstable": "very_high",
}

problem_types = {
    "NewSnow": "new_snow",
    "WindDrift": "wind_slab",
    "WeakLayer": "persistent_weak_layers",
    "WetSnow": "wet_snow",
    "GlidingSnow": "gliding_snow",
}
