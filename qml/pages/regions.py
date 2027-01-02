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
Micro regions and their names, based on https://gitlab.com/eaws/eaws-regions

The files in ./eaws-regions are unmodified copies, use scripts/update-eaws-regions.sh to
update them.
"""

import json
from datetime import date
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "eaws-regions"


@lru_cache(maxsize=None)
def get_names(locale):
    """Returns the names of all regions by ID; English for languages without translation"""
    path = DATA_DIR / "micro-regions_names" / (locale[:2].lower() + ".json")
    if not path.is_file():
        path = path.with_name("en.json")
    return json.loads(path.read_text(encoding="utf-8"))


def get_name(region_id, locale):
    """Returns the name of a region, or an empty string if the region is unknown"""
    return " ".join(get_names(locale).get(region_id, "").split())


def is_valid(region, today):
    """Checks if the region is in use, as regions are split or merged from time to time"""
    start = region.get("start_date")
    end = region.get("end_date")
    return (not start or start <= today) and (not end or end > today)


@lru_cache(maxsize=None)
def get_valid_ids():
    """Returns the IDs of all regions, which are currently in use"""
    today = date.today().isoformat()
    return {
        region["id"]
        for path in (DATA_DIR / "micro-regions_properties").glob("*_micro-regions.json")
        for region in json.loads(path.read_text(encoding="utf-8"))
        if is_valid(region, today)
    }


def sort_key(region_id):
    """Sorts SI-2 before SI-10"""
    return [(0, int(p), "") if p.isdigit() else (1, 0, p) for p in region_id.split("-")]


def get_regions(provider_id, prefixes, locale):
    """
    Returns the micro regions of a provider, which are currently in use.

    prefixes limits the result to region IDs starting with one of them (empty: all regions)
    """
    path = DATA_DIR / "micro-regions_properties" / (provider_id + "_micro-regions.json")
    today = date.today().isoformat()
    ids = {
        region["id"]
        for region in json.loads(path.read_text(encoding="utf-8"))
        if is_valid(region, today) and region["id"].startswith(tuple(prefixes) or "")
    }
    return [
        {"regionID": region_id, "name": get_name(region_id, locale) or region_id}
        for region_id in sorted(ids, key=sort_key)
    ]
