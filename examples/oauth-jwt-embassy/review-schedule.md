# Spaced-Repetition Review Schedule: OAuth 2.0 & JWT Security: The Velvet Rope Embassy

> A spatial memory palace for authorization flows, cryptographic token verification, and hardened session defense

- **Domain:** `engineering`
- **Target Audience:** Backend, full-stack, and security engineers designing OAuth 2.0 integrations, hardening token verification, or preparing for architecture reviews
- **Palace Size:** 3 rooms · 12 visual anchors · 24 Anki cards

## 30-Day Retrieval Schedule

| Review Milestone | Target Mode | Session Goal | Done |
| :--- | :--- | :--- | :---: |
| **Day 1** (Same Day) | **Explore → Recall L1 (Guided)** | Walk every room in sequence, read or listen to each walk narrative, inspect all symbols, then complete one full Recall L1 pass. | [ ] |
| **Day 3** (+2 Days) | **Recall L1 → Recall L2 (Blank Pins)** | Re-walk each room in Recall L1, clear every `Again`/`Hard` pin, then switch to Recall L2 (blank numbered pins) to retrieve concepts cold. | [ ] |
| **Day 7** (+1 Week) | **Recall L2 + Boss Round** | Complete a cold Recall L2 walk across all rooms, then clear the **Boss Round** misconception quiz at 85%+ accuracy. | [ ] |
| **Day 14** (+2 Weeks) | **Recall L2 (Reverse Order) + Anki** | Walk rooms in reverse or random order to prevent cue-chaining; drill any weak heatmap anchors and due `card-misconception` Anki cards. | [ ] |
| **Day 30** (+1 Month) | **Eyes-Closed Walk + Boss Round** | Mentally walk every room before opening the HTML palace, verify every anchor in Recall L2, and achieve 100% on the Boss Round. | [ ] |

## Room-by-Room Anchor Checklist

### Room 1: The Diplomatic Lobby (Authorization Code & PKCE Flow)
*A grand circular Art Deco embassy atrium with polished travertine floors, teal limestone colonnades, brass turnstiles beneath a domed clerestory skylight, and four velvet-roped security checkpoints.*

| Pin | Visual Anchor | Concept Term | Zone | D1 | D3 | D7 | D14 | D30 |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| #1 | 🛎️ Four-Bellied Brass Valet Carousel | **OAuth 2.0 Four-Party Role Separation** | `left-wall` | [ ] | [ ] | [ ] | [ ] | [ ] |
| #2 | 📯 Pneumatic Tube & Glass Megaphone | **Authorization Code Exchange vs. Implicit Flow** | `center-left` | [ ] | [ ] | [ ] | [ ] | [ ] |
| #3 | 🌪️ Cast-Iron Smoothie Blender Padlock | **PKCE (Proof Key for Code Exchange)** | `center-right` | [ ] | [ ] | [ ] | [ ] | [ ] |
| #4 | 🦎 Twin-Ticket Coat-Check Chameleon | **State Parameter CSRF Binding** | `right-wall` | [ ] | [ ] | [ ] | [ ] | [ ] |

### Room 2: The Wax-Seal Mint (JWT Structure & Verification)
*A warm terracotta-walled heraldic mint lit by an arched brass skylight, containing a crystal postcard press on the left, a balanced ceiling signet chandelier, a counterfeit butter-stamp trap in the foreground, and a ticking brass sandglass gate on the right.*

| Pin | Visual Anchor | Concept Term | Zone | D1 | D3 | D7 | D14 | D30 |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| #1 | 🪟 Three-Pane Transparent Glass Postcard | **JWT Base64URL Transparency (Signed, Not Encrypted)** | `left-wall` | [ ] | [ ] | [ ] | [ ] | [ ] |
| #2 | 🔏 Caged Signet vs Tin Keyring | **Asymmetric (RS256/ES256) vs. Symmetric (HS256) Signing** | `ceiling` | [ ] | [ ] | [ ] | [ ] | [ ] |
| #3 | 🎭 Chalk-Stamped Rubber Counterfeit Press | **Algorithm Confusion & alg:none Prevention** | `foreground` | [ ] | [ ] | [ ] | [ ] | [ ] |
| #4 | ⏳ Three-Dial Brass Sandglass Gate | **Strict JWT Claim Validation (exp, iss, aud)** | `right-wall` | [ ] | [ ] | [ ] | [ ] | [ ] |

### Room 3: The Velvet Vault (Refresh Tokens, Storage & Revocation)
*A hushed malachite-tiled treasury vault framed by brushed brass safe-deposit alcoves, heavy velvet drapery, a foreground ticket guillotine wired to an alarm bell, a wall of gated apothecary drawers, and a crimson exit pedestal.*

| Pin | Visual Anchor | Concept Term | Zone | D1 | D3 | D7 | D14 | D30 |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| #1 | 🔐 Glass Fishbowl vs Lead-Lined Safe | **HttpOnly SameSite Cookies vs. localStorage XSS Risk** | `left-wall` | [ ] | [ ] | [ ] | [ ] | [ ] |
| #2 | ✂️ Brass Ticket Guillotine & Bell | **Refresh Token Rotation & Reuse Detection** | `foreground` | [ ] | [ ] | [ ] | [ ] | [ ] |
| #3 | 🗄️ Brass Fence & Drawer Locks | **OAuth Scopes vs. Resource-Level RBAC/Ownership** | `center-right` | [ ] | [ ] | [ ] | [ ] | [ ] |
| #4 | 🛂 Portrait Passport vs Blank Keycard | **OIDC ID Token (AuthN) vs. OAuth Access Token (AuthZ)** | `right-wall` | [ ] | [ ] | [ ] | [ ] | [ ] |

## Quick Anki Import Steps

1. Open **Anki Desktop** and click **File → Import...** (or press `Ctrl+Shift+I` / `Cmd+Shift+I`).
2. Select `anki-deck.tsv` from this folder. Anki automatically reads the `#separator:tab`, `#html:true`, and `#tags column:6` header directives.
3. Choose a destination deck (or click **Add** to create a dedicated deck for this palace).
4. Map the 6 columns to your note type (a custom 5-field note type works best, or map Columns 1 & 2 to **Front** and **Back** and Columns 3–5 into extra fields or Back notes; Column 6 maps automatically to **Tags**).
5. Click **Import** and filter by tag `card-recall` on Day 1 and `card-misconception` starting Day 3.
