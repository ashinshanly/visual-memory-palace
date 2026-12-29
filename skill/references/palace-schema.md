# `palace.json` v1 Schema, Spatial Layout & Prompt Guide

## Contents
- [Schema Overview (v1.0)](#schema-overview-v10)
  - [Top-Level Fields](#top-level-fields)
  - [Room Fields](#room-fields)
  - [Anchor Fields](#anchor-fields)
  - [Misconception Trap Object](#misconception-trap-object)
- [Minimal Valid Skeleton](#minimal-valid-skeleton)
- [Coordinate Layout and Spatial Grid Guide](#coordinate-layout-and-spatial-grid-guide)
  - [Bounding Box and Separation Rules](#bounding-box-and-separation-rules)
  - [Zone-to-Coordinate Lookup Table](#zone-to-coordinate-lookup-table)
  - [Pre-Validated Coordinate Templates (3 to 7 Anchors)](#pre-validated-coordinate-templates-3-to-7-anchors)
- [Zero-Text Illustration Prompt Formula](#zero-text-illustration-prompt-formula)
  - [5-Part Prompt Structure](#5-part-prompt-structure)
  - [Good vs. Bad Prompt Examples](#good-vs-bad-prompt-examples)
- [Validator Error Quick-Fix Table](#validator-error-quick-fix-table)

---

## Schema Overview (v1.0)

`palace.json` is the single source of truth shared by `scripts/validate_palace.py`, `scripts/build_palace.py`, and `scripts/export_anki.py`. Always validate `palace.json` before invoking any Agensi image or voice tool.

### Top-Level Fields

| Field | Type | Required | Constraints & Notes |
|---|---|---|---|
| `schema_version` | string | Yes | Must be `"1.0"` |
| `title` | string | Yes | Concise, memorable palace title (e.g., `"OAuth 2.0 & JWT Security: The Velvet Rope Embassy"`) |
| `subtitle` | string | Yes | Short scope line stating what the learner will master |
| `domain` | string | Yes | Exact enum: `medicine`, `engineering`, `law`, `science`, `language`, `history`, `business`, `general` |
| `target_audience` | string | Yes | Who this palace is calibrated for (e.g., `"USMLE Step 1 medical students"`, `"Backend engineers preparing for security reviews"`) |
| `visual_style` | string | Yes | Consistent art direction reused across all room prompts (e.g., `"Editorial gouache and fine ink architectural cutaway, warm lantern lighting, rich museum-atlas color palette"`) |
| `rooms` | array | Yes | **2 to 6** room objects (error outside this range) |

### Room Fields

| Field | Type | Required | Constraints & Notes |
|---|---|---|---|
| `id` | string | Yes | Unique slug across rooms (e.g., `"room-1"`, `"room-2"`) |
| `order` | integer | Yes | Sequential `1..N` matching room walk order |
| `name` | string | Yes | Evocative architectural name + topic focus (e.g., `"The Diplomatic Lobby (Authorization Code & PKCE)"`) |
| `theme_color` | string | Yes | Hex color `#RRGGBB` (used for UI accents and offline SVG room palette; choose distinct colors per room) |
| `setting_description` | string | Yes | 1–3 sentences describing the room's architecture, lighting, and atmosphere |
| `walk_narrative` | string | Yes | **100–180 words** (validator accepts 80–220 recommended range) vivid second-person spoken tour walking sequentially through anchors `1..M` in order; used directly as voiceover script and Web Speech API narration |
| `image_prompt` | string | Yes | Complete zero-text illustration prompt placing every anchor in its matching spatial zone; **MUST** contain an explicit no-text directive (`no text`, `no words`, `no letters`, `no labels`, `zero text`, `textless`, or `without text`) |
| `image_path` | string or `null` | Yes | Local relative/absolute path (`.png`, `.jpg`, `.jpeg`, `.webp`, `.svg`), `https://` URL, or `null` for built-in architectural SVG fallback. Relative paths resolve against `palace.json`'s directory and are base64-embedded by `build_palace.py` |
| `audio_path` | string or `null` | Yes | Local relative/absolute path (`.mp3`, `.wav`, `.ogg`, `.m4a`), `https://` URL, or `null` for built-in browser Web Speech API fallback |
| `anchors` | array | Yes | **3 to 7** anchor objects (error outside this range) |

### Anchor Fields

| Field | Type | Required | Constraints & Notes |
|---|---|---|---|
| `id` | string | Yes | Globally unique across the entire palace (e.g., `"r1-a1"`, `"r1-a2"`, `"r2-a1"`) |
| `order` | integer | Yes | Sequential `1..M` within the room matching the walk path |
| `x` | number | Yes | Horizontal percentage `8..92` (recommended `14..86`) |
| `y` | number | Yes | Vertical percentage `12..88` (recommended `18..80`); pairwise Euclidean distance between any two anchors in the same room MUST be `>= 12.0` |
| `zone` | string | Yes | Exact enum: `left-wall`, `center-left`, `center`, `center-right`, `right-wall`, `foreground`, `ceiling` |
| `symbol_title` | string | Yes | 2–5 word concrete, bizarre, paintable visual object (zero banned clichés) |
| `symbol_icon` | string | Yes | Single emoji or compact icon token rendered on Level 1 Guided Recall pins |
| `symbol_visual` | string | Yes | 1–2 sentences describing what the physical object looks like and is doing in the room |
| `concept_term` | string | Yes | Exact term, drug, protocol, rule, or concept being encoded |
| `concept_detail` | string | Yes | Crisp 2–4 sentence technically accurate explanation |
| `mnemonic_bridge` | string | Yes | 1–2 sentences explicitly explaining WHY the bizarre visual encodes `concept_term` |
| `story_link` | string | Yes | 1–2 sentences describing how this anchor physically interacts with or leads the eye to the next anchor (or next room for the final anchor) |
| `recall_cue` | string | Yes | Short active-recall question referencing the visual anchor—**MUST NOT** contain `concept_term` (case-insensitive, when `len(concept_term) >= 5`) |
| `misconception_trap` | object | Yes | Structured misconception + Boss Round quiz object (see below) |

### Misconception Trap Object

| Field | Type | Required | Constraints & Notes |
|---|---|---|---|
| `trap` | string | Yes | The exact common misconception or tempting wrong shortcut |
| `correction` | string | Yes | Why the trap is wrong and how to distinguish the true rule |
| `quiz_question` | string | Yes | Concrete 1–2 sentence exam-style scenario question |
| `quiz_options` | array | Yes | Exactly **4** non-empty, distinct option strings |
| `correct_index` | integer | Yes | `0`, `1`, `2`, or `3` pointing to the single correct option in `quiz_options` |

---

## Minimal Valid Skeleton

```json
{
  "schema_version": "1.0",
  "title": "Autonomic Pharmacology: The Apothecary Courtyard",
  "subtitle": "Master adrenergic and cholinergic drugs through two vivid rooms",
  "domain": "medicine",
  "target_audience": "Medical and pharmacy students preparing for board exams",
  "visual_style": "Storybook gouache and warm ink architectural cutaway, museum-exhibit lighting, tactile handcrafted props",
  "rooms": [
    {
      "id": "room-1",
      "order": 1,
      "name": "The Lantern Conservatory (Sympathomimetics)",
      "theme_color": "#B45309",
      "setting_description": "A vaulted Victorian glasshouse warmed by brass oil lanterns and terracotta benches.",
      "walk_narrative": "Step through the arched iron door into the Lantern Conservatory, smelling pine resin and warm brass. Immediately on the left stone wall, a single-horned brass rhino wears a crimson lollipop and presses one hoof onto a giant slowing metronome, steadying its frantic beat. Follow the spilled red syrup trail up toward the center-left workbench where an apothecary owl opens its amber eyes wide beside twin copper bellows puffing open bronze windpipes. From those bellows, a jet of warm air blows dry leaves straight across the stone floor to the far right potting table, where an iron garden hose is squeezed tight by a clenched bronze fist until pressure surges inside the nozzle. Walk past the whistling hose and push open the cool mossy archway leading into the Fountain Cloister.",
      "image_prompt": "Wide 16:10 interior architectural cutaway of a vaulted Victorian glasshouse conservatory in storybook gouache and fine ink style, warm amber lantern lighting. On the left stone wall, a brass one-horned rhino wearing a red lollipop holds a hoof on a tall wooden metronome. In the center-left on a potting bench, a wide-eyed tawny owl perches beside twin copper fireplace bellows puffing air into curved bronze pipes. On the right wall table, a clenched bronze gauntlet pinches a thick dark rubber garden hose swelling with water pressure. Rich botanical detail, clear walkable floor path, crisp depth, completely textless illustration, no text, no words, no letters, no labels, no numbers, no signage, no watermarks.",
      "image_path": null,
      "audio_path": null,
      "anchors": [
        {
          "id": "r1-a1",
          "order": 1,
          "x": 20,
          "y": 52,
          "zone": "left-wall",
          "symbol_title": "Lollipop Rhino on Metronome",
          "symbol_icon": "🦏",
          "symbol_visual": "A single-horned brass rhinoceros sucking a crimson lollipop leans calmly against a ticking mahogany metronome, slowing its swinging arm.",
          "concept_term": "Beta-1 Selective Blockers",
          "concept_detail": "Cardioselective agents such as metoprolol and atenolol preferentially antagonize cardiac beta-1 receptors, decreasing SA node firing, AV conduction velocity, and myocardial contractility.",
          "mnemonic_bridge": "One horn equals Beta-1 (one heart), the lollipop encodes the -olol suffix, and pressing the metronome arm down represents slowing heart rate.",
          "story_link": "Crimson syrup drips off the rhino's lollipop onto the flagstones, drawing a glistening trail toward the wide-eyed owl on the central bench.",
          "recall_cue": "Which drug class does the single-horned animal slowing the mahogany metronome represent, and what cardiac effects follow?",
          "misconception_trap": {
            "trap": "Assuming beta-1 selective agents can never trigger bronchospasm at any dose.",
            "correction": "Cardioselectivity is dose-dependent; at high doses these agents also block bronchial beta-2 receptors and can worsen severe asthma.",
            "quiz_question": "A patient with severe brittle asthma receives a very high dose of metoprolol and develops acute wheezing. What best explains this?",
            "quiz_options": [
              "Loss of beta-1 selectivity at high doses leads to bronchial beta-2 blockade",
              "Metoprolol directly stimulates muscarinic M3 receptors in bronchioles",
              "Beta-1 receptors in the lung directly mediate smooth muscle relaxation",
              "Metoprolol triggers bradykinin buildup in pulmonary capillaries"
            ],
            "correct_index": 0
          }
        }
      ]
    }
  ]
}
```
*(In a real blueprint, include 2–6 rooms and 3–7 anchors per room.)*

---

## Coordinate Layout and Spatial Grid Guide

The stage canvas renders rooms in a **16:10** aspect ratio with `(0, 0)` at top-left and `(100, 100)` at bottom-right.

### Bounding Box and Separation Rules

- **Hard validator bounds:** `8 <= x <= 92`, `12 <= y <= 88`, and pairwise Euclidean distance `sqrt((x1 - x2)^2 + (y1 - y2)^2) >= 12.0` within every room.
- **Recommended comfort bounds:** Keep `x` inside `14..86`, `y` inside `18..80`, and pairwise distance `>= 22.0` so pin tooltips and numbered rings never clip against edges or overlap each other on laptop or tablet screens.
- **Pin-to-illustration alignment:** Place each object in `image_prompt` using the exact spatial zone phrase matching its `(x, y)` coordinates so the interactive pin lands directly on or beside the painted object.

### Zone-to-Coordinate Lookup Table

| `zone` | `x` Range | `y` Range | Spatial Phrasing for `image_prompt` |
|---|---|---|---|
| `left-wall` | `12 – 24` | `34 – 68` | `"along the far left wall"`, `"against the left stonework"` |
| `center-left` | `26 – 44` | `24 – 56` | `"in the center-left alcove"`, `"on the left-of-center workbench"` |
| `ceiling` | `30 – 70` | `14 – 26` | `"suspended from the arched ceiling"`, `"hanging overhead in the upper rafters"` |
| `center` | `44 – 58` | `36 – 60` | `"at the center of the room"`, `"standing on the central pedestal"` |
| `foreground` | `28 – 72` | `68 – 82` | `"in the lower foreground near the viewer"`, `"on the front floor tiles"` |
| `center-right` | `58 – 76` | `24 – 56` | `"in the center-right bay"`, `"on the right-of-center display table"` |
| `right-wall` | `78 – 88` | `34 – 68` | `"against the far right wall"`, `"beside the right-hand archway"` |

### Pre-Validated Coordinate Templates (3 to 7 Anchors)

Use these tested layouts directly (all pairwise distances exceed `22.0`) and adjust slightly only if the room geometry needs it:

| Anchors | Pre-Validated `(x, y, zone)` Sequence | Min Pairwise Distance |
|---|---|---|
| **3** | `1:(20, 52, left-wall)` → `2:(50, 38, center)` → `3:(80, 54, right-wall)` | `33.1` |
| **4** | `1:(18, 48, left-wall)` → `2:(40, 32, center-left)` → `3:(64, 62, center-right)` → `4:(82, 42, right-wall)` | `26.9` |
| **5** | `1:(16, 46, left-wall)` → `2:(36, 22, ceiling)` → `3:(46, 74, foreground)` → `4:(66, 36, center-right)` → `5:(84, 62, right-wall)` | `31.2` |
| **6** | `1:(15, 58, left-wall)` → `2:(30, 30, center-left)` → `3:(50, 20, ceiling)` → `4:(48, 76, foreground)` → `5:(70, 34, center-right)` → `6:(85, 62, right-wall)` | `22.4` |
| **7** | `1:(14, 54, left-wall)` → `2:(28, 28, center-left)` → `3:(34, 76, foreground)` → `4:(52, 18, ceiling)` → `5:(54, 50, center)` → `6:(74, 28, center-right)` → `7:(84, 68, right-wall)` | `24.2` |

---

## Zero-Text Illustration Prompt Formula

Image models love sneaking garbled signs, book titles, chalkboards, and infographic labels into educational art. Any text inside a room image breaks Level 1 and Level 2 active recall.

### 5-Part Prompt Structure

Assemble every room's `image_prompt` in this exact order:

1. **Framing & Style:** `"Wide 16:10 interior architectural cutaway scene, <visual_style>, rich depth and clear foreground-to-background separation."`
2. **Architectural Shell & Lighting:** Describe the walls, floor, color palette matching `theme_color`, and light sources.
3. **Zone-Anchored Physical Objects (Anchors 1..M):** Place each anchor explicitly in its zone using concrete visual nouns and physical actions—never technical jargon or acronyms.
4. **Surface Hygiene:** If props include scrolls, books, plaques, or doors, describe them as *blank parchment, wax seals, carved symbols, or plain wood*—never open pages of text, chalkboards, or street signs.
5. **Mandatory Zero-Text Negative Clause (verbatim ending):**
   `"Completely textless illustration: no text, no words, no letters, no numbers, no labels, no signage, no captions, no watermarks."`

### Good vs. Bad Prompt Examples

#### Example 1 — Medicine (Pharmacology Apothecary)

**Bad (FAILS active recall and validator):**
> "Create an educational infographic poster for Beta-Blockers and ACE Inhibitors with glowing orbs, floating text labels for Metoprolol and Lisinopril, arrows showing mechanisms, and a neat chart of side effects."

*Why it fails:* Contains banned clichés (`glowing orbs`, `floating text`), asks for text labels/charts that spoil recall, lacks spatial zones, and omits the mandatory zero-text directive.

**Good (PASSES cleanly):**
> "Wide 16:10 interior architectural cutaway of a sunlit terracotta-and-oak apothecary hall in editorial gouache and crisp ink linework, warm golden morning light streaming through arched windows. Along the far left wall, a single-horned brass rhino sucking a crimson lollipop rests one hoof calmly on a tall wooden metronome. In the center-left alcove, a small bronze ape in a white chef apron coughs in a puff of black pepper beside blank illustrated calendar pages hanging from a peg. In the lower foreground on checkered flagstones, a copper spiral aqueduct spills a foaming waterfall past a blacksmith holding ringing brass bells near his ears. Against the far right wall, an antique iron scales balance an empty wicker cradle wrapped in warning ivy. Clean walkable floor path, distinct silhouettes, completely textless illustration: no text, no words, no letters, no numbers, no labels, no signage, no captions, no watermarks."

#### Example 2 — Engineering (Distributed Systems Lighthouse)

**Bad (FAILS active recall and validator):**
> "A futuristic cyberpunk diagram of Raft consensus with a neon brain leader node, glowing data streams connecting follower servers, floating hologram text saying TERM 1 and QUORUM, and gears turning in the background."

*Why it fails:* Stuffed with banned clichés (`neon brain`, `data streams`, `hologram`, `gears turning`), requests printed text (`TERM 1`, `QUORUM`), and produces unreadable sci-fi noise instead of spatially distinct loci.

**Good (PASSES cleanly):**
> "Wide 16:10 interior cutaway of a stone coastal lighthouse watchroom in warm editorial watercolor and architectural ink, slate-blue dusk outside the curved windows and brass-lamp glow indoors. Along the far left wall, a tall sand hourglass flips upside down beside a brass bell hanging silent on a hook. At the center pedestal, a waxed-coat lighthouse keeper raises one gleaming brass foghorn only while clutching a bundle of notched wooden tally sticks tied with crimson twine. Hanging from the arched ceiling rafters, an iron pendulum swings steadily over an open blank leather logbook stamped with alternating colored wax rings. Against the far right wall, a heavy bolted oak bulkhead splits two miniature brass telegraph desks separated by a thick glass storm pane. Crisp perspective, generous spacing between props, completely textless illustration: no text, no words, no letters, no numbers, no labels, no signage, no captions, no watermarks."

---

## Validator Error Quick-Fix Table

| `validate_palace.py` Message | Root Cause | Fix |
|---|---|---|
| `Cognitive chunking violation: palace has ... rooms; must be 2..6.` | Crammed everything into 1 room or over-split into 7+ | Re-chunk topics into 2–6 thematic rooms (aim for 3–5 anchors each) |
| `cognitive chunking violation (... anchors; must be 3..7)` | Room too sparse (<3) or overcrowded (>7) | Merge weak rooms or split large rooms so every room holds 3–7 anchors |
| `anchors '...' (...) and '...' (...) overlap (distance ... < 12)` | Two pins in the same room sit closer than `12.0` units | Swap in a Pre-Validated Coordinate Template above and update zone descriptions |
| `out of bounds [8, 92]` / `out of bounds [12, 88]` | Pin `x` or `y` sits outside the safe canvas box | Pull edge pins inward into `x: 14..86`, `y: 18..80` |
| `missing explicit zero-text directive` | `image_prompt` lacks a no-text clause | Append the verbatim Mandatory Zero-Text Negative Clause to `image_prompt` |
| `contains weak cliché '...'` | Used a banned generic trope (`glowing orb`, `hologram`, etc.) | Replace with a concrete, paintable physical object from `references/cognitive-design.md` |
| `directly contains concept_term '...'` | `concept_term` appears verbatim inside `recall_cue` | Rewrite `recall_cue` to describe only the visual anchor and its physical action |
| `walk_narrative: has ... words (recommended 80-220)` | Spoken room tour is too brief or too rambling | Tighten or expand `walk_narrative` to 100–180 vivid spoken words walking anchors `1..M` |
| `quiz_options: must be a list of 4 non-empty unique strings` | Missing/duplicate options or invalid `correct_index` | Supply 4 distinct plausible scenario answers and verify `correct_index` (`0..3`) |
| `duplicate ... id` / `expected sequential order` | Copy-pasted ID or skipped `order` number | Renumber `id` as `r{room}-a{anchor}` and `order` cleanly `1..M` |
