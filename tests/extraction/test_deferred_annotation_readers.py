"""Which extraction path, if any, is the first reader of a deferred annotation (EX-33, box 2).

On CPython 3.14 (PEP 649/749) a function's annotation expressions run when something first reads
them, and the interpreter keeps what that read evaluated. INTROSPECTION-SPEC §1 rule 3, as DEC-51
§3.7 amends it, reaches "the evaluation a read of ``__annotations__`` runs where the interpreter
defers annotations"; ANNOTATION-API-SPEC §4 keeps the inference read from making it. Each shape
in :mod:`tests.sample_workflows.deferred_annotation_shapes` annotates its functions with calls that
record the reader on the stack, so these tests say, per extraction path, who evaluated what:

* **builder and router functions** — LangGraph evaluates their annotations while the graph is
  built (``add_node``; the ``RunnableCallable`` a router or a node becomes), so an extraction
  reads them already evaluated and is never their first reader;
* **inference**, on every path — evaluates no annotation (the LCEL chain's function is read by
  inference and by the stitcher's source reader, and nobody evaluates it);
* **the routing reader** — on a node bound to a ``RunnableLambda`` that declares
  ``destinations=``, LangGraph reads no hint of the wrapped function, and the routing reader's
  plain ``__annotations__`` read (``extraction/routing.py``) is the first to evaluate it, on the
  builder and on the compiled path, in the annotation's own scope — a name only the enclosing
  function binds resolves. DEC-51 §3.7 names that pair of sentences on CPython 3.14 and leaves it
  unruled; it is a WA-03 note (PD-133), not settled here, and this test pins the build as found;
* **LangGraph's drawing** — every graph shape is extracted again with the cross-check asked for,
  and a ``Pregel`` with no builder through the compiled-only path, where the drawing is the only
  surface; no evaluation is recorded, because the gate admits only nodes LangGraph built and
  LangGraph evaluated their annotations when it built them, while a node kind LangGraph leaves
  unevaluated — a ``RunnableLambda``, measured — has its drawing declined, as the gate declines
  every bound object of a class LangGraph does not define (read from source). What the drawing
  would do with an annotation still unevaluated is never met.

On CPython 3.10-3.13 every annotation is evaluated at ``def`` time, during import, so no
extraction path reads one first: the same shapes record nothing while the graph is built or
extracted. Measured on the four pinned langgraph lines with CPython 3.14.7 and on the fifteen
tested cells (``docs/plan/artifacts/EX-33/``). Graphs are built, compiled and extracted only
(WA-07): every node, router and tool body raises ``SentinelExecutedError``, which records in
``sentinel_graph.TRIPPED`` before it is raised, and each test asserts that ledger empty.
"""

from __future__ import annotations

import importlib.util
import types
import warnings
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest

import gebra
from gebra.extraction.errors import ExtractionError
from gebra.extraction.warnings import ExtractionWarningCode
from tests.sample_workflows import deferred_annotation_shapes as shapes
from tests.sample_workflows import sentinel_graph as sg

#: Whether this interpreter defers function annotations (the ``__annotate__`` member, CPython 3.14).
DEFERS: Final = "__annotate__" in vars(types.FunctionType)

ROUTING: Final = "gebra.extraction.routing:_declared_annotations"


def _labels(prefix: str) -> tuple[str, ...]:
    if prefix in ("recorded-state", "tool-args"):
        return (f"{prefix}.field",)
    return (f"{prefix}.param", f"{prefix}.return")


#: Per shape: its factory, the label prefix of its recording annotations, and — on CPython 3.14 —
#: where each label's first evaluation happens: ``"import"``, when the class is made (on every
#: interpreter); ``"build"``, by LangGraph while the graph is built; ``"none"``, never; or the
#: extraction reader that is the first to evaluate it.
SHAPES: Final[dict[str, tuple[Callable[[], Any], str, str]]] = {
    "recorded-state": (shapes.make_recorded_state, "recorded-state", "build"),
    "tool-args": (shapes.make_tool_args, "tool-args", "import"),
    "node": (shapes.make_node, "node", "build"),
    "router-with-map": (shapes.make_router_with_map, "router-map", "build"),
    "router-with-literal": (shapes.make_router_with_literal, "router-literal", "build"),
    "node-with-destinations": (shapes.make_node_with_destinations, "destinations", "build"),
    "node-returning-command": (shapes.make_node_returning_command, "command", "build"),
    "lambda-router": (shapes.make_lambda_router, "lambda-router", "build"),
    "router-object": (shapes.make_router_object, "router-object", "build"),
    "chain": (shapes.make_chain, "chain", "none"),
    "lambda-node": (shapes.make_lambda_node, "lambda-node", "none"),
    "lambda-destinations": (shapes.make_lambda_destinations, "lambda-destinations", ROUTING),
    "lambda-destinations-nested": (
        shapes.make_lambda_destinations_nested,
        "lambda-destinations-nested",
        ROUTING,
    ),
}


def _extract(subject: Any, **kwargs: Any) -> Any:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # the untested-Python version warning on 3.14
        return gebra.extract(subject, **kwargs)


def _entries(prefix: str) -> list[shapes.Evaluation]:
    return [entry for entry in shapes.ledger.entries if entry.label in _labels(prefix)]


@pytest.mark.parametrize("name", sorted(SHAPES))
def test_who_first_evaluates_each_deferred_annotation(name: str) -> None:
    """The shape is built, then extracted — from the builder and then from the compiled graph
    where there is one — and the ledger says which reader evaluated each annotation, and when."""
    factory, prefix, first = SHAPES[name]
    sg.TRIPPED.clear()
    shapes.ledger.now = "build"
    subject = factory()
    shapes.ledger.now = "extract"
    _extract(subject)
    if hasattr(subject, "compile"):
        shapes.ledger.now = "compile"
        compiled = subject.compile()
        shapes.ledger.now = "extract-compiled"
        _extract(compiled)
        # The cross-check asked for: LangGraph's drawing, where the gate admits it.
        shapes.ledger.now = "extract-cross"
        envelope = _extract(compiled, cross_check=True)
        if name == "node":  # one shape whose drawing the gate admits: the drawing ran
            assert envelope.extracted_from.compiled.cross_check.performed is True
    shapes.ledger.now = "done"

    assert sg.TRIPPED == []  # no node, router or tool body ran, inside a catch or out of one
    assert not [entry for entry in _entries(prefix) if entry.phase == "extract-cross"]

    seen = {(entry.label, entry.phase) for entry in _entries(prefix)}
    during = {entry for entry in _entries(prefix) if entry.phase.startswith("extract")}
    # ANNOTATION-API-SPEC §4, on every shape and interpreter: neither inference nor the LCEL
    # stitcher's source reader evaluated an annotation.
    assert not [
        entry
        for entry in _entries(prefix)
        if entry.reader and entry.reader.startswith(("gebra.annotations", "gebra.extraction.lcel"))
    ]
    if not DEFERS:
        # Evaluated at `def`, while the module was imported: nothing here is a first read.
        assert {phase for _, phase in seen} <= {"import"}
        return
    if first == "build":
        assert {(label, "build") for label in _labels(prefix)} <= seen
        built = [entry for entry in _entries(prefix) if entry.phase == "build"]
        assert all(entry.reader and entry.reader.startswith("lang") for entry in built)
        assert during == set()
    elif first == "import":
        assert {(label, "import") for label in _labels(prefix)} <= seen
        assert {phase for _, phase in seen} == {"import"}
    elif first == "none":
        assert seen == set()
    else:
        assert {(entry.label, entry.phase, entry.reader) for entry in during} == {
            (label, "extract", first) for label in _labels(prefix)
        }


def test_the_compiled_path_alone_is_the_first_reader_too() -> None:
    """The routing reader reads the same declaration on the compiled path: with no builder
    extraction before it, the compiled graph's extraction is the first to evaluate the wrapped
    function's annotations on CPython 3.14."""
    shapes.ledger.now = "build"
    compiled = shapes.make_lambda_destinations_compiled().compile()
    shapes.ledger.now = "extract-compiled"
    _extract(compiled)
    shapes.ledger.now = "done"

    entries = _entries("lambda-destinations-compiled")
    if DEFERS:
        assert {(entry.label, entry.phase, entry.reader) for entry in entries} == {
            (label, "extract-compiled", ROUTING)
            for label in _labels("lambda-destinations-compiled")
        }
    else:
        assert {entry.phase for entry in entries} <= {"import"}


def _constructs(envelope: Any) -> list[str]:
    return [
        str(warning.detail.get("construct"))
        for warning in envelope.warnings
        if warning.code is ExtractionWarningCode.UNSUPPORTED_CONSTRUCT
    ]


def test_the_first_reader_evaluates_in_the_annotations_own_scope() -> None:
    """Where the routing reader is the first reader, the evaluation is the interpreter's own: a
    name only the enclosing function binds resolves, and the hint is read rather than degraded
    to ``router-hint-unevaluable`` — which an evaluation against module namespaces only could not
    give. The measured fact DEC-51 §3.7 names and leaves unruled (PD-133); pinned, not settled.
    """
    shapes.ledger.now = "build"
    builder = shapes.make_lambda_destinations_twin()
    shapes.ledger.now = "extract"
    envelope = _extract(builder)
    shapes.ledger.now = "done"

    assert "router-hint-unevaluable" not in _constructs(envelope)
    if DEFERS:
        assert {entry.reader for entry in _entries("lambda-destinations-twin")} == {ROUTING}


_RAISING_ROUTER_MODULE: Final = """
from typing import TypedDict

from langchain_core.runnables import RunnableLambda
from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    query: str


def routed(state: State) -> NotDefinedAnywhere:
    raise RuntimeError("a node body ran")


def refuse(state: State) -> dict:
    raise RuntimeError("a node body ran")


def make():
    builder = StateGraph(State)
    builder.add_node("n", RunnableLambda(routed), destinations=("x",))
    builder.add_node("x", refuse)
    builder.add_edge(START, "n")
    builder.add_edge("x", END)
    return builder
"""


@pytest.mark.skipif(not DEFERS, reason="the annotation raises at def on CPython 3.10-3.13")
def test_a_first_read_that_fails_degrades_to_an_unknown_hint(tmp_path: Path) -> None:
    """Rule 3's other half where the routing reader is the first reader: an annotation whose
    evaluation fails is an unknown hint — the extraction completes, the node's routing reads as
    the no-hint case and ``router-hint-unevaluable`` says so — never an exception out of
    ``gebra.extract()``. Its module is written here because on 3.10-3.13 it fails at import.
    """
    (tmp_path / "ex33_raising_router.py").write_text(_RAISING_ROUTER_MODULE, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(
        "ex33_raising_router", tmp_path / "ex33_raising_router.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    builder = module.make()
    with pytest.raises(NameError):
        _ = module.routed.__annotations__  # the control: evaluating it fails
    envelope = _extract(builder)

    assert "router-hint-unevaluable" in _constructs(envelope)


def test_the_compiled_only_path_is_no_first_reader() -> None:
    """A ``Pregel`` with no builder, where the drawing is the only surface: LangGraph evaluated the
    node function's annotations when the node was built (the ``RunnableCallable`` it becomes), and
    the extraction evaluates none."""
    sg.TRIPPED.clear()
    shapes.ledger.now = "build"
    pregel = shapes.make_compiled_only()
    shapes.ledger.now = "extract"
    _extract(pregel)
    shapes.ledger.now = "done"

    entries = _entries("pregel")
    assert sg.TRIPPED == []
    assert not [entry for entry in entries if entry.phase == "extract"]
    if DEFERS:
        assert {(entry.label, entry.phase) for entry in entries} == {
            (label, "build") for label in _labels("pregel")
        }


_ROW_20_MODULE: Final = """
from tests.sample_workflows.sentinel_graph import SentinelExecutedError


def step(state: NotDefinedAnywhere) -> AlsoNotDefined:
    raise SentinelExecutedError("a chain step ran")


def after(state: dict) -> dict:
    raise SentinelExecutedError("a chain step ran")
"""


@pytest.mark.skipif(not DEFERS, reason="the annotation raises at def on CPython 3.10-3.13")
def test_dec_51_row_20s_shape_extracts_without_its_name_error(tmp_path: Path) -> None:
    """DEC-51 §5 row 20's shape: a ``RunnableLambda`` over a function whose annotations name names
    that do not exist. As found, the inference read evaluated them and ``NameError`` left
    ``gebra.extract()``; DEC-51 §3.10 forecast that the read EX-33 builds gives that error no place.
    As a chain step the chain extracts to a document; at the root the object is refused or read as
    it is otherwise — never with the ``NameError``. Its module is written here (3.10-3.13 fail at import)."""
    from langchain_core.runnables import RunnableLambda

    (tmp_path / "ex33_row20.py").write_text(_ROW_20_MODULE, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("ex33_row20", tmp_path / "ex33_row20.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sg.TRIPPED.clear()
    with pytest.raises(NameError):
        _ = module.step.__annotations__  # the control: evaluating them fails

    envelope = _extract(RunnableLambda(module.step) | RunnableLambda(module.after))
    assert envelope.ir is not None
    try:
        _extract(RunnableLambda(module.step))
    except ExtractionError:
        pass  # a typed refusal at the boundary is the root's answer where it has one
    assert sg.TRIPPED == []
