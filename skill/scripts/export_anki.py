#!/usr/bin/env python3
"""Standalone Anki TSV and spaced-repetition schedule exporter for Visual Memory Palace.

Runs 100% standalone using only the Python 3 standard library.
CLI:
    python3 export_anki.py <palace.json> --out-dir <dir>
"""

from __future__ import annotations

import argparse
import html
import json
import pathlib
import re
import sys
from typing import Any

OPTION_LETTERS = ("A", "B", "C", "D")
SLUG_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
NEWLINE_RE = re.compile(r"\r\n|\r|\n")


def slugify(text: str, fallback: str = "item") -> str:
    cleaned = SLUG_NON_ALNUM_RE.sub("-", text.strip().lower()).strip("-")
    return cleaned or fallback


def escape_html_field(text: Any) -> str:
    raw = "" if text is None else str(text)
    escaped = html.escape(raw, quote=True)
    escaped = escaped.replace("\t", " ")
    escaped = NEWLINE_RE.sub("<br>", escaped)
    return escaped.strip()


def sanitize_tsv_cell(cell_html: str) -> str:
    # Guarantee no raw tabs or newlines ever slip into a TSV cell.
    cleaned = cell_html.replace("\t", " ")
    cleaned = NEWLINE_RE.sub("<br>", cleaned)
    return cleaned


def escape_md_cell(text: Any) -> str:
    raw = "" if text is None else str(text)
    cleaned = NEWLINE_RE.sub(" ", raw).replace("\t", " ").replace("|", "\\|")
    return " ".join(cleaned.split())


def _truncate_slug(slug: str, max_len: int) -> str:
    if len(slug) <= max_len:
        return slug
    cut = slug[:max_len]
    if "-" in cut and slug[max_len : max_len + 1] != "-":
        cut = cut.rsplit("-", 1)[0]
    return cut.rstrip("-") or slug[:max_len].rstrip("-")


def build_tags(domain: str, palace_title: str, room_order: int, room_name: str, card_kind: str) -> str:
    parts = [
        "memory-palace",
        f"domain-{slugify(domain, 'general')}",
        f"palace-{_truncate_slug(slugify(palace_title, 'palace'), 36)}",
        f"room-{room_order}-{_truncate_slug(slugify(room_name, 'room'), 28)}",
        f"card-{slugify(card_kind, 'recall')}",
    ]
    return " ".join(parts)


def render_anki_tsv(palace: dict[str, Any]) -> tuple[str, int]:
    title = str(palace.get("title", "Memory Palace"))
    domain = str(palace.get("domain", "general"))
    rooms = sorted(
        palace.get("rooms", []),
        key=lambda r: int(r.get("order", 0)) if isinstance(r, dict) else 0,
    )

    lines: list[str] = [
        "#separator:tab",
        "#html:true",
        "#tags column:6",
        "#columns:Front (Visual Cue)\tBack (Concept + Bridge)\tRoom & Story Link\tMisconception Trap\tExtra Detail\tTags",
    ]

    card_count = 0

    for room in rooms:
        if not isinstance(room, dict):
            continue
        r_order = int(room.get("order", 0))
        r_name = str(room.get("name", f"Room {r_order}"))
        r_name_h = escape_html_field(r_name)

        anchors = sorted(
            room.get("anchors", []),
            key=lambda a: int(a.get("order", 0)) if isinstance(a, dict) else 0,
        )

        for anchor in anchors:
            if not isinstance(anchor, dict):
                continue
            a_order = int(anchor.get("order", 0))
            zone_h = escape_html_field(anchor.get("zone", ""))
            icon_h = escape_html_field(anchor.get("symbol_icon", ""))
            sym_title_h = escape_html_field(anchor.get("symbol_title", ""))
            sym_visual_h = escape_html_field(anchor.get("symbol_visual", ""))
            concept_term_h = escape_html_field(anchor.get("concept_term", ""))
            concept_detail_h = escape_html_field(anchor.get("concept_detail", ""))
            bridge_h = escape_html_field(anchor.get("mnemonic_bridge", ""))
            story_h = escape_html_field(anchor.get("story_link", ""))
            recall_cue_h = escape_html_field(anchor.get("recall_cue", ""))

            trap_obj = anchor.get("misconception_trap") or {}
            trap_h = escape_html_field(trap_obj.get("trap", ""))
            correction_h = escape_html_field(trap_obj.get("correction", ""))
            quiz_q_h = escape_html_field(trap_obj.get("quiz_question", ""))
            raw_options = trap_obj.get("quiz_options") or []
            correct_idx = int(trap_obj.get("correct_index", 0))

            # Card 1: Active Visual Recall Card
            recall_front = (
                f"<b>Room {r_order}: {r_name_h} · Pin #{a_order}</b><br>"
                f"<b>{icon_h} {sym_title_h}</b><br><br>"
                f"<i>Visual Scene:</i> {sym_visual_h}<br><br>"
                f"<b>Recall Cue:</b> {recall_cue_h}"
            )
            recall_back = (
                f"<b>{concept_term_h}</b><br><br>"
                f"<b>Mnemonic Bridge:</b> {bridge_h}"
            )
            recall_story = (
                f"<b>Room {r_order}: {r_name_h}</b> (Zone: {zone_h})<br>"
                f"<i>Story Link:</i> {story_h}"
            )
            trap_col = (
                f"<b>Trap:</b> {trap_h}<br>"
                f"<b>Correction:</b> {correction_h}"
            )
            recall_extra = concept_detail_h
            recall_tags = build_tags(domain, title, r_order, r_name, "recall")

            recall_row = "\t".join(
                sanitize_tsv_cell(c)
                for c in (
                    recall_front,
                    recall_back,
                    recall_story,
                    trap_col,
                    recall_extra,
                    recall_tags,
                )
            )
            lines.append(recall_row)
            card_count += 1

            # Card 2: Misconception-Trap Card
            formatted_opts: list[str] = []
            correct_letter = OPTION_LETTERS[correct_idx] if 0 <= correct_idx < 4 else "A"
            correct_opt_h = ""
            for idx, opt in enumerate(raw_options[:4]):
                letter = OPTION_LETTERS[idx]
                opt_h = escape_html_field(opt)
                formatted_opts.append(f"{letter}) {opt_h}")
                if idx == correct_idx:
                    correct_opt_h = opt_h

            trap_front = (
                f"<b>Misconception Boss Check · Room {r_order} · Pin #{a_order}</b><br>"
                f"<i>Anchor:</i> {icon_h} {sym_title_h}<br><br>"
                f"<b>Question:</b> {quiz_q_h}<br><br>"
                + "<br>".join(formatted_opts)
            )
            trap_back = (
                f"<b>Correct Answer: {correct_letter}) {correct_opt_h}</b><br><br>"
                f"<b>Concept:</b> {concept_term_h}<br>"
                f"<b>Why People Miss It:</b> {trap_h}<br>"
                f"<b>Correction:</b> {correction_h}"
            )
            trap_story = (
                f"<b>Room {r_order}: {r_name_h}</b> — Pin #{a_order}: {icon_h} {sym_title_h}<br>"
                f"<i>Mnemonic Bridge:</i> {bridge_h}"
            )
            trap_extra = (
                f"{concept_detail_h}<br><br>"
                f"<i>Story Link:</i> {story_h}"
            )
            trap_tags = build_tags(domain, title, r_order, r_name, "misconception")

            trap_row = "\t".join(
                sanitize_tsv_cell(c)
                for c in (
                    trap_front,
                    trap_back,
                    trap_story,
                    trap_col,
                    trap_extra,
                    trap_tags,
                )
            )
            lines.append(trap_row)
            card_count += 1

    return "\n".join(lines) + "\n", card_count


def render_review_schedule(palace: dict[str, Any], total_cards: int) -> str:
    title = str(palace.get("title", "Memory Palace"))
    subtitle = str(palace.get("subtitle", ""))
    domain = str(palace.get("domain", "general"))
    audience = str(palace.get("target_audience", "Learners"))
    rooms = sorted(
        palace.get("rooms", []),
        key=lambda r: int(r.get("order", 0)) if isinstance(r, dict) else 0,
    )
    total_anchors = sum(
        len(r.get("anchors", [])) for r in rooms if isinstance(r, dict)
    )

    lines: list[str] = [
        f"# Spaced-Repetition Review Schedule: {title}",
        "",
    ]
    if subtitle:
        lines.append(f"> {subtitle}")
        lines.append("")

    lines.extend(
        [
            f"- **Domain:** `{domain}`",
            f"- **Target Audience:** {audience}",
            f"- **Palace Size:** {len(rooms)} rooms · {total_anchors} visual anchors · {total_cards} Anki cards",
            "",
            "## 30-Day Retrieval Schedule",
            "",
            "| Review Milestone | Target Mode | Session Goal | Done |",
            "| :--- | :--- | :--- | :---: |",
            "| **Day 1** (Same Day) | **Explore → Recall L1 (Guided)** | Walk every room in sequence, read or listen to each walk narrative, inspect all symbols, then complete one full Recall L1 pass. | [ ] |",
            "| **Day 3** (+2 Days) | **Recall L1 → Recall L2 (Blank Pins)** | Re-walk each room in Recall L1, clear every `Again`/`Hard` pin, then switch to Recall L2 (blank numbered pins) to retrieve concepts cold. | [ ] |",
            "| **Day 7** (+1 Week) | **Recall L2 + Boss Round** | Complete a cold Recall L2 walk across all rooms, then clear the **Boss Round** misconception quiz at 85%+ accuracy. | [ ] |",
            "| **Day 14** (+2 Weeks) | **Recall L2 (Reverse Order) + Anki** | Walk rooms in reverse or random order to prevent cue-chaining; drill any weak heatmap anchors and due `card-misconception` Anki cards. | [ ] |",
            "| **Day 30** (+1 Month) | **Eyes-Closed Walk + Boss Round** | Mentally walk every room before opening the HTML palace, verify every anchor in Recall L2, and achieve 100% on the Boss Round. | [ ] |",
            "",
            "## Room-by-Room Anchor Checklist",
            "",
        ]
    )

    for room in rooms:
        if not isinstance(room, dict):
            continue
        r_order = int(room.get("order", 0))
        r_name = str(room.get("name", f"Room {r_order}"))
        setting = str(room.get("setting_description", ""))
        lines.append(f"### Room {r_order}: {r_name}")
        if setting:
            lines.append(f"*{setting}*")
        lines.append("")
        lines.append("| Pin | Visual Anchor | Concept Term | Zone | D1 | D3 | D7 | D14 | D30 |")
        lines.append("| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |")

        anchors = sorted(
            room.get("anchors", []),
            key=lambda a: int(a.get("order", 0)) if isinstance(a, dict) else 0,
        )
        for anchor in anchors:
            if not isinstance(anchor, dict):
                continue
            a_order = int(anchor.get("order", 0))
            icon = escape_md_cell(anchor.get("symbol_icon", ""))
            sym_title = escape_md_cell(anchor.get("symbol_title", ""))
            term = escape_md_cell(anchor.get("concept_term", ""))
            zone = escape_md_cell(anchor.get("zone", ""))
            lines.append(
                f"| #{a_order} | {icon} {sym_title} | **{term}** | `{zone}` | [ ] | [ ] | [ ] | [ ] | [ ] |"
            )
        lines.append("")

    lines.extend(
        [
            "## Quick Anki Import Steps",
            "",
            "1. Open **Anki Desktop** and click **File → Import...** (or press `Ctrl+Shift+I` / `Cmd+Shift+I`).",
            "2. Select `anki-deck.tsv` from this folder. Anki automatically reads the `#separator:tab`, `#html:true`, and `#tags column:6` header directives.",
            "3. Choose a destination deck (or click **Add** to create a dedicated deck for this palace).",
            "4. Map the 6 columns to your note type (a custom 5-field note type works best, or map Columns 1 & 2 to **Front** and **Back** and Columns 3–5 into extra fields or Back notes; Column 6 maps automatically to **Tags**).",
            "5. Click **Import** and filter by tag `card-recall` on Day 1 and `card-misconception` starting Day 3.",
            "",
        ]
    )

    return "\n".join(lines)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export a Visual Memory Palace blueprint to Anki TSV and a 30-day review checklist."
    )
    parser.add_argument("palace_json", help="Path to palace.json file.")
    parser.add_argument(
        "--out-dir",
        required=True,
        help="Output directory where anki-deck.tsv and review-schedule.md will be written.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    src = pathlib.Path(args.palace_json)
    out_dir = pathlib.Path(args.out_dir)

    if not src.is_file():
        print(f"Error: blueprint file not found: {src}", file=sys.stderr)
        return 1

    try:
        palace = json.loads(src.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Error: failed to read/parse JSON: {exc}", file=sys.stderr)
        return 1

    if not isinstance(palace, dict) or not isinstance(palace.get("rooms"), list) or not palace["rooms"]:
        print("Error: palace.json must be an object with a non-empty 'rooms' list.", file=sys.stderr)
        return 1

    out_dir.mkdir(parents=True, exist_ok=True)

    tsv_content, total_cards = render_anki_tsv(palace)
    schedule_content = render_review_schedule(palace, total_cards)

    tsv_path = out_dir / "anki-deck.tsv"
    schedule_path = out_dir / "review-schedule.md"

    tsv_path.write_text(tsv_content, encoding="utf-8", newline="\n")
    schedule_path.write_text(schedule_content, encoding="utf-8", newline="\n")

    print(
        f"Exported {total_cards} Anki cards ({total_cards // 2} recall + {total_cards // 2} misconception-trap) "
        f"across {len(palace['rooms'])} rooms."
    )
    print(f"  - Anki Deck:       {tsv_path}")
    print(f"  - Review Schedule: {schedule_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
