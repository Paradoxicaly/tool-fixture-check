"""Load local JSON schemas and tool-call fixtures."""
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
from referencing import Registry


class InputError(Exception):
    """An input file cannot be used for a comparison."""


@dataclass(frozen=True)
class Fixture:
    id: str
    arguments: dict[str, Any]


def _reject_constant(value: str) -> Any:
    raise ValueError("non-finite JSON number")


def _parse_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("JSON number exceeds the supported range")
    return number


class _DuplicateKey(ValueError):
    """A JSON object repeated one of its keys."""


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateKey
        result[key] = value
    return result


def _parse_json(text: str, location: str) -> Any:
    try:
        return json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
            parse_float=_parse_float,
        )
    except json.JSONDecodeError as exc:
        raise InputError(f"{location}: invalid JSON at column {exc.colno} ({exc.msg})") from exc
    except _DuplicateKey as exc:
        raise InputError(f"{location}: duplicate JSON object key") from exc
    except (ValueError, RecursionError) as exc:
        raise InputError(f"{location}: unsupported JSON number or nesting") from exc


def load_fixtures(path: Path) -> list[Fixture]:
    fixtures = []
    seen = set()
    try:
        with path.open(encoding="utf-8") as source:
            for line_number, line in enumerate(source, start=1):
                if not line.strip():
                    continue
                location = f"{path}:{line_number}"
                item = _parse_json(line, location)
                if not isinstance(item, dict):
                    raise InputError(f"{location}: expected a fixture object")
                fixture_id = item.get("id")
                arguments = item.get("arguments")
                if not isinstance(fixture_id, str) or not fixture_id.strip():
                    raise InputError(f"{location}: expected a nonempty string id")
                if not isinstance(arguments, dict):
                    raise InputError(f"{location}: expected an arguments object")
                if fixture_id in seen:
                    raise InputError(f"{location}: duplicate fixture id")
                seen.add(fixture_id)
                fixtures.append(Fixture(fixture_id, arguments))
    except (OSError, UnicodeError) as exc:
        raise InputError(f"{path}: could not read UTF-8 fixtures") from exc
    if not fixtures:
        raise InputError(f"{path}: expected at least one fixture")
    return fixtures


def _mcp_input_schema(document: Any, tool: str, path: Path) -> dict[str, Any]:
    if not tool.strip():
        raise InputError("--tool requires a nonempty name")
    if isinstance(document, dict) and document.get("jsonrpc") == "2.0":
        if "error" in document:
            raise InputError(f"{path}: expected a successful MCP tools/list response")
        document = document.get("result")
    if not isinstance(document, dict) or not isinstance(document.get("tools"), list):
        raise InputError(f"{path}: expected an MCP tools/list result")
    if document.get("nextCursor") is not None:
        raise InputError(f"{path}: combine all pages of the paginated tools/list result first")

    matches = [
        entry
        for entry in document["tools"]
        if isinstance(entry, dict) and entry.get("name") == tool
    ]
    if not matches:
        raise InputError(f"{path}: selected tool not found")
    if len(matches) > 1:
        raise InputError(f"{path}: duplicate entries for the selected tool")
    schema = matches[0].get("inputSchema")
    if not isinstance(schema, dict):
        raise InputError(f"{path}: expected an inputSchema object for the selected tool")
    return schema


def load_schema(path: Path, *, tool: str | None = None) -> Draft202012Validator:
    try:
        schema = _parse_json(path.read_text(encoding="utf-8"), str(path))
    except (OSError, UnicodeError) as exc:
        raise InputError(f"{path}: could not read UTF-8 schema") from exc

    if tool is not None:
        schema = _mcp_input_schema(schema, tool, path)
    elif (
        isinstance(schema, dict)
        and (isinstance(schema.get("tools"), list) or schema.get("jsonrpc") == "2.0")
        and schema.keys().isdisjoint(Draft202012Validator.VALIDATORS)
    ):
        # An envelope contains no validation keywords, so it would accept every call.
        raise InputError(f"{path}: use --tool NAME to select a schema from MCP tools/list")

    if isinstance(schema, dict):
        dialect = schema.get("$schema", Draft202012Validator.META_SCHEMA["$id"])
        if dialect not in (
            "https://json-schema.org/draft/2020-12/schema",
            "https://json-schema.org/draft/2020-12/schema#",
        ):
            raise InputError(f"{path}: expected a Draft 2020-12 schema")
    try:
        Draft202012Validator.check_schema(schema)
    except (SchemaError, RecursionError) as exc:
        raise InputError(f"{path}: invalid Draft 2020-12 schema") from exc
    return Draft202012Validator(schema, registry=Registry())
