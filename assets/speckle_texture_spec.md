# Procedural Speckle Texture and Dot Matrix Spec

Visual texture specification for replicating the default Deep Obsidian background grain, distressed display headline ink speckles, and bottom-left cyan-teal geometric dot matrix across HTML/CSS Print-to-PDF and SVG pipelines.

## Contents

- [1. Canvas Background Gradient](#1-canvas-background-gradient)
- [2. Cool Slate Cyan Fine Speckle Layer](#2-cool-slate-cyan-fine-speckle-layer)
- [3. Distressed Headline Ink Speckle Treatment](#3-distressed-headline-ink-speckle-treatment)
- [4. Bottom-Left Cyan-Teal Geometric Dot Matrix](#4-bottom-left-cyan-teal-geometric-dot-matrix)
- [5. SVG Filter Reference](#5-svg-filter-reference)

## 1. Canvas Background Gradient

- Direction: Vertical linear gradient (`linear-gradient(180deg, #070B12 0%, #0E1726 100%)`).
- Top stop: `#070B12` (`RGB(7, 11, 18)`).
- Bottom stop: `#0E1726` (`RGB(14, 23, 38)`).
- Optional subtle radial glow: Centered around `(72%, 18%)` with `rgba(6, 182, 212, 0.05)` fading smoothly to `transparent` at `55%` radius for depth without washing out the dark obsidian base.

## 2. Cool Slate Cyan Fine Speckle Layer

- Color: `#8AB8C8` (`RGB(138, 184, 200)`).
- Target opacity range: Locked strictly to `14%` to `16%` (`0.15` default) across the canvas overlay.
- Particle density: Fine uniform film grain (`feTurbulence` `baseFrequency="0.78"`, `numOctaves="2"`, `seed="2026"`) layered over the obsidian gradient base so dark backgrounds feel tactile rather than flat black.

## 3. Distressed Headline Ink Speckle Treatment

To achieve the Gagalin / Lilita One distressed ink-stamp look in pure CSS/SVG:

- Render the uppercase headline in solid `#FFFFFF` (`Lilita One` or `Gagalin`) inside an isolated layer with padding.
- Apply a subtle `#070B12` speckle overlay or SVG turbulence mask across ~7.5% of the interior glyph area while keeping glyph edges razor sharp at mobile thumbnail size.
- Rotate the headline container counterclockwise by `7.5` degrees (`transform: rotate(-7.5deg)` in CSS or `rotate(-7.5)` in SVG).

## 4. Bottom-Left Cyan-Teal Geometric Dot Matrix

- Anchor region: Bottom-left corner strictly inside the mode outer safe margin (`origin_x = margin`, `origin_y = height - margin`), where `margin` is `84 px` for `carousel-pdf` and `metric-card`, `80 px` for `workflow-card`, and `72 px` for `github-thumb`.
- Grid geometry: `7 columns x 5 rows` (for portrait/square canvases) or `8 columns x 4 rows` (for `1280 x 640` GitHub thumbnails).
- Dot pitch: `18 px` horizontal and vertical spacing.
- Dot radius: `2.6 px` (`5.2 px` diameter).
- Color and falloff:
  - Base color: `#22D3EE` (Cyan Teal) blending to `#06B6D4` (Electric Cyan) toward the outer diagonal edge.
  - Opacity falloff: Strongest at the bottom-left anchor (`~0.76`), decaying linearly with Manhattan distance `d = col + row` down to `~0.11`, skipping dots where `col + row > max_diag` to create a clean stepped triangular architectural fade.

## 5. SVG Filter Reference

For HTML/CSS Print-to-PDF and standalone SVG artboards, embed this exact speckle filter:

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
