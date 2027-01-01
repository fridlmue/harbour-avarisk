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
Map of the micro regions: finds the region of a position and provides the danger levels

map.json is built by scripts/update-eaws-regions.sh. Coordinates are in Web Mercator projection.
"""

import json
import logging
import math
import time
import urllib.request
from datetime import date
from functools import lru_cache
from pathlib import Path
from urllib.error import HTTPError

MAP_FILE = Path(__file__).resolve().parent / "map.json"

# Danger levels of all European warning services, created daily by means of pyAvaCore
RATINGS_URL = "https://static.avalanche.report/eaws_bulletins/{0}/{0}.ratings.json"


def get_map():
    """Returns the map as JSON string, which is a lot faster than converting the objects"""
    return MAP_FILE.read_text(encoding="utf-8")


def decode(flat):
    """Returns the points of a ring, which is stored as differences"""
    x = y = 0
    points = []
    for i in range(0, len(flat), 2):
        x += flat[i]
        y += flat[i + 1]
        points.append((x, y))
    return points


@lru_cache(maxsize=None)
def get_shapes():
    """Returns the region IDs with their rings, topmost region first"""
    regions = json.loads(get_map())["regions"]
    return [(region_id, [decode(ring) for ring in rings]) for region_id, rings in reversed(regions)]


def contains(rings, x, y):
    inside = False
    for ring in rings:
        x1, y1 = ring[-1]
        for x2, y2 in ring:
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                inside = not inside
            x1, y1 = x2, y2
    return inside


def find_region_at(x, y):
    """Returns the ID of the region at a point of the map, or an empty string"""
    for region_id, rings in get_shapes():
        if contains(rings, x, y):
            return region_id
    return ""


def find_region(longitude, latitude):
    """Returns the ID of the region at a geographic position, or an empty string"""
    return find_region_at(*project(longitude, latitude))


def project(longitude, latitude):
    size = 1000000
    y = 0.5 - math.log(math.tan(math.pi / 4 + math.radians(latitude) / 2)) / (2 * math.pi)
    return (longitude + 180) / 360 * size, y * size


def get_ratings(day, path, online, max_age=0):
    """
    Returns the highest danger level of each region for a day (ISO format).

    The result is None, if there are no danger levels for this day (yet), or if they can't be
    downloaded. The latest download is used when offline, or if it is not older than max_age (seconds).
    """
    directory = Path(path) / "ratings"
    cache = directory / (day + ".json")
    if online and not (cache.is_file() and time.time() - cache.stat().st_mtime < max_age):
        try:
            with urllib.request.urlopen(RATINGS_URL.format(day), timeout=30) as response:
                ratings = json.loads(response.read().decode("utf-8"))["maxDangerRatings"]
            # keys with a suffix are for a part of the day or some elevations only
            ratings = {key: level for key, level in ratings.items() if ":" not in key}
            directory.mkdir(parents=True, exist_ok=True)
            for old in directory.glob("*.json"):
                if old.stem < date.today().isoformat():
                    old.unlink()
            # keep the previous file if writing is interrupted
            temporary = cache.with_suffix(".tmp")
            temporary.write_text(json.dumps(ratings), encoding="utf-8")
            temporary.replace(cache)
            return ratings
        except HTTPError as e:
            if e.code == 404:
                return None
            logging.warning("No danger levels: %s", e)
        except (OSError, ValueError, KeyError) as e:
            logging.warning("No danger levels: %s", e)
    if cache.is_file():
        return json.loads(cache.read_text(encoding="utf-8"))
    return None
