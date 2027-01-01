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
from urllib.error import HTTPError
from zoneinfo import ZoneInfo

from avacore.avabulletin import DangerRating
from avacore.pyAvaCore import BulletinProvider

socket.setdefaulttimeout(30)

# Bulletin files offered by pyAvaCore
PROVIDER_REGIONS = (
    "AD",
    "AT-02", "AT-03", "AT-04", "AT-05", "AT-06", "AT-07", "AT-08",
    "CH", "CZ", "DE-BY",
    "ES", "ES-AR", "ES-CT", "ES-CT-L",
    "FI", "FR", "GB", "IS",
    "IT-21", "IT-23", "IT-25", "IT-25-SO-LI", "IT-32-BZ", "IT-32-TN", "IT-34", "IT-36", "IT-57",
    "IT-MeteoMont",
    "NO", "PL", "PL-12", "RO", "SE", "SI", "SK", "UA",
)

# Regions served by another provider than their ID suggests
PROVIDER_EXCEPTIONS = {"ES-CT-L-04": "ES-CT"}

# Providers with a limited choice of languages, which is not announced by pyAvaCore
PROVIDER_LANGUAGES = {"PL": ["pl", "en"]}

# Providers with timestamps in local time without time zone
PROVIDER_TIMEZONES = {
    "FI": "Europe/Helsinki",
    "GB": "Europe/London",
    "IT-25-SO-LI": "Europe/Rome",
    "NO": "Europe/Oslo",
    "SE": "Europe/Stockholm",
}

# Providers with a separate download per micro region
SINGLE_REGION_PROVIDERS = ("FR", "NO")


def get_provider_id(region_id):
    """Returns the ID of the pyAvaCore provider for a micro region"""
    if region_id in PROVIDER_EXCEPTIONS:
        return PROVIDER_EXCEPTIONS[region_id]
    matches = [p for p in PROVIDER_REGIONS if region_id == p or region_id.startswith(p + "-")]
    if not matches:
        raise ValueError("Unsupported region " + region_id)
    return max(matches, key=len)


def get_providers(region_id, lang):
    """
    Returns the pyAvaCore providers for a micro region, one per language in order of preference.

    Some of the announced languages may not be available, so there can be several candidates.
    """
    provider_id = get_provider_id(region_id)
    offered = (
        PROVIDER_LANGUAGES.get(provider_id)
        or BulletinProvider.get(provider_id, lang=lang).languages
    )
    languages = [x for x in dict.fromkeys([lang, "en"] + offered) if x in offered] or [lang]
    providers = [BulletinProvider.get(provider_id, lang=x) for x in languages]

    if provider_id in SINGLE_REGION_PROVIDERS:
        for provider in providers:
            provider.region = region_id
    return providers


def download_bulletins(providers):
    """Downloads the bulletins in the first available language"""
    for provider in providers:
        try:
            return provider.download_bulletins()
        except HTTPError as e:
            if e.code != 404 or provider is providers[-1]:
                raise
            logging.warning("No bulletins for %s in %s", provider.region, provider.lang)


def normalize_times(bulletins, timezone_name):
    """Adds missing time zones and removes fractions of seconds, which QML can't parse"""

    def fix(value):
        if value is None:
            return None
        if value.tzinfo is None and timezone_name:
            value = value.replace(tzinfo=ZoneInfo(timezone_name))
        return value.replace(microsecond=0)

    for bulletin in bulletins.bulletins:
        bulletin.publicationTime = fix(bulletin.publicationTime)
        bulletin.validTime.startTime = fix(bulletin.validTime.startTime)
        bulletin.validTime.endTime = fix(bulletin.validTime.endTime)


def parse_time(value):
    """Parses the timestamps written by pyAvaCore"""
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


def select_bulletin(bulletins):
    """
    Selects one out of several bulletins for the same region: The current one with the highest
    danger level, otherwise the next upcoming one, otherwise the latest expired one.
    """
    now = datetime.now(timezone.utc)

    def start(bulletin):
        value = bulletin.get("validTime", {}).get("startTime")
        return parse_time(value) if value else now

    not_expired = [b for b in bulletins if not is_expired(b)]
    current = [b for b in not_expired if start(b) <= now]
    if current:
        return max(current, key=max_danger)
    if not_expired:
        first = min(start(b) for b in not_expired)
        return max((b for b in not_expired if start(b) == first), key=max_danger)
    return max(bulletins, key=start)


def find_bulletin(bulletins, region_id):
    """
    Returns the bulletin for the micro region.

    EAWS micro regions get split from time to time. If there is no exact match, sub regions
    and then the parent region are used.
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
            if any(is_match(r["regionID"], level) for r in b.get("regions", []) if r.get("regionID"))
        ]
        if matches:
            return select_bulletin(matches)
    return None


def get_bulletin(region_id, locale, path, online=True):
    """
    Returns a JSON string with the CAAMLv6 bulletin for the region.

    Keys: bulletin (None if unavailable), cached, downloaded, expired
    """
    lang = locale[:2].lower()
    providers = get_providers(region_id, lang)
    cache_dir = Path(path) / "reports"
    cache_file = cache_dir / (providers[0].region + "_" + lang + ".json")

    collection = None
    cached = False
    downloaded = False
    if online:
        try:
            bulletins = download_bulletins(providers)
            bulletins.customData = None  # raw data, not needed
            normalize_times(bulletins, PROVIDER_TIMEZONES.get(get_provider_id(region_id)))
            text = bulletins.to_json()
            collection = json.loads(text)
        except Exception:  # any provider/network problem: use the cache
            logging.exception("Download failed for %s", region_id)
        else:
            cache_dir.mkdir(parents=True, exist_ok=True)
            for outdated in cache_dir.glob("*.pkl"):  # cache of app versions <= 0.9
                outdated.unlink()
            # keep the previous file if writing is interrupted
            temporary = cache_file.with_suffix(".tmp")
            temporary.write_text(text, encoding="utf-8")
            temporary.replace(cache_file)
            downloaded = True

    if collection is None and cache_file.is_file():
        try:
            collection = json.loads(cache_file.read_text(encoding="utf-8"))
            cached = True
        except ValueError:
            logging.exception("Unreadable cache file %s", cache_file)

    bulletin = find_bulletin((collection or {}).get("bulletins", []), region_id)
    return json.dumps(
        {
            "bulletin": bulletin,
            "cached": cached,
            "downloaded": downloaded,
            "expired": bulletin is not None and is_expired(bulletin),
        }
    )
