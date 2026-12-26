# Check a Pydantic input schema

Run from the repository root in a disposable environment:

```sh
python -m pip install . 'pydantic>=2,<3'
schemas=$(mktemp -d)
python examples/pydantic/export_schemas.py "$schemas"
tool-fixture-check compare --before "$schemas/before.json" \
  --after "$schemas/after.json" --fixtures examples/calls.jsonl
```

The command exits **1** and prints:

```text
REGRESSION "quote-default-currency" at "/currency" (required)
Checked 2 fixture(s). 1 regression(s), 0 baseline-invalid.
```

The explicit-currency call still passes. To check the unchanged baseline, use
before.json for both schemas: that command exits **0**. Replace the models
with your input models and export each revision separately for a real change.
Keep saved arguments synthetic. This checks advertised schemas; retain execution
tests for Pydantic coercion and custom validators that JSON Schema does not capture.
Pydantic is needed only to run this exporter, not to use Tool Fixture Check.
