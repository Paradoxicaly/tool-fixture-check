# GitLab merge request check

Copy schema-compatibility.yml into your .gitlab-ci.yml (or include it locally).
Track schemas/quote.json and fixtures/quote.jsonl, and adapt those paths for your
tool. The merge request pipeline compares the proposed checkout with the schema at
CI_MERGE_REQUEST_DIFF_BASE_SHA, the merge request's diff base commit.
GIT_DEPTH=0 ensures that Git history is available. A missing baseline fails the
job, rather than silently checking the proposed schema against itself.

The compare command is the final script command. Exit **1** (a regression) or
**2** (invalid input) fails the job; exit **0** passes. No credentials or live
tool execution are needed. Use an isolated runner for untrusted contributions.

From this repository root, install with python -m pip install . and replay:

```sh
tool-fixture-check compare --before examples/before.json --after examples/after.json --fixtures examples/calls.jsonl
# Exit 1: quote-default-currency is rejected at /currency.
tool-fixture-check compare --before examples/before.json --after examples/before.json --fixtures examples/calls.jsonl
# Exit 0: unchanged schema, no regressions.
```

For a local Git replay in your repository, set BASE_SHA to the merge request's
diff base, run git show "$BASE_SHA:schemas/quote.json" into a temporary file,
and pass it to --before. See the [main CI guide](../../README.md#check-a-schema-in-pull-requests).
