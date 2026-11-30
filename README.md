# linkedin-visual-studio

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Standard-agentskills.io-06B6D4.svg)](https://agentskills.io)
[![Pure Prompt | Gemini Chat Ready](https://img.shields.io/badge/Mode-Pure%20Prompt%20%7C%20Gemini%20Chat%20Ready-10B981.svg)](SKILL.md)
[![skills.sh](https://img.shields.io/badge/skills.sh-linkedin--visual--studio-111827.svg)](https://skills.sh/ameer-agent-dev/linkedin-visual-studio/linkedin-visual-studio)

An open, zero-script [Agent Skill](https://agentskills.io) (`v2.1.0`) for **LinkedIn PDF carousels**, **vector-style workflow cards**, **metric proof cards**, and **GitHub repo thumbnails** using a **Hybrid HTML/CSS Print-to-PDF + SVG + native image generation** workflow with honest C2PA metadata guidance across Gemini Chat, Claude, ChatGPT, Codex, Gemini CLI, OpenCode, and other [skills.sh](https://skills.sh) clients.

## Why This Skill Exists

Ad-hoc visual prompts frequently produce misaligned arrow spacing, overflowing text, broken slide dimensions, and unflagged C2PA chunks that trigger LinkedIn's `CR` badge. `linkedin-visual-studio` locks every artboard to exact pixel geometry (`1080x1350`, `1200x1200`, `1080x1080`, `1280x640`), the 7-icon allowlist, equal-gap connector arrows, and honest C2PA guidance with zero executable scripts or local dependencies required.

## One-Command Install

```bash
npx skills add ameer-agent-dev/linkedin-visual-studio
```

Manual install paths (copy the repository folder into your client's skills directory, or upload the folder in Gemini Chat):

- **Claude Code**: `~/.claude/skills/linkedin-visual-studio`
- **Codex**: `~/.codex/skills/linkedin-visual-studio`
- **Gemini CLI**: `~/.gemini/skills/linkedin-visual-studio`
- **OpenCode**: `~/.config/opencode/skills/linkedin-visual-studio`

## 30-Second First-Run Onboarding (Works for Any Niche)

This skill ships with zero hardcoded personal data. On your first run, if `references/user_profile.md` still contains `{{...}}` placeholders, your agent asks 3 quick questions once and saves your answers locally:

1. Do you want to use the built-in Obsidian + Electric Cyan default theme (`#070B12` / `#06B6D4`), or supply your own primary background and accent hex colors?
2. What personal name or handle should be blocked from accidentally appearing as a watermark on covers/banners (or reply `"none"`)?
3. What preferred Display / Label / Body font families do you want to use (or reply `"use default Google Fonts"`)?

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
└── references/
    ├── brand_tokens_2026.md
    └── user_profile.md
```

**Hybrid Visual Workflow & Honest C2PA Guidance (Gemini Chat Compatible):**
- **`carousel-pdf` (`1080 x 1350 px`, 5 to 8 slides)**: Outputs a single, self-contained HTML/CSS Print-to-PDF artboard (zero JavaScript, `@page` locked, inline SVG 7-icon allowlist, `<filter id="obsidian-speckle-2026">`) labeled `c2pa=none (pure HTML/SVG artboard; print or export locally)`.
- **`workflow-card` (`1200 x 1200 px`), `metric-card` (`1080 x 1080 px`), `github-thumb` (`1280 x 640 px`)**: Outputs a self-contained `<svg>` artboard (`c2pa=none`) or invokes native image generation on request (honestly labeled `c2pa=unverified in Gemini Chat; strip metadata locally before LinkedIn upload`).

## Synthetic Walkthrough

*Synthetic example (invented spec for format illustration):*

**Input:**

```text
Build a vector-style workflow diagram card showing a 7-step Idea to Live automation pipeline.
```

**Output Summary:**

```text
file: pipeline_card.svg (SVG, 1200x1200 px)
metadata: none (pure HTML/SVG artboard)
c2pa=none (pure HTML/SVG artboard; print or export locally)
```

## Part of the Open-Source LinkedIn Agent Skills Suite

| # | Skill | Role in Workflow | Install |
| :--- | :--- | :--- | :--- |
| 1 | [linkedin-niche-radar](https://github.com/ameer-agent-dev/linkedin-niche-radar) | 48-hour niche research & 3-style hook mining | `npx skills add ameer-agent-dev/linkedin-niche-radar` |
| 2 | [linkedin-post-engine](https://github.com/ameer-agent-dev/linkedin-post-engine) | Humanized posts, First Comments & visual specs | `npx skills add ameer-agent-dev/linkedin-post-engine` |
| 3 | [linkedin-comment-engine](https://github.com/ameer-agent-dev/linkedin-comment-engine) | 6 proof-of-reading comments routed by post type | `npx skills add ameer-agent-dev/linkedin-comment-engine` |
| 4 | [linkedin-visual-studio](https://github.com/ameer-agent-dev/linkedin-visual-studio) | HTML/SVG carousels, vector/metric cards & Thumbnails | `npx skills add ameer-agent-dev/linkedin-visual-studio` |
| 5 | [linkedin-github-storyteller](https://github.com/ameer-agent-dev/linkedin-github-storyteller) | Commit-verified build-in-public LinkedIn posts | `npx skills add ameer-agent-dev/linkedin-github-storyteller` |
| 6 | [linkedin-dm-dossier](https://github.com/ameer-agent-dev/linkedin-dm-dossier) | 30-second ICP lead dossier & 3 warm DMs under 45 words | `npx skills add ameer-agent-dev/linkedin-dm-dossier` |
| 7 | [linkedin-analytics-loop](https://github.com/ameer-agent-dev/linkedin-analytics-loop) | Dwell-time/save analytics & append-block voice patches | `npx skills add ameer-agent-dev/linkedin-analytics-loop` |

## Maintainer & License

Built and open-sourced by [Ameer Hamza](https://github.com/ameer-agent-dev) (AI Automation and Agentic AI Builder) under the [MIT License](LICENSE).
