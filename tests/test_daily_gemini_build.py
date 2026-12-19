"""Deterministic unit tests for scripts/daily_gemini_build.py."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parent.parent / "scripts" / "daily_gemini_build.py"
SPEC = importlib.util.spec_from_file_location("daily_gemini_build", SCRIPT_PATH)
assert SPEC and SPEC.loader
runner = importlib.util.module_from_spec(SPEC)
sys.modules["daily_gemini_build"] = runner
SPEC.loader.exec_module(runner)


class DailyGeminiBuildTests(unittest.TestCase):
    def test_find_next_milestone_picks_first_unchecked(self) -> None:
        roadmap = (
            "- [x] **Day 01** — Rate Limiter\n"
            "- [ ] **Day 02** — Fixed Window Counter\n"
            "- [ ] **Day 03** — Consistent Hashing\n"
        )
        m = runner.find_next_milestone(roadmap)
        self.assertFalse(m.is_new)
        self.assertEqual(m.day, 2)
        self.assertEqual(m.title, "Fixed Window Counter")

    def test_find_next_milestone_extends_when_all_checked(self) -> None:
        roadmap = (
            "- [x] **Day 01** — Rate Limiter\n"
            "- [x] **Day 30** — Task Scheduler\n"
        )
        m = runner.find_next_milestone(roadmap)
        self.assertTrue(m.is_new)
        self.assertEqual(m.day, 31)

    def test_already_committed_today(self) -> None:
        progress = "## Day 01 — 2026-12-19\n- Built rate limiter\n"
        self.assertTrue(runner.already_committed_today(progress, "2026-12-19"))
        self.assertFalse(runner.already_committed_today(progress, "2026-12-20"))

    def test_validate_rel_path_blocks_unsafe_paths(self) -> None:
        self.assertEqual(
            runner.validate_rel_path("src/system_design_lab/foo.py"),
            "src/system_design_lab/foo.py",
        )
        for bad in (
            "/etc/passwd",
            "src/system_design_lab/../evil.py",
            ".github/workflows/hack.yml",
            "scripts/daily_gemini_build.py",
            "src/system_design_lab/__pycache__/x.pyc",
        ):
            with self.subTest(path=bad):
                with self.assertRaises(ValueError):
                    runner.validate_rel_path(bad)

    def test_validate_payload_accepts_valid_bundle(self) -> None:
        milestone = runner.Milestone(day=2, title="Fixed Window Counter", is_new=False)
        payload = {
            "day_number": 2,
            "milestone_title": "Fixed Window Counter",
            "demo_name": "fixed-window",
            "commit_message": "feat(day-02): add fixed window counter",
            "files": [
                {"path": "src/system_design_lab/fixed_window.py", "content": "X = 1\n"},
                {"path": "src/system_design_lab/__main__.py", "content": "def main():\n    return 0\n"},
                {"path": "tests/test_fixed_window.py", "content": "import unittest\n"},
                {"path": "docs/02-fixed-window.md", "content": "# 02\n"},
            ],
            "readme_table_row": "| 02 | Fixed Window | `fixed_window.py` | `test_fixed_window.py` | `02-fixed-window.md` |",
            "progress_entry": "## Day 02 — 2026-12-20\n- Added fixed window counter",
        }
        validated = runner.validate_payload(payload, milestone, "2026-12-20")
        self.assertEqual(validated["demo_name"], "fixed-window")
        self.assertEqual(len(validated["files"]), 4)

    def test_validate_payload_rejects_syntax_error(self) -> None:
        milestone = runner.Milestone(day=2, title="Fixed Window Counter", is_new=False)
        payload = {
            "day_number": 2,
            "milestone_title": "Fixed Window Counter",
            "demo_name": "fixed-window",
            "commit_message": "feat(day-02): broken",
            "files": [
                {"path": "src/system_design_lab/fixed_window.py", "content": "def broken(:\n"},
                {"path": "src/system_design_lab/__main__.py", "content": "pass\n"},
                {"path": "tests/test_fixed_window.py", "content": "pass\n"},
                {"path": "docs/02-fixed-window.md", "content": "# 02\n"},
            ],
            "readme_table_row": "| 02 | Fixed Window | a | b | c |",
            "progress_entry": "## Day 02 — 2026-12-20\n- Broken",
        }
        with self.assertRaises(SyntaxError):
            runner.validate_payload(payload, milestone, "2026-12-20")

    def test_update_roadmap_readme_and_progress(self) -> None:
        roadmap = "- [ ] **Day 02** — Fixed Window Counter\n"
        m = runner.find_next_milestone(roadmap)
        updated_roadmap = runner.update_roadmap(roadmap, m, "Fixed Window Counter")
        self.assertIn("- [x] **Day 02** — Fixed Window Counter", updated_roadmap)

        new_m = runner.Milestone(day=31, title="", is_new=True)
        extended = runner.update_roadmap(updated_roadmap, new_m, "Raft Consensus")
        self.assertIn("## Phase 6: Advanced Distributed Systems", extended)
        self.assertIn("- [x] **Day 31** — Raft Consensus", extended)

        readme = (
            "## Implemented Modules\n\n"
            "| Day | Module | Code | Tests | Guide |\n"
            "| --- | --- | --- | --- | --- |\n"
            "| 01 | Rate Limiter | a | b | c |\n\n"
            "## Next Section\n"
        )
        updated_readme = runner.update_readme(readme, "| 02 | Fixed Window | a | b | c |")
        self.assertIn("| 01 | Rate Limiter | a | b | c |\n| 02 | Fixed Window | a | b | c |", updated_readme)

        updated_progress = runner.update_progress("# Log\n", "## Day 02 — 2026-12-20\n- Done")
        self.assertIn("## Day 02 — 2026-12-20\n- Done", updated_progress)

    def test_apply_and_restore_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            existing = root / "src" / "system_design_lab" / "__main__.py"
            existing.parent.mkdir(parents=True)
            existing.write_text("original\n", encoding="utf-8")

            backups = runner.apply_files(
                root,
                [
                    {"path": "src/system_design_lab/__main__.py", "content": "modified\n"},
                    {"path": "src/system_design_lab/new_mod.py", "content": "new\n"},
                ],
            )
            self.assertEqual(existing.read_text(encoding="utf-8"), "modified\n")
            new_file = root / "src" / "system_design_lab" / "new_mod.py"
            self.assertTrue(new_file.exists())

            runner.restore_files(backups)
            self.assertEqual(existing.read_text(encoding="utf-8"), "original\n")
            self.assertFalse(new_file.exists())


if __name__ == "__main__":
    unittest.main()
