#!/usr/bin/env python3
"""Pack a Windows 12 GIF into a compact, frame-at-a-time animation file.

W12A v1 layout (little-endian):
  Header: magic[4], version:u16, width:u16, height:u16, frame_count:u16
  Repeated frame records: duration_ms:u16, compressed_size:u32, W12RLE(RGB bytes)
"""
from __future__ import annotations

import argparse
import struct
from pathlib import Path

from PIL import Image, ImageSequence

HEADER = struct.Struct("<4sHHHH")
FRAME_HEADER = struct.Struct("<HI")
MAGIC = b"W12A"
VERSION = 1
MAX_WIDTH = 1024
MAX_HEIGHT = 768


def pack_frame(data: bytes) -> bytes:
    """Encode RGB bytes with RLE packets of at most 128 bytes."""
    out = bytearray()
    i = 0
    size = len(data)

    while i < size:
        run = 1
        while i + run < size and data[i + run] == data[i] and run < 128:
            run += 1
        if run >= 3:
            out.extend((0x80 | (run - 1), data[i]))
            i += run
            continue

        # Literal packets must never exceed 128 bytes because the high bit
        # marks a repeated-byte packet in the bootloader decoder.
        start = i
        while i < size and i - start < 128:
            next_run = 1
            while (i + next_run < size and data[i + next_run] == data[i]
                    and next_run < 3):
                next_run += 1
            if next_run >= 3:
                break
            take = min(next_run, 128 - (i - start))
            i += take

        literal = data[start:i]
        out.append(len(literal) - 1)
        out.extend(literal)

    return bytes(out)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--c-header", type=Path, help="Also write the packed animation as a C header")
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
                compressed = pack_frame(rgb)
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

    if args.c_header is not None:
        payload = args.output.read_bytes()
        args.c_header.parent.mkdir(parents=True, exist_ok=True)
        with args.c_header.open("w", encoding="utf-8") as header:
            header.write("/* Generated from the Windows 12 boot GIF. Do not edit. */\\n")
            header.write("#ifndef WINDOWS12_BOOT_ANIMATION_DATA_H\\n#define WINDOWS12_BOOT_ANIMATION_DATA_H\\n")
            header.write("#include <stdint.h>\\n")
            header.write("static const uint8_t kWindows12BootAnimationData[] = {\\n")
            for offset in range(0, len(payload), 12):
                chunk = payload[offset:offset + 12]
                header.write("\\t" + ", ".join(f"0x{byte:02x}" for byte in chunk) + ",\\n")
            header.write("};\\n")
            header.write(f"static const unsigned int kWindows12BootAnimationDataSize = {len(payload)};\\n")
            header.write("#endif\\n")
        print(f"C header: {args.c_header} ({len(payload):,} bytes)")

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
