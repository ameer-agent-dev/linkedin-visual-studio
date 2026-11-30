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
| `slate_cyan_speckle` | `#8AB8C8` | `14% to 16%` (`alpha 0.14..0.16`) | Fine procedural speckle texture across obsidian canvas |
| `electric_cyan` | `#06B6D4` | `100%` | Primary accent borders, arrow under-glow, KPI emphasis |
| `cyan_teal` | `#22D3EE` | `100%` | Bottom-left geometric dot matrix, stage tags, progress bars |
| `pure_white` | `#FFFFFF` | `100%` | Primary display headlines, crisp vector-style icon strokes |
| `arrow_white_tint` | `#F0FAFF` | `100%` | Equal-gap connector arrows, secondary icon strokes, high-contrast text |
| `off_white_cream` | `#E8E4DC` | `100%` | Warm contrast badges, callout chips, and body readability contrast |
| `muted_slate` | `#94A3B8` | `100%` | Subtle metadata captions and inactive step markers |

## Typography System

1. **Display Headlines (Hero and Slide Titles)**:
   - Font family priority: `'Lilita One'`, `'Gagalin'`, fallback to bold rounded/geometric sans (`'Arial Black', sans-serif`).
   - Case: Strictly `UPPERCASE`.
   - Slant angle: `7.5` degrees counterclockwise rotation (`transform: rotate(-7.5deg)` in CSS or `rotate(-7.5)` in SVG, baseline-aligned inside safe container).
   - Distress treatment: Solid `#FFFFFF` letterforms with subtle `#070B12` micro-speckle texture overlay for an ink-stamp finish without losing legibility on mobile screens.

2. **Labels, Kickers, and Icon Stage Tags**:
   - Font family priority: `'Barlow Condensed'`, fallback to condensed sans (`'Arial Narrow', sans-serif`).
   - Case: Strictly `UPPERCASE` with tracked letter spacing (`+1px` to `+2px`).
   - Color: `#22D3EE` for kickers/tags, `#E8E4DC` for icon stage labels.

3. **Body Copy and Bullet Items**:
   - Font family priority: `'Inter'`, fallback to `system-ui, -apple-system, 'Segoe UI', Arial, sans-serif`.
   - Color: `#E8E4DC` (Warm Off White Cream) or `#F0FAFF` over `#101B2D` cards for calm, glare-free readability.
   - Line height: `1.35` to `1.45`.
   - Glyph and text-fit guardrails: Keep copy Latin/ASCII-safe with zero emojis or missing/tofu glyphs, and keep headlines, labels, and `hero_value` concise so text never overflows safe margins.

## Canvas Dimensions and Safe Margins

| Mode | Width (px) | Height (px) | Aspect Ratio | Outer Safe Margin | Footer Safe Zone |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `carousel-pdf` | `1080` | `1350` | `4:5` | `84 px` | Bottom `96 px` |
| `workflow-card` | `1200` | `1200` | `1:1` | `80 px` | Bottom `88 px` |
| `metric-card` | `1080` | `1080` | `1:1` | `84 px` | Bottom `88 px` |
| `github-thumb` | `1280` | `640` | `2:1` | `72 px` | Bottom `64 px` |

## Illustrator Precision Icon Row Geometry

All icon sequences in carousels, workflow cards, and GitHub thumbnails use this exact geometric formula:

- Let `N` be the number of icons in a row (`2 <= N <= 7`).
- Let `W_avail` be the usable horizontal track width (`canvas_width - 2 * margin_x`).
- Every icon sits inside an identical square bounding box of side `S`.
- Every connector slot between consecutive boxes has width `C = (W_avail - N * S) / (N - 1)`.
- Each arrow of horizontal length `A = round(C * 0.48)` is centered inside its connector slot so that:
  - `left_gap = (C - A) / 2`
  - `right_gap = (C - A) / 2`
  - `left_gap == right_gap` (exact symmetry within 0.5 px).
- Center-to-center pitch between adjacent icons is constant: `P = S + C`.
- Arrow styling: 2-pass render consisting of a `#06B6D4` soft under-glow directly beneath a crisp `#F0FAFF` vector shaft and chevron head.

## 7 Uniform Vector-Style Icons Motif

Every inline `<svg>` icon is drawn on a normalized `0 0 100 100` `viewBox` with uniform `stroke="#FFFFFF"` / `#F0FAFF` (keeping `#06B6D4`/`#22D3EE` strictly for bounding-box accent borders and arrow under-glow). Enforce this exact 7-icon allowlist:

1. `idea`: Minimal geometric lightbulb silhouette with top filament rays and flat base bar.
2. `brief`: Structured document frame with 3 horizontal contract lines and top-left accent corner.
3. `workflow`: Three connected square automation nodes linked by orthogonal routing lines.
4. `skills`: Layered modular diamond/hex stack representing reusable agent skill packages.
5. `mcp`: Central hub node connected radially to 3 tool endpoints (Model Context Protocol topology).
6. `audit`: Geometric shield outline enclosing a crisp right-angle verification checkmark.
7. `live`: Concentric broadcast pulse rings around a solid `#FFFFFF` center beacon.

## Cover Hygiene and Anti-Cliche Rules

- **Zero Unwanted Personal Name or Handle Watermarks**: Never print blocked personal names or handle watermarks (configured in `references/user_profile.md`) anywhere in carousel slides, workflow cards, metric cards, or GitHub thumbnails. Scan every string value across the entire spec before output.
- **Zero Third-Party Tool Logos on Hero Graphics**: Never paste vendor logos (n8n, claude, openai, github, docker) onto covers or hero cards. Represent systems through clean text tags and the 7 uniform vector-style icons.
- **Zero AI Cliches**: Never draw glowing robot heads, neon purple brains, floating hologram hands, or cluttered sci-fi HUD grids.
- **Honest C2PA / Content Credentials Guidance**: LinkedIn reads C2PA/JUMB metadata chunks (`c2pa`, `jumb`, `caBX`, `urn:c2pa`) to attach a `CR` Content Credentials label. Pure HTML/CSS Print-to-PDF and `<svg>` artboards add zero AI-generator C2PA chunks (`c2pa=none`). If native image generation is used for a raster preview, label it `c2pa=unverified in Gemini Chat; strip metadata locally before LinkedIn upload`.

## Technical Grounding

- SVG and HTML-to-PDF LinkedIn carousel layout discipline: [Houtini LinkedIn Carousel Pipeline](https://houtini.com/articles/create-linkedin-carousel-slides-gemini/)
- LinkedIn Content Credentials (`CR` badge) and C2PA metadata detection rules: [Lumethic LinkedIn Content Credentials Guide](https://www.lumethic.com/en/articles/linkedin-content-credentials-label)
