"""Format validation failures without including argument values."""
import json
from collections.abc import Iterable

from jsonschema.exceptions import ValidationError

from .compare import Comparison


def _pointer(parts: Iterable[str | int]) -> str:
    return "".join("/" + str(part).replace("~", "~0").replace("/", "~1") for part in parts)


def _diagnostics(error: ValidationError) -> Iterable[tuple[str, str]]:
    path = tuple(error.absolute_path)
    if error.validator == "required":
        for field in error.validator_value:
            if field not in error.instance:
                yield _pointer((*path, field)), "required"
    else:
        yield _pointer(path), str(error.validator or "false schema")


def format_report(comparison: Comparison) -> str:
    lines = []
    for regression in comparison.regressions:
        fixture_id = json.dumps(regression.fixture_id)
        for pointer, keyword in _sorted_diagnostics(regression.errors):
            location = json.dumps(pointer) if pointer else "<root>"
            lines.append(f"REGRESSION {fixture_id} at {location} ({keyword})")
    lines.append(
        f"Checked {comparison.total} fixture(s). "
        f"{len(comparison.regressions)} regression(s), "
        f"{comparison.baseline_invalid} baseline-invalid."
    )
    return "\n".join(lines)


def format_json_report(comparison: Comparison) -> str:
    return json.dumps(
        {
            "total": comparison.total,
            "baseline_invalid": comparison.baseline_invalid,
            "regressions": [
                {
                    "fixture_id": regression.fixture_id,
                    "diagnostics": [
                        {"path": path, "keyword": keyword}
                        for path, keyword in _sorted_diagnostics(regression.errors)
                    ],
                }
                for regression in comparison.regressions
            ],
        }
    )


def _sorted_diagnostics(errors: Iterable[ValidationError]) -> list[tuple[str, str]]:
    return sorted({detail for error in errors for detail in _diagnostics(error)})
