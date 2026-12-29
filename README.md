# Visual Memory Palace

![SKILL.md Standard](https://img.shields.io/badge/format-SKILL.md-2A6F7B?style=flat-square)
![Python 3 Stdlib](https://img.shields.io/badge/dependencies-zero%20(Python%203%20stdlib)-3D5A47?style=flat-square)
![MIT License](https://img.shields.io/badge/license-MIT-8C3B2B?style=flat-square)

**Sketchy-style visual mnemonics for any subject.** Turn dense study notes, textbooks, exams, or technical architecture into an interactive, single-file offline HTML Memory Palace with progressive active recall, SM-2 spaced repetition, misconception quizzes, and Anki export.

![Illustrated Explore Mode — OAuth 2.0 & JWT Security: The Velvet Rope Embassy](docs/screenshots/01-illustrated-explore.png)

## What It Builds

- **Cognitive Blueprint + Validator:** Chunks complex material into **2–6 architectural rooms** with **3–7 non-overlapping anchors per room**, concrete bizarre symbols (zero clichés), physical story links, and strict pre-flight validation (`validate_palace.py`).
- **Zero-Text Illustrations or Zero-Cost SVG:** Works with generated zero-text room illustrations (or Agensi MCP image/voice tools with zero buyer API keys) and falls back cleanly to built-in procedural architectural SVG rooms and browser Web Speech narration.
- **Single-File Offline Interactive Palace (`memory-palace.html`):**
  - **Explore (Walk Mode):** Clickable spatial pins (`1–9`), animated walk trail, mnemonic bridge, and misconception alerts.
  - **Recall L1 & L2:** Progressive label fading down to blank numbered pins with scratchpad recall and **SM-2 spaced repetition** saved in `localStorage`.
  - **Boss Round:** Scenario-based multiple-choice gauntlet targeting real exam and production misconceptions.
  - **Warm Parchment / Midnight Gallery Themes + Print Study Sheet** with a fold-over answer key.
- **Anki & 30-Day Study Pack:** Exports an Anki-ready UTF-8 deck (`anki-deck.tsv`, 2 cards per anchor) plus a Day 1 / 3 / 7 / 14 / 30 retrieval checklist (`review-schedule.md`).

## Screenshots

### Recall L2 — Blank Spatial Pins & SM-2 Spaced Repetition
No printed labels on the artwork. Reconstruct the concept from the illustrated scene alone, press `Space` to reveal, and grade **Again / Hard / Good / Easy**.

![Recall L2 Blank Pins and SM-2](docs/screenshots/03-recall-l2-sm2.png)

### Zero-Cost Offline SVG Mode (Midnight Gallery Dark Theme)
Runs completely offline with zero image API spend using procedural architectural SVG rooms.

![Zero-Cost SVG Dark Mode](docs/screenshots/02-svg-dark-mode.png)

### Misconception Boss Round
Every anchor pairs with a realistic misconception trap and diagnostic correction.

![Misconception Boss Round](docs/screenshots/04-boss-round.png)

## Quickstart

Requires **Python 3.10+** (zero third-party dependencies).

### 1. Run the Standalone Scripts Directly

```bash
# Validate a palace blueprint (enforces chunking, pin spacing, zero-text prompts, and cliché rules)
python3 skill/scripts/validate_palace.py examples/oauth-jwt-embassy/palace.json --strict

# Compile a single-file offline HTML Memory Palace
python3 skill/scripts/build_palace.py examples/oauth-jwt-embassy/palace.json --out memory-palace.html

# Export Anki-ready flashcards + 30-day spaced-repetition schedule
python3 skill/scripts/export_anki.py examples/oauth-jwt-embassy/palace.json --out-dir ./study-pack
```

### 2. Use as an AI Agent Skill (`SKILL.md`)

Copy the `skill/` folder into your agent's skills directory (for example `~/.claude/skills/visual-memory-palace` or `~/.agents/skills/visual-memory-palace`), or build an Agensi-ready ZIP package:

```bash
python3 package_skill.py
# Outputs: dist/visual-memory-palace.zip
```

**Example prompts:**
- *"Turn my pharmacology notes on autonomic beta-blockers into a Sketchy-style visual memory palace with active recall and an Anki deck."*
- *"Build a zero-cost SVG visual memory palace for cellular respiration (glycolysis, Krebs cycle, ETC) highlighting ATP yields and common MCAT traps."*
- *"Create an illustrated memory palace for AWS VPC networking and security boundaries."*

## Included Example

See [`examples/oauth-jwt-embassy/`](examples/oauth-jwt-embassy/) for a complete worked example: **OAuth 2.0 & JWT Security: The Velvet Rope Embassy** (3 rooms, 12 anchors, 24 Anki cards).

| Room | Concept Group | Visual Anchors |
| --- | --- | --- |
| **1. The Diplomatic Lobby** | Authorization Code & PKCE Flow | Valet Carousel · Pneumatic Tube & Glass Megaphone · Smoothie Blender Padlock · Coat-Check Chameleon |
| **2. The Wax-Seal Mint** | JWT Structure & Verification | Transparent Glass Postcard · Caged Signet vs Tin Keyring · Chalk-Stamped Counterfeit Press · Three-Dial Sandglass Gate |
| **3. The Velvet Vault** | Refresh Tokens, Storage & OIDC | Glass Fishbowl vs Lead-Lined Safe · Brass Ticket Guillotine · Brass Fence & Drawer Locks · Portrait Passport vs Blank Keycard |

Files in [`examples/oauth-jwt-embassy/`](examples/oauth-jwt-embassy/):
- [`palace.json`](examples/oauth-jwt-embassy/palace.json) — Validated blueprint (Zero-Cost SVG mode)
- [`palace-illustrated.json`](examples/oauth-jwt-embassy/palace-illustrated.json) — Illustrated blueprint with embedded Room 1 zero-text artwork
- [`memory-palace-illustrated.html`](examples/oauth-jwt-embassy/memory-palace-illustrated.html) — Self-contained interactive HTML (download and open in any browser)
- [`memory-palace-svg.html`](examples/oauth-jwt-embassy/memory-palace-svg.html) — Self-contained offline SVG HTML (146 KB)
- [`anki-deck.tsv`](examples/oauth-jwt-embassy/anki-deck.tsv) — 24 Anki-ready cards (12 recall + 12 misconception traps)
- [`review-schedule.md`](examples/oauth-jwt-embassy/review-schedule.md) — Day 1 / 3 / 7 / 14 / 30 spaced-repetition checklist

## Repository Structure

```text
.
├── skill/                       # Self-contained SKILL.md package (what gets zipped)
│   ├── SKILL.md                 # 5-stage cognitive workflow & hard gates
│   ├── references/              # Cognitive rules, palace.json v1.0 schema, Agensi MCP tools
│   ├── scripts/                 # Standalone stdlib validate, build, and Anki export scripts
│   └── examples/                # Bundled worked blueprint (sample-palace.json)
├── examples/oauth-jwt-embassy/  # Compiled HTML demos, Anki deck, schedule & Room 1 artwork
├── docs/screenshots/            # UI screenshots across modes and themes
├── listing/                     # Agensi marketplace listing copy & 45s demo script
├── tests/                       # Unit/integration tests & TDD skill pressure scenarios
└── package_skill.py             # 8-point security/standalone audit & ZIP packager
```

## Tests & Verification

```bash
# Run unit and integration test suite
python3 -m unittest discover -s tests -v

# Run standalone temp-file checks, security scan, and build dist/visual-memory-palace.zip
python3 package_skill.py
```

## License

[MIT](LICENSE)
