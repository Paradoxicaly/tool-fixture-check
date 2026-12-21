"""Compare validation outcomes for the same set of historical calls."""
from dataclasses import dataclass

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError
from referencing.exceptions import Unresolvable

from .inputs import Fixture, InputError


@dataclass(frozen=True)
class Regression:
    fixture_id: str
    errors: list[ValidationError]


@dataclass(frozen=True)
class Comparison:
    total: int
    baseline_invalid: int
    regressions: list[Regression]


def compare(
    before: Draft202012Validator,
    after: Draft202012Validator,
    fixtures: list[Fixture],
) -> Comparison:
    regressions = []
    baseline_invalid = 0
    for fixture in fixtures:
        baseline_valid = _baseline_valid(before, fixture)
        candidate_errors = list(_candidate_errors(after, fixture))
        if not baseline_valid:
            baseline_invalid += 1
        elif candidate_errors:
            regressions.append(Regression(fixture.id, candidate_errors))
    return Comparison(len(fixtures), baseline_invalid, regressions)


def _baseline_valid(validator: Draft202012Validator, fixture: Fixture) -> bool:
    try:
        return validator.is_valid(fixture.arguments)
    except (Unresolvable, RecursionError) as exc:
        raise InputError("baseline schema: could not resolve or evaluate a reference") from exc


def _candidate_errors(validator: Draft202012Validator, fixture: Fixture):
    try:
        yield from validator.iter_errors(fixture.arguments)
    except (Unresolvable, RecursionError) as exc:
        raise InputError("candidate schema: could not resolve or evaluate a reference") from exc
