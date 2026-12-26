import json
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from tool_fixture_check.compare import compare
from tool_fixture_check.inputs import Fixture, InputError, load_fixtures, load_schema
from tool_fixture_check.report import format_report


class ComparisonTests(unittest.TestCase):
    def test_only_mailed_orders_require_an_address(self):
        candidate = {
            "type": "object",
            "if": {"required": ["delivery"], "properties": {"delivery": {"const": "mail"}}},
            "then": {"required": ["address"]},
        }
        result = compare(
            Draft202012Validator({"type": "object"}),
            Draft202012Validator(candidate),
            [Fixture("mail", {"delivery": "mail"}),
             Fixture("pickup", {"delivery": "pickup"}), Fixture("unspecified", {})],
        )
        self.assertEqual(result.total, 3)
        self.assertEqual(result.baseline_invalid, 0)
        self.assertEqual([item.fixture_id for item in result.regressions], ["mail"])
        self.assertEqual(format_report(result).splitlines()[0],
                         'REGRESSION "mail" at "/address" (required)')

    def test_json_diagnostics_ignore_schema_property_order(self):
        from tool_fixture_check.report import format_json_report

        reports = []
        properties = {"z": {"minimum": 1}, "a": {"type": "string"}}
        for order in (properties, dict(reversed(list(properties.items())))):
            result = compare(Draft202012Validator(True),
                             Draft202012Validator({"properties": order}),
                             [Fixture("ordered", {"z": 0, "a": 1})])
            reports.append(json.loads(format_json_report(result)))
        self.assertEqual(reports[0], reports[1])
        self.assertEqual(reports[0]["regressions"], [{"fixture_id": "ordered", "diagnostics": [
            {"path": "/a", "keyword": "type"}, {"path": "/z", "keyword": "minimum"}]}])

    def test_existing_invalid_calls_are_counted_separately(self):
        result = compare(
            Draft202012Validator({"required": ["amount"]}),
            Draft202012Validator({"required": ["amount", "currency"]}),
            [
                Fixture("already-invalid", {}),
                Fixture("changed", {"amount": 5}),
                Fixture("unchanged", {"amount": 5, "currency": "USD"}),
            ],
        )
        self.assertEqual(result.total, 3)
        self.assertEqual(result.baseline_invalid, 1)
        self.assertEqual([item.fixture_id for item in result.regressions], ["changed"])
        self.assertIn('at "/currency" (required)', format_report(result))

    def test_requiring_nullable_field_only_breaks_omitted_values(self):
        before = {"type": "object", "properties": {"note": {"type": ["string", "null"]}}}
        after = {**before, "required": ["note"]}
        result = compare(
            Draft202012Validator(before),
            Draft202012Validator(after),
            [
                Fixture("omitted", {}),
                Fixture("explicit-null", {"note": None}),
                Fixture("present", {"note": "hello"}),
            ],
        )
        self.assertEqual(result.total, 3)
        self.assertEqual(result.baseline_invalid, 0)
        self.assertEqual([item.fixture_id for item in result.regressions], ["omitted"])
        self.assertIn('at "/note" (required)', format_report(result))

    def test_narrowed_enum_flags_only_removed_value(self):
        result = compare(
            Draft202012Validator({"properties": {"currency": {"enum": ["USD", "EUR"]}}}),
            Draft202012Validator({"properties": {"currency": {"enum": ["USD"]}}}),
            [
                Fixture("usd", {"currency": "USD"}),
                Fixture("eur", {"currency": "EUR"}),
            ],
        )
        self.assertEqual(result.baseline_invalid, 0)
        self.assertEqual([item.fixture_id for item in result.regressions], ["eur"])
        self.assertIn('at "/currency" (enum)', format_report(result))

    def test_nested_item_regression_reports_only_rejected_item(self):
        def order_schema(quantity):
            item = {"properties": {"quantity": quantity}}
            return {"properties": {"order": {"properties": {"items": {"items": item}}}}}

        arguments = {"order": {"items": [{"quantity": 2}, {"quantity": 0}]}}
        result = compare(
            Draft202012Validator(order_schema({"type": "integer", "minimum": 0})),
            Draft202012Validator(order_schema({"type": "integer", "minimum": 1})),
            [Fixture("order", arguments)],
        )
        self.assertEqual(result.baseline_invalid, 0)
        self.assertEqual(
            format_report(result).splitlines()[:-1],
            ['REGRESSION "order" at "/order/items/1/quantity" (minimum)'],
        )

    def test_report_escapes_json_pointer_and_omits_argument_values(self):
        candidate = {
            "properties": {"a/b~c": {"items": {"enum": ["USD"]}}},
        }
        result = compare(
            Draft202012Validator(True),
            Draft202012Validator(candidate),
            [Fixture("nested", {"a/b~c": ["private-value"]})],
        )
        report = format_report(result)
        self.assertIn('at "/a~1b~0c/0" (enum)', report)
        self.assertNotIn("private-value", report)

    def test_required_fields_are_reported_once_each(self):
        result = compare(
            Draft202012Validator(True),
            Draft202012Validator({"required": ["a", "b"]}),
            [Fixture("empty", {})],
        )
        self.assertEqual(format_report(result).count("(required)"), 2)

    def test_false_schema_is_supported(self):
        result = compare(
            Draft202012Validator(True),
            Draft202012Validator(False),
            [Fixture("always-invalid", {})],
        )
        self.assertIn("at <root> (false schema)", format_report(result))


class InputTests(unittest.TestCase):
    def test_blank_lines_keep_physical_error_line_numbers(self):
        first = '{"id":"first","arguments":{}}'
        self.path.write_text(first + '\n\n   \n{\n', encoding="utf-8")
        with self.assertRaises(InputError) as caught:
            load_fixtures(self.path)
        self.assertIn(str(self.path) + ":4:", str(caught.exception))
        self.assertIn("invalid JSON", str(caught.exception))
        self.path.write_text(first + '\n\n   \n{"id":"second","arguments":{}}\n',
                             encoding="utf-8")
        self.assertEqual([item.id for item in load_fixtures(self.path)], ["first", "second"])

    def test_schema_dialect_declarations(self):
        for dialect in (None, "https://json-schema.org/draft/2020-12/schema",
                        "https://json-schema.org/draft/2020-12/schema#"):
            with self.subTest(dialect=dialect):
                schema = {"type": "object"}
                if dialect is not None:
                    schema["$schema"] = dialect
                self.path.write_text(json.dumps(schema), encoding="utf-8")
                validator = load_schema(self.path)
                self.assertTrue(validator.is_valid({}))
                self.assertFalse(validator.is_valid([]))
        self.path.write_text(json.dumps({"type": "object", "$schema":
                             "http://json-schema.org/draft-07/schema#"}), encoding="utf-8")
        with self.assertRaisesRegex(InputError, "Draft 2020-12"):
            load_schema(self.path)

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "input"

    def test_fixture_errors_include_line_numbers(self):
        bad_fixtures = (
            ("{", "invalid JSON"),
            ('{"id":"quote","arguments":{}}', "duplicate fixture id"),
            ('{"id":"other","arguments":[]}', "expected an arguments object"),
            ('{"id":"other","arguments":{"amount":NaN}}', "unsupported JSON"),
            ('{"id":"other","arguments":{"amount":1e999}}', "unsupported JSON"),
        )
        for line, message in bad_fixtures:
            with self.subTest(line=line):
                self.path.write_text(
                    '{"id":"quote","arguments":{}}\n' + line + "\n", encoding="utf-8"
                )
                with self.assertRaisesRegex(InputError, ":2: " + message):
                    load_fixtures(self.path)

    def test_empty_fixture_file_is_rejected(self):
        self.path.write_text("\n", encoding="utf-8")
        with self.assertRaisesRegex(InputError, "expected at least one fixture"):
            load_fixtures(self.path)

    def test_invalid_schema_is_rejected(self):
        self.path.write_text('{"required":true}', encoding="utf-8")
        with self.assertRaisesRegex(InputError, "invalid Draft 2020-12 schema"):
            load_schema(self.path)

    def test_inline_reference_resolves(self):
        self.path.write_text(
            json.dumps(
                {"$defs": {"fields": {"required": ["currency"]}}, "$ref": "#/$defs/fields"}
            ),
            encoding="utf-8",
        )
        loaded = load_schema(self.path)
        self.assertTrue(loaded.is_valid({"currency": "EUR"}))
        self.assertFalse(loaded.is_valid({}))

    def test_unregistered_reference_is_an_input_error(self):
        self.path.write_text('{"$ref":"https://example.invalid/schema.json"}', encoding="utf-8")
        with self.assertRaisesRegex(InputError, "candidate schema:"):
            compare(Draft202012Validator(True), load_schema(self.path), [Fixture("item", {})])

    def test_mcp_json_rpc_result_preserves_local_references(self):
        schema = {
            "type": "object",
            "$defs": {"price": {"type": "integer"}},
            "properties": {"price": {"$ref": "#/$defs/price"}},
        }
        result = {"tools": [{"name": "quote", "inputSchema": schema}]}
        response = {"jsonrpc": "2.0", "id": 1, "result": result}
        self.path.write_text(json.dumps(response), encoding="utf-8")
        loaded = load_schema(self.path, tool="quote")
        self.assertTrue(loaded.is_valid({"price": 12}))
        self.assertFalse(loaded.is_valid({"price": "12"}))

    def test_mcp_requires_one_unambiguous_schema(self):
        entry = {"name": "quote", "inputSchema": {"type": "object"}}
        for document, message in (
            ({"tools": []}, "not found"),
            ({"tools": [entry, entry]}, "duplicate"),
            ({"tools": [entry], "nextCursor": "private-cursor"}, "paginated"),
            ({"tools": [{"name": "quote"}]}, "inputSchema"),
            ({"tools": [{"name": "quote", "inputSchema": None}]}, "inputSchema"),
            ({"tools": [{"name": "quote", "inputSchema": {"required": 1}}]}, "invalid"),
            ({"jsonrpc": "2.0", "id": 2, "error": {"message": "private-detail"}}, "tools/list"),
            ({"type": "object"}, "tools/list"),
        ):
            with self.subTest(document=document):
                self.path.write_text(json.dumps(document), encoding="utf-8")
                with self.assertRaisesRegex(InputError, message) as caught:
                    load_schema(self.path, tool="quote")
                self.assertNotIn("private-", str(caught.exception))

    def test_standalone_schema_can_define_a_tools_property(self):
        schema = {"type": "object", "tools": [], "properties": {"tools": {"type": "array"}}}
        self.path.write_text(json.dumps(schema), encoding="utf-8")
        self.assertFalse(load_schema(self.path).is_valid({"tools": "invalid"}))

    def test_tool_selection_is_exact_and_case_sensitive(self):
        self.path.write_text(
            '{"tools":[{"name":"Quote","inputSchema":{"type":"object"}}]}',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(InputError, "not found"):
            load_schema(self.path, tool="quote")
        with self.assertRaisesRegex(InputError, "nonempty"):
            load_schema(self.path, tool=" ")
