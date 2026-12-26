#!/usr/bin/env python3
"""Daily automated builder for System Design Lab using the Gemini REST API.

Selects the next unchecked milestone from ROADMAP.md (or asks Gemini to append
a new advanced milestone once all existing ones are complete), generates clean
zero-dependency Python code, unittest unit tests, a Mermaid architecture guide,
and updates src/system_design_lab/__main__.py, README.md, ROADMAP.md, and
PROGRESS.md. Verifies all unit tests and the new CLI demo before succeeding.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

IST = timezone(timedelta(hours=5, minutes=30))
DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_FALLBACK_MODELS = (
    "gemini-3.6-flash",
    "gemini-3.8-flash",
    "gemini-2.5-flash-lite",
)
ALLOWED_PREFIXES = ("src/system_design_lab/", "tests/", "docs/")
AUTO_MANAGED_ROOT_DOCS = frozenset({"ROADMAP.md", "README.md", "PROGRESS.md"})
MAX_ATTEMPTS = 3
API_TIMEOUT_SECONDS = 90
MAX_CONTEXT_CHARS = 24000
RETRIES_PER_MODEL = 2
TRANSIENT_HTTP_CODES = frozenset({429, 500, 502, 503, 504})
SKIP_MODEL_HTTP_CODES = frozenset({400, 403, 404})

UNCHECKED_RE = re.compile(r"^- \[ \] \*\*Day (\d+)\*\* — (.+)$", re.MULTILINE)
ANY_DAY_RE = re.compile(r"^- \[[ xX]\] \*\*Day (\d+)\*\* — (.+)$", re.MULTILINE)
PROGRESS_DATE_RE = re.compile(r"^## Day \d+ — (\d{4}-\d{2}-\d{2})\b", re.MULTILINE)
VALID_DEMO_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "day_number": {"type": "INTEGER"},
        "milestone_title": {"type": "STRING"},
        "demo_name": {"type": "STRING"},
        "commit_message": {"type": "STRING"},
        "files": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "path": {"type": "STRING"},
                    "content": {"type": "STRING"},
                },
                "required": ["path", "content"],
            },
        },
        "readme_table_row": {"type": "STRING"},
        "progress_entry": {"type": "STRING"},
    },
    "required": [
        "day_number",
        "milestone_title",
        "demo_name",
        "commit_message",
        "files",
        "readme_table_row",
        "progress_entry",
    ],
}


@dataclass(frozen=True)
class Milestone:
    day: int
    title: str
    is_new: bool = False
    raw_line: str = ""


def today_ist() -> str:
    return datetime.now(IST).strftime("%Y-%m-%d")


def find_next_milestone(roadmap_text: str) -> Milestone:
    """Return the first unchecked milestone, or a placeholder for a new day."""
    match = UNCHECKED_RE.search(roadmap_text)
    if match:
        return Milestone(
            day=int(match.group(1)),
            title=match.group(2).strip(),
            is_new=False,
            raw_line=match.group(0),
        )

    days = [int(m.group(1)) for m in ANY_DAY_RE.finditer(roadmap_text)]
    next_day = max(days, default=0) + 1
    return Milestone(day=next_day, title="", is_new=True)


def already_committed_today(progress_text: str, date_str: str) -> bool:
    return date_str in PROGRESS_DATE_RE.findall(progress_text)


def list_repo_files(repo_root: Path) -> list[str]:
    files: list[str] = []
    for prefix in ("src", "tests", "docs"):
        base = repo_root / prefix
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".pyc"):
                files.append(p.relative_to(repo_root).as_posix())
    return files


def validate_rel_path(rel_path: str) -> str:
    """Validate that a generated path is safe and within allowed directories."""
    norm = rel_path.strip().replace("\\", "/")
    if not norm or norm.startswith("/") or "\x00" in norm:
        raise ValueError(f"Invalid path: {rel_path!r}")
    parts = norm.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"Unsafe path segment in: {rel_path!r}")
    if not any(norm.startswith(prefix) for prefix in ALLOWED_PREFIXES):
        raise ValueError(
            f"Path {norm!r} is outside allowed directories {ALLOWED_PREFIXES}"
        )
    if norm.endswith(".pyc") or "__pycache__" in parts:
        raise ValueError(f"Refusing to write cache file: {norm!r}")
    return norm


def validate_payload(payload: dict[str, Any], milestone: Milestone, date_str: str) -> dict[str, Any]:
    """Validate structure, safety, and Python syntax of Gemini's response."""
    if not isinstance(payload, dict):
        raise ValueError("Payload must be a JSON object")

    if int(payload.get("day_number", -1)) != milestone.day:
        raise ValueError(
            f"Expected day_number={milestone.day}, got {payload.get('day_number')!r}"
        )

    milestone_title = str(payload.get("milestone_title", "")).strip()
    if not milestone_title:
        raise ValueError("milestone_title must be non-empty")

    demo_name = str(payload.get("demo_name", "")).strip()
    if not VALID_DEMO_RE.match(demo_name):
        raise ValueError(f"Invalid demo_name: {demo_name!r}")

    commit_message = str(payload.get("commit_message", "")).strip().splitlines()[0]
    if not commit_message:
        raise ValueError("commit_message must be non-empty")

    raw_files = payload.get("files")
    if not isinstance(raw_files, list) or not raw_files:
        raise ValueError("files must be a non-empty list")

    cleaned_files: list[dict[str, str]] = []
    seen_paths: set[str] = set()
    for item in raw_files:
        if not isinstance(item, dict):
            raise ValueError("Each file entry must be an object")
        raw_path = str(item.get("path", "")).strip().replace("\\", "/")
        if raw_path in AUTO_MANAGED_ROOT_DOCS:
            print(f"Note: ignoring auto-managed file {raw_path!r} in model payload.")
            continue
        if raw_path.startswith("docs/PROGRESS_ENTRY_"):
            print(f"Note: ignoring redundant progress entry file {raw_path!r} in model payload.")
            continue
        path = validate_rel_path(raw_path)
        if path in seen_paths:
            raise ValueError(f"Duplicate file path in payload: {path}")
        seen_paths.add(path)
        content = str(item.get("content", ""))
        if not content.strip():
            raise ValueError(f"Empty content for {path}")
        if path.endswith(".py"):
            compile(content, path, "exec")
        if not content.endswith("\n"):
            content += "\n"
        cleaned_files.append({"path": path, "content": content})

    if not cleaned_files:
        raise ValueError("files must contain at least one allowed source/test/doc file")

    if not any(f["path"].startswith("tests/test_") and f["path"].endswith(".py") for f in cleaned_files):
        raise ValueError("Payload must include at least one unit test file under tests/test_*.py")
    if not any(f["path"].startswith("docs/") and f["path"].endswith(".md") for f in cleaned_files):
        raise ValueError("Payload must include a Mermaid architecture guide under docs/*.md")
    if "src/system_design_lab/__main__.py" not in seen_paths:
        raise ValueError("Payload must include updated src/system_design_lab/__main__.py")

    readme_row = str(payload.get("readme_table_row", "")).strip()
    if not (readme_row.startswith("|") and readme_row.endswith("|")):
        raise ValueError(f"readme_table_row must be a Markdown table row, got: {readme_row!r}")

    progress_entry = str(payload.get("progress_entry", "")).strip()
    expected_header = f"## Day {milestone.day:02d} — {date_str}"
    if not progress_entry.startswith(expected_header):
        lines = progress_entry.splitlines()
        if lines and lines[0].startswith("## "):
            lines[0] = expected_header
            progress_entry = "\n".join(lines)
        else:
            progress_entry = f"{expected_header}\n{progress_entry}"

    return {
        "day_number": milestone.day,
        "milestone_title": milestone_title if milestone.is_new else milestone.title,
        "demo_name": demo_name,
        "commit_message": commit_message,
        "files": cleaned_files,
        "readme_table_row": readme_row,
        "progress_entry": progress_entry,
    }


def update_roadmap(roadmap_text: str, milestone: Milestone, resolved_title: str) -> str:
    if not milestone.is_new and milestone.raw_line:
        checked = milestone.raw_line.replace("- [ ] ", "- [x] ", 1)
        return roadmap_text.replace(milestone.raw_line, checked, 1)

    entry = f"- [x] **Day {milestone.day:02d}** — {resolved_title}"
    section_header = "## Phase 6: Advanced Distributed Systems"
    base = roadmap_text.rstrip()
    if section_header in base:
        return f"{base}\n{entry}\n"
    return f"{base}\n\n{section_header}\n{entry}\n"


def update_readme(readme_text: str, row: str) -> str:
    marker = "## Implemented Modules"
    idx = readme_text.find(marker)
    if idx == -1:
        return readme_text.rstrip() + f"\n\n{row}\n"

    lines = readme_text.splitlines()
    in_section = False
    last_table_line = -1
    for i, line in enumerate(lines):
        if line.strip() == marker:
            in_section = True
            continue
        if in_section:
            if line.startswith("## "):
                break
            if line.strip().startswith("|"):
                last_table_line = i

    if last_table_line == -1:
        return readme_text
    lines.insert(last_table_line + 1, row)
    return "\n".join(lines) + "\n"


def update_progress(progress_text: str, entry: str) -> str:
    return progress_text.rstrip() + "\n\n" + entry.strip() + "\n"


def collect_relevant_module_context(repo_root: Path, milestone: Milestone) -> str:
    """Return source snippets for existing packages referenced by the milestone."""
    src_root = repo_root / "src" / "system_design_lab"
    if not src_root.exists():
        return ""

    title_tokens = {
        tok
        for tok in re.split(r"[^a-z0-9]+", milestone.title.lower())
        if len(tok) >= 3
    }

    sections: list[str] = []
    total_chars = 0

    for pkg_dir in sorted(p for p in src_root.iterdir() if p.is_dir() and p.name != "__pycache__"):
        pkg_tokens = {t for t in pkg_dir.name.lower().split("_") if len(t) >= 3}
        is_relevant = bool(title_tokens) and any(
            pt in title_tokens or any(tt.startswith(pt) or pt.startswith(tt) for tt in title_tokens)
            for pt in pkg_tokens
        )
        if not is_relevant:
            continue

        for py_file in sorted(pkg_dir.glob("*.py")):
            rel = py_file.relative_to(repo_root).as_posix()
            text = py_file.read_text(encoding="utf-8").strip()
            block = f"### `{rel}`\n```python\n{text}\n```"
            if total_chars + len(block) > MAX_CONTEXT_CHARS:
                break
            sections.append(block)
            total_chars += len(block)

    return "\n\n".join(sections)


def build_prompt(
    repo_root: Path,
    milestone: Milestone,
    date_str: str,
    previous_error: str | None = None,
) -> str:
    existing_files = list_repo_files(repo_root)
    main_py = (repo_root / "src/system_design_lab/__main__.py").read_text(encoding="utf-8")
    readme_md = (repo_root / "README.md").read_text(encoding="utf-8")
    roadmap_md = (repo_root / "ROADMAP.md").read_text(encoding="utf-8")
    sample_doc = (repo_root / "docs/01-rate-limiter.md").read_text(encoding="utf-8")
    relevant_context = collect_relevant_module_context(repo_root, milestone)

    if milestone.is_new:
        task_line = (
            f"All existing roadmap items are completed! Propose ONE new advanced "
            f"distributed-systems milestone for Day {milestone.day:02d} (e.g., Raft leader election, "
            f"CRDTs, distributed locks, CQRS, Saga pattern, two-phase commit, gossip protocol) "
            f"that does not duplicate any completed item."
        )
    else:
        task_line = (
            f"Implement **Day {milestone.day:02d}** — {milestone.title}."
        )

    parts = [
        "You are an expert software engineer maintaining the `system-design-lab` Python 3 repository.",
        f"Today's date (IST): {date_str}",
        f"Task: {task_line}",
        "",
        "Strict requirements:",
        "1. Zero external dependencies: Python 3.10+ standard library only.",
        "2. All entries in `files` MUST live strictly under `src/system_design_lab/`, `tests/`, or `docs/`.",
        "   DO NOT include `ROADMAP.md`, `README.md`, `PROGRESS.md`, or `docs/PROGRESS_ENTRY_*.md` in `files` — the runner updates those automatically from your JSON fields.",
        "3. Do NOT overwrite or delete existing module files or existing test files. Add NEW module files (and import existing classes exactly as defined below). Only update `src/system_design_lab/__main__.py` to KEEP all existing demos and wire in the new demo.",
        f"4. Add comprehensive deterministic `unittest` tests under `tests/test_<module>.py` (use injectable clocks/seeds, never `time.sleep` flakiness).",
        f"5. Add a concise architecture guide under `docs/{milestone.day:02d}-<slug>.md` with at least one valid Mermaid diagram.",
        "6. Keep all existing demos working in `src/system_design_lab/__main__.py` and register the new kebab-case `demo_name` in `DEMOS`.",
        f"7. Provide `readme_table_row` matching the `Implemented Modules` table columns in README.md (Day | Module | Code | Tests | Guide) with `{milestone.day:02d}`.",
        f"8. Provide `progress_entry` starting with `## Day {milestone.day:02d} — {date_str}` summarizing what was built.",
        f"9. Provide a single-line conventional `commit_message` like `feat(day-{milestone.day:02d}): <short summary>`.",
        "10. Return ONLY valid JSON matching the requested schema.",
        "",
        "Existing repository files:",
        "\n".join(f"- {f}" for f in existing_files),
        "",
        "Current `ROADMAP.md`:",
        roadmap_md.strip(),
        "",
        "Current `README.md`:",
        readme_md.strip(),
        "",
        "Current `src/system_design_lab/__main__.py` (preserve all existing imports & DEMOS entries!):",
        "```python",
        main_py.strip(),
        "```",
    ]

    if relevant_context:
        parts.extend([
            "",
            "Relevant existing module source code (reuse these exact class names/signatures; do NOT rewrite these files):",
            relevant_context,
        ])

    parts.extend([
        "",
        "Style reference (`docs/01-rate-limiter.md`):",
        sample_doc.strip(),
    ])

    if previous_error:
        parts.extend([
            "",
            "Previous attempt failed validation/tests with the following error. Fix it completely:",
            "```",
            previous_error[-4000:],
            "```",
        ])

    return "\n".join(parts)


def parse_model_chain(primary: str, fallbacks_raw: str) -> list[str]:
    chain: list[str] = []
    for raw in [primary, *fallbacks_raw.split(",")]:
        name = raw.strip()
        if name and name not in chain:
            chain.append(name)
    return chain


def _call_single_model(api_key: str, model: str, prompt: str) -> dict[str, Any]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
            "responseSchema": RESPONSE_SCHEMA,
        },
    }
    data = json.dumps(body).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }

    last_err: Exception | None = None
    for retry in range(RETRIES_PER_MODEL):
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=API_TIMEOUT_SECONDS) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            candidates = raw.get("candidates") or []
            if not candidates:
                raise RuntimeError(f"Gemini ({model}) returned no candidates: {raw!r}")
            parts = candidates[0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in parts).strip()
            if not text:
                raise RuntimeError(f"Gemini ({model}) returned empty text content")
            return json.loads(text)
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            last_err = RuntimeError(f"Gemini ({model}) HTTP {exc.code}: {err_body[:1000]}")
            if exc.code in SKIP_MODEL_HTTP_CODES:
                raise last_err from exc
            if exc.code in TRANSIENT_HTTP_CODES and retry < RETRIES_PER_MODEL - 1:
                delay = 5 * (3 ** retry)
                print(f"Model {model} returned HTTP {exc.code}; retrying in {delay}s...", file=sys.stderr)
                time.sleep(delay)
                continue
            raise last_err from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_err = RuntimeError(f"Gemini ({model}) error: {exc}")
            if retry < RETRIES_PER_MODEL - 1:
                delay = 5 * (3 ** retry)
                print(f"Model {model} error ({exc}); retrying in {delay}s...", file=sys.stderr)
                time.sleep(delay)
                continue
            raise last_err from exc
    assert last_err is not None
    raise last_err


def call_gemini(api_key: str, models: list[str], prompt: str) -> tuple[dict[str, Any], str]:
    errors: list[str] = []
    for model in models:
        try:
            payload = _call_single_model(api_key, model, prompt)
            return payload, model
        except Exception as exc:
            msg = str(exc)
            errors.append(msg)
            print(f"Model {model} failed: {msg}", file=sys.stderr)
    raise RuntimeError("All candidate models failed:\n" + "\n".join(errors))


def run_verification(repo_root: Path, demo_name: str) -> tuple[bool, str]:
    env = os.environ.copy()
    src_path = str(repo_root / "src")
    env["PYTHONPATH"] = f"{src_path}{os.pathsep}{env['PYTHONPATH']}" if env.get("PYTHONPATH") else src_path

    test_proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if test_proc.returncode != 0:
        return False, f"Unit tests failed:\n{test_proc.stdout}\n{test_proc.stderr}"

    demo_proc = subprocess.run(
        [sys.executable, "-m", "system_design_lab", demo_name],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if demo_proc.returncode != 0:
        return False, f"CLI demo `{demo_name}` failed:\n{demo_proc.stdout}\n{demo_proc.stderr}"

    return True, test_proc.stderr + test_proc.stdout


def apply_files(repo_root: Path, files: list[dict[str, str]]) -> dict[Path, bytes | None]:
    backups: dict[Path, bytes | None] = {}
    for entry in files:
        target = (repo_root / entry["path"]).resolve()
        if not target.is_relative_to(repo_root.resolve()):
            raise ValueError(f"Resolved path escapes repository: {target}")
        if target not in backups:
            backups[target] = target.read_bytes() if target.exists() else None
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(entry["content"], encoding="utf-8")
    return backups


def restore_files(backups: dict[Path, bytes | None]) -> None:
    for path, content in backups.items():
        if content is None:
            if path.exists():
                path.unlink()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)


def write_github_outputs(commit_message: str, milestone: str, demo_name: str, built: bool) -> None:
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if not gh_out:
        return
    with open(gh_out, "a", encoding="utf-8") as fh:
        fh.write(f"built={'true' if built else 'false'}\n")
        fh.write(f"commit_message={commit_message}\n")
        fh.write(f"milestone={milestone}\n")
        fh.write(f"demo_name={demo_name}\n")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--model", default=os.environ.get("GEMINI_MODEL", DEFAULT_MODEL))
    parser.add_argument(
        "--fallback-models",
        default=os.environ.get("GEMINI_FALLBACK_MODELS", ",".join(DEFAULT_FALLBACK_MODELS)),
        help="Comma-separated fallback models tried if the primary model fails or errors.",
    )
    parser.add_argument("--date", default=today_ist(), help="Override build date (YYYY-MM-DD, IST).")
    parser.add_argument("--force", action="store_true", help="Run even if PROGRESS.md already has today's date.")
    parser.add_argument("--dry-run", action="store_true", help="Validate and verify, then roll back all file changes.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = args.repo_root.resolve()

    progress_path = repo_root / "PROGRESS.md"
    roadmap_path = repo_root / "ROADMAP.md"
    readme_path = repo_root / "README.md"

    progress_text = progress_path.read_text(encoding="utf-8")
    roadmap_text = roadmap_path.read_text(encoding="utf-8")
    readme_text = readme_path.read_text(encoding="utf-8")

    if not args.force and already_committed_today(progress_text, args.date):
        print(f"Skipping: PROGRESS.md already contains an entry for {args.date}.")
        write_github_outputs("", "", "", built=False)
        return 0

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable is not set.", file=sys.stderr)
        return 1

    model_chain = parse_model_chain(args.model, args.fallback_models)
    milestone = find_next_milestone(roadmap_text)
    target_label = f"Day {milestone.day:02d}" + (f" — {milestone.title}" if milestone.title else " (new advanced milestone)")
    print(f"Building {target_label} for {args.date} using model chain: {', '.join(model_chain)}...")

    last_error: str | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        # On retries after a validation/test failure, rotate the preferred model
        # so a stronger fallback can recover from repeated code-generation mistakes.
        offset = (attempt - 1) % len(model_chain)
        attempt_models = model_chain[offset:] + model_chain[:offset]
        print(f"Attempt {attempt}/{MAX_ATTEMPTS} (starting with {attempt_models[0]})...")
        backups: dict[Path, bytes | None] = {}
        try:
            prompt = build_prompt(repo_root, milestone, args.date, previous_error=last_error)
            raw_payload, used_model = call_gemini(api_key, attempt_models, prompt)
            print(f"Received payload from {used_model}.")
            validated = validate_payload(raw_payload, milestone, args.date)

            backups = apply_files(repo_root, validated["files"])
            ok, output = run_verification(repo_root, validated["demo_name"])
            if not ok:
                last_error = output
                print(f"Verification failed on attempt {attempt}:\n{output[-1500:]}", file=sys.stderr)
                restore_files(backups)
                continue

            if args.dry_run:
                print(f"Dry run succeeded for Day {validated['day_number']:02d}: {validated['milestone_title']} (model: {used_model})")
                restore_files(backups)
                write_github_outputs(validated["commit_message"], validated["milestone_title"], validated["demo_name"], built=False)
                return 0

            roadmap_path.write_text(
                update_roadmap(roadmap_text, milestone, validated["milestone_title"]),
                encoding="utf-8",
            )
            readme_path.write_text(
                update_readme(readme_text, validated["readme_table_row"]),
                encoding="utf-8",
            )
            progress_path.write_text(
                update_progress(progress_text, validated["progress_entry"]),
                encoding="utf-8",
            )

            print(f"Success: {validated['commit_message']} (demo: {validated['demo_name']}, model: {used_model})")
            write_github_outputs(
                validated["commit_message"],
                f"Day {validated['day_number']:02d} — {validated['milestone_title']}",
                validated["demo_name"],
                built=True,
            )
            return 0
        except Exception as exc:
            last_error = str(exc)
            print(f"Attempt {attempt} error: {last_error}", file=sys.stderr)
            if backups:
                restore_files(backups)

    print(f"All {MAX_ATTEMPTS} attempts failed. Repository left clean.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
