# User Visual Profile (Saved on First Run)

This file stores your reusable brand theme, watermark guardrails, and font directory for `linkedin-visual-studio`. If any `{{...}}` placeholder remains below, run the 3-question First-Run Onboarding in `SKILL.md` once and replace every placeholder with the user's answers.

## Brand Theme

- **Theme Name**: `{{BRAND_THEME_NAME}}`
- **Primary Canvas Background Hex**: `{{CANVAS_BG_HEX}}`
- **Primary Accent Hex**: `{{ACCENT_HEX}}`
- **Primary Text Hex**: `{{TEXT_HEX}}`

## Watermark and Hygiene Guardrails

- **Banned Personal Watermark Terms**: `{{BANNED_PERSONAL_WATERMARK_TERMS}}`

Pass each comma-separated term above (unless set to `none`) as a repeatable `--ban-term "<term>"` flag when invoking `scripts/render_vector_carousel.py`.

## Typography

- **Custom Font Directory**: `{{CUSTOM_FONT_DIR}}`

When set to a local directory containing `.ttf`/`.otf` brand fonts, pass `--font-dir "<path>" --strict-fonts` for exact locked-brand exports. When set to `use system fallback drafts`, omit `--strict-fonts` and label deliverables as approximate system-font drafts.
