"""
    Copyright (C) 2021 Friedrich Mütschele and other contributors
    This file is part of avaRisk.
    avaRisk is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.
    avaRisk is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
    GNU General Public License for more details.
    You should have received a copy of the GNU General Public License
    along with avaRisk. If not, see <http://www.gnu.org/licenses/>.
"""

"""
Glue code between the QML UI and pyAvaCore.

Bulletins are downloaded by pyAvaCore, cached as CAAMLv6 JSON and handed to
the UI as CAAMLv6 JSON. The UI only depends on the CAAMLv6 schema.
"""

import json
import logging
import socket
from datetime import datetime, timezone
from pathlib import Path

from avacore.avabulletin import DangerRating
from avacore.pyAvaCore import BulletinProvider

socket.setdefaulttimeout(30)

# Bulletin files offered by pyAvaCore, which cover the regions of the app
PROVIDER_REGIONS = (
    "AT-02", "AT-03", "AT-04", "AT-05", "AT-06", "AT-07", "AT-08",
    "CH", "DE-BY", "ES-CT-L", "FR",
    "IT-21", "IT-23", "IT-25", "IT-32-BZ", "IT-32-TN", "IT-34", "IT-36", "IT-57",
    "NO", "SI",
)

# Providers with a separate download per micro region
SINGLE_REGION_PROVIDERS = ("FR", "NO")


def get_provider(region_id, lang):
    """Returns the pyAvaCore provider for a micro region in the best matching language"""
    provider_id = next(
        (p for p in PROVIDER_REGIONS if region_id == p or region_id.startswith(p + "-")),
        None,
    )
    if provider_id is None:
        raise ValueError("Unsupported region " + region_id)

    provider = BulletinProvider.get(provider_id, lang=lang)
    if provider.languages and lang not in provider.languages:
        lang = "en" if "en" in provider.languages else provider.languages[0]
        provider = BulletinProvider.get(provider_id, lang=lang)

    if provider_id in SINGLE_REGION_PROVIDERS:
        provider.region = region_id
    return provider


def parse_time(value):
    """Parses the timestamps written by pyAvaCore; timestamps without zone are local time"""
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def is_expired(bulletin):
    """Checks if the validity of the bulletin is over"""
    end = bulletin.get("validTime", {}).get("endTime")
    return bool(end) and parse_time(end) < datetime.now(timezone.utc)


def max_danger(bulletin):
    """Returns the highest danger level of the bulletin"""
    return max(
        (DangerRating.values.get(r.get("mainValue"), 0) for r in bulletin.get("dangerRatings", [])),
        default=0,
    )


def find_bulletin(bulletins, region_id):
    """
    Returns the bulletin for the micro region.

    EAWS micro regions get split from time to time. If there is no exact match, sub regions
    and then the parent region are used. Currently valid bulletins are preferred, and out of
    several sub regions the one with the highest danger level is chosen.
    """

    def is_match(other_id, level):
        return (
            other_id == region_id,
            other_id.startswith(region_id + "-"),
            region_id.startswith(other_id + "-"),
        )[level]

    for level in range(3):
        matches = [
            b
            for b in bulletins
            if any(is_match(r.get("regionID") or "", level) for r in b.get("regions", []))
        ]
        if matches:
            matches = [b for b in matches if not is_expired(b)] or matches
            return matches[0] if level == 0 else max(matches, key=max_danger)
    return None


def get_bulletin(region_id, locale, path, online=True):
    """
    Returns a JSON string with the CAAMLv6 bulletin for the region.

    Keys: bulletin (None if unavailable), cached, expired
    """
    provider = get_provider(region_id, locale[:2].lower())
    cache_dir = Path(path) / "reports"
    cache_file = cache_dir / (provider.region + "_" + provider.lang + ".json")

    collection = None
    cached = False
    if online:
        try:
            bulletins = provider.download_bulletins()
            bulletins.customData = None  # raw data, not needed
            text = bulletins.to_json()
            collection = json.loads(text)
        except Exception:  # any provider/network problem: use the cache
            logging.exception("Download failed for %s", region_id)
        else:
            cache_dir.mkdir(parents=True, exist_ok=True)
            for outdated in cache_dir.glob("*.pkl"):  # cache of app versions <= 0.9
                outdated.unlink()
            cache_file.write_text(text, encoding="utf-8")

    if collection is None and cache_file.is_file():
        cached = True
        collection = json.loads(cache_file.read_text(encoding="utf-8"))

    bulletin = find_bulletin((collection or {}).get("bulletins", []), region_id)
    return json.dumps(
        {
            "bulletin": bulletin,
            "cached": cached,
            "expired": bulletin is not None and is_expired(bulletin),
        }
    )
