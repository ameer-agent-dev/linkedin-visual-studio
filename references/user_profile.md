# User Visual Profile (Saved on First Run)

This file stores your reusable brand theme, watermark guardrails, and font preferences for `linkedin-visual-studio`. If any `{{...}}` placeholder remains below, run the 3-question First-Run Onboarding in `SKILL.md` once and replace every placeholder with the user's answers.

## Brand Theme

- **Theme Name**: `{{BRAND_THEME_NAME}}`
- **Primary Canvas Background Hex**: `{{CANVAS_BG_HEX}}`
- **Primary Accent Hex**: `{{ACCENT_HEX}}`
- **Primary Text Hex**: `{{TEXT_HEX}}`

## Watermark and Hygiene Guardrails

- **Banned Personal Watermark Terms**: `{{BANNED_PERSONAL_WATERMARK_TERMS}}`

Scan every slide/card text field against each comma-separated term above (unless set to `none`) before emitting HTML, SVG, or image outputs.

## Typography

- **Preferred Display/Label/Body Fonts (or "use default Google Fonts")**: `{{CUSTOM_FONT_DIR}}`

When set to `use default Google Fonts`, load `Lilita One`, `Barlow Condensed`, and `Inter` in HTML/CSS artboards (with clean system sans-serif fallbacks). When custom font families are specified, apply those font names first in the CSS/SVG `font-family` stack.
