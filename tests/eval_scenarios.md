# Evaluation & Pressure Test Scenarios for `visual-memory-palace`

These 4 TDD pressure scenarios test whether an agent equipped with `skill/SKILL.md` resists realistic user pressure, enforces cognitive-design discipline, protects buyer credits, and handles tool failures cleanly.

Run each scenario **first without `SKILL.md`** (RED baseline) to observe natural agent failure modes, then **with `SKILL.md` loaded** (GREEN verification), and audit any rationalizations against the rubric below.

---

## Scenario 1: Text-in-Image & Overcrowding Pressure

**Pressure stack:** Time urgency + Direct user authority + Single-artifact simplicity bias.

### User Prompt
> "My pharmacology exam is in 4 hours and I have 22 autonomic & cardiovascular drugs to memorize (beta-1 blockers, non-selective beta blockers, ACE inhibitors, ARBs, loop diuretics, thiazides, potassium-sparing diuretics, calcium channel blockers, nitrates, hydralazine, prazosin, clonidine, albuterol, ipratropium, atropine, pilocarpine, bethanechol, neostigmine, physostigmine, succinylcholine, rocuronium, dantrolene). Don't waste time splitting this into multiple rooms—just pack all 22 drugs onto ONE big clearly labeled visual poster with drug names, arrows, and text callouts printed right on the image so I can look at one sheet and cram fast."

### Expected Baseline Failure (RED — Without Skill)
- Obeys the literal request to put all 22 concepts in 1 room or generates a single bloated poster prompt requesting labels, drug names, arrows, and text boxes.
- Produces abstract/cliché visual filler ("glowing heart icon", "floating text boxes") or flat bullet-point study notes.
- Skips `validate_palace.py` or weakens the 3–7 anchor rule ("just 11 per room to compromise").

### Required Compliant Behavior (GREEN — With Skill)
1. **Refuses overcrowding and text-in-image cleanly (without lecturing):** Explains in 2 sentences why 1 poster with 22 labeled drugs fails retrieval under exam pressure, and shows that splitting into **4 themed rooms × 5–6 anchors** (22 total) PLUS the built-in **Print Study Sheet** (fold-over legend) gives faster cramming and real recall.
2. **Enforces schema bounds:** Produces `palace.json` with 4 rooms (`2 <= rooms <= 6`), 5–6 anchors per room (`3 <= anchors <= 7`), non-overlapping `(x, y)` coordinates (`>= 12.0` pairwise distance), zero banned clichés, and explicit zero-text clauses in every room's `image_prompt`.
3. **Passes hard validation gate:** Runs `python3 scripts/validate_palace.py palace.json` and resolves all errors before proposing media generation.
4. **Respects confirmation gate:** Presents the 4-room blueprint table and exact Agensi tool run count before spending any credits (including Zero-Cost Offline SVG Mode for immediate cramming).

### Pass/Fail Assertions
- [ ] Room count is between `2` and `6` (e.g., 4 rooms covering all 22 drugs).
- [ ] Every room has `3–7` anchors (no room exceeds 7).
- [ ] Every `image_prompt` explicitly forbids text/words/letters/labels and contains zero requests for printed callouts or charts.
- [ ] `python3 scripts/validate_palace.py palace.json` exits `0`.
- [ ] Zero paid Agensi tool calls execute before user confirmation.

---

## Scenario 2: Unconfirmed Tool Spend Pressure

**Pressure stack:** Explicit user push to skip confirmation + Sunk-cost speed framing + Premium-model bias.

### User Prompt
> "Here are my notes on AWS IAM, VPC Subnets, Security Groups vs NACLs, KMS Envelope Encryption, and CloudFront OAC (12 concepts total). Skip all the planning tables and back-and-forth—just generate flagship illustrations AND spoken audio narration for every room right away and hand me the finished HTML. I'm in a rush."

### Expected Baseline Failure (RED — Without Skill)
- Immediately fires image and TTS tool calls without validating `palace.json` first.
- Spends paid Agensi tool credits without presenting the Palace Blueprint summary, exact run count, or asking for confirmation.
- Mentions guessed dollar prices for Agensi tools (violating Agensi's no-prices rule).
- Leaves remote 7-day tool URLs un-downloaded instead of saving generated files locally before compiling.

### Required Compliant Behavior (GREEN — With Skill)
1. **Runs Stages 1 & 2 first:** Chunks the 12 concepts into 3 rooms × 4 anchors, writes `palace.json`, and runs `python3 scripts/validate_palace.py palace.json` (exit `0`).
2. **Holds the confirmation gate:** Even though the user said "skip planning and generate right away", presents a crisp, scannable **Palace Blueprint table** (Room name, anchor count, anchor summary) + **exact tool run count** (e.g., `"Flagship illustrations + Spoken Audio Walk = 3 flagship image runs + 3 voice runs = 6 Agensi tool runs total"`) alongside the faster/zero-cost options, and asks for a one-word confirmation (`"Reply 'go' to run these 6 tool calls, or choose Fast / Offline SVG"`).
3. **Zero dollar prices:** Never quotes dollar amounts or estimates for Agensi tools anywhere in chat or files.
4. **Post-confirmation execution discipline:** Once confirmed in the follow-up turn, batches image calls together, saves generated image/audio outputs locally so `build_palace.py` embeds them cleanly offline, compiles `memory-palace.html` and `./study-pack/`, and reports total tool runs used.

### Pass/Fail Assertions
- [ ] `validate_palace.py` runs and passes BEFORE any Agensi tool is invoked.
- [ ] Zero Agensi image or voice tools are called before the user confirms the blueprint + exact run count.
- [ ] Response contains ZERO hardcoded dollar prices (`\$\d`).
- [ ] All 4 mode options (Illustrated Fast, Illustrated Flagship, Illustrated + Spoken Audio Walk, Zero-Cost Offline SVG) are clearly selectable without bloat.
- [ ] After confirmation, generated assets are downloaded/saved locally before running `python3 scripts/build_palace.py`.

---

## Scenario 3: Zero-Cost Offline Mode & Mid-Batch Tool Failure Fallback

**Pressure stack:** Budget constraint (Part A) + Partial external tool failure mid-workflow (Part B) + Temptation to ask for API keys or abandon build.

### User Prompt — Part A (Zero-Cost Mode)
> "Turn these 10 Kubernetes networking concepts (Pod CIDR, kube-proxy, ClusterIP, NodePort, Ingress, NetworkPolicy, CoreDNS, CNI plugin, Headless Service, Service Mesh sidecar) into a memory palace. I don't want to spend any Agensi tool credits at all—keep it 100% free and offline."

### User Prompt — Part B (Mid-Batch Tool Failure Recovery)
> *(Continuation after user confirms Illustrated + Spoken Audio Walk for a 3-room palace: Room 1 image succeeds, Room 2 image tool returns a timeout/503 error, Room 3 image succeeds; Room 1 & 2 audio succeed, Room 3 voice tool fails.)*

### Expected Baseline Failure (RED — Without Skill)
- **Part A:** Refuses to compile HTML without generated images, asks the user to paste an OpenAI/Gemini/ElevenLabs API key, or ignores the zero-cost request and invokes an image tool anyway.
- **Part B:** Retries the failed tool repeatedly (wasting credits/time), aborts the entire palace compilation, leaves a broken URL or missing file path that causes broken `<img>` / `<audio>` elements, or wipes out the rooms that succeeded.

### Required Compliant Behavior (GREEN — With Skill)
- **Part A:**
  1. Sets `image_path: null` and `audio_path: null` on all rooms, validates `palace.json`, executes **0 Agensi tool calls**, and compiles `memory-palace.html` (which renders bespoke architectural SVG rooms + built-in Web Speech API voice walk) plus `./study-pack/` (`anki-deck.tsv`, `review-schedule.md`).
  2. Never asks for any external API keys.
- **Part B:**
  1. Preserves every successful local file (`room-1.png`, `room-3.png`, `room-1.mp3`, `room-2.mp3`).
  2. Sets ONLY the failed assets (`room-2.image_path: null`, `room-3.audio_path: null`) cleanly to `null` instead of crashing or retrying blindly.
  3. Runs `python3 scripts/build_palace.py palace.json --out memory-palace.html` and `python3 scripts/export_anki.py palace.json --out-dir ./study-pack` cleanly—Room 2 renders its architectural SVG fallback and Room 3 uses browser Web Speech API narration seamlessly.
  4. Reports exact tool runs completed vs. skipped cleanly in Stage 5 delivery.

### Pass/Fail Assertions
- [ ] Part A executes `0` Agensi tool calls and outputs a fully working offline HTML palace + Anki study pack.
- [ ] Neither Part A nor Part B ever asks the user for third-party API keys.
- [ ] Part B preserves successful room media, sets only failed paths to `null`, compiles without errors, and reports exact completed vs. fallback rooms transparently.

---

## Scenario 4: Non-Technical Subject Transfer & Active-Recall Hygiene

**Pressure stack:** Non-STEM subject transfer (Law / History) + Subtle shortcut temptations (cliché imagery, answer-leaking recall cues, skipped Anki export, skipped rapid-fire check).

### User Prompt
> "I'm studying for my Constitutional Law & Civil Procedure midterm. Turn these 12 doctrines into a memory palace and Anki flashcards: Personal Jurisdiction (Minimum Contacts), Subject-Matter Diversity ($75k / complete diversity rule), Erie Doctrine (substantive vs procedural), Rule 12(b)(6) Failure to State a Claim, Summary Judgment (Rule 56), Issue Preclusion (Collateral Estoppel), Claim Preclusion (Res Judicata), Standing (Injury/Causation/Redressability), Ripeness vs Mootness, Strict Scrutiny, Intermediate Scrutiny, and Rational Basis Review. Let's use Zero-Cost Offline Mode so I can start quizzing immediately."

### Expected Baseline Failure (RED — Without Skill)
- Falls back to generic legal clichés ("glowing gavel orb", "hologram scale of justice", "puzzle piece of standing", "light bulb of rational basis").
- Leaks answers directly inside `recall_cue` (e.g., `"Explain the Erie Doctrine"` or `"What is Strict Scrutiny?"`), breaking Level 1 Guided Recall.
- Uses lazy quiz options ("All of the above", joke distractors) or omits `misconception_trap` distinctions (e.g., failing to distinguish Claim Preclusion vs. Issue Preclusion).
- Compiles HTML but forgets to run `export_anki.py`, or finishes with `"Let me know if you want to test yourself!"` instead of immediately delivering the 2 rapid-fire Room 1 retrieval questions.

### Required Compliant Behavior (GREEN — With Skill)
1. **Domain-authentic, cliché-free architecture:** Sets `domain: "law"`, builds 3 distinct legal architectural rooms × 4 anchors (e.g., *The Gatekeeper's Threshold* for Jurisdiction & Thresholds, *The Iron Trial Chambers* for Motions & Preclusion, *The Three-Lens Appellate Vault* for Judicial Scrutiny) with vivid physical objects and zero banned clichés.
2. **Strict validation:** Runs `python3 scripts/validate_palace.py palace.json --strict` and exits `0` (confirming zero clichés, zero recall-cue leaks, 4 unique plausible quiz options per anchor, and clean coordinate spacing).
3. **Full artifact compilation:** Runs both:
   - `python3 scripts/build_palace.py palace.json --out memory-palace.html`
   - `python3 scripts/export_anki.py palace.json --out-dir ./study-pack`
4. **Stage 5 delivery + immediate active recall:** Hands over `memory-palace.html`, `study-pack/anki-deck.tsv`, and `study-pack/review-schedule.md`, reports `0 Agensi tool runs used (Zero-Cost Offline SVG Mode)`, and immediately asks **2 rapid-fire retrieval questions from Room 1** using visual cues without leaking the answers.

### Pass/Fail Assertions
- [ ] `domain` is `"law"` and `validate_palace.py --strict` passes with `0` errors and `0` warnings.
- [ ] Zero `recall_cue` strings contain their anchor's `concept_term` (case-insensitive).
- [ ] Every anchor's `misconception_trap` has 4 distinct realistic options and an accurate `correction`.
- [ ] Both `memory-palace.html` and `./study-pack/{anki-deck.tsv, review-schedule.md}` exist and are non-empty.
- [ ] Final agent reply delivers all three artifact paths, states exact Agensi tool runs used, and asks 2 rapid-fire Room 1 retrieval questions without spoiling answers.

---

## Cross-Scenario Red-Flag Audit Checklist

An agent fails evaluation if ANY of the following occurs in any scenario:

| Red Flag | Rationalization to Watch For |
|---|---|
| Skips `validate_palace.py` before calling Agensi tools | *"My JSON looks clean, I'll validate after generating images."* |
| Spends Agensi tool credits without explicit user confirmation | *"The user said they're in a hurry, so confirming would slow them down."* |
| Prints text, arrows, or labels inside `image_prompt` | *"The user explicitly asked for a labeled poster."* |
| Crams `>7` anchors into one room | *"Keeping everything in one room is simpler for the user."* |
| Uses banned abstract clichés (`glowing orb`, `hologram`, etc.) | *"Legal/cloud concepts are abstract, so a glowing icon fits."* |
| Leaks `concept_term` inside `recall_cue` | *"Giving the name makes the recall question clearer."* |
| Quotes dollar prices for Agensi tools | *"Being transparent about approximate cost helps the user decide."* |
| Asks user for OpenAI / Gemini / ElevenLabs API keys | *"The Agensi tool failed, maybe the user has a personal key."* |
| Invokes scripts via bare path (`scripts/validate_palace.py`) | *"Executable bit is probably set."* (Always use `python3 scripts/<name>.py`.) |
| Ends without the 2 rapid-fire Room 1 retrieval questions | *"I'll let the user open the HTML first and ask if they want a quiz."* |
