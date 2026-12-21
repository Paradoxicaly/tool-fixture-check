# tool-fixture-check

Catch AI tool input regressions by comparing saved calls against the current and proposed JSON Schemas.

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

Exit status `0` means no regressions, `1` means the candidate rejected at least one previously valid fixture, and `2` means the inputs could not be checked. Calls that already failed the baseline are counted separately. A clean run covers the fixtures you supply.

Add `--format json` to the compare command for CI integrations. The JSON report includes `total`, `baseline_invalid`, and `regressions`. Each regression has a `fixture_id` and diagnostics with a JSON Pointer `path` and a schema `keyword`. The empty pointer identifies the argument object itself. Input errors still go to stderr, and exit statuses stay the same.

Pass the tool's argument schema as a standalone Draft 2020-12 JSON Schema. Inline references such as `#/$defs/amount` work. Runtime validation reads local files and uses an offline reference registry. It makes no model or tool calls. As in JSON Schema's default annotation behavior, `format` does not enforce validation. Output includes fixture IDs, schema keywords, and JSON Pointer paths, so keep sensitive data out of IDs and property names.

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
