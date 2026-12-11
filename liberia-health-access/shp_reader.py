"""
Minimal, dependency-free reader for Point shapefiles (.shp + .dbf).

Written from scratch because this sandbox has no network access to pip
install pyshp/geopandas/fiona. Implements just enough of the ESRI
Shapefile Technical Description (shape type 1 = Point) and the
xBase/dBase III .dbf format to extract coordinates + attributes.

Reference: https://www.esri.com/content/dam/esrisites/sitecore-archive/
Files/Pdfs/library/whitepapers/pdfs/shapefile.pdf (shapefile spec)
"""
from __future__ import annotations
import struct
from dataclasses import dataclass
from typing import Any


@dataclass
class Facility:
    longitude: float
    latitude: float
    attrs: dict[str, Any]


def _read_dbf(path: str, encoding: str = "utf-8") -> list[dict[str, Any]]:
    with open(path, "rb") as f:
        data = f.read()

    num_records, header_len, record_len = struct.unpack("<IHH", data[4:12])

    fields = []
    pos = 32
    while data[pos] != 0x0D:  # 0x0D marks end of field descriptor array
        name_raw = data[pos:pos + 11]
        name = name_raw.split(b"\x00")[0].decode("ascii")
        ftype = chr(data[pos + 11])
        flen = data[pos + 16]
        fields.append((name, ftype, flen))
        pos += 32

    records = []
    rec_start = header_len
    for i in range(num_records):
        offset = rec_start + i * record_len
        raw = data[offset:offset + record_len]
        if not raw or raw[0:1] == b"*":  # deleted record marker
            continue
        row = {}
        fpos = 1  # first byte of each record is a deletion flag
        for name, ftype, flen in fields:
            raw_val = raw[fpos:fpos + flen]
            text = raw_val.decode(encoding, errors="replace").strip()
            if ftype == "N" or ftype == "F":
                row[name] = _to_number(text)
            else:
                row[name] = text
            fpos += flen
        records.append(row)
    return records


def _to_number(text: str):
    if text == "":
        return None
    try:
        if "." in text:
            return float(text)
        return int(text)
    except ValueError:
        return None


def _read_shp_points(path: str) -> list[tuple[float, float]]:
    with open(path, "rb") as f:
        data = f.read()

    shape_type, = struct.unpack("<i", data[32:36])
    if shape_type != 1:
        raise ValueError(
            f"This reader only supports Point shapefiles (type 1); got type {shape_type}"
        )

    points = []
    pos = 100  # end of the 100-byte file header
    n = len(data)
    while pos < n:
        # record header: big-endian record number + content length (in 16-bit words)
        rec_num, content_words = struct.unpack(">ii", data[pos:pos + 8])
        pos += 8
        rec_shape_type, = struct.unpack("<i", data[pos:pos + 4])
        if rec_shape_type == 1:
            x, y = struct.unpack("<dd", data[pos + 4:pos + 20])
            points.append((x, y))
        pos += content_words * 2  # words -> bytes
    return points


def read_point_shapefile(shp_path: str, dbf_path: str | None = None,
                          encoding: str = "utf-8") -> list[Facility]:
    """Read a Point shapefile + its sidecar .dbf into a list of Facility records."""
    if dbf_path is None:
        dbf_path = shp_path.rsplit(".", 1)[0] + ".dbf"

    points = _read_shp_points(shp_path)
    attrs = _read_dbf(dbf_path, encoding=encoding)

    if len(points) != len(attrs):
        raise ValueError(
            f"Geometry/attribute count mismatch: {len(points)} points vs {len(attrs)} dbf rows"
        )

    return [
        Facility(longitude=x, latitude=y, attrs=row)
        for (x, y), row in zip(points, attrs)
    ]


if __name__ == "__main__":
    import sys
    shp = sys.argv[1] if len(sys.argv) > 1 else "base_health_facilities.shp"
    facilities = read_point_shapefile(shp)
    print(f"Read {len(facilities)} facilities")
    if facilities:
        print("Sample record:", facilities[0])
        print("Fields:", list(facilities[0].attrs.keys()))
