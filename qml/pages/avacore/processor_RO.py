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

from typing import List, Optional

from avacore.avabulletin import AvaBulletin, DangerRating, Elevation
from avacore.avabulletins import Bulletins
import avacore.processor_caamlv6


class Processor(avacore.processor_caamlv6.Processor):
    """
    Processor for ANM (Romania) CAAMLv6 JSON.

    ANM publishes a single danger rating per bulletin, while the PDF bulletin and the
    avalanche problems split the danger level by elevation. The split is derived from the
    avalanche problems' dangerRatingValue.
    """

    def parse_json(self, region_id, root) -> Bulletins:
        bulletins = super().parse_json(region_id, root)
        for bulletin in bulletins.bulletins:
            ratings = derive_elevation_danger_ratings(bulletin)
            if ratings:
                bulletin.dangerRatings = ratings
        return bulletins


def derive_elevation_danger_ratings(
    bulletin: AvaBulletin,
) -> Optional[List[DangerRating]]:
    """
    Splits a bulletin's single danger rating into above/below a common elevation bound,
    if the avalanche problems are split at that bound and their maximum danger levels
    differ. The overall maximum must match the published danger rating.
    """
    if len(bulletin.dangerRatings or []) != 1:
        return None
    rating = bulletin.dangerRatings[0]
    if rating.elevation and (
        rating.elevation.lowerBound or rating.elevation.upperBound
    ):
        return None
    problems = [
        p
        for p in bulletin.avalancheProblems or []
        if p.dangerRatingValue
        and p.validTimePeriod in ("all_day", rating.validTimePeriod)
    ]
    bounds = set()
    high, low = 0, 0
    for p in problems:
        value = DangerRating.values.get(p.dangerRatingValue, 0)
        lower = p.elevation.lowerBound if p.elevation else None
        upper = p.elevation.upperBound if p.elevation else None
        if lower and upper:
            return None
        if lower:
            bounds.add(lower)
            high = max(high, value)
        elif upper:
            bounds.add(upper)
            low = max(low, value)
        else:
            high, low = max(high, value), max(low, value)
    if len(bounds) != 1 or not high or not low or high == low:
        return None
    if max(high, low) != rating.get_mainValue_int():
        return None
    (bound,) = bounds
    return [
        DangerRating(
            elevation=Elevation(lowerBound=bound),
            validTimePeriod=rating.validTimePeriod,
        ).set_mainValue_int(high),
        DangerRating(
            elevation=Elevation(upperBound=bound),
            validTimePeriod=rating.validTimePeriod,
        ).set_mainValue_int(low),
    ]
