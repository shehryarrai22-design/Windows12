#!/usr/bin/env python3
"""Pack a Windows 12 GIF into a compact, frame-at-a-time animation file.

W12A v1 layout (little-endian):
  Header: magic[4], version:u16, width:u16, height:u16, frame_count:u16
  Repeated frame records: duration_ms:u16, compressed_size:u32, zlib(RGB bytes)
"""
from __future__ import annotations

import argparse
import struct
import zlib
from pathlib import Path

from PIL import Image, ImageSequence

HEADER = struct.Struct("<4sHHHH")
FRAME_HEADER = struct.Struct("<HI")
MAGIC = b"W12A"
VERSION = 1
MAX_WIDTH = 1024
MAX_HEIGHT = 768


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    raw_total = 0
    packed_total = HEADER.size
    durations: list[int] = []

    with Image.open(args.source) as gif:
        width, height = gif.size
        frame_count = getattr(gif, "n_frames", 1)
        if not (1 <= width <= MAX_WIDTH and 1 <= height <= MAX_HEIGHT):
            raise SystemExit(f"Unsupported frame dimensions: {width}x{height}")
        if not (1 <= frame_count <= 65535):
            raise SystemExit(f"Unsupported frame count: {frame_count}")

        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("wb") as output:
            output.write(HEADER.pack(MAGIC, VERSION, width, height, frame_count))

            for index, frame in enumerate(ImageSequence.Iterator(gif)):
                if frame.size != (width, height):
                    raise SystemExit(f"Frame {index} has inconsistent dimensions")
                duration = int(frame.info.get("duration", gif.info.get("duration", 100)))
                duration = max(10, min(65535, duration))
                rgb = frame.convert("RGB").tobytes()
                compressed = zlib.compress(rgb, level=9)
                if len(compressed) > 0xFFFFFFFF:
                    raise SystemExit(f"Frame {index} is too large")
                output.write(FRAME_HEADER.pack(duration, len(compressed)))
                output.write(compressed)
                raw_total += len(rgb)
                packed_total += FRAME_HEADER.size + len(compressed)
                durations.append(duration)

    if len(durations) != frame_count:
        raise SystemExit(f"Expected {frame_count} frames, packed {len(durations)}")

    actual_size = args.output.stat().st_size
    if actual_size != packed_total:
        raise SystemExit("Output size verification failed")

    print(f"Packed animation: {args.output}")
    print(f"Format: W12A v{VERSION}")
    print(f"Resolution: {width}x{height}")
    print(f"Frames: {frame_count}")
    print(f"Raw RGB data: {raw_total:,} bytes")
    print(f"Packed file: {actual_size:,} bytes")
    print(f"Compression ratio: {raw_total / actual_size:.2f}:1")
    print(f"Frame durations (ms): min={min(durations)}, max={max(durations)}")


if __name__ == "__main__":
    main()
