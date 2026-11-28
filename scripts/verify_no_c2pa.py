#!/usr/bin/env python3
"""Verify PNG, JPEG, and PDF deliverables for exact dimensions and zero C2PA/JUMB metadata.

Validates real file magic signatures (\x89PNG\r\n\x1a\n, \xff\xd8\xff, %PDF-),
scans ONLY non-pixel metadata (non-IDAT PNG chunks, JPEG APPn/COM segments before SOS,
and PDF bytes outside stream...endstream) for 4-byte C2PA/JUMB markers while reserving
whole-file scans strictly for >= 8-char markers, supports Pillow 14-safe --strip
(Image.new + clean.paste, with stdlib PNG fallback), and exits:
  0 = clean and dimensions/pages match
  1 = C2PA/JUMB metadata flagged
  2 = usage, I/O, or invalid file signature error
  3 = dimension or page-count mismatch
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import zlib
from pathlib import Path
from typing import Any, List, Optional, Sequence, Tuple

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8\xff"
PDF_SIGNATURE = b"%PDF-"

# Short (< 8-char) markers scanned ONLY inside non-pixel metadata chunks/segments
SHORT_C2PA_MARKERS: Tuple[bytes, ...] = (
    b"jumb",
    b"c2pa",
    b"cabx",
    b"c2ma",
    b"c2as",
    b"c2cl",
    b"jumbf",
)

# Long (>= 8-char) markers safe for whole-file scanning without high-entropy false positives
LONG_C2PA_MARKERS: Tuple[bytes, ...] = (
    b"urn:c2pa",
    b"contentcredentials",
    b"cai.contentauthenticity",
    b"c2pa.claim",
    b"c2pa.assertions",
)

# PNG chunk types reserved for C2PA/JUMBF payloads
SUSPICIOUS_PNG_CHUNKS = {b"caBX", b"jumb", b"c2pa"}

PNG_ESSENTIAL_CHUNKS = {
    b"IHDR",
    b"PLTE",
    b"IDAT",
    b"IEND",
    b"tRNS",
    b"gAMA",
    b"sRGB",
    b"pHYs",
}


def _scan_markers(blob: bytes, markers: Sequence[bytes]) -> List[str]:
    lower = blob.lower()
    hits: List[str] = []
    for marker in markers:
        if marker in lower:
            hits.append(marker.decode("ascii"))
    return hits


def inspect_png(data: bytes) -> Tuple[int, int, List[str]]:
    """Parse PNG IHDR dimensions and scan non-IDAT PNG chunks for C2PA/JUMB markers."""
    if len(data) < 24 or not data.startswith(PNG_SIGNATURE):
        raise ValueError("invalid file signature (malformed PNG header)")
    width, height = struct.unpack(">II", data[16:24])

    found: List[str] = []
    offset = 8
    total = len(data)
    while offset + 12 <= total:
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        ctype = data[offset + 4 : offset + 8]
        data_start = offset + 8
        data_end = data_start + length
        if data_end + 4 > total:
            break
        cdata = data[data_start:data_end]
        if ctype != b"IDAT":
            if ctype in SUSPICIOUS_PNG_CHUNKS or ctype.lower() in {b"cabx", b"jumb", b"c2pa"}:
                found.append(f"png_chunk:{ctype.decode('ascii', errors='replace')}")
            chunk_label = ctype.decode("ascii", errors="replace")
            for hit in _scan_markers(cdata, SHORT_C2PA_MARKERS + LONG_C2PA_MARKERS):
                found.append(f"png_meta:{chunk_label}:{hit}")
        offset = data_end + 4
        if ctype == b"IEND":
            if offset < total:
                for hit in _scan_markers(data[offset:], SHORT_C2PA_MARKERS + LONG_C2PA_MARKERS):
                    found.append(f"png_trailing:{hit}")
            break
    return width, height, sorted(set(found))


def inspect_jpeg(data: bytes) -> Tuple[int, int, List[str]]:
    """Parse JPEG SOF dimensions and scan APPn/COM segments before SOS for C2PA/JUMB markers."""
    if len(data) < 4 or not data.startswith(JPEG_SIGNATURE):
        raise ValueError("invalid file signature (malformed JPEG header)")

    width = 0
    height = 0
    found: List[str] = []
    pos = 2
    total = len(data)
    sof_markers = {
        0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
        0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
    }

    while pos + 4 <= total:
        if data[pos] != 0xFF:
            break
        while pos < total and data[pos] == 0xFF:
            pos += 1
        if pos >= total:
            break
        marker = data[pos]
        pos += 1
        if marker in (0xDA, 0xD9):  # SOS or EOI: stop before compressed pixel scan data
            break
        if 0xD0 <= marker <= 0xD8 or marker == 0x01:
            continue
        if pos + 2 > total:
            break
        seg_len = struct.unpack(">H", data[pos : pos + 2])[0]
        if seg_len < 2 or pos + seg_len > total:
            break
        seg_data = data[pos + 2 : pos + seg_len]

        if marker in sof_markers and len(seg_data) >= 5 and width == 0:
            height, width = struct.unpack(">HH", seg_data[1:5])
        elif 0xE0 <= marker <= 0xEF:
            for token in _scan_markers(seg_data, SHORT_C2PA_MARKERS + LONG_C2PA_MARKERS):
                found.append(f"jpeg_app{marker - 0xE0}:{token}")
        elif marker == 0xFE:  # COM comment segment
            for token in _scan_markers(seg_data, SHORT_C2PA_MARKERS + LONG_C2PA_MARKERS):
                found.append(f"jpeg_com:{token}")

        pos += seg_len

    return width, height, sorted(set(found))


def inspect_pdf(data: bytes) -> Tuple[int, int, int, List[str]]:
    """Extract PDF MediaBox dimensions, page count, and scan non-stream bytes for C2PA markers."""
    if not data.startswith(PDF_SIGNATURE):
        raise ValueError("invalid file signature (malformed PDF header)")

    # Strip binary stream payloads so 4-byte markers are scanned only in PDF object/metadata bytes
    non_stream = re.sub(rb"stream\r?\n.*?endstream", b" ", data, flags=re.DOTALL)

    boxes = re.findall(
        rb"/MediaBox\s*\[\s*([0-9.\-]+)\s+([0-9.\-]+)\s+([0-9.\-]+)\s+([0-9.\-]+)\s*\]",
        non_stream,
    )
    if not boxes:
        raise ValueError("No /MediaBox found in PDF")

    x0, y0, x1, y1 = (float(v) for v in boxes[0])
    width = int(round(x1 - x0))
    height = int(round(y1 - y0))

    # Count leaf /Type /Page objects (excluding /Type /Pages)
    page_matches = re.findall(rb"/Type\s*/Page(?![a-zA-Z])", non_stream)
    page_count = len(page_matches) if page_matches else len(boxes)

    found = [
        f"pdf_meta:{hit}"
        for hit in _scan_markers(non_stream, SHORT_C2PA_MARKERS + LONG_C2PA_MARKERS)
    ]
    return width, height, page_count, sorted(set(found))


def scan_long_c2pa_markers(data: bytes) -> List[str]:
    """Scan full file bytes strictly for >= 8-char C2PA / Content Credentials signatures."""
    return sorted(set(_scan_markers(data, LONG_C2PA_MARKERS)))


def strip_png_stdlib(src: Path, dst: Path) -> None:
    """Strip non-essential metadata chunks from a PNG using Python stdlib only."""
    data = src.read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("invalid file signature (expected PNG)")
    out = bytearray(PNG_SIGNATURE)
    pos = 8
    total = len(data)
    while pos + 12 <= total:
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        chunk_type = data[pos + 4 : pos + 8]
        chunk_data_start = pos + 8
        chunk_data_end = chunk_data_start + length
        if chunk_data_end + 4 > total:
            break
        chunk_data = data[chunk_data_start:chunk_data_end]
        if chunk_type in PNG_ESSENTIAL_CHUNKS:
            crc = zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
            out.extend(struct.pack(">I", length))
            out.extend(chunk_type)
            out.extend(chunk_data)
            out.extend(struct.pack(">I", crc))
        pos = chunk_data_end + 4
        if chunk_type == b"IEND":
            break
    dst.write_bytes(bytes(out))


def strip_metadata(src: Path, dst: Path) -> str:
    """Re-export PNG/JPEG cleanly without C2PA/JUMB metadata using Pillow 14-safe paste."""
    data = src.read_bytes()
    if data.startswith(PDF_SIGNATURE):
        raise RuntimeError(
            "PDF stripping is not supported in-place; re-export PDF without metadata."
        )
    if not (data.startswith(PNG_SIGNATURE) or data.startswith(JPEG_SIGNATURE)):
        raise ValueError("invalid file signature for --strip (expected PNG or JPEG)")

    try:
        from PIL import Image  # type: ignore

        with Image.open(src) as img:
            img.load()
            clean = Image.new(img.mode, img.size)
            clean.paste(img)
            fmt = "PNG" if data.startswith(PNG_SIGNATURE) else "JPEG"
            clean.save(dst, format=fmt)
        return "pillow"
    except ImportError:
        if data.startswith(PNG_SIGNATURE):
            strip_png_stdlib(src, dst)
            return "stdlib_png"
        raise RuntimeError("Pillow is not installed; required to strip JPEG metadata.")


def inspect_file(path: Path) -> dict[str, Any]:
    """Validate file magic signature, parse dimensions, and scan for C2PA/JUMB markers."""
    data = path.read_bytes()
    meta_hits: List[str] = []
    pages: Optional[int] = None

    if data.startswith(PNG_SIGNATURE):
        fmt = "PNG"
        width, height, meta_hits = inspect_png(data)
    elif data.startswith(JPEG_SIGNATURE):
        fmt = "JPEG"
        width, height, meta_hits = inspect_jpeg(data)
    elif data.startswith(PDF_SIGNATURE):
        fmt = "PDF"
        width, height, pages, meta_hits = inspect_pdf(data)
    else:
        raise ValueError(
            f"invalid file signature for '{path.name}' "
            "(expected PNG, JPEG, or PDF magic bytes)"
        )

    long_hits = scan_long_c2pa_markers(data)
    all_hits = sorted(set(meta_hits + long_hits))
    return {
        "file": str(path),
        "name": path.name,
        "format": fmt,
        "width": width,
        "height": height,
        "pages": pages,
        "c2pa": len(all_hits) > 0,
        "markers": all_hits,
    }


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Verify exported PNG/JPEG/PDF LinkedIn visuals for valid file signatures, "
            "exact pixel dimensions (exit 3 on mismatch), and absence of C2PA/JUMB "
            "Content Credentials metadata (exit 1 if flagged)."
        )
    )
    parser.add_argument(
        "files",
        nargs="+",
        type=Path,
        help="One or more PNG, JPEG, or PDF files to inspect.",
    )
    parser.add_argument(
        "--expected-width",
        type=int,
        default=None,
        help="Optional required pixel width.",
    )
    parser.add_argument(
        "--expected-height",
        type=int,
        default=None,
        help="Optional required pixel height.",
    )
    parser.add_argument(
        "--expected-pages",
        type=int,
        default=None,
        help="Optional required slide/page count for PDFs.",
    )
    parser.add_argument(
        "--strip",
        action="store_true",
        help="Re-export flagged PNG/JPEG files without C2PA/JUMB metadata (in-place unless --output is set).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional output path when stripping a single file.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit machine-readable JSON output.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.output and len(args.files) != 1:
        print("ERROR: --output can only be used with a single input file.", file=sys.stderr)
        return 2

    results: List[dict[str, Any]] = []
    exit_code = 0

    for idx, file_path in enumerate(args.files):
        if not file_path.is_file():
            print(f"ERROR: file not found: {file_path}", file=sys.stderr)
            return 2

        try:
            res = inspect_file(file_path)
        except (ValueError, OSError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2

        if args.strip and res["c2pa"]:
            target = args.output if args.output else file_path
            try:
                method = strip_metadata(file_path, target)
                res = inspect_file(target)
                res["stripped"] = True
                res["strip_method"] = method
            except Exception as exc:
                print(f"ERROR: strip failed for '{file_path.name}': {exc}", file=sys.stderr)
                return 2

        dim_ok = True
        if args.expected_width is not None and res["width"] != args.expected_width:
            dim_ok = False
        if args.expected_height is not None and res["height"] != args.expected_height:
            dim_ok = False
        if args.expected_pages is not None and res["pages"] != args.expected_pages:
            dim_ok = False
        res["dim_ok"] = dim_ok

        results.append(res)

        if not args.as_json:
            if idx > 0:
                print()
            if res["pages"] is not None:
                line1 = f"file: {res['name']} ({res['format']}, {res['width']}x{res['height']} px, {res['pages']} slides)"
            else:
                line1 = f"file: {res['name']} ({res['format']}, {res['width']}x{res['height']} px)"

            if res["c2pa"]:
                line2 = f"metadata: flagged ({len(res['markers'])} c2pa/jumb markers: {', '.join(res['markers'])})"
            elif not dim_ok:
                line2 = (
                    f"metadata: dimension mismatch (expected "
                    f"{args.expected_width}x{args.expected_height}, pages={args.expected_pages})"
                )
            elif res.get("stripped"):
                line2 = f"metadata: clean (0 c2pa/jumb markers; stripped via {res['strip_method']})"
            else:
                line2 = "metadata: clean (0 c2pa/jumb markers)"

            line3 = f"c2pa={'True' if res['c2pa'] else 'False'}"
            print(line1)
            print(line2)
            print(line3)

        if res["c2pa"]:
            exit_code = 1
        elif not dim_ok and exit_code == 0:
            exit_code = 3

    if args.as_json:
        print(json.dumps(results, indent=2))

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
