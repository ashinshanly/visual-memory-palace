#!/usr/bin/env python3
"""Agensi.io Pre-Flight Security Audit & Deterministic Packager for Visual Memory Palace.

Dev tool kept at the repository root (NOT shipped inside the skill ZIP).
100% Python 3 standard library.

CLI:
    python3 package_skill.py [--skill-dir skill] [--out dist/visual-memory-palace.zip]
"""

from __future__ import annotations

import argparse
import ast
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass, field
from typing import Any

REQUIRED_FRONTMATTER_KEYS = (
    "name",
    "description",
    "summary",
    "version",
    "tags",
    "keywords",
    "use_cases",
)

REQUIRED_SCRIPTS = (
    "validate_palace.py",
    "build_palace.py",
    "export_anki.py",
)

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PRICE_RE = re.compile(r"\$\d")

MAX_DESCRIPTION_CHARS = 500
MAX_FRONTMATTER_CHARS = 1024
MAX_LOGIC_BYTES = 20 * 1024  # 20 KB pure Python logic budget
TEMPLATE_STRING_MIN_BYTES = 256

FORBIDDEN_DIR_NAMES = frozenset(
    {
        "node_modules",
        ".git",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".venv",
        "venv",
        "__MACOSX",
    }
)

FORBIDDEN_FILE_NAMES = frozenset(
    {
        ".DS_Store",
        "Thumbs.db",
        ".env",
        ".env.local",
    }
)

FORBIDDEN_EXTENSIONS = frozenset(
    {
        ".exe",
        ".dll",
        ".so",
        ".dylib",
        ".bin",
        ".app",
        ".wasm",
        ".jar",
        ".war",
        ".pyc",
        ".pyo",
        ".pyd",
        ".class",
        ".o",
        ".a",
        ".com",
        ".bat",
        ".msi",
        ".dmg",
        ".deb",
        ".rpm",
        ".apk",
        ".ipa",
        ".zip",
        ".tar",
        ".gz",
    }
)

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("OpenAI/Stripe-style secret key", re.compile(r"\bsk-(?:live-|proj-)?[A-Za-z0-9_-]{24,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("GitHub PAT", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("AWS Access Key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private Key PEM header", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
)

ALLOWED_BINARY_MEDIA_EXTENSIONS = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".gif",
        ".ico",
        ".mp3",
        ".wav",
        ".ogg",
        ".m4a",
    }
)

FORBIDDEN_IMPORTS = frozenset(
    {
        "urllib",
        "urllib3",
        "http",
        "httplib",
        "socket",
        "ssl",
        "ftplib",
        "smtplib",
        "poplib",
        "imaplib",
        "xmlrpc",
        "requests",
        "httpx",
        "aiohttp",
        "websocket",
        "websockets",
        "paramiko",
        "subprocess",
        "pty",
        "pexpect",
        "ctypes",
        "cffi",
        "importlib",
        "webbrowser",
    }
)

FORBIDDEN_BUILTIN_CALLS = frozenset(
    {
        "eval",
        "exec",
        "compile",
        "__import__",
        "breakpoint",
    }
)

FORBIDDEN_OS_ATTRS = frozenset(
    {
        "environ",
        "environb",
        "getenv",
        "getenvb",
        "putenv",
        "unsetenv",
        "system",
        "popen",
        "execl",
        "execle",
        "execlp",
        "execlpe",
        "execv",
        "execve",
        "execvp",
        "execvpe",
        "spawnl",
        "spawnle",
        "spawnlp",
        "spawnlpe",
        "spawnv",
        "spawnve",
        "spawnvp",
        "spawnvpe",
        "fork",
        "forkpty",
        "posix_spawn",
        "posix_spawnp",
    }
)


@dataclass
class AuditResult:
    checks: list[tuple[str, bool, str]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    skill_name: str = "visual-memory-palace"
    script_sizes: dict[str, tuple[int, int]] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return len(self.errors) == 0


def _unquote_yaml_scalar(raw: str) -> str:
    val = raw.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        inner = val[1:-1]
        if val[0] == '"':
            inner = (
                inner.replace('\\"', '"')
                .replace("\\n", "\n")
                .replace("\\t", "\t")
                .replace("\\\\", "\\")
            )
        else:
            inner = inner.replace("''", "'")
        return inner
    return val


def _parse_inline_yaml_list(raw: str) -> list[str]:
    inner = raw.strip()[1:-1].strip()
    if not inner:
        return []
    items: list[str] = []
    buf: list[str] = []
    in_quote: str | None = None
    escape = False
    for ch in inner:
        if escape:
            buf.append(ch)
            escape = False
            continue
        if in_quote == '"' and ch == "\\":
            buf.append(ch)
            escape = True
            continue
        if ch in ("'", '"'):
            if in_quote is None:
                in_quote = ch
            elif in_quote == ch:
                in_quote = None
            buf.append(ch)
            continue
        if ch == "," and in_quote is None:
            token = _unquote_yaml_scalar("".join(buf))
            if token:
                items.append(token)
            buf = []
            continue
        buf.append(ch)
    tail = _unquote_yaml_scalar("".join(buf))
    if tail:
        items.append(tail)
    return items


def parse_yaml_frontmatter(markdown_text: str) -> tuple[dict[str, Any] | None, str, str, str | None]:
    """Extract and parse YAML frontmatter using stdlib only.

    Returns (parsed_dict_or_None, raw_frontmatter_text, body_text, error_or_None).
    """
    lines = markdown_text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "", markdown_text, "SKILL.md must begin with '---' YAML frontmatter delimiter on line 1."

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break

    if end_idx is None:
        return None, "", markdown_text, "SKILL.md frontmatter is missing closing '---' delimiter."

    fm_lines = lines[1:end_idx]
    raw_fm = "\n".join(fm_lines)
    body = "\n".join(lines[end_idx + 1 :])

    data: dict[str, Any] = {}
    i = 0
    n = len(fm_lines)
    while i < n:
        line = fm_lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        if line.startswith(" ") or line.startswith("\t"):
            return None, raw_fm, body, f"Unexpected indentation in YAML frontmatter at line {i + 2}: {line!r}"

        if ":" not in line:
            return None, raw_fm, body, f"Malformed YAML frontmatter line {i + 2}: {line!r}"

        key, rest = line.split(":", 1)
        key = key.strip()
        val_part = rest.strip()
        if not key:
            return None, raw_fm, body, f"Empty key in YAML frontmatter at line {i + 2}."

        # Multiline block scalar (> or |)
        if val_part in (">", ">-", "|", "|-"):
            block_lines: list[str] = []
            i += 1
            while i < n:
                nxt = fm_lines[i]
                if nxt.startswith(" ") or nxt.startswith("\t"):
                    block_lines.append(nxt.strip())
                    i += 1
                elif not nxt.strip():
                    block_lines.append("")
                    i += 1
                else:
                    break
            joiner = "\n" if val_part.startswith("|") else " "
            data[key] = joiner.join(bl for bl in block_lines if bl or val_part.startswith("|")).strip()
            continue

        # Block list (empty value followed by '- item' lines)
        if val_part == "":
            items: list[str] = []
            i += 1
            while i < n:
                nxt = fm_lines[i]
                nxt_s = nxt.strip()
                if not nxt_s or nxt_s.startswith("#"):
                    i += 1
                    continue
                if nxt_s.startswith("- "):
                    items.append(_unquote_yaml_scalar(nxt_s[2:]))
                    i += 1
                elif nxt_s == "-":
                    items.append("")
                    i += 1
                else:
                    break
            data[key] = items
            continue

        # Inline list [...]
        if val_part.startswith("[") and val_part.endswith("]"):
            data[key] = _parse_inline_yaml_list(val_part)
            i += 1
            continue

        # Scalar value
        data[key] = _unquote_yaml_scalar(val_part)
        i += 1

    return data, raw_fm, body, None


def _check_frontmatter(skill_dir: pathlib.Path, result: AuditResult) -> None:
    skill_md = skill_dir / "SKILL.md"
    before = len(result.errors)
    if not skill_md.is_file():
        result.errors.append(f"Missing required SKILL.md at {skill_md}")
        result.checks.append(("1. SKILL.md & YAML Frontmatter", False, "SKILL.md not found"))
        return

    text = skill_md.read_text(encoding="utf-8")
    fm, raw_fm, body, parse_err = parse_yaml_frontmatter(text)
    if parse_err or fm is None:
        result.errors.append(parse_err or "Invalid YAML frontmatter in SKILL.md")
        result.checks.append(("1. SKILL.md & YAML Frontmatter", False, parse_err or "parse error"))
        return

    for key in REQUIRED_FRONTMATTER_KEYS:
        if key not in fm:
            result.errors.append(f"SKILL.md frontmatter missing required field '{key}'.")

    name = fm.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name):
        result.errors.append(
            f"SKILL.md frontmatter 'name' must be lowercase hyphenated (got {name!r})."
        )
    else:
        result.skill_name = name

    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        result.errors.append("SKILL.md frontmatter 'description' must be a non-empty string.")
    else:
        if not desc.startswith("Use when"):
            result.errors.append(
                "SKILL.md frontmatter 'description' must start with 'Use when' (triggering conditions only)."
            )
        if len(desc) > MAX_DESCRIPTION_CHARS:
            result.errors.append(
                f"SKILL.md frontmatter 'description' is {len(desc)} chars (max {MAX_DESCRIPTION_CHARS})."
            )

    summary = fm.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        result.errors.append("SKILL.md frontmatter 'summary' must be a non-empty string.")

    version = fm.get("version")
    if not isinstance(version, str) or not version.strip():
        result.errors.append("SKILL.md frontmatter 'version' must be a non-empty string.")

    for list_key in ("tags", "keywords", "use_cases"):
        val = fm.get(list_key)
        if not isinstance(val, list) or not val or not all(isinstance(x, str) and x.strip() for x in val):
            result.errors.append(
                f"SKILL.md frontmatter '{list_key}' must be a non-empty list of non-empty strings."
            )

    if len(raw_fm) > MAX_FRONTMATTER_CHARS:
        result.errors.append(
            f"SKILL.md YAML frontmatter is {len(raw_fm)} chars (budget <= {MAX_FRONTMATTER_CHARS} chars)."
        )

    body_lines = len(body.strip().splitlines())
    if body_lines > 450:
        result.warnings.append(f"SKILL.md body has {body_lines} lines (recommended < 450 lines).")

    ok = len(result.errors) == before
    detail = f"name={result.skill_name}, frontmatter={len(raw_fm)} chars, description={len(desc) if isinstance(desc, str) else 0} chars"
    result.checks.append(("1. SKILL.md & YAML Frontmatter", ok, detail))


def _check_directory_hygiene(skill_dir: pathlib.Path, result: AuditResult) -> list[pathlib.Path]:
    before = len(result.errors)
    clean_files: list[pathlib.Path] = []

    for path in sorted(skill_dir.rglob("*")):
        rel = path.relative_to(skill_dir)
        parts = rel.parts

        bad_dirs = [p for p in parts if p in FORBIDDEN_DIR_NAMES]
        if bad_dirs:
            result.errors.append(f"Forbidden directory/cache path in skill tree: {rel.as_posix()}")
            continue

        if path.is_dir():
            continue

        if path.name in FORBIDDEN_FILE_NAMES:
            result.errors.append(f"Forbidden metadata/secret file in skill tree: {rel.as_posix()}")
            continue

        suffix = path.suffix.lower()
        if suffix in FORBIDDEN_EXTENSIONS:
            result.errors.append(f"Forbidden binary/archive file type '{suffix}': {rel.as_posix()}")
            continue

        if suffix not in ALLOWED_BINARY_MEDIA_EXTENSIONS:
            raw_bytes = path.read_bytes()
            if b"\x00" in raw_bytes:
                result.errors.append(f"Unexpected binary file (contains null bytes): {rel.as_posix()}")
                continue

        clean_files.append(path)

    ok = len(result.errors) == before
    result.checks.append(("2. Directory Hygiene & File Types", ok, f"{len(clean_files)} files scanned"))
    return clean_files


def _check_no_dollar_prices(
    skill_dir: pathlib.Path, files: list[pathlib.Path], result: AuditResult
) -> None:
    before = len(result.errors)
    scanned = 0
    for path in files:
        if path.suffix.lower() in ALLOWED_BINARY_MEDIA_EXTENSIONS:
            continue
        scanned += 1
        rel = path.relative_to(skill_dir).as_posix()
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            result.errors.append(f"File is not valid UTF-8 text: {rel}")
            continue
        for line_no, line in enumerate(content.splitlines(), start=1):
            match = PRICE_RE.search(line)
            if match:
                result.errors.append(
                    f"Hardcoded dollar price pattern '{match.group(0)}' found in {rel}:{line_no}."
                )
            for label, secret_re in SECRET_PATTERNS:
                if secret_re.search(line):
                    result.errors.append(
                        f"Potential hardcoded secret ({label}) found in {rel}:{line_no}."
                    )

    ok = len(result.errors) == before
    result.checks.append(("3. Zero Hardcoded Dollar Prices & Secrets", ok, f"{scanned} text files clean"))


def _compute_logic_bytes(source: str, tree: ast.AST) -> tuple[int, int]:
    total_bytes = len(source.encode("utf-8"))
    template_bytes = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            val_bytes = len(node.value.encode("utf-8"))
            if "\n" in node.value and val_bytes >= TEMPLATE_STRING_MIN_BYTES:
                template_bytes += val_bytes
    logic_bytes = max(0, total_bytes - template_bytes)
    return total_bytes, logic_bytes


def _check_scripts_ast_and_size(skill_dir: pathlib.Path, result: AuditResult) -> None:
    scripts_dir = skill_dir / "scripts"
    py_files = sorted(scripts_dir.rglob("*.py")) if scripts_dir.is_dir() else []

    import_errors: list[str] = []
    call_errors: list[str] = []
    size_errors: list[str] = []

    stdlib_names = getattr(sys, "stdlib_module_names", frozenset())

    if not py_files:
        import_errors.append(f"No Python scripts found in {scripts_dir}.")

    for req_script in REQUIRED_SCRIPTS:
        if not (scripts_dir / req_script).is_file():
            import_errors.append(f"Missing required script: scripts/{req_script}")

    for py_path in py_files:
        rel = py_path.relative_to(skill_dir).as_posix()
        source = py_path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(source, filename=rel)
        except SyntaxError as exc:
            import_errors.append(f"Syntax error in {rel}:{exc.lineno}: {exc.msg}")
            continue

        os_aliases: set[str] = set()
        re_aliases: set[str] = set()
        builtins_aliases: set[str] = {"builtins", "__builtins__"}

        for node in ast.walk(tree):
            # Import checks
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in FORBIDDEN_IMPORTS:
                        import_errors.append(f"{rel}:{node.lineno}: forbidden import '{alias.name}'.")
                    elif stdlib_names and top not in stdlib_names:
                        import_errors.append(
                            f"{rel}:{node.lineno}: non-stdlib or sibling import '{alias.name}' is forbidden."
                        )
                    if top == "os":
                        os_aliases.add(alias.asname or "os")
                    elif top == "re":
                        re_aliases.add(alias.asname or "re")
                    elif top == "builtins":
                        builtins_aliases.add(alias.asname or "builtins")

            elif isinstance(node, ast.ImportFrom):
                if node.level and node.level > 0:
                    import_errors.append(f"{rel}:{node.lineno}: relative import is forbidden (must run standalone).")
                elif node.module:
                    top = node.module.split(".")[0]
                    if top in FORBIDDEN_IMPORTS:
                        import_errors.append(f"{rel}:{node.lineno}: forbidden import from '{node.module}'.")
                    elif stdlib_names and top not in stdlib_names:
                        import_errors.append(
                            f"{rel}:{node.lineno}: non-stdlib or sibling import from '{node.module}' is forbidden."
                        )
                    if top == "os":
                        for alias in node.names:
                            if alias.name in FORBIDDEN_OS_ATTRS or alias.name == "*":
                                call_errors.append(
                                    f"{rel}:{node.lineno}: forbidden import 'from os import {alias.name}'."
                                )
                    elif top == "builtins":
                        for alias in node.names:
                            if alias.name in FORBIDDEN_BUILTIN_CALLS or alias.name == "*":
                                call_errors.append(
                                    f"{rel}:{node.lineno}: forbidden import 'from builtins import {alias.name}'."
                                )

            # Call checks (eval, exec, compile, __import__, os.*, getattr env)
            if isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Name) and func.id in FORBIDDEN_BUILTIN_CALLS:
                    call_errors.append(f"{rel}:{node.lineno}: forbidden builtin call '{func.id}()'.")
                elif isinstance(func, ast.Attribute) and func.attr in FORBIDDEN_BUILTIN_CALLS:
                    is_re_compile = (
                        func.attr == "compile"
                        and isinstance(func.value, ast.Name)
                        and func.value.id in re_aliases
                    )
                    if not is_re_compile:
                        if func.attr != "compile" or (
                            isinstance(func.value, ast.Name) and func.value.id in builtins_aliases
                        ):
                            call_errors.append(f"{rel}:{node.lineno}: forbidden dynamic call '.{func.attr}()'.")
                elif isinstance(func, ast.Name) and func.id == "getattr" and len(node.args) >= 2:
                    attr_arg = node.args[1]
                    if isinstance(attr_arg, ast.Constant) and isinstance(attr_arg.value, str):
                        if (
                            attr_arg.value in FORBIDDEN_OS_ATTRS
                            or attr_arg.value in FORBIDDEN_BUILTIN_CALLS
                            or attr_arg.value == "__file__"
                        ):
                            call_errors.append(
                                f"{rel}:{node.lineno}: forbidden dynamic getattr(..., '{attr_arg.value}')."
                            )

            # Attribute access on os.* or .environ / .getenv
            if isinstance(node, ast.Attribute):
                if node.attr in ("environ", "environb", "getenv", "getenvb"):
                    call_errors.append(f"{rel}:{node.lineno}: forbidden environment access '.{node.attr}'.")
                elif isinstance(node.value, ast.Name) and node.value.id in os_aliases:
                    if node.attr in FORBIDDEN_OS_ATTRS:
                        call_errors.append(
                            f"{rel}:{node.lineno}: forbidden os call/attribute '{node.value.id}.{node.attr}'."
                        )

            # __file__ reference check (breaks Agensi standalone /tmp extraction)
            if isinstance(node, ast.Name) and node.id == "__file__":
                call_errors.append(
                    f"{rel}:{node.lineno}: referencing '__file__' is forbidden (scripts run isolated in /tmp)."
                )

        # Pure logic size check
        total_bytes, logic_bytes = _compute_logic_bytes(source, tree)
        result.script_sizes[rel] = (total_bytes, logic_bytes)
        if logic_bytes >= MAX_LOGIC_BYTES:
            size_errors.append(
                f"{rel}: pure Python logic size is {logic_bytes} bytes "
                f"(limit < {MAX_LOGIC_BYTES} bytes; total file is {total_bytes} bytes)."
            )

    result.errors.extend(import_errors)
    result.errors.extend(call_errors)
    result.errors.extend(size_errors)

    result.checks.append(
        (
            "4. Python Stdlib-Only & Forbidden Imports (AST)",
            len(import_errors) == 0,
            f"{len(py_files)} scripts inspected",
        )
    )
    result.checks.append(
        (
            "5. Forbidden Calls, Env & __file__ Isolation (AST)",
            len(call_errors) == 0,
            f"{len(py_files)} scripts isolated",
        )
    )
    size_summary = ", ".join(
        f"{pathlib.Path(k).name}={v[1] / 1024:.1f}KB logic ({v[0] / 1024:.1f}KB total)"
        for k, v in sorted(result.script_sizes.items())
    )
    result.checks.append(
        (
            "6. Pure Logic Size Budget (< 20 KB)",
            len(size_errors) == 0,
            size_summary or "none",
        )
    )


def _run_isolated_script(
    script_src: pathlib.Path, args: list[str]
) -> subprocess.CompletedProcess[str]:
    """Copy a single script alone into a fresh TemporaryDirectory and run it with cwd=tmp_dir."""
    with tempfile.TemporaryDirectory(prefix="agensi_iso_") as tmp_dir_str:
        tmp_dir = pathlib.Path(tmp_dir_str)
        isolated_script = tmp_dir / script_src.name
        shutil.copy2(script_src, isolated_script)
        return subprocess.run(
            [sys.executable, str(isolated_script), *args],
            cwd=str(tmp_dir),
            capture_output=True,
            text=True,
            timeout=30,
        )


def _check_standalone_execution(skill_dir: pathlib.Path, result: AuditResult) -> None:
    before = len(result.errors)
    sample_json = skill_dir / "examples" / "sample-palace.json"
    scripts_dir = skill_dir / "scripts"

    if not sample_json.is_file():
        result.errors.append(f"Missing bundled example blueprint: {sample_json}")
        result.checks.append(("7. Standalone /tmp Execution Smoke Tests", False, "sample-palace.json missing"))
        return

    with tempfile.TemporaryDirectory(prefix="agensi_io_") as io_dir_str:
        io_dir = pathlib.Path(io_dir_str)
        sample_copy = io_dir / "sample-palace.json"
        shutil.copy2(sample_json, sample_copy)

        # 1. validate_palace.py
        val_script = scripts_dir / "validate_palace.py"
        if val_script.is_file():
            proc = _run_isolated_script(val_script, [str(sample_copy)])
            if proc.returncode != 0:
                result.errors.append(
                    f"Standalone validate_palace.py failed (exit {proc.returncode}): {proc.stdout}\n{proc.stderr}"
                )
            elif not proc.stdout.strip():
                result.errors.append("Standalone validate_palace.py produced empty output.")
            elif PRICE_RE.search(proc.stdout):
                result.errors.append("Standalone validate_palace.py output contains a hardcoded dollar price.")

            proc_json = _run_isolated_script(val_script, [str(sample_copy), "--json"])
            if proc_json.returncode != 0:
                result.errors.append(
                    f"Standalone validate_palace.py --json failed (exit {proc_json.returncode})."
                )
            else:
                try:
                    parsed = json.loads(proc_json.stdout)
                    if not parsed.get("valid"):
                        result.errors.append("Standalone validate_palace.py --json reported valid=false.")
                except json.JSONDecodeError as exc:
                    result.errors.append(f"Standalone validate_palace.py --json emitted invalid JSON: {exc}")

        # 2. build_palace.py
        build_script = scripts_dir / "build_palace.py"
        if build_script.is_file():
            out_html = io_dir / "smoke-palace.html"
            proc = _run_isolated_script(build_script, [str(sample_copy), "--out", str(out_html)])
            if proc.returncode != 0:
                result.errors.append(
                    f"Standalone build_palace.py failed (exit {proc.returncode}): {proc.stdout}\n{proc.stderr}"
                )
            elif not out_html.is_file() or out_html.stat().st_size < 1000:
                result.errors.append("Standalone build_palace.py did not produce a non-empty HTML file.")
            else:
                html_text = out_html.read_text(encoding="utf-8")
                if "<html" not in html_text.lower() or "</html>" not in html_text.lower():
                    result.errors.append("Standalone build_palace.py output is missing <html>...</html> tags.")

        # 3. export_anki.py
        export_script = scripts_dir / "export_anki.py"
        if export_script.is_file():
            out_pack = io_dir / "study-pack"
            proc = _run_isolated_script(export_script, [str(sample_copy), "--out-dir", str(out_pack)])
            if proc.returncode != 0:
                result.errors.append(
                    f"Standalone export_anki.py failed (exit {proc.returncode}): {proc.stdout}\n{proc.stderr}"
                )
            else:
                tsv = out_pack / "anki-deck.tsv"
                sched = out_pack / "review-schedule.md"
                if not tsv.is_file() or tsv.stat().st_size == 0:
                    result.errors.append("Standalone export_anki.py did not produce a non-empty anki-deck.tsv.")
                else:
                    first_line = tsv.read_text(encoding="utf-8").splitlines()[0]
                    if first_line != "#separator:tab":
                        result.errors.append("anki-deck.tsv must start with '#separator:tab'.")
                if not sched.is_file() or sched.stat().st_size == 0:
                    result.errors.append("Standalone export_anki.py did not produce a non-empty review-schedule.md.")

    ok = len(result.errors) == before
    result.checks.append(("7. Standalone /tmp Execution Smoke Tests", ok, "validate + build + export verified"))


def audit_skill(skill_dir: pathlib.Path, run_smoke_tests: bool = True) -> tuple[AuditResult, list[pathlib.Path]]:
    result = AuditResult()
    if not skill_dir.is_dir():
        result.errors.append(f"Skill directory does not exist: {skill_dir}")
        return result, []

    _check_frontmatter(skill_dir, result)
    clean_files = _check_directory_hygiene(skill_dir, result)
    _check_no_dollar_prices(skill_dir, clean_files, result)
    _check_scripts_ast_and_size(skill_dir, result)
    if run_smoke_tests:
        _check_standalone_execution(skill_dir, result)

    return result, clean_files


def write_deterministic_zip(
    skill_dir: pathlib.Path,
    files: list[pathlib.Path],
    out_zip: pathlib.Path,
    root_folder: str,
) -> int:
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    sorted_files = sorted(files, key=lambda p: p.relative_to(skill_dir).as_posix())

    with zipfile.ZipFile(out_zip, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for file_path in sorted_files:
            rel_posix = file_path.relative_to(skill_dir).as_posix()
            arcname = f"{root_folder}/{rel_posix}"
            info = zipfile.ZipInfo(filename=arcname, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o755 if file_path.suffix == ".py" else 0o644
            info.external_attr = (0o100000 | mode) << 16
            zf.writestr(info, file_path.read_bytes())

    return len(sorted_files)


def package_skill(
    skill_dir: pathlib.Path,
    out_zip: pathlib.Path,
    run_smoke_tests: bool = True,
) -> tuple[AuditResult, int]:
    result, clean_files = audit_skill(skill_dir, run_smoke_tests=run_smoke_tests)
    if not result.passed:
        result.checks.append(("8. Deterministic ZIP Packaging", False, "skipped due to failed audit checks"))
        return result, 0

    count = write_deterministic_zip(skill_dir, clean_files, out_zip, result.skill_name)
    size_bytes = out_zip.stat().st_size
    result.checks.append(
        (
            "8. Deterministic ZIP Packaging",
            True,
            f"{out_zip} ({count} files, {size_bytes:,} bytes)",
        )
    )
    return result, count


def format_audit_report(result: AuditResult) -> str:
    lines: list[str] = [
        "=== Agensi.io 8-Point Pre-Flight Security Audit & Packager ===",
        "",
    ]
    for label, ok, detail in result.checks:
        badge = "PASS" if ok else "FAIL"
        lines.append(f"  [{badge}] {label} — {detail}")
    lines.append("")

    if result.warnings:
        lines.append(f"Warnings ({len(result.warnings)}):")
        for w in result.warnings:
            lines.append(f"  [WARN]  {w}")
        lines.append("")

    if result.errors:
        lines.append(f"Errors ({len(result.errors)}):")
        for e in result.errors:
            lines.append(f"  [ERROR] {e}")
        lines.append("")

    overall = "PASS — READY FOR AGENSI UPLOAD" if result.passed else "FAIL — PACKAGING BLOCKED"
    lines.append(f"Result: {overall}")
    return "\n".join(lines)


def parse_args(argv: list[str]) -> argparse.Namespace:
    repo_root = pathlib.Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(
        description="Run Agensi 8-point security pre-flight audit and package the skill ZIP."
    )
    parser.add_argument(
        "--skill-dir",
        default=str(repo_root / "skill"),
        help="Path to the skill directory (default: <repo>/skill).",
    )
    parser.add_argument(
        "--out",
        default=str(repo_root / "dist" / "visual-memory-palace.zip"),
        help="Output ZIP path (default: <repo>/dist/visual-memory-palace.zip).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    skill_dir = pathlib.Path(args.skill_dir).resolve()
    out_zip = pathlib.Path(args.out).resolve()

    result, _ = package_skill(skill_dir, out_zip, run_smoke_tests=True)
    print(format_audit_report(result))
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
