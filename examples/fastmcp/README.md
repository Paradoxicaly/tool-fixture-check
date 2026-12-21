# Check a FastMCP tool schema

This example uses FastMCP tool discovery to export the published `quote` input schema from two in-process servers. The first accepts calls with an omitted currency. The second makes currency required. The exporter discovers metadata without invoking either tool or starting a network listener.

From the repository root, run the example with Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).

```sh
schemas=$(mktemp -d)
uv run --no-project --with fastmcp==4.2.10 \
  python examples/fastmcp/export_schemas.py "$schemas"
uv run --no-project --with . tool-fixture-check compare \
  --before "$schemas/before.json" \
  --after "$schemas/after.json" \
  --fixtures examples/calls.jsonl
```

The second command exits with status `1` and prints one regression at `/currency`. The explicit-currency fixture still passes. To check the baseline, supply `before.json` for both schemas. That run exits with status `0`.

For your own server, export the baseline schema from a released revision, then export the candidate from the proposed revision. Store synthetic calls in a JSONL file per tool. Use the two exports and your fixture file as inputs to the [CI recipe](../../README.md#check-a-schema-in-pull-requests).

Tool Fixture Check compares the advertised schemas. Keep server-side execution tests for behavior that the schemas do not describe.
