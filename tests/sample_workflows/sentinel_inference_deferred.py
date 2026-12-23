"""Node fixtures whose annotation expressions record it when they are evaluated (EX-33, WA-07).

ANNOTATION-API-SPEC §4: inference "consumes exactly the node callable's own AST and the graph
state schema … no imports are followed and no code is evaluated". On CPython 3.10-3.13 a
function's annotations are evaluated at ``def`` time and a ``TypedDict``'s or a pydantic model's
when the class is created, so importing this module records every label once and nothing
inference does can add one. On CPython 3.14 (PEP 649/749) a *function's* annotations are evaluated
only when something first reads them, so here a read that evaluated them would show in
:data:`evaluated` — which is what the tests read. Class bodies are still evaluated at class
creation on 3.14 (``typing`` and pydantic read them then), so the class fixtures record at import
on every interpreter and catch a read that evaluates them *again*.

Deliberately **no** ``from __future__ import annotations``: that would make every annotation here a
string and nothing would record. The annotation expressions are calls, which no type checker
accepts as a type, hence the ``valid-type`` ignores.

Nothing here imports langgraph, opens a socket, or executes a node: every body raises if called,
and :func:`record` is the only code an annotation runs.
"""

from typing import Any, TypedDict

from pydantic import BaseModel


class DeferredSentinelError(RuntimeError):
    """Raised by any node here that gets called."""


class _Ledger:
    """Which annotation expressions ran, in order — an object rather than a module-level list."""

    def __init__(self) -> None:
        self.labels: list[str] = []


#: Every evaluation of an annotation expression in this module, by label.
evaluated = _Ledger()


def record(label: str, value: Any) -> Any:
    """An annotation expression's whole effect: note that it ran, and stand for ``value``."""
    evaluated.labels.append(label)
    return value


def _arm(label: str) -> Any:
    """Refuse to run — the first thing every node body here reaches."""
    raise DeferredSentinelError(f"{label!r} was invoked — inference reads source, never runs it")


class Reads(TypedDict):
    """A projection: what a node reads."""

    query: str
    budget: int


class Writes(TypedDict):
    """A projection: what a node writes."""

    plan: str


class State(TypedDict):
    """The graph's full state schema, for the §4 exclusion."""

    query: str
    budget: int
    plan: str


class RecordedReads(TypedDict):
    """A projection whose own class body records when it is evaluated (at class creation)."""

    query: record("class-body", str)  # type: ignore[valid-type]
    budget: int


class RecordedPydantic(BaseModel):
    """A pydantic projection whose field annotation records when it is evaluated."""

    query: record("pydantic-field", str)  # type: ignore[valid-type]


def annotated_by_calls(state: record("param-call", Reads)) -> record("return-call", Writes):  # type: ignore[valid-type]
    """Both annotations are calls: on 3.10-3.13 evaluated at ``def`` (to ``Reads``/``Writes``), on
    3.14 left for a reader that evaluates — which inference is not."""
    _arm("annotated_by_calls")
    return {"plan": _arm("plan")}


def annotated_by_a_recorded_class(state: RecordedReads) -> dict[str, Any]:
    """A name whose class's own annotations record: the class is read for its keys, not run."""
    _arm("annotated_by_a_recorded_class")
    return {"plan": _arm("plan")}


def annotated_by_a_recorded_model(state: RecordedPydantic) -> dict[str, Any]:
    """A pydantic projection whose field annotation records: ``model_fields`` is read, not run."""
    _arm("annotated_by_a_recorded_model")
    return {"plan": _arm("plan")}


def _writes_projection() -> Any:
    """A call an annotation makes: on 3.10-3.13 it runs at ``def``, giving :class:`Writes`."""
    return Writes


def writes_only_by_a_call_annotation(state: Any) -> _writes_projection():  # type: ignore[valid-type]
    """Its only write evidence is a return annotation that is a call yielding a ``TypedDict``:
    ``effect: [write]`` on 3.10-3.13, which evaluated it, and ``pure: true`` on 3.14, which leaves
    it unread."""
    _arm("writes_only_by_a_call_annotation")
    return _arm("helper")


def returns_a_generic_dict(state) -> dict[str, Any]:  # type: ignore[no-untyped-def]
    """The ordinary return annotation: not a projection on 3.10-3.13, unread on 3.14."""
    _arm("returns_a_generic_dict")
    return {"plan": _arm("plan")}


#: The graph's own schema, for the §4 exclusion.
FULL_STATE_SCHEMAS: tuple[type, ...] = (State,)

#: The labels importing this module records on CPython 3.10-3.13 (every annotation runs at ``def``
#: or class creation) and on 3.14 (only the class bodies run at creation).
LABELS_AT_IMPORT_EAGER: tuple[str, ...] = (
    "class-body",
    "pydantic-field",
    "param-call",
    "return-call",
)
LABELS_AT_IMPORT_DEFERRED: tuple[str, ...] = ("class-body", "pydantic-field")
