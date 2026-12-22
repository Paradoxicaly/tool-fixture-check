# Changelog

## Unreleased

- Reject duplicate JSON object keys in schemas and fixtures so a later value cannot silently replace an earlier one.
- Select a tool by name from saved MCP `tools/list` results with `compare --tool NAME`. Passing a tool list without a selector now reports an input error.
- Use `compare --format json` for a machine-readable regression report.
- Run the FastMCP example in CI to check schemas exported from a live in-process server.

## 0.1.0

- Compare saved tool-call arguments against baseline and candidate Draft 2020-12 schemas.
- Report regressing fixtures, JSON Pointer locations, and validation keywords.
- Provide a runnable missing-currency example, test workflow, and GitHub Actions integration recipe.
