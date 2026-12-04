"""DEC-47 §4 item (m): the cross-check asked for over the sample factories, in the guarded child.

DEC-47 (ratified 2026-12-01; EX-41 landed its default) has the builder-primary path take
LangGraph's drawing only when the caller asks (``cross_check=True``). Item (m) keeps one place in
the suite where gebra's reading of a builder is compared with LangGraph's drawing of its compiled
graph over the repository's samples: ``tests/extraction/test_cross_check_census.py`` asks for the
cross-check over a named set of the sample factories and pins, factory by factory, what each
extraction returns. This module is the half that runs in the compiled path's guarded child
(``tests/extraction/test_compiled.py``'s ``_TRIPWIRE``): :func:`prepare` in the child's prelude —
after the child has compiled its own fixtures, before it takes ``StateGraph.compile`` away and
arms ``Runnable.invoke`` and the sockets — and :func:`run` after the child's own assertions,
under the same guards.

The sample factories are every module-level function of ``tests/sample_workflows/`` whose name
begins ``build_`` or ``compile_``, that is defined in that module and that can be called with no
argument (:func:`factories`). The census set is all of them but those the parent's exclusion list
names, each with its reason there. :func:`prepare` calls each factory of the set and, when it
returns an uncompiled builder, compiles it — the fixture's own step, taken before the guard is up
—; of the factories left out it calls only those the parent names as refused at the boundary, which
:func:`run` extracts to check that refusal. The sentinel ledgers are every module-level ``list`` of
the sample modules whose name is upper-case (:func:`ledgers`). What they hold once the builds are
done is reported (``at_build``) before :func:`prepare` empties them, and what they hold when the
census begins — after the child's own arms — is reported (``leftover``) before :func:`run` empties
them. Each measured step then reports what the ledgers held when it began (``stray`` — nothing,
unless something recorded after the previous step ended), reports what it added to each as a set of
records, and empties them again.

For each factory of the set :func:`run` makes one ``gebra.extract(workflow, cross_check=True)``,
counted by wrappers over three functions of ``gebra.extraction.compiled`` — the builder-primary
extraction ``_extract_builder_primary``, the gate ``_drawing_hazard`` and the drawing ``_draw`` —
each of which counts, then calls the function it replaced with the same arguments and returns what
that returned, reading none of the arguments; the gate's wrapper also keeps the opening words of
the reason the gate returned. The first two are the functions EX-42's check
(``tests/drawing_gate.py``) counts, and the ``drawing_gate_tripwire`` marker cannot count a child,
so the child counts them itself and asserts that every extraction of the set took the
builder-primary path once and entered the gate once inside it. :func:`controls` is the census's
armed control, made with the same measuring step: each ledger seeded, the node-body ledger's
recorder fired, a record seeded between two steps, and a default extraction counted.

Import safety: importing this module imports no sample, builds nothing and compiles nothing.
"""

from __future__ import annotations

import functools
import importlib
import inspect
import json
import types
from collections.abc import Callable, Collection, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from langgraph.graph.state import StateGraph

    from gebra.extraction import ExtractionEnvelope

#: The package whose modules hold the sample factories.
PACKAGE = "tests.sample_workflows"

#: How many words of a reason the report keeps — the same count as ``test_compiled``'s pins.
OPENING_WORDS = 7

#: The record a control seeds into each ledger.
SEEDED = "census control: a record seeded into this ledger"
#: The message of the sentinel the control constructs, and never raises, to fire the recorder.
FIRED = "census control: a SentinelExecutedError constructed, never raised"

_SAMPLES = Path(__file__).resolve().parent / "sample_workflows"
_REQUIRED = (
    inspect.Parameter.POSITIONAL_ONLY,
    inspect.Parameter.POSITIONAL_OR_KEYWORD,
    inspect.Parameter.KEYWORD_ONLY,
)


def sample_modules() -> dict[str, types.ModuleType]:
    """Every module of the samples package, by its name in it, in name order (imported)."""
    names = sorted(path.stem for path in _SAMPLES.glob("*.py") if path.stem != "__init__")
    return {name: importlib.import_module(f"{PACKAGE}.{name}") for name in names}


def _callable_with_no_argument(function: types.FunctionType) -> bool:
    return all(
        parameter.default is not inspect.Parameter.empty or parameter.kind not in _REQUIRED
        for parameter in inspect.signature(function).parameters.values()
    )


def factories(modules: dict[str, types.ModuleType]) -> dict[str, Callable[[], object]]:
    """Every sample factory, as ``"<module>.<function>"`` in name order: a module-level function
    whose name begins ``build_`` or ``compile_``, defined in its module, callable with no
    argument. A function's type is read, never its instance check."""
    found: dict[str, Callable[[], object]] = {}
    for module_name, module in modules.items():
        for name, value in sorted(vars(module).items()):
            if not name.startswith(("build_", "compile_")):
                continue
            if type(value) is not types.FunctionType or value.__module__ != module.__name__:
                continue
            if _callable_with_no_argument(value):
                found[f"{module_name}.{name}"] = value
    return found


def ledgers(modules: dict[str, types.ModuleType]) -> dict[str, list[object]]:
    """Every sentinel ledger of the samples: a module-level ``list`` whose name is upper-case.

    Each list is taken once, under the first ``"<module>.<NAME>"`` that binds it in name order —
    the travel-booking family binds one ledger under three modules' names.
    """
    found: dict[str, list[object]] = {}
    seen: set[int] = set()
    for module_name, module in modules.items():
        for name, value in sorted(vars(module).items()):
            if type(value) is list and name.isupper() and id(value) not in seen:
                seen.add(id(value))
                found[f"{module_name}.{name}"] = value
    return found


def _empty(books: dict[str, list[object]]) -> None:
    for book in books.values():
        del book[:]


def _record(item: object) -> str | list[str]:
    """A ledger record as JSON: a string, or a tuple of strings as a list. Any other record is
    shown by its type's name alone, so that no method of the record's own runs."""
    if type(item) is str:
        return item
    if type(item) is tuple and all(type(part) is str for part in item):
        return list(item)
    return f"<a record of type {type(item).__qualname__}>"


def _held(books: dict[str, list[object]]) -> dict[str, list[Any]]:
    """For each ledger holding a record, its records as a sorted set."""
    return {
        label: [json.loads(text) for text in sorted({json.dumps(_record(item)) for item in book})]
        for label, book in books.items()
        if book
    }


def _opening(reason: str) -> str:
    return " ".join(str.split(reason)[:OPENING_WORDS])


def _attempt(call: Callable[[], object]) -> tuple[object, BaseException | None]:
    try:
        return call(), None
    except BaseException as error:
        if isinstance(error, (KeyboardInterrupt, SystemExit)):
            raise
        return None, error


def _text(error: BaseException) -> str:
    return f"{type(error).__name__}: {str(error)[:200]}"


# ── the census set, built before the guard is up ────────────────────────────────────────────


@dataclass
class Prepared:
    """What :func:`prepare` left for :func:`run`: the factories found, the ledgers found, each
    factory of the set's built (and, where it was a builder, compiled) workflow, the same for each
    factory named as refused at the boundary, any of them that could not be built or compiled,
    with why, and what the ledgers held once the builds were done."""

    factories: list[str]
    ledgers: dict[str, list[object]]
    census: dict[str, object]
    refused: dict[str, object]
    not_built: dict[str, str]
    at_build: dict[str, list[Any]]


def _build(factory: Callable[[], object]) -> tuple[object, str | None]:
    """Call ``factory`` and, when it returns an uncompiled ``StateGraph``, compile that."""
    from langgraph.graph.state import StateGraph

    built, error = _attempt(factory)
    if error is None and issubclass(type(built), StateGraph):
        built, error = _attempt(cast("StateGraph[Any]", built).compile)
    return built, None if error is None else _text(error)


def prepare(excluded: Collection[str], refused: Collection[str] = ()) -> Prepared:
    """Build and compile every factory of the census set (the prelude's step); empty the ledgers.

    A factory named in ``excluded`` is not called, but for those also named in ``refused`` —
    builders the builder reading refuses at the boundary —, which are built and compiled so that
    :func:`run` can check that refusal. A factory of either whose build or compile raises is
    reported in ``not_built`` and left out of the run, which the parent asserts never happens.
    What the ledgers hold once the builds are done is reported in ``at_build`` before they are
    emptied.
    """
    modules = sample_modules()
    found = factories(modules)
    census: dict[str, object] = {}
    kept: dict[str, object] = {}
    not_built: dict[str, str] = {}
    for name, factory in found.items():
        if name in excluded and name not in refused:
            continue
        built, error = _build(factory)
        if error is not None:
            not_built[name] = error
        elif name in excluded:
            kept[name] = built
        else:
            census[name] = built
    books = ledgers(modules)
    held = _held(books)
    _empty(books)
    return Prepared(
        factories=list(found),
        ledgers=books,
        census=census,
        refused=kept,
        not_built=not_built,
        at_build=held,
    )


# ── one measured step ───────────────────────────────────────────────────────────────────────


@dataclass
class Counts:
    """What the three wrapped functions saw during one measured step."""

    builder_primary: int = 0
    running: int = 0
    gate_inside: int = 0
    gate_outside: int = 0
    gate_reasons: list[str | None] = field(default_factory=list)
    drawings: int = 0


@contextmanager
def counted() -> Iterator[Counts]:
    """Count the builder-primary extraction, the gate (inside one, or outside) and the drawing.

    Each wrapper counts, then calls the function it replaced with the same arguments and returns
    what that returned, reading none of the arguments; the gate's wrapper keeps the opening words
    of the reason the gate returned (``None`` where it admitted the drawing).
    """
    from gebra.extraction import compiled

    counts = Counts()
    real_builder_primary = compiled._extract_builder_primary
    real_gate = compiled._drawing_hazard
    real_draw = compiled._draw

    def builder_primary(*args: Any, **kwargs: Any) -> Any:
        counts.builder_primary += 1
        counts.running += 1
        try:
            return real_builder_primary(*args, **kwargs)
        finally:
            counts.running -= 1

    def gate(*args: Any, **kwargs: Any) -> Any:
        if counts.running:
            counts.gate_inside += 1
        else:
            counts.gate_outside += 1
        reason = real_gate(*args, **kwargs)
        counts.gate_reasons.append(None if reason is None else _opening(reason))
        return reason

    def draw(*args: Any, **kwargs: Any) -> Any:
        counts.drawings += 1
        return real_draw(*args, **kwargs)

    setattr(compiled, "_extract_builder_primary", builder_primary)  # noqa: B010
    setattr(compiled, "_drawing_hazard", gate)  # noqa: B010
    setattr(compiled, "_draw", draw)  # noqa: B010
    try:
        yield counts
    finally:
        setattr(compiled, "_extract_builder_primary", real_builder_primary)  # noqa: B010
        setattr(compiled, "_drawing_hazard", real_gate)  # noqa: B010
        setattr(compiled, "_draw", real_draw)  # noqa: B010


def _envelope(value: object) -> dict[str, Any]:
    """The cross-check record and the divergence warnings' delta keys of an extraction's
    envelope; nothing when the step returned no envelope."""
    from gebra.extraction import ExtractionEnvelope, ExtractionWarningCode

    if not issubclass(type(value), ExtractionEnvelope):
        return {"record": None, "divergences": []}
    envelope = cast("ExtractionEnvelope", value)
    surfaces = envelope.extracted_from.compiled
    check = None if surfaces is None else surfaces.cross_check
    record = (
        None
        if check is None
        else {
            "requested": check.requested,
            "performed": check.performed,
            "declined": None if check.declined is None else _opening(check.declined),
        }
    )
    divergences = [
        sorted(warning.detail.get("delta", {}))
        for warning in envelope.warnings
        if warning.code is ExtractionWarningCode.BUILDER_COMPILED_DIVERGENCE
    ]
    return {"record": record, "divergences": divergences}


def _refusal(error: BaseException | None) -> str | None:
    """The reason of an ``ExtractionError`` the step raised, by its value; ``None`` otherwise."""
    from gebra.extraction import ExtractionError

    if error is None or not issubclass(type(error), ExtractionError):
        return None
    return str(cast("ExtractionError", error).reason.value)


def measure(books: dict[str, list[object]], step: Callable[[], object]) -> dict[str, Any]:
    """Run ``step`` counted, every ledger emptied when it starts and when it ends.

    Reports what the ledgers held before the step began (``stray`` — nothing, unless something
    recorded after the previous step ended), then the counts — ``path`` is the builder-primary
    extractions made and the gate's entries inside one and outside one —, the gate's reasons, the
    drawings, the step's error and, for an ``ExtractionError``, its reason, the record and
    divergences of the envelope it returned, and, for each ledger the step added to, the records
    it added as a sorted set.
    """
    stray = _held(books)
    _empty(books)
    with counted() as counts:
        value, error = _attempt(step)
    added = _held(books)
    _empty(books)
    return {
        "stray": stray,
        "path": [counts.builder_primary, counts.gate_inside, counts.gate_outside],
        "gate": counts.gate_reasons,
        "drawings": counts.drawings,
        "error": None if error is None else _text(error),
        "refused": _refusal(error),
        **_envelope(value),
        "ledgers": added,
    }


# ── the census and its control ──────────────────────────────────────────────────────────────


def controls(prepared: Prepared) -> dict[str, Any]:
    """The census's armed control, made with the same measuring step and under the same guard.

    Each ledger is seeded with one record, and the node-body ledger's recorder is fired by
    constructing a ``SentinelExecutedError`` that is never raised — nothing runs a node or
    invokes a graph — so a ledger the measuring step did not see is seen not to be seen. A record
    seeded between two measured steps is reported by the second as ``stray``. The gate count's
    control: the first factory of the set, extracted by default, is counted taking the
    builder-primary path and entering no gate.
    """
    import gebra
    from tests.sample_workflows import sentinel_graph

    books = prepared.ledgers
    seeded = {
        label: measure(books, functools.partial(book.append, SEEDED))["ledgers"]
        for label, book in books.items()
    }
    fired = measure(books, functools.partial(sentinel_graph.SentinelExecutedError, FIRED))
    first_ledger = next(iter(books))
    books[first_ledger].append(SEEDED)
    between = measure(books, tuple)
    first = next(iter(prepared.census))
    default = measure(books, functools.partial(gebra.extract, prepared.census[first]))
    return {
        "seeded": seeded,
        "fired": fired["ledgers"],
        "between": {"stray": between["stray"], "ledgers": between["ledgers"]},
        "default": {"factory": first, **default},
    }


def run(prepared: Prepared) -> dict[str, Any]:
    """The cross-check asked for over every factory of the set, the refused factories' check,
    then the control; the parent pins the report. Every extraction of the set must take the
    builder-primary path once and enter the gate once inside it, which the child asserts here
    (EX-42's check, in the child)."""
    import gebra

    books = prepared.ledgers
    leftover = _held(books)
    _empty(books)
    extractions = {
        name: measure(books, functools.partial(gebra.extract, workflow, cross_check=True))
        for name, workflow in prepared.census.items()
    }
    off_the_gate = {
        name: found["path"] for name, found in extractions.items() if found["path"] != [1, 1, 0]
    }
    assert off_the_gate == {}, (
        f"census extractions that did not enter the gate once: {off_the_gate}"
    )
    refusals = {
        name: measure(books, functools.partial(gebra.extract, workflow, cross_check=True))
        for name, workflow in prepared.refused.items()
    }
    return {
        "factories": prepared.factories,
        "ledgers": list(books),
        "not_built": prepared.not_built,
        "at_build": prepared.at_build,
        "leftover": leftover,
        "extractions": extractions,
        "refusals": refusals,
        "controls": controls(prepared),
    }
