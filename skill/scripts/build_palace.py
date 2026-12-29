#!/usr/bin/env python3
"""Compile a Visual Memory Palace JSON blueprint into a standalone offline HTML app.

Usage:
    python3 build_palace.py <palace.json> --out <output.html> [--no-embed-media]

Standard library only. Zero network calls, zero external CDN dependencies.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import mimetypes
from pathlib import Path
import re
import sys
from typing import Any

IMAGE_MIME_MAP = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".gif": "image/gif",
}

AUDIO_MIME_MAP = {
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".m4a": "audio/mp4",
    ".aac": "audio/aac",
    ".webm": "audio/webm",
}

FALLBACK_ROOM_COLORS = (
    "#2A6F7B",
    "#8C3B2B",
    "#3D5A47",
    "#5B4B7A",
    "#8A5A2B",
    "#2E5266",
)

HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def _is_remote_or_data_uri(value: str) -> bool:
    lower = value.lower()
    return (
        lower.startswith("https://")
        or lower.startswith("http://")
        or lower.startswith("data:")
    )


def _resolve_media_path(
    raw_value: Any,
    base_dir: Path,
    allowed_mimes: dict[str, str],
    embed_media: bool,
    media_label: str,
) -> tuple[str | None, bool]:
    """Resolve and optionally base64-embed a media path.

    Returns (resolved_src_or_none, was_embedded).
    """
    if raw_value is None:
        return None, False
    if not isinstance(raw_value, str):
        print(
            f"Warning: ignoring non-string {media_label} path: {raw_value!r}",
            file=sys.stderr,
        )
        return None, False

    cleaned = raw_value.strip()
    if not cleaned:
        return None, False

    if _is_remote_or_data_uri(cleaned):
        return cleaned, cleaned.lower().startswith("data:")

    if not embed_media:
        return cleaned, False

    candidate = Path(cleaned)
    if not candidate.is_absolute():
        candidate = (base_dir / candidate).resolve()

    if not candidate.is_file():
        print(
            f"Warning: {media_label} file not found, falling back gracefully: {candidate}",
            file=sys.stderr,
        )
        return None, False

    ext = candidate.suffix.lower()
    mime = allowed_mimes.get(ext)
    if mime is None:
        guessed, _ = mimetypes.guess_type(str(candidate))
        if guessed and (
            (media_label == "image" and guessed.startswith("image/"))
            or (media_label == "audio" and guessed.startswith("audio/"))
        ):
            mime = guessed
        else:
            print(
                f"Warning: unsupported {media_label} format '{ext}', skipping: {candidate}",
                file=sys.stderr,
            )
            return None, False

    try:
        payload_bytes = candidate.read_bytes()
    except OSError as exc:
        print(
            f"Warning: could not read {media_label} file {candidate}: {exc}",
            file=sys.stderr,
        )
        return None, False

    encoded = base64.b64encode(payload_bytes).decode("ascii")
    return f"data:{mime};base64,{encoded}", True


def _sanitize_theme_color(raw_color: Any, index: int) -> str:
    if isinstance(raw_color, str) and HEX_COLOR_RE.match(raw_color.strip()):
        return raw_color.strip().upper()
    return FALLBACK_ROOM_COLORS[index % len(FALLBACK_ROOM_COLORS)]


def _normalize_anchor(raw: dict[str, Any], room_index: int, anchor_index: int) -> dict[str, Any]:
    trap_raw = raw.get("misconception_trap")
    if not isinstance(trap_raw, dict):
        trap_raw = {}

    options_raw = trap_raw.get("quiz_options")
    options = (
        [str(item) for item in options_raw]
        if isinstance(options_raw, list) and options_raw
        else ["Option A", "Option B", "Option C", "Option D"]
    )
    correct_idx = trap_raw.get("correct_index", 0)
    if not isinstance(correct_idx, int) or not (0 <= correct_idx < len(options)):
        correct_idx = 0

    try:
        x_val = float(raw.get("x", 50))
    except (TypeError, ValueError):
        x_val = 50.0
    try:
        y_val = float(raw.get("y", 50))
    except (TypeError, ValueError):
        y_val = 50.0

    x_val = max(4.0, min(96.0, x_val))
    y_val = max(6.0, min(94.0, y_val))

    order_val = raw.get("order", anchor_index + 1)
    if not isinstance(order_val, int):
        order_val = anchor_index + 1

    return {
        "id": str(raw.get("id") or f"r{room_index + 1}-a{anchor_index + 1}"),
        "order": order_val,
        "x": round(x_val, 2),
        "y": round(y_val, 2),
        "zone": str(raw.get("zone") or "center"),
        "symbol_title": str(raw.get("symbol_title") or f"Anchor {anchor_index + 1}"),
        "symbol_icon": str(raw.get("symbol_icon") or "◈"),
        "symbol_visual": str(raw.get("symbol_visual") or ""),
        "concept_term": str(raw.get("concept_term") or ""),
        "concept_detail": str(raw.get("concept_detail") or ""),
        "mnemonic_bridge": str(raw.get("mnemonic_bridge") or ""),
        "story_link": str(raw.get("story_link") or ""),
        "recall_cue": str(raw.get("recall_cue") or ""),
        "misconception_trap": {
            "trap": str(trap_raw.get("trap") or ""),
            "correction": str(trap_raw.get("correction") or ""),
            "quiz_question": str(trap_raw.get("quiz_question") or ""),
            "quiz_options": options,
            "correct_index": correct_idx,
        },
    }


def prepare_palace_payload(
    raw_data: dict[str, Any],
    base_dir: Path,
    embed_media: bool,
) -> tuple[dict[str, Any], dict[str, int]]:
    """Validate minimal structure, normalize fields, and embed media assets."""
    if not isinstance(raw_data, dict):
        raise ValueError("Palace JSON root must be an object.")

    rooms_raw = raw_data.get("rooms")
    if not isinstance(rooms_raw, list) or not rooms_raw:
        raise ValueError("Palace JSON must contain a non-empty 'rooms' list.")

    stats = {
        "rooms": 0,
        "anchors": 0,
        "embedded_images": 0,
        "embedded_audio": 0,
    }

    indexed_rooms = list(enumerate(rooms_raw))
    indexed_rooms.sort(
        key=lambda pair: (
            pair[1].get("order", pair[0] + 1)
            if isinstance(pair[1], dict) and isinstance(pair[1].get("order"), int)
            else pair[0] + 1,
            pair[0],
        )
    )

    rooms_out: list[dict[str, Any]] = []
    for room_idx, (_, room_raw) in enumerate(indexed_rooms):
        if not isinstance(room_raw, dict):
            raise ValueError(f"Room at index {room_idx} must be an object.")

        anchors_raw = room_raw.get("anchors")
        if not isinstance(anchors_raw, list) or not anchors_raw:
            raise ValueError(f"Room '{room_raw.get('id', room_idx)}' must have anchors.")

        indexed_anchors = list(enumerate(anchors_raw))
        indexed_anchors.sort(
            key=lambda pair: (
                pair[1].get("order", pair[0] + 1)
                if isinstance(pair[1], dict) and isinstance(pair[1].get("order"), int)
                else pair[0] + 1,
                pair[0],
            )
        )

        anchors_out = [
            _normalize_anchor(anchor_raw, room_idx, anchor_idx)
            for anchor_idx, (_, anchor_raw) in enumerate(indexed_anchors)
            if isinstance(anchor_raw, dict)
        ]

        img_src, img_embedded = _resolve_media_path(
            room_raw.get("image_path"),
            base_dir,
            IMAGE_MIME_MAP,
            embed_media,
            "image",
        )
        aud_src, aud_embedded = _resolve_media_path(
            room_raw.get("audio_path"),
            base_dir,
            AUDIO_MIME_MAP,
            embed_media,
            "audio",
        )

        if img_embedded:
            stats["embedded_images"] += 1
        if aud_embedded:
            stats["embedded_audio"] += 1

        stats["rooms"] += 1
        stats["anchors"] += len(anchors_out)

        order_val = room_raw.get("order", room_idx + 1)
        if not isinstance(order_val, int):
            order_val = room_idx + 1

        rooms_out.append(
            {
                "id": str(room_raw.get("id") or f"room-{room_idx + 1}"),
                "order": order_val,
                "name": str(room_raw.get("name") or f"Room {room_idx + 1}"),
                "theme_color": _sanitize_theme_color(
                    room_raw.get("theme_color"), room_idx
                ),
                "setting_description": str(room_raw.get("setting_description") or ""),
                "walk_narrative": str(room_raw.get("walk_narrative") or ""),
                "image_prompt": str(room_raw.get("image_prompt") or ""),
                "image_path": img_src,
                "audio_path": aud_src,
                "anchors": anchors_out,
            }
        )

    payload = {
        "schema_version": str(raw_data.get("schema_version") or "1.0"),
        "title": str(raw_data.get("title") or "Visual Memory Palace"),
        "subtitle": str(raw_data.get("subtitle") or ""),
        "domain": str(raw_data.get("domain") or "general"),
        "target_audience": str(raw_data.get("target_audience") or ""),
        "visual_style": str(raw_data.get("visual_style") or ""),
        "rooms": rooms_out,
    }
    return payload, stats


def safe_json_for_script(data: Any) -> str:
    """Serialize JSON safely for embedding inside a <script> element."""
    serialized = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return (
        serialized.replace("</", "<\\/")
        .replace("<!--", "<\\!--")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def render_palace_html(payload: dict[str, Any]) -> str:
    """Assemble the complete self-contained single-file HTML document."""
    title_escaped = html.escape(payload["title"], quote=True)
    subtitle_escaped = html.escape(payload.get("subtitle") or "", quote=True)
    domain_escaped = html.escape(payload.get("domain") or "general", quote=True)
    json_blob = safe_json_for_script(payload)

    doc = HTML_TEMPLATE
    doc = doc.replace("__PALACE_TITLE__", title_escaped)
    doc = doc.replace("__PALACE_SUBTITLE__", subtitle_escaped)
    doc = doc.replace("__PALACE_DOMAIN__", domain_escaped)
    doc = doc.replace("__CSS_STYLES__", CSS_TEMPLATE)
    doc = doc.replace("__PALACE_JSON__", json_blob)
    doc = doc.replace("__APP_SCRIPT__", JS_TEMPLATE)
    return doc


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compile a Visual Memory Palace JSON blueprint into an offline HTML app."
    )
    parser.add_argument(
        "palace_json",
        type=Path,
        help="Path to the palace.json blueprint file.",
    )
    parser.add_argument(
        "--out",
        "-o",
        type=Path,
        required=True,
        help="Output path for the generated standalone HTML file.",
    )
    parser.add_argument(
        "--no-embed-media",
        action="store_true",
        help="Keep local image/audio paths as references instead of embedding base64 data URIs.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    input_path: Path = args.palace_json
    output_path: Path = args.out

    if not input_path.is_file():
        print(f"Error: input blueprint not found: {input_path}", file=sys.stderr)
        return 1

    try:
        raw_text = input_path.read_text(encoding="utf-8")
        raw_data = json.loads(raw_text)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Error: failed to read or parse JSON '{input_path}': {exc}", file=sys.stderr)
        return 1

    try:
        payload, stats = prepare_palace_payload(
            raw_data,
            base_dir=input_path.resolve().parent,
            embed_media=not args.no_embed_media,
        )
    except ValueError as exc:
        print(f"Error: invalid palace blueprint: {exc}", file=sys.stderr)
        return 1

    html_output = render_palace_html(payload)

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html_output, encoding="utf-8")
    except OSError as exc:
        print(f"Error: failed to write HTML output '{output_path}': {exc}", file=sys.stderr)
        return 1

    size_kb = len(html_output.encode("utf-8")) / 1024.0
    print(
        f"Built Visual Memory Palace: {output_path} "
        f"({stats['rooms']} rooms, {stats['anchors']} anchors, "
        f"{stats['embedded_images']} embedded images, "
        f"{stats['embedded_audio']} embedded audio tracks, {size_kb:.1f} KB)"
    )
    return 0


CSS_TEMPLATE = r"""
:root {
  color-scheme: light dark;
  --room-accent: #2A6F7B;
  --room-accent-ink: light-dark(var(--room-accent), color-mix(in srgb, var(--room-accent) 54%, #F6EFE4));

  --bg-canvas: light-dark(#F5EFE4, #121110);
  --bg-canvas-edge: light-dark(#EBE2D2, #0C0B0A);
  --bg-surface: light-dark(#FCF9F2, #1B1917);
  --bg-elevated: light-dark(#EFE7D8, #24211E);
  --bg-inset: light-dark(#F3ECDF, #161412);

  --ink-primary: light-dark(#1F1B17, #F1EAE0);
  --ink-secondary: light-dark(#524A40, #BEB4A5);
  --ink-muted: light-dark(#7A7063, #8D8376);

  --border-hairline: light-dark(#DDD1BD, #322D28);
  --border-strong: light-dark(#C2B299, #4A423A);

  --status-unseen: light-dark(#8C8274, #8D857A);
  --status-learning: light-dark(#B97210, #E3A53B);
  --status-mastered: light-dark(#267353, #4CB586);
  --status-danger: light-dark(#A53328, #E2695C);

  --trap-bg: light-dark(#FBF0ED, #291816);
  --trap-border: light-dark(#DFB1A8, #5C2B25);
  --bridge-bg: light-dark(#F2F6F5, #182322);

  --shadow-soft: light-dark(0 6px 24px rgba(38, 29, 17, 0.08), 0 10px 30px rgba(0, 0, 0, 0.45));
  --shadow-pin: light-dark(0 4px 14px rgba(24, 19, 12, 0.28), 0 6px 18px rgba(0, 0, 0, 0.65));

  --font-serif: "Iowan Old Style", "Palatino Linotype", "Book Antiqua", Palatino, Georgia, "Times New Roman", serif;
  --font-sans: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  --font-mono: ui-monospace, "SFMono-Regular", Menlo, Monaco, Consolas, monospace;

  --radius-sm: 6px;
  --radius-md: 11px;
  --radius-lg: 16px;
}

:root:has(> head > meta[name="color-scheme"][content="dark"]),
:root[data-theme="dark"] {
  color-scheme: dark;
}

:root:has(> head > meta[name="color-scheme"][content="light"]),
:root[data-theme="light"] {
  color-scheme: light;
}

*, *::before, *::after {
  box-sizing: border-box;
}

[hidden] {
  display: none !important;
}

html {
  scroll-behavior: smooth;
  -webkit-font-smoothing: antialiased;
}

body {
  margin: 0;
  font-family: var(--font-sans);
  color: var(--ink-primary);
  background:
    radial-gradient(ellipse 90% 50% at 50% 0%, color-mix(in srgb, var(--room-accent) 9%, transparent), transparent 65%),
    linear-gradient(180deg, var(--bg-canvas) 0%, var(--bg-canvas-edge) 100%);
  min-height: 100vh;
  line-height: 1.55;
}

button, input, textarea, select {
  font: inherit;
  color: inherit;
}

button {
  cursor: pointer;
}

button:focus-visible,
a:focus-visible,
summary:focus-visible,
textarea:focus-visible,
input:focus-visible {
  outline: 2px solid var(--room-accent);
  outline-offset: 2px;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.app-shell {
  max-width: 1380px;
  margin: 0 auto;
  padding: 20px 22px 64px;
}

/* Top Architectural Header */
.palace-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  padding-bottom: 18px;
  border-bottom: 1px solid var(--border-hairline);
}

.title-block {
  min-width: 0;
  flex: 1;
}

.eyebrow-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 6px;
}

.domain-chip {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  padding: 3px 9px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--room-accent) 14%, var(--bg-surface));
  color: var(--room-accent-ink);
  border: 1px solid color-mix(in srgb, var(--room-accent) 32%, var(--border-hairline));
}

.atlas-tag {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--ink-muted);
  letter-spacing: 0.04em;
}

.palace-title {
  margin: 0;
  font-family: var(--font-serif);
  font-size: clamp(1.45rem, 2.5vw, 2.05rem);
  font-weight: 700;
  letter-spacing: -0.015em;
  line-height: 1.18;
  color: var(--ink-primary);
}

.palace-subtitle {
  margin: 5px 0 0;
  font-size: 0.94rem;
  color: var(--ink-secondary);
  max-width: 72ch;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
  flex-wrap: wrap;
}

.mastery-pill {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 6px 13px 6px 8px;
  border-radius: 999px;
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  box-shadow: var(--shadow-soft);
  transition: border-color 0.2s ease, transform 0.15s ease;
}

.mastery-pill:hover {
  border-color: var(--border-strong);
  transform: translateY(-1px);
}

.ring-wrap {
  width: 34px;
  height: 34px;
  position: relative;
  display: grid;
  place-items: center;
}

.ring-svg {
  width: 34px;
  height: 34px;
  transform: rotate(-90deg);
}

.ring-track {
  fill: none;
  stroke: var(--border-hairline);
  stroke-width: 3.4;
}

.ring-progress {
  fill: none;
  stroke: var(--status-mastered);
  stroke-width: 3.4;
  stroke-linecap: round;
  transition: stroke-dashoffset 0.35s ease;
}

.ring-pct {
  position: absolute;
  font-family: var(--font-mono);
  font-size: 0.62rem;
  font-weight: 700;
  color: var(--ink-primary);
}

.mastery-meta {
  text-align: left;
  line-height: 1.2;
}

.mastery-meta strong {
  display: block;
  font-size: 0.78rem;
  font-weight: 700;
}

.mastery-meta span {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  color: var(--ink-muted);
}

.icon-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-hairline);
  background: var(--bg-surface);
  color: var(--ink-primary);
  font-size: 0.82rem;
  font-weight: 500;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}

.icon-btn:hover {
  background: var(--bg-elevated);
  border-color: var(--border-strong);
}

.icon-btn svg {
  width: 15px;
  height: 15px;
  flex-shrink: 0;
}

/* Theme toggle icon visibility follows resolved scheme cleanly */
.theme-toggle .theme-opt-dark { display: inline-flex; align-items: center; gap: 6px; }
.theme-toggle .theme-opt-light { display: none; align-items: center; gap: 6px; }

@media (prefers-color-scheme: dark) {
  :root:not(:has(> head > meta[name="color-scheme"][content="light"])):not([data-theme="light"]) .theme-toggle .theme-opt-dark {
    display: none;
  }
  :root:not(:has(> head > meta[name="color-scheme"][content="light"])):not([data-theme="light"]) .theme-toggle .theme-opt-light {
    display: inline-flex;
  }
}

:root:has(> head > meta[name="color-scheme"][content="dark"]) .theme-toggle .theme-opt-dark,
:root[data-theme="dark"] .theme-toggle .theme-opt-dark {
  display: none;
}

:root:has(> head > meta[name="color-scheme"][content="dark"]) .theme-toggle .theme-opt-light,
:root[data-theme="dark"] .theme-toggle .theme-opt-light {
  display: inline-flex;
}

/* Room Floorplan Bar */
.floorplan-bar {
  display: flex;
  gap: 10px;
  overflow-x: auto;
  padding: 14px 0 8px;
  scrollbar-width: thin;
}

.room-tab {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 210px;
  flex: 1 1 0;
  padding: 11px 14px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-hairline);
  background: var(--bg-surface);
  text-align: left;
  transition: border-color 0.18s ease, background-color 0.18s ease, box-shadow 0.18s ease;
}

.room-tab:hover {
  border-color: var(--border-strong);
  background: var(--bg-elevated);
}

.room-tab[aria-selected="true"] {
  border-color: var(--tab-accent, var(--room-accent));
  box-shadow: inset 0 -3px 0 var(--tab-accent, var(--room-accent)), var(--shadow-soft);
  background: var(--bg-surface);
}

.room-tab-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.room-tab-index {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--ink-muted);
}

.room-swatch {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--tab-accent, var(--room-accent));
  flex-shrink: 0;
}

.room-tab-pct {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--ink-secondary);
}

.room-tab-name {
  font-family: var(--font-serif);
  font-size: 0.96rem;
  font-weight: 700;
  color: var(--ink-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.room-mini-bar {
  height: 4px;
  border-radius: 99px;
  background: var(--border-hairline);
  overflow: hidden;
}

.room-mini-fill {
  height: 100%;
  border-radius: 99px;
  background: var(--tab-accent, var(--room-accent));
  transition: width 0.3s ease;
}

/* Mode Segmented Control & Stage Controls */
.controls-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  margin: 12px 0 16px;
}

.mode-segmented {
  display: inline-flex;
  padding: 4px;
  border-radius: var(--radius-md);
  background: var(--bg-elevated);
  border: 1px solid var(--border-hairline);
  gap: 4px;
  flex-wrap: wrap;
}

.mode-btn {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 7px 13px;
  border: 1px solid transparent;
  border-radius: 8px;
  background: transparent;
  color: var(--ink-secondary);
  font-size: 0.84rem;
  font-weight: 600;
  transition: all 0.16s ease;
}

.mode-btn:hover {
  color: var(--ink-primary);
}

.mode-btn[aria-pressed="true"] {
  background: var(--bg-surface);
  color: var(--ink-primary);
  border-color: var(--border-hairline);
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.08);
}

.mode-badge {
  font-family: var(--font-mono);
  font-size: 0.66rem;
  padding: 1px 6px;
  border-radius: 99px;
  background: color-mix(in srgb, var(--room-accent) 16%, transparent);
  color: var(--room-accent-ink);
}

.stage-tools {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.toggle-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 11px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-hairline);
  background: var(--bg-surface);
  font-size: 0.8rem;
  font-weight: 500;
  color: var(--ink-secondary);
}

.toggle-chip[aria-pressed="true"] {
  border-color: var(--room-accent);
  color: var(--ink-primary);
  background: color-mix(in srgb, var(--room-accent) 11%, var(--bg-surface));
}

.shortcut-hint {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--ink-muted);
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

kbd {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  padding: 1px 5px;
  border-radius: 4px;
  border: 1px solid var(--border-strong);
  background: var(--bg-surface);
  color: var(--ink-primary);
  box-shadow: 0 1px 0 var(--border-hairline);
}

/* Main Workspace Layout */
.workspace-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.48fr) minmax(330px, 1fr);
  gap: 20px;
  align-items: start;
}

.workspace-grid.boss-active {
  grid-template-columns: minmax(0, 1fr);
}

/* Stage Column */
.stage-column {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
}

.stage-frame {
  position: relative;
  border-radius: var(--radius-lg);
  padding: 10px;
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  box-shadow: var(--shadow-soft);
}

.stage-plaque {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 2px 6px 9px;
}

.stage-plaque-title {
  font-family: var(--font-serif);
  font-size: 1.05rem;
  font-weight: 700;
  margin: 0;
}

.stage-plaque-meta {
  font-family: var(--font-mono);
  font-size: 0.71rem;
  color: var(--ink-muted);
  text-transform: uppercase;
  letter-spacing: 0.06em;
  flex-shrink: 0;
}

.stage-canvas {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 10;
  border-radius: var(--radius-md);
  overflow: hidden;
  background: var(--bg-inset);
  border: 1px solid var(--border-hairline);
  user-select: none;
}

.room-media-layer,
.walk-path-layer,
.pins-layer {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

.room-media-layer img,
.room-media-layer svg {
  width: 100%;
  height: 100%;
  display: block;
  object-fit: cover;
}

.walk-path-layer {
  pointer-events: none;
  z-index: 2;
  transition: opacity 0.25s ease;
}

.walk-path-layer.is-hidden {
  opacity: 0;
}

.walk-route-dash {
  stroke-dasharray: 11 8;
  animation: march-route 24s linear infinite;
}

@keyframes march-route {
  to {
    stroke-dashoffset: -380;
  }
}

@media (prefers-reduced-motion: reduce) {
  .walk-route-dash {
    animation: none;
  }
}

.pins-layer {
  z-index: 3;
}

/* Hotspot Pins */
.hotspot-pin {
  position: absolute;
  transform: translate(-50%, -50%);
  width: 46px;
  height: 46px;
  padding: 0;
  border-radius: 50%;
  border: 3px solid var(--pin-ring, var(--status-unseen));
  background: var(--bg-surface);
  color: var(--ink-primary);
  box-shadow: var(--shadow-pin);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.2s ease;
  z-index: 4;
}

.hotspot-pin:hover,
.hotspot-pin:focus-visible {
  transform: translate(-50%, -50%) scale(1.12);
  z-index: 12;
}

.hotspot-pin.is-active {
  transform: translate(-50%, -50%) scale(1.16);
  box-shadow: 0 0 0 5px color-mix(in srgb, var(--room-accent) 32%, transparent), var(--shadow-pin);
  z-index: 11;
}

.hotspot-pin[data-status="unseen"] { --pin-ring: var(--status-unseen); }
.hotspot-pin[data-status="learning"] { --pin-ring: var(--status-learning); }
.hotspot-pin[data-status="mastered"] { --pin-ring: var(--status-mastered); }

.pin-icon {
  font-size: 1.25rem;
  line-height: 1;
}

.pin-num-corner {
  position: absolute;
  top: -6px;
  right: -6px;
  min-width: 20px;
  height: 20px;
  padding: 0 4px;
  border-radius: 999px;
  background: var(--room-accent);
  color: #FFFFFF;
  font-family: var(--font-mono);
  font-size: 0.68rem;
  font-weight: 700;
  display: grid;
  place-items: center;
  border: 2px solid var(--bg-surface);
}

.pin-blank-num {
  font-family: var(--font-mono);
  font-size: 1rem;
  font-weight: 800;
  color: var(--ink-primary);
}

.pin-status-dot {
  position: absolute;
  bottom: -4px;
  left: -4px;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: var(--pin-ring);
  border: 2px solid var(--bg-surface);
  display: grid;
  place-items: center;
  font-size: 0.56rem;
  color: #FFFFFF;
  font-weight: 700;
}

.pin-tooltip {
  position: absolute;
  bottom: calc(100% + 10px);
  left: 50%;
  transform: translateX(-50%) translateY(4px);
  min-width: 170px;
  max-width: 245px;
  padding: 8px 10px;
  border-radius: var(--radius-sm);
  background: var(--bg-surface);
  border: 1px solid var(--border-strong);
  box-shadow: var(--shadow-soft);
  text-align: left;
  pointer-events: none;
  opacity: 0;
  visibility: hidden;
  transition: opacity 0.14s ease, transform 0.14s ease;
  z-index: 20;
}

.hotspot-pin.tip-below .pin-tooltip {
  bottom: auto;
  top: calc(100% + 10px);
  transform: translateX(-50%) translateY(-4px);
}

.hotspot-pin:hover .pin-tooltip,
.hotspot-pin:focus-visible .pin-tooltip {
  opacity: 1;
  visibility: visible;
  transform: translateX(-50%) translateY(0);
}

.pin-tooltip strong {
  display: block;
  font-family: var(--font-serif);
  font-size: 0.84rem;
  color: var(--ink-primary);
  line-height: 1.25;
}

.pin-tooltip span {
  display: block;
  margin-top: 2px;
  font-size: 0.74rem;
  color: var(--ink-secondary);
  line-height: 1.3;
}

/* Audio Memory Walk Bar */
.walk-bar {
  border-radius: var(--radius-lg);
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  padding: 14px 16px;
  box-shadow: var(--shadow-soft);
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.walk-bar-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.walk-controls {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.btn-primary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  padding: 8px 15px;
  border-radius: var(--radius-sm);
  border: 1px solid color-mix(in srgb, var(--room-accent) 85%, #000000);
  background: var(--room-accent);
  color: #FFFFFF;
  font-size: 0.85rem;
  font-weight: 600;
  transition: filter 0.15s ease, transform 0.12s ease;
}

.btn-primary:hover {
  filter: brightness(1.08);
}

.btn-primary:active {
  transform: translateY(1px);
}

.btn-secondary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 7px 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-strong);
  background: var(--bg-elevated);
  color: var(--ink-primary);
  font-size: 0.82rem;
  font-weight: 600;
}

.btn-secondary:hover {
  background: var(--bg-surface);
}

.audio-scrubber-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  min-width: 180px;
}

.audio-scrubber {
  flex: 1;
  accent-color: var(--room-accent);
}

.audio-time {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--ink-muted);
  white-space: nowrap;
}

.setting-caption {
  margin: 0;
  font-size: 0.86rem;
  color: var(--ink-secondary);
  font-style: italic;
}

.narrative-details {
  border-top: 1px solid var(--border-hairline);
  padding-top: 8px;
}

.narrative-details summary {
  font-size: 0.81rem;
  font-weight: 600;
  color: var(--room-accent-ink);
  cursor: pointer;
  list-style: none;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.narrative-details summary::-webkit-details-marker {
  display: none;
}

.narrative-text {
  margin: 8px 0 2px;
  font-family: var(--font-serif);
  font-size: 0.96rem;
  line-height: 1.65;
  color: var(--ink-primary);
}

/* Inspector / Recall Panel */
.inspector-card {
  border-radius: var(--radius-lg);
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  box-shadow: var(--shadow-soft);
  padding: 18px 20px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.inspector-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-hairline);
}

.anchor-id-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 6px;
}

.pin-badge {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 99px;
  background: var(--room-accent);
  color: #FFFFFF;
}

.zone-badge {
  font-family: var(--font-mono);
  font-size: 0.69rem;
  padding: 2px 7px;
  border-radius: 99px;
  background: var(--bg-elevated);
  border: 1px solid var(--border-hairline);
  color: var(--ink-secondary);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.status-badge {
  font-family: var(--font-mono);
  font-size: 0.69rem;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 99px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.status-badge.status-unseen {
  background: color-mix(in srgb, var(--status-unseen) 16%, transparent);
  color: var(--status-unseen);
}

.status-badge.status-learning {
  background: color-mix(in srgb, var(--status-learning) 16%, transparent);
  color: var(--status-learning);
}

.status-badge.status-mastered {
  background: color-mix(in srgb, var(--status-mastered) 16%, transparent);
  color: var(--status-mastered);
}

.symbol-heading {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 1.24rem;
  line-height: 1.25;
  display: flex;
  align-items: center;
  gap: 9px;
}

.symbol-heading-icon {
  font-size: 1.45rem;
}

.step-nav {
  display: inline-flex;
  gap: 5px;
  flex-shrink: 0;
}

.step-btn {
  width: 30px;
  height: 30px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-hairline);
  background: var(--bg-elevated);
  display: grid;
  place-items: center;
  font-weight: 700;
}

.step-btn:hover {
  border-color: var(--border-strong);
}

.info-block {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.block-label {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--ink-muted);
}

.visual-placard {
  margin: 0;
  padding: 11px 13px;
  border-radius: var(--radius-md);
  background: var(--bg-elevated);
  border-left: 3px solid var(--room-accent);
  font-family: var(--font-serif);
  font-size: 0.95rem;
  color: var(--ink-primary);
}

.concept-term-title {
  margin: 2px 0 4px;
  font-family: var(--font-serif);
  font-size: 1.12rem;
  font-weight: 700;
  color: var(--room-accent-ink);
}

.body-copy {
  margin: 0;
  font-size: 0.9rem;
  color: var(--ink-primary);
}

.bridge-callout {
  padding: 11px 13px;
  border-radius: var(--radius-md);
  background: var(--bridge-bg);
  border: 1px solid color-mix(in srgb, var(--room-accent) 28%, var(--border-hairline));
}

.story-box {
  padding: 10px 13px;
  border-radius: var(--radius-md);
  background: var(--bg-inset);
  border: 1px dashed var(--border-strong);
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.story-jump-btn {
  align-self: flex-start;
  padding: 5px 10px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-strong);
  background: var(--bg-surface);
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--room-accent-ink);
}

.story-jump-btn:hover {
  border-color: var(--room-accent);
}

.trap-alert {
  padding: 12px 14px;
  border-radius: var(--radius-md);
  background: var(--trap-bg);
  border: 1px solid var(--trap-border);
  border-left: 4px solid var(--status-danger);
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.trap-alert .block-label {
  color: var(--status-danger);
}

.trap-alert p {
  margin: 0;
  font-size: 0.87rem;
}

/* Recall Mode Controls */
.recall-prompt-box {
  padding: 16px;
  border-radius: var(--radius-md);
  background: var(--bg-elevated);
  border: 1px solid var(--border-strong);
  text-align: left;
}

.recall-cue-text {
  margin: 8px 0 0;
  font-family: var(--font-serif);
  font-size: 1.08rem;
  line-height: 1.5;
  color: var(--ink-primary);
}

.scratchpad-label {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--ink-muted);
  margin-bottom: 5px;
}

.recall-scratchpad {
  width: 100%;
  min-height: 76px;
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-strong);
  background: var(--bg-inset);
  color: var(--ink-primary);
  resize: vertical;
  font-size: 0.88rem;
}

.user-attempt-box {
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  background: var(--bg-inset);
  border: 1px solid var(--border-hairline);
  font-size: 0.85rem;
}

.sm2-grade-panel {
  border-top: 1px solid var(--border-hairline);
  padding-top: 13px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.sm2-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.grade-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: 9px 6px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-strong);
  background: var(--bg-elevated);
  transition: transform 0.12s ease, border-color 0.15s ease, background-color 0.15s ease;
}

.grade-btn:hover {
  transform: translateY(-1px);
}

.grade-btn strong {
  font-size: 0.84rem;
}

.grade-btn span {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  color: var(--ink-muted);
}

.grade-again:hover { border-color: var(--status-danger); background: var(--trap-bg); }
.grade-hard:hover { border-color: var(--status-learning); }
.grade-good:hover { border-color: var(--room-accent); }
.grade-easy:hover { border-color: var(--status-mastered); }

.sm2-telemetry {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--ink-muted);
  padding-top: 4px;
}

/* Boss Round Arena */
.boss-arena {
  max-width: 860px;
  margin: 0 auto;
  width: 100%;
  border-radius: var(--radius-lg);
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  box-shadow: var(--shadow-soft);
  padding: 24px 26px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.boss-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border-hairline);
}

.boss-progress-track {
  height: 7px;
  border-radius: 99px;
  background: var(--bg-elevated);
  overflow: hidden;
}

.boss-progress-fill {
  height: 100%;
  background: var(--room-accent);
  transition: width 0.25s ease;
}

.boss-question {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 1.24rem;
  line-height: 1.42;
}

.boss-options {
  display: grid;
  gap: 10px;
}

.boss-opt-btn {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 13px 15px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-strong);
  background: var(--bg-elevated);
  text-align: left;
  font-size: 0.93rem;
  line-height: 1.45;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}

.boss-opt-btn:hover:not(:disabled) {
  border-color: var(--room-accent);
  background: var(--bg-surface);
}

.boss-opt-btn:disabled {
  cursor: default;
}

.boss-opt-letter {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  font-weight: 700;
  width: 24px;
  height: 24px;
  border-radius: 6px;
  border: 1px solid var(--border-strong);
  background: var(--bg-surface);
  display: grid;
  place-items: center;
  flex-shrink: 0;
  margin-top: 1px;
}

.boss-opt-btn.is-correct {
  border-color: var(--status-mastered);
  background: color-mix(in srgb, var(--status-mastered) 14%, var(--bg-surface));
}

.boss-opt-btn.is-wrong {
  border-color: var(--status-danger);
  background: var(--trap-bg);
}

.boss-feedback {
  padding: 16px 18px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-strong);
  background: var(--bg-inset);
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.boss-feedback.fb-pass {
  border-left: 4px solid var(--status-mastered);
}

.boss-feedback.fb-fail {
  border-left: 4px solid var(--status-danger);
}

.boss-diag-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
  gap: 12px;
}

.boss-summary-score {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 16px;
  padding: 18px 20px;
  border-radius: var(--radius-md);
  background: var(--bg-elevated);
  border: 1px solid var(--border-hairline);
}

.boss-score-big {
  font-family: var(--font-serif);
  font-size: 2.2rem;
  font-weight: 700;
  line-height: 1.1;
}

/* Mastery Heatmap Section */
.heatmap-section {
  margin-top: 30px;
  border-radius: var(--radius-lg);
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  box-shadow: var(--shadow-soft);
  padding: 20px 22px;
}

.heatmap-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border-hairline);
}

.heatmap-header h2 {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 1.2rem;
}

.kpi-strip {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 10px;
  margin: 14px 0 18px;
}

.kpi-tile {
  padding: 11px 13px;
  border-radius: var(--radius-md);
  background: var(--bg-elevated);
  border: 1px solid var(--border-hairline);
}

.kpi-tile span {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.69rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--ink-muted);
}

.kpi-tile strong {
  display: block;
  margin-top: 3px;
  font-family: var(--font-serif);
  font-size: 1.32rem;
}

.heatmap-rooms {
  display: grid;
  gap: 14px;
}

.heatmap-room-row {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.heatmap-room-label {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 0.86rem;
  font-weight: 700;
}

.heatmap-tiles {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(175px, 1fr));
  gap: 8px;
}

.heat-tile {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 10px 11px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-hairline);
  border-left: 4px solid var(--tile-color, var(--status-unseen));
  background: var(--bg-inset);
  text-align: left;
  transition: transform 0.14s ease, border-color 0.14s ease;
}

.heat-tile:hover {
  transform: translateY(-1px);
  border-color: var(--border-strong);
}

.heat-tile[data-status="unseen"] { --tile-color: var(--status-unseen); }
.heat-tile[data-status="learning"] { --tile-color: var(--status-learning); }
.heat-tile[data-status="mastered"] { --tile-color: var(--status-mastered); }

.heat-tile-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  color: var(--ink-muted);
}

.heat-tile-title {
  font-size: 0.83rem;
  font-weight: 600;
  color: var(--ink-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.heat-tile-meta {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  color: var(--ink-secondary);
}

.btn-danger-ghost {
  padding: 7px 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--trap-border);
  background: var(--trap-bg);
  color: var(--status-danger);
  font-size: 0.8rem;
  font-weight: 600;
}

.btn-danger-ghost:hover {
  border-color: var(--status-danger);
}

/* Native Modal Dialog */
dialog {
  max-width: 440px;
  width: calc(100% - 32px);
  padding: 22px 24px;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border-strong);
  background: var(--bg-surface);
  color: var(--ink-primary);
  box-shadow: var(--shadow-soft);
}

dialog:modal {
  overscroll-behavior: contain;
}

dialog::backdrop {
  background: rgba(12, 10, 8, 0.58);
  backdrop-filter: blur(3px);
  overflow: hidden;
  overscroll-behavior: contain;
}

dialog h1 {
  margin: 0 0 8px;
  font-family: var(--font-serif);
  font-size: 1.25rem;
}

dialog p {
  margin: 0 0 18px;
  font-size: 0.9rem;
  color: var(--ink-secondary);
}

.dialog-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

.shortcuts-list {
  display: grid;
  gap: 8px;
  margin: 0 0 18px;
  padding: 0;
  list-style: none;
  font-size: 0.88rem;
}

.shortcuts-list li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 0;
  border-bottom: 1px solid var(--border-hairline);
}

/* Subtle Toast */
.toast-banner {
  position: fixed;
  bottom: 20px;
  right: 20px;
  padding: 10px 15px;
  border-radius: var(--radius-sm);
  background: var(--ink-primary);
  color: var(--bg-surface);
  font-size: 0.84rem;
  font-weight: 600;
  box-shadow: var(--shadow-soft);
  opacity: 0;
  transform: translateY(8px);
  pointer-events: none;
  transition: opacity 0.2s ease, transform 0.2s ease;
  z-index: 40;
}

.toast-banner.is-visible {
  opacity: 1;
  transform: translateY(0);
}

/* Print Study Sheet (hidden on screen) */
.print-sheet {
  display: none;
}

@media (max-width: 980px) {
  .workspace-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .shortcut-hint {
    display: none;
  }
}

@media (max-width: 600px) {
  .app-shell {
    padding: 14px 12px 44px;
  }
  .palace-header {
    flex-direction: column;
  }
  .sm2-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .hotspot-pin {
    width: 38px;
    height: 38px;
  }
}

/* Print Study Sheet Styles */
@media print {
  @page {
    margin: 14mm;
  }
  body {
    background: #FFFFFF !important;
    color: #1A1714 !important;
  }
  .app-shell,
  .toast-banner,
  dialog {
    display: none !important;
  }
  .print-sheet {
    display: block !important;
    font-family: Georgia, "Times New Roman", serif;
    color: #1A1714;
  }
  .print-header {
    border-bottom: 2px solid #1A1714;
    padding-bottom: 10px;
    margin-bottom: 18px;
  }
  .print-header h1 {
    margin: 0 0 4px;
    font-size: 20pt;
  }
  .print-header p {
    margin: 0;
    font-size: 10pt;
    color: #4A443C;
  }
  .print-room {
    margin-bottom: 22px;
    break-inside: avoid;
  }
  .print-room h2 {
    margin: 0 0 4px;
    font-size: 14pt;
    border-left: 4px solid #2A6F7B;
    padding-left: 8px;
  }
  .print-setting {
    margin: 0 0 8px;
    font-size: 9.5pt;
    font-style: italic;
    color: #4A443C;
  }
  .print-visual {
    position: relative;
    width: 100%;
    max-width: 150mm;
    aspect-ratio: 16 / 10;
    border: 1px solid #C8BDA9;
    margin: 8px 0 10px;
    overflow: hidden;
  }
  .print-visual img,
  .print-visual svg {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }
  .print-pin {
    position: absolute;
    transform: translate(-50%, -50%);
    width: 22px;
    height: 22px;
    border-radius: 50%;
    background: #1A1714;
    color: #FFFFFF;
    font-family: monospace;
    font-size: 9pt;
    font-weight: 700;
    display: grid;
    place-items: center;
    border: 2px solid #FFFFFF;
  }
  .print-table {
    width: 100%;
    border-collapse: collapse;
    font-family: sans-serif;
    font-size: 8.8pt;
    margin-top: 6px;
  }
  .print-table th,
  .print-table td {
    border: 1px solid #CFC5B4;
    padding: 5px 7px;
    text-align: left;
    vertical-align: top;
  }
  .print-table th {
    background: #F2ECE1;
    font-weight: 700;
  }
  .print-narrative {
    margin: 8px 0 0;
    font-size: 9.2pt;
    line-height: 1.45;
  }
  .print-answer-key {
    break-before: page;
  }
  .print-answer-key h2 {
    border-bottom: 2px solid #1A1714;
    padding-bottom: 6px;
    margin: 0 0 12px;
  }
  .print-key-room {
    margin-bottom: 14px;
  }
  .print-key-room h3 {
    margin: 8px 0 6px;
    font-size: 11.5pt;
  }
}
"""


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <script>
    (function () {
      try {
        var saved = localStorage.getItem("vmp-color-scheme");
        if (saved === "dark" || saved === "light") {
          var meta = document.querySelector('meta[name="color-scheme"]');
          if (meta) meta.content = saved;
          document.documentElement.setAttribute("data-theme", saved);
        }
      } catch (e) {}
    })();
  </script>
  <title>__PALACE_TITLE__ — Visual Memory Palace</title>
  <style>
__CSS_STYLES__
  </style>
</head>
<body>
  <div class="app-shell">
    <header class="palace-header">
      <div class="title-block">
        <div class="eyebrow-row">
          <span class="domain-chip">__PALACE_DOMAIN__</span>
          <span class="atlas-tag">Visual Memory Palace · Offline Interactive Atlas</span>
        </div>
        <h1 class="palace-title">__PALACE_TITLE__</h1>
        <p class="palace-subtitle">__PALACE_SUBTITLE__</p>
      </div>
      <div class="header-actions">
        <button type="button" class="mastery-pill" id="mastery-jump-btn" title="Jump to Mastery Heatmap">
          <span class="ring-wrap" aria-hidden="true">
            <svg class="ring-svg" viewBox="0 0 36 36">
              <circle class="ring-track" cx="18" cy="18" r="14"></circle>
              <circle class="ring-progress" id="mastery-ring-arc" cx="18" cy="18" r="14" stroke-dasharray="87.96" stroke-dashoffset="87.96"></circle>
            </svg>
            <span class="ring-pct" id="mastery-ring-pct">0%</span>
          </span>
          <span class="mastery-meta">
            <strong>Mastery</strong>
            <span id="mastery-ring-count">0 / 0 anchors</span>
          </span>
        </button>

        <button type="button" class="icon-btn theme-toggle" id="theme-toggle-btn" title="Toggle Warm Parchment / Midnight Gallery theme">
          <span class="theme-opt-dark">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>
            <span>Gallery Dark</span>
          </span>
          <span class="theme-opt-light">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41"/></svg>
            <span>Parchment</span>
          </span>
        </button>

        <button type="button" class="icon-btn" id="shortcuts-btn" title="Keyboard shortcuts">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="2" y="5" width="20" height="14" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M8 14h8"/></svg>
          <span>Keys</span>
        </button>

        <button type="button" class="icon-btn" id="print-btn" title="Print study sheet and fold-over answer key">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 9V2h12v7"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>
          <span>Print Sheet</span>
        </button>
      </div>
    </header>

    <nav class="floorplan-bar" id="room-floorplan" role="tablist" aria-label="Palace Rooms"></nav>

    <div class="controls-bar">
      <div class="mode-segmented" role="group" aria-label="Study Mode">
        <button type="button" class="mode-btn" data-mode="explore" aria-pressed="true">Explore <span class="mode-badge">Walk</span></button>
        <button type="button" class="mode-btn" data-mode="l1" aria-pressed="false">Recall L1 <span class="mode-badge">Guided</span></button>
        <button type="button" class="mode-btn" data-mode="l2" aria-pressed="false">Recall L2 <span class="mode-badge">Blank</span></button>
        <button type="button" class="mode-btn" data-mode="boss" aria-pressed="false">Boss Round <span class="mode-badge" id="boss-count-badge">Quiz</span></button>
      </div>

      <div class="stage-tools" id="stage-tools">
        <button type="button" class="toggle-chip" id="toggle-path-btn" aria-pressed="true">
          <span>Walk Path</span>
        </button>
        <span class="shortcut-hint">
          <kbd>1</kbd>–<kbd>9</kbd> Pin
          <kbd>Space</kbd> Reveal
          <kbd>←</kbd><kbd>→</kbd> Room
          <kbd>M</kbd> Mode
        </span>
      </div>
    </div>

    <main class="workspace-grid" id="workspace-grid">
      <section class="stage-column" id="stage-column" aria-label="Memory Palace Room Stage">
        <div class="stage-frame">
          <div class="stage-plaque">
            <h2 class="stage-plaque-title" id="stage-room-title"></h2>
            <span class="stage-plaque-meta" id="stage-room-meta"></span>
          </div>
          <div class="stage-canvas" id="stage-canvas">
            <div class="room-media-layer" id="room-media-layer"></div>
            <svg class="walk-path-layer" id="walk-path-layer" viewBox="0 0 1000 625" preserveAspectRatio="none" aria-hidden="true"></svg>
            <div class="pins-layer" id="pins-layer"></div>
          </div>
        </div>

        <div class="walk-bar" id="walk-bar"></div>
      </section>

      <aside class="inspector-card" id="inspector-panel" aria-live="polite"></aside>

      <section class="boss-arena" id="boss-arena" hidden aria-label="Boss Round Misconception Quiz"></section>
    </main>

    <section class="heatmap-section" id="heatmap-section" aria-labelledby="heatmap-heading">
      <div class="heatmap-header">
        <div>
          <h2 id="heatmap-heading">Mastery Heatmap &amp; Spaced Repetition Ledger</h2>
          <span class="atlas-tag">SM-2 intervals &amp; Boss Round diagnostics saved locally per palace</span>
        </div>
        <button type="button" class="btn-danger-ghost" id="open-reset-btn">Reset Progress</button>
      </div>
      <div class="kpi-strip" id="heatmap-kpis"></div>
      <div class="heatmap-rooms" id="heatmap-rooms"></div>
    </section>
  </div>

  <section class="print-sheet" id="print-sheet" aria-hidden="true"></section>

  <dialog id="reset-dialog" closedby="any" aria-labelledby="reset-dialog-title">
    <h1 id="reset-dialog-title">Reset Palace Progress?</h1>
    <p>This clears all SM-2 intervals, recall streaks, mastery states, and Boss Round scores stored in this browser for this palace.</p>
    <form method="dialog" class="dialog-actions">
      <button type="submit" value="cancel" class="btn-secondary" autofocus>Cancel</button>
      <button type="submit" value="reset" class="btn-danger-ghost">Clear All Progress</button>
    </form>
  </dialog>

  <dialog id="shortcuts-dialog" closedby="any" aria-labelledby="shortcuts-dialog-title">
    <h1 id="shortcuts-dialog-title">Keyboard Shortcuts</h1>
    <ul class="shortcuts-list">
      <li><span>Select anchor pin (or Boss option A–D)</span><span><kbd>1</kbd> – <kbd>9</kbd></span></li>
      <li><span>Flip / Reveal recall card</span><span><kbd>Space</kbd></span></li>
      <li><span>Previous / Next room</span><span><kbd>←</kbd> / <kbd>→</kbd></span></li>
      <li><span>Cycle study mode</span><span><kbd>M</kbd></span></li>
      <li><span>Grade revealed card (Again / Hard / Good / Easy)</span><span><kbd>A</kbd> <kbd>H</kbd> <kbd>G</kbd> <kbd>E</kbd></span></li>
      <li><span>Toggle spatial walk path</span><span><kbd>P</kbd></span></li>
    </ul>
    <form method="dialog" class="dialog-actions">
      <button type="submit" value="close" class="btn-primary" autofocus>Close</button>
    </form>
  </dialog>

  <div class="toast-banner" id="toast-banner" role="status" aria-live="polite"></div>

  <script id="palace-data" type="application/json">__PALACE_JSON__</script>
  <script>
__APP_SCRIPT__
  </script>
</body>
</html>
"""


JS_TEMPLATE = r"""
(function () {
  "use strict";

  var dataEl = document.getElementById("palace-data");
  var PALACE = JSON.parse(dataEl ? dataEl.textContent : "{}");
  var ROOMS = Array.isArray(PALACE.rooms) ? PALACE.rooms : [];
  if (!ROOMS.length) return;

  var MODES = ["explore", "l1", "l2", "boss"];
  var OPTION_LETTERS = ["A", "B", "C", "D"];

  function escHtml(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function hashKey(text) {
    var h = 2166136261;
    for (var i = 0; i < text.length; i++) {
      h ^= text.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return (h >>> 0).toString(36);
  }

  var STORAGE_KEY = "vmp_progress_v1_" + hashKey(
    (PALACE.title || "") + "|" + ROOMS.map(function (r) { return r.id; }).join(",")
  );

  function defaultCardState() {
    return {
      reps: 0,
      interval: 0,
      ease: 2.5,
      streak: 0,
      lapses: 0,
      status: "unseen",
      lastGrade: null,
      bossCorrect: null,
      viewed: false
    };
  }

  function loadProgress() {
    var base = { cards: {}, bestStreak: 0, bestBossPct: null };
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        var parsed = JSON.parse(raw);
        if (parsed && typeof parsed === "object") {
          base.cards = parsed.cards && typeof parsed.cards === "object" ? parsed.cards : {};
          base.bestStreak = typeof parsed.bestStreak === "number" ? parsed.bestStreak : 0;
          base.bestBossPct = typeof parsed.bestBossPct === "number" ? parsed.bestBossPct : null;
        }
      }
    } catch (e) {}
    return base;
  }

  function saveProgress() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state.progress));
    } catch (e) {}
  }

  function getCard(anchorId) {
    if (!state.progress.cards[anchorId]) {
      state.progress.cards[anchorId] = defaultCardState();
    }
    return state.progress.cards[anchorId];
  }

  function computeSM2(card, quality) {
    var reps = card.reps || 0;
    var interval = card.interval || 0;
    var ease = typeof card.ease === "number" ? card.ease : 2.5;
    var streak = card.streak || 0;
    var lapses = card.lapses || 0;
    var status = card.status || "unseen";

    if (quality < 3) {
      reps = 0;
      streak = 0;
      lapses += 1;
      interval = 1;
      ease = Math.max(1.3, Math.round((ease - 0.2) * 100) / 100);
      status = "learning";
    } else if (quality === 3) {
      reps += 1;
      streak += 1;
      interval = reps === 1 ? 1 : Math.max(1, Math.round(interval * 1.2));
      ease = Math.max(1.3, Math.round((ease - 0.15) * 100) / 100);
      status = "learning";
    } else if (quality === 4) {
      reps += 1;
      streak += 1;
      if (reps === 1) interval = 1;
      else if (reps === 2) interval = 6;
      else interval = Math.max(1, Math.round(interval * ease));
      var delta = 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02);
      ease = Math.max(1.3, Math.round((ease + delta) * 100) / 100);
      status = (reps >= 2 || interval >= 6) ? "mastered" : "learning";
    } else {
      reps += 1;
      streak += 1;
      if (reps === 1) interval = 4;
      else if (reps === 2) interval = 10;
      else interval = Math.max(1, Math.round(interval * ease * 1.3));
      ease = Math.max(1.3, Math.round((ease + 0.15) * 100) / 100);
      status = "mastered";
    }

    return {
      reps: reps,
      interval: interval,
      ease: ease,
      streak: streak,
      lapses: lapses,
      status: status,
      lastGrade: quality,
      bossCorrect: card.bossCorrect,
      viewed: true
    };
  }

  function formatInterval(days) {
    if (!days) return "New";
    if (days === 1) return "1d";
    if (days < 30) return days + "d";
    var months = Math.round((days / 30) * 10) / 10;
    return months + "mo";
  }

  var state = {
    roomIdx: 0,
    anchorIdx: 0,
    mode: "explore",
    showPath: true,
    revealed: false,
    scratchText: "",
    progress: loadProgress(),
    speechRate: 1.0,
    speechActive: false,
    speechPaused: false,
    audioEl: null,
    audioRate: 1.0,
    boss: {
      scope: "all",
      shuffled: false,
      queue: [],
      index: 0,
      answeredIdx: null,
      score: 0,
      streak: 0,
      results: []
    }
  };

  function allAnchorsFlat() {
    var list = [];
    ROOMS.forEach(function (room, rIdx) {
      room.anchors.forEach(function (anchor, aIdx) {
        list.push({ room: room, roomIdx: rIdx, anchor: anchor, anchorIdx: aIdx });
      });
    });
    return list;
  }

  function currentRoom() {
    return ROOMS[state.roomIdx] || ROOMS[0];
  }

  function currentAnchor() {
    var room = currentRoom();
    return room.anchors[state.anchorIdx] || room.anchors[0];
  }

  var toastTimer = null;
  function showToast(msg) {
    var el = document.getElementById("toast-banner");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("is-visible");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      el.classList.remove("is-visible");
    }, 2200);
  }

  /* Color utilities for procedural architectural SVG rooms */
  function hexToRgb(hex) {
    var clean = String(hex || "#2A6F7B").replace("#", "");
    if (clean.length !== 6) return { r: 42, g: 111, b: 123 };
    return {
      r: parseInt(clean.slice(0, 2), 16),
      g: parseInt(clean.slice(2, 4), 16),
      b: parseInt(clean.slice(4, 6), 16)
    };
  }

  function mixRgb(a, b, ratio) {
    var r = Math.round(a.r + (b.r - a.r) * ratio);
    var g = Math.round(a.g + (b.g - a.g) * ratio);
    var bl = Math.round(a.b + (b.b - a.b) * ratio);
    return "rgb(" + r + "," + g + "," + bl + ")";
  }

  function isDarkScheme() {
    var meta = document.querySelector('meta[name="color-scheme"]');
    var content = meta ? meta.getAttribute("content") : "light dark";
    if (content === "dark") return true;
    if (content === "light") return false;
    return !!(window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
  }

  function buildArchitecturalRoomSVG(room, roomIdx, opts) {
    var hideIcons = !!(opts && opts.hideIcons);
    var uid = "rm" + roomIdx + "_" + (opts && opts.idPrefix ? opts.idPrefix : "stage");
    var dark = opts && typeof opts.forceLight === "boolean" && opts.forceLight ? false : isDarkScheme();
    var accent = hexToRgb(room.theme_color);
    var cream = { r: 247, g: 241, b: 229 };
    var sand = { r: 226, g: 214, b: 192 };
    var charcoal = { r: 24, g: 22, b: 20 };
    var obsidian = { r: 15, g: 14, b: 13 };
    var brass = dark ? "#C8A45D" : "#A67C37";
    var brassLight = dark ? "#E5C989" : "#D6B26A";

    var wallTop = dark ? mixRgb(obsidian, accent, 0.28) : mixRgb(cream, accent, 0.22);
    var wallMid = dark ? mixRgb(charcoal, accent, 0.20) : mixRgb(sand, accent, 0.16);
    var sideWall = dark ? mixRgb(obsidian, accent, 0.36) : mixRgb(sand, accent, 0.28);
    var floorNear = dark ? mixRgb(charcoal, accent, 0.12) : mixRgb(cream, accent, 0.08);
    var floorFar = dark ? mixRgb(obsidian, accent, 0.22) : mixRgb(sand, accent, 0.20);
    var ceilTone = dark ? mixRgb(obsidian, accent, 0.16) : mixRgb(cream, accent, 0.12);
    var lineStroke = dark ? "rgba(232,216,188,0.18)" : "rgba(52,41,28,0.18)";
    var warmGlow = dark ? "rgba(244,210,145,0.22)" : "rgba(255,244,214,0.68)";
    var motif = roomIdx % 3;

    var parts = [];
    parts.push('<svg viewBox="0 0 1000 625" role="img" aria-label="' + escHtml(room.name) + '">');
    parts.push("<defs>");
    parts.push('<linearGradient id="' + uid + '_wall" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="' + wallTop + '"/>' +
      '<stop offset="100%" stop-color="' + wallMid + '"/></linearGradient>');
    parts.push('<linearGradient id="' + uid + '_sideL" x1="0" y1="0" x2="1" y2="0">' +
      '<stop offset="0%" stop-color="' + sideWall + '"/>' +
      '<stop offset="100%" stop-color="' + wallMid + '"/></linearGradient>');
    parts.push('<linearGradient id="' + uid + '_sideR" x1="1" y1="0" x2="0" y2="0">' +
      '<stop offset="0%" stop-color="' + sideWall + '"/>' +
      '<stop offset="100%" stop-color="' + wallMid + '"/></linearGradient>');
    parts.push('<linearGradient id="' + uid + '_floor" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="' + floorFar + '"/>' +
      '<stop offset="100%" stop-color="' + floorNear + '"/></linearGradient>');
    parts.push('<radialGradient id="' + uid + '_sky" cx="50%" cy="10%" r="72%">' +
      '<stop offset="0%" stop-color="' + warmGlow + '"/>' +
      '<stop offset="100%" stop-color="rgba(0,0,0,0)"/></radialGradient>');
    parts.push('<radialGradient id="' + uid + '_spot" cx="50%" cy="50%" r="50%">' +
      '<stop offset="0%" stop-color="' + (dark ? "rgba(242,208,138,0.26)" : "rgba(255,250,235,0.65)") + '"/>' +
      '<stop offset="100%" stop-color="rgba(0,0,0,0)"/></radialGradient>');
    parts.push("</defs>");

    /* Base back wall, coffered ceiling, perspective side walls, floor */
    parts.push('<rect x="0" y="0" width="1000" height="625" fill="url(#' + uid + '_wall)"/>');
    parts.push('<polygon points="0,0 1000,0 820,125 180,125" fill="' + ceilTone + '" stroke="' + lineStroke + '" stroke-width="1.5"/>');
    parts.push('<polygon points="0,0 180,125 180,415 0,575" fill="url(#' + uid + '_sideL)" stroke="' + lineStroke + '" stroke-width="1.5"/>');
    parts.push('<polygon points="1000,0 820,125 820,415 1000,575" fill="url(#' + uid + '_sideR)" stroke="' + lineStroke + '" stroke-width="1.5"/>');
    parts.push('<polygon points="180,415 820,415 1000,575 1000,625 0,625 0,575" fill="url(#' + uid + '_floor)" stroke="' + lineStroke + '" stroke-width="1.5"/>');

    /* Clerestory skylight bay + ceiling ribs */
    parts.push('<polygon points="270,18 730,18 670,96 330,96" fill="' + (dark ? "rgba(235,212,162,0.14)" : "rgba(255,252,242,0.78)") + '" stroke="' + brass + '" stroke-width="2"/>');
    parts.push('<line x1="410" y1="18" x2="435" y2="96" stroke="' + brass + '" stroke-opacity="0.45" stroke-width="1.5"/>');
    parts.push('<line x1="500" y1="18" x2="500" y2="96" stroke="' + brass + '" stroke-opacity="0.45" stroke-width="1.5"/>');
    parts.push('<line x1="590" y1="18" x2="565" y2="96" stroke="' + brass + '" stroke-opacity="0.45" stroke-width="1.5"/>');

    /* Architectural arches & pilasters on back wall (varied per room motif) */
    if (motif === 0) {
      parts.push('<path d="M225,415 V235 A75,75 0 0 1 375,235 V415 Z" fill="' + sideWall + '" fill-opacity="0.35" stroke="' + brass + '" stroke-opacity="0.55" stroke-width="2"/>');
      parts.push('<path d="M405,415 V210 A95,95 0 0 1 595,210 V415 Z" fill="' + sideWall + '" fill-opacity="0.45" stroke="' + brass + '" stroke-opacity="0.7" stroke-width="2.4"/>');
      parts.push('<path d="M625,415 V235 A75,75 0 0 1 775,235 V415 Z" fill="' + sideWall + '" fill-opacity="0.35" stroke="' + brass + '" stroke-opacity="0.55" stroke-width="2"/>');
      /* Rotunda inlaid ellipse on floor */
      parts.push('<ellipse cx="500" cy="518" rx="235" ry="52" fill="none" stroke="' + brass + '" stroke-opacity="0.55" stroke-width="2.2"/>');
      parts.push('<ellipse cx="500" cy="518" rx="165" ry="34" fill="' + room.theme_color + '" fill-opacity="0.14" stroke="' + brass + '" stroke-opacity="0.45" stroke-width="1.4"/>');
    } else if (motif === 1) {
      /* Tall lancet mint arches + central dais */
      [230, 365, 500, 635, 770].forEach(function (cx) {
        parts.push('<path d="M' + (cx - 46) + ',415 V225 Q' + cx + ',148 ' + (cx + 46) + ',225 V415 Z" fill="' + sideWall + '" fill-opacity="0.32" stroke="' + brass + '" stroke-opacity="0.52" stroke-width="1.8"/>');
      });
      parts.push('<polygon points="315,465 685,465 735,548 265,548" fill="' + room.theme_color + '" fill-opacity="0.14" stroke="' + brass + '" stroke-opacity="0.55" stroke-width="2"/>');
    } else {
      /* Vaulted coffered gallery alcoves + octagon floor inlay */
      parts.push('<rect x="210" y="155" width="580" height="260" fill="none" stroke="' + brass + '" stroke-opacity="0.45" stroke-width="2"/>');
      parts.push('<path d="M245,415 V245 A110,95 0 0 1 465,245 V415 Z" fill="' + sideWall + '" fill-opacity="0.42" stroke="' + brass + '" stroke-opacity="0.62" stroke-width="2"/>');
      parts.push('<path d="M535,415 V245 A110,95 0 0 1 755,245 V415 Z" fill="' + sideWall + '" fill-opacity="0.42" stroke="' + brass + '" stroke-opacity="0.62" stroke-width="2"/>');
      parts.push('<polygon points="385,455 615,455 710,515 615,575 385,575 290,515" fill="' + room.theme_color + '" fill-opacity="0.14" stroke="' + brass + '" stroke-opacity="0.55" stroke-width="2"/>');
    }

    /* Side wall framed gallery niches & wainscot dado lines */
    parts.push('<line x1="0" y1="455" x2="180" y2="355" stroke="' + brass + '" stroke-opacity="0.45" stroke-width="2"/>');
    parts.push('<line x1="1000" y1="455" x2="820" y2="355" stroke="' + brass + '" stroke-opacity="0.45" stroke-width="2"/>');
    parts.push('<line x1="180" y1="355" x2="820" y2="355" stroke="' + brass + '" stroke-opacity="0.4" stroke-width="1.6"/>');
    parts.push('<polygon points="38,145 142,200 142,350 38,395" fill="' + room.theme_color + '" fill-opacity="0.12" stroke="' + brass + '" stroke-opacity="0.45" stroke-width="1.6"/>');
    parts.push('<polygon points="962,145 858,200 858,350 962,395" fill="' + room.theme_color + '" fill-opacity="0.12" stroke="' + brass + '" stroke-opacity="0.45" stroke-width="1.6"/>');

    /* Perspective floor tile grid */
    for (var fi = 1; fi <= 7; fi++) {
      var bx = 180 + (640 * fi) / 8;
      var nx = (1000 * fi) / 8;
      parts.push('<line x1="' + bx.toFixed(1) + '" y1="415" x2="' + nx.toFixed(1) + '" y2="625" stroke="' + lineStroke + '" stroke-width="1"/>');
    }
    [445, 485, 535, 590].forEach(function (fy) {
      parts.push('<line x1="0" y1="' + fy + '" x2="1000" y2="' + fy + '" stroke="' + lineStroke + '" stroke-width="1"/>');
    });

    /* Warm skylight wash & soft volumetric rays */
    parts.push('<polygon points="330,96 670,96 860,625 140,625" fill="url(#' + uid + '_sky)"/>');

    /* Illustrated architectural fixtures + anchor medallions at each (x, y) */
    room.anchors.forEach(function (anchor) {
      var ax = (anchor.x / 100) * 1000;
      var ay = (anchor.y / 100) * 625;
      var z = anchor.zone || "center";

      /* Ambient light pool */
      parts.push('<circle cx="' + ax.toFixed(1) + '" cy="' + ay.toFixed(1) + '" r="68" fill="url(#' + uid + '_spot)"/>');

      if (z === "ceiling") {
        parts.push('<line x1="' + ax.toFixed(1) + '" y1="0" x2="' + ax.toFixed(1) + '" y2="' + Math.max(20, ay - 34).toFixed(1) + '" stroke="' + brass + '" stroke-width="2.6"/>');
        parts.push('<path d="M' + (ax - 44).toFixed(1) + ',' + (ay + 6).toFixed(1) + ' Q' + ax.toFixed(1) + ',' + (ay + 24).toFixed(1) + ' ' + (ax + 44).toFixed(1) + ',' + (ay + 6).toFixed(1) + '" fill="none" stroke="' + brassLight + '" stroke-width="2.4"/>');
      } else if (z === "left-wall" || z === "right-wall") {
        parts.push('<rect x="' + (ax - 38).toFixed(1) + '" y="' + (ay - 44).toFixed(1) + '" width="76" height="88" rx="38" fill="' + sideWall + '" fill-opacity="0.55" stroke="' + brass + '" stroke-width="2"/>');
        parts.push('<rect x="' + (ax - 46).toFixed(1) + '" y="' + (ay + 38).toFixed(1) + '" width="92" height="10" rx="3" fill="' + brass + '" fill-opacity="0.72"/>');
      } else {
        /* Museum pedestal / plinth */
        parts.push('<ellipse cx="' + ax.toFixed(1) + '" cy="' + Math.min(612, ay + 68).toFixed(1) + '" rx="46" ry="12" fill="rgba(0,0,0,0.22)"/>');
        parts.push('<rect x="' + (ax - 32).toFixed(1) + '" y="' + (ay + 26).toFixed(1) + '" width="64" height="40" rx="4" fill="' + sideWall + '" stroke="' + brass + '" stroke-width="1.8"/>');
        parts.push('<rect x="' + (ax - 38).toFixed(1) + '" y="' + (ay + 20).toFixed(1) + '" width="76" height="9" rx="3" fill="' + brassLight + '" stroke="' + brass + '" stroke-width="1.2"/>');
      }

      /* Ornamental brass medallion ring right beneath the pin */
      parts.push('<circle cx="' + ax.toFixed(1) + '" cy="' + ay.toFixed(1) + '" r="34" fill="' + (dark ? "rgba(24,21,18,0.72)" : "rgba(252,248,240,0.78)") + '" stroke="' + brass + '" stroke-width="1.8" stroke-dasharray="4 3"/>');
      if (!hideIcons) {
        parts.push('<circle cx="' + ax.toFixed(1) + '" cy="' + ay.toFixed(1) + '" r="26" fill="' + room.theme_color + '" fill-opacity="0.16"/>');
      }
    });

    /* Subtle museum frame corner brackets */
    parts.push('<path d="M18,40 V18 H40 M960,18 H982 V40 M18,585 V607 H40 M960,607 H982 V585" fill="none" stroke="' + brass + '" stroke-opacity="0.65" stroke-width="2"/>');
    parts.push("</svg>");
    return parts.join("");
  }

  function buildWalkPathSVG(room) {
    var anchors = room.anchors || [];
    if (anchors.length < 2) return "";
    var out = [];
    out.push('<defs><marker id="walk-arrow" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
      '<path d="M1,1 L9,5 L1,9 Z" fill="' + escHtml(room.theme_color) + '"/></marker></defs>');

    for (var i = 0; i < anchors.length - 1; i++) {
      var a = anchors[i];
      var b = anchors[i + 1];
      var x1 = a.x * 10;
      var y1 = a.y * 6.25;
      var x2 = b.x * 10;
      var y2 = b.y * 6.25;
      var mx = (x1 + x2) / 2;
      var my = (y1 + y2) / 2;
      var dx = x2 - x1;
      var dy = y2 - y1;
      var len = Math.hypot(dx, dy) || 1;
      var bend = (i % 2 === 0 ? -1 : 1) * Math.min(48, len * 0.18);
      var cx = mx - (dy / len) * bend;
      var cy = my + (dx / len) * bend;
      var d = "M " + x1.toFixed(1) + " " + y1.toFixed(1) + " Q " + cx.toFixed(1) + " " + cy.toFixed(1) + " " + x2.toFixed(1) + " " + y2.toFixed(1);

      out.push('<path d="' + d + '" fill="none" stroke="rgba(255,252,245,0.72)" stroke-width="6" stroke-linecap="round"/>');
      out.push('<path class="walk-route-dash" d="' + d + '" fill="none" stroke="' + escHtml(room.theme_color) + '" stroke-width="3" stroke-linecap="round" marker-mid="url(#walk-arrow)"/>');

      /* Subtle directional chevron at quadratic midpoint t=0.5 */
      var px = 0.25 * x1 + 0.5 * cx + 0.25 * x2;
      var py = 0.25 * y1 + 0.5 * cy + 0.25 * y2;
      var angle = Math.atan2(y2 - y1, x2 - x1) * (180 / Math.PI);
      out.push('<g transform="translate(' + px.toFixed(1) + ',' + py.toFixed(1) + ') rotate(' + angle.toFixed(1) + ')">' +
        '<polygon points="-7,-5 8,0 -7,5 -4,0" fill="' + escHtml(room.theme_color) + '" stroke="#FCF9F2" stroke-width="1.2"/></g>');
    }
    return out.join("");
  }

  /* Speech / Audio cleanup */
  function stopAudioAndSpeech() {
    if (state.audioEl) {
      try { state.audioEl.pause(); } catch (e) {}
    }
    if (window.speechSynthesis) {
      try { window.speechSynthesis.cancel(); } catch (e) {}
    }
    state.speechActive = false;
    state.speechPaused = false;
  }

  function formatSeconds(sec) {
    if (!isFinite(sec) || sec < 0) return "0:00";
    var m = Math.floor(sec / 60);
    var s = Math.floor(sec % 60);
    return m + ":" + (s < 10 ? "0" : "") + s;
  }

  /* Room mastery calculation */
  function roomStats(room) {
    var total = room.anchors.length;
    var mastered = 0;
    var learning = 0;
    room.anchors.forEach(function (a) {
      var c = getCard(a.id);
      if (c.status === "mastered") mastered += 1;
      else if (c.status === "learning") learning += 1;
    });
    var pct = total ? Math.round((mastered / total) * 100) : 0;
    return { total: total, mastered: mastered, learning: learning, pct: pct };
  }

  function overallStats() {
    var flat = allAnchorsFlat();
    var total = flat.length;
    var mastered = 0;
    var learning = 0;
    var easeSum = 0;
    var easeCount = 0;
    flat.forEach(function (item) {
      var c = getCard(item.anchor.id);
      if (c.status === "mastered") mastered += 1;
      else if (c.status === "learning") learning += 1;
      if (c.reps > 0 || c.lapses > 0) {
        easeSum += c.ease;
        easeCount += 1;
      }
    });
    return {
      total: total,
      mastered: mastered,
      learning: learning,
      unseen: total - mastered - learning,
      pct: total ? Math.round((mastered / total) * 100) : 0,
      avgEase: easeCount ? (easeSum / easeCount).toFixed(2) : "2.50"
    };
  }

  /* Render Header Mastery Ring & Floorplan Bar */
  function renderHeaderAndTabs() {
    var ov = overallStats();
    var circ = 2 * Math.PI * 14;
    var arc = document.getElementById("mastery-ring-arc");
    if (arc) {
      arc.setAttribute("stroke-dasharray", circ.toFixed(2));
      arc.setAttribute("stroke-dashoffset", (circ * (1 - ov.pct / 100)).toFixed(2));
    }
    var pctEl = document.getElementById("mastery-ring-pct");
    if (pctEl) pctEl.textContent = ov.pct + "%";
    var cntEl = document.getElementById("mastery-ring-count");
    if (cntEl) cntEl.textContent = ov.mastered + " / " + ov.total + " mastered";

    var bossBadge = document.getElementById("boss-count-badge");
    if (bossBadge) bossBadge.textContent = ov.total + " Traps";

    var room = currentRoom();
    document.documentElement.style.setProperty("--room-accent", room.theme_color);

    var bar = document.getElementById("room-floorplan");
    if (!bar) return;
    bar.innerHTML = ROOMS.map(function (r, idx) {
      var rs = roomStats(r);
      var selected = idx === state.roomIdx;
      var num = idx < 9 ? "0" + (idx + 1) : String(idx + 1);
      return (
        '<button type="button" class="room-tab" role="tab" data-room-idx="' + idx + '" ' +
        'aria-selected="' + (selected ? "true" : "false") + '" ' +
        'style="--tab-accent:' + escHtml(r.theme_color) + '">' +
          '<div class="room-tab-top">' +
            '<span class="room-tab-index"><span class="room-swatch"></span>Room ' + num + '</span>' +
            '<span class="room-tab-pct">' + rs.pct + '%</span>' +
          '</div>' +
          '<div class="room-tab-name" title="' + escHtml(r.name) + '">' + escHtml(r.name) + '</div>' +
          '<div class="room-mini-bar"><div class="room-mini-fill" style="width:' + rs.pct + '%"></div></div>' +
        '</button>'
      );
    }).join("");
  }

  /* Render Stage Canvas + Pins */
  function renderStage() {
    var room = currentRoom();
    var titleEl = document.getElementById("stage-room-title");
    var metaEl = document.getElementById("stage-room-meta");
    if (titleEl) titleEl.textContent = room.name;
    if (metaEl) metaEl.textContent = "Room " + room.order + " of " + ROOMS.length + " · " + room.anchors.length + " Anchors";

    var mediaLayer = document.getElementById("room-media-layer");
    if (mediaLayer) {
      if (room.image_path) {
        mediaLayer.innerHTML = '<img src="' + escHtml(room.image_path) + '" alt="' + escHtml(room.name) + ' illustration">';
      } else {
        mediaLayer.innerHTML = buildArchitecturalRoomSVG(room, state.roomIdx, {
          hideIcons: state.mode === "l2",
          idPrefix: "stage"
        });
      }
    }

    var pathLayer = document.getElementById("walk-path-layer");
    if (pathLayer) {
      pathLayer.innerHTML = buildWalkPathSVG(room);
      pathLayer.classList.toggle("is-hidden", !state.showPath);
    }

    var pinsLayer = document.getElementById("pins-layer");
    if (!pinsLayer) return;

    pinsLayer.innerHTML = room.anchors.map(function (anchor, idx) {
      var card = getCard(anchor.id);
      var isActive = idx === state.anchorIdx;
      var tipBelow = anchor.y < 28 ? " tip-below" : "";
      var dotMark = card.status === "mastered" ? "✓" : (card.status === "learning" ? "•" : "");
      var innerHtml = "";
      var tooltipHtml = "";
      var ariaLabel = "Pin " + anchor.order;

      if (state.mode === "l2") {
        innerHtml = '<span class="pin-blank-num">' + anchor.order + '</span>';
        ariaLabel = "Pin " + anchor.order + " in " + anchor.zone + " (blank recall)";
      } else if (state.mode === "l1") {
        innerHtml =
          '<span class="pin-icon" aria-hidden="true">' + escHtml(anchor.symbol_icon) + '</span>' +
          '<span class="pin-num-corner">' + anchor.order + '</span>';
        tooltipHtml =
          '<span class="pin-tooltip">' +
            '<strong>' + escHtml(anchor.symbol_title) + '</strong>' +
            '<span>Click to test recall</span>' +
          '</span>';
        ariaLabel = "Pin " + anchor.order + ": " + anchor.symbol_title;
      } else {
        innerHtml =
          '<span class="pin-icon" aria-hidden="true">' + escHtml(anchor.symbol_icon) + '</span>' +
          '<span class="pin-num-corner">' + anchor.order + '</span>';
        tooltipHtml =
          '<span class="pin-tooltip">' +
            '<strong>' + escHtml(anchor.symbol_title) + '</strong>' +
            '<span>' + escHtml(anchor.concept_term) + '</span>' +
          '</span>';
        ariaLabel = "Pin " + anchor.order + ": " + anchor.symbol_title + " — " + anchor.concept_term;
      }

      return (
        '<button type="button" class="hotspot-pin' + (isActive ? " is-active" : "") + tipBelow + '" ' +
        'data-anchor-idx="' + idx + '" data-status="' + escHtml(card.status) + '" ' +
        'style="left:' + anchor.x + '%;top:' + anchor.y + '%" ' +
        'aria-label="' + escHtml(ariaLabel) + '" aria-pressed="' + (isActive ? "true" : "false") + '">' +
          innerHtml +
          '<span class="pin-status-dot" aria-hidden="true">' + dotMark + '</span>' +
          tooltipHtml +
        '</button>'
      );
    }).join("");
  }

  /* Render Audio Memory Walk Bar */
  function renderWalkBar() {
    var bar = document.getElementById("walk-bar");
    if (!bar) return;
    var room = currentRoom();
    var hasAudio = !!room.audio_path;
    var hasSpeech = typeof window.speechSynthesis !== "undefined";

    var playerHtml = "";
    if (hasAudio) {
      playerHtml =
        '<div class="walk-bar-top">' +
          '<div class="walk-controls">' +
            '<button type="button" class="btn-primary" id="audio-play-btn">▶ Play Room Walk</button>' +
            '<button type="button" class="btn-secondary" id="audio-speed-btn">' + state.audioRate + 'x</button>' +
          '</div>' +
          '<div class="audio-scrubber-wrap">' +
            '<input type="range" class="audio-scrubber" id="audio-scrubber" min="0" max="100" value="0" aria-label="Audio walk position">' +
            '<span class="audio-time" id="audio-time">0:00 / 0:00</span>' +
          '</div>' +
          '<audio id="room-audio-el" preload="metadata" src="' + escHtml(room.audio_path) + '"></audio>' +
        '</div>';
    } else {
      var speechLabel = state.speechActive
        ? (state.speechPaused ? "▶ Resume Voice Walk" : "❚❚ Pause Voice Walk")
        : "🔊 Listen to Room Walk";
      playerHtml =
        '<div class="walk-bar-top">' +
          '<div class="walk-controls">' +
            (hasSpeech
              ? '<button type="button" class="btn-primary" id="speech-toggle-btn">' + speechLabel + '</button>' +
                (state.speechActive ? '<button type="button" class="btn-secondary" id="speech-stop-btn">■ Stop</button>' : '') +
                '<button type="button" class="btn-secondary" id="speech-rate-btn">Speed ' + state.speechRate + 'x</button>'
              : '<span class="atlas-tag">Voice synthesis unavailable in this browser — read the walk script below.</span>') +
          '</div>' +
          '<span class="atlas-tag">' + (hasSpeech ? "Zero-Cost Web Speech Narration" : "Offline Text Walk") + '</span>' +
        '</div>';
    }

    bar.innerHTML =
      playerHtml +
      (room.setting_description ? '<p class="setting-caption">' + escHtml(room.setting_description) + '</p>' : '') +
      '<details class="narrative-details"' + (state.mode === "explore" ? "" : "") + '>' +
        '<summary>▸ Read Spoken Walk Narrative (' + room.walk_narrative.trim().split(/\s+/).filter(Boolean).length + ' words)</summary>' +
        '<p class="narrative-text">' + escHtml(room.walk_narrative) + '</p>' +
      '</details>';

    if (hasAudio) {
      wireAudioElement();
    } else {
      wireSpeechControls();
    }
  }

  function wireAudioElement() {
    var audio = document.getElementById("room-audio-el");
    var playBtn = document.getElementById("audio-play-btn");
    var speedBtn = document.getElementById("audio-speed-btn");
    var scrubber = document.getElementById("audio-scrubber");
    var timeEl = document.getElementById("audio-time");
    if (!audio || !playBtn) return;

    state.audioEl = audio;
    audio.playbackRate = state.audioRate;

    playBtn.addEventListener("click", function () {
      if (audio.paused) {
        audio.play().catch(function () {});
        playBtn.textContent = "❚❚ Pause Walk";
      } else {
        audio.pause();
        playBtn.textContent = "▶ Play Room Walk";
      }
    });

    if (speedBtn) {
      speedBtn.addEventListener("click", function () {
        var rates = [0.85, 1.0, 1.25];
        var next = rates[(rates.indexOf(state.audioRate) + 1) % rates.length];
        state.audioRate = next;
        audio.playbackRate = next;
        speedBtn.textContent = next + "x";
      });
    }

    audio.addEventListener("timeupdate", function () {
      if (scrubber && audio.duration) {
        scrubber.value = String((audio.currentTime / audio.duration) * 100);
      }
      if (timeEl) {
        timeEl.textContent = formatSeconds(audio.currentTime) + " / " + formatSeconds(audio.duration || 0);
      }
    });

    audio.addEventListener("loadedmetadata", function () {
      if (timeEl) {
        timeEl.textContent = "0:00 / " + formatSeconds(audio.duration || 0);
      }
    });

    audio.addEventListener("ended", function () {
      playBtn.textContent = "▶ Play Room Walk";
    });

    if (scrubber) {
      scrubber.addEventListener("input", function () {
        if (audio.duration) {
          audio.currentTime = (parseFloat(scrubber.value) / 100) * audio.duration;
        }
      });
    }
  }

  function wireSpeechControls() {
    var toggleBtn = document.getElementById("speech-toggle-btn");
    var stopBtn = document.getElementById("speech-stop-btn");
    var rateBtn = document.getElementById("speech-rate-btn");

    if (toggleBtn) {
      toggleBtn.addEventListener("click", function () {
        if (!window.speechSynthesis) return;
        if (state.speechActive && !state.speechPaused) {
          window.speechSynthesis.pause();
          state.speechPaused = true;
          renderWalkBar();
          return;
        }
        if (state.speechActive && state.speechPaused) {
          window.speechSynthesis.resume();
          state.speechPaused = false;
          renderWalkBar();
          return;
        }
        window.speechSynthesis.cancel();
        var utter = new SpeechSynthesisUtterance(currentRoom().walk_narrative);
        utter.rate = state.speechRate;
        utter.onend = function () {
          state.speechActive = false;
          state.speechPaused = false;
          renderWalkBar();
        };
        utter.onerror = function () {
          state.speechActive = false;
          state.speechPaused = false;
          renderWalkBar();
        };
        state.speechActive = true;
        state.speechPaused = false;
        window.speechSynthesis.speak(utter);
        renderWalkBar();
      });
    }

    if (stopBtn) {
      stopBtn.addEventListener("click", function () {
        stopAudioAndSpeech();
        renderWalkBar();
      });
    }

    if (rateBtn) {
      rateBtn.addEventListener("click", function () {
        var rates = [0.9, 1.0, 1.2];
        state.speechRate = rates[(rates.indexOf(state.speechRate) + 1) % rates.length];
        if (state.speechActive) {
          stopAudioAndSpeech();
          showToast("Voice speed set to " + state.speechRate + "x — press Listen to restart");
        }
        renderWalkBar();
      });
    }
  }

  /* Render Inspector / Active Recall Panel */
  function renderInspector() {
    var panel = document.getElementById("inspector-panel");
    if (!panel) return;
    var room = currentRoom();
    var anchor = currentAnchor();
    var card = getCard(anchor.id);

    if (state.mode === "explore") {
      if (!card.viewed) {
        card.viewed = true;
        saveProgress();
      }
      var hasNextInRoom = state.anchorIdx < room.anchors.length - 1;
      var hasNextRoom = state.roomIdx < ROOMS.length - 1;
      var jumpLabel = hasNextInRoom
        ? "Step to Anchor #" + room.anchors[state.anchorIdx + 1].order + " →"
        : (hasNextRoom ? "Enter Room " + ROOMS[state.roomIdx + 1].order + " →" : "Loop back to Room 1 ↺");

      panel.innerHTML =
        '<div class="inspector-head">' +
          '<div>' +
            '<div class="anchor-id-row">' +
              '<span class="pin-badge">Pin #' + anchor.order + '</span>' +
              '<span class="zone-badge">' + escHtml(anchor.zone) + '</span>' +
              '<span class="status-badge status-' + escHtml(card.status) + '">' + escHtml(card.status) + '</span>' +
            '</div>' +
            '<h3 class="symbol-heading">' +
              '<span class="symbol-heading-icon" aria-hidden="true">' + escHtml(anchor.symbol_icon) + '</span>' +
              '<span>' + escHtml(anchor.symbol_title) + '</span>' +
            '</h3>' +
          '</div>' +
          '<div class="step-nav">' +
            '<button type="button" class="step-btn" id="prev-anchor-btn" title="Previous anchor" aria-label="Previous anchor">‹</button>' +
            '<button type="button" class="step-btn" id="next-anchor-btn" title="Next anchor" aria-label="Next anchor">›</button>' +
          '</div>' +
        '</div>' +

        '<div class="info-block">' +
          '<span class="block-label">Visual Scene</span>' +
          '<p class="visual-placard">' + escHtml(anchor.symbol_visual) + '</p>' +
        '</div>' +

        '<div class="info-block">' +
          '<span class="block-label">Encoded Concept</span>' +
          '<h4 class="concept-term-title">' + escHtml(anchor.concept_term) + '</h4>' +
          '<p class="body-copy">' + escHtml(anchor.concept_detail) + '</p>' +
        '</div>' +

        '<div class="info-block bridge-callout">' +
          '<span class="block-label">Mnemonic Bridge</span>' +
          '<p class="body-copy">' + escHtml(anchor.mnemonic_bridge) + '</p>' +
        '</div>' +

        '<div class="info-block story-box">' +
          '<span class="block-label">Story Link to Next Anchor</span>' +
          '<p class="body-copy">' + escHtml(anchor.story_link) + '</p>' +
          '<button type="button" class="story-jump-btn" id="story-jump-btn">' + escHtml(jumpLabel) + '</button>' +
        '</div>' +

        '<div class="trap-alert">' +
          '<span class="block-label">⚠ Misconception Alert</span>' +
          '<p><strong>Trap:</strong> ' + escHtml(anchor.misconception_trap.trap) + '</p>' +
          '<p><strong>Correction:</strong> ' + escHtml(anchor.misconception_trap.correction) + '</p>' +
        '</div>';

      wireInspectorNavButtons();
      return;
    }

    /* Recall L1 or Recall L2 */
    var isL2 = state.mode === "l2";
    var headerTitle = isL2 && !state.revealed
      ? "Pin #" + anchor.order + " · Blank Spatial Recall"
      : anchor.symbol_title;
    var headerIcon = isL2 && !state.revealed ? "◌" : anchor.symbol_icon;

    var bodyHtml = "";
    if (!state.revealed) {
      var promptBlock = isL2
        ? '<div class="recall-prompt-box">' +
            '<span class="block-label">Level 2 · Zero-Hint Spatial Recall</span>' +
            '<p class="recall-cue-text">Look at <strong>Pin #' + anchor.order + '</strong> (' + escHtml(anchor.zone) + ') in this room. Reconstruct the bizarre visual object, the exact concept it encodes, and the mechanism before flipping.</p>' +
          '</div>'
        : '<div class="recall-prompt-box">' +
            '<span class="block-label">Level 1 · Guided Visual Cue</span>' +
            '<p class="recall-cue-text">' + escHtml(anchor.recall_cue) + '</p>' +
          '</div>';

      bodyHtml =
        promptBlock +
        '<div>' +
          '<label class="scratchpad-label" for="recall-scratchpad">Active Recall Scratchpad (Optional)</label>' +
          '<textarea id="recall-scratchpad" class="recall-scratchpad" placeholder="Jot down the concept and key mechanism before peeking...">' + escHtml(state.scratchText) + '</textarea>' +
        '</div>' +
        '<button type="button" class="btn-primary" id="reveal-btn">Reveal Answer (Space)</button>';
    } else {
      var pAgain = formatInterval(computeSM2(card, 1).interval);
      var pHard = formatInterval(computeSM2(card, 3).interval);
      var pGood = formatInterval(computeSM2(card, 4).interval);
      var pEasy = formatInterval(computeSM2(card, 5).interval);

      bodyHtml =
        (state.scratchText.trim()
          ? '<div class="user-attempt-box"><span class="block-label">Your Recall Attempt</span><p class="body-copy">' + escHtml(state.scratchText.trim()) + '</p></div>'
          : '') +
        '<div class="info-block">' +
          '<span class="block-label">Visual Scene</span>' +
          '<p class="visual-placard">' + escHtml(anchor.symbol_visual) + '</p>' +
        '</div>' +
        '<div class="info-block">' +
          '<span class="block-label">Encoded Concept</span>' +
          '<h4 class="concept-term-title">' + escHtml(anchor.concept_term) + '</h4>' +
          '<p class="body-copy">' + escHtml(anchor.concept_detail) + '</p>' +
        '</div>' +
        '<div class="info-block bridge-callout">' +
          '<span class="block-label">Mnemonic Bridge</span>' +
          '<p class="body-copy">' + escHtml(anchor.mnemonic_bridge) + '</p>' +
        '</div>' +
        '<details class="narrative-details">' +
          '<summary>▸ Check Misconception Trap</summary>' +
          '<div class="trap-alert" style="margin-top:8px">' +
            '<p><strong>Trap:</strong> ' + escHtml(anchor.misconception_trap.trap) + '</p>' +
            '<p><strong>Correction:</strong> ' + escHtml(anchor.misconception_trap.correction) + '</p>' +
          '</div>' +
        '</details>' +
        '<div class="sm2-grade-panel">' +
          '<span class="block-label">Grade Your Recall (SM-2 Spaced Repetition)</span>' +
          '<div class="sm2-grid">' +
            '<button type="button" class="grade-btn grade-again" data-grade="1"><strong>Again</strong><span>' + pAgain + ' · A</span></button>' +
            '<button type="button" class="grade-btn grade-hard" data-grade="3"><strong>Hard</strong><span>' + pHard + ' · H</span></button>' +
            '<button type="button" class="grade-btn grade-good" data-grade="4"><strong>Good</strong><span>' + pGood + ' · G</span></button>' +
            '<button type="button" class="grade-btn grade-easy" data-grade="5"><strong>Easy</strong><span>' + pEasy + ' · E</span></button>' +
          '</div>' +
        '</div>';
    }

    panel.innerHTML =
      '<div class="inspector-head">' +
        '<div>' +
          '<div class="anchor-id-row">' +
            '<span class="pin-badge">Pin #' + anchor.order + ' / ' + room.anchors.length + '</span>' +
            '<span class="zone-badge">' + escHtml(anchor.zone) + '</span>' +
            '<span class="status-badge status-' + escHtml(card.status) + '">' + escHtml(card.status) + '</span>' +
          '</div>' +
          '<h3 class="symbol-heading">' +
            '<span class="symbol-heading-icon" aria-hidden="true">' + escHtml(headerIcon) + '</span>' +
            '<span>' + escHtml(headerTitle) + '</span>' +
          '</h3>' +
        '</div>' +
        '<div class="step-nav">' +
          '<button type="button" class="step-btn" id="prev-anchor-btn" title="Previous anchor" aria-label="Previous anchor">‹</button>' +
          '<button type="button" class="step-btn" id="next-anchor-btn" title="Next anchor" aria-label="Next anchor">›</button>' +
        '</div>' +
      '</div>' +
      bodyHtml +
      '<div class="sm2-telemetry">' +
        '<span>Ease: ' + (card.ease || 2.5).toFixed(2) + '</span>' +
        '<span>Interval: ' + formatInterval(card.interval) + '</span>' +
        '<span>Streak: ' + (card.streak || 0) + '</span>' +
        '<span>Reps: ' + (card.reps || 0) + '</span>' +
      '</div>';

    wireInspectorNavButtons();

    var scratchEl = document.getElementById("recall-scratchpad");
    if (scratchEl) {
      scratchEl.addEventListener("input", function () {
        state.scratchText = scratchEl.value;
      });
    }
    var revealBtn = document.getElementById("reveal-btn");
    if (revealBtn) {
      revealBtn.addEventListener("click", function () {
        state.revealed = true;
        renderInspector();
      });
    }
    panel.querySelectorAll("[data-grade]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        gradeCurrentAnchor(parseInt(btn.getAttribute("data-grade"), 10));
      });
    });
  }

  function wireInspectorNavButtons() {
    var prevBtn = document.getElementById("prev-anchor-btn");
    var nextBtn = document.getElementById("next-anchor-btn");
    var jumpBtn = document.getElementById("story-jump-btn");

    if (prevBtn) {
      prevBtn.addEventListener("click", function () {
        var room = currentRoom();
        selectAnchor((state.anchorIdx - 1 + room.anchors.length) % room.anchors.length);
      });
    }
    if (nextBtn) {
      nextBtn.addEventListener("click", function () {
        var room = currentRoom();
        selectAnchor((state.anchorIdx + 1) % room.anchors.length);
      });
    }
    if (jumpBtn) {
      jumpBtn.addEventListener("click", function () {
        var room = currentRoom();
        if (state.anchorIdx < room.anchors.length - 1) {
          selectAnchor(state.anchorIdx + 1);
        } else if (state.roomIdx < ROOMS.length - 1) {
          selectRoom(state.roomIdx + 1, 0);
        } else {
          selectRoom(0, 0);
        }
      });
    }
  }

  function gradeCurrentAnchor(quality) {
    var anchor = currentAnchor();
    var updated = computeSM2(getCard(anchor.id), quality);
    state.progress.cards[anchor.id] = updated;
    if (updated.streak > (state.progress.bestStreak || 0)) {
      state.progress.bestStreak = updated.streak;
    }
    saveProgress();

    var labels = { 1: "Again", 3: "Hard", 4: "Good", 5: "Easy" };
    showToast((labels[quality] || "Saved") + " · Next review in " + formatInterval(updated.interval));

    /* Advance to next pin in room */
    var room = currentRoom();
    state.revealed = false;
    state.scratchText = "";
    if (state.anchorIdx < room.anchors.length - 1) {
      state.anchorIdx += 1;
    } else {
      state.anchorIdx = 0;
    }
    renderAll();
  }

  /* Boss Round Logic */
  function startBossRound(opts) {
    var scope = (opts && opts.scope) || state.boss.scope || "all";
    var shuffle = opts && typeof opts.shuffle === "boolean" ? opts.shuffle : state.boss.shuffled;
    var items = opts && opts.customQueue
      ? opts.customQueue.slice()
      : (scope === "room"
        ? currentRoom().anchors.map(function (a, aIdx) {
            return { room: currentRoom(), roomIdx: state.roomIdx, anchor: a, anchorIdx: aIdx };
          })
        : allAnchorsFlat());

    if (shuffle) {
      for (var i = items.length - 1; i > 0; i--) {
        var j = Math.floor(Math.random() * (i + 1));
        var tmp = items[i];
        items[i] = items[j];
        items[j] = tmp;
      }
    }

    state.boss = {
      scope: scope,
      shuffled: shuffle,
      queue: items,
      index: 0,
      answeredIdx: null,
      score: 0,
      streak: 0,
      results: []
    };
    renderBossArena();
  }

  function answerBossOption(optIdx) {
    var b = state.boss;
    if (b.answeredIdx !== null || b.index >= b.queue.length) return;
    var item = b.queue[b.index];
    var trap = item.anchor.misconception_trap;
    var isCorrect = optIdx === trap.correct_index;

    b.answeredIdx = optIdx;
    if (isCorrect) {
      b.score += 1;
      b.streak += 1;
    } else {
      b.streak = 0;
    }
    b.results.push({ item: item, chosen: optIdx, correct: isCorrect });

    var card = getCard(item.anchor.id);
    card.bossCorrect = isCorrect;
    if (isCorrect && card.status === "unseen") {
      card.status = "learning";
    }
    if (b.index === b.queue.length - 1 && b.scope === "all") {
      var pct = Math.round((b.score / b.queue.length) * 100);
      if (state.progress.bestBossPct === null || pct > state.progress.bestBossPct) {
        state.progress.bestBossPct = pct;
      }
    }
    saveProgress();
    renderHeaderAndTabs();
    renderHeatmap();
    renderBossArena();
  }

  function renderBossArena() {
    var arena = document.getElementById("boss-arena");
    if (!arena) return;
    var b = state.boss;
    if (!b.queue.length) {
      startBossRound({ scope: "all", shuffle: false });
      return;
    }

    var total = b.queue.length;
    var finished = b.index >= total;

    if (finished) {
      var pct = Math.round((b.score / total) * 100);
      var rank = pct >= 92 ? "Grand Palace Architect" : (pct >= 75 ? "Senior Vault Sentinel" : (pct >= 50 ? "Embassy Apprentice" : "Initiate Walker"));
      var missed = b.results.filter(function (r) { return !r.correct; });

      var perRoomHtml = ROOMS.map(function (room) {
        var rRes = b.results.filter(function (res) { return res.item.room.id === room.id; });
        if (!rRes.length) return "";
        var rPass = rRes.filter(function (res) { return res.correct; }).length;
        return (
          '<div class="kpi-tile">' +
            '<span>' + escHtml(room.name) + '</span>' +
            '<strong>' + rPass + ' / ' + rRes.length + '</strong>' +
          '</div>'
        );
      }).join("");

      var missedHtml = missed.length
        ? '<div class="info-block"><span class="block-label">Traps to Revisit (' + missed.length + ')</span>' +
            missed.map(function (m) {
              return (
                '<div class="trap-alert" style="margin-top:8px">' +
                  '<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">' +
                    '<strong>' + escHtml(m.item.anchor.symbol_icon) + ' ' + escHtml(m.item.anchor.concept_term) + '</strong>' +
                    '<button type="button" class="story-jump-btn" data-jump-room="' + m.item.roomIdx + '" data-jump-anchor="' + m.item.anchorIdx + '">Inspect Anchor →</button>' +
                  '</div>' +
                  '<p><strong>Correction:</strong> ' + escHtml(m.item.anchor.misconception_trap.correction) + '</p>' +
                '</div>'
              );
            }).join("") +
          '</div>'
        : '<div class="bridge-callout"><strong>Flawless Gauntlet!</strong> You sidestepped every single misconception trap across the palace.</div>';

      arena.innerHTML =
        '<div class="boss-top">' +
          '<div>' +
            '<span class="block-label">Boss Round Complete</span>' +
            '<h2 style="margin:2px 0 0;font-family:var(--font-serif)">' + escHtml(rank) + '</h2>' +
          '</div>' +
          '<div class="walk-controls">' +
            (missed.length ? '<button type="button" class="btn-primary" id="boss-retry-missed">Retry Missed (' + missed.length + ')</button>' : '') +
            '<button type="button" class="btn-secondary" id="boss-restart-all">Run Full Gauntlet</button>' +
          '</div>' +
        '</div>' +
        '<div class="boss-summary-score">' +
          '<div><span class="block-label">Final Score</span><div class="boss-score-big">' + b.score + ' / ' + total + ' (' + pct + '%)</div></div>' +
          '<div class="kpi-strip" style="flex:1;margin:0;min-width:260px">' + perRoomHtml + '</div>' +
        '</div>' +
        missedHtml;

      var retryBtn = document.getElementById("boss-retry-missed");
      if (retryBtn) {
        retryBtn.addEventListener("click", function () {
          startBossRound({
            scope: "custom",
            shuffle: false,
            customQueue: missed.map(function (m) { return m.item; })
          });
        });
      }
      var restartBtn = document.getElementById("boss-restart-all");
      if (restartBtn) {
        restartBtn.addEventListener("click", function () {
          startBossRound({ scope: "all", shuffle: b.shuffled });
        });
      }
      arena.querySelectorAll("[data-jump-room]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var rIdx = parseInt(btn.getAttribute("data-jump-room"), 10);
          var aIdx = parseInt(btn.getAttribute("data-jump-anchor"), 10);
          state.mode = "explore";
          selectRoom(rIdx, aIdx);
        });
      });
      return;
    }

    var current = b.queue[b.index];
    var trap = current.anchor.misconception_trap;
    var progressPct = Math.round(((b.index + (b.answeredIdx !== null ? 1 : 0)) / total) * 100);

    var optionsHtml = trap.quiz_options.map(function (opt, idx) {
      var cls = "boss-opt-btn";
      if (b.answeredIdx !== null) {
        if (idx === trap.correct_index) cls += " is-correct";
        else if (idx === b.answeredIdx) cls += " is-wrong";
      }
      return (
        '<button type="button" class="' + cls + '" data-boss-opt="' + idx + '"' + (b.answeredIdx !== null ? " disabled" : "") + '>' +
          '<span class="boss-opt-letter">' + (OPTION_LETTERS[idx] || (idx + 1)) + '</span>' +
          '<span>' + escHtml(opt) + '</span>' +
        '</button>'
      );
    }).join("");

    var feedbackHtml = "";
    if (b.answeredIdx !== null) {
      var passed = b.answeredIdx === trap.correct_index;
      feedbackHtml =
        '<div class="boss-feedback ' + (passed ? "fb-pass" : "fb-fail") + '">' +
          '<div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px">' +
            '<strong>' + (passed ? "✓ Trap Dodged!" : "✗ Trap Triggered") + ' · ' + escHtml(current.anchor.symbol_icon) + ' ' + escHtml(current.anchor.symbol_title) + '</strong>' +
            '<span class="zone-badge">' + escHtml(current.anchor.concept_term) + '</span>' +
          '</div>' +
          '<div class="boss-diag-grid">' +
            '<div><span class="block-label">The Common Trap</span><p class="body-copy">' + escHtml(trap.trap) + '</p></div>' +
            '<div><span class="block-label">Why &amp; How to Distinguish</span><p class="body-copy">' + escHtml(trap.correction) + '</p></div>' +
          '</div>' +
          '<div style="display:flex;justify-content:flex-end">' +
            '<button type="button" class="btn-primary" id="boss-next-btn">' + (b.index === total - 1 ? "View Final Score →" : "Next Challenge →") + '</button>' +
          '</div>' +
        '</div>';
    }

    arena.innerHTML =
      '<div class="boss-top">' +
        '<div>' +
          '<span class="block-label">Misconception Gauntlet · Challenge ' + (b.index + 1) + ' of ' + total + '</span>' +
          '<div class="anchor-id-row" style="margin:4px 0 0">' +
            '<span class="pin-badge">Room ' + current.room.order + ' · Pin #' + current.anchor.order + '</span>' +
            '<span class="zone-badge">Score: ' + b.score + ' / ' + (b.index + (b.answeredIdx !== null ? 1 : 0)) + '</span>' +
            '<span class="zone-badge">Streak: ' + b.streak + '</span>' +
          '</div>' +
        '</div>' +
        '<div class="walk-controls">' +
          '<button type="button" class="toggle-chip" id="boss-scope-btn" aria-pressed="' + (b.scope === "all" ? "true" : "false") + '">' + (b.scope === "all" ? "All Rooms" : "Current Room") + '</button>' +
          '<button type="button" class="toggle-chip" id="boss-shuffle-btn" aria-pressed="' + (b.shuffled ? "true" : "false") + '">Shuffle</button>' +
        '</div>' +
      '</div>' +
      '<div class="boss-progress-track"><div class="boss-progress-fill" style="width:' + progressPct + '%"></div></div>' +
      '<h3 class="boss-question">' + escHtml(trap.quiz_question) + '</h3>' +
      '<div class="boss-options">' + optionsHtml + '</div>' +
      feedbackHtml;

    arena.querySelectorAll("[data-boss-opt]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        answerBossOption(parseInt(btn.getAttribute("data-boss-opt"), 10));
      });
    });

    var nextBtn = document.getElementById("boss-next-btn");
    if (nextBtn) {
      nextBtn.addEventListener("click", function () {
        state.boss.index += 1;
        state.boss.answeredIdx = null;
        renderBossArena();
      });
    }

    var scopeBtn = document.getElementById("boss-scope-btn");
    if (scopeBtn) {
      scopeBtn.addEventListener("click", function () {
        var nextScope = b.scope === "all" ? "room" : "all";
        startBossRound({ scope: nextScope, shuffle: b.shuffled });
      });
    }

    var shuffleBtn = document.getElementById("boss-shuffle-btn");
    if (shuffleBtn) {
      shuffleBtn.addEventListener("click", function () {
        startBossRound({ scope: b.scope === "custom" ? "all" : b.scope, shuffle: !b.shuffled });
      });
    }
  }

  /* Render Mastery Heatmap */
  function renderHeatmap() {
    var ov = overallStats();
    var kpiEl = document.getElementById("heatmap-kpis");
    if (kpiEl) {
      kpiEl.innerHTML =
        '<div class="kpi-tile"><span>Mastered</span><strong>' + ov.mastered + ' / ' + ov.total + ' (' + ov.pct + '%)</strong></div>' +
        '<div class="kpi-tile"><span>In Learning</span><strong>' + ov.learning + '</strong></div>' +
        '<div class="kpi-tile"><span>Avg SM-2 Ease</span><strong>' + ov.avgEase + '</strong></div>' +
        '<div class="kpi-tile"><span>Best Recall Streak</span><strong>' + (state.progress.bestStreak || 0) + '</strong></div>' +
        '<div class="kpi-tile"><span>Boss Round Best</span><strong>' + (state.progress.bestBossPct === null ? "—" : state.progress.bestBossPct + "%") + '</strong></div>';
    }

    var roomsEl = document.getElementById("heatmap-rooms");
    if (!roomsEl) return;

    roomsEl.innerHTML = ROOMS.map(function (room, rIdx) {
      var rs = roomStats(room);
      var tilesHtml = room.anchors.map(function (anchor, aIdx) {
        var c = getCard(anchor.id);
        var bossDot = c.bossCorrect === true ? " · Quiz ✓" : (c.bossCorrect === false ? " · Quiz ✗" : "");
        var titleText = state.mode === "l2"
          ? "Pin #" + anchor.order + " (" + anchor.zone + ")"
          : anchor.symbol_icon + " " + anchor.symbol_title;
        return (
          '<button type="button" class="heat-tile" data-status="' + escHtml(c.status) + '" data-heat-room="' + rIdx + '" data-heat-anchor="' + aIdx + '">' +
            '<div class="heat-tile-top">' +
              '<span>Pin #' + anchor.order + '</span>' +
              '<span>' + escHtml(c.status) + '</span>' +
            '</div>' +
            '<div class="heat-tile-title">' + escHtml(titleText) + '</div>' +
            '<div class="heat-tile-meta">Int ' + formatInterval(c.interval) + ' · EF ' + (c.ease || 2.5).toFixed(2) + bossDot + '</div>' +
          '</button>'
        );
      }).join("");

      return (
        '<div class="heatmap-room-row">' +
          '<div class="heatmap-room-label">' +
            '<span><span class="room-swatch" style="display:inline-block;margin-right:7px;background:' + escHtml(room.theme_color) + '"></span>Room ' + room.order + ': ' + escHtml(room.name) + '</span>' +
            '<span class="atlas-tag">' + rs.mastered + '/' + rs.total + ' mastered</span>' +
          '</div>' +
          '<div class="heatmap-tiles">' + tilesHtml + '</div>' +
        '</div>'
      );
    }).join("");
  }

  /* Build Print Study Sheet (room visuals + legend + fold-over answer key) */
  function buildPrintSheet() {
    var sheet = document.getElementById("print-sheet");
    if (!sheet) return;

    var roomsHtml = ROOMS.map(function (room, rIdx) {
      var visualHtml = room.image_path
        ? '<img src="' + escHtml(room.image_path) + '" alt="' + escHtml(room.name) + '">'
        : buildArchitecturalRoomSVG(room, rIdx, { hideIcons: false, forceLight: true, idPrefix: "print" });

      var pinsHtml = room.anchors.map(function (a) {
        return '<span class="print-pin" style="left:' + a.x + '%;top:' + a.y + '%">' + a.order + '</span>';
      }).join("");

      var rowsHtml = room.anchors.map(function (a) {
        return (
          '<tr>' +
            '<td><strong>#' + a.order + '</strong></td>' +
            '<td>' + escHtml(a.symbol_icon) + ' ' + escHtml(a.symbol_title) + ' <br><small>(' + escHtml(a.zone) + ')</small></td>' +
            '<td>' + escHtml(a.recall_cue) + '</td>' +
          '</tr>'
        );
      }).join("");

      return (
        '<article class="print-room">' +
          '<h2 style="border-left-color:' + escHtml(room.theme_color) + '">Room ' + room.order + ': ' + escHtml(room.name) + '</h2>' +
          '<p class="print-setting">' + escHtml(room.setting_description) + '</p>' +
          '<div class="print-visual">' + visualHtml + pinsHtml + '</div>' +
          '<table class="print-table">' +
            '<thead><tr><th style="width:42px">Pin</th><th style="width:32%">Visual Anchor</th><th>Active Recall Prompt</th></tr></thead>' +
            '<tbody>' + rowsHtml + '</tbody>' +
          '</table>' +
          '<p class="print-narrative"><strong>Walk Narrative:</strong> ' + escHtml(room.walk_narrative) + '</p>' +
        '</article>'
      );
    }).join("");

    var keyHtml = ROOMS.map(function (room) {
      var rows = room.anchors.map(function (a) {
        return (
          '<tr>' +
            '<td><strong>#' + a.order + '</strong></td>' +
            '<td><strong>' + escHtml(a.concept_term) + '</strong><br><small>' + escHtml(a.symbol_title) + '</small></td>' +
            '<td>' + escHtml(a.mnemonic_bridge) + '<br><small>' + escHtml(a.concept_detail) + '</small></td>' +
            '<td><strong>Trap:</strong> ' + escHtml(a.misconception_trap.trap) + '<br><strong>Fix:</strong> ' + escHtml(a.misconception_trap.correction) + '</td>' +
          '</tr>'
        );
      }).join("");

      return (
        '<div class="print-key-room">' +
          '<h3>Room ' + room.order + ': ' + escHtml(room.name) + '</h3>' +
          '<table class="print-table">' +
            '<thead><tr><th style="width:42px">Pin</th><th style="width:24%">Concept</th><th style="width:38%">Bridge &amp; Explanation</th><th>Misconception Trap</th></tr></thead>' +
            '<tbody>' + rows + '</tbody>' +
          '</table>' +
        '</div>'
      );
    }).join("");

    sheet.innerHTML =
      '<div class="print-header">' +
        '<h1>' + escHtml(PALACE.title) + '</h1>' +
        '<p>' + escHtml(PALACE.subtitle || "") + ' · Visual Memory Palace Study Sheet</p>' +
      '</div>' +
      roomsHtml +
      '<section class="print-answer-key">' +
        '<h2>Fold-Over Answer Key &amp; Misconception Reference</h2>' +
        keyHtml +
      '</section>';
  }

  /* Master Render Orchestrator */
  function renderModeLayout() {
    var grid = document.getElementById("workspace-grid");
    var stageCol = document.getElementById("stage-column");
    var inspector = document.getElementById("inspector-panel");
    var bossArena = document.getElementById("boss-arena");
    var stageTools = document.getElementById("stage-tools");
    var isBoss = state.mode === "boss";

    if (grid) grid.classList.toggle("boss-active", isBoss);
    if (stageCol) stageCol.hidden = isBoss;
    if (inspector) inspector.hidden = isBoss;
    if (bossArena) bossArena.hidden = !isBoss;
    if (stageTools) stageTools.style.visibility = isBoss ? "hidden" : "visible";

    document.querySelectorAll(".mode-btn").forEach(function (btn) {
      btn.setAttribute("aria-pressed", btn.getAttribute("data-mode") === state.mode ? "true" : "false");
    });

    var pathBtn = document.getElementById("toggle-path-btn");
    if (pathBtn) pathBtn.setAttribute("aria-pressed", state.showPath ? "true" : "false");
  }

  function renderAll() {
    renderHeaderAndTabs();
    renderModeLayout();
    if (state.mode === "boss") {
      if (!state.boss.queue.length) {
        startBossRound({ scope: "all", shuffle: false });
      } else {
        renderBossArena();
      }
    } else {
      renderStage();
      renderWalkBar();
      renderInspector();
    }
    renderHeatmap();
  }

  function selectRoom(rIdx, aIdx) {
    stopAudioAndSpeech();
    state.roomIdx = Math.max(0, Math.min(ROOMS.length - 1, rIdx));
    state.anchorIdx = typeof aIdx === "number"
      ? Math.max(0, Math.min(currentRoom().anchors.length - 1, aIdx))
      : 0;
    state.revealed = false;
    state.scratchText = "";
    renderAll();
  }

  function selectAnchor(aIdx) {
    var room = currentRoom();
    if (aIdx < 0 || aIdx >= room.anchors.length) return;
    state.anchorIdx = aIdx;
    state.revealed = false;
    state.scratchText = "";
    renderStage();
    renderInspector();
  }

  function setMode(nextMode) {
    if (MODES.indexOf(nextMode) === -1) return;
    stopAudioAndSpeech();
    state.mode = nextMode;
    state.revealed = false;
    state.scratchText = "";
    if (nextMode === "boss" && (!state.boss.queue.length || state.boss.index >= state.boss.queue.length)) {
      startBossRound({ scope: "all", shuffle: state.boss.shuffled });
    }
    renderAll();
  }

  /* Two-state color-scheme toggle per Modern Web Guidance */
  function applySchemeOverride(override) {
    var meta = document.querySelector('meta[name="color-scheme"]');
    var val = override || "light dark";
    if (meta) meta.setAttribute("content", val);
    if (override) document.documentElement.setAttribute("data-theme", override);
    else document.documentElement.removeAttribute("data-theme");
    renderStage();
  }

  function toggleTheme() {
    var systemDark = !!(window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
    var currentlyDark = isDarkScheme();
    var target = currentlyDark ? "light" : "dark";
    var matchesSystem = (target === "dark") === systemDark;
    try {
      if (matchesSystem) {
        localStorage.removeItem("vmp-color-scheme");
        applySchemeOverride(null);
      } else {
        localStorage.setItem("vmp-color-scheme", target);
        applySchemeOverride(target);
      }
    } catch (e) {
      applySchemeOverride(target);
    }
  }

  window.addEventListener("storage", function (ev) {
    if (ev.key === "vmp-color-scheme") {
      applySchemeOverride(ev.newValue === "dark" || ev.newValue === "light" ? ev.newValue : null);
    }
  });

  if (window.matchMedia) {
    var mq = window.matchMedia("(prefers-color-scheme: dark)");
    if (mq.addEventListener) {
      mq.addEventListener("change", function () {
        if (!currentRoom().image_path) renderStage();
      });
    }
  }

  /* Event Delegation */
  document.getElementById("room-floorplan").addEventListener("click", function (ev) {
    var tab = ev.target.closest("[data-room-idx]");
    if (!tab) return;
    var idx = parseInt(tab.getAttribute("data-room-idx"), 10);
    if (state.mode === "boss") state.mode = "explore";
    selectRoom(idx, 0);
  });

  document.getElementById("pins-layer").addEventListener("click", function (ev) {
    var pin = ev.target.closest("[data-anchor-idx]");
    if (!pin) return;
    selectAnchor(parseInt(pin.getAttribute("data-anchor-idx"), 10));
  });

  document.querySelectorAll(".mode-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      setMode(btn.getAttribute("data-mode"));
    });
  });

  document.getElementById("toggle-path-btn").addEventListener("click", function () {
    state.showPath = !state.showPath;
    renderModeLayout();
    var pathLayer = document.getElementById("walk-path-layer");
    if (pathLayer) pathLayer.classList.toggle("is-hidden", !state.showPath);
  });

  document.getElementById("theme-toggle-btn").addEventListener("click", toggleTheme);

  document.getElementById("print-btn").addEventListener("click", function () {
    window.print();
  });

  document.getElementById("mastery-jump-btn").addEventListener("click", function () {
    var target = document.getElementById("heatmap-section");
    if (target) target.scrollIntoView({ behavior: "smooth" });
  });

  document.getElementById("heatmap-rooms").addEventListener("click", function (ev) {
    var tile = ev.target.closest("[data-heat-room]");
    if (!tile) return;
    var rIdx = parseInt(tile.getAttribute("data-heat-room"), 10);
    var aIdx = parseInt(tile.getAttribute("data-heat-anchor"), 10);
    if (state.mode === "boss") state.mode = "explore";
    selectRoom(rIdx, aIdx);
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  /* Dialog wiring + light-dismiss fallback for browsers lacking closedby */
  var resetDialog = document.getElementById("reset-dialog");
  var shortcutsDialog = document.getElementById("shortcuts-dialog");

  document.getElementById("open-reset-btn").addEventListener("click", function () {
    if (resetDialog && resetDialog.showModal) resetDialog.showModal();
  });

  document.getElementById("shortcuts-btn").addEventListener("click", function () {
    if (shortcutsDialog && shortcutsDialog.showModal) shortcutsDialog.showModal();
  });

  if (resetDialog) {
    resetDialog.addEventListener("close", function () {
      var val = resetDialog.returnValue;
      resetDialog.returnValue = "";
      if (val === "reset") {
        state.progress = { cards: {}, bestStreak: 0, bestBossPct: null };
        saveProgress();
        state.revealed = false;
        state.scratchText = "";
        if (state.mode === "boss") {
          startBossRound({ scope: "all", shuffle: false });
        }
        renderAll();
        showToast("Palace progress cleared.");
      }
    });
  }

  if (shortcutsDialog) {
    shortcutsDialog.addEventListener("close", function () {
      shortcutsDialog.returnValue = "";
    });
  }

  if (typeof HTMLDialogElement !== "undefined" && !("closedBy" in HTMLDialogElement.prototype)) {
    var isOutside = function (e, dlg) {
      var r = dlg.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    document.querySelectorAll('dialog[closedby="any"]').forEach(function (dlg) {
      var pressedOutside = false;
      dlg.addEventListener("pointerdown", function (e) { pressedOutside = isOutside(e, dlg); });
      dlg.addEventListener("pointerup", function (e) {
        if (pressedOutside && isOutside(e, dlg)) dlg.close();
      });
    });
  }

  /* Global Keyboard Shortcuts */
  document.addEventListener("keydown", function (ev) {
    if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
    if ((resetDialog && resetDialog.open) || (shortcutsDialog && shortcutsDialog.open)) return;

    var tag = ev.target && ev.target.tagName ? ev.target.tagName.toLowerCase() : "";
    if (tag === "textarea" || tag === "input" || tag === "select") return;

    if (ev.key >= "1" && ev.key <= "9") {
      var num = parseInt(ev.key, 10) - 1;
      if (state.mode === "boss") {
        if (num < 4 && state.boss.answeredIdx === null) {
          ev.preventDefault();
          answerBossOption(num);
        }
      } else if (num < currentRoom().anchors.length) {
        ev.preventDefault();
        selectAnchor(num);
      }
      return;
    }

    if (ev.code === "Space" || ev.key === " ") {
      if (state.mode === "l1" || state.mode === "l2") {
        ev.preventDefault();
        state.revealed = !state.revealed;
        renderInspector();
      }
      return;
    }

    if (ev.key === "ArrowLeft") {
      if (state.mode !== "boss") {
        ev.preventDefault();
        selectRoom((state.roomIdx - 1 + ROOMS.length) % ROOMS.length, 0);
      }
      return;
    }

    if (ev.key === "ArrowRight") {
      if (state.mode === "boss" && state.boss.answeredIdx !== null) {
        ev.preventDefault();
        state.boss.index += 1;
        state.boss.answeredIdx = null;
        renderBossArena();
      } else if (state.mode !== "boss") {
        ev.preventDefault();
        selectRoom((state.roomIdx + 1) % ROOMS.length, 0);
      }
      return;
    }

    var lower = ev.key.toLowerCase();
    if (lower === "m") {
      ev.preventDefault();
      var nextMode = MODES[(MODES.indexOf(state.mode) + 1) % MODES.length];
      setMode(nextMode);
      return;
    }

    if (lower === "p" && state.mode !== "boss") {
      ev.preventDefault();
      state.showPath = !state.showPath;
      renderModeLayout();
      var pl = document.getElementById("walk-path-layer");
      if (pl) pl.classList.toggle("is-hidden", !state.showPath);
      return;
    }

    if ((state.mode === "l1" || state.mode === "l2") && state.revealed) {
      var keyToGrade = { a: 1, h: 3, g: 4, e: 5 };
      if (keyToGrade[lower]) {
        ev.preventDefault();
        gradeCurrentAnchor(keyToGrade[lower]);
      }
    }
  });

  /* Initial boot */
  buildPrintSheet();
  renderAll();
})();
"""


if __name__ == "__main__":
    raise SystemExit(main())
