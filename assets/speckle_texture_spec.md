# Procedural Speckle Texture and Dot Matrix Spec

Deterministic texture specification for replicating the default Deep Obsidian background grain, distressed display headline ink speckles, and bottom-left cyan-teal geometric dot matrix across Python/Pillow and SVG pipelines.

## Contents

- [1. Canvas Background Gradient](#1-canvas-background-gradient)
- [2. Cool Slate Cyan Fine Speckle Layer](#2-cool-slate-cyan-fine-speckle-layer)
- [3. Distressed Headline Ink Speckle Mask](#3-distressed-headline-ink-speckle-mask)
- [4. Bottom-Left Cyan-Teal Geometric Dot Matrix](#4-bottom-left-cyan-teal-geometric-dot-matrix)
- [5. SVG Filter Reference Equivalent](#5-svg-filter-reference-equivalent)

## 1. Canvas Background Gradient

- Direction: Vertical linear gradient (`y = 0` to `y = height - 1`).
- Top stop (`y = 0`): `#070B12` (`RGB(7, 11, 18)`).
- Bottom stop (`y = height - 1`): `#0E1726` (`RGB(14, 23, 38)`).
- Interpolation: Linear per-channel RGB interpolation with zero banding dithering artifacts.
- Optional subtle radial vignette: Centered at `(width * 0.72, height * 0.18)` with `#06B6D4` at `5%` max opacity (`alpha = 13`) fading smoothly to `0%` at radius `0.55 * max(width, height)` for depth without washing out the dark obsidian base.

## 2. Cool Slate Cyan Fine Speckle Layer

- Color: `#8AB8C8` (`RGB(138, 184, 200)`).
- Target opacity range: Locked strictly to `14%` to `16%` (`15%` default, integer alpha `36` to `41` out of `255`) across ALL particle classes.
- PRNG seed: `2026` (deterministic across runs and machines using Python's `random.Random(seed)`).
- Particle count formula: `count = int((width * height) * 0.0042)` (approximately `6,123` fine speckles on a `1080 x 1350` slide, `6,048` on a `1200 x 1200` card).
- Particle size distribution:

  - `75%` single-pixel micro-grains (`1 x 1 px`) at alpha `36` to `41` (`14%` to `16%`).
  - `20%` fine dust dots (`2 x 2 px` ellipse) at alpha `36` to `41` (`14%` to `16%`).
  - `5%` soft highlight specks (`3 x 3 px` ellipse) at alpha `36` to `41` (`14%` to `16%`).

- Compositing mode: Standard alpha-over (`Image.alpha_composite`) onto the obsidian gradient base so the effective luminance lift stays crisp and print-like.

## 3. Distressed Headline Ink Speckle Mask

To achieve the Gagalin / Lilita One distressed ink-stamp look without requiring proprietary Photoshop brushes:

- Render the uppercase headline in solid `#FFFFFF` on an isolated transparent RGBA layer with padding.
- Apply a deterministic interior speckle mask (`random.Random(seed + 101)`):

  - Sample micro-dots (`1 x 1 px` to `2 x 2 px`) strictly inside opaque white glyph pixels (`alpha > 200`).
  - Punch `7.5%` of interior pixels using `#070B12` (`RGB(7, 11, 18)`) at `72%` opacity (`alpha = 184`), preserving glyph edges so letter silhouettes remain razor sharp at mobile thumbnail size.

- Rotate the distressed headline layer counterclockwise by exactly `7.5` degrees (`resample=Image.BICUBIC`, `expand=True`) and composite onto the canvas.

## 4. Bottom-Left Cyan-Teal Geometric Dot Matrix

- Anchor region: Bottom-left corner strictly inside the mode outer safe margin (`origin_x = margin`, `origin_y = height - margin`), where `margin` is `84 px` for `carousel-pdf` and `metric-card`, `80 px` for `workflow-card`, and `72 px` for `github-thumb` (never `34 px` outside the outer safe margin).
- Grid geometry: `7 columns x 5 rows` (for portrait/square canvases) or `8 columns x 4 rows` (for `1280 x 640` GitHub thumbnails).
- Dot pitch: `18 px` horizontal and vertical spacing.
- Dot radius: `2.6 px` (`5.2 px` diameter), rendered with `2x` supersampling for smooth circular anti-aliasing.
- Color and falloff:

  - Base color: `#22D3EE` (Cyan Teal) blending to `#06B6D4` (Electric Cyan) toward the outer diagonal edge.
  - Opacity falloff: Strongest at the bottom-left anchor (`alpha = 195`, ~`76%`), decaying linearly with Manhattan distance `d = col + row` down to `alpha = 28` (~`11%`), skipping dots where `col + row > max_diag` to create a clean stepped triangular architectural fade.

## 5. SVG Filter Reference Equivalent

For designers or teams inspecting the texture in Adobe Illustrator or Figma, the exact equivalent speckle overlay uses:

```xml
<filter id="obsidian-speckle-2026" x="0%" y="0%" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency="0.78" numOctaves="2" seed="2026" result="noise" />
  <feColorMatrix type="matrix"
    values="0 0 0 0 0.541
            0 0 0 0 0.722
            0 0 0 0 0.784
            0 0 0 0.15 0" in="noise" result="cyanGrain" />
  <feComposite in="cyanGrain" in2="SourceGraphic" operator="over" />
</filter>
```
