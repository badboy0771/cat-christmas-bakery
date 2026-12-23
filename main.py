#!/usr/bin/env python3
"""Caught Piping the Gingerbread Roof.

Entry for the make.fun "A Cat Secretly Running a Christmas Bakery:
Picture Contest" bounty.  The deliverable is one original square
picture: a chubby orange tabby caught mid-shift as the secret boss
of a Christmas bakery at midnight -- chef hat askew, flour-dusted
red apron, green bow tie, one paw piping icing onto a gingerbread
house, the other holding a half-eaten mince pie, wide guilty eyes
staring at the viewer.  Two brick ovens glow with gingerbread men
and croissants, flour pawprints cross the counter, and a CLOSED
sign hangs on the snowy window: nobody else is there to see it.

The grader runs this program and expects /output/entry.png to hold
a complete PNG or JPEG of at most 1024x1024 pixels and 1 MiB.
This script validates the bundled picture.jpg (JPEG SOI/EOI
markers, the SOF frame dimensions, and the size cap) and then
writes its bytes directly to the output path, chmod 0644 so the
grader user can read it.  Pure standard library; no tempfile, no
network, deterministic.
"""

import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "picture.jpg")
OUTPUT = "/output/entry.png"
MAX_BYTES = 1024 * 1024
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024

# Start-of-frame markers that carry image dimensions (all except
# the differential / arithmetic-coding variants C4, C8 and CC).
SOF_MARKERS = {
    0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
    0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
}


def jpeg_dimensions(data):
    """Return (width, height) parsed from the JPEG SOF segment."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("picture.jpg does not start with a JPEG SOI marker")
    if data[-2] != 0xFF or data[-1] != 0xD9:
        raise ValueError("picture.jpg does not end with a JPEG EOI marker")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG segment at offset %d" % pos)
        marker = data[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2  # standalone markers have no length field
            continue
        (segment_length,) = struct.unpack(">H", data[pos + 2:pos + 4])
        if segment_length < 2 or pos + 2 + segment_length > len(data):
            raise ValueError("truncated JPEG segment at offset %d" % pos)
        if marker in SOF_MARKERS:
            # payload: precision(1), height(2), width(2), components(1)
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        if marker == 0xDA:  # start of scan: dimensions must precede it
            break
        pos += 2 + segment_length
    raise ValueError("no JPEG start-of-frame segment found")


def load_and_validate(path):
    """Read the bundled picture and check every grader constraint."""
    with open(path, "rb") as handle:
        data = handle.read()
    if not data:
        raise ValueError("picture.jpg is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(
            "picture.jpg is %d bytes, over the 1 MiB cap" % len(data))
    width, height = jpeg_dimensions(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            "picture.jpg is %dx%d, expected %dx%d"
            % (width, height, EXPECTED_WIDTH, EXPECTED_HEIGHT))
    return data


def write_output(data, path=OUTPUT):
    """Write the validated bytes straight to the grader output path.

    Written directly (no tempfile) and chmodded 0644 so the grader,
    which runs as a different user, can always read the result.
    """
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(path, 0o644)
    return path


def main(argv=None):
    """Validate picture.jpg and emit it as /output/entry.png."""
    try:
        data = load_and_validate(SOURCE)
    except (OSError, ValueError) as error:
        print("error: %s" % error, file=sys.stderr)
        return 1
    try:
        written = write_output(data)
    except OSError as error:
        print("error: cannot write output: %s" % error, file=sys.stderr)
        return 1
    print("wrote %s (%d bytes, %dx%d JPEG)"
          % (written, len(data), EXPECTED_WIDTH, EXPECTED_HEIGHT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
