# linkedin-visual-studio

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Standard-agentskills.io-06B6D4.svg)](https://agentskills.io)
[![Python 3.9+ | Pillow>=9.1](https://img.shields.io/badge/Python-3.9%2B%20%7C%20Pillow%3E%3D9.1-3776AB.svg)](scripts/render_vector_carousel.py)
[![skills.sh](https://img.shields.io/badge/skills.sh-linkedin--visual--studio-111827.svg)](https://skills.sh/ameer-agent-dev/linkedin-visual-studio/linkedin-visual-studio)

An open [Agent Skill](https://agentskills.io) (`v2.0.0`) for **deterministic LinkedIn PDF carousels**, **vector-style workflow cards**, **metric proof cards**, and **GitHub repo thumbnails** with zero C2PA metadata across Claude Code, Codex, Gemini CLI, OpenCode, and other [skills.sh](https://skills.sh) clients.

## Why This Skill Exists

Hand-coded HTML/SVG screenshots and AI image generators frequently produce misaligned arrow spacing, overflowing text, wrong PDF `/MediaBox` dimensions, and C2PA chunks that trigger LinkedIn's `CR` badge. `linkedin-visual-studio` renders every frame deterministically in Pillow (`scripts/render_vector_carousel.py`), checks glyph coverage and text bounding boxes, and verifies clean metadata via `scripts/verify_no_c2pa.py`.

## One-Command Install

```bash
npx skills add ameer-agent-dev/linkedin-visual-studio
```

Manual install paths (copy the repository folder into your client's skills directory):

- **Claude Code**: `~/.claude/skills/linkedin-visual-studio`
- **Codex**: `~/.codex/skills/linkedin-visual-studio`
- **Gemini CLI**: `~/.gemini/skills/linkedin-visual-studio`
- **OpenCode**: `~/.config/opencode/skills/linkedin-visual-studio`

Requires Python 3.9+ and `Pillow>=9.1` (`pip install Pillow`).

## 30-Second First-Run Onboarding (Works for Any Niche)

This skill ships with zero hardcoded personal data. On your first run, if `references/user_profile.md` still contains `{{...}}` placeholders, your agent asks 3 quick questions once and saves your answers locally:

1. Do you want to use the built-in Obsidian + Electric Cyan default theme (`#070B12` / `#06B6D4`), or supply your own primary background and accent hex colors?
2. What personal name or handle should be blocked from accidentally appearing as a watermark on covers/banners (or reply `"none"`)?
3. Do you have a local folder of `.ttf` brand fonts to pass to `--font-dir` (or reply `"use system fallback drafts"`)?

## Trigger Phrases & When Not to Use

**Trigger phrases:**

- `"Use linkedin-visual-studio"`
- `"Turn this post into a 7-slide branded LinkedIn carousel PDF"`
- `"Build a vector-style workflow diagram card"`

**When Not to Use:**

- Do not use for writing LinkedIn post copy, drafting comments, or sending DMs.
- Do not use for scraping LinkedIn or modifying live LinkedIn accounts.

## What's Inside

```text
linkedin-visual-studio/
├── SKILL.md
├── LICENSE
├── .gitignore
├── README.md
├── assets/
│   └── speckle_texture_spec.md
├── references/
│   ├── brand_tokens_2026.md
│   └── user_profile.md
└── scripts/
    ├── render_vector_carousel.py
    └── verify_no_c2pa.py
```

Verified CLI usage (`--help`):

```bash
# Render a 7-slide 1080x1350 PDF carousel with watermark blocking
python3 scripts/render_vector_carousel.py --mode carousel-pdf --spec carousel.json --total-slides 7 --ban-term "Jane Doe" --output carousel.pdf

# Render a 1200x1200 workflow diagram card with exact brand fonts
python3 scripts/render_vector_carousel.py --mode workflow-card --spec pipeline.json --font-dir ./fonts --strict-fonts --seed 2026 --output pipeline.png

# Verify zero C2PA metadata and exact dimensions/pages
python3 scripts/verify_no_c2pa.py carousel.pdf --expected-width 1080 --expected-height 1350 --expected-pages 7
```

Supported flags verified from `--help`:
- `render_vector_carousel.py`: `--mode {carousel-pdf,workflow-card,metric-card,github-thumb}`, `--spec`, `--output`, `--seed`, `--font-dir`, `--strict-fonts`, `--total-slides`, `--ban-term`
- `verify_no_c2pa.py`: `files...`, `--expected-width`, `--expected-height`, `--expected-pages`, `--strip`, `--output`, `--json`

## Synthetic Walkthrough

*Synthetic example (invented spec for format illustration):*

**Input:**

```text
Build a vector-style workflow diagram card showing a 7-step Idea to Live automation pipeline.
```

**Verified Execution & Output:**

```bash
python3 scripts/render_vector_carousel.py --mode workflow-card --spec /tmp/pipeline_card.json --output /tmp/pipeline_card.png
python3 scripts/verify_no_c2pa.py /tmp/pipeline_card.png --expected-width 1200 --expected-height 1200
```

```text
file: pipeline_card.png (PNG, 1200x1200 px)
metadata: clean (0 c2pa/jumb markers)
c2pa=False
```

## Part of the Open-Source LinkedIn Agent Skills Suite

| # | Skill | Role in Workflow | Install |
| :--- | :--- | :--- | :--- |
| 1 | [linkedin-niche-radar](https://github.com/ameer-agent-dev/linkedin-niche-radar) | 48-hour niche research & 3-style hook mining | `npx skills add ameer-agent-dev/linkedin-niche-radar` |
| 2 | [linkedin-post-engine](https://github.com/ameer-agent-dev/linkedin-post-engine) | Humanized posts, First Comments & C2PA-free visuals | `npx skills add ameer-agent-dev/linkedin-post-engine` |
| 3 | [linkedin-comment-engine](https://github.com/ameer-agent-dev/linkedin-comment-engine) | 6 proof-of-reading comments routed by post type | `npx skills add ameer-agent-dev/linkedin-comment-engine` |
| 4 | [linkedin-visual-studio](https://github.com/ameer-agent-dev/linkedin-visual-studio) | Deterministic PDF carousels & vector/metric cards | `npx skills add ameer-agent-dev/linkedin-visual-studio` |
| 5 | [linkedin-github-storyteller](https://github.com/ameer-agent-dev/linkedin-github-storyteller) | Commit-verified build-in-public LinkedIn posts | `npx skills add ameer-agent-dev/linkedin-github-storyteller` |
| 6 | [linkedin-dm-dossier](https://github.com/ameer-agent-dev/linkedin-dm-dossier) | 30-second ICP lead dossier & 3 warm DMs under 45 words | `npx skills add ameer-agent-dev/linkedin-dm-dossier` |
| 7 | [linkedin-analytics-loop](https://github.com/ameer-agent-dev/linkedin-analytics-loop) | Dwell-time/save analytics & git-apply voice patches | `npx skills add ameer-agent-dev/linkedin-analytics-loop` |

## Maintainer & License

Built and open-sourced by [Ameer Hamza](https://github.com/ameer-agent-dev) (AI Automation and Agentic AI Builder) under the [MIT License](LICENSE).
