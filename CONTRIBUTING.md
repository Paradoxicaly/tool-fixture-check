# Contributing

Pick a `good first issue` or open an issue with the schema change you want to check. For regression cases, share a minimal before schema, after schema, and synthetic fixture. Explain which calls should be accepted in each version.

## Run checks locally

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests -v
```

Put validator and input cases in `tests/test_compare.py`. Put command behavior and exit-code cases in `tests/test_cli.py`. For documentation and CI examples, include the command you ran and its expected exit status. Keep examples free of credentials and production payloads.

## Open a pull request

Include the example that motivated the change and how you verified it. Small, standalone contributions are welcome, including fixtures that demonstrate existing behavior.
