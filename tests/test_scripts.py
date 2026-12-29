#!/usr/bin/env python3
"""Comprehensive unittest / pytest-compatible test suite for Visual Memory Palace scripts.

Tests:
  - skill/scripts/validate_palace.py
  - skill/scripts/export_anki.py
  - skill/scripts/build_palace.py (runs automatically once present)
  - package_skill.py (security audit + deterministic ZIP packaging)
"""

from __future__ import annotations

import base64
import copy
import json
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skill"
SCRIPTS_DIR = SKILL_DIR / "scripts"
VALIDATE_SCRIPT = SCRIPTS_DIR / "validate_palace.py"
EXPORT_SCRIPT = SCRIPTS_DIR / "export_anki.py"
BUILD_SCRIPT = SCRIPTS_DIR / "build_palace.py"
SAMPLE_PALACE = SKILL_DIR / "examples" / "sample-palace.json"
PACKAGE_SCRIPT = REPO_ROOT / "package_skill.py"

sys.path.insert(0, str(REPO_ROOT))
import package_skill  # noqa: E402

PRICE_RE = re.compile(r"\$\d")


def _make_narrative(room_label: str) -> str:
    # 105 words — cleanly inside the recommended 80-220 word window.
    return (
        f"Step inside {room_label} across the cool marble threshold while warm brass lanterns flicker "
        "overhead. Along the far left wall, notice the first bizarre bronze fixture humming quietly beside "
        "carved oak paneling, dripping bright wax onto the flagstones to lead your gaze forward. Follow that "
        "glistening wax ribbon toward the center-left stone table where the second copper contraption clicks "
        "in steady rhythm, tossing colored glass marbles across the floor. Trace the rolling marbles into the "
        "right alcove where the third iron mechanism snaps shut with a metallic chime, releasing a cool draft "
        "that pulls you straight through the open archway into the next chamber of your palace."
    )


def make_valid_palace(num_rooms: int = 2, anchors_per_room: int = 3) -> dict:
    # Pre-spaced coordinates (pairwise distance >= 20, inside x: 8..92, y: 12..88).
    coord_pool = [
        (16, 48, "left-wall"),
        (36, 28, "center-left"),
        (52, 72, "foreground"),
        (68, 34, "center-right"),
        (84, 58, "right-wall"),
        (50, 20, "ceiling"),
        (30, 74, "foreground"),
        (80, 22, "right-wall"),
    ]
    rooms = []
    for r_idx in range(1, num_rooms + 1):
        anchors = []
        for a_idx in range(1, anchors_per_room + 1):
            x, y, zone = coord_pool[(a_idx - 1) % len(coord_pool)]
            anchors.append(
                {
                    "id": f"r{r_idx}-a{a_idx}",
                    "order": a_idx,
                    "x": x,
                    "y": y,
                    "zone": zone,
                    "symbol_title": f"Brass Owl #{r_idx}-{a_idx}",
                    "symbol_icon": "🦉",
                    "symbol_visual": f"A hammered brass owl holding a scarlet wax seal in alcove {a_idx}.",
                    "concept_term": f"Protocol Mechanism {r_idx}-{a_idx}",
                    "concept_detail": f"Detailed technical explanation for concept {r_idx}-{a_idx} covering exact behavior.",
                    "mnemonic_bridge": "The brass owl's stamped wax seal proves authenticity before entry.",
                    "story_link": "Scarlet wax drips off the seal and forms a trail pointing to the next fixture.",
                    "recall_cue": f"What security rule does the hammered owl with the scarlet seal in alcove {a_idx} encode?",
                    "misconception_trap": {
                        "trap": "Assuming any unverified token header can be trusted before signature checks.",
                        "correction": "Always validate issuer, audience, expiry, and cryptographic signature first.",
                        "quiz_question": f"In room {r_idx} scenario {a_idx}, which verification step prevents forgery?",
                        "quiz_options": [
                            "Verify signature with pinned public key and strict algorithm allowlist",
                            "Trust the client-supplied algorithm header unconditionally",
                            "Skip expiry checks when the payload parses as JSON",
                            "Store long-lived secrets in plaintext URL query parameters",
                        ],
                        "correct_index": 0,
                    },
                }
            )
        rooms.append(
            {
                "id": f"room-{r_idx}",
                "order": r_idx,
                "name": f"Chamber {r_idx}: The Brass Observatory",
                "theme_color": f"#2A6F{r_idx}B",
                "setting_description": "A vaulted terracotta and brass gallery lit by warm clerestory windows.",
                "walk_narrative": _make_narrative(f"Chamber {r_idx}"),
                "image_prompt": (
                    "Wide 16:10 architectural cutaway interior of a brass conservatory in editorial gouache, "
                    "distinct concrete physical props on left, center, and right walls, completely textless "
                    "illustration, no text, no words, no letters, no labels, no watermarks."
                ),
                "image_path": None,
                "audio_path": None,
                "anchors": anchors,
            }
        )
    return {
        "schema_version": "1.0",
        "title": "Test Security Palace: The Brass Embassy",
        "subtitle": "Master core authentication invariants across two vivid rooms",
        "domain": "engineering",
        "target_audience": "Backend engineers and security reviewers",
        "visual_style": "Editorial gouache and fine ink architectural cutaway, warm lantern lighting",
        "rooms": rooms,
    }


def make_tiny_png_bytes() -> bytes:
    """Create a valid 1x1 RGBA PNG using stdlib zlib + struct only."""

    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack("!I", len(payload)) + tag + payload + struct.pack("!I", crc)

    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = chunk(b"IHDR", struct.pack("!IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
    raw_scanline = b"\x00\x2a\x6f\x7b\xff"
    idat = chunk(b"IDAT", zlib.compress(raw_scanline))
    iend = chunk(b"IEND", b"")
    return sig + ihdr + idat + iend


def run_isolated(script_path: pathlib.Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    """Copy a script alone into a fresh /tmp directory and run it with cwd=that directory."""
    with tempfile.TemporaryDirectory(prefix="vmp_test_iso_") as tmp:
        tmp_path = pathlib.Path(tmp)
        copied = tmp_path / script_path.name
        shutil.copy2(script_path, copied)
        return subprocess.run(
            [sys.executable, str(copied), *args],
            cwd=str(tmp_path),
            capture_output=True,
            text=True,
            timeout=30,
        )


class TestValidatePalace(unittest.TestCase):
    def _write_json(self, tmp_dir: str, data: dict, name: str = "palace.json") -> pathlib.Path:
        p = pathlib.Path(tmp_dir) / name
        p.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return p

    def test_valid_palace_passes_normal_strict_and_json_standalone(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = self._write_json(tmp, make_valid_palace())

            proc = run_isolated(VALIDATE_SCRIPT, [str(p)])
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("PASS", proc.stdout)
            self.assertIn("Images needed: 2", proc.stdout)
            self.assertIn("Audio needed: 2", proc.stdout)
            self.assertIn("Zero-Cost Offline SVG mode: 0 tool runs", proc.stdout)
            self.assertIsNone(PRICE_RE.search(proc.stdout), "Validator stdout must never contain dollar prices")

            proc_strict = run_isolated(VALIDATE_SCRIPT, [str(p), "--strict"])
            self.assertEqual(proc_strict.returncode, 0, proc_strict.stdout)

            proc_json = run_isolated(VALIDATE_SCRIPT, [str(p), "--json"])
            self.assertEqual(proc_json.returncode, 0, proc_json.stdout)
            self.assertIsNone(PRICE_RE.search(proc_json.stdout))
            payload = json.loads(proc_json.stdout)
            self.assertTrue(payload["valid"])
            self.assertEqual(payload["errors"], [])
            self.assertEqual(payload["warnings"], [])
            self.assertEqual(payload["tool_run_estimate"]["images_needed"], 2)
            self.assertEqual(payload["tool_run_estimate"]["audio_needed"], 2)
            self.assertEqual(payload["tool_run_estimate"]["zero_cost_svg_mode_runs"], 0)

    def test_tool_run_estimate_counts_already_set_media(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = make_valid_palace()
            data["rooms"][0]["image_path"] = "assets/room-1.png"
            data["rooms"][1]["audio_path"] = "assets/room-2.mp3"
            p = self._write_json(tmp, data)

            proc = run_isolated(VALIDATE_SCRIPT, [str(p), "--json"])
            self.assertEqual(proc.returncode, 0)
            est = json.loads(proc.stdout)["tool_run_estimate"]
            self.assertEqual(est["images_needed"], 1)
            self.assertEqual(est["images_already_present"], 1)
            self.assertEqual(est["audio_needed"], 1)
            self.assertEqual(est["audio_already_present"], 1)

    def test_overlapping_coordinates_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = make_valid_palace()
            # Distance = hypot(5, 5) = 7.07 < 12.0
            data["rooms"][0]["anchors"][0]["x"] = 30
            data["rooms"][0]["anchors"][0]["y"] = 40
            data["rooms"][0]["anchors"][1]["x"] = 35
            data["rooms"][0]["anchors"][1]["y"] = 45
            p = self._write_json(tmp, data)

            proc = run_isolated(VALIDATE_SCRIPT, [str(p), "--json"])
            self.assertEqual(proc.returncode, 1)
            report = json.loads(proc.stdout)
            self.assertFalse(report["valid"])
            self.assertTrue(any("overlap" in e or "12" in e for e in report["errors"]))

    def test_exact_minimum_distance_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = make_valid_palace()
            data["rooms"][0]["anchors"][0]["x"] = 20
            data["rooms"][0]["anchors"][0]["y"] = 40
            data["rooms"][0]["anchors"][1]["x"] = 32
            data["rooms"][0]["anchors"][1]["y"] = 40
            p = self._write_json(tmp, data)

            proc = run_isolated(VALIDATE_SCRIPT, [str(p)])
            self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_out_of_bounds_coordinates_fail(self) -> None:
        for bad_x, bad_y in [(7.9, 50), (92.1, 50), (50, 11.9), (50, 88.1)]:
            with self.subTest(x=bad_x, y=bad_y), tempfile.TemporaryDirectory() as tmp:
                data = make_valid_palace()
                data["rooms"][0]["anchors"][0]["x"] = bad_x
                data["rooms"][0]["anchors"][0]["y"] = bad_y
                p = self._write_json(tmp, data)
                proc = run_isolated(VALIDATE_SCRIPT, [str(p), "--json"])
                self.assertEqual(proc.returncode, 1)
                report = json.loads(proc.stdout)
                self.assertTrue(any("out of bounds" in e for e in report["errors"]))

    def test_missing_zero_text_directive_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = make_valid_palace()
            data["rooms"][0]["image_prompt"] = (
                "Wide interior watercolor of a brass observatory with an owl and lanterns."
            )
            p = self._write_json(tmp, data)
            proc = run_isolated(VALIDATE_SCRIPT, [str(p), "--json"])
            self.assertEqual(proc.returncode, 1)
            report = json.loads(proc.stdout)
            self.assertTrue(any("zero-text" in e for e in report["errors"]))

    def test_cliche_detection_warns_default_and_errors_strict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = make_valid_palace()
            data["rooms"][0]["anchors"][0]["symbol_title"] = "Glowing Orb Pedestal"
            data["rooms"][0]["anchors"][1]["symbol_visual"] = "A flickering hologram hovers beside turning gears."
            data["rooms"][1]["image_prompt"] += " Avoid neon brain artifacts."  # triggers neon brain
            p = self._write_json(tmp, data)

            proc_default = run_isolated(VALIDATE_SCRIPT, [str(p), "--json"])
            self.assertEqual(proc_default.returncode, 0)
            rep_def = json.loads(proc_default.stdout)
            self.assertTrue(rep_def["valid"])
            joined_w = " ".join(rep_def["warnings"]).lower()
            self.assertIn("glowing orb", joined_w)
            self.assertIn("hologram", joined_w)
            self.assertIn("gears turning", joined_w)
            self.assertIn("neon brain", joined_w)

            proc_strict = run_isolated(VALIDATE_SCRIPT, [str(p), "--strict", "--json"])
            self.assertEqual(proc_strict.returncode, 1)
            rep_strict = json.loads(proc_strict.stdout)
            self.assertFalse(rep_strict["valid"])
            self.assertGreaterEqual(len(rep_strict["errors"]), 4)

    def test_recall_cue_leak_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = make_valid_palace()
            data["rooms"][0]["anchors"][0]["concept_term"] = "Refresh Token Rotation"
            data["rooms"][0]["anchors"][0]["recall_cue"] = (
                "How does the spinning vault demonstrate refresh token rotation?"
            )
            # Short concept_term (< 5 chars) should NOT trigger a leak warning.
            data["rooms"][0]["anchors"][1]["concept_term"] = "PKCE"
            data["rooms"][0]["anchors"][1]["recall_cue"] = "Explain the PKCE brass lock."
            p = self._write_json(tmp, data)

            proc = run_isolated(VALIDATE_SCRIPT, [str(p), "--json"])
            self.assertEqual(proc.returncode, 0)
            rep = json.loads(proc.stdout)
            self.assertEqual(len(rep["warnings"]), 1)
            self.assertIn("Refresh Token Rotation", rep["warnings"][0])

            proc_strict = run_isolated(VALIDATE_SCRIPT, [str(p), "--strict"])
            self.assertEqual(proc_strict.returncode, 1)

    def test_chunking_limits_rooms_and_anchors(self) -> None:
        cases = [
            ("too_few_rooms", make_valid_palace(num_rooms=1, anchors_per_room=3)),
            ("too_many_rooms", make_valid_palace(num_rooms=7, anchors_per_room=3)),
            ("too_few_anchors", make_valid_palace(num_rooms=2, anchors_per_room=2)),
            ("too_many_anchors", make_valid_palace(num_rooms=2, anchors_per_room=8)),
        ]
        for label, data in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                p = self._write_json(tmp, data)
                proc = run_isolated(VALIDATE_SCRIPT, [str(p), "--json"])
                self.assertEqual(proc.returncode, 1)
                rep = json.loads(proc.stdout)
                self.assertTrue(any("chunking" in e.lower() for e in rep["errors"]))

    def test_duplicate_ids_and_non_sequential_orders_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = make_valid_palace()
            data["rooms"][1]["id"] = data["rooms"][0]["id"]
            data["rooms"][1]["anchors"][0]["id"] = data["rooms"][0]["anchors"][0]["id"]
            data["rooms"][1]["order"] = 5
            data["rooms"][0]["anchors"][2]["order"] = 9
            p = self._write_json(tmp, data)

            proc = run_isolated(VALIDATE_SCRIPT, [str(p), "--json"])
            self.assertEqual(proc.returncode, 1)
            errs = " ".join(json.loads(proc.stdout)["errors"])
            self.assertIn("duplicate room id", errs)
            self.assertIn("duplicate anchor id", errs)
            self.assertIn("expected sequential order", errs)

    def test_malformed_misconception_trap_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = make_valid_palace()
            trap = data["rooms"][0]["anchors"][0]["misconception_trap"]
            trap["quiz_options"] = ["Option A", "option a", "Option C", ""]
            trap["correct_index"] = 4
            data["rooms"][0]["anchors"][1]["misconception_trap"]["correct_index"] = True  # bool != int
            p = self._write_json(tmp, data)

            proc = run_isolated(VALIDATE_SCRIPT, [str(p), "--json"])
            self.assertEqual(proc.returncode, 1)
            errs = " ".join(json.loads(proc.stdout)["errors"])
            self.assertIn("duplicate option", errs)
            self.assertIn("correct_index", errs)


class TestExportAnki(unittest.TestCase):
    def test_export_generates_valid_tsv_and_schedule_with_escaping(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            data = make_valid_palace(num_rooms=2, anchors_per_room=3)
            # Inject tabs, newlines, quotes, and HTML tags to test escaping thoroughly.
            a0 = data["rooms"][0]["anchors"][0]
            a0["symbol_visual"] = 'A brass owl\twith "sharp"\nclaws <script>alert(1)</script>.'
            a0["concept_detail"] = "Line 1\r\nLine 2\tTabbed & <unsafe>"
            a0["mnemonic_bridge"] = "Bridge\nwith newline\tand tab"

            src = tmp_path / "palace.json"
            src.write_text(json.dumps(data, indent=2), encoding="utf-8")
            out_dir = tmp_path / "study-pack"

            proc = run_isolated(EXPORT_SCRIPT, [str(src), "--out-dir", str(out_dir)])
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIsNone(PRICE_RE.search(proc.stdout))

            tsv_path = out_dir / "anki-deck.tsv"
            sched_path = out_dir / "review-schedule.md"
            self.assertTrue(tsv_path.is_file())
            self.assertTrue(sched_path.is_file())

            tsv_lines = tsv_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(tsv_lines[0], "#separator:tab")
            self.assertEqual(tsv_lines[1], "#html:true")
            self.assertEqual(tsv_lines[2], "#tags column:6")

            data_rows = [ln for ln in tsv_lines if ln and not ln.startswith("#")]
            # 2 rooms * 3 anchors * 2 cards/anchor = 12 cards
            self.assertEqual(len(data_rows), 12)

            recall_rows = []
            trap_rows = []
            for row in data_rows:
                cols = row.split("\t")
                self.assertEqual(len(cols), 6, f"Expected 6 TSV columns, got {len(cols)}: {row!r}")
                tags = cols[5].split(" ")
                self.assertIn("memory-palace", tags)
                self.assertIn("domain-engineering", tags)
                for tag in tags:
                    self.assertRegex(tag, r"^[a-z0-9-]+$")
                if "card-recall" in tags:
                    recall_rows.append(cols)
                elif "card-misconception" in tags:
                    trap_rows.append(cols)

            self.assertEqual(len(recall_rows), 6)
            self.assertEqual(len(trap_rows), 6)

            # Verify HTML escaping & newline conversion on row 0
            first_front = recall_rows[0][0]
            self.assertNotIn("<script>", first_front)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", first_front)
            self.assertIn("&quot;sharp&quot;", first_front)
            self.assertIn("<br>", first_front)
            # Recall front must NOT leak concept_term
            self.assertNotIn("Protocol Mechanism 1-1", first_front)

            # Verify review-schedule.md content
            sched_text = sched_path.read_text(encoding="utf-8")
            self.assertIsNone(PRICE_RE.search(sched_text))
            for milestone in ("Day 1", "Day 3", "Day 7", "Day 14", "Day 30"):
                self.assertIn(milestone, sched_text)
            for mode in ("Explore", "Recall L1", "Recall L2", "Boss Round"):
                self.assertIn(mode, sched_text)
            self.assertIn("Chamber 1: The Brass Observatory", sched_text)
            self.assertIn("Chamber 2: The Brass Observatory", sched_text)
            self.assertIn("anki-deck.tsv", sched_text)


class TestBuildPalace(unittest.TestCase):
    @unittest.skipUnless(
        BUILD_SCRIPT.is_file() and SAMPLE_PALACE.is_file(),
        "build_palace.py or sample-palace.json not yet present",
    )
    def test_build_sample_palace_isolated_and_svg_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_html = pathlib.Path(tmp) / "memory-palace.html"
            proc = run_isolated(BUILD_SCRIPT, [str(SAMPLE_PALACE), "--out", str(out_html)])
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertTrue(out_html.is_file())

            html_text = out_html.read_text(encoding="utf-8")
            self.assertGreater(len(html_text), 5000)
            self.assertIn("<html", html_text.lower())
            self.assertIn("</html>", html_text.lower())
            # Self-contained offline: no external http(s) script or stylesheet CDN links
            self.assertNotRegex(html_text, r'<script[^>]+src=["\']https?://')
            self.assertNotRegex(html_text, r'<link[^>]+href=["\']https?://')
            # Must contain SVG fallback support and all 4 study modes
            self.assertIn("<svg", html_text.lower())
            lower_html = html_text.lower()
            for token in ("explore", "recall", "boss", "localstorage"):
                self.assertIn(token, lower_html)

    @unittest.skipUnless(BUILD_SCRIPT.is_file(), "build_palace.py not yet present")
    def test_build_embeds_local_png_as_base64_and_escapes_script_tag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            png_bytes = make_tiny_png_bytes()
            png_b64 = base64.b64encode(png_bytes).decode("ascii")
            assets = tmp_path / "assets"
            assets.mkdir()
            (assets / "room-1.png").write_bytes(png_bytes)

            data = make_valid_palace()
            data["rooms"][0]["image_path"] = "assets/room-1.png"
            # Test </script> injection inside JSON payload
            data["rooms"][0]["anchors"][0]["concept_detail"] = "Safe check </script><img src=x> end."
            palace_path = tmp_path / "palace.json"
            palace_path.write_text(json.dumps(data), encoding="utf-8")

            out_html = tmp_path / "embedded.html"
            proc = run_isolated(BUILD_SCRIPT, [str(palace_path), "--out", str(out_html)])
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

            html_text = out_html.read_text(encoding="utf-8")
            self.assertIn(f"data:image/png;base64,{png_b64}", html_text)
            # Raw unescaped </script><img src=x> must NEVER appear in the compiled HTML
            self.assertNotIn("</script><img src=x>", html_text)


class TestPackageSkillSecurityAudit(unittest.TestCase):
    def _create_clean_synthetic_skill(self, root: pathlib.Path) -> pathlib.Path:
        skill_dir = root / "skill"
        (skill_dir / "scripts").mkdir(parents=True)
        (skill_dir / "references").mkdir(parents=True)
        (skill_dir / "examples").mkdir(parents=True)

        (skill_dir / "SKILL.md").write_text(
            "---\n"
            "name: visual-memory-palace\n"
            "description: Use when turning dense study notes or exams into interactive visual memory palaces.\n"
            "summary: Build interactive visual memory palaces and Anki decks.\n"
            'version: "1.0.0"\n'
            "tags: [education, memory-palace, anki]\n"
            "keywords: [sketchy, mnemonics, active-recall]\n"
            "use_cases:\n"
            "  - Medical exam mnemonics\n"
            "  - Cloud certification study\n"
            "---\n\n"
            "# Visual Memory Palace\n\nBody instructions here.\n",
            encoding="utf-8",
        )
        (skill_dir / "references" / "guide.md").write_text("# Guide\nZero prices here.\n", encoding="utf-8")
        (skill_dir / "examples" / "sample-palace.json").write_text(
            json.dumps(make_valid_palace(), indent=2), encoding="utf-8"
        )
        shutil.copy2(VALIDATE_SCRIPT, skill_dir / "scripts" / "validate_palace.py")
        shutil.copy2(EXPORT_SCRIPT, skill_dir / "scripts" / "export_anki.py")
        # Minimal clean standalone stub for build_palace.py in synthetic security unit tests
        (skill_dir / "scripts" / "build_palace.py").write_text(
            "#!/usr/bin/env python3\n"
            "import argparse, pathlib, sys\n"
            "HTML_TEMPLATE = '''<!doctype html><html><body>\n"
            + ("<!-- pad -->\n" * 100)
            + "</body></html>'''\n"
            "def main():\n"
            "    p = argparse.ArgumentParser()\n"
            "    p.add_argument('palace_json')\n"
            "    p.add_argument('--out', required=True)\n"
            "    a = p.parse_args()\n"
            "    pathlib.Path(a.out).write_text(HTML_TEMPLATE, encoding='utf-8')\n"
            "    return 0\n"
            "if __name__ == '__main__':\n"
            "    raise SystemExit(main())\n",
            encoding="utf-8",
        )
        return skill_dir

    def test_clean_synthetic_skill_passes_and_zips_deterministically(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            sdir = self._create_clean_synthetic_skill(tmp_path)
            out_zip = tmp_path / "out.zip"
            res, count = package_skill.package_skill(sdir, out_zip, run_smoke_tests=True)
            self.assertTrue(res.passed, package_skill.format_audit_report(res))
            self.assertGreaterEqual(count, 6)
            self.assertTrue(out_zip.is_file())
            with zipfile.ZipFile(out_zip, "r") as zf:
                names = zf.namelist()
                self.assertIn("visual-memory-palace/SKILL.md", names)
                self.assertIn("visual-memory-palace/scripts/validate_palace.py", names)
                self.assertFalse(any("__MACOSX" in n or "__pycache__" in n for n in names))

    def test_catches_forbidden_network_and_subprocess_imports(self) -> None:
        for bad_line in (
            "import urllib.request\n",
            "import requests\n",
            "import socket\n",
            "from http.client import HTTPConnection\n",
            "import subprocess\n",
            "import validate_palace\n",  # sibling import
        ):
            with self.subTest(bad_line=bad_line.strip()), tempfile.TemporaryDirectory() as tmp:
                sdir = self._create_clean_synthetic_skill(pathlib.Path(tmp))
                target = sdir / "scripts" / "build_palace.py"
                target.write_text(bad_line + target.read_text(encoding="utf-8"), encoding="utf-8")
                res, _ = package_skill.audit_skill(sdir, run_smoke_tests=False)
                self.assertFalse(res.passed)
                self.assertTrue(any("forbidden" in e.lower() for e in res.errors))

    def test_catches_env_eval_exec_and_dunder_file(self) -> None:
        snippets = [
            "import os\nX = os.environ.get('API_KEY')\n",
            "import os\nX = os.getenv('SECRET')\n",
            "X = eval('1+1')\n",
            "exec('x = 1')\n",
            "import pathlib\nP = pathlib.Path(__file__).parent\n",
        ]
        for snippet in snippets:
            with self.subTest(snippet=snippet.strip()), tempfile.TemporaryDirectory() as tmp:
                sdir = self._create_clean_synthetic_skill(pathlib.Path(tmp))
                target = sdir / "scripts" / "build_palace.py"
                target.write_text(target.read_text(encoding="utf-8") + "\n" + snippet, encoding="utf-8")
                res, _ = package_skill.audit_skill(sdir, run_smoke_tests=False)
                self.assertFalse(res.passed)

    def test_catches_hardcoded_dollar_prices(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sdir = self._create_clean_synthetic_skill(pathlib.Path(tmp))
            (sdir / "references" / "guide.md").write_text("Each image costs $0.05.\n", encoding="utf-8")
            res, _ = package_skill.audit_skill(sdir, run_smoke_tests=False)
            self.assertFalse(res.passed)
            self.assertTrue(any("dollar price" in e.lower() for e in res.errors))

    def test_catches_forbidden_files_and_cache_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sdir = self._create_clean_synthetic_skill(pathlib.Path(tmp))
            (sdir / ".DS_Store").write_bytes(b"junk")
            (sdir / "scripts" / "helper.exe").write_bytes(b"MZ")
            cache = sdir / "scripts" / "__pycache__"
            cache.mkdir()
            (cache / "validate_palace.cpython-312.pyc").write_bytes(b"\x00\x00")
            res, _ = package_skill.audit_skill(sdir, run_smoke_tests=False)
            self.assertFalse(res.passed)
            self.assertGreaterEqual(len(res.errors), 3)

    def test_catches_invalid_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sdir = self._create_clean_synthetic_skill(pathlib.Path(tmp))
            (sdir / "SKILL.md").write_text(
                "---\n"
                "name: Bad_Name\n"
                "description: Builds palaces step by step.\n"
                "---\n# Body\n",
                encoding="utf-8",
            )
            res, _ = package_skill.audit_skill(sdir, run_smoke_tests=False)
            self.assertFalse(res.passed)
            joined = " ".join(res.errors)
            self.assertIn("lowercase hyphenated", joined)
            self.assertIn("Use when", joined)

    def test_logic_size_budget_allows_large_template_but_blocks_bloated_logic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sdir = self._create_clean_synthetic_skill(pathlib.Path(tmp))
            target = sdir / "scripts" / "build_palace.py"
            # 25 KB multiline template string -> should still PASS (< 20 KB logic)
            big_template = 'BIG_HTML = """\n' + ("<div>palace room tile</div>\n" * 1000) + '"""\n'
            target.write_text(big_template + target.read_text(encoding="utf-8"), encoding="utf-8")
            res_ok, _ = package_skill.audit_skill(sdir, run_smoke_tests=False)
            self.assertTrue(res_ok.passed, package_skill.format_audit_report(res_ok))

            # 22 KB of executable statements -> must FAIL
            bloated_logic = "\n".join(f"VAR_{i} = {i} + 1" for i in range(1500)) + "\n"
            target.write_text(bloated_logic, encoding="utf-8")
            res_fail, _ = package_skill.audit_skill(sdir, run_smoke_tests=False)
            self.assertFalse(res_fail.passed)
            self.assertTrue(any("logic size" in e.lower() for e in res_fail.errors))

    @unittest.skipUnless(
        (SKILL_DIR / "SKILL.md").is_file()
        and BUILD_SCRIPT.is_file()
        and SAMPLE_PALACE.is_file(),
        "Full skill/ tree not yet complete (waiting for build_palace.py / SKILL.md)",
    )
    def test_real_skill_folder_passes_full_preflight_and_packages_zip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_zip = pathlib.Path(tmp) / "visual-memory-palace.zip"
            proc = subprocess.run(
                [sys.executable, str(PACKAGE_SCRIPT), "--skill-dir", str(SKILL_DIR), "--out", str(out_zip)],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertTrue(out_zip.is_file())
            self.assertGreater(out_zip.stat().st_size, 1000)
            with zipfile.ZipFile(out_zip, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("visual-memory-palace/SKILL.md", names)
                self.assertIn("visual-memory-palace/scripts/validate_palace.py", names)
                self.assertIn("visual-memory-palace/scripts/build_palace.py", names)
                self.assertIn("visual-memory-palace/scripts/export_anki.py", names)
                self.assertIn("visual-memory-palace/examples/sample-palace.json", names)


if __name__ == "__main__":
    unittest.main(verbosity=2)
