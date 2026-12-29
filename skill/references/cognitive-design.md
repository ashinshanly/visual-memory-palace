# Cognitive Design Guide for Visual Memory Palaces

## Contents
- [Core Memory Engineering Rules](#core-memory-engineering-rules)
  - [1. Dual Coding: Concrete Paintable Objects Only](#1-dual-coding-concrete-paintable-objects-only)
  - [2. Method of Loci & Spatial Chaining](#2-method-of-loci--spatial-chaining)
  - [3. Von Restorff Isolation & Physical Action](#3-von-restorff-isolation--physical-action)
  - [4. Baker-Baker Phonetic & Semantic Bridges](#4-baker-baker-phonetic--semantic-bridges)
  - [5. Misconception-Driven Recall & Zero-Leak Cueing](#5-misconception-driven-recall--zero-leak-cueing)
- [Banned Clichés and Concrete Replacements](#banned-clichés-and-concrete-replacements)
- [Domain Encoding Recipes](#domain-encoding-recipes)
  - [Medicine and Biology](#medicine-and-biology)
  - [Cloud, CS, and Systems Engineering](#cloud-cs-and-systems-engineering)
  - [Law, Finance, and Professional Certifications](#law-finance-and-professional-certifications)
  - [Foreign Languages, Vocabulary, and Scripts](#foreign-languages-vocabulary-and-scripts)
  - [History, Humanities, and Policy](#history-humanities-and-policy)
- [Pre-Blueprint Quality Checklist](#pre-blueprint-quality-checklist)

---

## Core Memory Engineering Rules

Every Visual Memory Palace converts abstract facts into spatially anchored, bizarre, physically interacting objects inside distinct architectural rooms. Follow these five rules when designing rooms and anchors.

### 1. Dual Coding: Concrete Paintable Objects Only

Human memory stores verbal labels and visual imagery in parallel channels (Paivio's Dual Coding Theory). Abstract words ("compliance", "scalability", "inhibition") vanish rapidly; concrete physical objects ("a rusted iron padlock choking a garden hose") bind to visual cortex traces.

- **The Illustrator Test:** Before accepting any `symbol_title`, ask: *"Could a traditional storybook painter depict this exact object without drawing a single letter, word, or label?"* If no, replace it.
- **One concept per anchor:** Never cram three distinct rules onto one object. Split distinct mechanisms into separate anchors or rooms.
- **No text crutches:** Labels printed inside a scene destroy active recall by letting the eye read instead of retrieve. All text belongs exclusively in the interactive side card and printable legend—never inside the illustration.

### 2. Method of Loci & Spatial Chaining

Spatial memory is one of the brain's strongest retrieval indexes. The hippocampus maps fixed landmarks along an imagined physical walk.

- **Chunk strictly:** Use **2–6 rooms** per palace and **3–7 anchors** per room. Fewer than 3 anchors wastes a room; more than 7 triggers visual crowding and working-memory overload.
- **Distinct architectural shells:** Each room must look unmistakable at a glance—different setting, lighting temperature, architectural silhouette, and `theme_color` (e.g., Room 1 = warm brass railway station, Room 2 = sunlit marble apothecary, Room 3 = slate-blue lighthouse watchroom). Never make three identical offices or corridors.
- **Natural walk trajectory:** Order anchors `1..M` along an intuitive path (left-to-right or clockwise across distinct zones: `left-wall` → `ceiling`/`center-left` → `center` → `foreground` → `center-right` → `right-wall`).
- **Physical `story_link` chaining:** Anchor `k` must physically cause, point to, drip onto, throw toward, or tether to anchor `k+1`. The final anchor in a room should visually point through a doorway, staircase, or archway toward the next room.

### 3. Von Restorff Isolation & Physical Action

Distinctive, unexpected, active scenes stand out from background noise and resist interference (Von Restorff effect).

- **Action beats static props:** "A brass scale" is forgettable. "A brass apothecary scale tipping wildly as a lead anvil crushes a feather bouquet" locks into memory.
- **Use sensory texture and exaggerated scale:** Wet, cracked, frozen, sizzling, oversized, miniature, tangled, smoking, or clattering objects outperform clean geometric icons.
- **Visual contrast between neighbors:** Vary height, material, and silhouette across adjacent anchors (e.g., tall stone pillar next to a low velvet cushion next to a hanging copper lantern) so pins never blur together in Level 2 Blank-Pin recall.

### 4. Baker-Baker Phonetic & Semantic Bridges

People remember that someone is *a baker* (rich visual associations: apron, flour, oven) far better than that someone's surname is *Baker* (arbitrary label). Your `mnemonic_bridge` must explicitly tie the weird object to the exact `concept_term` using one of three mechanisms:

| Bridge Mechanism | How It Works | Concrete Example |
|---|---|---|
| **Phonetic Pun** | Object's spoken name sounds like the target term or drug/protocol suffix | **PKCE** (pronounced "pixie") → a **brass clockwork pixie** stamping a wax envelope before a courier leaves |
| **Functional Metaphor** | Object's physical behavior mirrors the technical/biological mechanism | **Loop diuretic** → a **copper waterwheel spilling a foaming waterfall** out of a U-shaped aqueduct |
| **Structural / Numeric Hook** | Object's count or geometry directly encodes arity, order, or thresholds | **Three-Way TCP Handshake** → **three tiered bronze bells** struck in ascending pitch (ring, echo, double-chime) |

Keep `mnemonic_bridge` to 1–2 razor-sharp sentences explaining *why* the object encodes the concept. Never leave the mapping mysterious.

### 5. Misconception-Driven Recall & Zero-Leak Cueing

Active retrieval strengthens memory far more than rereading, and resolving a high-confidence mistake creates durable retention (testing effect + hypercorrection effect).

- **Zero-leak `recall_cue`:** Prompt the learner using the *visual anchor and its physical action*, never the answer. If `concept_term` is `"Authorization Code Flow"`, `recall_cue` must NOT contain `"Authorization Code"` or `"auth code"`. Write: *"Why does the lobby doorman hand over a temporary brass claim check instead of the master vault key directly?"*
- **Real `misconception_trap`:** Target the exact mistake exam takers or practitioners actually make (confusing adjacent mechanisms, reversing directionality, over-applying a rule, or ignoring an edge case).
- **Diagnostic `quiz_question`:** Write a realistic mini-scenario (1–2 sentences) with **4 plausible, mutually distinct `quiz_options`**. Never use throwaway jokes, "All of the above", or "None of the above".

---

## Banned Clichés and Concrete Replacements

Generic AI art tropes blur together across rooms and trigger `validate_palace.py` cliché warnings/errors. Never use the banned phrases below in `symbol_title`, `symbol_visual`, or `image_prompt`.

| Banned Cliché | Why It Fails Memory | Concrete Physical Replacement |
|---|---|---|
| `glowing orb` | Zero semantic hook; indistinguishable across rooms | Cracked amber lantern, brass astrolabe, frosted glass decanter, spinning copper top |
| `hologram` | Abstract sci-fi wallpaper with no tactile physics | Wax-sealed parchment scroll, stained-glass diorama, carved ivory relief, brass telescope projection |
| `neon brain` | Overused generic symbol for any mental or AI topic | Tangled copper switchboard, tiered mahogany apothecary cabinet, coiled clockwork octopus |
| `floating text` | Breaks active recall and ruins zero-text illustrations | Whispering brass megaphone, carved wax seal stamp, knotted maritime signal rope |
| `abstract network` | Visual noise with no distinct focal anchor | Red-thread corkboard spiderweb, interlocking iron suspension chains, brass pneumatic tube rack |
| `digital matrix` | Faceless green-rain wallpaper; zero spatial uniqueness | Punch-card Jacquard loom, tiled mosaic courtyard, notched wooden abacus wall |
| `data stream` | Unanchored visual blur | Pressurized glass siphon pipe, miniature wooden canal with painted boats, cascading copper beads |
| `light bulb` | Lazy universal cliché for "idea" or "insight" | Striking flint-and-tinder box, brass lighthouse Fresnel lens, sudden flare of magnesium spark |
| `puzzle piece` | Generic metaphor for "fits together" or "modular" | Dovetail oak timber joint, notched iron skeleton key matching a brass keyhole, nesting matryoshka dolls |
| `gears turning` | Meaningless shorthand for "process" or "system" | Pedaling tandem bicycle driving a flour mill, counterweight pendulum clock, hand-cranked printing press |
| Generic floating shield / padlock icon | Flat UI clipart instead of a lived-in scene | Riveted oak drawbridge with a heavy brass padlock bolted across its iron latch |
| Generic cloud icon | Abstract clipart with no domain specificity | Hot-air balloon tethered to a brass weather-vane tower on a rooftop |

---

## Domain Encoding Recipes

Select the recipe closest to `domain` and maintain a consistent **motif grammar** across all rooms in a palace so recurring properties (e.g., side effects, security boundaries, grammatical gender, legal burdens) always reuse the same visual cue.

### Medicine and Biology

**Room shells:** Old-world botanical conservatory, Victorian apothecary, maritime quarantine dock, medieval tournament courtyard, alpine glacier lodge.

**Recurring motif grammar (Sketchy-style):**
- **Sympathetic / Adrenergic activation:** Warm brass campfires, roaring steam kettles, dilated owls' eyes.
- **Parasympathetic / Cholinergic:** Dripping wet moss, overflowing stone fountains, narrowed shutter slats.
- **Anticholinergic toxicity:** Parched cracked desert clay, flushed crimson velvet curtains, blinded folded lantern.
- **Renal / Nephrotoxicity:** Cracked kidney-bean terracotta jars leaking red sand.
- **Teratogenicity / Pregnancy warning:** Empty wicker cradle wrapped in caution ivy.
- **Gram-positive vs. Gram-negative:** Royal violet velvet banners vs. coral-pink stained glass.

| Concept | Concrete Symbol | Mnemonic Bridge | Misconception Trap |
|---|---|---|---|
| **ACE Inhibitors (`-pril`)** — dry cough via bradykinin | **Ape chef coughing over an April calendar** while smashing a pepper mill | *Ape* = ACE; *April* = `-pril`; choking pepper cloud = accumulated bradykinin causing dry cough | Confusing with ARBs (`-sartan`), which block the receptor downstream and rarely cause bradykinin cough |
| **Loop Diuretics (Furosemide)** — inhibits NKCC2 in thick ascending limb, causes ototoxicity | **Furious blacksmith hammering a huge copper loop** while clutching ringing ears | *Furious* = furosemide; *copper loop* = Loop of Henle; *ringing ears* = high-dose ototoxicity | Assuming loop diuretics are calcium-sparing (thiazides spare calcium; loops *waste* calcium—"loops lose calcium") |
| **Beta-1 Selective Blockers (`-olol`)** — lowers heart rate/contractility | **Single-horned rhino wearing a lollipop** leaning calmly against a giant ticking metronome | *One horn* = Beta-1 (one heart); *lollipop* = `-olol`; hand resting on metronome = slows SA/AV nodal rate | Assuming cardioselectivity stays absolute at high doses (high doses spill over onto Beta-2 bronchial receptors) |

### Cloud, CS, and Systems Engineering

**Room shells:** Velvet-rope diplomatic embassy, brass pneumatic-tube mailroom, coastal lighthouse watchtower, Victorian railway switchyard, alpine customs fortress.

**Recurring motif grammar:**
- **Encryption / Integrity:** Stamped red sealing wax (signature) vs. locked brass strongbox (confidentiality).
- **Latency / Bottleneck:** Narrow stone hourglass funnel or clogged copper valve.
- **Stateless vs. Stateful:** Tear-off paper boarding pass carried by traveler vs. giant leather guest ledger bolted to a desk.
- **Asynchronous queue / Backpressure:** Overhead conveyor of hanging brass buckets overflowing onto a catch tray.

| Concept | Concrete Symbol | Mnemonic Bridge | Misconception Trap |
|---|---|---|---|
| **JWT Base64URL Payload is Readable, Not Encrypted** | **Clear glass envelope closed with a heavy red wax seal** | Anyone can read the letter through clear glass (Base64URL decoding), while the wax seal (signature) only proves tampering hasn't occurred | Treating a signed JWS token as encrypted and stuffing secrets or PII into its payload |
| **Raft Consensus Leader Election & Quorum** | **Lighthouse keeper ringing a single brass foghorn** only after collecting majority wooden tally sticks | Only one keeper holds the foghorn per term; without strictly more than half the islanders' tally sticks, no commands commit | Believing an exact half split (50% of nodes) can elect a leader—quorum requires strict majority `(N/2) + 1` |
| **Idempotent HTTP PUT vs. Non-Idempotent POST** | **Rubber-stamp press striking the same wax slab repeatedly** (identical imprint) vs. **coin chute dropping a fresh ticket every pull** | Repeated PUT stamps produce the same final resource state; repeated POST pulls spawn duplicate records | Confusing *idempotent* with *safe* (DELETE and PUT mutate server state, so they are idempotent but not safe) |

### Law, Finance, and Professional Certifications

**Room shells:** Wood-paneled maritime admiralty courtroom, Florentine merchant counting-house, marble probate archive, timber-framed guild hall.

**Recurring motif grammar:**
- **Plaintiff / Claimant:** Crimson courier sash; **Defendant:** Charcoal wool cloak.
- **Strict Liability:** Hair-trigger brass bear trap that snaps regardless of careful footsteps.
- **Fiduciary Duty:** Blindfolded custodian holding twin silver balance scales.
- **Liquidity / Cash Flow:** Pouring silver pitcher; **Accrual / Paper Gain:** Chalk tally marks on slate.
- *(Note: describe monetary concepts using gold coins, silver bars, or written words—never numeric currency symbols.)*

| Concept | Concrete Symbol | Mnemonic Bridge | Misconception Trap |
|---|---|---|---|
| **Mailbox Rule (Contract Acceptance)** | **Brass postbox snapping shut as a green wax letter drops in**, while a red revocation pigeon still circles overhead | Acceptance takes effect the moment it is properly dispatched into the postbox; revocations only take effect upon receipt | Applying the Mailbox Rule to *option contracts* or *rejections* (both require actual receipt, not mere dispatch) |
| **FIFO vs. LIFO Inventory in Inflation** | **Tall glass grain silo**—scooping aged cheap grain from the bottom gate vs. fresh expensive grain from the top hatch | Under rising costs, pulling old low-cost grain first (FIFO) leaves lower COGS and higher reported net income | Assuming LIFO produces higher ending inventory valuation during inflation (LIFO leaves older, lower-cost layers on the balance sheet) |
| **Hearsay Exception: Excited Utterance** | **Shattered teacup mid-air as a startled butler blurts out a warning** | Spontaneity under active startling stress cuts off time to fabricate, making the statement admissible despite being out-of-court | Treating a calm written recount given hours later as an excited utterance once the startling stress has subsided |

### Foreign Languages, Vocabulary, and Scripts

**Room shells:** Sun-drenched Mediterranean market square, Kyoto cedar tea-house, Parisian bakery atelier, Nordic harbor boathouse.

**Recurring motif grammar:**
- **Grammatical Gender (if applicable):** Masculine = hammered wrought iron; Feminine = woven crimson silk; Neuter = carved pale cedar.
- **Verb Aspect / Tense:** Completed action = stamped stone tablet; Ongoing action = spinning potter's wheel.
- **Kanji / Hanzi Radicals:** Assign one permanent physical actor per radical (e.g., water radical 氵 = splashing porcelain bucket; person radical 亻 = wooden marionette; roof radical 宀 = curved clay roof tile).

| Concept | Concrete Symbol | Mnemonic Bridge | Misconception Trap |
|---|---|---|---|
| **Japanese 休 (*yasumu* — to rest)** = Person (亻) + Tree (木) | **Wooden marionette slumped peacefully against a mossy cedar trunk** | The person-radical marionette leaning on the tree-radical trunk literally pictures resting in shade | Confusing with 体 (*karada*, body = person + root/origin 本), which adds the horizontal root stroke at the base |
| **Spanish *embarazada* (pregnant) vs. *avergonzada* (embarrassed)** | **Silk-draped cradle overflowing with sun-warmed figs** next to a **blushing terracotta mask hiding behind a fan** | Silk cradle = feminine adjective for pregnant; blushing mask = *avergonzada* (shame/embarrassment) | Falling for the English false cognate and saying *estoy embarazada* to mean "I am embarrassed" |
| **German Dative Preposition *mit* (with)** | **Iron mittens chained to a brass wheelbarrow** | *Mit* = mittens; the dative receiver sits inside the wheelbarrow, signaling every noun following *mit* takes dative case | Using accusative articles after *mit* (*mit den Freund* instead of *mit dem Freund*) |

### History, Humanities, and Policy

**Room shells:** Chronological tapestry gallery (left = earliest, right = latest), candlelit treaty banquet hall, stone aqueduct terrace, iron-rail printing press workshop.

**Recurring motif grammar:**
- **Treaties & Alliances:** Knotted braided ropes or split bronze medallions held by two opposing figures.
- **Economic Collapse / Inflation:** Wheelbarrow spilling worthless torn confetti sheets.
- **Revolutions / Turning Points:** Toppled marble plinth or breached wooden floodgate.
- **Chronology:** Strict left-to-right spatial order inside every room mirrors earliest-to-latest dates.

| Concept | Concrete Symbol | Mnemonic Bridge | Misconception Trap |
|---|---|---|---|
| **Peace of Westphalia (1648) — State Sovereignty** | **Four-walled stone garden fenced with brass survey stakes** as foreign bishops step back outside the gate | Established territorial sovereignty and non-interference in domestic religious/political affairs | Confusing Westphalia (ended Thirty Years' War, 1648) with Congress of Vienna (1815, post-Napoleonic balance of power) |
| **Bretton Woods System (1944) — Gold-Backed Peg** | **Granite alpine lodge table with paper notes chained directly to a heavy gold bullion anvil** | Anchored international currencies to the US currency pegged at a fixed gold conversion rate until 1971 | Assuming Bretton Woods created floating exchange rates (floating rates began only after the 1971 Nixon Shock ended gold convertibility) |
| **Tragedy of the Commons** | **Overgrazed emerald village pasture chewed to brown mud by uncounted stray sheep** | Rational individual shepherds each add one more sheep to shared land without bearing the collective depletion cost | Confusing open-access common-pool resources with privately owned or community-governed commons (Ostrom showed self-governed rules prevent collapse) |

---

## Pre-Blueprint Quality Checklist

Before writing `palace.json`, verify all seven points mentally:

1. **Chunked:** 2–6 rooms total, 3–7 anchors per room.
2. **Zero clichés:** Zero occurrences of any phrase from the Banned Clichés table.
3. **Zero text inside imagery:** Every anchor is paintable without a single letter or label.
4. **Explicit `mnemonic_bridge`:** Every anchor uses a clear phonetic pun, functional metaphor, or numeric hook.
5. **Chained `story_link`:** Anchor `k` physically interacts with or leads into anchor `k+1`.
6. **Zero-leak `recall_cue`:** None of the `recall_cue` prompts contain `concept_term` (or an obvious giveaway substring).
7. **Exam-grade `misconception_trap`:** Every anchor has a genuine common mistake, clear distinction, and 4 plausible, distinct quiz choices.
