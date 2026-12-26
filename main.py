#!/usr/bin/env python3
"""Wordless Standoff entry: robot vacuum vs. one stubborn sock.

The shipped artwork.jpg is a 1024x1024 wordless western-duel scene on a
living room rug: a cowboy-hatted robot vacuum, side brush hovering like
a gunslinger's hand, faces one bandana-wearing striped sock that stands
its ground while a lint tumbleweed rolls between them.

This program validates the picture against the competition gate (a
whole JPEG, exactly 1024x1024, at most 1 MiB) and writes it atomically
to /output/entry.png, creating the output directory when needed and
verifying the written bytes match the source before reporting success.
"""

import hashlib
import os
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "artwork.jpg")
OUTPUT = "/output/entry.png"
MAX_BYTES = 1_048_576
EXPECTED = (1024, 1024)


def jpeg_size(data):
    """Return (width, height) parsed from a JPEG's start-of-frame marker."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("artwork.jpg is not a JPEG (missing SOI marker)")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG marker stream")
        marker = data[pos + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0 / SOF1 / SOF2
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        if marker == 0xDA:  # start of scan: no SOF found before image data
            break
        segment = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        pos += 2 + segment
    raise ValueError("no start-of-frame marker found in artwork.jpg")


def check_gate(data):
    """Raise SystemExit unless data passes the picture gate."""
    if len(data) > MAX_BYTES:
        raise SystemExit(f"artwork.jpg is {len(data)} bytes, over the 1 MiB gate")
    if not data.endswith(b"\xff\xd9"):
        raise SystemExit("artwork.jpg is truncated (missing EOI marker)")
    size = jpeg_size(data)
    if size != EXPECTED:
        raise SystemExit(f"artwork.jpg is {size[0]}x{size[1]}, expected 1024x1024")
    return size


def write_atomically(path, data):
    """Write data to path via a temp file in the same directory."""
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def main():
    with open(SOURCE, "rb") as fh:
        data = fh.read()
    width, height = check_gate(data)
    write_atomically(OUTPUT, data)
    with open(OUTPUT, "rb") as fh:
        written = fh.read()
    if hashlib.sha256(written).digest() != hashlib.sha256(data).digest():
        raise SystemExit("written entry.png does not match artwork.jpg")
    print(f"wrote {OUTPUT}: {width}x{height} JPEG, {len(data)} bytes, verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
