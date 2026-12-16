"""Subgraph levels and barrier targets on the page — DIAGRAM-STYLE-GUIDE §2.2, §3.5, §3.6, §4.4 (CLI-13).

IR 1.2 carries a mounted child as a per-node subdocument — no boundary edge (DEC-39 §3.1) —
and an all-of barrier as ``nodes[].barriers`` on its target, ``edges[]`` unchanged (DEC-40
§3.3). These tests hold the drawing to what the document states: every IR-10 vector draws,
plain and overlaid, clean under the conformance checker; each level is drawn inside its
carrier's cluster with its own START and END and no edge between two levels; a barrier target
takes a marker and a note while its in-edges stay the ordinary arrows; and every §4.4 paint of
a real run report lands on the element its anchor names, inside the level the anchor's
full-path ids locate.

The paint check reads the emitted text back on its own terms — labels, cluster nesting, link
lines — rather than through the emitter's id mapping, so a mapping error shows as a paint on
the wrong element instead of agreeing with itself. Reports come from ``verify()``; nothing here
imports langgraph, executes anything, or opens a socket (WA-07).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from gebra.display import render_html, render_mermaid
from gebra.display.overlay import _levels_of
from gebra.ir import WorkflowIR, down_project, lowest_ir_version
from gebra.ir.serialization import load_json
from gebra.report.findings import findings_of
from gebra.verify import verify
from gebra.verify.graph import build_graph_model, document_levels
from gebra.verify.locations import (
    CycleLocation,
    EdgeLocation,
    NodeLocation,
    P01EdgeLocation,
    PathLocation,
    SccLocation,
    StateKeyLocation,
)
from gebra.verify.report import PropertyReport
from gebra.verify.run import RunReport
from tests.display.pages import embedded_mermaid
from tools.mermaid_check import check_mermaid, mermaid_problems

#: IR-10's conformance and nesting vectors — the documents the card's first box names.
VECTORS = Path(__file__).resolve().parents[1] / "ir" / "golden" / "ir-1.2"
VECTOR_PATHS = sorted(VECTORS.glob("*.canonical.json"))


def _load(document: dict[str, Any]) -> WorkflowIR:
    return load_json(WorkflowIR, json.dumps(document))


#: A two-level document whose child carries one defect of each kind a level can hold, plus a
#: reference from each level to a node of the other — neither of which is an edge between levels.
NESTED_DEFECTS: dict[str, Any] = {
    "ir_version": "1.2",
    "entry": "plan",
    "finish": ["trip"],
    "nodes": [
        {"id": "plan"},
        {
            "id": "trip",
            "subgraph": {
                "entry": "trip/a",
                "finish": ["trip/c"],
                "nodes": [
                    {"id": "trip/a"},
                    {"id": "trip/b"},
                    {"id": "trip/c"},
                    {"id": "trip/orphan"},
                ],
                "edges": [
                    {"from": "trip/a", "to": "trip/b"},
                    {"from": "trip/b", "to": "trip/a"},
                    {"from": "trip/b", "to": "trip/c"},
                    {"from": "trip/b", "to": "trip/missing"},
                    {"from": "trip/c", "to": "plan"},
                ],
            },
        },
    ],
    "edges": [{"from": "plan", "to": "trip"}, {"from": "plan", "to": "trip/a"}],
}

#: Three levels with a barrier target and a dynamic edge inside the deepest one.
DEEP_BARRIER: dict[str, Any] = {
    "ir_version": "1.2",
    "entry": "outer",
    "finish": ["outer"],
    "nodes": [
        {
            "id": "outer",
            "subgraph": {
                "entry": "outer/mid",
                "finish": ["outer/mid"],
                "nodes": [
                    {
                        "id": "outer/mid",
                        "subgraph": {
                            "entry": ["outer/mid/x", "outer/mid/y"],
                            "finish": ["outer/mid/join"],
                            "nodes": [
                                {
                                    "id": "outer/mid/join",
                                    "barriers": [["outer/mid/x", "outer/mid/y"]],
                                },
                                {"id": "outer/mid/x"},
                                {"id": "outer/mid/y"},
                            ],
                            "edges": [
                                {"from": "outer/mid/x", "to": "outer/mid/join"},
                                {"from": "outer/mid/y", "to": "outer/mid/join"},
                                {"kind": "dynamic", "from": "outer/mid/join"},
                            ],
                        },
                    }
                ],
                "edges": [],
            },
        }
    ],
    "edges": [],
}


# ── Reading the emitted text back ────────────────────────────────────────────────────────

_NODE = re.compile(r'^(\s*)([A-Za-z][A-Za-z0-9_]*)(\(\[|\[)"([^"]*)"(\]\)|\])$')
_SUBGRAPH = re.compile(r'^(\s*)subgraph ([A-Za-z][A-Za-z0-9_]*)\["([^"]*)"\]$')
_LINK = re.compile(
    r'^  ([A-Za-z][A-Za-z0-9_]*) (-->|-\.->)(?:\|"([^"]*)"\|)? ([A-Za-z][A-Za-z0-9_]*)$'
)
_MARKERS = re.compile(r" \[((?:[DBF][0-9]+ ?)+)\]$")


@dataclass(frozen=True)
class _Vertex:
    name: str  # the label text without its marker block, entities as emitted
    markers: tuple[str, ...]
    cluster: str | None  # the innermost level cluster the definition sits in
    sentinel: bool


@dataclass(frozen=True)
class _Link:
    tail: str
    head: str
    markers: tuple[str, ...]


def _split_markers(label: str) -> tuple[str, tuple[str, ...]]:
    match = _MARKERS.search(label)
    if match is None:
        return label, ()
    return label[: match.start()], tuple(match.group(1).split())


def _read(
    text: str,
) -> tuple[dict[str, _Vertex], list[_Link], dict[str, str | None], dict[str, str]]:
    """Vertices (by id), links in order, each cluster's enclosing cluster, cluster titles."""
    vertices: dict[str, _Vertex] = {}
    links: list[_Link] = []
    parents: dict[str, str | None] = {}
    titles: dict[str, str] = {}
    stack: list[str] = []
    for line in text.split("\n"):
        if line.strip() == "end":
            stack.pop()
            continue
        sub = _SUBGRAPH.match(line)
        if sub:
            sub_id = sub.group(2)
            if sub_id.startswith("c_"):
                parents[sub_id] = next((s for s in reversed(stack) if s.startswith("c_")), None)
                titles[sub_id] = sub.group(3)
            stack.append(sub_id)
            continue
        node = _NODE.match(line)
        if node:
            if stack and not stack[-1].startswith("c_"):
                continue  # chrome entries are not vertices of the picture
            name, markers = _split_markers(node.group(4))
            cluster = stack[-1] if stack else None
            vertices[node.group(2)] = _Vertex(name, markers, cluster, node.group(3) == "([")
            continue
        link = _LINK.match(line)
        if link:
            label = link.group(3) or ""
            _, markers = _split_markers(" " + label if label.startswith("[") else label)
            links.append(_Link(link.group(1), link.group(4), markers))
    return vertices, links, parents, titles


def _references(location: object) -> tuple[str, ...]:
    if isinstance(location, P01EdgeLocation) and location.target is None:
        return (location.source, location.undefined_target)
    if isinstance(location, EdgeLocation):
        return (location.source, *(() if location.target is None else (location.target,)))
    if isinstance(location, CycleLocation | SccLocation | PathLocation):
        return tuple(location.nodes)
    if isinstance(location, StateKeyLocation):
        return () if location.node is None else (location.node,)
    if isinstance(location, NodeLocation):
        return (location.node,)
    raise AssertionError(type(location))


def _unresolved_of(location: object) -> str | None:
    """A P-01 dangling anchor's unresolved string — named as unresolved, never as a node."""
    if isinstance(location, P01EdgeLocation) and location.target is None:
        return location.undefined_target
    return None


def _findings(report: RunReport) -> list[Any]:
    found: list[Any] = []
    for outcome in report.properties:
        if isinstance(outcome, PropertyReport):
            found.extend(findings_of(outcome))
    return found


def _assert_paints_land(ir: WorkflowIR, report: RunReport, text: str) -> int:
    """Every ``Fn`` paint sits on an element its anchor names, within one level; returns count.

    For each finding: every vertex carrying its marker is named by the anchor; every link
    carrying it joins two vertices the anchor names, both drawn in one cluster; and an anchor
    naming a declared node paints only inside that node's cluster — and one recording an
    unresolved string only inside a cluster where that string is a dashed carried reference,
    onto that reference and never onto another level's declared node of the same spelling. A
    finding the legend calls drawn has at least one painted element; one it calls not drawn has
    none.
    """
    vertices, links, _, _ = _read(text)
    phantoms = _unresolved(text)
    declared_cluster = {
        v.name: v.cluster for vid, v in vertices.items() if not v.sentinel and vid not in phantoms
    }
    legend = {
        line.split('["', 1)[1].split(" ", 1)[0]: line
        for line in text.split("\n")
        if line.startswith("    f_")
    }
    painted_total = 0
    for number, finding in enumerate(_findings(report), start=1):
        marker = f"F{number}"
        named = set(_references(finding.location))
        unresolved = _unresolved_of(finding.location)
        levels = {
            declared_cluster[name]
            for name in named
            if name in declared_cluster and name != unresolved
        }
        levels |= {
            v.cluster for vid, v in vertices.items() if vid in phantoms and v.name == unresolved
        }
        painted = 0
        for vertex in vertices.values():
            if marker in vertex.markers:
                painted += 1
                assert vertex.name in named, (marker, vertex, named)
                if levels:
                    assert vertex.cluster in levels, (marker, vertex, levels)
        for link in links:
            if marker in link.markers:
                painted += 1
                tail, head = vertices[link.tail], vertices[link.head]
                assert tail.cluster == head.cluster, ("a paint crosses levels", marker, link)
                assert {tail.name, head.name} <= named, (marker, link, named)
                if levels:
                    assert tail.cluster in levels, (marker, link, levels)
                if unresolved is not None:
                    assert link.head in phantoms, ("an unresolved anchor on a declared node", link)
        not_drawn = legend[marker].endswith('- not drawn in this diagram"]')
        assert (painted == 0) == not_drawn, (marker, painted, legend[marker])
        painted_total += painted
    return painted_total


def _unresolved(text: str) -> set[str]:
    """The carried references — the members of the dashed ``gebra_unresolved`` class (§3.2)."""
    for line in text.split("\n"):
        if line.startswith("  class ") and line.endswith(" gebra_unresolved"):
            return set(line.split()[1].split(","))
    return set()


def _assert_levels_drawn_as_the_document_nests_them(ir: WorkflowIR, text: str) -> None:
    """Each level's nodes sit in its carrier's cluster, clusters nest as the levels do, every
    level has its own START and END, and no link joins two levels."""
    vertices, links, parents, titles = _read(text)
    phantoms = _unresolved(text)
    levels = document_levels(ir)
    cluster_of_carrier = {title.removesuffix(" subgraph"): cid for cid, title in titles.items()}
    assert len(titles) == len(levels) - 1
    for level in levels:
        cluster = None if level.carrier is None else cluster_of_carrier[level.carrier]
        for node in level.document.nodes:
            declared = [
                v
                for vid, v in vertices.items()
                if v.name == node.id and not v.sentinel and vid not in phantoms
            ]
            assert len(declared) == 1, node.id
            assert declared[0].cluster == cluster, (node.id, declared[0].cluster, cluster)
        sentinels = sorted(v.name for v in vertices.values() if v.sentinel and v.cluster == cluster)
        assert sentinels == ["END", "START"], (level.carrier, sentinels)
        if level.carrier is not None:
            enclosing = level.enclosing[-1]
            carrier_of_parent = next(
                (lv.carrier for lv in levels if lv.document is enclosing), None
            )
            expected = None if carrier_of_parent is None else cluster_of_carrier[carrier_of_parent]
            assert parents[cluster_of_carrier[level.carrier]] == expected
    for link in links:
        assert vertices[link.tail].cluster == vertices[link.head].cluster, link
    model_links = sum(
        len(build_graph_model(level.document, carry_unresolved_references=True).edges)
        for level in levels
    )
    assert len(links) == model_links


# ── Every IR-10 vector, plain and overlaid ───────────────────────────────────────────────


def test_the_ir_10_vector_set_is_the_one_this_suite_reads() -> None:
    assert len(VECTOR_PATHS) == 20
    nested = [p for p in VECTOR_PATHS if '"subgraph"' in p.read_text()]
    barred = [p for p in VECTOR_PATHS if '"barriers"' in p.read_text()]
    assert len(nested) >= 4 and len(barred) >= 4


@pytest.mark.parametrize("path", VECTOR_PATHS, ids=lambda p: p.name.split(".")[0])
def test_every_ir_10_vector_draws_plain_and_overlaid(path: Path) -> None:
    ir = load_json(WorkflowIR, path.read_text())
    plain = render_mermaid(ir)
    check_mermaid(plain)
    _assert_levels_drawn_as_the_document_nests_them(ir, plain)
    report = verify(ir)
    overlaid = render_mermaid(ir, report=report)
    check_mermaid(overlaid)
    _assert_levels_drawn_as_the_document_nests_them(ir, overlaid)
    _assert_paints_land(ir, report, overlaid)
    assert "not drawn in this diagram" not in overlaid
    assert render_mermaid(ir) == plain  # byte-reproducible (guide §1.3)


@pytest.mark.parametrize("path", VECTOR_PATHS, ids=lambda p: p.name.split(".")[0])
def test_every_ir_10_vector_draws_its_barriers_as_markers_and_notes(path: Path) -> None:
    ir = load_json(WorkflowIR, path.read_text())
    text = render_mermaid(ir)
    targets = [
        node for level in document_levels(ir) for node in level.document.nodes if node.barriers
    ]
    vertices, _, _, _ = _read(text)
    phantoms = _unresolved(text)
    for number, node in enumerate(targets, start=1):
        (drawn,) = [v for vid, v in vertices.items() if v.name == node.id and vid not in phantoms]
        assert f"B{number}" in drawn.markers
        note = next(line for line in text.split("\n") if line.startswith(f'    b_{number}["'))
        for group in node.barriers or ():
            assert f"({', '.join(group)})" in note
    assert ("gebra barrier groups" in text) == bool(targets)


# ── What a level and a barrier add, and what they never add ───────────────────────────────


class _LoudGroups(tuple):  # type: ignore[type-arg]
    """A ``tuple`` subclass whose own hooks raise — what ``model_copy(update=...)`` can plant."""

    def __iter__(self) -> Any:
        raise AssertionError("the display ran a planted __iter__")

    def __len__(self) -> int:
        raise AssertionError("the display ran a planted __len__")

    def __bool__(self) -> bool:
        raise AssertionError("the display ran a planted __bool__")


def test_barrier_groups_are_read_without_running_a_planted_subclass_hook() -> None:
    """The never-invokes reader's hardening point: the groups are read through the unbound
    ``tuple`` methods, so a planted subclass's own hooks never run and the drawing is the
    plain document's."""
    ir = load_json(WorkflowIR, (VECTORS / "07-barriers-two-groups.canonical.json").read_text())
    planted = ir.model_copy(
        update={
            "nodes": tuple(
                node.model_copy(
                    update={
                        "barriers": _LoudGroups(
                            _LoudGroups(tuple.__iter__(group))
                            for group in tuple.__iter__(node.barriers)
                        )
                    }
                )
                if node.barriers
                else node
                for node in ir.nodes
            )
        }
    )
    groups: Any = next(node.barriers for node in planted.nodes if node.barriers is not None)
    assert type(groups) is _LoudGroups
    for hook in (iter, len, bool):  # the armed control: each hook raises when run
        with pytest.raises(AssertionError, match="planted"):
            hook(groups)
    assert render_mermaid(planted) == render_mermaid(ir)


def test_a_barrier_moves_no_edge_line_and_adds_no_vertex() -> None:
    """DEC-40 §3.3: the edges stay the ordinary ``normal`` ones — the barrier document draws
    the 1.1 down-projection's edge block byte for byte, and the same vertex set."""
    for path in VECTOR_PATHS:
        ir = load_json(WorkflowIR, path.read_text())
        if not any(node.barriers for level in document_levels(ir) for node in level.document.nodes):
            continue
        if any(node.subgraph for node in ir.nodes):
            continue
        older = down_project(ir, lowest_ir_version(down_project(ir, "1.1")))
        ours, theirs = _read(render_mermaid(ir)), _read(render_mermaid(older))
        assert ours[1] == theirs[1], path.name
        assert set(ours[0]) == set(theirs[0]), path.name
        assert {k: v.name for k, v in ours[0].items()} == {k: v.name for k, v in theirs[0].items()}


def test_a_child_level_is_drawn_in_its_carriers_cluster_with_its_own_sentinels() -> None:
    ir = _load(DEEP_BARRIER)
    text = render_mermaid(ir)
    check_mermaid(text)
    assert '  n_outer["outer"]' in text
    assert '  subgraph c_outer["outer subgraph"]' in text
    assert '    subgraph c_outer_2fmid["outer/mid subgraph"]' in text
    assert '      s_outer_2fmid(["START"])' in text
    assert '      n_outer_2fmid_2fjoin["outer/mid/join [D1 B1]"]' in text
    assert "  s_outer_2fmid --> n_outer_2fmid_2fx" in text
    assert "  n_outer_2fmid_2fjoin --> e_outer_2fmid" in text
    assert (
        "D1 dynamic dispatch - outer/mid/join: 1 dynamic edge, targets not statically known" in text
    )
    assert "B1 all-of barrier - outer/mid/join: 1 group (outer/mid/x, outer/mid/y)" in text
    _assert_levels_drawn_as_the_document_nests_them(ir, text)


def test_a_reference_to_another_levels_node_is_a_phantom_of_its_own_level() -> None:
    """No edge crosses levels: a child edge naming a top-level node, and a top-level edge
    naming a child, each draw to a dashed carried reference of their own level — never to the
    other level's declared vertex, whose id the qualified phantom id cannot meet (§2.2)."""
    ir = _load(NESTED_DEFECTS)
    text = render_mermaid(ir)
    check_mermaid(text)
    vertices, links, _, _ = _read(text)
    assert '  r___trip_2fa["trip/a"]' in text
    assert '    r_trip__plan["plan"]' in text
    assert "  n_plan --> r___trip_2fa" in text
    assert "  n_trip_2fc --> r_trip__plan" in text
    assert "class r___trip_2fa,r_trip__trip_2fmissing,r_trip__plan gebra_unresolved" in text
    for link in links:
        assert vertices[link.tail].cluster == vertices[link.head].cluster


def test_findings_inside_a_child_paint_on_the_childs_elements() -> None:
    """VAL-18's report names child ids; the drawing now carries the children, so each paint
    lands on the child's own element and the legend calls none of them not drawn."""
    ir = _load(NESTED_DEFECTS)
    report = verify(ir)
    text = render_mermaid(ir, report=report)
    check_mermaid(text)
    findings = _findings(report)
    inside = [f for f in findings if any(r.startswith("trip/") for r in _references(f.location))]
    assert len(inside) >= 3, [f.property_condition for f in findings]
    assert _assert_paints_land(ir, report, text) >= len(findings)
    assert "not drawn in this diagram" not in text


def test_an_anchor_naming_a_declared_node_resolves_in_that_nodes_level_only() -> None:
    ir = _load(NESTED_DEFECTS)
    models = [
        build_graph_model(level.document, carry_unresolved_references=True)
        for level in document_levels(ir)
    ]
    assert _levels_of(("START", "trip/a"), None, models) == (1,)
    assert _levels_of(("START", "plan"), None, models) == (0,)
    assert _levels_of(("START", "nobody"), None, models) == (0, 1)
    # an unresolved string locates the level that carries it, not the level declaring that id
    assert _levels_of(("plan",), "trip/a", models) == (0,)
    assert _levels_of(("trip/c",), "plan", models) == (1,)
    assert _levels_of(("START",), "trip/a", models) == (0,)
    assert _levels_of(("START",), "plan", models) == (1,)


#: The IR-contract reader's cases E and F: an `entry` at one level naming a node of the other.
CROSS_LEVEL_ENTRIES: dict[str, Any] = {
    "ir_version": "1.2",
    "entry": ["p", "t/a"],
    "finish": ["t"],
    "nodes": [
        {"id": "p"},
        {
            "id": "t",
            "subgraph": {
                "entry": ["t/a", "p"],
                "finish": ["t/a"],
                "nodes": [{"id": "t/a"}],
                "edges": [],
            },
        },
    ],
    "edges": [{"from": "p", "to": "t"}],
}


def test_an_entry_naming_another_levels_node_paints_its_own_levels_phantom() -> None:
    """P-01 reports `{source: START, undefined_target: t/a}` at the top level and
    `{source: START, undefined_target: p}` at the child: each paints the START wiring to the
    dashed reference of its own level, never the other level's declared node."""
    ir = _load(CROSS_LEVEL_ENTRIES)
    report = verify(ir)
    text = render_mermaid(ir, report=report)
    check_mermaid(text)
    unresolved = [
        (f.location.source, f.location.undefined_target)
        for f in _findings(report)
        if _unresolved_of(f.location) is not None
    ]
    assert ("START", "t/a") in unresolved and ("START", "p") in unresolved, unresolved
    assert _assert_paints_land(ir, report, text) >= 2
    assert "not drawn in this diagram" not in text
    lines = text.split("\n")
    assert any(
        line.startswith('  START -->|"[F') and line.endswith("| r___t_2fa") for line in lines
    )
    assert any(line.startswith('  s_t -->|"[F') and line.endswith("| r_t__p") for line in lines)


def test_one_anchor_located_at_two_levels_paints_at_both() -> None:
    """The reader's case A: one dangling ``entry`` string at two levels gives two identical
    anchors, and the record cannot say which level each is — so each paints both levels'
    wirings, as two parallel edges both take a pair's paint (§4.4)."""
    ir = _load(
        {
            "ir_version": "1.2",
            "entry": ["p", "ghost"],
            "finish": ["t"],
            "nodes": [
                {"id": "p"},
                {
                    "id": "t",
                    "subgraph": {
                        "entry": ["t/a", "ghost"],
                        "finish": ["t/a"],
                        "nodes": [{"id": "t/a"}],
                        "edges": [],
                    },
                },
            ],
            "edges": [{"from": "p", "to": "t"}],
        }
    )
    report = verify(ir)
    text = render_mermaid(ir, report=report)
    check_mermaid(text)
    ghosts = [
        i for i, f in enumerate(_findings(report), 1) if _unresolved_of(f.location) == "ghost"
    ]
    assert len(ghosts) == 2, ghosts
    both = " ".join(f"F{i}" for i in ghosts)
    assert f'  START -->|"[{both}]"| r___ghost' in text
    assert f'  s_t -->|"[{both}]"| r_t__ghost' in text
    assert _assert_paints_land(ir, report, text) == 4


def test_a_one_level_document_draws_the_bytes_it_drew_at_its_older_stamp() -> None:
    """A 1.2 stamp with no level and no barrier is a header fact, as 1.1's was (§3.5)."""
    document = {
        "entry": "a",
        "finish": ["b"],
        "nodes": [{"id": "a"}, {"id": "b"}],
        "edges": [{"from": "a", "to": "b"}, {"from": "a", "to": "ghost"}],
    }
    older = render_mermaid(_load({"ir_version": "1.0", **document}))
    newer = render_mermaid(_load({"ir_version": "1.2", **document}))
    assert newer == older.replace("%% ir_version: 1.0", "%% ir_version: 1.2")
    assert '  n_ghost["ghost"]' in newer


def test_the_html_wrapper_carries_the_nested_text_unchanged() -> None:
    ir = _load(NESTED_DEFECTS)
    report = verify(ir)
    assert embedded_mermaid(render_html(ir)) == render_mermaid(ir)
    assert embedded_mermaid(render_html(ir, report=report)) == render_mermaid(ir, report=report)


# ── The conformance checker's level clusters (§9) ────────────────────────────────────────


def test_the_checker_admits_nested_level_clusters_and_refuses_chrome_inside_one() -> None:
    nested = (
        'flowchart TD\n\n  n_a["a"]\n  subgraph c_a["a subgraph"]\n    n_a_2fb["a/b"]\n'
        '    subgraph c_a_2fb["a/b subgraph"]\n      n_x["x"]\n    end\n  end\n'
    )
    assert mermaid_problems(nested) == []
    chrome_inside = nested.replace(
        '    subgraph c_a_2fb["a/b subgraph"]', '    subgraph gebra_findings["l"]'
    )
    assert any("only a level cluster" in p for p in mermaid_problems(chrome_inside))
    misindented = nested.replace('      n_x["x"]', '    n_x["x"]')
    assert any("indented 4, expected 6" in p for p in mermaid_problems(misindented))
    twice = nested.replace('subgraph c_a_2fb["a/b subgraph"]', 'subgraph c_a["again"]')
    assert any("defined twice" in p for p in mermaid_problems(twice))
