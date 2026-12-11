"""What the consumers read in DEC-45's forms: the verdicts, the upgrade pair, the display and the diff.

DEC-45 §3.6 rules which verdicts move once an empty router or a node's unread declaration carries a
``dynamic`` edge, and that a node's keys view or ``deque`` gives its readable twin's verdicts; §3.7
and §3.8 rule what the re-extraction of an unchanged source shows against the document ``0.2.0``
wrote for it. The documents of the tree before EX-37 — byte-identical to what ``0.2.0`` writes for
these shapes (PD-086 §2) — are stored beside this module in ``pre_dec45/``; each pair is computed as
DEC-45 §5 row 35 computes it (``lowest_ir_version``, ``down_project``, ``workflow_diff``,
``changed_components``). The store and ``gebra diff`` classify such a pair from SD-15's landing;
here the pair is computed from the library's own functions. A source that mounts a graph as well
gains that graph's level on the same re-extraction (DEC-39), and ``0.2.0``'s documents for such
sources are stored with the others.
"""

from __future__ import annotations

import io
import json
import types
from collections import OrderedDict, deque
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any, TypedDict

import pytest
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

import gebra
from gebra import extract
from gebra.diff import workflow_diff
from gebra.display import render_mermaid
from gebra.ir.canonical import canonical_bytes
from gebra.ir.models import DynamicEdge, WorkflowIR, down_project, lowest_ir_version
from gebra.verify.run import verify
from gebra.versioning import Component
from gebra.versioning.classify import changed_components
from tests.sample_workflows import sentinel_declarations as sd
from tests.sample_workflows import sentinel_subgraphs as ss
from tests.sample_workflows.sentinel_graph import SentinelExecutedError

PRE_DEC45 = Path(__file__).parent / "pre_dec45"


def _verdicts(ir: WorkflowIR) -> dict[str, Any]:
    """Exit code, ``best_effort``, and per property its result, conditions at nodes, diagnostics."""
    report = json.loads(verify(ir).model_dump_json(by_alias=True))
    properties: dict[str, Any] = {}
    for found in report["properties"]:
        if found.get("result") is None:  # a property with no validator in this release
            continue
        conditions = []
        failure = found.get("failure")
        if failure:
            for item in (failure, *(failure.get("co_failures") or ())):
                conditions.append(
                    (item["property_condition"], (item.get("location") or {}).get("node"))
                )
        witness = found.get("witness") or {}
        properties[found["property"]] = {
            "result": found["result"],
            "conditions": sorted(conditions, key=str),
            "dynamic_dependent": witness.get("dynamic_dependent"),
            "outside_static_coverage": witness.get("outside_static_coverage"),
            "witness": witness,
        }
    return {
        "exit": report["gate"]["exit_code"],
        "best_effort": report["best_effort"],
        "properties": properties,
    }


#: The catalog ids of the properties these tests read, by slug.
SLUGS = {
    "P-01": "graph-well-formed",
    "P-02": "termination-witness",
    "P-04": "dataflow-completeness",
    "P-06": "effect-safety",
    "P-08": "determinism-replay",
}


def _p(verdicts: dict[str, Any], catalog_id: str) -> dict[str, Any]:
    found: dict[str, Any] = verdicts["properties"][SLUGS[catalog_id]]
    return found


def _unreachable(verdicts: dict[str, Any]) -> list[str]:
    return sorted(
        node
        for condition, node in _p(verdicts, "P-01")["conditions"]
        if condition == "node-unreachable-from-start"
    )


# ── DEC-45 §5 rows 22–25, 14 — verdicts on the ruled forms ─────────────────────────────────────────


@pytest.mark.parametrize(
    "holder",
    [types.MappingProxyType({"b": "b", "c": "c"}), {"x": "b", "y": "c"}.values()],
    ids=["mappingproxy", "values-view"],
)
def test_row_22_an_unread_node_declaration_passes_p01_with_dynamic_dependent(holder: Any) -> None:
    """Node a ⇒ an unread holder of {b, c}; b, c, z → END; no declaration reaches z.

    The readable twin fails P-01 at z alone; the ruled form passes, ``dynamic_dependent`` naming
    b, c and z, and ``best_effort`` empty — the finding at z is the one DEC-45 §3.6 prices.
    """
    ruled = _verdicts(extract(sd.node_graph(holder, extra_z=True)).ir)
    twin = _verdicts(extract(sd.node_graph({"b": "go b", "c": "go c"}, extra_z=True)).ir)

    assert ruled["exit"] == 0
    assert _p(ruled, "P-01")["result"] == "pass"
    assert _p(ruled, "P-01")["dynamic_dependent"] == ["b", "c", "z"]
    assert ruled["best_effort"] == []
    assert twin["exit"] == 1
    assert _unreachable(twin) == ["z"]


@pytest.mark.parametrize(
    "holder",
    [types.MappingProxyType({}), {}.values(), ""],
    ids=["empty-mappingproxy", "empty-values-view", "empty-str"],
)
def test_row_23_an_empty_unread_holder_on_an_undeclared_command_node_passes_p01(
    holder: Any,
) -> None:
    """An unread holder that holds nothing turns the undeclared ``Command`` node's FATAL into a pass,
    while ``destinations={}`` — no declaration — keeps it (DEC-45 §3.6)."""
    ruled = _verdicts(extract(sd.node_graph(holder)).ir)
    none = _verdicts(extract(sd.node_graph({})).ir)

    assert ruled["exit"] == 0
    assert _p(ruled, "P-01")["dynamic_dependent"] == ["b", "c"]
    assert none["exit"] == 1
    assert ("dead-end-node-not-wired-to-end", "a") in _p(none, "P-01")["conditions"]
    assert _unreachable(none) == ["b", "c"]


def test_row_14_the_empty_router_passes_p01_with_dynamic_dependent() -> None:
    """The ruled form of the empty router: exit 0, ``dynamic_dependent`` naming both targets."""
    ruled = _verdicts(extract(sd.router_graph({})).ir)

    assert ruled["exit"] == 0
    assert _p(ruled, "P-01")["result"] == "pass"
    assert _p(ruled, "P-01")["dynamic_dependent"] == ["b", "c"]
    for slug in ("P-02", "P-04", "P-06", "P-08"):
        assert _p(ruled, slug)["result"] == "pass", slug


class CoverageState(TypedDict):
    """Row 24's keys: ``m`` written by w, ``k`` written by nobody."""

    x: str
    m: str
    k: str


class LoopState(TypedDict):
    """Row 25's keys: ``t`` written by s."""

    x: str
    t: str


class InputState(TypedDict):
    """The one key both graphs take from the caller: every other key is no graph input, so P-04
    reads it as written by the nodes that declare it alone (a single-schema builder makes every
    key a graph input, written at START — ``gebra.extraction.state``)."""

    x: str


def _contracted(name: str, returns: object = None, **declared: Any) -> Any:
    """A node body that raises if called, its contract declared through ``@gebra.contract``."""

    def body(state: Any) -> Any:
        raise SentinelExecutedError(f"{name!r} was invoked — extraction must never call it")

    body.__name__ = name
    body.__qualname__ = name
    body.__annotations__ = {"state": dict, "return": returns if returns is not None else dict}
    return gebra.contract(**declared)(body)


def _row_24(destinations: Any) -> Any:
    """START → p; p → a; p → w; a ⇒ destinations of {r1, r2}; w → r2; r1, r2 → END."""
    builder = StateGraph(CoverageState, input_schema=InputState)
    builder.add_node("p", _contracted("p", reads=[], writes=[]))
    builder.add_node("a", _contracted("a", Command, reads=[], writes=[]), destinations=destinations)
    builder.add_node("w", _contracted("w", reads=[], writes=["m"]))
    builder.add_node("r1", _contracted("r1", reads=["k"], writes=[]))
    builder.add_node("r2", _contracted("r2", reads=["m"], writes=[]))
    builder.add_edge(START, "p")
    builder.add_edge("p", "a")
    builder.add_edge("p", "w")
    builder.add_edge("w", "r2")
    builder.add_edge("r1", END)
    builder.add_edge("r2", END)
    return builder


def _row_25(destinations: Any) -> Any:
    """START → p → s → q; q ⇒ destinations of {p, done}; done → END; s an irreversible effect."""
    builder = StateGraph(LoopState, input_schema=InputState)
    builder.add_node("p", _contracted("p", pure=True, reads=[], writes=[]))
    builder.add_node("s", _contracted("s", effects=["irreversible"], reads=[], writes=["t"]))
    builder.add_node(
        "q", _contracted("q", Command, pure=True, reads=["t"], writes=[]), destinations=destinations
    )
    builder.add_node("done", _contracted("done", reads=["t"], writes=[]))
    builder.add_edge(START, "p")
    builder.add_edge("p", "s")
    builder.add_edge("s", "q")
    builder.add_edge("done", END)
    return builder


def test_row_24_p04_decides_a_reader_over_its_static_path_and_names_one_outside_coverage() -> None:
    """The readable twin fails P-04 at r1 and r2; the ruled form passes, r1 named in
    ``outside_static_coverage`` and r2 decided over its static path p → w → r2."""
    ruled = _verdicts(extract(_row_24(types.MappingProxyType({"r1": "r1", "r2": "r2"}))).ir)
    twin = _verdicts(extract(_row_24(("r1", "r2"))).ir)

    assert ruled["exit"] == 0
    p04 = _p(ruled, "P-04")
    assert p04["result"] == "pass"
    assert p04["outside_static_coverage"] == ["r1"]
    covered = {entry["node"]: entry for entry in p04["witness"]["coverage"]}
    assert covered["r2"]["satisfied_by"] == ["w"] or any(
        read.get("satisfied_by") == ["w"] for read in covered["r2"].get("reads", ())
    )
    assert ruled["best_effort"] == []
    assert twin["exit"] == 1
    assert sorted(
        node
        for condition, node in _p(twin, "P-04")["conditions"]
        if condition == "read-key-never-written-on-path"
    ) == ["r1", "r2"]


def test_row_25_a_loop_through_an_unread_declaration_is_no_cycle_of_the_document() -> None:
    """The readable twin fails P-02 and P-06 at the loop; the ruled form passes both — P-02's witness
    lists no cycle and P-06 classes s's effect ``acyclic`` — and DEC-45 claims nothing about
    termination."""
    ruled = _verdicts(extract(_row_25(types.MappingProxyType({"p": "p", "done": "done"}))).ir)
    twin = _verdicts(extract(_row_25(("p", "done"))).ir)

    assert ruled["exit"] == 0
    assert _p(ruled, "P-01")["dynamic_dependent"] == ["done"]
    assert _p(ruled, "P-04")["outside_static_coverage"] == ["done"]
    assert _p(ruled, "P-02")["result"] == "pass"
    assert _p(ruled, "P-02")["witness"]["cycles"] == {"exhaustive": True, "cycles": []}
    effects = _p(ruled, "P-06")["witness"]["effects"]
    assert [(e["node"], e["region"]) for e in effects] == [("s", "acyclic")]
    assert _p(ruled, "P-06")["result"] == "pass"
    assert ruled["best_effort"] == []
    assert twin["exit"] == 1
    assert "cycle-without-termination-witness" in str(_p(twin, "P-02")["conditions"])
    assert ("unprotected-effect-in-cycle", "s") in _p(twin, "P-06")["conditions"]


def _admitted(names: tuple[str, ...]) -> list[tuple[str, Any]]:
    ordered: OrderedDict[str, str] = OrderedDict((name, "go") for name in names)
    ordered.move_to_end(names[0])

    class SubDeque(deque[Any]):
        pass

    return [
        ("keys-view", dict.fromkeys(names, "go").keys()),
        ("ordered-dict-view", ordered.keys()),
        ("mappingproxy-keys", types.MappingProxyType(dict.fromkeys(names, "go")).keys()),
        ("deque", deque(names)),
        ("deque-subclass", SubDeque(names)),
    ]


def _comparable(verdicts: dict[str, Any]) -> dict[str, Any]:
    return {
        "exit": verdicts["exit"],
        "best_effort": verdicts["best_effort"],
        "properties": {
            slug: {key: value for key, value in found.items() if key != "witness"}
            for slug, found in verdicts["properties"].items()
        },
    }


def test_rows_33_and_37_an_admitted_holder_gives_its_readable_twins_verdicts() -> None:
    """On rows 22, 24 and 25's graphs, each of the five admitted holder shapes gives the tuple twin's
    verdicts (z alone fails P-01; P-04 fails at both readers; P-02 and P-06 report the loop)."""
    graphs = (
        (lambda held: sd.node_graph(held, extra_z=True), ("b", "c")),
        (_row_24, ("r1", "r2")),
        (_row_25, ("p", "done")),
    )
    for make, names in graphs:
        twin = _comparable(_verdicts(extract(make(names)).ir))
        assert twin["exit"] == 1
        for label, held in _admitted(names):
            assert _comparable(_verdicts(extract(make(held)).ir)) == twin, (names, label)


@pytest.mark.parametrize("empty", [{}.keys(), deque()], ids=["keys-view", "deque"])
def test_row_33_an_empty_keys_view_or_deque_keeps_the_no_declaration_verdict(empty: Any) -> None:
    """An empty admitted holder is no declaration: the undeclared ``Command`` node keeps its FATAL."""
    found = _comparable(_verdicts(extract(sd.node_graph(empty)).ir))

    assert found == _comparable(_verdicts(extract(sd.node_graph({})).ir))
    assert found["exit"] == 1


# ── DEC-45 §3.7, §3.8 — the pair of a stored `0.2.0` document and its re-extraction ───────────────


#: Each source of the pair test, by name: the graph (re-extracted now), whether the newer floor
#: moves (a format-migration pair) and the floors, as DEC-45 §3.7 states them per floor case.
PAIRS: dict[str, tuple[Any, tuple[str, str]]] = {
    "empty-router-alone": (lambda: sd.router_graph({}), ("1.0", "1.1")),
    "node-mappingproxy-alone": (
        lambda: sd.node_graph(types.MappingProxyType({"b": "b", "c": "c"})),
        ("1.0", "1.1"),
    ),
    "node-keys-view-alone": (lambda: sd.node_graph({"b": "go", "c": "go"}.keys()), ("1.0", "1.0")),
    "node-deque-alone": (lambda: sd.node_graph(deque(["b", "c"])), ("1.0", "1.0")),
    "empty-router-with-a-hintless-router": (
        lambda: sd.router_graph({}, extra_router=True),
        ("1.1", "1.1"),
    ),
    "node-mappingproxy-with-a-hintless-router": (
        lambda: sd.node_graph(types.MappingProxyType({"b": "b", "c": "c"}), extra_router=True),
        ("1.1", "1.1"),
    ),
    "node-keys-view-with-a-hintless-router": (
        lambda: sd.node_graph({"b": "go", "c": "go"}.keys(), extra_router=True),
        ("1.1", "1.1"),
    ),
    "node-deque-with-a-hintless-router": (
        lambda: sd.node_graph(deque(["b", "c"]), extra_router=True),
        ("1.1", "1.1"),
    ),
}


def _mounting(graph: Any, mounted: Any = None) -> Any:
    """``graph`` with a compiled graph mounted past its node ``b``."""
    graph.add_node("legs", ss.compiled_leg_child() if mounted is None else mounted)
    graph.add_edge("b", "legs")
    graph.add_edge("legs", END)
    return graph


#: Sources that mount a graph, for the pair IR-SPEC §5.3 and DEC-45 §3.7 speak of: the graph, the
#: document ``0.2.0`` wrote for it — one for five of them, since it wrote no edge for a shape
#: DEC-45 gives one and carried a mounted graph as its node — and whether a residual is left: it
#: is where the source holds such a shape at a level the older document carried.
MOUNTING_PAIRS: dict[str, tuple[Any, str, bool]] = {
    "alone": (lambda: _mounting(sd.node_graph(None)), "mounting", False),
    "empty-router": (lambda: _mounting(sd.router_graph({})), "mounting", True),
    "node-mappingproxy": (
        lambda: _mounting(sd.node_graph(types.MappingProxyType({"b": "b", "c": "c"}))),
        "mounting",
        True,
    ),
    "node-deque": (lambda: _mounting(sd.node_graph(deque(["b", "c"]))), "mounting", True),
    "empty-router-and-a-hintless-router": (
        lambda: _mounting(sd.router_graph({}, extra_router=True)),
        "mounting-with-a-hintless-router",
        True,
    ),
    "empty-router-inside-the-mounted-graph": (
        lambda: _mounting(sd.node_graph(None), sd.router_graph({}).compile()),
        "mounting",
        False,
    ),
}
MOUNTING_DOCUMENTS = {"mounting": "1.0", "mounting-with-a-hintless-router": "1.1"}


def _stored(name: str) -> WorkflowIR:
    return WorkflowIR.model_validate_json((PRE_DEC45 / f"{name}.json").read_bytes())


@pytest.mark.parametrize("name", sorted(MOUNTING_PAIRS))
def test_re_extracting_a_source_that_mounts_a_graph_is_a_format_migration(name: str) -> None:
    """IR-SPEC §5.3 as DEC-45 §3.7 reads it, on two extractions: ``0.2.0``'s of the source and
    today's of the same source, unchanged.

    The floors differ, so the pair is a format migration whatever else is in it. The level the
    newer document gains leaves no residual: its down-projection is the older document's bytes,
    apart from the stamp. Where the source also holds one of DEC-45's shapes at the top level, the
    residual is that shape's edge alone — a workflow change too, an S move.
    """
    make, document, residual = MOUNTING_PAIRS[name]
    older = _stored(document)
    newer = extract(make()).ir

    floor = lowest_ir_version(older)
    assert (floor, lowest_ir_version(newer)) == (MOUNTING_DOCUMENTS[document], "1.2")
    assert [node.id for node in newer.nodes if node.subgraph is not None] == ["legs"]
    projected = down_project(newer, floor)
    diff = workflow_diff(older, projected)
    if residual:
        assert diff.bump_class == frozenset({Component.S})
        gained = [edge for edge in projected.edges if edge not in older.edges]
        assert {edge.from_ for edge in gained} == {"a"}
        rest = projected.model_copy(
            update={"edges": tuple(edge for edge in projected.edges if edge not in gained)}
        )
    else:
        assert diff.bump_class == frozenset()
        rest = projected
    assert canonical_bytes(
        rest.model_copy(update={"ir_version": older.ir_version})
    ) == canonical_bytes(older)


def test_the_stored_documents_are_the_pre_landing_extractions() -> None:
    """The stored documents: canonical, and carrying no edge for the declaration — the
    ``0.2.0`` reading (an empty router and a node's keys view, ``deque`` or ``MappingProxyType``
    contribute no edge)."""
    names = [*PAIRS, *MOUNTING_DOCUMENTS]
    assert sorted(path.stem for path in PRE_DEC45.glob("*.json")) == sorted(names)
    for name in names:
        stored = _stored(name)
        assert canonical_bytes(stored) == (PRE_DEC45 / f"{name}.json").read_bytes(), name
        assert [
            edge for edge in stored.edges if edge.from_ == "a" and edge.kind != "normal"
        ] == [], name


@pytest.mark.parametrize("name", sorted(PAIRS))
def test_re_extracting_an_unchanged_source_shows_a_workflow_change(name: str) -> None:
    """DEC-45 §3.7, per floor case, computed as §5 row 35 computes it.

    Where the newer floor is above the stored one — the empty router and the node's unread holder,
    with no other 1.1 construct — the two form a format-migration pair whose residual after the
    down-projection is the added edge, an S move; where the floors are equal — a keys view's or a
    ``deque``'s 1.0-kind edge, or any of the four beside a hintless router — no migration, and the
    diff is an S move. Each pair's changed components are S: a disclosed workflow change.
    """
    make, floors = PAIRS[name]
    before = _stored(name)
    after = extract(make()).ir

    assert (lowest_ir_version(before), lowest_ir_version(after)) == floors
    # The residual is DEC-45's edge alone: without the edges from `a`, restamped, the
    # re-extraction is the stored document byte for byte (PD-086 §2).
    rest = after.model_copy(
        update={
            "edges": tuple(edge for edge in after.edges if edge.from_ != "a"),
            "ir_version": before.ir_version,
        }
    )
    assert canonical_bytes(rest) == canonical_bytes(before)
    assert changed_components(before, after) == frozenset({Component.S})
    if floors[0] != floors[1]:
        projected = down_project(after, floors[0])
        assert workflow_diff(before, projected).bump_class == frozenset({Component.S})
        assert [edge for edge in projected.edges if edge.from_ == "a"] == [
            edge for edge in after.edges if edge.from_ == "a"
        ]
    else:
        assert workflow_diff(before, after).bump_class == frozenset({Component.S})


# ── the display and the diff read a condition-less `dynamic` edge ──────────────────────────────────


def _cli(*argv: str) -> tuple[int, str]:
    from gebra.cli.app import main

    out = io.StringIO()
    with redirect_stdout(out):
        code = main(list(argv))
    return code, out.getvalue()


def test_a_dynamic_edge_with_no_condition_renders_in_display(tmp_path: Path) -> None:
    """``gebra display`` draws the node's ``dynamic`` edge as every ``dynamic`` source is drawn."""
    ir = extract(sd.node_graph(types.MappingProxyType({"b": "b", "c": "c"}))).ir
    assert DynamicEdge(kind="dynamic", **{"from": "a"}) in ir.edges
    path = tmp_path / "node.json"
    path.write_bytes(canonical_bytes(ir))

    code, text = _cli("display", str(path))

    assert code == 0
    rendered = render_mermaid(ir)
    assert [line for line in rendered.splitlines() if not line.startswith("%%")] == [
        line for line in text.splitlines() if not line.startswith("%%")
    ]
    assert "D1" in text
    assert "dynamic dispatch" in text


def test_a_dynamic_edge_with_no_condition_diffs_in_diff(tmp_path: Path) -> None:
    """``gebra diff`` shows the stored document against its re-extraction: the edge added, an S move."""
    before = tmp_path / "before.json"
    after = tmp_path / "after.json"
    before.write_bytes((PRE_DEC45 / "node-mappingproxy-alone.json").read_bytes())
    after.write_bytes(
        canonical_bytes(extract(sd.node_graph(types.MappingProxyType({"b": "b", "c": "c"}))).ir)
    )

    code, text = _cli("diff", str(before), str(after), "--exit-code", "--no-color")

    assert code == 1
    assert "dynamic" in text
    assert " a" in text or "a " in text


class _CopyToProxy(dict[str, str]):
    """A ``path_map`` whose own ``copy()`` hands LangGraph a ``MappingProxyType``."""

    def copy(self) -> Any:
        return types.MappingProxyType({"b": "b", "c": "c"})


@pytest.mark.parametrize(
    ("attribute", "where"),
    [("router", "router 'route' on node 'a'"), ("entry", "entry router 'route_entry'")],
)
def test_a_refused_graph_gets_no_verdict_from_verify(
    monkeypatch: pytest.MonkeyPatch, attribute: str, where: str
) -> None:
    """DEC-45 §3.2 (f): no document, so no property answers — ``gebra verify`` exits 2, the
    refusal's message as the detail."""
    import sys
    from contextlib import redirect_stderr

    module = types.ModuleType("dec45_refused_subjects")
    module.router = sd.router_graph(_CopyToProxy({"b": "b"}))  # type: ignore[attr-defined]
    module.entry = sd.entry_graph(_CopyToProxy({"b": "b"}))  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "dec45_refused_subjects", module)
    from gebra.cli.app import main

    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(["verify", f"dec45_refused_subjects:{attribute}", "--no-color"])

    assert code == 2
    assert "no verdict was reached" in out.getvalue()
    assert f"{where} holds its declared targets in a builtins:mappingproxy" in err.getvalue()
