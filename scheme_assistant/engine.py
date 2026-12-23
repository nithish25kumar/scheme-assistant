"""Three-valued rule engine: a condition is met, not met, or unknown.

No model takes part in a verdict. A scheme is "not eligible" as soon as one condition fails,
"eligible" when every condition is met, and "needs more info" otherwise.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .profile import Profile


@dataclass(frozen=True)
class Source:
    file: str
    phrase: str  # must appear in the saved document; tests/test_rules.py checks this


@dataclass(frozen=True)
class Condition:
    text: str
    facts: tuple[str, ...]
    test: Callable[..., bool | None]
    source: Source
    # A rare exclusion that is not asked up front. If unknown it does not block an
    # "eligible" verdict, but it is listed under "confirm before applying".
    confirm_only: bool = False


@dataclass(frozen=True)
class AnyOf:
    """At least one route must be met. Each route is a tuple of conditions."""
    text: str
    routes: tuple[tuple[Condition, ...], ...]


Rule = Condition | AnyOf


def evaluate(cond: Condition, p: Profile) -> bool | None:
    values = [getattr(p, f) for f in cond.facts]
    if len(values) == 1 and values[0] is None:
        return None
    return cond.test(*values)


def _all(results: list[bool | None]) -> bool | None:
    if False in results:
        return False
    return None if None in results else True


def check(rules: tuple[Rule, ...], p: Profile) -> dict:
    met: list[Condition] = []
    failed: list[dict] = []
    unknown: list[Condition] = []
    confirm: list[Condition] = []

    def sort(cond: Condition, r: bool | None) -> None:
        if r is True:
            met.append(cond)
        elif r is False:
            failed.append({"rule": cond.text, "sources": [cond.source]})
        else:
            (confirm if cond.confirm_only else unknown).append(cond)

    for rule in rules:
        if isinstance(rule, Condition):
            sort(rule, evaluate(rule, p))
            continue
        routes = [[(c, evaluate(c, p)) for c in route] for route in rule.routes]
        verdicts = [_all([r for _, r in route]) for route in routes]
        if True in verdicts:
            met.extend(c for c, _ in routes[verdicts.index(True)])
        elif None in verdicts:
            # Ask for the open route that needs the fewest answers.
            open_routes = [r for r, v in zip(routes, verdicts) if v is None]
            best = min(open_routes, key=lambda r: sum(x is None for _, x in r))
            for c, r in best:
                sort(c, r)
        else:
            sources = [next(c.source for c, r in route if r is False) for route in routes]
            failed.append({"rule": rule.text, "sources": sources})

    missing: list[str] = []
    for c in unknown:
        missing += [f for f in c.facts if getattr(p, f) is None and f not in missing]
    verdict = "not eligible" if failed else "needs more info" if unknown else "eligible"
    return {
        "verdict": verdict,
        "met": met,
        "failed": failed,
        "unknown": unknown,
        "missing_facts": [] if failed else missing,
        "confirm_before_applying": [] if failed else confirm,
    }
