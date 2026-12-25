# tool-fixture-check

Catch AI tool input regressions by comparing saved calls against the current and proposed JSON Schemas.

**Want to contribute?** [Browse unassigned first issues](https://github.com/Paradoxicaly/tool-fixture-check/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20label%3A%22good%20first%20issue%22) or [run the tests locally](CONTRIBUTING.md#run-checks-locally). A small Python test with synthetic JSON is a good place to start. You can run the suite offline without an AI account or API key.

## Fixtures

Create one UTF-8 JSON Lines file per tool. Each nonblank line is an object with a unique, nonempty string `id` and an `arguments` object. Use synthetic examples with IDs suitable for CI logs.

```jsonl
{"id":"quote-default-currency","arguments":{"amount":25}}
{"id":"quote-explicit-currency","arguments":{"amount":25,"currency":"EUR"}}
```

## Run the example

Use Python 3.10 or newer. From a checkout, install the CLI with `python -m pip install .`, then run:

```sh
tool-fixture-check compare \
  --before examples/before.json \
  --after examples/after.json \
  --fixtures examples/calls.jsonl
```

```text
REGRESSION "quote-default-currency" at "/currency" (required)
Checked 2 fixture(s). 1 regression(s), 0 baseline-invalid.
```

Exit status `0` means no regressions, `1` means the candidate rejected at least one previously valid fixture, and `2` means the inputs could not be checked. Duplicate object keys in schema or fixture JSON are input errors. Calls that already failed the baseline are counted separately. A clean run covers the fixtures you supply.

Add `--format json` to the compare command for CI integrations. The JSON report includes `total`, `baseline_invalid`, and `regressions`. Each regression has a `fixture_id` and diagnostics with a JSON Pointer `path` and a schema `keyword`. The empty pointer identifies the argument object itself. Input errors still go to stderr, and exit statuses stay the same.

By default, pass a standalone Draft 2020-12 JSON Schema for each version. Inline references such as `#/$defs/amount` work. Runtime validation reads local files and uses an offline reference registry. It makes no model or tool calls. As in JSON Schema's default annotation behavior, `format` does not enforce validation. Output includes fixture IDs, schema keywords, and JSON Pointer paths, so keep sensitive data out of IDs and property names.

## Compare saved MCP tool lists

Save each server's [`tools/list` result](https://modelcontextprotocol.io/specification/latest/server/tools) as JSON. Pass `--tool` to check one tool's `inputSchema` against its saved arguments. Tool order can change between versions.

```sh
tool-fixture-check compare \
  --before examples/mcp/before.json \
  --after examples/mcp/after.json \
  --tool quote \
  --fixtures examples/calls.jsonl
```

The example exits with status `1` because `quote` now requires `currency`. Each file can contain either a result with a `tools` array or a JSON-RPC 2.0 response containing that result. Combine paginated results into a single `{"tools": [...]}` object first. A missing or duplicate tool name, an unfinished page, or a missing `inputSchema` gives status `2`. Names are case-sensitive.

## Check a schema in pull requests

For a repo with a tracked `schemas/quote.json` and `fixtures/quote.jsonl`, add this GitHub Actions workflow. It compares the pull request's schema with the schema at the base commit. Change the paths for your tool.

```yaml
name: Tool schema compatibility
on: pull_request
permissions:
  contents: read
jobs:
  compare:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v6
        with:
          python-version: "3.14"
      - run: python -m pip install 'tool-fixture-check @ git+https://github.com/Paradoxicaly/tool-fixture-check.git@v0.1.0'
      - name: Compare saved calls
        env:
          BASE_SHA: ${{ github.event.pull_request.base.sha }}
        run: |
          git show "${BASE_SHA}:schemas/quote.json" > "${RUNNER_TEMP}/quote-before.json"
          tool-fixture-check compare \
            --before "${RUNNER_TEMP}/quote-before.json" \
            --after schemas/quote.json \
            --fixtures fixtures/quote.jsonl
```

The [FastMCP example](examples/fastmcp/) checks schemas discovered from an actual MCP server in process. See [CONTRIBUTING.md](CONTRIBUTING.md) to add a regression case, a schema export example, or a CI recipe.

## Reading an error at the root

The JSON Pointer `""` identifies the whole arguments object. Text reports
display it as `<root>`. The pointer `"/"` instead identifies a property whose
name is the empty string; it does not mean the whole object.

From the repository root, after installing the CLI, try this example. It leaves
the tracked example files unchanged:

```sh
candidate=$(mktemp)
printf 'false\n' > "$candidate"
tool-fixture-check compare --before examples/before.json --after "$candidate" \
  --fixtures examples/calls.jsonl
# Exits 1: two regressions, each at <root> (false schema).
tool-fixture-check compare --before examples/before.json --after "$candidate" \
  --fixtures examples/calls.jsonl --format json
# Exits 1: both diagnostics have {"path": "", "keyword": "false schema"}.
rm "$candidate"
```

The text summary is `Checked 2 fixture(s). 2 regression(s), 0 baseline-invalid.`
Both output formats describe the same two rejected calls; neither includes
the saved argument values.
