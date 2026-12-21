import subprocess
import sys
import unittest
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class CliTests(unittest.TestCase):
    def run_compare(self, after):
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "tool_fixture_check",
                "compare",
                "--before",
                str(EXAMPLES / "before.json"),
                "--after",
                str(EXAMPLES / after),
                "--fixtures",
                str(EXAMPLES / "calls.jsonl"),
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
