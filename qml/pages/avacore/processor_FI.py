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

import datetime as dt
import logging
import ssl
import urllib.request
from io import BytesIO
from typing import List

from avacore.avabulletin import AvaBulletin, DangerRating, Region, ValidTime
from avacore.avabulletins import Bulletins
from avacore.processor import Processor as AbstractProcessor
from avacore.png import png


# https://cdn.fmi.fi/apps/avalanche-forecast/show-map.php?lang=en
class Processor(AbstractProcessor):
    def _fetch_files(self):
        # Trust the root of cdn.fmi.fi in addition to the default CAs,
        # since it is missing from some CA bundles (e.g. macOS /etc/ssl/cert.pem)
        context = ssl.create_default_context()
        context.load_verify_locations(cadata=HARICA_TLS_RSA_ROOT_CA_2021)
        logging.info("Fetching %s", self.url)
        with urllib.request.urlopen(self.url, context=context) as response:
            self.raw_data = BytesIO(response.read())
            self.raw_data_format = "png"

    def process_bulletin(self, region_id: str) -> Bulletins:
        if not isinstance(self.raw_data, BytesIO):
            self._fetch_files()

        png_data = png.Reader(bytes=self.raw_data.getvalue())
        _, _, px, _ = png_data.read()
        px_list = list(px)
        updated = parse_updated(px_list)
        tomorrow = updated + dt.timedelta(days=1)
        bulletins = Bulletins()
        for [region_id, region_name, x, y] in fi_regions:
            bulletin = AvaBulletin()
            bulletin.publicationTime = updated
            bulletin.validTime = ValidTime(
                startTime=dt.datetime.combine(tomorrow, dt.time(0, 0, 0)),
                endTime=dt.datetime.combine(tomorrow, dt.time(23, 59, 59)),
            )
            bulletin.regions.append(Region(region_id, region_name))
            # the mountain of each symbol is black, even if there is no rating
            if max(get_pixel(px_list, x, y - 5)) > 0x10:
                raise ValueError(f"No symbol for {region_name}, map layout changed?")
            color = get_pixel(px_list, x - 35, y + 10)
            if color in danger_colors:
                bulletin.dangerRatings.append(DangerRating(danger_colors[color]))
            elif color != b"\xff\xff\xff":
                logging.warning("Unknown color %s for %s", color.hex(), region_name)
            bulletins.append(bulletin)
        return bulletins


def get_pixel(px_list: list, x: int, y: int) -> bytes:
    return bytes(px_list[y][3 * x : 3 * x + 3])


def parse_updated(px_list: list) -> dt.datetime:
    """Reads the date from the footer, e.g. "Updated 31.12.2026 15:13" """
    # one bitmask per pixel column, lowest bit is the top row
    columns = [
        sum(
            1 << i
            for i, row in enumerate(px_list[FOOTER_TOP : FOOTER_TOP + GLYPH_HEIGHT])
            if row[3 * x] > 150
        )
        for x in range(len(px_list[0]) // 3)
    ]
    words = split_words(columns)
    if len(words) != 3:
        raise ValueError("Failed to read date from map footer")
    text = " ".join(read_glyphs(word) for word in words[1:])
    return dt.datetime.strptime(text, "%d.%m.%Y %H:%M")


def split_words(columns: List[int], min_gap=7) -> List[List[int]]:
    """Splits the columns at gaps of at least min_gap empty columns"""
    words: List[List[int]] = []
    gap = min_gap
    for column in columns:
        if not column:
            gap += 1
            continue
        if gap >= min_gap:
            words.append([])
        else:
            words[-1].extend([0] * gap)
        words[-1].append(column)
        gap = 0
    return words


def read_glyphs(columns: List[int]) -> str:
    text = ""
    x = 0
    while x < len(columns):
        if not columns[x]:
            x += 1
            continue
        errors, char = min(
            (glyph_errors(columns[x:], glyph), char) for char, glyph in GLYPHS.items()
        )
        if errors > 20:
            raise ValueError(f"Failed to read date from map footer after {text!r}")
        text += char
        x += len(GLYPHS[char])
    return text


def glyph_errors(columns: List[int], glyph: List[int]) -> int:
    """Counts the differing pixels"""
    padded = columns[: len(glyph)] + [0] * (len(glyph) - len(columns))
    return sum(bin(a ^ b).count("1") for a, b in zip(padded, glyph))


danger_colors = {
    b"\xba\xd3\x7c": "low",
    b"\xff\xff\x00": "moderate",
    b"\xfe\x98\x00": "considerable",
    b"\xfe\x00\x00": "high",
}

# center of the symbols
fi_regions = [
    ["FI-01", "Kilpisjärvi", 224, 315],
    ["FI-02", "Saariselkä", 784, 490],
    ["FI-03", "Ounas-Pallas", 429, 513],
    ["FI-04", "Ylläs-Levi", 497, 630],
    ["FI-05", "Luosto-Pyhä", 739, 800],
    ["FI-06", "Ruka", 949, 1035],
]

FOOTER_TOP = 1172
GLYPH_HEIGHT = 20
# Arial Bold 26.5px, one bitmask per pixel column, lowest bit is the top row
# fmt: off
GLYPHS = {
    ".": [0xf0000, 0xf0000, 0xf0000, 0xf0000],
    "0": [0x03fc0, 0x1fff8, 0x3fffc, 0x7fffe, 0xf801f, 0xe0007, 0xe0007, 0xe0007, 0xf801f, 0x7fffe, 0x3fffc, 0x1fff8, 0x01f80],
    "1": [0x001e0, 0x000f0, 0x000f0, 0x00078, 0x0003c, 0xfffff, 0xfffff, 0xfffff, 0xfffff],
    "2": [0xe0030, 0xf803c, 0xfc03e, 0xfe03e, 0xff00f, 0xff807, 0xe7c07, 0xe3e07, 0xe1f8f, 0xe0ffe, 0xe07fe, 0xe03fc, 0xe0070],
    "3": [0x0c000, 0x3c01c, 0x7c01e, 0x7c01e, 0xf000f, 0xe0387, 0xe0387, 0xe03c7, 0xf07ff, 0x7fffe, 0x7fefc, 0x1fc38, 0x0f800],
    "4": [0x0e000, 0x0f800, 0x0fc00, 0x0ff00, 0x0ef80, 0x0e7e0, 0x0e1f0, 0x0e0fc, 0xffffe, 0xfffff, 0xfffff, 0xfffff, 0x0e000, 0x0e000],
    "5": [0x08000, 0x383e0, 0x783ff, 0x783ff, 0xf03ff, 0xe01c7, 0xe01c7, 0xe01c7, 0xf03c7, 0x7ffc7, 0x7ff87, 0x3ff07, 0x0fe00],
    "6": [0x03fc0, 0x1fff8, 0x3fffc, 0x7fffe, 0xf8f1e, 0xf038f, 0xe0387, 0xe0387, 0xf078f, 0x7ff9f, 0x7ff1e, 0x3fe1c, 0x0f800],
    "7": [0x00007, 0x00007, 0x00007, 0xfc007, 0xff807, 0xfff07, 0x1ffc7, 0x01fe7, 0x003ff, 0x000ff, 0x0003f, 0x0001f, 0x00007],
    "8": [0x0f000, 0x3f8fc, 0x7fdfe, 0x7fffe, 0xf0f8f, 0xe0707, 0xe0707, 0xe0707, 0xf0fdf, 0x7fffe, 0x7fdfe, 0x3f8f8, 0x0f000],
    "9": [0x003f0, 0x387fc, 0x78ffe, 0xf9ffe, 0xf1e0f, 0xe1c07, 0xe1c07, 0xf0e0f, 0x7cf3e, 0x7fffe, 0x3fffc, 0x0fff8, 0x01f80],
    ":": [0xf01e0, 0xf01e0, 0xf01e0],
}
# fmt: on

# SHA-256 D95D0E8EDA79525BF9BEB11B14D2100D3294985F0C62D9FABD9CD999ECCB7B1D
HARICA_TLS_RSA_ROOT_CA_2021 = """
-----BEGIN CERTIFICATE-----
MIIFpDCCA4ygAwIBAgIQOcqTHO9D88aOk8f0ZIk4fjANBgkqhkiG9w0BAQsFADBs
MQswCQYDVQQGEwJHUjE3MDUGA1UECgwuSGVsbGVuaWMgQWNhZGVtaWMgYW5kIFJl
c2VhcmNoIEluc3RpdHV0aW9ucyBDQTEkMCIGA1UEAwwbSEFSSUNBIFRMUyBSU0Eg
Um9vdCBDQSAyMDIxMB4XDTIxMDIxOTEwNTUzOFoXDTQ1MDIxMzEwNTUzN1owbDEL
MAkGA1UEBhMCR1IxNzA1BgNVBAoMLkhlbGxlbmljIEFjYWRlbWljIGFuZCBSZXNl
YXJjaCBJbnN0aXR1dGlvbnMgQ0ExJDAiBgNVBAMMG0hBUklDQSBUTFMgUlNBIFJv
b3QgQ0EgMjAyMTCCAiIwDQYJKoZIhvcNAQEBBQADggIPADCCAgoCggIBAIvC569l
mwVnlskNJLnQDmT8zuIkGCyEf3dRywQRNrhe7Wlxp57kJQmXZ8FHws+RFjZiPTgE
4VGC/6zStGndLuwRo0Xua2s7TL+MjaQenRG56Tj5eg4MmOIjHdFOY9TnuEFE+2uv
a9of08WRiFukiZLRgeaMOVig1mlDqa2YUlhu2wr7a89o+uOkXjpFc5gH6l8Cct4M
pbOfrqkdtx2z/IpZ525yZa31MJQjB/OCFks1mJxTuy/K5FrZx40d/JiZ+yykgmvw
Kh+OC19xXFyuQnspiYHLA6OZyoieC0AJQTPb5lh6/a6ZcMBaD9YThnEvdmn8kN3b
LW7R8pv1GmuebxWMevBLKKAiOIAkbDakO/IwkfN4E8/BPzWr8R0RI7VDIp4BkrcY
AuUR0YLbFQDMYTfBKnya4dC6s1BG7oKsnTH4+yPiAwBIcKMJJnkVU2DzOFytOOqB
AGMUuTNe3QvboEUHGjMJ+E20pwKmafTCWQWIZYVWrkvL4N48fS0ayOn7H6NhStYq
E613TBoYm5EPWNgGVMWX+Ko/IIqmhaZ39qb8HOLubpQzKoNQhArlT4b4UEV4AIHr
W2jjJo3Me1xR9BQsQL4aYB16cmEdH2MtiKrOokWQCPxrvrNQKlr9qEgYRtaQQJKQ
CoReaDH46+0N0x3GfZkYVVYnZS6NRcUk7M7jAgMBAAGjQjBAMA8GA1UdEwEB/wQF
MAMBAf8wHQYDVR0OBBYEFApII6ZgpJIKM+qTW8VX6iVNvRLuMA4GA1UdDwEB/wQE
AwIBhjANBgkqhkiG9w0BAQsFAAOCAgEAPpBIqm5iFSVmewzVjIuJndftTgfvnNAU
X15QvWiWkKQUEapobQk1OUAJ2vQJLDSle1mESSmXdMgHHkdt8s4cUCbjnj1AUz/3
f5Z2EMVGpdAgS1D0NTsY9FVqQRtHBmg8uwkIYtlfVUKqrFOFrJVWNlar5AWMxaja
H6NpvVMPxP/cyuN+8kyIhkdGGvMA9YCRotxDQpSbIPDRzbLrLFPCU3hKTwSUQZqP
JzLB5UkZv/HywouoCjkxKLR9YjYsTewfM7Z+d21+UPCfDtcRj88YxeMn/ibvBZ3P
zzfF0HvaO7AWhAw6k9a+F9sPPg4ZeAnHqQJyIkv3N3a6dcSFA1pj1bF1BcK5vZSt
jBWZp5N99sXzqnTPBIWUmAD04vnKJGW/4GKvyMX6ssmeVkjaef2WdhW+o45WxLM0
/L5H9MG0qPzVMIho7suuyWPEdr6sOBjhXlzPrjoiUevRi7PzKzMHVIf6tLITe7pT
BGIBnfHAT+7hOtSLIBD6Alfm78ELt5BGnBkpjNxvoEppaZS3JGWg/6w/zgH7IS79
aPib8qXPMThcFarmlwDB31qlpzmq6YR/PFGoOtmUW4y/Twhx5duoXNTSpv4Ao8YW
xw/ogM4cKGR0GQjTQuPOAF1/sdwTsOEFy9EgqoZ0njnnkf3/W9b3raYvAwtt41dU
63ZTGI0RmLo=
-----END CERTIFICATE-----
"""
