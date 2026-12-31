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
import json
import logging
import re
from urllib.error import HTTPError
from zoneinfo import ZoneInfo

from avacore.avabulletin import AvaBulletin
from avacore.avabulletins import Bulletins
from avacore.processor import JsonProcessor

regions = {
    "CAAML_PLTAT01": "PL-12-01",  # Tatry Wysokie
    "CAAML_PLTAT02": "PL-12-02",  # Tatry Zachodnie
}

URL_DATE = re.compile(r"_(\d{4}-\d{2}-\d{2})\.json$")

# TOPR timestamps lack the fraction separator and the timezone,
# e.g. "2026-11-20 12:33:11000" or "2026-11-20T17:00:00000"
TIMESTAMP = re.compile(r"(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2}):(\d{2})(\d{3})?$")


def parse_time(value: str) -> datetime:
    match = TIMESTAMP.match(value.strip())
    if match is None:
        return datetime.fromisoformat(value)
    day, hour, minute, second, _ = match.groups()
    return datetime.fromisoformat(f"{day}T{hour}:{minute}:{second}").replace(
        tzinfo=ZoneInfo("Europe/Warsaw")
    )


class Processor(JsonProcessor):
    """
    Processor for the TOPR CAAML-like JSON -- https://lawiny.topr.pl/

    The file caaml_{lang}_{date}.json is issued on the evening of {date} and
    is valid for the following day. Given the URL for date D, the file of D
    (valid for D+1) is used if already published, otherwise the file of D-1
    (valid for D). Only one issue is returned, since all bulletins end up in
    the same output file.
    """

    def process_bulletin(self, region_id) -> Bulletins:
        match = URL_DATE.search(self.url)
        if match is None:
            return super().process_bulletin(region_id)
        day = date.fromisoformat(match.group(1))
        data = None
        for issue_date in (day, day - timedelta(days=1)):
            url = URL_DATE.sub(f"_{issue_date.isoformat()}.json", self.url)
            try:
                data = json.loads(self._fetch_url(url, {}))
                if data:
                    break
            except HTTPError as e:
                if e.code != 404:
                    raise
                logging.info("No TOPR bulletin at %s", url)
        if not data:
            raise ValueError(f"No TOPR bulletin found for {self.url}")
        self.raw_data = json.dumps(data, ensure_ascii=False)
        self.raw_data_format = "json"
        return self.parse_json(region_id, data)

    def parse_json(self, region_id, data) -> Bulletins:
        bulletins = Bulletins()
        for report in data:
            report_regions = [
                {"regionID": regions[r["regionId"]], "name": r.get("name")}
                for r in report.get("regions", [])
                if r.get("regionId") in regions
            ]
            if not report_regions:
                continue
            tendency = report.get("tendency") or []
            if isinstance(tendency, dict):
                tendency = [tendency]
            bulletin = AvaBulletin.from_dict(
                {
                    "bulletinID": report.get("bulletinId"),
                    "lang": report["lang"].lower(),
                    "regions": report_regions,
                    "dangerRatings": [
                        {k: v for k, v in r.items() if k != "customData"}
                        for r in report.get("dangerRatings", [])
                    ],
                    "avalancheProblems": report.get("avalancheProblems", []),
                    "tendency": tendency,
                    "source": report.get("source"),
                    # TOPR puts the full situation text into "highlights"
                    "avalancheActivity": {"comment": report.get("highlights")},
                }
            )
            bulletin.publicationTime = parse_time(report["publicationTime"])
            bulletin.validTime.startTime = parse_time(report["validTime"]["startTime"])
            bulletin.validTime.endTime = parse_time(report["validTime"]["endTime"])
            bulletins.append(bulletin)

        return bulletins
