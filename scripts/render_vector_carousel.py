#!/usr/bin/env python3
"""Deterministic Illustrator/Photoshop-grade LinkedIn visual renderer.

Renders locked 2026 brand-kit deliverables (carousel-pdf, workflow-card,
metric-card, github-thumb) using pure Pillow vector primitives with zero
Chromium/network dependencies and zero C2PA/JUMB metadata.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:
    print(
        "ERROR: Pillow>=9.1 is required (install with: pip install Pillow).",
        file=sys.stderr,
    )
    raise SystemExit(2)

# Locked 2026 Brand Tokens
BRAND_TOKENS: Dict[str, Any] = {
    "obsidian_deep": (7, 11, 18),           # #070B12
    "obsidian_mid": (14, 23, 38),           # #0E1726
    "obsidian_card": (16, 27, 45),          # #101B2D
    "slate_cyan_speckle": (138, 184, 200),  # #8AB8C8
    "speckle_opacity": 0.15,                # 14% to 16%
    "electric_cyan": (6, 182, 212),         # #06B6D4
    "cyan_teal": (34, 211, 238),            # #22D3EE
    "pure_white": (255, 255, 255),          # #FFFFFF
    "arrow_white_tint": (240, 250, 255),    # #F0FAFF
    "off_white_cream": (232, 228, 220),     # #E8E4DC
    "muted_slate": (148, 163, 184),         # #94A3B8
    "headline_slant_deg": 7.5,
}

CANVAS_SIZES: Dict[str, Tuple[int, int]] = {
    "carousel-pdf": (1080, 1350),
    "workflow-card": (1200, 1200),
    "metric-card": (1080, 1080),
    "github-thumb": (1280, 640),
}

ALLOWED_ICONS: Tuple[str, ...] = (
    "idea",
    "brief",
    "workflow",
    "skills",
    "mcp",
    "audit",
    "live",
)
BANNED_COVER_TERMS: Tuple[str, ...] = (
    "upwork",
    "fiverr",
    "freelancer.com",
)

FONT_ROLES: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "display": {
        "brand": (
            "Gagalin-Regular.otf",
            "Gagalin-Regular.ttf",
            "LilitaOne-Regular.ttf",
        ),
        "fallback": (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        ),
    },
    "label": {
        "brand": (
            "BarlowCondensed-Medium.ttf",
            "BarlowCondensed-SemiBold.ttf",
        ),
        "fallback": (
            "/usr/share/fonts/opentype/urw-base35/NimbusSansNarrow-Bold.otf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf",
        ),
    },
    "body": {
        "brand": (
            "Inter-Regular.ttf",
            "Inter-Medium.ttf",
            "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
            "/usr/share/fonts/opentype/inter/Inter-Medium.otf",
        ),
        "fallback": (
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ),
    },
}

_WARNED_FONT_ROLES: Set[str] = set()
_WARNED_FALLBACK_DRAFT: bool = False


class SpecError(ValueError):
    """User or specification error that exits cleanly with code 2."""


def _is_safe_codepoint(cp: int) -> bool:
    """Allow standard ASCII, Latin-1/Extended-A/B, and safe punctuation only."""
    if cp in (0x09, 0x0A, 0x0D):
        return True
    if 0x0020 <= cp <= 0x007E:
        return True
    if 0x00A0 <= cp <= 0x024F:
        return True
    if 0x2010 <= cp <= 0x2027:
        return True
    if 0x2030 <= cp <= 0x203A:
        return True
    if cp == 0x20AC:
        return True
    return False


def validate_text_glyphs(
    text: str,
    field_name: str,
    font: Optional[ImageFont.FreeTypeFont | ImageFont.ImageFont] = None,
) -> None:
    """Reject emojis, unsupported Unicode blocks, and glyphs that render as tofu."""
    for ch in text:
        cp = ord(ch)
        if cp >= 0x1F000:
            raise SpecError(
                f"Unsupported emoji character U+{cp:04X} in '{field_name}': "
                "emojis are not supported in deterministic vector renders."
            )
        if not _is_safe_codepoint(cp):
            raise SpecError(
                f"Unsupported character '{ch}' (U+{cp:04X}) in '{field_name}': "
                "only safe Latin/ASCII and standard punctuation are allowed."
            )

    if font is not None and isinstance(font, ImageFont.FreeTypeFont):
        try:
            notdef_mask = font.getmask("\ufffd")
            notdef_bytes = bytes(notdef_mask) if notdef_mask.size != (0, 0) else b""
            for ch in set(text):
                if ch.isspace() or ch == "\ufffd":
                    continue
                ch_mask = font.getmask(ch)
                if ch_mask.size == (0, 0) or (
                    notdef_bytes and bytes(ch_mask) == notdef_bytes
                ):
                    raise SpecError(
                        f"Missing glyph '{ch}' (U+{ord(ch):04X}) in loaded font "
                        f"for '{field_name}'."
                    )
        except SpecError:
            raise
        except Exception:
            # Non-FreeType or mask failure falls back to codepoint validation above.
            pass


def validate_spec_glyphs(obj: Any, path: str = "spec") -> None:
    """Recursively validate all string values in a spec for safe glyphs."""
    if isinstance(obj, str):
        validate_text_glyphs(obj, path)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            validate_spec_glyphs(item, f"{path}[{idx}]")
    elif isinstance(obj, dict):
        for key, val in obj.items():
            validate_spec_glyphs(val, f"{path}.{key}")


def validate_icon_name(icon_name: Any, context: str = "icons") -> str:
    """Strictly validate an icon name against the 7-icon allowlist."""
    if not isinstance(icon_name, str) or not icon_name.strip():
        raise SpecError(
            f"Invalid icon value '{icon_name}' in {context}. "
            f"Allowed icons: {', '.join(ALLOWED_ICONS)}."
        )
    normalized = icon_name.strip().lower()
    if normalized not in ALLOWED_ICONS:
        raise SpecError(
            f"Unknown icon '{icon_name}' in {context}. "
            f"Allowed icons: {', '.join(ALLOWED_ICONS)}."
        )
    return normalized


def load_font(
    role: str,
    size: int,
    font_dir: Optional[Path] = None,
    strict_fonts: bool = False,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Resolve brand font first, else emit WARNING on system fallback (or fail if strict)."""
    spec_role = FONT_ROLES[role]
    brand_paths: List[Path] = []
    if font_dir:
        for item in spec_role["brand"]:
            brand_paths.append(font_dir / Path(item).name)
    for item in spec_role["brand"]:
        brand_paths.append(Path(item))

    for path in brand_paths:
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size=size)
            except OSError:
                continue

    if strict_fonts:
        raise SpecError(
            f"Brand font for '{role}' not found (--strict-fonts enabled). "
            "Pass --font-dir containing Gagalin/Lilita One, Barlow Condensed, and Inter."
        )

    fallback_paths: List[Path] = []
    if font_dir:
        for item in spec_role["fallback"]:
            fallback_paths.append(font_dir / Path(item).name)
    for item in spec_role["fallback"]:
        fallback_paths.append(Path(item))

    global _WARNED_FALLBACK_DRAFT
    for path in fallback_paths:
        if path.is_file():
            try:
                font = ImageFont.truetype(str(path), size=size)
                if not _WARNED_FALLBACK_DRAFT:
                    _WARNED_FALLBACK_DRAFT = True
                    print(
                        "WARNING: approximate system-font draft "
                        "(pass --font-dir + --strict-fonts for exact brand typography)",
                        file=sys.stderr,
                    )
                if role not in _WARNED_FONT_ROLES:
                    _WARNED_FONT_ROLES.add(role)
                    print(
                        f"WARNING: using system fallback font ({path.name}) for "
                        f"'{role}' (brand font not installed).",
                        file=sys.stderr,
                    )
                return font
            except OSError:
                continue

    if not _WARNED_FALLBACK_DRAFT:
        _WARNED_FALLBACK_DRAFT = True
        print(
            "WARNING: approximate system-font draft "
            "(pass --font-dir + --strict-fonts for exact brand typography)",
            file=sys.stderr,
        )
    if role not in _WARNED_FONT_ROLES:
        _WARNED_FONT_ROLES.add(role)
        print(
            f"WARNING: using Pillow bitmap default font for '{role}' "
            "(no TrueType fonts found).",
            file=sys.stderr,
        )
    return ImageFont.load_default()


def measure_text_bbox(
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont, text: str
) -> Tuple[int, int, int, int]:
    """Measure rendered text bounding box via getbbox."""
    if not text:
        return (0, 0, 0, 0)
    bbox = font.getbbox(text)
    return (int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3]))


def fit_single_line_font(
    text: str,
    role: str,
    start_size: int,
    min_size: int,
    max_width: int,
    max_height: Optional[int],
    font_dir: Optional[Path],
    strict_fonts: bool,
    field_name: str,
) -> Tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, Tuple[int, int, int, int]]:
    """Auto-scale a single-line font down to min_size using getbbox, or raise SpecError."""
    if not text:
        font = load_font(role, start_size, font_dir, strict_fonts)
        return font, (0, 0, 0, 0)

    size = start_size
    last_w, last_h = 0, 0
    while size >= min_size:
        font = load_font(role, size, font_dir, strict_fonts)
        validate_text_glyphs(text, field_name, font)
        bbox = measure_text_bbox(font, text)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        last_w, last_h = w, h
        if w <= max_width and (max_height is None or h <= max_height):
            return font, bbox
        if size == min_size:
            break
        size = max(min_size, size - 4)

    bounds_desc = f"{max_width}px wide" if max_height is None else f"{max_width}x{max_height}px"
    preview = text if len(text) <= 40 else f"{text[:37]}..."
    raise SpecError(
        f"Text overflow in '{field_name}': '{preview}' measures {last_w}x{last_h}px "
        f"at minimum font size {min_size}px (max allowed: {bounds_desc})."
    )


def create_obsidian_canvas(width: int, height: int, seed: int = 2026) -> Image.Image:
    """Create Deep Obsidian gradient with deterministic Cool Slate Cyan speckle grain."""
    top = BRAND_TOKENS["obsidian_deep"]
    bot = BRAND_TOKENS["obsidian_mid"]
    base = Image.new("RGBA", (width, height), (*top, 255))
    draw = ImageDraw.Draw(base)

    # Vertical obsidian gradient
    for y in range(height):
        t = y / max(1, height - 1)
        r = int(round(top[0] + (bot[0] - top[0]) * t))
        g = int(round(top[1] + (bot[1] - top[1]) * t))
        b = int(round(top[2] + (bot[2] - top[2]) * t))
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

    # Subtle ambient cyan glow in top-right quadrant for tonal depth
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    cx, cy = int(width * 0.78), int(height * 0.16)
    max_r = int(max(width, height) * 0.45)
    ec = BRAND_TOKENS["electric_cyan"]
    for step in range(12, 0, -1):
        rad = int(max_r * (step / 12.0))
        alpha = int(round(11 * (1.0 - step / 13.0)))
        gdraw.ellipse(
            [cx - rad, cy - rad, cx + rad, cy + rad],
            fill=(ec[0], ec[1], ec[2], max(1, alpha)),
        )
    base = Image.alpha_composite(base, glow)

    # Deterministic Cool Slate Cyan (#8AB8C8) speckle layer at ~15% opacity
    speckle_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(speckle_layer)
    rng = random.Random(seed)
    sc = BRAND_TOKENS["slate_cyan_speckle"]
    count = int(width * height * 0.0042)
    for _ in range(count):
        x = rng.randint(0, width - 1)
        y = rng.randint(0, height - 1)
        a = rng.randint(36, 41)  # 14% to 16% opacity across all particle classes
        roll = rng.random()
        if roll < 0.75:
            sdraw.point((x, y), fill=(sc[0], sc[1], sc[2], a))
        elif roll < 0.95:
            sdraw.ellipse([x, y, x + 1, y + 1], fill=(sc[0], sc[1], sc[2], a))
        else:
            sdraw.ellipse([x, y, x + 2, y + 2], fill=(sc[0], sc[1], sc[2], a))

    return Image.alpha_composite(base, speckle_layer)


def draw_dot_matrix(
    canvas: Image.Image, cols: int = 7, rows: int = 5, margin: int = 84
) -> Image.Image:
    """Draw cyan-teal bottom-left geometric dot matrix anchored strictly inside safe margin."""
    width, height = canvas.size
    scale = 2
    overlay = Image.new("RGBA", (width * scale, height * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    origin_x = margin * scale
    origin_y = (height - margin) * scale
    pitch = 18 * scale
    radius = int(round(2.6 * scale))
    max_diag = cols + rows - 4
    c_teal = BRAND_TOKENS["cyan_teal"]
    c_elec = BRAND_TOKENS["electric_cyan"]

    for r in range(rows):
        for c in range(cols):
            diag = r + c
            if diag > max_diag:
                continue
            t = diag / max(1, max_diag)
            col_rgb = (
                int(round(c_teal[0] + (c_elec[0] - c_teal[0]) * t)),
                int(round(c_teal[1] + (c_elec[1] - c_teal[1]) * t)),
                int(round(c_teal[2] + (c_elec[2] - c_teal[2]) * t)),
            )
            alpha = int(round(195 - 165 * t))
            cx = origin_x + c * pitch
            cy = origin_y - r * pitch
            draw.ellipse(
                [cx - radius, cy - radius, cx + radius, cy + radius],
                fill=(*col_rgb, alpha),
            )

    down = overlay.resize((width, height), Image.Resampling.LANCZOS)
    return Image.alpha_composite(canvas, down)


def wrap_text(
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
) -> List[str]:
    """Wrap text cleanly within max_width pixels using getbbox."""
    words = text.split()
    if not words:
        return []
    lines: List[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        bbox = measure_text_bbox(font, candidate)
        if (bbox[2] - bbox[0]) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def render_distressed_headline(
    text: str,
    max_width: int,
    font_size: int,
    seed: int = 2026,
    font_dir: Optional[Path] = None,
    strict_fonts: bool = False,
    max_height: Optional[int] = None,
    field_name: str = "headline",
) -> Image.Image:
    """Render bold 7.5-degree slanted uppercase white headline with fit guardrails."""
    upper = text.strip().upper()
    if not upper:
        raise SpecError(f"'{field_name}' cannot be empty.")

    target_w = int(max_width * 0.90)
    min_size = max(34, int(font_size * 0.58))

    chosen_font: Optional[ImageFont.FreeTypeFont | ImageFont.ImageFont] = None
    chosen_lines: List[str] = []
    chosen_size = font_size
    last_reason = ""

    size = font_size
    while size >= min_size:
        font = load_font("display", size=size, font_dir=font_dir, strict_fonts=strict_fonts)
        validate_text_glyphs(upper, field_name, font)
        lines = wrap_text(upper, font, target_w)
        line_widths = [measure_text_bbox(font, ln)[2] - measure_text_bbox(font, ln)[0] for ln in lines]
        line_heights = [measure_text_bbox(font, ln)[3] - measure_text_bbox(font, ln)[1] for ln in lines]

        widest = max(line_widths, default=0)
        pad = 24
        line_gap = max(10, int(size * 0.18))
        box_w = widest + pad * 2
        box_h = sum(line_heights) + line_gap * max(0, len(lines) - 1) + pad * 2

        # Estimate rotated bounding box dimensions for 7.5 degrees
        import math

        rad = math.radians(BRAND_TOKENS["headline_slant_deg"])
        rot_w = int(math.ceil(box_w * math.cos(rad) + box_h * math.sin(rad)))
        rot_h = int(math.ceil(box_w * math.sin(rad) + box_h * math.cos(rad)))

        if widest <= target_w and len(lines) <= 3 and (rot_w + 4) <= max_width and (
            max_height is None or (rot_h + 4) <= max_height
        ):
            chosen_font = font
            chosen_lines = lines
            chosen_size = size
            break

        last_reason = (
            f"lines={len(lines)}, widest={widest}px (max {target_w}px), "
            f"rotated={rot_w}x{rot_h}px (max {max_width}x{max_height or 'unbounded'}px)"
        )
        if size == min_size:
            break
        size = max(min_size, size - 4)

    if chosen_font is None:
        raise SpecError(
            f"Headline overflow in '{field_name}': text does not fit safe bounds "
            f"or would crowd subtitle even at {min_size}px ({last_reason}). "
            "Shorten headline text."
        )

    line_heights = []
    line_widths = []
    for line in chosen_lines:
        bbox = measure_text_bbox(chosen_font, line)
        line_widths.append(bbox[2] - bbox[0])
        line_heights.append(bbox[3] - bbox[1])

    pad = 24
    line_gap = max(10, int(chosen_size * 0.18))
    box_w = max(line_widths, default=100) + pad * 2
    box_h = sum(line_heights) + line_gap * max(0, len(chosen_lines) - 1) + pad * 2

    layer = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    ldraw = ImageDraw.Draw(layer)
    y_cursor = pad
    white = (*BRAND_TOKENS["pure_white"], 255)
    for line, lh in zip(chosen_lines, line_heights):
        bbox = measure_text_bbox(chosen_font, line)
        ldraw.text((pad - bbox[0], y_cursor - bbox[1]), line, font=chosen_font, fill=white)
        y_cursor += lh + line_gap

    # Punch deterministic dark obsidian ink speckles inside opaque white glyphs
    pixels = layer.load()
    rng = random.Random(seed + 101)
    ink = BRAND_TOKENS["obsidian_deep"]
    for y in range(1, box_h - 1):
        for x in range(1, box_w - 1):
            r, g, b, a = pixels[x, y]
            if a > 210 and rng.random() < 0.068:
                blend = 0.72
                nr = int(round(r * (1 - blend) + ink[0] * blend))
                ng = int(round(g * (1 - blend) + ink[1] * blend))
                nb = int(round(b * (1 - blend) + ink[2] * blend))
                pixels[x, y] = (nr, ng, nb, a)

    rotated = layer.rotate(
        BRAND_TOKENS["headline_slant_deg"],
        resample=Image.Resampling.BICUBIC,
        expand=True,
    )
    if rotated.width > max_width or (max_height is not None and rotated.height > max_height):
        raise SpecError(
            f"Headline overflow in '{field_name}': rotated headline "
            f"({rotated.width}x{rotated.height}px) exceeds safe bounds "
            f"({max_width}x{max_height or 'unbounded'}px)."
        )
    return rotated


def compute_icon_row_layout(
    num_icons: int,
    x_start: int,
    usable_width: int,
    box_size: int,
) -> Dict[str, Any]:
    """Compute uniform square bounding boxes, constant pitch, and equal-gap arrows."""
    if num_icons < 1:
        raise SpecError("Icon row must contain at least 1 icon.")
    if num_icons > len(ALLOWED_ICONS):
        raise SpecError(
            f"Icon row supports at most {len(ALLOWED_ICONS)} icons (got {num_icons})."
        )
    if num_icons == 1:
        bx = x_start + (usable_width - box_size) // 2
        return {"boxes": [bx], "arrows": [], "pitch": usable_width, "gap": 0, "box_size": box_size}

    max_box = int((usable_width - (num_icons - 1) * 28) / num_icons)
    s = min(box_size, max(44, max_box))
    connector = (usable_width - num_icons * s) / float(num_icons - 1)
    arrow_len = max(16.0, connector * 0.48)
    gap = (connector - arrow_len) / 2.0
    pitch = s + connector

    boxes: List[float] = [x_start + i * pitch for i in range(num_icons)]
    arrows: List[Tuple[float, float]] = []
    for i in range(num_icons - 1):
        ax1 = boxes[i] + s + gap
        ax2 = ax1 + arrow_len
        arrows.append((ax1, ax2))

    return {
        "boxes": boxes,
        "arrows": arrows,
        "pitch": round(pitch, 2),
        "gap": round(gap, 2),
        "box_size": s,
    }


def draw_vector_icon(icon_name: str, box_size: int) -> Image.Image:
    """Render one of the 7 uniform vector icons inside a square bounding box (2x AA)."""
    name = validate_icon_name(icon_name)

    scale = 2
    s = box_size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    card_bg = (*BRAND_TOKENS["obsidian_card"], 235)
    border = (*BRAND_TOKENS["electric_cyan"], 215)
    white = (*BRAND_TOKENS["pure_white"], 255)
    soft_white = (*BRAND_TOKENS["arrow_white_tint"], 255)
    sw = max(3, int(round(s * 0.042)))
    rad = int(round(s * 0.18))

    # Uniform square bounding box
    draw.rounded_rectangle(
        [sw, sw, s - sw, s - sw], radius=rad, fill=card_bg, outline=border, width=sw
    )

    def pt(nx: float, ny: float) -> Tuple[int, int]:
        return (int(round(nx * s)), int(round(ny * s)))

    if name == "idea":
        draw.ellipse([*pt(0.32, 0.24), *pt(0.68, 0.60)], outline=white, width=sw)
        draw.line([pt(0.41, 0.62), pt(0.59, 0.62)], fill=white, width=sw)
        draw.line([pt(0.42, 0.71), pt(0.58, 0.71)], fill=soft_white, width=sw)
        draw.line([pt(0.45, 0.79), pt(0.55, 0.79)], fill=soft_white, width=sw)
        draw.line([pt(0.50, 0.13), pt(0.50, 0.19)], fill=soft_white, width=sw)
        draw.line([pt(0.24, 0.24), pt(0.29, 0.29)], fill=soft_white, width=sw)
        draw.line([pt(0.76, 0.24), pt(0.71, 0.29)], fill=soft_white, width=sw)
    elif name == "brief":
        draw.rounded_rectangle(
            [*pt(0.26, 0.19), *pt(0.74, 0.81)],
            radius=int(s * 0.06),
            outline=white,
            width=sw,
        )
        draw.line([pt(0.36, 0.36), pt(0.64, 0.36)], fill=soft_white, width=sw)
        draw.line([pt(0.36, 0.50), pt(0.64, 0.50)], fill=white, width=sw)
        draw.line([pt(0.36, 0.64), pt(0.56, 0.64)], fill=white, width=sw)
    elif name == "workflow":
        r_node = int(s * 0.085)
        nodes = [pt(0.28, 0.32), pt(0.72, 0.32), pt(0.50, 0.70)]
        draw.line([nodes[0], nodes[1]], fill=soft_white, width=sw)
        draw.line([nodes[0], nodes[2]], fill=soft_white, width=sw)
        draw.line([nodes[1], nodes[2]], fill=soft_white, width=sw)
        for nx, ny in nodes:
            draw.rounded_rectangle(
                [nx - r_node, ny - r_node, nx + r_node, ny + r_node],
                radius=int(s * 0.03),
                fill=card_bg,
                outline=white,
                width=sw,
            )
    elif name == "skills":
        top_poly = [pt(0.50, 0.20), pt(0.77, 0.36), pt(0.50, 0.52), pt(0.23, 0.36)]
        draw.polygon(top_poly, outline=white, width=sw)
        draw.line([pt(0.23, 0.52), pt(0.50, 0.68), pt(0.77, 0.52)], fill=soft_white, width=sw)
        draw.line([pt(0.23, 0.65), pt(0.50, 0.81), pt(0.77, 0.65)], fill=white, width=sw)
    elif name == "mcp":
        hub = pt(0.50, 0.50)
        spokes = [pt(0.50, 0.22), pt(0.24, 0.70), pt(0.76, 0.70)]
        for sp in spokes:
            draw.line([hub, sp], fill=soft_white, width=sw)
        r_hub = int(s * 0.10)
        draw.ellipse(
            [hub[0] - r_hub, hub[1] - r_hub, hub[0] + r_hub, hub[1] + r_hub],
            fill=card_bg,
            outline=white,
            width=sw,
        )
        r_sp = int(s * 0.065)
        for sp in spokes:
            draw.ellipse(
                [sp[0] - r_sp, sp[1] - r_sp, sp[0] + r_sp, sp[1] + r_sp],
                fill=card_bg,
                outline=white,
                width=sw,
            )
    elif name == "audit":
        shield = [
            pt(0.50, 0.18),
            pt(0.76, 0.28),
            pt(0.73, 0.58),
            pt(0.50, 0.82),
            pt(0.27, 0.58),
            pt(0.24, 0.28),
        ]
        draw.polygon(shield, outline=white, width=sw)
        draw.line([pt(0.37, 0.50), pt(0.47, 0.60), pt(0.65, 0.39)], fill=soft_white, width=sw)
    elif name == "live":
        center = pt(0.50, 0.50)
        for frac, col in ((0.30, soft_white), (0.19, white)):
            rr = int(s * frac)
            draw.ellipse(
                [center[0] - rr, center[1] - rr, center[0] + rr, center[1] + rr],
                outline=col,
                width=sw,
            )
        rc = int(s * 0.08)
        draw.ellipse(
            [center[0] - rc, center[1] - rc, center[0] + rc, center[1] + rc],
            fill=white,
        )

    return img.resize((box_size, box_size), Image.Resampling.LANCZOS)


def draw_icon_row(
    canvas: Image.Image,
    icons: Sequence[str],
    x_start: int,
    y_top: int,
    usable_width: int,
    box_size: int,
    labels: Optional[Sequence[str]] = None,
    font_dir: Optional[Path] = None,
    strict_fonts: bool = False,
) -> Tuple[Image.Image, Dict[str, Any]]:
    """Composite a uniform square icon row with equal-gap #F0FAFF arrows and cyan glow."""
    if not isinstance(icons, (list, tuple)):
        raise SpecError("Icon list must be a JSON array.")
    validated_icons = [validate_icon_name(ic, "icons") for ic in icons]

    layout = compute_icon_row_layout(len(validated_icons), x_start, usable_width, box_size)
    s = layout["box_size"]
    cy = y_top + s // 2

    # Arrow under-glow layer (#06B6D4)
    glow_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow_layer)
    ec = (*BRAND_TOKENS["electric_cyan"], 210)
    for ax1, ax2 in layout["arrows"]:
        head = max(8, int(round((ax2 - ax1) * 0.28)))
        gdraw.line([(ax1, cy), (ax2 - 2, cy)], fill=ec, width=7)
        gdraw.line(
            [(ax2 - head, cy - head), (ax2, cy), (ax2 - head, cy + head)],
            fill=ec,
            width=7,
        )
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=4))
    canvas = Image.alpha_composite(canvas, glow_layer)

    # Crisp arrow foreground (#F0FAFF)
    fg = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    fdraw = ImageDraw.Draw(fg)
    aw = (*BRAND_TOKENS["arrow_white_tint"], 255)
    for ax1, ax2 in layout["arrows"]:
        head = max(7, int(round((ax2 - ax1) * 0.26)))
        fdraw.line([(ax1, cy), (ax2 - 1, cy)], fill=aw, width=3)
        fdraw.line(
            [(ax2 - head, cy - head), (ax2, cy), (ax2 - head, cy + head)],
            fill=aw,
            width=3,
        )

    # Paste uniform icons + centered stage labels with width guardrails
    max_label_w = int(max(s + 24, layout["pitch"] - 10))
    base_lbl_size = max(16, int(s * 0.22))
    cream = (*BRAND_TOKENS["off_white_cream"], 255)
    for idx, (icon_name, bx) in enumerate(zip(validated_icons, layout["boxes"])):
        icon_img = draw_vector_icon(icon_name, s)
        fg.alpha_composite(icon_img, (int(round(bx)), y_top))
        label_text = (
            str(labels[idx]).strip().upper()
            if labels and idx < len(labels)
            else icon_name.upper()
        )
        lbl_font, bbox = fit_single_line_font(
            label_text,
            role="label",
            start_size=base_lbl_size,
            min_size=12,
            max_width=max_label_w,
            max_height=34,
            font_dir=font_dir,
            strict_fonts=strict_fonts,
            field_name=f"icon_label[{idx}]",
        )
        tw = bbox[2] - bbox[0]
        tx = int(round(bx + (s - tw) / 2.0))
        tx = max(12, min(tx, canvas.width - tw - 12))
        fdraw.text((tx, y_top + s + 12), label_text, font=lbl_font, fill=cream)

    return Image.alpha_composite(canvas, fg), layout


def draw_badge(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    max_width: int,
    start_size: int,
    font_dir: Optional[Path],
    strict_fonts: bool,
    fill_rgb: Tuple[int, int, int],
    text_rgb: Tuple[int, int, int],
    outline_rgb: Optional[Tuple[int, int, int]] = None,
    field_name: str = "badge",
) -> int:
    """Draw a crisp rounded pill badge with fit guardrails and return right-edge x."""
    upper = text.strip().upper()
    px, py = 20, 10
    font, bbox = fit_single_line_font(
        upper,
        role="label",
        start_size=start_size,
        min_size=14,
        max_width=max(60, max_width - px * 2),
        max_height=42,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
        field_name=field_name,
    )
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    rect = [x, y, x + tw + px * 2, y + th + py * 2]
    draw.rounded_rectangle(
        rect,
        radius=10,
        fill=(*fill_rgb, 245),
        outline=(*outline_rgb, 255) if outline_rgb else None,
        width=2 if outline_rgb else 0,
    )
    draw.text(
        (x + px - bbox[0], y + py - bbox[1]),
        upper,
        font=font,
        fill=(*text_rgb, 255),
    )
    return rect[2]


def normalize_hygiene_text(text: str) -> str:
    """Normalize Unicode dashes and collapse whitespace before cover hygiene checks."""
    normalized = re.sub(r"[\u2010-\u2015\u2212]", "-", text)
    normalized = re.sub(r"\s+", " ", normalized).strip().lower()
    return normalized


def _collect_spec_strings(obj: Any, path: str = "") -> List[Tuple[str, str]]:
    """Recursively collect every (field_path, string_value) pair in a JSON spec."""
    collected: List[Tuple[str, str]] = []
    if isinstance(obj, str):
        collected.append((path or "spec", obj))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            collected.extend(_collect_spec_strings(item, f"{path}[{idx}]"))
    elif isinstance(obj, dict):
        for key, val in obj.items():
            child_path = f"{path}.{key}" if path else str(key)
            collected.extend(_collect_spec_strings(val, child_path))
    return collected


def enforce_cover_hygiene(
    spec: Dict[str, Any],
    mode: str = "",
    extra_banned_terms: Optional[Sequence[str]] = None,
) -> None:
    """Recursively reject banned personal names/handles or legacy freelance terms across entire spec."""
    _ = mode
    banned: List[str] = list(BANNED_COVER_TERMS)
    if extra_banned_terms:
        for raw_term in extra_banned_terms:
            norm_term = normalize_hygiene_text(str(raw_term))
            if norm_term and norm_term not in banned:
                banned.append(norm_term)
    for field_name, raw_val in _collect_spec_strings(spec):
        cleaned = normalize_hygiene_text(raw_val)
        for term in banned:
            if term in cleaned:
                raise SpecError(
                    f"Cover hygiene violation in '{field_name}': "
                    f"banned term '{term}' detected in spec text."
                )


def render_carousel_pdf(
    spec: Dict[str, Any],
    output_path: Path,
    seed: int,
    font_dir: Optional[Path],
    strict_fonts: bool = False,
    expected_total_slides: Optional[int] = None,
    banned_terms: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Render 5 to 8 slide 1080x1350 LinkedIn carousel PDF with zero C2PA metadata."""
    validate_spec_glyphs(spec)
    enforce_cover_hygiene(spec, "carousel-pdf", extra_banned_terms=banned_terms)
    width, height = CANVAS_SIZES["carousel-pdf"]
    margin = 84
    usable_w = width - margin * 2

    cover = spec.get("cover")
    closing = spec.get("closing")
    if "body_slides" in spec and "slides" in spec:
        raise SpecError(
            "carousel-pdf spec cannot specify both 'body_slides' and 'slides'; "
            "use 'body_slides'."
        )
    body_slides = spec["body_slides"] if "body_slides" in spec else spec.get("slides")

    if not isinstance(cover, dict) or not isinstance(closing, dict) or not isinstance(body_slides, list):
        raise SpecError(
            "carousel-pdf spec requires 'cover' (object), 'body_slides' (array; "
            "'slides' accepted as alias), and 'closing' (object)."
        )

    total_slides = 1 + len(body_slides) + 1
    if not (5 <= total_slides <= 8):
        raise SpecError(
            f"carousel-pdf requires 5 to 8 total slides (got {total_slides}: "
            f"1 cover + {len(body_slides)} body_slides + 1 closing)."
        )
    if expected_total_slides is not None and total_slides != expected_total_slides:
        raise SpecError(
            f"Slide count mismatch: --total-slides {expected_total_slides} expected, "
            f"but spec produces {total_slides} slides "
            f"(1 cover + {len(body_slides)} body_slides + 1 closing)."
        )

    body_font = load_font("body", 32, font_dir, strict_fonts)
    bullet_font = load_font("body", 28, font_dir, strict_fonts)
    footer_font = load_font("label", 22, font_dir, strict_fonts)

    pages: List[Image.Image] = []
    kicker = str(spec.get("kicker", "AGENTIC AI SYSTEMS")).strip().upper()
    kicker_font, _ = fit_single_line_font(
        kicker,
        role="label",
        start_size=26,
        min_size=16,
        max_width=usable_w,
        max_height=36,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
        field_name="kicker",
    )

    # Slide 1: Cover
    img = create_obsidian_canvas(width, height, seed=seed)
    img = draw_dot_matrix(img, cols=7, rows=5, margin=margin)
    draw = ImageDraw.Draw(img)

    draw.text((margin, 92), kicker, font=kicker_font, fill=(*BRAND_TOKENS["cyan_teal"], 255))
    if cover.get("badge"):
        draw_badge(
            draw,
            margin,
            142,
            str(cover["badge"]),
            usable_w,
            22,
            font_dir,
            strict_fonts,
            BRAND_TOKENS["off_white_cream"],
            BRAND_TOKENS["obsidian_deep"],
            field_name="cover.badge",
        )

    headline_img = render_distressed_headline(
        str(cover.get("headline", "SYSTEM BLUEPRINT")),
        max_width=usable_w,
        font_size=82,
        seed=seed,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
        max_height=430,
        field_name="cover.headline",
    )
    img.alpha_composite(headline_img, (margin, 236))

    sub_y = 236 + headline_img.height + 36
    draw = ImageDraw.Draw(img)
    sub_text = str(cover.get("subtitle", ""))
    validate_text_glyphs(sub_text, "cover.subtitle", body_font)
    for line in wrap_text(sub_text, body_font, usable_w):
        if sub_y + 46 > 830:
            raise SpecError("cover.subtitle overflows into icon row; shorten subtitle text.")
        draw.text((margin, sub_y), line, font=body_font, fill=(*BRAND_TOKENS["off_white_cream"], 255))
        sub_y += 46

    cover_icons = cover.get("icons", list(ALLOWED_ICONS))
    icon_y = max(sub_y + 56, 860)
    img, _ = draw_icon_row(
        img,
        cover_icons,
        margin,
        icon_y,
        usable_w,
        box_size=92,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
    )

    draw = ImageDraw.Draw(img)
    draw.line(
        [(margin, height - 110), (width - margin, height - 110)],
        fill=(*BRAND_TOKENS["electric_cyan"], 120),
        width=2,
    )
    draw.text(
        (width - margin - 130, height - 86),
        f"01 / 0{total_slides}",
        font=footer_font,
        fill=(*BRAND_TOKENS["muted_slate"], 255),
    )
    pages.append(img.convert("RGB"))

    # Middle body slides
    for idx, slide in enumerate(body_slides, start=2):
        if not isinstance(slide, dict):
            raise SpecError(f"body_slides[{idx - 2}] must be a JSON object.")
        img = create_obsidian_canvas(width, height, seed=seed + idx * 17)
        img = draw_dot_matrix(img, cols=7, rows=5, margin=margin)
        draw = ImageDraw.Draw(img)

        tag = str(slide.get("tag", f"STAGE 0{idx - 1}"))
        draw_badge(
            draw,
            margin,
            90,
            tag,
            usable_w,
            22,
            font_dir,
            strict_fonts,
            BRAND_TOKENS["obsidian_card"],
            BRAND_TOKENS["cyan_teal"],
            outline_rgb=BRAND_TOKENS["electric_cyan"],
            field_name=f"body_slides[{idx - 2}].tag",
        )

        hl = render_distressed_headline(
            str(slide.get("headline", f"STEP {idx - 1}")),
            max_width=usable_w,
            font_size=68,
            seed=seed + idx,
            font_dir=font_dir,
            strict_fonts=strict_fonts,
            max_height=340,
            field_name=f"body_slides[{idx - 2}].headline",
        )
        img.alpha_composite(hl, (margin, 168))

        cur_y = 168 + hl.height + 28
        draw = ImageDraw.Draw(img)
        if slide.get("body"):
            body_text = str(slide["body"])
            validate_text_glyphs(body_text, f"body_slides[{idx - 2}].body", body_font)
            for line in wrap_text(body_text, body_font, usable_w):
                draw.text(
                    (margin, cur_y),
                    line,
                    font=body_font,
                    fill=(*BRAND_TOKENS["off_white_cream"], 255),
                )
                cur_y += 44
            cur_y += 24

        bullets = slide.get("bullets", [])
        if bullets:
            card_top = cur_y
            wrapped_bullets = []
            for b_idx, b in enumerate(bullets):
                b_str = str(b)
                validate_text_glyphs(
                    b_str, f"body_slides[{idx - 2}].bullets[{b_idx}]", bullet_font
                )
                wrapped_bullets.append(wrap_text(b_str, bullet_font, usable_w - 76))
            card_h = 34 + sum(len(wb) * 38 + 20 for wb in wrapped_bullets)
            max_bottom = 910 if slide.get("icons") else height - 140
            if card_top + card_h > max_bottom:
                raise SpecError(
                    f"body_slides[{idx - 2}] content overflows vertical safe area "
                    f"({card_top + card_h}px > {max_bottom}px). Shorten body or bullets."
                )
            draw.rounded_rectangle(
                [margin, card_top, width - margin, card_top + card_h],
                radius=18,
                fill=(*BRAND_TOKENS["obsidian_card"], 235),
                outline=(*BRAND_TOKENS["electric_cyan"], 160),
                width=2,
            )
            by = card_top + 28
            for wb in wrapped_bullets:
                draw.ellipse(
                    [margin + 24, by + 11, margin + 36, by + 23],
                    fill=(*BRAND_TOKENS["cyan_teal"], 255),
                )
                for line in wb:
                    draw.text(
                        (margin + 52, by),
                        line,
                        font=bullet_font,
                        fill=(*BRAND_TOKENS["arrow_white_tint"], 255),
                    )
                    by += 38
                by += 20
            cur_y = card_top + card_h + 36

        if slide.get("icons"):
            icon_y = min(max(cur_y + 12, 920), 1020)
            img, _ = draw_icon_row(
                img,
                slide["icons"],
                margin,
                icon_y,
                usable_w,
                box_size=92,
                font_dir=font_dir,
                strict_fonts=strict_fonts,
            )

        draw = ImageDraw.Draw(img)
        prog_w = int(usable_w * (idx / float(total_slides)))
        draw.rectangle(
            [margin, height - 110, width - margin, height - 104],
            fill=(*BRAND_TOKENS["obsidian_card"], 255),
        )
        draw.rectangle(
            [margin, height - 110, margin + prog_w, height - 104],
            fill=(*BRAND_TOKENS["cyan_teal"], 255),
        )
        draw.text(
            (width - margin - 130, height - 86),
            f"0{idx} / 0{total_slides}",
            font=footer_font,
            fill=(*BRAND_TOKENS["muted_slate"], 255),
        )
        pages.append(img.convert("RGB"))

    # Final slide: Closing CTA
    img = create_obsidian_canvas(width, height, seed=seed + 999)
    img = draw_dot_matrix(img, cols=7, rows=5, margin=margin)
    draw = ImageDraw.Draw(img)
    draw_badge(
        draw,
        margin,
        96,
        str(closing.get("tag", "NEXT STEP")),
        usable_w,
        22,
        font_dir,
        strict_fonts,
        BRAND_TOKENS["off_white_cream"],
        BRAND_TOKENS["obsidian_deep"],
        field_name="closing.tag",
    )
    hl = render_distressed_headline(
        str(closing.get("headline", "BUILD RELIABLE SYSTEMS")),
        max_width=usable_w,
        font_size=74,
        seed=seed + 999,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
        max_height=360,
        field_name="closing.headline",
    )
    img.alpha_composite(hl, (margin, 180))

    cur_y = 180 + hl.height + 34
    draw = ImageDraw.Draw(img)
    closing_body = str(closing.get("body", ""))
    validate_text_glyphs(closing_body, "closing.body", body_font)
    for line in wrap_text(closing_body, body_font, usable_w):
        draw.text(
            (margin, cur_y),
            line,
            font=body_font,
            fill=(*BRAND_TOKENS["off_white_cream"], 255),
        )
        cur_y += 46

    cur_y += 28
    cta_y = height - 250
    for b_idx, b in enumerate(closing.get("bullets", [])):
        b_str = str(b)
        validate_text_glyphs(b_str, f"closing.bullets[{b_idx}]", bullet_font)
        draw.ellipse(
            [margin + 8, cur_y + 12, margin + 20, cur_y + 24],
            fill=(*BRAND_TOKENS["cyan_teal"], 255),
        )
        for line in wrap_text(b_str, bullet_font, usable_w - 40):
            if cur_y + 38 > cta_y - 24:
                raise SpecError("closing bullets overflow into CTA button; shorten closing copy.")
            draw.text(
                (margin + 36, cur_y),
                line,
                font=bullet_font,
                fill=(*BRAND_TOKENS["arrow_white_tint"], 255),
            )
            cur_y += 38
        cur_y += 16

    cta_text = str(closing.get("cta", "SAVE THIS BLUEPRINT")).strip().upper()
    cta_font, cb = fit_single_line_font(
        cta_text,
        role="label",
        start_size=26,
        min_size=16,
        max_width=usable_w - 48,
        max_height=54,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
        field_name="closing.cta",
    )
    draw.rounded_rectangle(
        [margin, cta_y, width - margin, cta_y + 84],
        radius=14,
        fill=(*BRAND_TOKENS["electric_cyan"], 255),
    )
    draw.text(
        (
            margin + (usable_w - (cb[2] - cb[0])) // 2,
            cta_y + (84 - (cb[3] - cb[1])) // 2 - cb[1],
        ),
        cta_text,
        font=cta_font,
        fill=(*BRAND_TOKENS["obsidian_deep"], 255),
    )
    draw.text(
        (width - margin - 130, height - 86),
        f"0{total_slides} / 0{total_slides}",
        font=footer_font,
        fill=(*BRAND_TOKENS["muted_slate"], 255),
    )
    pages.append(img.convert("RGB"))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    # 72 DPI ensures PDF MediaBox equals exact 1080 x 1350 pt (1:1 pixel match)
    pages[0].save(
        output_path,
        format="PDF",
        save_all=True,
        append_images=pages[1:],
        resolution=72.0,
        quality=95,
        subsampling=0,
    )
    return {"mode": "carousel-pdf", "width": width, "height": height, "pages": total_slides}


def render_workflow_card(
    spec: Dict[str, Any],
    output_path: Path,
    seed: int,
    font_dir: Optional[Path],
    strict_fonts: bool = False,
    banned_terms: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Render 1200x1200 vector workflow diagram PNG with equal-gap arrows."""
    validate_spec_glyphs(spec)
    enforce_cover_hygiene(spec, "workflow-card", extra_banned_terms=banned_terms)
    width, height = CANVAS_SIZES["workflow-card"]
    margin = 80
    usable_w = width - margin * 2

    img = create_obsidian_canvas(width, height, seed=seed)
    img = draw_dot_matrix(img, cols=7, rows=5, margin=margin)
    draw = ImageDraw.Draw(img)

    sub_font = load_font("body", 28, font_dir, strict_fonts)
    stage_body_font = load_font("body", 20, font_dir, strict_fonts)

    kicker_text = str(spec.get("kicker", "VECTOR WORKFLOW")).strip().upper()
    kicker_font, _ = fit_single_line_font(
        kicker_text,
        role="label",
        start_size=26,
        min_size=16,
        max_width=usable_w,
        max_height=36,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
        field_name="kicker",
    )
    draw.text((margin, 76), kicker_text, font=kicker_font, fill=(*BRAND_TOKENS["cyan_teal"], 255))

    hl = render_distressed_headline(
        str(spec.get("headline", "WORKFLOW ARCHITECTURE")),
        max_width=usable_w,
        font_size=72,
        seed=seed,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
        max_height=240,
        field_name="headline",
    )
    img.alpha_composite(hl, (margin, 126))

    sub_y = 126 + hl.height + 20
    draw = ImageDraw.Draw(img)
    sub_text = str(spec.get("subtitle", ""))
    validate_text_glyphs(sub_text, "subtitle", sub_font)
    for line in wrap_text(sub_text, sub_font, usable_w):
        if sub_y + 38 > 420:
            raise SpecError("subtitle overflows into workflow icon row; shorten subtitle text.")
        draw.text((margin, sub_y), line, font=sub_font, fill=(*BRAND_TOKENS["off_white_cream"], 255))
        sub_y += 38

    stages = spec.get("stages", [])
    if stages:
        if not isinstance(stages, list):
            raise SpecError("'stages' must be a JSON array.")
        icons = [
            validate_icon_name(s.get("icon"), f"stages[{i}].icon")
            for i, s in enumerate(stages)
        ]
        labels = [str(s.get("label", ic)) for s, ic in zip(stages, icons)]
    else:
        raw_icons = spec.get("icons", list(ALLOWED_ICONS))
        icons = [validate_icon_name(ic, "icons") for ic in raw_icons]
        labels = icons

    row_y = max(sub_y + 42, 410)
    img, layout = draw_icon_row(
        img,
        icons,
        margin,
        row_y,
        usable_w,
        box_size=98,
        labels=labels,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
    )

    draw = ImageDraw.Draw(img)
    if stages:
        grid_top = row_y + layout["box_size"] + 78
        cols = 2
        gap_x, gap_y = 22, 18
        col_w = (usable_w - gap_x) // cols
        card_h = 84
        for idx, st in enumerate(stages[:8]):
            col = idx % cols
            row = idx // cols
            cx = margin + col * (col_w + gap_x)
            cy = grid_top + row * (card_h + gap_y)
            if cy + card_h > height - 110:
                break
            draw.rounded_rectangle(
                [cx, cy, cx + col_w, cy + card_h],
                radius=12,
                fill=(*BRAND_TOKENS["obsidian_card"], 235),
                outline=(*BRAND_TOKENS["electric_cyan"], 140),
                width=2,
            )
            tag = f"0{idx + 1}  {str(st.get('label', '')).strip().upper()}"
            st_font, _ = fit_single_line_font(
                tag,
                role="label",
                start_size=22,
                min_size=14,
                max_width=col_w - 36,
                max_height=30,
                font_dir=font_dir,
                strict_fonts=strict_fonts,
                field_name=f"stages[{idx}].label",
            )
            draw.text((cx + 18, cy + 14), tag, font=st_font, fill=(*BRAND_TOKENS["cyan_teal"], 255))
            detail_str = str(st.get("detail", ""))
            validate_text_glyphs(detail_str, f"stages[{idx}].detail", stage_body_font)
            detail_lines = wrap_text(detail_str, stage_body_font, col_w - 36)
            if detail_lines:
                draw.text(
                    (cx + 18, cy + 46),
                    detail_lines[0],
                    font=stage_body_font,
                    fill=(*BRAND_TOKENS["off_white_cream"], 255),
                )

    footer = str(spec.get("footer_note", "")).strip().upper()
    if footer:
        footer_font, fb = fit_single_line_font(
            footer,
            role="label",
            start_size=22,
            min_size=14,
            max_width=usable_w,
            max_height=30,
            font_dir=font_dir,
            strict_fonts=strict_fonts,
            field_name="footer_note",
        )
        draw.text(
            (width - margin - (fb[2] - fb[0]), height - 66),
            footer,
            font=footer_font,
            fill=(*BRAND_TOKENS["muted_slate"], 255),
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(output_path, format="PNG", optimize=True)
    return {
        "mode": "workflow-card",
        "width": width,
        "height": height,
        "icon_pitch": layout["pitch"],
        "arrow_gap": layout["gap"],
    }


def render_metric_card(
    spec: Dict[str, Any],
    output_path: Path,
    seed: int,
    font_dir: Optional[Path],
    strict_fonts: bool = False,
    banned_terms: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Render 1080x1080 metric proof card PNG with strict text-fit guardrails."""
    validate_spec_glyphs(spec)
    enforce_cover_hygiene(spec, "metric-card", extra_banned_terms=banned_terms)
    width, height = CANVAS_SIZES["metric-card"]
    margin = 84
    usable_w = width - margin * 2

    img = create_obsidian_canvas(width, height, seed=seed)
    img = draw_dot_matrix(img, cols=7, rows=5, margin=margin)
    draw = ImageDraw.Draw(img)

    sub_font = load_font("body", 28, font_dir, strict_fonts)

    kicker_text = str(spec.get("kicker", "VERIFIED METRIC")).strip().upper()
    kicker_font, _ = fit_single_line_font(
        kicker_text,
        role="label",
        start_size=26,
        min_size=16,
        max_width=usable_w,
        max_height=36,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
        field_name="kicker",
    )
    draw.text((margin, 78), kicker_text, font=kicker_font, fill=(*BRAND_TOKENS["cyan_teal"], 255))

    hl = render_distressed_headline(
        str(spec.get("headline", "PRODUCTION PROOF")),
        max_width=usable_w,
        font_size=64,
        seed=seed,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
        max_height=220,
        field_name="headline",
    )
    img.alpha_composite(hl, (margin, 128))

    # Hero KPI box
    draw = ImageDraw.Draw(img)
    box_top = 128 + hl.height + 30
    box_h = 280
    draw.rounded_rectangle(
        [margin, box_top, width - margin, box_top + box_h],
        radius=22,
        fill=(*BRAND_TOKENS["obsidian_card"], 240),
        outline=(*BRAND_TOKENS["electric_cyan"], 220),
        width=3,
    )
    hv = str(spec.get("hero_value", "")).strip()
    if not hv:
        raise SpecError(
            "metric-card spec requires a non-empty 'hero_value' (never fabricate KPI figures)."
        )
    hero_font, hvb = fit_single_line_font(
        hv,
        role="display",
        start_size=148,
        min_size=64,
        max_width=usable_w - 64,
        max_height=156,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
        field_name="hero_value",
    )
    hv_w = hvb[2] - hvb[0]
    hv_h = hvb[3] - hvb[1]
    hv_y = box_top + max(28, (186 - hv_h) // 2) - hvb[1]
    draw.text(
        (margin + (usable_w - hv_w) // 2 - hvb[0], hv_y),
        hv,
        font=hero_font,
        fill=(*BRAND_TOKENS["cyan_teal"], 255),
    )

    hlbl = str(spec.get("hero_label", "")).strip().upper()
    if hlbl:
        hero_lbl_font, hlb = fit_single_line_font(
            hlbl,
            role="label",
            start_size=30,
            min_size=16,
            max_width=usable_w - 48,
            max_height=44,
            font_dir=font_dir,
            strict_fonts=strict_fonts,
            field_name="hero_label",
        )
        draw.text(
            (margin + (usable_w - (hlb[2] - hlb[0])) // 2 - hlb[0], box_top + 206),
            hlbl,
            font=hero_lbl_font,
            fill=(*BRAND_TOKENS["off_white_cream"], 255),
        )

    # Supporting metric tiles
    metrics = spec.get("metrics", [])[:3]
    tile_top = box_top + box_h + 34
    if metrics:
        gap = 20
        tw = (usable_w - gap * (len(metrics) - 1)) // len(metrics)
        th = 160
        for idx, m in enumerate(metrics):
            tx = margin + idx * (tw + gap)
            draw.rounded_rectangle(
                [tx, tile_top, tx + tw, tile_top + th],
                radius=16,
                fill=(*BRAND_TOKENS["obsidian_card"], 235),
                outline=(*BRAND_TOKENS["electric_cyan"], 140),
                width=2,
            )
            mv = str(m.get("value", "")).strip()
            tile_val_font, mvb = fit_single_line_font(
                mv,
                role="display",
                start_size=54,
                min_size=26,
                max_width=tw - 28,
                max_height=68,
                font_dir=font_dir,
                strict_fonts=strict_fonts,
                field_name=f"metrics[{idx}].value",
            )
            draw.text(
                (tx + (tw - (mvb[2] - mvb[0])) // 2 - mvb[0], tile_top + 32 - mvb[1]),
                mv,
                font=tile_val_font,
                fill=(*BRAND_TOKENS["pure_white"], 255),
            )
            ml = str(m.get("label", "")).strip().upper()
            tile_lbl_font, mlb = fit_single_line_font(
                ml,
                role="label",
                start_size=22,
                min_size=14,
                max_width=tw - 24,
                max_height=34,
                font_dir=font_dir,
                strict_fonts=strict_fonts,
                field_name=f"metrics[{idx}].label",
            )
            draw.text(
                (tx + (tw - (mlb[2] - mlb[0])) // 2 - mlb[0], tile_top + 106),
                ml,
                font=tile_lbl_font,
                fill=(*BRAND_TOKENS["off_white_cream"], 255),
            )

    sub_y = tile_top + (190 if metrics else 24)
    sub_text = str(spec.get("subtitle", ""))
    validate_text_glyphs(sub_text, "subtitle", sub_font)
    for line in wrap_text(sub_text, sub_font, usable_w):
        if sub_y + 38 > height - 88:
            raise SpecError("metric-card subtitle overflows footer safe zone; shorten subtitle.")
        draw.text((margin, sub_y), line, font=sub_font, fill=(*BRAND_TOKENS["off_white_cream"], 255))
        sub_y += 38

    footer = str(spec.get("footer_note", "")).strip().upper()
    if footer:
        footer_font, fb = fit_single_line_font(
            footer,
            role="label",
            start_size=22,
            min_size=14,
            max_width=usable_w,
            max_height=30,
            font_dir=font_dir,
            strict_fonts=strict_fonts,
            field_name="footer_note",
        )
        draw.text(
            (width - margin - (fb[2] - fb[0]), height - 64),
            footer,
            font=footer_font,
            fill=(*BRAND_TOKENS["muted_slate"], 255),
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(output_path, format="PNG", optimize=True)
    return {"mode": "metric-card", "width": width, "height": height}


def render_github_thumb(
    spec: Dict[str, Any],
    output_path: Path,
    seed: int,
    font_dir: Optional[Path],
    strict_fonts: bool = False,
    banned_terms: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Render 1280x640 GitHub Open Graph repository thumbnail PNG."""
    validate_spec_glyphs(spec)
    enforce_cover_hygiene(spec, "github-thumb", extra_banned_terms=banned_terms)
    raw_icons = spec.get("icons", ["brief", "workflow", "skills", "audit", "live"])
    if not isinstance(raw_icons, list):
        raise SpecError("'icons' must be a JSON array.")
    for ic in raw_icons:
        validate_icon_name(ic, "icons")
    width, height = CANVAS_SIZES["github-thumb"]
    margin = 72
    usable_w = width - margin * 2

    img = create_obsidian_canvas(width, height, seed=seed)
    img = draw_dot_matrix(img, cols=8, rows=4, margin=margin)
    draw = ImageDraw.Draw(img)

    sub_font = load_font("body", 26, font_dir, strict_fonts)

    kicker_text = str(spec.get("kicker", "OPEN REPOSITORY")).strip().upper()
    kicker_font, _ = fit_single_line_font(
        kicker_text,
        role="label",
        start_size=24,
        min_size=16,
        max_width=int(usable_w * 0.65),
        max_height=34,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
        field_name="kicker",
    )
    draw.text((margin, 56), kicker_text, font=kicker_font, fill=(*BRAND_TOKENS["cyan_teal"], 255))

    if spec.get("badge"):
        badge_text = str(spec["badge"]).strip().upper()
        badge_font, bb = fit_single_line_font(
            badge_text,
            role="label",
            start_size=20,
            min_size=14,
            max_width=int(usable_w * 0.35),
            max_height=34,
            font_dir=font_dir,
            strict_fonts=strict_fonts,
            field_name="badge",
        )
        badge_w = (bb[2] - bb[0]) + 40
        draw_badge(
            draw,
            max(margin, width - margin - badge_w),
            48,
            badge_text,
            badge_w,
            20,
            font_dir,
            strict_fonts,
            BRAND_TOKENS["off_white_cream"],
            BRAND_TOKENS["obsidian_deep"],
            field_name="badge",
        )

    hl = render_distressed_headline(
        str(spec.get("headline", "AGENTIC REPOSITORY")),
        max_width=usable_w,
        font_size=64,
        seed=seed,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
        max_height=225,
        field_name="headline",
    )
    img.alpha_composite(hl, (margin, 108))

    sub_y = 108 + hl.height + 16
    draw = ImageDraw.Draw(img)
    sub_text = str(spec.get("subtitle", ""))
    validate_text_glyphs(sub_text, "subtitle", sub_font)
    for line in wrap_text(sub_text, sub_font, usable_w)[:2]:
        if sub_y + 34 > 405:
            raise SpecError("github-thumb headline/subtitle crowds the icon row; shorten text.")
        draw.text((margin, sub_y), line, font=sub_font, fill=(*BRAND_TOKENS["off_white_cream"], 255))
        sub_y += 34

    icons = spec.get("icons", ["brief", "workflow", "skills", "audit", "live"])
    img, _ = draw_icon_row(
        img,
        icons,
        margin,
        420,
        usable_w,
        box_size=82,
        font_dir=font_dir,
        strict_fonts=strict_fonts,
    )

    footer = str(spec.get("footer_note", "")).strip().upper()
    if footer:
        draw = ImageDraw.Draw(img)
        footer_font, fb = fit_single_line_font(
            footer,
            role="label",
            start_size=20,
            min_size=14,
            max_width=usable_w,
            max_height=28,
            font_dir=font_dir,
            strict_fonts=strict_fonts,
            field_name="footer_note",
        )
        draw.text(
            (width - margin - (fb[2] - fb[0]), height - 48),
            footer,
            font=footer_font,
            fill=(*BRAND_TOKENS["muted_slate"], 255),
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(output_path, format="PNG", optimize=True)
    return {"mode": "github-thumb", "width": width, "height": height}


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Deterministic 2026 LinkedIn Visual Studio renderer "
            "(carousel-pdf, workflow-card, metric-card, github-thumb)."
        )
    )
    parser.add_argument(
        "--mode",
        required=True,
        choices=tuple(CANVAS_SIZES.keys()),
        help="Deliverable layout mode to render.",
    )
    parser.add_argument(
        "--spec",
        required=True,
        type=Path,
        help="Path to input JSON specification file.",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Destination path for the rendered PDF or PNG file.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=2026,
        help="Deterministic PRNG seed for speckle grain (default: 2026).",
    )
    parser.add_argument(
        "--font-dir",
        type=Path,
        default=None,
        help="Optional directory containing Gagalin, Lilita One, Barlow Condensed, or Inter fonts.",
    )
    parser.add_argument(
        "--strict-fonts",
        action="store_true",
        help="Exit 2 if required brand fonts (Gagalin/Lilita One, Barlow Condensed, Inter) are not installed.",
    )
    parser.add_argument(
        "--total-slides",
        type=int,
        default=None,
        help="Optional slide count assertion for carousel-pdf (verifies 1 cover + len(body_slides) + 1 closing == N).",
    )
    parser.add_argument(
        "--ban-term",
        action="append",
        default=[],
        help="Repeatable term (e.g., personal name or handle) to block recursively across all spec text.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    global _WARNED_FALLBACK_DRAFT
    _WARNED_FONT_ROLES.clear()
    _WARNED_FALLBACK_DRAFT = False
    args = parse_args(argv)
    try:
        if not args.spec.is_file():
            raise SpecError(f"Spec file not found: {args.spec}")

        if args.total_slides is not None and args.mode != "carousel-pdf":
            raise SpecError("--total-slides is only valid with --mode carousel-pdf.")

        with args.spec.open("r", encoding="utf-8") as fh:
            spec = json.load(fh)

        if not isinstance(spec, dict):
            raise SpecError("Spec JSON root must be an object.")

        if args.mode == "carousel-pdf":
            info = render_carousel_pdf(
                spec,
                args.output,
                args.seed,
                args.font_dir,
                strict_fonts=args.strict_fonts,
                expected_total_slides=args.total_slides,
                banned_terms=args.ban_term,
            )
        elif args.mode == "workflow-card":
            info = render_workflow_card(
                spec,
                args.output,
                args.seed,
                args.font_dir,
                strict_fonts=args.strict_fonts,
                banned_terms=args.ban_term,
            )
        elif args.mode == "metric-card":
            info = render_metric_card(
                spec,
                args.output,
                args.seed,
                args.font_dir,
                strict_fonts=args.strict_fonts,
                banned_terms=args.ban_term,
            )
        else:
            info = render_github_thumb(
                spec,
                args.output,
                args.seed,
                args.font_dir,
                strict_fonts=args.strict_fonts,
                banned_terms=args.ban_term,
            )

        print(json.dumps({"status": "ok", "output": str(args.output), **info}))
        return 0
    except json.JSONDecodeError as exc:
        print(f"ERROR: Invalid JSON in {args.spec}: {exc.msg} (line {exc.lineno}, col {exc.colno})", file=sys.stderr)
        return 2
    except (SpecError, ValueError, KeyError, TypeError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
