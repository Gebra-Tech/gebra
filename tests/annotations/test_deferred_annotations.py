"""Shallow inference over annotations the interpreter defers — CPython 3.14, PEP 649/749 (EX-33).

ANNOTATION-API-SPEC §4's two annotation patterns — input (a), a projection annotation's declared
keys, and output (b), a ``TypedDict`` return annotation's keys — read annotation objects, and §4
says inference evaluates no code; DEC-51 §3.7 reads INTROSPECTION-SPEC §1 rule 3 as reaching the
evaluation a read of ``__annotations__`` runs on CPython 3.14 and §4 as keeping the inference
read from making it. On 3.14 a function's annotations are evaluated when ``__annotations__`` is
first read, and a ``TypedDict`` class keeps no ``__annotations__`` in its namespace at all, so the
build reads both another way (:func:`gebra.annotations.inference._deferred_annotations`,
:func:`~gebra.annotations.inference._stored_typed_dict_keys`). These tests pin what that read gives
and that it runs nothing:

* every fixture's recording annotation stays silent through inference, on every interpreter, and
  each recorder's control fires it;
* on 3.14 an annotation whose expression records and raises if evaluated is left unread — the
  ledger stays empty and nothing is raised;
* a name, a closure name, a class-body name and a module attribute are read as bindings, and
  the read's lookup rules hold over a scope built by hand on every interpreter;
* on 3.14 every guard of the read — an ``__annotate__`` that is no function, a namespace of
  another type, a module's ``__getattr__``, a planted key, a colliding key in a ``TypedDict``'s
  namespace, a ``str``-subclass file name, a long attribute chain — has a recording fixture and an
  armed control;
* a ``TypedDict``'s keys come out in the order 3.10-3.13 read them off ``__annotations__``.

The parity of the whole §4 fixture table across interpreters is
``tests/annotations/test_inference.py``'s, which runs unchanged on 3.14. Tests marked for one kind of
interpreter say which and why; the 3.14 ones run where the interpreter defers annotations and are
skipped elsewhere, the tested matrix being CPython 3.10-3.13 (VERSION-COMPAT §1).
"""

from __future__ import annotations

import ast
import functools
import importlib.util
import subprocess
import sys
import types
import typing
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Final, Generic, TypedDict, TypeVar

import pytest
import typing_extensions
from typing_extensions import NotRequired

from gebra.annotations import Blocker
from gebra.annotations.inference import (
    StateSchema,
    _AnnotationScope,
    _is_typed_dict,
    _projection_keys,
    infer_node,
    read_node_source,
)
from tests.sample_workflows import sentinel_inference_deferred as sid

if TYPE_CHECKING:
    from collections.abc import Iterator

REPO_ROOT: Final = Path(__file__).resolve().parents[2]

#: Whether this interpreter defers function annotations (PEP 649/749): the function type has an
#: ``__annotate__`` member from CPython 3.14. Measured here, not read off the build's own switch.
DEFERS: Final = "__annotate__" in vars(types.FunctionType)

deferred_only = pytest.mark.skipif(
    not DEFERS,
    reason="the interpreter evaluates annotations at def (CPython 3.10-3.13); nothing is deferred",
)

SCHEMA: Final = StateSchema.of(*sid.FULL_STATE_SCHEMAS)


def citations(inference: Any, slot: str) -> tuple[tuple[str, str], ...]:
    """One slot's inferred keys as ``(key, pattern)`` pairs, in order."""
    return tuple((key.key, key.pattern.value) for key in inference.keys.get(slot, ()))


# ── The recorders ────────────────────────────────────────────────────────────────────────


def test_importing_the_fixtures_ran_what_the_interpreter_runs_at_definition() -> None:
    """The recorders' own control: importing the module ran exactly the annotation expressions
    this interpreter runs then — every one on 3.10-3.13, the class bodies alone on 3.14."""
    expected = sid.LABELS_AT_IMPORT_DEFERRED if DEFERS else sid.LABELS_AT_IMPORT_EAGER
    assert set(sid.evaluated.labels) == set(expected)


@deferred_only
@pytest.mark.parametrize(
    ("read", "labels"),
    [
        ("sid.annotated_by_calls.__annotations__", "['param-call', 'return-call']"),
        ("sid.RecordedReads.__annotations__", "['class-body']"),
        ("sid.RecordedPydantic.__annotate__(1)", "['pydantic-field']"),
    ],
    ids=["function", "typed-dict-class", "pydantic-class"],
)
def test_each_recorder_fires_when_its_annotations_are_read_the_ordinary_way(
    read: str, labels: str
) -> None:
    """The recorders' armed control, each in a fresh interpreter so this one's fixtures stay
    unread: on 3.14 a plain read of the function's ``__annotations__`` runs both its recording
    expressions, a ``TypedDict``'s ``__annotations__`` runs its class body again, and the
    pydantic model's stored ``__annotate__`` runs its field annotation again (its
    ``__annotations__``, which pydantic keeps, does not — measured on CPython 3.14.7)."""
    probe = (
        "from tests.sample_workflows import sentinel_inference_deferred as sid\n"
        "before = list(sid.evaluated.labels)\n"
        f"{read}\n"
        "print(sorted(sid.evaluated.labels[len(before):]))\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", probe], cwd=REPO_ROOT, capture_output=True, text=True, check=True
    )
    assert done.stdout.strip() == labels


@pytest.mark.parametrize(
    "node",
    [sid.annotated_by_calls, sid.annotated_by_a_recorded_class, sid.annotated_by_a_recorded_model],
    ids=["calls", "recorded-class", "recorded-model"],
)
def test_inference_runs_no_annotation_expression(node: Any) -> None:
    """§4: "no code is evaluated". Reading the source and inferring adds no evaluation, on any
    interpreter — on 3.14 the function's own expressions are still unread after it, and the
    class and the model are read for their keys without their bodies running again."""
    before = list(sid.evaluated.labels)

    read_node_source(node)
    infer_node(node, state_schema=SCHEMA)

    assert sid.evaluated.labels == before


# ── What the deferred read gives ─────────────────────────────────────────────────────────


def test_a_call_annotation_is_read_as_evaluated_where_it_was_and_left_unread_where_deferred() -> (
    None
):
    """A call is an expression only evaluation can turn into an object. On 3.10-3.13 the
    interpreter evaluated it at ``def`` and inference reads the result, as it always has; on 3.14
    it is still unevaluated, so inference names it ``deferred-annotation`` and reads the body."""
    inference = infer_node(sid.annotated_by_calls, state_schema=SCHEMA)

    if DEFERS:
        assert citations(inference, "input") == ()
        assert citations(inference, "output") == (("plan", "return-literal"),)
        assert inference.blockers.count(Blocker.DEFERRED_ANNOTATION) == 2
    else:
        assert citations(inference, "input") == (
            ("query", "state-annotation-keys"),
            ("budget", "state-annotation-keys"),
        )
        assert citations(inference, "output") == (("plan", "return-annotation-keys"),)
        assert Blocker.DEFERRED_ANNOTATION not in inference.blockers


@pytest.mark.parametrize(
    ("node", "expected"),
    [
        (
            sid.annotated_by_a_recorded_class,
            (("query", "state-annotation-keys"), ("budget", "state-annotation-keys")),
        ),
        (sid.annotated_by_a_recorded_model, (("query", "state-annotation-keys"),)),
    ],
    ids=["typed-dict", "pydantic"],
)
def test_a_projection_named_by_a_name_gives_its_keys_on_every_interpreter(
    node: Any, expected: tuple[tuple[str, str], ...]
) -> None:
    """A bare name is read as its binding, so input pattern (a) holds on 3.14 as on 3.13."""
    assert citations(infer_node(node, state_schema=SCHEMA), "input") == expected


def test_a_call_return_annotation_is_write_evidence_only_where_it_was_evaluated() -> None:
    """The D-011 default for a node whose only write evidence is a return annotation that is a
    call yielding a ``TypedDict``: 3.10-3.13 evaluated it at ``def`` and read output pattern (b),
    so ``effect: [write]``; 3.14 leaves it unread, so ``pure: true`` — ``effect`` and ``pure`` are
    in hash scope, and this is the default the interpreters give apart (PD-134)."""
    contract = infer_node(sid.writes_only_by_a_call_annotation, state_schema=SCHEMA).contract

    if DEFERS:
        assert (contract.effect, contract.pure) == (None, True)
    else:
        assert (contract.effect, contract.pure) == (("write",), None)


def test_an_ordinary_generic_return_annotation_is_named_per_interpreter() -> None:
    """``-> dict[str, Any]``: ``not-a-projection`` on 3.10-3.13, which read the alias it
    evaluated, and ``deferred-annotation`` on 3.14, which leaves the subscript unread."""
    blockers = infer_node(sid.returns_a_generic_dict, state_schema=SCHEMA).blockers

    expected, other = (
        (Blocker.DEFERRED_ANNOTATION, Blocker.NOT_A_PROJECTION)
        if DEFERS
        else (Blocker.NOT_A_PROJECTION, Blocker.DEFERRED_ANNOTATION)
    )
    assert expected in blockers
    assert other not in blockers


# ── 3.14: annotations that would raise, and the scopes a name is read from ───────────────

_RAISING_MODULE: Final = '''
"""Written to a temporary directory and imported on CPython 3.14 only: on 3.10-3.13 its first
`def` would raise at import, which is the point."""

import functools
from typing import TypedDict

import ex33_deferred_projections as projections


class AnnotationRan(RuntimeError):
    """Raised by an annotation expression that runs, once it has recorded that it ran."""


class _Ledger:
    def __init__(self):
        self.labels = []


ran = _Ledger()


def explode(*_):
    ran.labels.append("explode")
    raise AnnotationRan("an annotation expression was evaluated")


class Reads(TypedDict):
    query: str


def calls_that_raise(state: explode(Reads)) -> explode(dict):
    raise AnnotationRan("a node body ran")


def names_nothing_defines(state: NotDefinedAnywhere) -> AlsoNotDefined:
    raise AnnotationRan("a node body ran")


def names_nothing_defines_twin(state: NotDefinedAnywhere) -> AlsoNotDefined:
    raise AnnotationRan("a node body ran")


def calls_that_raise_twin(state: explode(Reads)) -> dict:
    raise AnnotationRan("a node body ran")


def through_a_module(state: projections.Shared) -> projections.Written:
    raise AnnotationRan("a node body ran")


def a_factory():
    class Local(TypedDict):
        local_key: int

    def closed_over(state: Local) -> dict:
        raise AnnotationRan("a node body ran")

    return closed_over


closed_over = a_factory()


class Holder:
    class Inner(TypedDict):
        inner_key: int

    def method(self, state: Inner) -> dict:
        raise AnnotationRan("a node body ran")


def generic[T](state: T) -> T:
    raise AnnotationRan("a node body ran")


class _Prepared(dict):
    """A class body's namespace of the author's own type, whose every lookup records."""

    def __getitem__(self, key):
        ran.labels.append("_Prepared.__getitem__")
        return dict.__getitem__(self, key)

    def __missing__(self, key):
        ran.labels.append("_Prepared.__missing__")
        raise KeyError(key)

    def get(self, key, default=None):
        ran.labels.append("_Prepared.get")
        return dict.get(self, key, default)

    def items(self):
        ran.labels.append("_Prepared.items")
        return dict.items(self)

    def __contains__(self, key):
        ran.labels.append("_Prepared.__contains__")
        return dict.__contains__(self, key)

    def __iter__(self):
        ran.labels.append("_Prepared.__iter__")
        return dict.__iter__(self)


class _PreparingMeta(type):
    @classmethod
    def __prepare__(mcs, name, bases, **kwargs):
        return _Prepared()


class InPrepared(metaclass=_PreparingMeta):
    def method(self, state: Reads) -> dict:
        raise AnnotationRan("a node body ran")


def keeps_another_annotate(state: Reads) -> dict:
    raise AnnotationRan("a node body ran")


keeps_another_annotate.__annotate__ = calls_that_raise.__annotate__


def _passthrough(function):
    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        return function(*args, **kwargs)

    return wrapper


@_passthrough
def wrapped(state: Reads) -> Reads:
    raise AnnotationRan("a node body ran")
'''

_PROJECTIONS_MODULE: Final = """
from typing import TypedDict


class Shared(TypedDict):
    shared_key: str


class Written(TypedDict):
    written_key: str
"""


@pytest.fixture(scope="module")
def raising(tmp_path_factory: pytest.TempPathFactory) -> Iterator[types.ModuleType]:
    """The 3.14-only module above, imported from a temporary directory and then forgotten."""
    if not DEFERS:  # pragma: no cover - the tests that use it are skipped there
        pytest.skip("annotations are evaluated at def here; the module cannot be imported")
    root = tmp_path_factory.mktemp("ex33-deferred")
    (root / "ex33_deferred_projections.py").write_text(_PROJECTIONS_MODULE, encoding="utf-8")
    (root / "ex33_deferred_raising.py").write_text(_RAISING_MODULE, encoding="utf-8")
    sys.path.insert(0, str(root))
    try:
        spec = importlib.util.spec_from_file_location(
            "ex33_deferred_raising", root / "ex33_deferred_raising.py"
        )
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.path.remove(str(root))
        sys.modules.pop("ex33_deferred_projections", None)


@deferred_only
def test_the_raising_module_records_and_raises_when_read_the_ordinary_way(
    raising: types.ModuleType,
) -> None:
    """The armed control for the tests below, run on functions none of them reads: a plain read
    runs the expression, which records in the module's ledger and raises, and an undefined name
    fails the way an evaluation fails."""
    probe = raising.ran.labels[:]
    try:
        with pytest.raises(raising.AnnotationRan):
            _ = raising.calls_that_raise_twin.__annotations__
        assert raising.ran.labels == [*probe, "explode"]
        with pytest.raises(NameError):
            _ = raising.names_nothing_defines_twin.__annotations__
    finally:
        raising.ran.labels[:] = probe


@deferred_only
@pytest.mark.parametrize(
    ("name", "input_keys", "blockers"),
    [
        ("calls_that_raise", (), ("deferred-annotation",)),
        ("names_nothing_defines", (), ("deferred-annotation",)),
        ("through_a_module", ("shared_key",), ()),
        ("closed_over", ("local_key",), ()),
        ("generic", (), ("not-a-projection",)),
        ("keeps_another_annotate", (), ("deferred-annotation",)),
    ],
)
def test_each_deferred_annotation_is_read_as_a_binding_or_left_unread(
    raising: types.ModuleType, name: str, input_keys: tuple[str, ...], blockers: tuple[str, ...]
) -> None:
    """What the deferred read takes: a name from the scope the annotate function would look it up
    in (globals, a closure cell, a module's own namespace, a type parameter's cell), and nothing
    it would have to evaluate — a call, or a name no scope binds — and no annotate function that
    is not the definition's own. Nothing raises out of inference; that the expressions that would
    raise never run is the module ledger's to show (the next test but three)."""
    inference = infer_node(getattr(raising, name), state_schema=StateSchema.of())

    assert tuple(key.key for key in inference.keys.get("input", ())) == input_keys
    reported = [blocker.value for blocker in inference.blockers]
    assert [blocker for blocker in blockers if blocker not in reported] == []


@deferred_only
def test_a_class_body_name_is_read_from_the_class_namespace(raising: types.ModuleType) -> None:
    """A method's annotations are evaluated against the class body's namespace first — the
    ``__classdict__`` cell — so ``Inner`` is found there, as the interpreter would find it."""
    inference = infer_node(raising.Holder().method, state_schema=StateSchema.of())

    assert citations(inference, "input") == (("inner_key", "state-annotation-keys"),)


@deferred_only
def test_a_class_namespace_cell_holding_no_dict_is_not_read(raising: types.ModuleType) -> None:
    """A method of a class whose metaclass's ``__prepare__`` returns a mapping of its own is read
    like any method: once the class exists the interpreter has put the class's own namespace, an
    exact ``dict``, in the ``__classdict__`` cell (measured on 3.14.7). A cell whose contents were
    replaced by another mapping would answer the interpreter's lookups through its own methods, so
    the read takes nothing from that scope: both annotations are recorded unread."""
    method = raising.InPrepared.__dict__["method"]
    read = infer_node(raising.InPrepared().method, state_schema=StateSchema.of())
    assert citations(read, "input") == (("query", "state-annotation-keys"),)

    cells = dict(zip(method.__annotate__.__code__.co_freevars, method.__annotate__.__closure__))
    holder = cells["__classdict__"]
    original = holder.cell_contents
    planted = raising._Prepared(Reads=raising.Reads)
    holder.cell_contents = planted
    before = raising.ran.labels[:]
    try:
        unread = infer_node(raising.InPrepared().method, state_schema=StateSchema.of())
        assert raising.ran.labels == before  # none of the mapping's own methods was asked
        _ = planted["Reads"]  # the control: asked, it records
        assert raising.ran.labels == [*before, "_Prepared.__getitem__"]
    finally:
        holder.cell_contents = original
        raising.ran.labels[:] = before

    assert citations(unread, "input") == ()
    assert Blocker.DEFERRED_ANNOTATION in unread.blockers


@deferred_only
def test_a_module_attribute_return_annotation_licenses_output_b(raising: types.ModuleType) -> None:
    """``projections.Written`` is read from the module's own namespace, never by attribute access."""
    inference = infer_node(raising.through_a_module, state_schema=StateSchema.of())

    assert ("written_key", "return-annotation-keys") in citations(inference, "output")


@deferred_only
def test_a_wrapper_carrying_the_wrapped_functions_annotate_is_left_unread(
    raising: types.ModuleType,
) -> None:
    """``functools.wraps`` copies ``__annotate__`` onto a wrapper whose own ``def`` declares other
    annotations; the read takes none it cannot tie to the definition it parsed. Extraction hands
    inference the innermost callable (ANNOTATION-API-SPEC §6), which is read in full."""
    unread = infer_node(raising.wrapped, state_schema=StateSchema.of())
    inner = infer_node(raising.wrapped.__wrapped__, state_schema=StateSchema.of())

    assert Blocker.DEFERRED_ANNOTATION in unread.blockers
    assert citations(inner, "input") == (("query", "state-annotation-keys"),)
    assert citations(inner, "output")[0] == ("query", "return-annotation-keys")


@deferred_only
def test_no_expression_of_the_raising_module_ran_during_inference(
    raising: types.ModuleType,
) -> None:
    """Every function of the module inferred, and the ledger its raising expression writes to
    before it raises is still empty — so none ran, rather than ran and was absorbed. The
    undefined names meet no ``NameError`` because nothing evaluates them; that is all their row
    can show."""
    before = raising.ran.labels[:]
    for name in (
        "calls_that_raise",
        "names_nothing_defines",
        "through_a_module",
        "closed_over",
        "generic",
        "keeps_another_annotate",
        "wrapped",
    ):
        infer_node(getattr(raising, name), state_schema=StateSchema.of())
    infer_node(raising.Holder().method, state_schema=StateSchema.of())
    infer_node(raising.InPrepared().method, state_schema=StateSchema.of())

    # The class body of `InPrepared` ran in its recording namespace at import; inference adds
    # nothing, and no raising expression ever ran.
    assert raising.ran.labels == before
    assert "explode" not in raising.ran.labels


# ── A TypedDict's keys, in the order 3.10-3.13 read them ─────────────────────────────────

_T = TypeVar("_T")


class _Base(TypedDict):
    query: str
    budget: int


class _Inherited(_Base):
    plan: str


class _Redeclared(_Base):
    zeta: int
    query: str  # re-declared: keeps the base's position, as `dict.update` does


class _Generic(typing_extensions.TypedDict, Generic[_T]):  # generic: 3.11+ in `typing`
    y: _T
    x: int


class _Optional(TypedDict, total=False):
    later: str
    first: NotRequired[int]


class _Extensions(typing_extensions.TypedDict):
    q: int
    p: str


_Functional = TypedDict("_Functional", {"b": int, "a": str})


@pytest.mark.parametrize(
    ("cls", "keys"),
    [
        (_Base, ("query", "budget")),
        (_Inherited, ("query", "budget", "plan")),
        (_Redeclared, ("query", "budget", "zeta")),
        (_Generic, ("y", "x")),
        (_Optional, ("later", "first")),
        (_Extensions, ("q", "p")),
        (_Functional, ("b", "a")),
    ],
    ids=[
        "plain",
        "inherited",
        "redeclared",
        "generic",
        "optional",
        "typing-extensions",
        "functional",
    ],
)
def test_a_typed_dicts_keys_come_out_in_one_order_on_every_interpreter(
    cls: type, keys: tuple[str, ...]
) -> None:
    """§4's citations and the ``input``/``output`` tuples carry key order. 3.10-3.13 read it off
    ``__annotations__`` — each base's keys, then the class's own; 3.14 reads the same order from
    what ``typing`` (or ``typing_extensions``) kept when it built the class."""
    found, _ = _projection_keys(cls, pydantic=True)

    assert found == keys


@deferred_only
def test_a_typed_dict_whose_annotate_is_not_typings_gives_its_keys_sorted() -> None:
    """Where the class's ``__annotate__`` is not one the read recognises by its code object, the
    order is not read from it: the stored key set is given sorted, and nothing is called."""

    class Replaced(TypedDict):
        zulu: int
        alpha: int

    # A closure holding cells under the names typing's does, in another order: a read that took
    # any function's closure for typing's would give zulu before alpha.
    bases: tuple[type, ...] = ()
    own_checked_annotations = {"zulu": int, "alpha": int}

    def other(requested: int) -> dict[str, Any]:
        _ = (bases, own_checked_annotations)
        raise AssertionError("an annotate function was called")

    Replaced.__annotate__ = other  # type: ignore[attr-defined]

    found, _ = _projection_keys(Replaced, pydantic=True)

    assert found == ("alpha", "zulu")


def test_the_typed_dict_mark_for_a_deferring_interpreter_is_not_read_before_314() -> None:
    """A ``dict`` subclass whose namespace has the 3.14 marks and no ``__annotations__`` is a
    ``TypedDict`` only where the interpreter defers annotations: on 3.10-3.13 the test is the
    one it always was."""
    lookalike = type(
        "Lookalike",
        (dict,),
        {
            "__annotate_func__": functools.partial(dict),
            "__required_keys__": frozenset(),
            "__optional_keys__": frozenset(),
        },
    )

    assert _is_typed_dict(lookalike) is DEFERS


# ── The binding read's rules, on every interpreter ───────────────────────────────────────
#
# `_AnnotationScope` is built from a 3.14 annotate function, which 3.10-3.13 do not have; its
# lookup rules are checked here on a scope built by hand, so they run in every tested cell.


class _Planted(str):
    """A ``str`` subclass key whose own ``__eq__`` and ``__hash__`` record, once armed."""

    armed = False
    calls: Final[list[str]] = []

    def __eq__(self, other: object) -> bool:
        if _Planted.armed:
            _Planted.calls.append("__eq__")
        return str.__eq__(self, other)

    def __hash__(self) -> int:
        if _Planted.armed:
            _Planted.calls.append("__hash__")
        return str.__hash__(self)


def _expression(source: str) -> ast.expr:
    """The annotation expression ``source`` parses to."""
    parsed = ast.parse(source, mode="eval")
    assert isinstance(parsed, ast.Expression)
    return parsed.body


def _scope(**overrides: Any) -> _AnnotationScope:
    fields: dict[str, Any] = {
        "future": False,
        "names": ("Reads", "projections", "Shared", "Missing", "dict", "__dict__"),
        "cells": {},
        "classdict": None,
        "globals": {"Reads": sid.Reads, "projections": _PROJECTIONS},
        "builtins": {"dict": dict},
    }
    fields.update(overrides)
    return _AnnotationScope(**fields)


_PROJECTIONS: Final = types.ModuleType("ex33_projections")
_PROJECTIONS.Shared = sid.Writes  # type: ignore[attr-defined]


def test_the_binding_read_follows_the_annotate_functions_own_lookup_order() -> None:
    """A class body's namespace first, then a closure cell, then the globals, then the builtins —
    the order the compiled annotate function loads a name in; a name its code never loads is not
    looked up at all."""
    cell = types.CellType(sid.State)
    assert _scope().value(_expression("Reads")) is sid.Reads
    assert _scope().value(_expression("dict")) is dict
    assert _scope().value(_expression("projections.Shared")) is sid.Writes
    assert _scope(cells={"Reads": cell}).value(_expression("Reads")) is sid.State
    assert _scope(classdict={"Reads": sid.Writes}).value(_expression("Reads")) is sid.Writes
    assert type(_scope().value(_expression("Unloaded"))).__name__ == "_Deferred"
    assert type(_scope().value(_expression("Missing"))).__name__ == "_Deferred"
    # Bound in the globals but never loaded by the annotate function's code: not looked up.
    assert type(_scope(names=()).value(_expression("Reads"))).__name__ == "_Deferred"


@pytest.mark.parametrize(
    "source",
    ["dict[str, int]", "Reads | None", "make(Reads)", "Reads.__dict__", "f'{Reads}'"],
)
def test_an_expression_only_evaluation_could_read_is_left_unread(source: str) -> None:
    """A subscript, an operator, a call, an attribute of anything but a module, an f-string: each
    is an expression only evaluation turns into an object, so the read records it unread."""
    found = _scope().value(_expression(source))

    assert type(found).__name__ == "_Deferred"
    assert found.string is False  # type: ignore[attr-defined]


def test_literals_are_their_values_and_the_future_import_makes_every_annotation_a_string() -> None:
    """A literal is read as the value the source writes — a string stays the forward reference it
    is — and under ``from __future__ import annotations`` every annotation is a string."""
    assert _scope().value(_expression("'Reads'")) == "Reads"
    assert _scope().value(_expression("None")) is None
    future = _scope(future=True).value(_expression("Reads"))
    assert type(future).__name__ == "_Deferred"
    assert future.string is True  # type: ignore[attr-defined]


def test_a_namespace_is_iterated_and_no_planted_key_or_mapping_answers() -> None:
    """Every namespace is an exact ``dict`` read through ``dict.items`` on exact-``str`` keys: a
    planted ``str``-subclass key equal to the name is not taken and its ``__eq__``/``__hash__`` never
    run; a mapping that is no exact ``dict`` — a class body's ``__prepare__`` mapping, a globals
    subclass with ``__missing__`` — is not read at all."""

    class Answering(dict[str, Any]):
        def __missing__(self, key: str) -> Any:
            raise AssertionError("a mapping's own method was asked")

        def items(self) -> Any:
            raise AssertionError("a mapping's own method was asked")

    planted: dict[str, Any] = {_Planted("Reads"): sid.Writes}
    _Planted.armed = True
    try:
        assert type(_scope(globals=planted, builtins={}).value(_expression("Reads"))).__name__ == (
            "_Deferred"
        )
        answering = Answering(Reads=sid.Writes)  # holds the name, and still is not read
        assert type(
            _scope(globals=answering, builtins={}).value(_expression("Reads"))
        ).__name__ == ("_Deferred")
    finally:
        _Planted.armed = False
    assert _Planted.calls == []
    # The control: the planted key's hooks are live when armed and asked.
    _Planted.armed = True
    try:
        assert planted.get("Reads") is sid.Writes
    finally:
        _Planted.armed = False
    assert "__hash__" in _Planted.calls or "__eq__" in _Planted.calls


# ── 3.14: the deferred read's own guards, each with its armed control ─────────────────────

_LAZY_MODULE: Final = '''
"""A module whose PEP 562 ``__getattr__`` records the names it is asked for."""

from typing import TypedDict


class _Ledger:
    def __init__(self):
        self.labels = []


lazy_ledger = _Ledger()


class Present(TypedDict):
    present_key: str


def __getattr__(name):
    lazy_ledger.labels.append("__getattr__:" + name)
    raise AttributeError(name)
'''

_GUARDS_MODULE: Final = '''
"""Written to a temporary directory and imported on CPython 3.14 only. Every hook here records
in ``armed.labels`` while ``armed.on`` is set — after the module is built."""

import types
from collections.abc import Mapping
from typing import TypedDict

import ex33_lazy_module as lazy

chain_root = types


class _Ledger:
    def __init__(self):
        self.labels = []
        self.on = False


armed = _Ledger()


def note(label):
    if armed.on:
        armed.labels.append(label)


class Reads(TypedDict):
    query: str


class RecordingCallable:
    """An ``__annotate__`` that is no function: every attribute read and the call record."""

    def __getattribute__(self, name):
        note("RecordingCallable." + name)
        return object.__getattribute__(self, name)

    def __call__(self, *args):
        note("RecordingCallable.__call__")
        return {}


def holds_a_callable(state: Reads) -> dict:
    raise RuntimeError("a node body ran")


holds_a_callable.__annotate__ = RecordingCallable()


class RecordingMapping(Mapping):
    """A mapping of the author's own type, no ``dict``, whose every method records."""

    def __getitem__(self, key):
        note("RecordingMapping.__getitem__")
        raise KeyError(key)

    def __iter__(self):
        note("RecordingMapping.__iter__")
        return iter(())

    def __len__(self):
        note("RecordingMapping.__len__")
        return 0


class RecordingGlobals(dict):
    """A globals mapping of the author's own type, whose lookups record."""

    def __getitem__(self, key):
        note("RecordingGlobals.__getitem__")
        return dict.__getitem__(self, key)

    def __missing__(self, key):
        note("RecordingGlobals.__missing__")
        raise KeyError(key)

    def get(self, key, default=None):
        note("RecordingGlobals.get")
        return dict.get(self, key, default)

    def items(self):
        note("RecordingGlobals.items")
        return dict.items(self)

    def __contains__(self, key):
        note("RecordingGlobals.__contains__")
        return dict.__contains__(self, key)


class InClass:
    def method(self, state: Reads) -> dict:
        raise RuntimeError("a node body ran")


def via_lazy(state: lazy.Missing) -> lazy.Present:
    raise RuntimeError("a node body ran")


class Planted(str):
    """A ``str``-subclass key equal to a name, whose comparisons and hash record."""

    def __eq__(self, other):
        note("Planted.__eq__")
        return str.__eq__(self, other)

    def __ne__(self, other):
        note("Planted.__ne__")
        return str.__ne__(self, other)

    def __hash__(self):
        note("Planted.__hash__")
        return str.__hash__(self)


globals()[Planted("Phantom")] = Reads


def names_a_planted_global(state: Phantom) -> dict:
    raise RuntimeError("a node body ran")


class WithPlanted:
    locals()[Planted("Shadow")] = Reads

    def method(self, state: Shadow) -> dict:
        raise RuntimeError("a node body ran")


class Colliding(str):
    """A key that hashes as ``target`` and equals nothing, whose comparisons and hash record."""

    def __new__(cls, target):
        self = str.__new__(cls, "planted:" + target)
        self.target = target
        return self

    def __eq__(self, other):
        note("Colliding.__eq__")
        return False

    def __ne__(self, other):
        note("Colliding.__ne__")
        return True

    def __hash__(self):
        note("Colliding.__hash__")
        return str.__hash__(self.target)


class PlantedBase(TypedDict):
    query: str
    locals()[Colliding("__required_keys__")] = 0
    locals()[Colliding("__optional_keys__")] = 0
    locals()[Colliding("__annotate_func__")] = 0


class PlantedChild(PlantedBase):
    plan: str
    locals()[Colliding("__required_keys__")] = 0
    locals()[Colliding("__annotate_func__")] = 0


def reads_planted(state: PlantedChild) -> PlantedBase:
    raise RuntimeError("a node body ran")


class RecStr(str):
    """A file name of the author's own type, whose comparisons and hash record."""

    def __eq__(self, other):
        note("RecStr.__eq__")
        return str.__eq__(self, other)

    def __ne__(self, other):
        note("RecStr.__ne__")
        return str.__ne__(self, other)

    def __hash__(self):
        note("RecStr.__hash__")
        return str.__hash__(self)


def forged_filename(state: Reads) -> dict:
    raise RuntimeError("a node body ran")


_own = forged_filename.__annotate__
forged_filename.__annotate__ = types.FunctionType(
    _own.__code__.replace(co_filename=RecStr(_own.__code__.co_filename)),
    _own.__globals__,
    closure=_own.__closure__,
)


def long_chain(state: chain_root@CHAIN@) -> dict:
    raise RuntimeError("a node body ran")
'''

_OVER_GLOBALS_SOURCE: Final = """
from typing import TypedDict


class Owned(TypedDict):
    owned_key: int


def over_globals(state: Owned) -> dict:
    raise RuntimeError("a node body ran")
"""


@pytest.fixture(scope="module")
def guards(tmp_path_factory: pytest.TempPathFactory) -> Iterator[types.ModuleType]:
    """The 3.14-only guards module above, imported from a temporary directory."""
    if not DEFERS:  # pragma: no cover - the tests that use it are skipped there
        pytest.skip("annotations are evaluated at def here; the module cannot be imported")
    root = tmp_path_factory.mktemp("ex33-guards")
    (root / "ex33_lazy_module.py").write_text(_LAZY_MODULE, encoding="utf-8")
    (root / "ex33_guards.py").write_text(
        _GUARDS_MODULE.replace("@CHAIN@", ".a" * 1200), encoding="utf-8"
    )
    sys.path.insert(0, str(root))
    try:
        spec = importlib.util.spec_from_file_location("ex33_guards", root / "ex33_guards.py")
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.path.remove(str(root))
        sys.modules.pop("ex33_lazy_module", None)


def _armed(guards: types.ModuleType, node: Any) -> Any:
    """``node`` inferred with every recorder of the guards module armed."""
    guards.armed.labels.clear()
    guards.armed.on = True
    try:
        return infer_node(node, state_schema=StateSchema.of())
    finally:
        guards.armed.on = False


def _fired(guards: types.ModuleType, action: Any) -> list[str]:
    """What the armed recorders note while ``action`` runs — each guard's control."""
    guards.armed.labels.clear()
    guards.armed.on = True
    try:
        action()
    finally:
        guards.armed.on = False
    return list(guards.armed.labels)


@deferred_only
def test_an_annotate_that_is_no_function_is_neither_read_nor_called(
    guards: types.ModuleType,
) -> None:
    """An ``__annotate__`` the author assigned that is no exact function: nothing of it is read
    — not its ``__code__``, not its closure — and it is not called; both annotations are unread."""
    inference = _armed(guards, guards.holds_a_callable)

    assert guards.armed.labels == []
    assert Blocker.DEFERRED_ANNOTATION in inference.blockers
    assigned = vars(types.FunctionType)["__annotate__"].__get__(guards.holds_a_callable)
    fired = _fired(guards, lambda: (getattr(assigned, "__code__", None), assigned(1)))
    assert "RecordingCallable.__code__" in fired
    assert "RecordingCallable.__call__" in fired


@deferred_only
def test_a_class_namespace_cell_holding_a_mapping_of_another_type_is_not_read(
    guards: types.ModuleType,
) -> None:
    """A ``__classdict__`` cell whose contents were replaced by a mapping that is no ``dict``:
    none of its methods is asked and the definition's annotations are left unread."""
    method = guards.InClass.__dict__["method"]
    cells = dict(zip(method.__annotate__.__code__.co_freevars, method.__annotate__.__closure__))
    holder = cells["__classdict__"]
    original = holder.cell_contents
    mapping = guards.RecordingMapping()
    holder.cell_contents = mapping
    try:
        inference = _armed(guards, guards.InClass().method)
    finally:
        holder.cell_contents = original

    assert guards.armed.labels == []
    assert citations(inference, "input") == ()
    assert _fired(guards, lambda: mapping.get("Reads")) == ["RecordingMapping.__getitem__"]


@deferred_only
def test_a_module_attribute_is_read_from_the_namespace_and_never_from_getattr(
    guards: types.ModuleType,
) -> None:
    """``lazy.Missing`` names nothing in the module's namespace, and the module's PEP 562
    ``__getattr__`` — which an evaluation would ask — is not asked; ``lazy.Present`` is read."""
    lazy = sys.modules["ex33_lazy_module"]
    lazy.lazy_ledger.labels.clear()

    inference = infer_node(guards.via_lazy, state_schema=StateSchema.of())

    assert lazy.lazy_ledger.labels == []
    assert citations(inference, "input") == ()
    assert ("present_key", "return-annotation-keys") in citations(inference, "output")
    assert getattr(lazy, "Missing", None) is None  # the control: asked, it records
    assert lazy.lazy_ledger.labels == ["__getattr__:Missing"]


@deferred_only
@pytest.mark.parametrize(
    ("node", "namespace", "name"),
    [
        ("names_a_planted_global", "module", "Phantom"),
        ("WithPlanted", "class", "Shadow"),
    ],
    ids=["module-globals", "class-body"],
)
def test_a_planted_key_equal_to_the_name_is_skipped_and_never_compared(
    guards: types.ModuleType, node: str, namespace: str, name: str
) -> None:
    """A ``str``-subclass key equal to the annotation's name, in the module's globals or in the
    class body: the read skips it — it names no binding — and neither its ``__eq__`` nor its
    ``__hash__`` runs; a hash lookup of the name, the control, compares it."""
    target = guards.WithPlanted().method if node == "WithPlanted" else getattr(guards, node)
    inference = _armed(guards, target)

    assert guards.armed.labels == []
    assert Blocker.DEFERRED_ANNOTATION in inference.blockers
    holder = vars(guards) if namespace == "module" else vars(guards.WithPlanted)
    assert "Planted.__eq__" in _fired(guards, lambda: name in holder)


@deferred_only
def test_a_typed_dicts_namespaces_are_iterated_and_never_probed_by_hashing(
    guards: types.ModuleType,
) -> None:
    """A ``TypedDict`` and its ``TypedDict`` base whose namespaces hold keys that hash as
    ``__required_keys__``, ``__optional_keys__`` and ``__annotate_func__``: the keys, their order
    and the base walk are read without one of those keys' ``__eq__`` or ``__hash__`` running; a
    hash probe of the base's namespace, the control, compares one."""
    inference = _armed(guards, guards.reads_planted)

    assert guards.armed.labels == []
    assert citations(inference, "input") == (
        ("query", "state-annotation-keys"),
        ("plan", "state-annotation-keys"),
    )

    def probe() -> None:
        MappingProxyType.get(vars(guards.PlantedBase), "__required_keys__")

    assert "Colliding.__eq__" in _fired(guards, probe)


@deferred_only
def test_an_annotate_whose_code_names_its_file_by_a_str_subclass_is_not_compared(
    guards: types.ModuleType,
) -> None:
    """An ``__annotate__`` built over a code object whose ``co_filename`` is a ``str`` subclass:
    the file names are compared only when both are exact ``str``, so its ``__eq__``/``__ne__``
    never run and the annotations are left unread."""
    inference = _armed(guards, guards.forged_filename)

    assert guards.armed.labels == []
    assert Blocker.DEFERRED_ANNOTATION in inference.blockers
    assert "RecStr.__ne__" in _fired(guards, lambda: guards.RecStr("a") != "b")


@deferred_only
def test_a_globals_mapping_of_another_type_is_not_read(guards: types.ModuleType) -> None:
    """A function whose globals are a ``dict`` subclass (``exec`` over one): the interpreter would
    ask that mapping's own methods, so the read takes no name at all, and none of them runs."""
    path = Path(str(guards.__file__)).parent / "ex33_over_globals.py"
    path.write_text(_OVER_GLOBALS_SOURCE, encoding="utf-8")
    namespace = guards.RecordingGlobals()
    # The written module's own body, run over the recording globals as `exec` runs a module:
    # class and function definitions only, no node and no annotation expression.
    exec(compile(_OVER_GLOBALS_SOURCE, str(path), "exec"), namespace)  # noqa: S102
    function = dict.__getitem__(namespace, "over_globals")

    inference = _armed(guards, function)

    assert guards.armed.labels == []
    assert Blocker.DEFERRED_ANNOTATION in inference.blockers
    assert "RecordingGlobals.__getitem__" in _fired(guards, lambda: namespace["Owned"])


@deferred_only
def test_a_long_module_attribute_chain_is_walked_without_recursion(
    guards: types.ModuleType,
) -> None:
    """A deferred annotation of 1,200 attribute links: walked link by link, it is left unread at
    the first link no module holds — never a ``RecursionError`` out of an extraction."""
    inference = infer_node(guards.long_chain, state_schema=StateSchema.of())

    assert Blocker.DEFERRED_ANNOTATION in inference.blockers


@deferred_only
def test_a_forged_lattice_of_typed_dicts_is_walked_once_per_class(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Thirty ``TypedDict`` classes whose ``__annotate__`` runs ``typing``'s code over forged cells
    naming the class below twice: the base walk visits each class once (its memo), where cells
    like these would otherwise cost a number of visits that doubles per level; the forged merge
    disagrees with the stored key set, so the keys come out sorted from the set. No code of the
    forged functions runs. A counter stops a walk that revisits, rather than letting it hang."""
    from gebra.annotations import inference

    code = inference._TYPED_DICT_ANNOTATE_CODES[0]
    assert set(code.co_freevars) == {
        "bases",
        "msg",
        "own_annotate",
        "own_annotations",
        "own_checked_annotations",
        "tp_dict",
    }
    make: Any = TypedDict
    below: type | None = None
    classes: list[type] = []
    for level in range(30):
        cls = make(f"Level{level}", {f"key{level}": int})
        own = {f"key{level}": int}
        held: dict[str, object] = {
            "bases": (below, below) if below is not None else (),
            "msg": "",
            "own_annotate": None,
            "own_annotations": own,
            "own_checked_annotations": own,
            "tp_dict": cls,
        }
        closure = tuple(types.CellType(held[name]) for name in code.co_freevars)
        cls.__annotate__ = types.FunctionType(code, vars(typing), "__annotate__", None, closure)
        classes.append(cls)
        below = cls
    visits: list[int] = []
    walk = inference._merged_key_order_once

    def counting(cls: type, *, depth: int, memo: dict[int, list[str] | None]) -> Any:
        visits.append(id(cls))
        if len(visits) > 200:
            raise AssertionError("the base walk revisits classes")
        return walk(cls, depth=depth, memo=memo)

    monkeypatch.setattr(inference, "_merged_key_order_once", counting)

    found, _ = _projection_keys(classes[-1], pydantic=True)

    assert len(visits) == len(set(visits)) == 30
    assert found == ("key29",)
