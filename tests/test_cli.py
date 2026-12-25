import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class CliTests(unittest.TestCase):
    def test_baseline_invalid_call_can_become_valid(self):
        with tempfile.TemporaryDirectory() as directory:
            candidate = Path(directory) / "candidate.json"
            fixtures = Path(directory) / "calls.jsonl"
            candidate.write_text('{"type":"object"}', encoding="utf-8")
            fixtures.write_text('{"id":"empty","arguments":{}}\n', encoding="utf-8")
            result = self.run_compare(candidate, "--format", "json", fixtures=fixtures)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(json.loads(result.stdout), {
            "total": 1, "baseline_invalid": 1, "regressions": []})

    def run_compare(self, after, *options, before="before.json", fixtures=EXAMPLES / "calls.jsonl"):
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "tool_fixture_check",
                "compare",
                "--before",
                str(EXAMPLES / before),
                "--after",
                str(EXAMPLES / after),
                "--fixtures",
                str(fixtures),
                *options,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_unchanged_schema_passes(self):
        result = self.run_compare("before.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 regression(s)", result.stdout)

    def test_regression_fails_the_check(self):
        result = self.run_compare("after.json")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn('REGRESSION "quote-default-currency" at "/currency"', result.stdout)
        self.assertEqual(result.stderr, "")

    def test_missing_input_has_a_distinct_error_code(self):
        result = self.run_compare("missing.json")
        self.assertEqual(result.returncode, 2)
        self.assertIn("could not read UTF-8 schema", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_duplicate_schema_keyword_is_an_input_error(self):
        with tempfile.TemporaryDirectory() as directory:
            candidate = Path(directory) / "after.json"
            candidate.write_text(
                '{"type":"object","required":["currency"],"required":[]}',
                encoding="utf-8",
            )
            result = self.run_compare(candidate)

        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate JSON object key", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_duplicate_nested_fixture_key_reports_line_without_values(self):
        with tempfile.TemporaryDirectory() as directory:
            fixtures = Path(directory) / "calls.jsonl"
            fixtures.write_text(
                '\n{"id":"quote","arguments":{"amount":25,"amount":"example-value"}}\n',
                encoding="utf-8",
            )
            result = self.run_compare("before.json", "--format", "json", fixtures=fixtures)

        self.assertEqual(result.returncode, 2)
        self.assertIn("calls.jsonl:2: duplicate JSON object key", result.stderr)
        self.assertNotIn("example-value", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_json_report_omits_argument_values(self):
        with tempfile.TemporaryDirectory() as directory:
            fixtures = Path(directory) / "calls.jsonl"
            fixtures.write_text(
                '{"id":"missing-currency","arguments":{"amount":73921}}\n',
                encoding="utf-8",
            )
            result = self.run_compare("after.json", "--format", "json", fixtures=fixtures)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertNotIn("73921", result.stdout)
        self.assertEqual(
            json.loads(result.stdout),
            {
                "total": 1,
                "baseline_invalid": 0,
                "regressions": [
                    {
                        "fixture_id": "missing-currency",
                        "diagnostics": [{"path": "/currency", "keyword": "required"}],
                    }
                ],
            },
        )

    def test_mcp_schemas_are_selected_by_name_after_reordering(self):
        result = self.run_compare(
            "mcp/after.json", "--tool", "quote", "--format", "json", before="mcp/before.json"
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr, "")
        report = json.loads(result.stdout)
        self.assertEqual(report["baseline_invalid"], 0)
        self.assertEqual(
            report["regressions"],
            [
                {
                    "fixture_id": "quote-default-currency",
                    "diagnostics": [{"path": "/currency", "keyword": "required"}],
                }
            ],
        )

    def test_mcp_list_without_tool_does_not_silently_pass(self):
        result = self.run_compare("mcp/after.json", before="mcp/before.json")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("--tool", result.stderr)

    def test_unchanged_mcp_tool_passes(self):
        result = self.run_compare(
            "mcp/after.json", "--tool", "status", before="mcp/before.json"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 regression(s)", result.stdout)
