# Agensi Tools Reference — Visual Memory Palace

Verified live Agensi MCP tool catalog, parameter discipline, media-saving protocol, batching rules, confirmation gates, and fallback paths for `visual-memory-palace`.

> **Cost-Policy Reminder:** Never hardcode dollar prices in skill instructions, scripts, or buyer previews. Tool pricing is dynamic; the host agent must always retrieve live pricing via `quote_tool` and show exact **tool run counts** plus the live quote before spending buyer balance. Failed tool runs cost nothing.

## Table of Contents

1. [Agensi MCP Execution Protocol](#1-agensi-mcp-execution-protocol)
2. [Verified Attached Tool Catalog (6 Tools)](#2-verified-attached-tool-catalog-6-tools)
   - [2.1 Fast / Budget Room Illustrations — GPT Image 2.5 Sunburst](#21-fast--budget-room-illustrations--gpt-image-25-sunburst)
   - [2.2 Flagship Room Illustrations — Google: Gemini 3 Pro Image (Nano Banana Pro)](#22-flagship-room-illustrations--google-gemini-3-pro-image-nano-banana-pro)
   - [2.3 Free Voice Discovery — ElevenLabs List Voices](#23-free-voice-discovery--elevenlabs-list-voices)
   - [2.4 Primary Expressive Voiceover — ElevenLabs Text to Speech (`elevenlabs:text-to-speech`)](#24-primary-expressive-voiceover--elevenlabs-text-to-speech-elevenlabstext-to-speech)
   - [2.5 Backup & Long-Script Voiceover — MiniMax: Speech 2.8 HD](#25-backup--long-script-voiceover--minimax-speech-28-hd)
   - [2.6 Optional Musical Mnemonic Song — Google: Lyria 3.5](#26-optional-musical-mnemonic-song--google-lyria-35)
3. [Production Modes & Exact Run-Count Formulas](#3-production-modes--exact-run-count-formulas)
4. [Batching, Reference Chaining & Confirmation Gate](#4-batching-reference-chaining--confirmation-gate)
5. [Saving Media Locally for Offline HTML Embedding](#5-saving-media-locally-for-offline-html-embedding)
6. [Error Handling & Clean Fallback Matrix](#6-error-handling--clean-fallback-matrix)

---

## 1. Agensi MCP Execution Protocol

Bundled Python scripts (`scripts/validate_palace.py`, `scripts/build_palace.py`, `scripts/export_anki.py`) run offline with zero network access and cannot invoke Agensi tools. The host AI agent executes every Agensi tool step directly through the buyer's connected Agensi MCP server (`https://mcp.agensi.io/mcp/auth`) using this sequence:

1. **Discover & Verify Live Schema (`skill_tools` / `find_tools`):**
   - Call `skill_tools` for `visual-memory-palace` (or `find_tools` with the exact tool ID / catalog display name below) to inspect the exact live tool ID slug and current input parameter schema before quoting.
   - Never guess or invent an unverified tool ID slug or parameter key; always confirm against `skill_tools` / `find_tools` output at runtime.
2. **Quote Before Spending (`quote_tool`):**
   - Call `quote_tool` with the exact tool ID, parameter payload(s), and `skill_slug` to obtain the exact live price for a single run or a batch (up to 100 uses of one tool per batch). Calling `quote_tool` charges nothing.
3. **Obtain Explicit Buyer Approval (Hard Gate):**
   - By default, Agensi's `run_tool` executes immediately whenever the buyer's balance covers the quote (unless the buyer enabled "Ask every time" in **Dashboard → Balance**).
   - Therefore, this skill **always** pauses after `quote_tool`, displays the room blueprint + exact tool run count + live quote, and waits for explicit buyer confirmation before calling `run_tool`.
4. **Execute (`run_tool` + `check_job` if async):**
   - Call `run_tool` after confirmation. Buyers are charged actual cost (never more than the quote) and charged nothing if a run fails.
   - If a tool returns an asynchronous job handle, poll `check_job` until completion.
5. **Upload Reference Media When Needed (`upload_file`):**
   - When passing a local image (such as Room 1's generated illustration or a buyer-provided style reference) into an image tool that expects an HTTPS reference URL, upload the file first via Agensi's `upload_file` MCP tool so the remote model can read it.
6. **Persist Locally Before Compilation:**
   - Decode inline base64 outputs or download 7-day signed links into local `./assets/` files, update `image_path` / `audio_path` in `palace.json`, and run `python3 scripts/build_palace.py` so the compiled HTML embeds all assets offline permanently.

**No-Keys Rule:** Never ask the buyer to provide OpenAI, Google Gemini, Replicate, ElevenLabs, or MiniMax API keys or accounts. Agensi executes all attached tools on its own provider accounts from the buyer's single Agensi balance.

---

## 2. Verified Attached Tool Catalog (6 Tools)

Agensi allows up to 10 attached tools per skill. `visual-memory-palace` uses a focused 6-tool stack so every tool mentioned in skill files is attached cleanly (zero "mentioned, not added" upload warnings).

| Role | Exact Agensi Catalog Display Name | Tool ID Status | Relative Cost Tier | Output Format | Runs per N-Room Palace |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Fast / Budget Images** | `GPT Image 2.5 Sunburst` | Display name verified live on `agensi.io/tools/openai` (resolve exact slug via `skill_tools` / `find_tools`) | Fast / budget tier (priced by quality) | Signed 7-day image URL or base64 (inspect response) | `N` runs (1 per room) |
| **Flagship Images + Style Lock** | `Google: Gemini 3 Pro Image (Nano Banana Pro)` | Display name verified live on `agensi.io/tools/google` (resolve exact slug via `skill_tools` / `find_tools`) | Flagship tier (priced by resolution: 1K / 2K / 4K) | Inline base64 image | `N` runs (Room 1 first, then Rooms 2..N batched with reference URL) |
| **Free Voice Discovery** | `ElevenLabs List Voices` | Display name verified live on `agensi.io/tools/elevenlabs` (resolve exact slug via `skill_tools` / `find_tools`) | Free (zero balance cost) | JSON voice list (`voice_id`, `name`, `category`, `labels`, `preview_url`) | `0–1` run (optional narrator casting) |
| **Primary Expressive Voiceover** | `ElevenLabs Text to Speech` | **Exact ID verified:** `elevenlabs:text-to-speech` (confirmed verbatim in `agensi.io/docs/skills-that-use-tools`) | Standard per-character tier (lower tier on `eleven_v4_turbo` / `eleven_flash_v2_5`) | `audio` object with signed 7-day `download_link` (MP3), `content_type`, `character_count` | `N` runs (1 per room `walk_narrative`) |
| **Backup / Long-Script Voiceover** | `MiniMax: Speech 2.8 HD` | Display name verified live on `agensi.io/tools/minimax` (resolve exact slug via `skill_tools` / `find_tools`) | Higher per-character HD tier; single-pass up to 10,000 chars | Signed 7-day audio link or base64 (inspect response) | `1` to `N` runs (fallback or long narration) |
| **Optional Mnemonic Song** | `Google: Lyria 3.5` | Display name verified live on `agensi.io/tools/google` (resolve exact slug via `skill_tools` / `find_tools`) | Single-track music tier (~3-minute full song) | Inline base64 MP3 with lyrics / section markers | `1` run (optional add-on per palace) |

---

### 2.1 Fast / Budget Room Illustrations — `GPT Image 2.5 Sunburst`

- **Provider & Status:** OpenAI (via Replicate's official model) · Proven, 100% success rate on Agensi.
- **ID Verification Note:** Exact catalog display name `GPT Image 2.5 Sunburst` is verified live on `agensi.io/tools`, `agensi.io/tools/image`, and `agensi.io/tools/openai`. Because Agensi does not publish the internal slug string for this tool on its public web pages, resolve the live tool ID and exact schema via `skill_tools` or `find_tools("GPT Image 2.5 Sunburst")` before quoting.
- **When to Use:** Default choice for **Illustrated Fast Mode** — keeps multi-room palaces economical while preserving fine object detail and clean spatial separation across 3–7 physical mnemonic anchors.
- **Key Parameters (verify exact field names from `find_tools`):**
  - Prompt: Send the room's validated `image_prompt` from `palace.json` (must explicitly prohibit text, words, letters, signs, labels, and watermarks).
  - Quality: **Always set explicitly** because `GPT Image 2.5 Sunburst` is priced per image by quality (`low` or `medium` for budget room illustrations; use `high` only when the buyer explicitly requests it).
  - Aspect ratio / framing: Request landscape (`16:9` or `3:2`) to align with the `16:10` interactive stage canvas.
  - Image count: Request `1` image per room (do not generate 4 variants per room unless the buyer explicitly asks for draft exploration).
  - Output format: PNG or WebP (`build_palace.py` embeds `.png`, `.jpg`, `.jpeg`, `.webp`).
- **Output Handling:** Inspect the `run_tool` response for a signed download URL (valid 7 days, retained 30 days in Dashboard) or base64 payload, save locally as `./assets/<room-id>.png`, and set `rooms[i].image_path` to `./assets/<room-id>.png`.

---

### 2.2 Flagship Room Illustrations — `Google: Gemini 3 Pro Image (Nano Banana Pro)`

- **Provider & Status:** Google (direct Gemini API) · Proven, 99–100% success rate on Agensi.
- **ID Verification Note:** Exact catalog display name `Google: Gemini 3 Pro Image (Nano Banana Pro)` is verified live on `agensi.io/tools`, `agensi.io/tools/google`, `agensi.io/tools/image`, and `agensi.io/tools/nano-banana`. Resolve the live tool ID and exact parameter keys via `skill_tools` or `find_tools("Google: Gemini 3 Pro Image (Nano Banana Pro)")` before quoting.
- **Cross-Room Visual Consistency (Reference Images Confirmed):** Agensi explicitly documents that `Google: Gemini 3 Pro Image (Nano Banana Pro)` generates or edits 1 image at `1K`, `2K`, or `4K` *"from a prompt and optional reference image URLs."* Use this to lock architectural style, lighting palette, and illustration medium across every room in a palace:
  1. Generate **Room 1** first (1 run).
  2. Save Room 1 locally and inspect it (confirm distinct left-to-right anchor zones and zero baked-in text).
  3. Pass Room 1's image URL (uploading the local file via `upload_file` if Room 1 returned inline base64 without a hosted URL) as the reference image when generating **Rooms 2..N** so every room looks like part of the same illustrated atlas.
  4. When editing a single faulty room (e.g., removing stray letters), make **one targeted change per run** as recommended by Agensi's Nano Banana guide rather than rewriting four elements at once.
- **Key Parameters (verify exact field names from `find_tools`):**
  - Prompt: The room's validated zero-text `image_prompt` (for Rooms 2..N, prepend a one-sentence style-lock instruction referencing the uploaded Room 1 architectural aesthetic while specifying the new room's distinct setting and objects).
  - Resolution: **Always set explicitly** (`1K` default for fast crisp web palettes; `2K` when the buyer wants ultra-sharp large-screen zooms; avoid `4K` unless the buyer explicitly wants print-poster resolution, because higher resolution increases cost).
  - Aspect ratio: Choose a landscape ratio from its 10 supported aspect ratios (`16:9` or `3:2`) to match the `16:10` stage canvas.
  - Optional reference image URL(s): HTTPS URL(s) from `upload_file` or prior signed output URLs.
- **Output Handling:** Agensi's catalog confirms *"the image returns inline as base64."* Decode the returned base64 image directly to `./assets/<room-id>.png` (and note the file is also retained in Dashboard for 30 days) before running `build_palace.py`.

---

### 2.3 Free Voice Discovery — `ElevenLabs List Voices`

- **Provider & Status:** ElevenLabs · Free (zero balance cost).
- **ID Verification Note:** Exact catalog display name `ElevenLabs List Voices` is verified live on `agensi.io/tools/elevenlabs` and `agensi.io/tools/voice`. Resolve the exact live tool ID via `skill_tools` or `find_tools("ElevenLabs List Voices")`.
- **When to Use:** Before generating spoken Audio Memory Walks with `elevenlabs:text-to-speech`, optionally call `ElevenLabs List Voices` (free) to present 3–4 matching narrator voices (e.g., warm storyteller, crisp documentary narrator, calm lecturer) with names, labels, and `preview_url` links so the buyer picks their favorite voice before any paid speech run starts.
- **Verified Response Fields:** Returns available account voices with `voice_id`, `name`, `category`, `labels`, and `preview_url`. (Note: Custom voice cloning is not available through Agensi; select from the listed catalog voices.)

---

### 2.4 Primary Expressive Voiceover — `ElevenLabs Text to Speech` (`elevenlabs:text-to-speech`)

- **Provider & Status:** ElevenLabs · Primary expressive TTS tool.
- **Exact Verified Tool ID:** `elevenlabs:text-to-speech` (verified verbatim in Agensi's official `Write a skill that uses tools` documentation).
- **When to Use:** Default narrator for **Illustrated + Spoken Audio Walk Mode**. Each room's `walk_narrative` (100–180 words, roughly 600–1,100 characters) converts into a dramatic, memorable spoken room tour that plays directly inside the Explore mode Audio Memory Walk bar.
- **Verified Input Parameters (confirm exact optional field names via `find_tools("elevenlabs:text-to-speech")`):**
  - `text` *(required)*: The room's `walk_narrative`. Maximum **5,000 characters per call** (split any longer script at paragraph breaks). A standard 100–180 word room tour fits comfortably in 1 call per room.
  - `voice_id` *(from `ElevenLabs List Voices` / `/voices`)*: Selected narrator voice ID.
  - Model parameter *(explicitly specify to control quality vs. cost tier)*:
    - `eleven_v4` *(default)*: Most expressive delivery; supports inline emotional/delivery cues such as `[whispering]` for dramatic mnemonic emphasis.
    - `eleven_v4_turbo`: Same expressive v4 family at a lower cost tier (great default for multi-room budget voice walks).
    - `eleven_flash_v2_5`: Fastest render at the lower cost tier.
    - `eleven_multilingual_v2`: Best choice for non-English language-learning palaces or when speed/style controls are needed.
    - `eleven_v3`: Previous expressive model generation.
- **Verified Output Format (from `agensi.io/tools/elevenlabs`):**
  - Generated MP3 is stored in Agensi storage; the tool response contains an `audio` object with:
    - `audio.download_link`: Fresh signed HTTPS MP3 download link (valid **7 days**; file retained in **Dashboard → Balance** for **30 days**).
    - `audio.content_type`: MIME type (e.g., `audio/mpeg`).
    - `audio.character_count`: Actual billed character count.
- **Local Persistence:** Download `audio.download_link` to `./assets/<room-id>.mp3`, set `rooms[i].audio_path` to `./assets/<room-id>.mp3`, and compile with `build_palace.py` so the MP3 embeds offline forever. Also inform the buyer if sharing raw links that Agensi links expire after 7 days.

---

### 2.5 Backup & Long-Script Voiceover — `MiniMax: Speech 2.8 HD`

- **Provider & Status:** MiniMax · Proven, 100% success rate on Agensi.
- **ID Verification Note:** Exact catalog display name `MiniMax: Speech 2.8 HD` is verified live on `agensi.io/tools`, `agensi.io/tools/voice`, and `agensi.io/tools/minimax`. Resolve the exact live tool ID and parameter schema via `skill_tools` or `find_tools("MiniMax: Speech 2.8 HD")` before quoting.
- **When to Use:**
  1. **Automatic Fallback** if `elevenlabs:text-to-speech` errors or is unavailable.
  2. **Long-Form Continuous Tour** when a buyer requests a single uninterrupted palace-wide audio lecture exceeding ElevenLabs' 5,000-character per-call limit (`MiniMax: Speech 2.8 HD` accepts **up to 10,000 characters in a single run**).
- **Key Parameters & Output Handling:**
  - Verify exact input keys (`text`, voice selection, speed/emotion options if exposed) via `find_tools("MiniMax: Speech 2.8 HD")`.
  - Save the returned MP3/audio file (download signed 7-day URL or decode base64) to `./assets/<room-id>.mp3` and set `rooms[i].audio_path` before compiling.

---

### 2.6 Optional Musical Mnemonic Song — `Google: Lyria 3.5`

- **Provider & Status:** Google (direct Gemini API) · Music generation.
- **ID Verification Note:** Exact catalog display name `Google: Lyria 3.5` is verified live on `agensi.io/tools` and `agensi.io/tools/google`. Resolve the exact live tool ID and schema via `skill_tools` or `find_tools("Google: Lyria 3.5")` before quoting.
- **When to Use:** **Strictly optional add-on** (never run unless the buyer explicitly asks for a musical mnemonic song/jingle). Best for high-density exams (pharmacology drug classes, anatomical sequences, legal tests, language vocabulary) where rhythm and chorus repetition reinforce spatial recall.
- **Prompting Best Practices (verified from Agensi's music guide):**
  - Specify in order: **genre**, **tempo (BPM)**, **one clear mood**, **main instruments**, **structure** (verse / chorus / bridge), and **mnemonic lyrics** built directly from the palace's room symbols and concept terms.
  - Never name copyrighted real-world artists; describe sonic traits instead (e.g., *"upbeat acoustic folk-pop at 112 BPM, bright acoustic guitar, handclaps, crisp male/female vocal chorus"*).
  - Note: Single-turn generation (no iterative editing); output includes mandatory SynthID audio watermarking.
- **Verified Output Format (from `agensi.io/tools/google`):**
  - Composes a full song (~3 minutes); *"the MP3 returns inline as base64 with its lyrics or section markers."*
  - Decode the inline base64 MP3 to `./assets/palace-mnemonic-song.mp3` and deliver it alongside `memory-palace.html` (or link it to a summary room's `audio_path` if the buyer opted for music instead of spoken room tours).

---

## 3. Production Modes & Exact Run-Count Formulas

Present these exact four modes after `validate_palace.py` passes (for a validated palace with `N` rooms, where `2 <= N <= 6`):

| Mode | Visual Engine | Audio Engine | Paid Agensi Tool Runs | Best For |
| :--- | :--- | :--- | :--- | :--- |
| **1. Zero-Cost Offline SVG Mode** | Built-in bespoke architectural SVG rooms in `build_palace.py` (`image_path: null`) | Built-in browser Web Speech API reading `walk_narrative` (`audio_path: null`) | **0 paid runs** | Instant free study, offline/no-balance use, or rapid blueprint iteration |
| **2. Illustrated Fast Mode** | `GPT Image 2.5 Sunburst` (`low`/`medium` quality, landscape) | Browser Web Speech API (`audio_path: null`) | **`N` image runs** (1 per room) | Everyday study palaces with custom illustrated scenes at the lowest paid image tier |
| **3. Illustrated Flagship Mode** | `Google: Gemini 3 Pro Image (Nano Banana Pro)` (`1K` default, Room 1 → Rooms 2..N reference-locked) | Browser Web Speech API (`audio_path: null`) | **`N` image runs** (1 anchor run + `N - 1` reference-locked runs) | Highest visual fidelity and seamless architectural consistency across every room |
| **4. Illustrated + Spoken Audio Walk** | Fast (`GPT Image 2.5 Sunburst`) **or** Flagship (`Google: Gemini 3 Pro Image (Nano Banana Pro)`) | `ElevenLabs Text to Speech` (`elevenlabs:text-to-speech`; optional free `ElevenLabs List Voices` first; fallback `MiniMax: Speech 2.8 HD`) | **`N` image runs + `N` voice runs** *(+1 optional `Google: Lyria 3.5` song run only if explicitly requested)* | Full Sketchy-style multisensory immersion (visual loci + narrated audio tour) |

---

## 4. Batching, Reference Chaining & Confirmation Gate

Follow these four cost-safety rules on every paid run:

1. **Validate First (Hard Gate):** Never call `quote_tool` or `run_tool` until `python3 scripts/validate_palace.py palace.json` exits `0`. Spending credits on a blueprint with overlapping coordinates, missing zero-text prompt rules, or weak symbols wastes the buyer's balance.
2. **Batch Same-Tool Calls Together:** Agensi's `quote_tool` and `run_tool` support **up to 100 uses of one tool in a single batch**, producing one combined live quote and one approval step:
   - **Fast Images (`GPT Image 2.5 Sunburst`):** Batch all `N` room image calls together.
   - **Flagship Images (`Google: Gemini 3 Pro Image (Nano Banana Pro)`):** Quote all `N` rooms upfront before spending anything, then execute **Room 1 first** (`1` run) so it becomes the style reference, upload/pass Room 1's reference URL, and batch **Rooms 2..N** (`N - 1` runs) together.
   - **Spoken Audio Walks (`elevenlabs:text-to-speech`):** Batch all `N` room narratives (`walk_narrative` for rooms `1..N`) together in one batch after voice selection.
3. **Mandatory Confirmation Before `run_tool`:** Show the buyer:
   - The validated Palace Blueprint table (rooms, anchor counts, key symbols),
   - Exact tool names and exact run counts (e.g., `3 image runs on GPT Image 2.5 Sunburst + 3 voice runs on elevenlabs:text-to-speech`),
   - The live quote returned by `quote_tool`, and
   - Wait for an explicit **"Yes / Go ahead"** (or mode switch to Zero-Cost Offline SVG Mode).
4. **Report Actual Cost at Delivery:** After `run_tool` completes, report the exact number of completed runs and the actual total reported by Agensi MCP (never fabricate or pre-estimate dollar figures in static text).

---

## 5. Saving Media Locally for Offline HTML Embedding

Agensi signed download links expire after **7 days** (files remain downloadable from **Dashboard → Balance** for **30 days**). To ensure the buyer's compiled `memory-palace.html` works offline permanently:

1. Create a local `./assets/` directory next to `palace.json`.
2. **For inline base64 tools** (`Google: Gemini 3 Pro Image (Nano Banana Pro)`, `Google: Lyria 3.5`):
   - Decode the returned base64 payload directly to `./assets/room-1.png`, `./assets/room-2.png`, ..., or `./assets/palace-mnemonic-song.mp3`.
3. **For signed-URL tools** (`elevenlabs:text-to-speech` returning `audio.download_link`, `GPT Image 2.5 Sunburst`, `MiniMax: Speech 2.8 HD`):
   - Download each signed URL immediately into `./assets/room-1.png` or `./assets/room-1.mp3`.
   - If the host environment cannot download remote URLs locally, warn the buyer that the linked media URLs expire in 7 days and advise downloading copies from **Dashboard → Balance** (kept 30 days).
4. Update each room's `image_path` and/or `audio_path` in `palace.json` to the relative local path (e.g., `"assets/room-1.png"`, `"assets/room-1.mp3"`).
5. Run `python3 scripts/build_palace.py palace.json --out memory-palace.html` (default behavior embeds local images and audio as base64 `data:` URIs inside the single HTML file!).

---

## 6. Error Handling & Clean Fallback Matrix

Failed Agensi tool runs are **never charged**. Never abort building the buyer's Memory Palace when a remote tool fails—degrade cleanly using this matrix:

| Failure Scenario | Immediate Action | Fallback Outcome |
| :--- | :--- | :--- |
| **Buyer chooses Zero-Cost Offline Mode** (or Agensi MCP is unconnected / balance insufficient) | Skip Stage 3 tool calls entirely; keep `image_path: null` and `audio_path: null`. | `build_palace.py` renders bespoke architectural SVG rooms + interactive browser Web Speech API audio narration at zero tool cost. |
| **Single room image call fails** | Retry **once** with a slightly simplified prompt (keep the explicit zero-text clause). If it fails again, do not loop. | Set that room's `image_path: null` (renders architectural SVG fallback for that room) while keeping generated illustrations for all succeeded rooms. |
| **Generated image contains readable text / labels** | Flag the visual recall leak to the buyer; offer 1 targeted edit/regeneration (or fallback to SVG). | Never silently ship an illustration with printed concept labels that spoil active recall. |
| **`elevenlabs:text-to-speech` fails** | Retry once if transient; otherwise offer to switch to `MiniMax: Speech 2.8 HD` (quoting first) or skip audio. | Either `MiniMax: Speech 2.8 HD` narrates the room, or `audio_path: null` activates free browser Web Speech API narration. |
| **Room narration exceeds 5,000 characters** | Trim `walk_narrative` back to the target 100–180 word range (or split at paragraph breaks; or use `MiniMax: Speech 2.8 HD` up to 10,000 characters). | Clean narration without truncation errors. |
| **`Google: Lyria 3.5` fails or times out** | Do not retry repeatedly; inform buyer failed run cost nothing. | Deliver full compiled `memory-palace.html` and Anki study pack without the optional musical track. |
| **Signed URL expires before embedding** | Tell buyer the file remains available in **Dashboard → Balance** for 30 days so they can re-download it. | Re-run `build_palace.py` once saved locally, or compile immediately with SVG/browser-voice fallback. |
