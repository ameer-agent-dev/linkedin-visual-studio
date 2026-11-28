# Default Visual Brand Tokens (Obsidian + Electric Cyan)

Authoritative default design system for `linkedin-visual-studio`. Creators and teams can use this built-in Obsidian + Electric Cyan palette directly or save custom background, accent, and text hex overrides in `references/user_profile.md`.

## Contents

- [Color Palette](#color-palette)
- [Typography System](#typography-system)
- [Canvas Dimensions and Safe Margins](#canvas-dimensions-and-safe-margins)
- [Illustrator Precision Icon Row Geometry](#illustrator-precision-icon-row-geometry)
- [7 Uniform Vector-Style Icons Motif](#7-uniform-vector-style-icons-motif)
- [Cover Hygiene and Anti-Cliche Rules](#cover-hygiene-and-anti-cliche-rules)
- [Technical Grounding](#technical-grounding)

## Color Palette

| Token Name | Hex Value | RGBA / Opacity | Usage |
| :--- | :--- | :--- | :--- |
| `obsidian_deep` | `#070B12` | `100%` | Top canvas base and dark ink headline distress speckles |
| `obsidian_mid` | `#0E1726` | `100%` | Bottom canvas gradient stop and elevated card fill |
| `obsidian_card` | `#101B2D` | `92%` | Subtle card surfaces and icon bounding box fills |
| `slate_cyan_speckle` | `#8AB8C8` | `14% to 16%` (`alpha 36..41`) | Fine procedural speckle texture across obsidian canvas |
| `electric_cyan` | `#06B6D4` | `100%` | Primary accent borders, arrow under-glow, KPI emphasis |
| `cyan_teal` | `#22D3EE` | `100%` | Bottom-left geometric dot matrix, stage tags, progress bars |
| `pure_white` | `#FFFFFF` | `100%` | Primary display headlines, crisp vector-style icon strokes |
| `arrow_white_tint` | `#F0FAFF` | `100%` | Equal-gap connector arrows, secondary icon strokes, high-contrast text |
| `off_white_cream` | `#E8E4DC` | `100%` | Warm contrast badges, callout chips, and body readability contrast |
| `muted_slate` | `#94A3B8` | `100%` | Subtle metadata captions and inactive step markers |

## Typography System

1. **Display Headlines (Hero and Slide Titles)**:

   - Font family priority: `Gagalin`, `Lilita One`, fallback to bold rounded/geometric sans (`DejaVuSans-Bold` / `LiberationSans-Bold`).
   - Case: Strictly `UPPERCASE`.
   - Slant angle: `7.5` degrees counterclockwise rotation (`rotate(7.5)` on headline layer, baseline-aligned inside safe container).
   - Distress treatment: Solid `#FFFFFF` letterforms punched with subtle `#070B12` micro-speckles (6% to 9% interior area) for an authentic ink-stamp finish without losing legibility on mobile screens.

2. **Labels, Kickers, and Icon Stage Tags**:

   - Font family priority: `Barlow Condensed Medium`, fallback to condensed sans (`NimbusSansNarrow-Bold` / `DejaVuSansCondensed-Bold` / `LiberationSans-Bold`).
   - Case: Strictly `UPPERCASE` with tracked letter spacing (`+1` to `+2 px`).
   - Color: `#22D3EE` for kickers/tags, `#E8E4DC` for icon stage labels.

3. **Body Copy and Bullet Items**:

   - Font family priority: `Inter` (`Inter-Regular` / `Inter-Medium`), fallback to `LiberationSans-Regular` / `DejaVuSans` on Linux or `Arial` on macOS/Windows.
   - Color: `#E8E4DC` (Warm Off White Cream) or `#F0FAFF` over `#101B2D` cards for calm, glare-free readability.
   - Line height: `1.35x` to `1.45x` font size.
   - **Exact-Brand vs Approximate-Draft Font Contract**: Third-party `.ttf`/`.otf` binaries are not bundled inside the skill to keep it text-portable. Passing `--strict-fonts` with `--font-dir <dir>` pointing to installed `Lilita One`/`Gagalin`, `Barlow Condensed`, and `Inter` is mandatory for any deliverable claimed as an **exact locked-brand export**. When brand fonts are absent and system fallback fonts are used, the renderer emits `WARNING: approximate system-font draft (pass --font-dir + --strict-fonts for exact brand typography)` to stderr, and the output MUST be labeled as an **approximate system-font draft** (never claimed as exact typeface compliance).
   - Glyph and text-fit guardrails: Only Latin/ASCII and standard punctuation are accepted (emojis and missing/tofu glyphs exit `2`). Headlines, labels, and `hero_value` are measured with `getbbox` and fail cleanly with exit `2` if text still overflows after safe downscaling.

## Canvas Dimensions and Safe Margins

| Mode | Width (px) | Height (px) | Aspect Ratio | Outer Safe Margin | Footer Safe Zone |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `carousel-pdf` | `1080` | `1350` | `4:5` | `84 px` | Bottom `96 px` |
| `workflow-card` | `1200` | `1200` | `1:1` | `80 px` | Bottom `88 px` |
| `metric-card` | `1080` | `1080` | `1:1` | `84 px` | Bottom `88 px` |
| `github-thumb` | `1280` | `640` | `2:1` | `72 px` | Bottom `64 px` |

## Illustrator Precision Icon Row Geometry

All icon sequences in carousels, workflow cards, and GitHub thumbnails use the exact geometric formula enforced inside `scripts/render_vector_carousel.py`:

- Let `N` be the number of icons in a row (`2 <= N <= 7`).
- Let `W_avail` be the usable horizontal track width (`canvas_width - 2 * margin_x`).
- Every icon sits inside an identical square bounding box of side `S`.
- Every connector slot between consecutive boxes has width `C = (W_avail - N * S) / (N - 1)`.
- Each arrow of horizontal length `A = round(C * 0.48)` is centered inside its connector slot so that:

  - `left_gap = (C - A) / 2`
  - `right_gap = (C - A) / 2`
  - `left_gap == right_gap` (exact symmetry within 0.5 px).

- Center-to-center pitch between adjacent icons is constant: `P = S + C`.
- Arrow styling: 2-pass render consisting of a `#06B6D4` soft under-glow (expanded stroke + Gaussian blur radius `4 px`) directly beneath a crisp `#F0FAFF` vector-style shaft and chevron head.

## 7 Uniform Vector-Style Icons Motif

Every icon is rendered on a normalized `100 x 100` coordinate grid at `2x` supersampling and downsampled with Lanczos resampling for crisp vector-style edges. All internal icon strokes use strictly `#FFFFFF` / `#F0FAFF` (keeping `#06B6D4`/`#22D3EE` strictly for bounding-box accent borders and arrow under-glow). The renderer enforces this exact 7-icon allowlist and exits `2` on any unknown icon name:

1. `idea`: Minimal geometric lightbulb silhouette with top filament rays and flat base bar.
2. `brief`: Structured document frame with 3 horizontal contract lines and top-left accent corner.
3. `workflow`: Three connected square automation nodes linked by orthogonal routing lines.
4. `skills`: Layered modular diamond/hex stack representing reusable agent skill packages.
5. `mcp`: Central hub node connected radially to 3 tool endpoints (Model Context Protocol topology).
6. `audit`: Geometric shield outline enclosing a crisp right-angle verification checkmark.
7. `live`: Concentric broadcast pulse rings around a solid `#FFFFFF` center beacon.

## Cover Hygiene and Anti-Cliche Rules

- **Zero Unwanted Personal Name or Handle Watermarks**: Never print blocked personal names or handle watermarks (configured in `references/user_profile.md` and enforced via repeatable `--ban-term` flags) anywhere in carousel slides, workflow cards, metric cards, or GitHub thumbnails. `enforce_cover_hygiene()` collapses whitespace, normalizes Unicode dashes, and recursively walks every string value in the entire spec so any banned term is rejected with exit `2`.
- **Zero Third-Party Tool Logos on Hero Graphics**: Never paste vendor logos (n8n, claude, openai, github, docker) onto covers or hero cards. Represent systems through clean text tags and the 7 uniform vector-style icons.
- **Zero AI Cliches**: Never draw glowing robot heads, neon purple brains, floating hologram hands, or cluttered sci-fi HUD grids.
- **Zero C2PA / Content Credentials Metadata**: LinkedIn reads C2PA/JUMB metadata chunks (`c2pa`, `jumb`, `caBX`, `urn:c2pa`) to attach a `CR` Content Credentials label. Always export pure RGB rasters and clean Pillow PDFs, then verify with `scripts/verify_no_c2pa.py` (which validates file magic bytes, scans non-pixel metadata for short markers, exits `3` on dimension/page mismatch, and supports Pillow 14-safe `--strip` for PNG/JPEG).

## Technical Grounding

- SVG and HTML-to-PDF LinkedIn carousel layout discipline: [Houtini LinkedIn Carousel Pipeline](https://houtini.com/articles/create-linkedin-carousel-slides-gemini/)
- LinkedIn Content Credentials (`CR` badge) and C2PA metadata detection rules: [Lumethic LinkedIn Content Credentials Guide](https://www.lumethic.com/en/articles/linkedin-content-credentials-label)
