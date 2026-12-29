#!/usr/bin/env python3
"""Standalone validator for Visual Memory Palace (palace.json v1.0) blueprints.

Runs 100% standalone using only the Python 3 standard library.
CLI: python3 validate_palace.py <palace.json> [--strict] [--json]
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import sys
from typing import Any

ALLOWED_DOMAINS = frozenset({
    "medicine", "engineering", "law", "science",
    "language", "history", "business", "general",
})
ALLOWED_ZONES = frozenset({
    "left-wall", "center-left", "center", "center-right",
    "right-wall", "foreground", "ceiling",
})

MIN_ROOMS, MAX_ROOMS = 2, 6
MIN_ANCHORS, MAX_ANCHORS = 3, 7
X_MIN, X_MAX = 8.0, 92.0
Y_MIN, Y_MAX = 12.0, 88.0
MIN_PIN_DISTANCE = 12.0
NARRATIVE_MIN_WORDS, NARRATIVE_MAX_WORDS = 80, 220

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
NO_TEXT_RE = re.compile(
    r"\b(?:no|without|zero|never|avoid|forbid(?:s|ding)?)\s+"
    r"(?:any\s+)?(?:embedded\s+|printed\s+|written\s+|readable\s+|visible\s+)?"
    r"(?:text|words|labels|letters|typography|captions|signage)\b"
    r"|\b(?:textless|text[\s-]free)\b",
    re.IGNORECASE,
)

CLICHE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("glowing orb", re.compile(r"\bglowing\s+(?:orb|orbs|sphere|spheres)\b", re.I)),
    ("hologram", re.compile(r"\bhologra(?:m|ms|phic)\b", re.I)),
    ("neon brain", re.compile(r"\bneon\s+brain\b", re.I)),
    ("floating text", re.compile(r"\bfloating\s+text\b", re.I)),
    ("abstract network", re.compile(r"\babstract\s+network\b", re.I)),
    ("digital matrix", re.compile(r"\bdigital\s+matrix\b", re.I)),
    ("data stream", re.compile(r"\bdata\s+streams?\b", re.I)),
    ("light bulb", re.compile(r"\blight\s?bulbs?\b", re.I)),
    ("puzzle piece", re.compile(r"\bpuzzle\s+pieces?\b", re.I)),
    ("gears turning", re.compile(r"\b(?:gears\s+turning|turning\s+gears)\b", re.I)),
)

ANCHOR_TEXT_FIELDS = (
    "symbol_title", "symbol_icon", "symbol_visual", "concept_term",
    "concept_detail", "mnemonic_bridge", "story_link", "recall_cue",
)


def _empty_stats() -> dict[str, int]:
    return {
        "rooms": 0, "anchors": 0,
        "images_needed": 0, "images_present": 0,
        "audio_needed": 0, "audio_present": 0,
    }


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v: Any) -> bool:
    return not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(float(v))


def _is_str(v: Any) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _norm(text: str) -> str:
    return " ".join(text.strip().lower().split())


def _scan_cliches(text: str) -> list[str]:
    return [label for label, pat in CLICHE_PATTERNS if pat.search(text)]


def _validate_anchor(
    anchor: Any,
    a_idx: int,
    total_anchors: int,
    r_label: str,
    seen_anchor_ids: set[str],
    coords: list[tuple[str, float, float]],
    errors: list[str],
    warnings: list[str],
) -> None:
    a_loc = f"{r_label}.anchors[{a_idx}]"
    if not isinstance(anchor, dict):
        errors.append(f"{a_loc}: anchor entry must be an object.")
        return

    anchor_id = anchor.get("id")
    if not _is_str(anchor_id):
        errors.append(f"{a_loc}.id: must be a non-empty string.")
        a_label = a_loc
    else:
        a_label = f"{r_label} anchor '{anchor_id}'"
        if anchor_id in seen_anchor_ids:
            errors.append(f"{a_loc}.id: duplicate anchor id '{anchor_id}' across palace.")
        seen_anchor_ids.add(anchor_id)

    order = anchor.get("order")
    if not _is_int(order):
        errors.append(f"{a_label}.order: must be an integer (1..{total_anchors}).")
    elif order != a_idx + 1:
        errors.append(f"{a_label}.order: expected sequential order {a_idx + 1}, got {order}.")

    x_val, y_val = anchor.get("x"), anchor.get("y")
    x_ok = y_ok = False
    if not _is_num(x_val):
        errors.append(f"{a_label}.x: must be a finite number in [{X_MIN:g}, {X_MAX:g}].")
    elif not (X_MIN <= float(x_val) <= X_MAX):
        errors.append(f"{a_label}.x: {float(x_val):g} out of bounds [{X_MIN:g}, {X_MAX:g}].")
    else:
        x_ok = True

    if not _is_num(y_val):
        errors.append(f"{a_label}.y: must be a finite number in [{Y_MIN:g}, {Y_MAX:g}].")
    elif not (Y_MIN <= float(y_val) <= Y_MAX):
        errors.append(f"{a_label}.y: {float(y_val):g} out of bounds [{Y_MIN:g}, {Y_MAX:g}].")
    else:
        y_ok = True

    if x_ok and y_ok:
        cid = anchor_id if _is_str(anchor_id) else f"#{a_idx + 1}"
        coords.append((cid, float(x_val), float(y_val)))

    zone = anchor.get("zone")
    if not isinstance(zone, str) or zone not in ALLOWED_ZONES:
        errors.append(f"{a_label}.zone: must be one of: {', '.join(sorted(ALLOWED_ZONES))}.")

    for field in ANCHOR_TEXT_FIELDS:
        if not _is_str(anchor.get(field)):
            errors.append(f"{a_label}.{field}: must be a non-empty string.")

    for field in ("symbol_title", "symbol_visual"):
        val = anchor.get(field)
        if isinstance(val, str):
            for cliche in _scan_cliches(val):
                warnings.append(
                    f"{a_label}.{field}: contains weak cliché '{cliche}'; use a concrete physical object."
                )

    term, cue = anchor.get("concept_term"), anchor.get("recall_cue")
    if _is_str(term) and _is_str(cue):
        norm_term = _norm(term)
        if len(norm_term) >= 5 and norm_term in _norm(cue):
            warnings.append(
                f"{a_label}.recall_cue: directly contains concept_term '{term.strip()}', spoiling Level 1 recall."
            )

    trap_obj = anchor.get("misconception_trap")
    if not isinstance(trap_obj, dict):
        errors.append(f"{a_label}.misconception_trap: must be an object.")
        return

    for field in ("trap", "correction", "quiz_question"):
        if not _is_str(trap_obj.get(field)):
            errors.append(f"{a_label}.misconception_trap.{field}: must be a non-empty string.")

    options = trap_obj.get("quiz_options")
    if not isinstance(options, list) or len(options) != 4:
        errors.append(f"{a_label}.misconception_trap.quiz_options: must be a list of 4 non-empty unique strings.")
    else:
        seen_opts: set[str] = set()
        for o_idx, opt in enumerate(options):
            if not _is_str(opt):
                errors.append(f"{a_label}.misconception_trap.quiz_options[{o_idx}]: must be a non-empty string.")
            else:
                key = _norm(opt)
                if key in seen_opts:
                    errors.append(f"{a_label}.misconception_trap.quiz_options[{o_idx}]: duplicate option '{opt.strip()}'.")
                seen_opts.add(key)

    c_idx = trap_obj.get("correct_index")
    if not _is_int(c_idx) or not (0 <= c_idx <= 3):
        errors.append(f"{a_label}.misconception_trap.correct_index: must be an integer in 0..3.")


def _validate_room(
    room: Any,
    r_idx: int,
    total_rooms: int,
    seen_room_ids: set[str],
    seen_anchor_ids: set[str],
    stats: dict[str, int],
    errors: list[str],
    warnings: list[str],
) -> None:
    r_loc = f"rooms[{r_idx}]"
    if not isinstance(room, dict):
        errors.append(f"{r_loc}: room entry must be an object.")
        return

    room_id = room.get("id")
    if not _is_str(room_id):
        errors.append(f"{r_loc}.id: must be a non-empty string.")
        r_label = r_loc
    else:
        r_label = f"room '{room_id}'"
        if room_id in seen_room_ids:
            errors.append(f"{r_loc}.id: duplicate room id '{room_id}'.")
        seen_room_ids.add(room_id)

    order = room.get("order")
    if not _is_int(order):
        errors.append(f"{r_label}.order: must be an integer (1..{total_rooms}).")
    elif order != r_idx + 1:
        errors.append(f"{r_label}.order: expected sequential order {r_idx + 1}, got {order}.")

    for field in ("name", "setting_description"):
        if not _is_str(room.get(field)):
            errors.append(f"{r_label}.{field}: must be a non-empty string.")

    color = room.get("theme_color")
    if not isinstance(color, str) or not HEX_COLOR_RE.match(color):
        errors.append(f"{r_label}.theme_color: must match '#RRGGBB' hex format.")

    narrative = room.get("walk_narrative")
    if not _is_str(narrative):
        errors.append(f"{r_label}.walk_narrative: must be a non-empty string.")
    else:
        wc = len(narrative.split())
        if wc < NARRATIVE_MIN_WORDS or wc > NARRATIVE_MAX_WORDS:
            warnings.append(
                f"{r_label}.walk_narrative: has {wc} words (recommended {NARRATIVE_MIN_WORDS}-{NARRATIVE_MAX_WORDS})."
            )

    prompt = room.get("image_prompt")
    if not _is_str(prompt):
        errors.append(f"{r_label}.image_prompt: must be a non-empty string.")
    else:
        if not NO_TEXT_RE.search(prompt):
            errors.append(
                f"{r_label}.image_prompt: missing explicit zero-text directive "
                "(e.g. 'no text', 'without text', 'no words', 'no labels', 'no letters')."
            )
        for cliche in _scan_cliches(prompt):
            warnings.append(
                f"{r_label}.image_prompt: contains weak cliché '{cliche}'; replace with a concrete physical object."
            )

    for media_field, need_key, have_key in (
        ("image_path", "images_needed", "images_present"),
        ("audio_path", "audio_needed", "audio_present"),
    ):
        if media_field not in room:
            errors.append(f"{r_label}.{media_field}: required field (string path/URL or null).")
        else:
            val = room.get(media_field)
            if val is None:
                stats[need_key] += 1
            elif _is_str(val):
                stats[have_key] += 1
            else:
                errors.append(f"{r_label}.{media_field}: must be a non-empty string or null.")

    anchors = room.get("anchors")
    if not isinstance(anchors, list):
        errors.append(f"{r_label}.anchors: must be a list.")
        return

    stats["anchors"] += len(anchors)
    if not (MIN_ANCHORS <= len(anchors) <= MAX_ANCHORS):
        errors.append(
            f"{r_label}.anchors: cognitive chunking violation ({len(anchors)} anchors; "
            f"must be {MIN_ANCHORS}..{MAX_ANCHORS})."
        )

    coords: list[tuple[str, float, float]] = []
    for a_idx, anchor in enumerate(anchors):
        _validate_anchor(anchor, a_idx, len(anchors), r_label, seen_anchor_ids, coords, errors, warnings)

    for i in range(len(coords)):
        id1, x1, y1 = coords[i]
        for j in range(i + 1, len(coords)):
            id2, x2, y2 = coords[j]
            dist = math.hypot(x1 - x2, y1 - y2)
            if dist < MIN_PIN_DISTANCE:
                errors.append(
                    f"{r_label}: anchors '{id1}' ({x1:g},{y1:g}) and '{id2}' ({x2:g},{y2:g}) "
                    f"overlap (distance {dist:.2f} < {MIN_PIN_DISTANCE:g})."
                )


def _build_report(
    errors: list[str], warnings: list[str], stats: dict[str, int], strict: bool
) -> dict[str, Any]:
    eff_errors = list(errors)
    eff_warnings = list(warnings)
    if strict and eff_warnings:
        eff_errors.extend(f"[strict] {w}" for w in eff_warnings)
        eff_warnings = []

    img_need, aud_need = stats["images_needed"], stats["audio_needed"]
    return {
        "valid": len(eff_errors) == 0,
        "strict": strict,
        "errors": eff_errors,
        "warnings": eff_warnings,
        "stats": stats,
        "tool_run_estimate": {
            "images_needed": img_need,
            "images_already_present": stats["images_present"],
            "audio_needed": aud_need,
            "audio_already_present": stats["audio_present"],
            "illustrated_mode_runs": img_need,
            "illustrated_plus_audio_runs": img_need + aud_need,
            "zero_cost_svg_mode_runs": 0,
        },
    }


def validate_palace_data(data: Any, strict: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    stats = _empty_stats()

    if not isinstance(data, dict):
        errors.append("Root JSON value must be an object.")
        return _build_report(errors, warnings, stats, strict)

    if data.get("schema_version") != "1.0":
        errors.append("Top-level 'schema_version' must be the string '1.0'.")

    for field in ("title", "subtitle", "target_audience", "visual_style"):
        if not _is_str(data.get(field)):
            errors.append(f"Top-level '{field}' must be a non-empty string.")

    domain = data.get("domain")
    if not isinstance(domain, str) or domain not in ALLOWED_DOMAINS:
        errors.append(f"Top-level 'domain' must be one of: {', '.join(sorted(ALLOWED_DOMAINS))}.")

    rooms = data.get("rooms")
    if not isinstance(rooms, list):
        errors.append("Top-level 'rooms' must be a list.")
        return _build_report(errors, warnings, stats, strict)

    stats["rooms"] = len(rooms)
    if not (MIN_ROOMS <= len(rooms) <= MAX_ROOMS):
        errors.append(
            f"Cognitive chunking violation: palace has {len(rooms)} rooms; must be {MIN_ROOMS}..{MAX_ROOMS}."
        )

    seen_room_ids: set[str] = set()
    seen_anchor_ids: set[str] = set()
    for r_idx, room in enumerate(rooms):
        _validate_room(room, r_idx, len(rooms), seen_room_ids, seen_anchor_ids, stats, errors, warnings)

    return _build_report(errors, warnings, stats, strict)


def format_human_report(report: dict[str, Any], source_path: str) -> str:
    status = "PASS" if report["valid"] else "FAIL"
    tag = " (strict)" if report["strict"] else ""
    st = report["stats"]
    est = report["tool_run_estimate"]
    lines = [
        f"Visual Memory Palace Validation: {status}{tag}",
        f"File: {source_path}",
        f"Summary: {st['rooms']} rooms, {st['anchors']} anchors",
        "",
    ]
    if report["errors"]:
        lines.append(f"Errors ({len(report['errors'])}):")
        lines.extend(f"  [ERROR] {e}" for e in report["errors"])
        lines.append("")
    if report["warnings"]:
        lines.append(f"Warnings ({len(report['warnings'])}):")
        lines.extend(f"  [WARN]  {w}" for w in report["warnings"])
        lines.append("")

    lines.extend([
        "Agensi Tool Run Count Estimate:",
        f"  - Images needed: {est['images_needed']} room illustration(s) (1 per room where image_path is null; {est['images_already_present']} set)",
        f"  - Audio needed: {est['audio_needed']} spoken voice track(s) (optional; {est['audio_already_present']} set)",
        f"  - Illustrated mode: {est['illustrated_mode_runs']} image tool run(s)",
        f"  - Illustrated + Audio mode: {est['images_needed']} image + {est['audio_needed']} voice = {est['illustrated_plus_audio_runs']} total tool run(s)",
        "  - Zero-Cost Offline SVG mode: 0 tool runs (built-in architectural SVG + browser voice)",
    ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a palace.json v1.0 Visual Memory Palace blueprint.")
    parser.add_argument("palace_json", help="Path to palace.json file.")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as errors.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON report.")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)

    path = pathlib.Path(args.palace_json)
    if not path.is_file():
        report = _build_report([f"Blueprint file not found: {path}"], [], _empty_stats(), args.strict)
    else:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            report = _build_report([f"Failed to read/parse JSON: {exc}"], [], _empty_stats(), args.strict)
        else:
            report = validate_palace_data(data, strict=args.strict)

    if args.as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(format_human_report(report, str(path)))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
