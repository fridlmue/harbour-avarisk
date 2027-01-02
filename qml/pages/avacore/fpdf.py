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

Minimal reader for PDF files created by FPDF, as used by AEMET

Supports only what is needed for those files: text and images with their position.
"""

from dataclasses import dataclass, field
import re
import struct
from typing import Dict, List, Optional
import zlib

from avacore.png import png


@dataclass
class Text:
    x: float
    y: float
    text: str
    bold: bool
    size: float


@dataclass
class Image:
    x: float
    y: float
    width: int
    height: int
    # RGB rows, None for other color spaces or JPEG
    rows: Optional[list] = None

    def pixel(self, x: int, y: int) -> tuple:
        return tuple(self.rows[y][3 * x : 3 * x + 3])


@dataclass
class Page:
    """y increases from bottom to top"""

    texts: List[Text] = field(default_factory=list)
    images: List[Image] = field(default_factory=list)


@dataclass
class _Object:
    header: str
    stream: bytes = b""


NUMBER = r"(-?[\d.]+)"
OPERATORS = re.compile(
    rf"/F(?P<font>\d+) {NUMBER} Tf"
    rf"|{NUMBER} {NUMBER} Td \((?P<text>(?:[^\\()]|\\.)*)\) Tj"
    rf"|{NUMBER} 0 0 {NUMBER} {NUMBER} {NUMBER} cm /I(?P<image>\d+) Do",
    re.DOTALL,
)


def read_creation_date(data: bytes) -> Optional[str]:
    """Returns the creation date as YYYYMMDDhhmmss"""
    match = re.search(rb"/CreationDate \(D:(\d{14})", data)
    return match.group(1).decode() if match else None


def read_pages(data: bytes) -> List[Page]:
    objects = _read_objects(data)
    headers = "\n".join(o.header for o in objects.values())
    fonts = dict(re.findall(r"/F(\d+) (\d+) 0 R", headers))
    images = dict(re.findall(r"/I(\d+) (\d+) 0 R", headers))
    kids = re.search(r"/Kids \[([^\]]*)\]", headers)
    if not kids:
        raise ValueError("No pages found in PDF")
    return [
        _read_page(objects, page, fonts, images)
        for page in re.findall(r"(\d+) 0 R", kids.group(1))
    ]


def _read_objects(data: bytes) -> Dict[str, _Object]:
    objects = {}
    pos = 0
    while True:
        match = re.compile(
            rb"(\d+) 0 obj\s(.*?)(endobj|stream\r?\n)", re.DOTALL
        ).search(data, pos)
        if not match:
            return objects
        pos = match.end()
        obj = _Object(match.group(2).decode("latin-1"))
        if match.group(3) != b"endobj":
            length = int(re.search(r"/Length (\d+)", obj.header).group(1))
            obj.stream = data[pos : pos + length]
            pos += length
        objects[match.group(1).decode()] = obj


def _read_page(objects: Dict[str, _Object], page_id: str, fonts, images) -> Page:
    content_id = re.search(r"/Contents (\d+) 0 R", objects[page_id].header).group(1)
    content = objects[content_id]
    stream = content.stream
    if "/FlateDecode" in content.header:
        stream = zlib.decompress(stream)
    page = Page()
    bold, size = False, 0.0
    for match in OPERATORS.finditer(stream.decode("cp1252", errors="replace")):
        groups = match.groups()
        if match["font"]:
            bold = "Bold" in objects[fonts[match["font"]]].header
            size = float(groups[1])
        elif match["image"]:
            x, y = float(groups[7]), float(groups[8])
            page.images.append(_read_image(objects[images[match["image"]]], x, y))
        elif match["text"]:
            text = re.sub(r"\\(.)", r"\1", match["text"], flags=re.DOTALL)
            x, y = float(groups[2]), float(groups[3])
            page.texts.append(Text(x, y, text.strip(), bold, size))
    return page


def _read_image(obj: _Object, x: float, y: float) -> Image:
    width = int(re.search(r"/Width (\d+)", obj.header).group(1))
    height = int(re.search(r"/Height (\d+)", obj.header).group(1))
    image = Image(x, y, width, height)
    if (
        re.search(r"/ColorSpace /DeviceRGB", obj.header)
        and "/FlateDecode" in obj.header
        and "/Predictor 15" in obj.header
    ):
        # the stream equals the IDAT chunk of the original PNG image
        def chunk(name: bytes, content: bytes) -> bytes:
            crc = zlib.crc32(name + content)
            return (
                struct.pack(">I", len(content))
                + name
                + content
                + struct.pack(">I", crc)
            )

        data = (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", obj.stream)
            + chunk(b"IEND", b"")
        )
        image.rows = list(png.Reader(bytes=data).read()[2])
    return image
