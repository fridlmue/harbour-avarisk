"""
    Copyright (C) 2027 Friedrich Mütschele and other contributors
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
Favorite regions: list of region IDs, which is stored as JSON file on the device
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

import pyCore
import regionmap
import regions

# Bulletins for the next day are mostly published until this hour
EVENING = 17
# Danger levels are downloaded again after this time (seconds)
MAX_AGE = 15 * 60


def load(path):
    """Returns the region IDs of the favorites"""
    try:
        ids = json.loads((Path(path) / "favorites.json").read_text(encoding="utf-8"))
        return [region_id for region_id in ids if isinstance(region_id, str)]
    except FileNotFoundError:
        return []
    except (OSError, ValueError, TypeError) as e:
        logging.warning("Favorites could not be read: %s", e)
        return []


def save(path, ids):
    """Stores the region IDs, the old file is kept if anything fails"""
    directory = Path(path)
    directory.mkdir(parents=True, exist_ok=True)
    temporary = directory / "favorites.json.tmp"
    temporary.write_text(json.dumps(list(ids)), encoding="utf-8")
    temporary.replace(directory / "favorites.json")


def describe(ids, locale):
    """Returns name and validity of the regions, as EAWS splits or merges them from time to time"""
    return [
        {
            "regionID": region_id,
            "name": regions.get_name(region_id, locale) or region_id,
            "valid": region_id in regions.get_valid_ids(),
        }
        for region_id in ids
    ]


def get_levels(ids, path, online):
    """
    Returns the danger levels by region ID: {"level": 0-5, "tomorrow": bool}

    The level for the next day is used in the evening, as soon as it is published for the region.
    """
    now = datetime.now()
    today = regionmap.get_ratings(now.date().isoformat(), path, online, MAX_AGE) or {}
    tomorrow = {}
    if now.hour >= EVENING:
        day = (now + timedelta(days=1)).date().isoformat()
        tomorrow = regionmap.get_ratings(day, path, online, MAX_AGE) or {}
    return {
        region_id: {
            "level": tomorrow.get(region_id) or today.get(region_id) or 0,
            "tomorrow": bool(tomorrow.get(region_id)),
        }
        for region_id in ids
    }


def get_downloads(ids, locale):
    """Returns one region ID per bulletin file, as many regions share the same file"""
    files = {}
    for region_id in ids:
        try:
            provider = pyCore.get_providers(region_id, locale[:2].lower())[0]
        except ValueError as e:
            logging.warning("%s", e)
            continue
        files.setdefault(provider.region, region_id)
    return list(files.values())
