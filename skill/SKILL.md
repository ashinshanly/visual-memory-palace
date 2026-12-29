---
name: visual-memory-palace
description: Use when the user needs to memorize dense study material, exams, pharmacology, cloud certifications, legal rules, system architecture, history, or vocabulary, or asks to turn notes, PDFs, or textbooks into Sketchy-style visual mnemonics, memory palaces, spatial illustrations, or active-recall drills.
summary: Turn any study notes, textbook chapter, or technical topic into an illustrated Sketchy-style interactive memory palace with progressive recall, misconception drills, and Anki export.
version: "1.0.0"
tags: [education, memory-palace, flashcards, study-guide, anki, mnemonics]
keywords: [sketchy, method-of-loci, active-recall, spaced-repetition, visual-learning, exam-prep]
use_cases:
  - Memorizing medical pharmacology and board exam material
  - Mastering cloud certifications and system architecture
  - Learning legal doctrines, finance rules, and history timelines
  - Retaining foreign language vocabulary and scripts
---

# Visual Memory Palace

Convert any study notes, textbook chapter, PDF, or dense concept list into a validated, Sketchy-style interactive **Visual Memory Palace** (`memory-palace.html`) plus an Anki deck (`study-pack/anki-deck.tsv`) and 30-day review plan (`study-pack/review-schedule.md`).

**Core principle:** Violating the letter of these workflow gates violates their spirit. Never skip validation before spending tool credits, never bake text into room illustrations, never cram more than 7 anchors into one room, and never execute `run_tool` before the buyer confirms the blueprint and exact run count.

## Reference Files & Bundled Scripts

Load references on demand (all one level deep from this file):
- **Cognitive & domain encoding rules:** [references/cognitive-design.md](references/cognitive-design.md)
- **Blueprint schema, spatial grid & prompt formula:** [references/palace-schema.md](references/palace-schema.md)
- **Agensi MCP tool catalog, batching & fallbacks:** [references/agensi-tools.md](references/agensi-tools.md)

Invoke every bundled Python script through `python3` (never bare paths; prefix with this skill's directory path if running outside it):
- `python3 scripts/validate_palace.py palace.json` (`--strict`, `--json`)
- `python3 scripts/build_palace.py palace.json --out memory-palace.html`
- `python3 scripts/export_anki.py palace.json --out-dir ./study-pack`

---

## 5-Stage Workflow

Copy this checklist to track progress on every palace:

```
Visual Memory Palace Progress:
- [ ] Stage 1: Intake & Cognitive Chunking (2–6 rooms, 3–7 anchors/room, zero clichés)
- [ ] Stage 2: Write palace.json & pass validate_palace.py (HARD GATE)
- [ ] Stage 3: Show blueprint + run counts, confirm mode, run & save Agensi media (or 0-cost SVG)
- [ ] Stage 4: Compile memory-palace.html & export ./study-pack/ (Anki + schedule)
- [ ] Stage 5: Deliver artifacts, report exact tool runs, ask 2 rapid-fire Room 1 questions
```

---

### Stage 1: Intake & Cognitive Chunking

1. Extract the core facts, mechanisms, distinctions, and exam traps from the user's source material (pasted text, files, PDFs, or named topic).
2. Read [references/cognitive-design.md](references/cognitive-design.md) and [references/palace-schema.md](references/palace-schema.md).
3. Chunk the concepts into **2–6 distinct architectural rooms** with **3–7 anchors per room**:
   - Even if the user asks to cram 15–30 items onto a single labeled poster, split them into compliant rooms (2–6 rooms × 3–7 anchors) and explain briefly that overcrowded labeled posters break active recall while the built-in **Print Study Sheet** gives a clean fold-over legend. If source material exceeds 42 concepts, split into linked Part 1 / Part 2 palaces.
   - Give every room an unmistakable architectural shell, distinct `theme_color` (`#RRGGBB`), and natural left-to-right or clockwise walk path.
4. Engineer every anchor to schema v1.0 standards:
   - **Concrete bizarre physical object:** Paintable without a single letter; zero banned clichés (`glowing orb`, `hologram`, `neon brain`, `floating text`, `abstract network`, `digital matrix`, `data stream`, `light bulb`, `puzzle piece`, `gears turning`).
   - **Explicit `mnemonic_bridge`:** Phonetic pun, functional metaphor, or numeric/structural hook connecting the object to `concept_term`.
   - **Physical `story_link`:** Anchor `k` physically interacts with or directs the eye to anchor `k+1` (and the last anchor points toward the next room).
   - **Zero-leak `recall_cue`:** Prompt strictly from the visual object and action; **never** include `concept_term` (case-insensitive) inside `recall_cue`.
   - **Exam-grade `misconception_trap`:** Real mistake (`trap`), sharp distinction (`correction`), and a 4-option realistic scenario question (`quiz_question`, 4 distinct `quiz_options`, valid `correct_index` `0..3`).
   - **Non-overlapping coordinates:** Use a pre-validated coordinate template from [references/palace-schema.md](references/palace-schema.md) (`x` in `8..92`, `y` in `12..88`, pairwise Euclidean distance `>= 12.0`).
5. Write each room's `walk_narrative` (**100–180 words**, vivid second-person spoken tour walking anchors `1..M`) and `image_prompt` (matching spatial zones, ending with: `"Completely textless illustration: no text, no words, no letters, no numbers, no labels, no signage, no captions, no watermarks."`).

---

### Stage 2: Write & Validate Blueprint (HARD GATE)

1. Write `palace.json` with `image_path: null` and `audio_path: null` for all rooms.
2. Validate immediately before touching any Agensi tool:

```bash
python3 scripts/validate_palace.py palace.json --strict
```

3. Fix **every** error, cliché warning, and recall-cue leak warning, then re-run until exit code is `0`. *(You may run without `--strict` only if a slight narrative word-count adjustment is intentional; never ignore schema, coordinate, zero-text, cliché, or recall-leak issues.)*

**HARD GATE:** Do NOT call `quote_tool`, `run_tool`, or `build_palace.py` while `validate_palace.py` reports errors.

---

### Stage 3: Confirm Mode & Run Agensi Tools (HARD COST GATE)

Read [references/agensi-tools.md](references/agensi-tools.md) before calling any Agensi MCP tool.

#### Step 3A: Present Blueprint & Mode Menu (Zero Hardcoded Dollar Prices)

Show the buyer a compact **Palace Blueprint Table** (Room #, Room Name, Anchors, Key Visual Symbols) plus the **exact Agensi tool run count** for their `N`-room palace across all four modes:

| Mode | Visuals | Voiceover | Paid Tool Runs |
|---|---|---|---|
| **1. Zero-Cost Offline SVG** | Built-in bespoke architectural SVG rooms (`image_path: null`) | Built-in browser Web Speech API (`audio_path: null`) | **0 runs** |
| **2. Illustrated Fast** | `GPT Image 2.5 Sunburst` (`low`/`medium` quality, landscape) | Built-in browser Web Speech API | **`N` image runs** |
| **3. Illustrated Flagship** | `Google: Gemini 3 Pro Image (Nano Banana Pro)` (`1K` default, Room 1 style-locked to Rooms `2..N`) | Built-in browser Web Speech API | **`N` image runs** |
| **4. Illustrated + Spoken Audio Walk** | Fast (`GPT Image 2.5 Sunburst`) or Flagship (`Google: Gemini 3 Pro Image (Nano Banana Pro)`) | `ElevenLabs Text to Speech` (`elevenlabs:text-to-speech`; optional free `ElevenLabs List Voices` first; fallback `MiniMax: Speech 2.8 HD`) | **`N` image + `N` voice runs** |

*(Strictly optional add-on—mention only if relevant and never run unless explicitly requested: `+1` run via `Google: Lyria 3.5` for a full mnemonic song.)*

#### Step 3B: Confirmation Gate Before `run_tool`

- **If the buyer chose Zero-Cost Offline SVG Mode** (or Agensi MCP is unavailable): execute **0 tool calls**, keep `image_path: null` and `audio_path: null`, and proceed directly to Stage 4.
- **If the buyer has not picked a mode yet:** Present the Step 3A Blueprint Table and 4-mode run-count menu and ask which mode they want. Once they pick a paid mode, run `skill_tools`/`find_tools` + free `quote_tool`, show the live quote, and confirm before `run_tool`.
- **If the buyer pre-selected a paid mode upfront (even saying "skip planning and generate everything right away"):**
  1. Resolve live tool IDs and exact input schemas via `skill_tools` / `find_tools` (do not guess unverified slugs).
  2. Call `quote_tool` (free) to get the live Agensi quote for the exact requested batch.
  3. Present the Step 3A Blueprint Table, alternative modes, exact tool names, exact run counts, and live quote—**never write hardcoded dollar estimates in prose or files**.
  4. **STOP and wait for explicit buyer confirmation** before calling `run_tool` (`run_tool` spends balance immediately without prompting when funds are available).

#### Step 3C: Execute, Batch & Save Media Locally

1. **Batch same-tool calls together:**
   - `GPT Image 2.5 Sunburst`: batch all `N` room images in one call; set quality (`low`/`medium`) and landscape ratio explicitly.
   - `Google: Gemini 3 Pro Image (Nano Banana Pro)`: run **Room 1 first** (`1` run, `1K` default), inspect it for clean zones and zero baked-in text, upload `./assets/room-1.png` via `upload_file` if inline base64 returned without an HTTPS URL, then batch **Rooms `2..N`** (`N - 1` runs) referencing Room 1 for cross-room visual consistency.
   - `ElevenLabs Text to Speech` (`elevenlabs:text-to-speech`): optionally call free `ElevenLabs List Voices` to pick a narrator `voice_id`, then batch all `N` room `walk_narrative` scripts together (explicitly setting model tier, e.g., `eleven_v4_turbo` or `eleven_v4`). If `elevenlabs:text-to-speech` fails or a script exceeds 5,000 characters, offer `MiniMax: Speech 2.8 HD` (up to 10,000 chars) or browser voice.
   - Poll `check_job` if any tool returns an async job handle.
2. **Save every asset locally before compiling:**
   - Signed Agensi URLs expire after **7 days** (retained in Dashboard → Balance for 30 days). Decode inline base64 outputs (`Google: Gemini 3 Pro Image (Nano Banana Pro)`, `Google: Lyria 3.5`) or download signed links (`GPT Image 2.5 Sunburst`, `elevenlabs:text-to-speech`, `MiniMax: Speech 2.8 HD`) into `./assets/room-1.png`, `./assets/room-1.mp3`, etc.
   - Update each room's `image_path` / `audio_path` in `palace.json` to the local relative path (`"assets/room-1.png"`, `"assets/room-1.mp3"`).
3. **Failure Fallback & No-Keys Policy:**
   - **Never ask the buyer for external API keys** (OpenAI, Google, ElevenLabs, MiniMax).
   - Failed Agensi tool runs cost nothing. If a room's image or voice call fails (after at most 1 clean retry), do NOT abort or retry in a loop: preserve all succeeded room assets, set **only** the failed room's `image_path` or `audio_path` to `null` (activating built-in SVG or Web Speech API fallback for that room), and proceed to Stage 4.

---

### Stage 4: Compile Interactive Palace & Anki Deck

Run both deterministic scripts via `python3`:

```bash
python3 scripts/build_palace.py palace.json --out memory-palace.html
python3 scripts/export_anki.py palace.json --out-dir ./study-pack
```

Verify that all three deliverables exist and are non-empty:
- `memory-palace.html` (single-file offline app with base64-embedded media or architectural SVG rooms, Explore / Recall L1 / Recall L2 with SM-2 spaced repetition / Boss Round quiz, Light/Dark themes, and Print Study Sheet)
- `study-pack/anki-deck.tsv` (2 Anki cards per anchor: active visual recall + misconception boss check)
- `study-pack/review-schedule.md` (Day 1 / 3 / 7 / 14 / 30 retrieval checklist + Anki import guide)

---

### Stage 5: Deliver & First Retrieval Check

1. Hand over the exact paths to `memory-palace.html`, `study-pack/anki-deck.tsv`, and `study-pack/review-schedule.md`.
2. Report exact Agensi tool runs completed (e.g., `0 runs — Zero-Cost Offline SVG Mode`, or `3 image runs + 3 voice runs = 6 runs` plus any room using SVG/browser fallback and actual MCP-reported total).
3. **Immediately trigger active recall:** Ask **2 rapid-fire retrieval questions from Room 1** referencing only the bizarre visual symbols—never reveal the answers until the user replies!

---

## Common Mistakes & Red Flags — STOP and Fix

| Mistake / Rationalization | Reality & Required Fix |
|---|---|
| *"User wants 20 items on one labeled poster"* | Cramming `>7` anchors or printing text in images destroys active recall. Split into 2–6 rooms × 3–7 anchors, keep images 100% textless, and point to the built-in Print Study Sheet. |
| *"User said 'generate everything right away', skip confirmation"* | `run_tool` charges immediately without asking. ALWAYS validate `palace.json`, call `quote_tool`, display blueprint + exact run count + live quote, and wait for confirmation first. |
| *"JSON looks fine, I'll run `validate_palace.py` later"* | Unvalidated blueprints waste paid credits on overlapping pins or missing zero-text rules. Validation is a hard gate before Stage 3. |
| *"Legal/cloud topics are abstract, so a glowing orb fits"* | Clichés (`glowing orb`, `hologram`, `neon brain`, `puzzle piece`, `light bulb`, `data stream`) blur together. Use concrete physical props from [references/cognitive-design.md](references/cognitive-design.md). |
| *"Including `concept_term` in `recall_cue` makes the question clearer"* | It spoils Level 1 Guided Recall. Prompt purely from the visual object and physical action. |
| *"Image/audio call failed — ask for an API key or abort"* | NEVER ask for API keys and never abandon the build. Keep succeeded rooms, set only the failed room's path to `null`, and compile cleanly with SVG/browser-voice fallback. |
| *"Mentioning approximate dollar cost helps the user"* | Agensi tool prices change dynamically and static prices are forbidden. Show exact run counts + live `quote_tool` output only. |
| *"Skip `export_anki.py` or skip the 2 Room 1 questions"* | Always compile both `memory-palace.html` and `./study-pack/`, and always end Stage 5 with 2 zero-spoiler Room 1 retrieval questions. |
