# tool-fixture-check

Catch AI tool input regressions by comparing saved calls against the current and proposed JSON Schemas.

## Fixtures

Create one UTF-8 JSON Lines file per tool. Each nonblank line is an object with a unique, nonempty string `id` and an `arguments` object. Use synthetic examples with IDs suitable for CI logs.

```jsonl
{"id":"quote-default-currency","arguments":{"amount":25}}
{"id":"quote-explicit-currency","arguments":{"amount":25,"currency":"EUR"}}
```
