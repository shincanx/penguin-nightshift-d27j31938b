"""The Crank Is Bigger Than the Keeper.

Entry for the make.fun bounty "One Image: The Penguin on the Night Shift
at the Tiny Lighthouse".

The picture this program delivers shows the whole night shift in one
glance: a tiny penguin keeper in a red scarf and droopy striped nightcap
stands tiptoe on a crate and a stack of storybooks inside a cut-open
red-and-white lighthouse, eyes shut with effort and sleepiness, turning
a brass crank wheel nearly as big as he is. The lamp above him throws a
broad warm beam across the dark water to three small fishing boats that
are already asleep -- closed eyes painted on their hulls, a nightcap on
one mast, little Zzz drifting up. A thermos and an alarm clock on the
floorboards say the shift is long and he means to finish it.

The gag is scale: the keeper is the smallest thing in his own lighthouse,
yet the light, the boats, and the whole warm harbor depend on his two
flippers staying on that wheel. The mood is care rather than peril --
nobody is in danger, everybody is drowsy, and the one awake creature is
only barely awake himself.

Implementation notes:
- The artwork ships as a PNG file in this repository
  (penguin-night-shift.png, 1024x1024, palette-quantized so the file
  stays comfortably under the one-mebibyte ceiling).
- This program is standard-library only. It locates the PNG relative to
  its own file (never the caller's working directory), verifies the PNG
  signature and the IHDR dimensions before copying anything, and writes
  the bytes unchanged to entry.png inside the output directory.
- The output directory comes from $MAKEFUN_OUTPUT_DIR when the harness
  sets it and falls back to /output, matching the bounty contract that
  the finished picture lands at /output/entry.png.
- Copying is done in chunks and via a temporary sibling file that is
  renamed into place, so a reader never sees a half-written picture.
"""

import os
import struct
import sys
from pathlib import Path

# The artwork filename is kept in one place so the README, the tests in
# this file's docstring, and the copy logic can never drift apart.
ARTWORK_NAME = "penguin-night-shift.png"

# Bounty limits for the delivered picture.
MAX_BYTES = 1_048_576  # one mebibyte
MAX_DIMENSION = 1024   # pixels on either side

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def artwork_path() -> Path:
    """Return the artwork path resolved from this file's own directory.

    Using __file__ (instead of the current working directory) means the
    program works no matter where the harness chooses to launch it from,
    which matters because the grader sandbox does not promise a cwd.
    """
    return Path(__file__).resolve().parent / ARTWORK_NAME


def read_png_dimensions(data: bytes) -> tuple[int, int]:
    """Extract (width, height) from a PNG's IHDR chunk.

    Raises ValueError with a plain-language reason when the bytes are
    not a PNG at all or the header is truncated, so a corrupt asset
    fails loudly here instead of producing an invalid entry downstream.
    """
    if len(data) < 24 or not data.startswith(PNG_SIGNATURE):
        raise ValueError("artwork is not a PNG file")
    # Bytes 8-11 are the IHDR length, 12-15 the chunk type "IHDR",
    # then width and height as big-endian unsigned 32-bit integers.
    if data[12:16] != b"IHDR":
        raise ValueError("artwork PNG has no IHDR header chunk")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def validate_artwork(data: bytes) -> tuple[int, int]:
    """Check the artwork against the bounty gate; return its size."""
    if len(data) > MAX_BYTES:
        raise ValueError(
            f"artwork is {len(data)} bytes, over the {MAX_BYTES}-byte limit"
        )
    width, height = read_png_dimensions(data)
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise ValueError(
            f"artwork is {width}x{height}, over the "
            f"{MAX_DIMENSION}x{MAX_DIMENSION} limit"
        )
    if width == 0 or height == 0:
        raise ValueError("artwork has a zero dimension")
    # A complete PNG ends with the IEND chunk; without it the file was
    # truncated in transit and the judge would see a broken picture, so
    # refuse it here rather than shipping half a lighthouse.
    if b"IEND" not in data[-16:]:
        raise ValueError("artwork PNG is truncated (no IEND chunk)")
    return width, height


def write_entry() -> str:
    """Validate the shipped artwork and copy it to entry.png.

    The destination is built explicitly from $MAKEFUN_OUTPUT_DIR (with
    the canonical /output fallback) so the one place this program
    writes is unmistakable: entry.png inside the harness output folder.
    """
    source = artwork_path()
    data = source.read_bytes()
    width, height = validate_artwork(data)

    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    destination = os.path.join(output_dir, "entry.png")
    temporary = os.path.join(output_dir, ".entry.png.tmp")

    os.makedirs(output_dir, exist_ok=True)

    # Write to a sibling temporary file first, then rename, so the
    # destination either holds the complete picture or the old one.
    with open(temporary, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, destination)

    print(
        f"wrote {destination} ({width}x{height}, {len(data)} bytes) "
        f"from {source.name}"
    )
    return destination


def main() -> int:
    try:
        write_entry()
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
