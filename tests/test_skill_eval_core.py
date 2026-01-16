import unittest
from pathlib import Path

from tools.skill_eval_core import extract, report, suite


class TestExtractFencedCodeblock(unittest.TestCase):
    def test_accepts_single_puml_block_only(self) -> None:
        spec = suite.OutputSpec()
        text = """```puml
@startuml
title Hello
Alice -> Bob : hi
@enduml
```"""
        out = extract.extract(text, spec)
        self.assertIn("@startuml", out)
        self.assertIn("@enduml", out)
        self.assertTrue(out.endswith("\n"))

    def test_rejects_extra_text_outside_block(self) -> None:
        spec = suite.OutputSpec()
        text = """note
```puml
@startuml
Alice -> Bob : hi
@enduml
```"""
        with self.assertRaises(ValueError):
            extract.extract(text, spec)

    def test_accepts_unlabeled_block_when_allowed(self) -> None:
        spec = suite.OutputSpec(allow_unlabeled=True, require_contains=("@startuml", "@enduml"))
        text = """```
@startuml
Alice -> Bob : hi
@enduml
```"""
        out = extract.extract(text, spec)
        self.assertIn("@startuml", out)

    def test_rejects_multiple_blocks(self) -> None:
        spec = suite.OutputSpec()
        text = """```puml
@startuml
Alice -> Bob : hi
@enduml
```
```puml
@startuml
Bob -> Alice : yo
@enduml
```"""
        with self.assertRaises(ValueError):
            extract.extract(text, spec)

    def test_rejects_missing_required_markers(self) -> None:
        spec = suite.OutputSpec(require_contains=("@startuml", "@enduml"))
        text = """```puml
@startuml
Alice -> Bob : hi
```"""
        with self.assertRaises(ValueError):
            extract.extract(text, spec)


class TestParseSuite(unittest.TestCase):
    def test_parses_skill_and_output_and_or_groups(self) -> None:
        suite_path = Path("/tmp/suite.yaml")
        data = {
            "suite": "x",
            "version": 1,
            "skill": "plantuml",
            "output": {
                "type": "fenced_codeblock",
                "lang": "puml",
                "accept_langs": ["puml", "plantuml"],
                "allow_unlabeled": True,
                "block_only": True,
                "require_contains": ["@startuml", "@enduml"],
            },
            "cases": [
                {
                    "id": "case-1",
                    "diagram_type": "sequence",
                    "prompt": "do it",
                    "must_contain": ["@startuml", ["a", "b"]],
                    "forbid_contain": ["http://"],
                    "validators": ["plantuml_validate"],
                }
            ],
        }
        parsed = suite.parse_suite(data, suite_path=suite_path)
        self.assertEqual(parsed.suite, "x")
        self.assertEqual(parsed.version, 1)
        self.assertEqual(parsed.skill, "plantuml")
        self.assertEqual(parsed.output.lang, "puml")
        self.assertEqual(parsed.cases[0].must_contain, (("@startuml",), ("a", "b")))


class TestRenderReport(unittest.TestCase):
    def test_report_mentions_case_and_artifacts(self) -> None:
        report_obj = {
            "meta": {
                "suite": {"name": "plantuml-core", "version": 1, "path": "eval/suites/plantuml/core.yaml"},
                "run_id": "2026-01-15T000000Z",
                "git_commit": "unknown",
                "model": "default",
                "sandbox": "read-only",
                "repo_root": "/repo",
                "codex_timeout_sec": 180,
            },
            "summary": {"total": 1, "passes": 1, "failures": 0},
            "results": [
                {
                    "id": "seq-basic",
                    "diagram_type": "sequence",
                    "result": "PASS",
                    "notes": "",
                    "artifacts": {"output": "x/seq-basic.puml", "plantuml_render_png": "x/seq-basic.png"},
                    "validators": [{"name": "plantuml_render_png", "artifact": "x/seq-basic.png", "sec": 1.23}],
                    "timings": {"codex_sec": 2.34, "codex_timeout_sec": 180},
                    "metrics": {"lines": 10, "png_width": 100, "png_height": 200},
                }
            ],
        }
        md = report.render_report_md(report_obj)
        self.assertIn("## How to view", md)
        self.assertIn("### seq-basic (sequence) — PASS", md)
        self.assertIn("x/seq-basic.puml", md)


if __name__ == "__main__":
    unittest.main()

