"""The wedge five over ir 1.2 — per-level evaluation, as DEC-39 and DEC-40 rule it (card VAL-18).

PROPERTY-CATALOG-SPEC §0.3 gains three conventions for every graph builder with ir 1.2.
**Subgraph levels** (ratified — DEC-39, 2026-11-03; §3.6): a carrier's ``subgraph`` is a
document of its own level — its own ``entry``/``finish``, Σ, ``nodes[]``, ``edges[]`` and
``runtime`` — and every section evaluates every level as it evaluates a document, the top level
first, then each subdocument recursively, the carrier one vertex of its own level whose interior
never enters that level's $G$; one property is still one report, its findings merged and ordered
once, its node-quantified lists the union over levels, P-02's certificate and census composed by
rule, and a level declaring no ``runtime.recursion_limit`` reading the nearest enclosing level's.
**Barriers** and **codomain** (ratified — DEC-40, 2026-11-10): read by none of the five; $G$ is
built from ``edges[]`` as for a 1.1 document. **Managed values** (DEC-40): a flagged key is in
P-04's START-written set $I_0$; P-02 reads a managed ``int`` as any Σ ``int`` and the flag itself
is no witness. Every test below is one of those sentences, on a document built by hand to isolate
it, or one of the card's acceptance boxes:

* the shared level enumeration and each level's own graph (``gebra.verify.graph``), a barrier
  and a ``codomain`` contributing nothing to it;
* the IR-10 1.2 conformance vectors against the expected blocks in ``ir_1_2_expected.yaml``,
  written from the ruling before these validators ran over the vectors, on both surfaces;
* the P-01 partition per level and over the union of every level's $V$, on the vectors and
  on property-based nested documents;
* a property-based oracle: every property's report over a nested document equals the
  composition of the same validator's reports over each level read as a document of its
  own — the ordered findings by each section's own key, the unions, P-04's failure-side
  diagnostics, and P-02's certificate, census, inventory and notes by §0.3's rules and, where
  §0.3 names no order, by the readings PD-111 records; the drawn levels vary their guards
  and recursion limits so the oracle meets form (a), D4, qualification near-misses and
  unjustified declarations;
* per-level cases for each property, the managed-key cases and a barrier target beside the
  ``send`` fan-in cases for P-04 and P-06;
* ``verify()`` over a mounted graph — the two shapes PD-104 §3.1 measured passing before this
  landing now fail — and the run report's ``best_effort`` keyed on P-01's one outcome;
* nothing else moved: no condition ID, no envelope member, no ``report_format``.

Extraction writes ``managed``, ``barriers`` and ``codomain`` since EX-23; the readings tested
here are of hand-built documents that carry the member.

WA-07: every document here is hand-built from the IR models, loaded from the committed IR-10
vectors or extraction-conformance goldens, read from the vendored corpus (``load_corpus``), or
drawn by ``gebra.testing.strategies.workflow_irs`` and nested as JSON — all as data. Nothing is
extracted, no node body exists to run, no model is called, no socket is opened, and nothing here
imports a substrate.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest
import yaml
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from pydantic import BaseModel

from gebra.ir import WorkflowIR, load_json, load_yaml
from gebra.testing import load_corpus
from gebra.testing.strategies import workflow_irs
from gebra.verify import (
    EMITTABLE_CONDITION_IDS,
    REPORT_FORMAT,
    TOPOLOGY_SLUGS,
    DataflowWitness,
    EffectSafetyWitness,
    PropertyReport,
    RunPolicy,
    RunReport,
    StrictPolicy,
    TerminationWitness,
    WellFormednessWitness,
    build_graph_model,
    conditions_for,
    run_property,
    strict_promotions,
    to_data,
    to_json,
    validate_report,
    verify,
)
from gebra.verify.graph import EdgeKind, Level, document_levels
from tests.conftest import FIXTURES_DIR

VECTORS = Path(__file__).resolve().parents[1] / "ir" / "golden" / "ir-1.2"
CONFORMANCE = Path(__file__).resolve().parents[1] / "extraction" / "golden" / "conformance"
EXPECTED_FILE = Path(__file__).resolve().parent / "ir_1_2_expected.yaml"
SLUGS: tuple[str, ...] = (
    "graph-well-formed",
    "termination-witness",
    "dataflow-completeness",
    "effect-safety",
    "determinism-replay",
)

# ── Document builders ────────────────────────────────────────────────────────────────────


def _doc(
    *,
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    entry: str | list[str],
    finish: str | list[str],
    state: dict[str, Any] | None = None,
    runtime: dict[str, Any] | None = None,
    ir_version: str = "1.2",
) -> WorkflowIR:
    """A document through the JSON-mode ingestion path (IR-SPEC §2.5 note 4)."""
    payload: dict[str, Any] = {
        "ir_version": ir_version,
        "entry": entry,
        "finish": finish,
        "nodes": nodes,
        "edges": edges,
    }
    if state is not None:
        payload["state"] = state
    if runtime is not None:
        payload["runtime"] = runtime
    return WorkflowIR.model_validate_json(json.dumps(payload))


def _level(
    *,
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    entry: str | list[str],
    finish: str | list[str],
    state: dict[str, Any] | None = None,
    runtime: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """A carrier's ``subgraph`` member — the six level members (IR-SPEC §3.8)."""
    level: dict[str, Any] = {"entry": entry, "finish": finish, "nodes": nodes, "edges": edges}
    if state is not None:
        level["state"] = state
    if runtime is not None:
        level["runtime"] = runtime
    return level


def _node(
    node_id: str,
    *,
    subgraph: dict[str, Any] | None = None,
    barriers: list[list[str]] | None = None,
    **annotations: Any,
) -> dict[str, Any]:
    entry: dict[str, Any] = {"id": node_id}
    if annotations:
        entry["annotations"] = annotations
    if subgraph is not None:
        entry["subgraph"] = subgraph
    if barriers is not None:
        entry["barriers"] = barriers
    return entry


def _edge(source: str, target: str, kind: str = "normal") -> dict[str, Any]:
    return {"kind": kind, "from": source, "to": target}


def _router(source: str, condition: str, path_map: dict[str, str]) -> dict[str, Any]:
    return {"kind": "conditional", "from": source, "condition": condition, "path_map": path_map}


def _dynamic(source: str) -> dict[str, Any]:
    return {"kind": "dynamic", "from": source, "condition": "route(state)"}


def _limit(value: int, justification: str) -> dict[str, Any]:
    return {"recursion_limit": {"value": value, "justification": justification}}


def _loop_child(carrier: str, **level_members: Any) -> dict[str, Any]:
    """A child level whose ``work → check → work`` loop declares no bound of its own."""
    work, check = f"{carrier}/work", f"{carrier}/check"
    return _level(
        nodes=[_node(work), _node(check)],
        edges=[_edge(work, check), _router(check, "decide(state)", {"again": work, "done": "END"})],
        entry=work,
        finish=[],
        **level_members,
    )


def _parent(child: dict[str, Any], **document_members: Any) -> WorkflowIR:
    """``plan → book``, with ``book`` carrying ``child`` (ids under ``book/``)."""
    return _doc(
        nodes=[_node("plan"), _node("book", subgraph=child)],
        edges=[_edge("plan", "book")],
        entry="plan",
        finish="book",
        **document_members,
    )


def _stripped(ir: WorkflowIR) -> WorkflowIR:
    """The same document with every ``subgraph`` member removed — the carrier left opaque."""
    data = ir.model_dump(mode="json", by_alias=True, exclude_none=True)
    for node in data["nodes"]:
        node.pop("subgraph", None)
    return WorkflowIR.model_validate_json(json.dumps(data))


# ── Accessors ────────────────────────────────────────────────────────────────────────────


def _report(slug: str, ir: WorkflowIR) -> PropertyReport:
    """One wedge validator's answer through dispatch — a report, never a marker."""
    outcome = run_property(slug, ir)  # type: ignore[arg-type]
    assert isinstance(outcome, PropertyReport), outcome
    return outcome


def _witness(report: PropertyReport) -> Any:
    assert report.result == "pass", to_json(report)
    return report.witness


def _ledger(report: PropertyReport) -> list[tuple[str, dict[str, Any]]]:
    """Every finding of a failing report as ``(condition, location data)``, primary first."""
    assert report.result == "fail", to_json(report)
    failure = report.failure
    assert failure is not None
    findings: list[tuple[str, dict[str, Any]]] = [
        (failure.property_condition, to_data(failure.location))
    ]
    for co_failure in failure.co_failures or ():
        findings.append((co_failure.property_condition, to_data(co_failure.location)))
    return findings


def _anchors(report: PropertyReport) -> list[str]:
    """The node (or edge source) each finding anchors at, primary first."""
    anchors = []
    for _, location in _ledger(report):
        anchors.append(location.get("node") or location.get("source") or location["nodes"][0])
    return anchors


def _ids(ir: WorkflowIR) -> set[str]:
    """Every node id of every level."""
    return {node.id for level in document_levels(ir) for node in level.document.nodes}


def _key(value: str) -> bytes:
    """The ledger §6 comparator (UTF-16 code units), restated here as the reference."""
    return value.encode("utf-16-be")


def _assert_partition(witness: WellFormednessWitness, ir: WorkflowIR) -> None:
    """§0.3 (DEC-39): the three lists partition each level's $V$ and the union of all levels'."""
    reachable = set(witness.reachable_from_start)
    dynamic = set(witness.dynamic_dependent or ())
    contained = set(witness.contained_nodes or ())
    assert not (reachable & dynamic) and not (reachable & contained) and not (dynamic & contained)
    assert reachable | dynamic | contained == _ids(ir)
    for level in document_levels(ir):
        own = {node.id for node in level.document.nodes}
        assert (reachable & own) | (dynamic & own) | (contained & own) == own, level.carrier
    assert witness.dynamic_dependent != () and witness.contained_nodes != ()
    for listed in (witness.reachable_from_start, witness.terminal_nodes):
        assert list(listed) == sorted(listed, key=_key)


# ── The shared machinery: one enumeration, each level its own graph ──────────────────────


def test_levels_are_enumerated_top_first_then_each_subdocument_depth_first() -> None:
    """§0.3: "the top level first, then each subdocument recursively" — sibling carriers in
    ledger order whatever ``nodes[]`` order they were authored in, each subtree before the next
    sibling; every level names its carrier and its enclosing documents, outermost first."""
    grandchild = _level(nodes=[_node("a/x/deep")], edges=[], entry="a/x/deep", finish="a/x/deep")
    ir = _doc(
        nodes=[
            _node(
                "b",
                subgraph=_level(nodes=[_node("b/one")], edges=[], entry="b/one", finish="b/one"),
            ),
            _node(
                "a",
                subgraph=_level(
                    nodes=[_node("a/x", subgraph=grandchild), _node("a/y")],
                    edges=[_edge("a/x", "a/y")],
                    entry="a/x",
                    finish="a/y",
                ),
            ),
        ],
        edges=[_edge("a", "b")],
        entry="a",
        finish="b",
    )
    levels = document_levels(ir)
    assert [level.carrier for level in levels] == [None, "a", "a/x", "b"]
    assert levels[0].document is ir and levels[0].enclosing == ()
    deep = levels[2]
    assert [len(level.enclosing) for level in levels] == [0, 1, 2, 1]
    assert deep.enclosing[0] is ir
    assert deep.enclosing[1] is levels[1].document
    assert isinstance(levels[1], Level)


def test_every_corpus_document_is_one_level_and_carries_no_1_2_member() -> None:
    """Every corpus document has exactly one level, so every section evaluates it as before."""
    for fixture in load_corpus(FIXTURES_DIR):
        for ir in fixture.irs:
            assert ir.ir_version in ("1.0", "1.1"), fixture.fixture_id
            assert len(document_levels(ir)) == 1, fixture.fixture_id


def test_a_level_model_is_that_level_own_graph_and_no_edge_joins_two_levels() -> None:
    """``build_graph_model`` over a level reads that level's members alone (IR-SPEC §3.8): the
    carrier is one vertex above, its interior is absent there, and the child's model holds only
    the child's ids with its own sentinels."""
    ir = _parent(_loop_child("book"))
    top, child = document_levels(ir)
    top_model = build_graph_model(top.document)
    child_model = build_graph_model(child.document)
    assert top_model.node_ids == {"plan", "book"}
    assert child_model.node_ids == {"book/work", "book/check"}
    assert not top_model.unresolved and not child_model.unresolved
    for model in (top_model, child_model):
        for edge in model.edges:
            assert {edge.source, edge.target} <= model.vertex_set


def test_a_barrier_contributes_no_member_to_the_graph() -> None:
    """§0.3 (DEC-40): the edges into a barrier target are the ``normal`` edges the document
    already carries; the model with ``barriers`` equals the model without, and no edge kind is
    added."""
    nodes = [_node("hotels"), _node("flights"), _node("confirm")]
    edges = [_edge("hotels", "confirm"), _edge("flights", "confirm")]
    plain = _doc(nodes=nodes, edges=edges, entry=["hotels", "flights"], finish="confirm")
    barred = _doc(
        nodes=[nodes[0], nodes[1], _node("confirm", barriers=[["hotels", "flights"]])],
        edges=edges,
        entry=["hotels", "flights"],
        finish="confirm",
    )
    assert build_graph_model(plain) == build_graph_model(barred)
    assert EdgeKind.__args__ == ("normal", "conditional", "send")  # type: ignore[attr-defined]
    for slug in SLUGS:
        assert _report(slug, plain) == _report(slug, barred), slug


def test_a_codomain_contributes_no_member_to_the_graph() -> None:
    """§0.3 (DEC-40): a ``codomain`` is carried, not read — label expansion runs over
    ``path_map`` alone, and every one of the five answers as without it."""
    with_codomain = _ir_of("14-codomain-distinct", "authored")
    data = with_codomain.model_dump(mode="json", by_alias=True, exclude_none=True)
    for edge in data["edges"]:
        edge.pop("codomain", None)
    without = WorkflowIR.model_validate_json(json.dumps(data))
    assert build_graph_model(with_codomain) == build_graph_model(without)
    for slug in SLUGS:
        assert _report(slug, with_codomain) == _report(slug, without), slug


# ── The IR-10 1.2 vectors against the expected blocks written from the ruling ────────────


def _ir_of(vector: str, surface: str) -> WorkflowIR:
    if surface == "canonical":
        return load_json(WorkflowIR, (VECTORS / f"{vector}.canonical.json").read_bytes())
    return load_yaml(WorkflowIR, (VECTORS / f"{vector}.authored.yaml").read_bytes())


EXPECTED: dict[str, dict[str, dict[str, Any]]] = yaml.safe_load(
    EXPECTED_FILE.read_text(encoding="utf-8")
)
ACCEPTED: list[str] = sorted(
    path.name.removesuffix(".canonical.json")
    for path in VECTORS.glob("*.canonical.json")
    if ".older." not in path.name
)


def test_the_expected_blocks_cover_every_accepted_vector_and_every_wedge_property() -> None:
    """One block per accepted vector and property; the refused vectors have no document and the
    ``.older`` companions are not vectors (the vectors' README)."""
    assert sorted(EXPECTED) == ACCEPTED
    assert len(ACCEPTED) == 18
    for vector, blocks in EXPECTED.items():
        assert sorted(blocks) == sorted(SLUGS), vector


@pytest.mark.parametrize("surface", ["canonical", "authored"])
@pytest.mark.parametrize("slug", SLUGS)
@pytest.mark.parametrize("vector", ACCEPTED)
def test_every_vector_block_is_met(vector: str, slug: str, surface: str) -> None:
    """Acceptance box 2: each report is model-equal (PC-6) to its expected block."""
    expected = validate_report({"property": slug, **EXPECTED[vector][slug]})
    assert _report(slug, _ir_of(vector, surface)) == expected


@pytest.mark.parametrize("vector", ACCEPTED)
def test_the_partition_holds_on_every_vector_pass_per_level_and_over_the_union(
    vector: str,
) -> None:
    """Acceptance box 3: ``reachable_from_start ⊎ dynamic_dependent ⊎ contained_nodes`` covers
    each level's $V$ and the union of every level's (§0.3; DEC-39 §4)."""
    for surface in ("canonical", "authored"):
        ir = _ir_of(vector, surface)
        report = _report("graph-well-formed", ir)
        assert report.result == "pass"
        _assert_partition(_witness(report), ir)


# ── Property-based: nested documents, the partition and the per-level oracle ─────────────


def _prefixed(document: WorkflowIR, carrier: str) -> dict[str, Any]:
    """A flat drawn document as a level under ``carrier``: every id written under its prefix."""
    data = document.model_dump(mode="json", by_alias=True, exclude_none=True)
    data.pop("ir_version")

    def under(node_id: str) -> str:
        return f"{carrier}/{node_id}"

    def wiring(value: str | list[str]) -> str | list[str]:
        return under(value) if isinstance(value, str) else [under(item) for item in value]

    data["entry"] = wiring(data["entry"])
    data["finish"] = wiring(data["finish"])
    for node in data["nodes"]:
        node["id"] = under(node["id"])
        hook = (node.get("annotations") or {}).get("compensation")
        if hook is not None:
            hook["hook"] = under(hook["hook"])
    for edge in data["edges"]:
        edge["from"] = under(edge["from"])
        if "to" in edge:
            edge["to"] = under(edge["to"])
        if "path_map" in edge:
            edge["path_map"] = {
                label: target if target == "END" else under(target)
                for label, target in edge["path_map"].items()
            }
    interrupts = (data.get("runtime") or {}).get("interrupts")
    if interrupts is not None:
        for side in ("before", "after"):
            if side in interrupts:
                interrupts[side] = [under(item) for item in interrupts[side]]
    return data


def _free_carriers(nodes: Sequence[dict[str, Any]]) -> list[str]:
    """Node ids no other id of the same level extends — a child mounted there cannot collide."""
    ids = [node["id"] for node in nodes]
    return [node_id for node_id in ids if not any(o.startswith(f"{node_id}/") for o in ids)]


#: How a drawn level's routers and recursion limit are varied — ``workflow_irs()`` draws only
#: opaque guards and justified limits, so without this the oracle would never meet a form-(a)
#: witness, a D4 finding, a qualification near-miss or an unjustified declaration.
_GUARDS = st.sampled_from(["as-drawn", "int", "str", "absent"])
_LIMITS = st.sampled_from(["as-drawn", "unjustified", "none"])


def _vary(level: dict[str, Any], guards: str, limits: str) -> dict[str, Any]:
    """Rewrite a level's routers as counter guards over ``steps`` — declared ``int``, declared
    ``str`` or not declared — and its ``recursion_limit`` as unjustified or absent."""
    if guards != "as-drawn":
        for edge in level["edges"]:
            labels = list(edge.get("path_map") or ())
            if edge.get("kind") == "conditional" and len(labels) >= 2:
                edge["condition"] = f"'{labels[0]}' if steps < 3 else '{labels[1]}'"
        state = dict(level.get("state") or {})
        state.pop("steps", None)
        if guards != "absent":
            state["steps"] = guards
        level["state"] = state
    runtime = dict(level.get("runtime") or {})
    if limits == "unjustified":
        runtime["recursion_limit"] = {"value": 5, "justification": ""}
    elif limits == "none":
        runtime.pop("recursion_limit", None)
    if runtime:
        level["runtime"] = runtime
    else:
        level.pop("runtime", None)
    return level


@st.composite
def nested_documents(draw: st.DrawFn) -> WorkflowIR:
    """A drawn flat document with up to two drawn children mounted, one of them maybe nesting
    a grandchild — every level a well-formed ``workflow_irs()`` draw under its carrier's prefix,
    its routers and recursion limit varied by :func:`_vary`."""
    top = draw(workflow_irs()).model_dump(mode="json", by_alias=True, exclude_none=True)
    top["ir_version"] = "1.2"
    _vary(top, draw(_GUARDS), draw(_LIMITS))
    carriers = _free_carriers(top["nodes"])
    chosen = draw(st.lists(st.sampled_from(carriers), min_size=1, max_size=2, unique=True))
    for carrier in chosen:
        child = _vary(_prefixed(draw(workflow_irs()), carrier), draw(_GUARDS), draw(_LIMITS))
        if draw(st.booleans()):
            inner = draw(st.sampled_from(_free_carriers(child["nodes"])))
            grandchild = _vary(_prefixed(draw(workflow_irs()), inner), draw(_GUARDS), draw(_LIMITS))
            next(node for node in child["nodes"] if node["id"] == inner)["subgraph"] = grandchild
        stray = f"{carrier}/stray-node"
        if draw(st.booleans()) and all(node["id"] != stray for node in child["nodes"]):
            # A node no edge reaches, in the child's level: P-01's failing path, per level.
            child["nodes"].append({"id": stray})
        next(node for node in top["nodes"] if node["id"] == carrier)["subgraph"] = child
    return WorkflowIR.model_validate_json(json.dumps(top))


def _standalone(level: Level, *, inherit: bool) -> WorkflowIR:
    """One level read as a document of its own: its members, its carriers left opaque — and,
    with ``inherit``, the nearest enclosing justified ``recursion_limit`` written into its own
    ``runtime`` when it declares none (§0.3's form-(b) declaration-scope rule, materialized)."""
    data = level.document.model_dump(mode="json", by_alias=True, exclude_none=True)
    data.pop("ir_version", None)
    for node in data["nodes"]:
        node.pop("subgraph", None)
    data["ir_version"] = "1.2"
    if inherit and _inherited(level) is not None:
        data.setdefault("runtime", {})["recursion_limit"] = _inherited(level)
    return WorkflowIR.model_validate_json(json.dumps(data))


def _declared(document: Any) -> dict[str, Any] | None:
    runtime = document.runtime
    limit = runtime.recursion_limit if runtime is not None else None
    return None if limit is None else {"value": limit.value, "justification": limit.justification}


def _inherited(level: Level) -> dict[str, Any] | None:
    """The justified declaration a level declaring none reads from above, or ``None``."""
    if _declared(level.document) is not None:
        return None
    for document in reversed(level.enclosing):
        declared = _declared(document)
        if declared is not None:
            return declared if declared["justification"] else None
    return None


def _union(lists: Sequence[Sequence[str]]) -> tuple[str, ...]:
    return tuple(sorted({member for group in lists for member in group}, key=_key))


#: P-01's Step 5 grouping, (iv) → (iii) → (i) → (ii), restated as the reference.
_P01_BLOCK = {
    "edge-target-undefined": 0,
    "path-map-target-undefined": 0,
    "orphan-node": 1,
    "node-unreachable-from-start": 2,
    "dead-end-node-not-wired-to-end": 3,
}
_SEVERITY = {"fatal": 0, "error": 1, "warning": 2}


def _order_key(
    slug: str, finding: tuple[str, dict[str, Any]], severity: str, level: Level, doc: WorkflowIR
) -> tuple[Any, ...]:
    """Each section's own ordering rule for one finding, restated from the catalog (§0.3)."""
    condition, location = finding
    if slug == "graph-well-formed":
        if _P01_BLOCK[condition] == 0:  # DEC-12's key, resolvability read in the finding's level
            source = "__start__" if location["source"] == "START" else location["source"]
            own = {node.id for node in level.document.nodes} | {"__start__"}
            return (
                0,
                source not in own,
                _key(source),
                _key(location.get("label") or ""),
                _key(location["undefined_target"]),
            )
        return (_P01_BLOCK[condition], _key(location["node"]))
    if slug == "termination-witness":
        if location["kind"] == "cycle":  # D4: keyed by the guard source's whole SCC
            model = build_graph_model(doc, carry_unresolved_references=True)
            members = model.components.members_of(location["guard_edge"]["source"])
        else:
            members = tuple(location["nodes"])
        return (tuple(_key(member) for member in members), condition)
    if slug == "dataflow-completeness":
        return (_key(location["node"]), _key(location["key"]))
    if slug == "effect-safety":
        return (_SEVERITY[severity], _key(location["node"]), _key(condition))
    return (_key(location["node"]),)


def _ordered_ledger(
    slug: str, parts: Sequence[PropertyReport], levels: Sequence[Level], docs: Sequence[WorkflowIR]
) -> list[tuple[str, dict[str, Any]]]:
    """Every level's findings, merged and ordered once by the section's own key (§0.3)."""
    keyed = []
    for part, level, doc in zip(parts, levels, docs, strict=True):
        if part.result != "fail":
            continue
        failure = part.failure
        assert failure is not None
        severities = [failure.severity, *(c.severity for c in failure.co_failures or ())]
        for finding, severity in zip(_ledger(part), severities, strict=True):
            keyed.append((_order_key(slug, finding, severity, level, doc), finding))
    return [finding for _, finding in sorted(keyed, key=lambda item: item[0])]


def _p04_lists(report: PropertyReport) -> dict[str, tuple[str, ...]]:
    """The three report-level P-04 diagnostics, from whichever carrier the report has."""
    carrier: Any = report.witness if report.result == "pass" else report.failure
    return {
        member: tuple(getattr(carrier, member) or ())
        for member in ("outside_static_coverage", "contained_readers", "payload_readers")
    }


def _p02_notes(report: PropertyReport) -> list[Any]:
    """A P-02 report's notes, either carrier, without the census note."""
    carried = report.witness.notes if report.result == "pass" else report.failure.notes  # type: ignore[union-attr]
    return [note for note in carried or () if note.kind != "cycle-census-capped"]


def _composed_p02_notes(parts: Sequence[PropertyReport]) -> list[Any]:
    """Every level's Step-2 notes in evaluation order, then every level's Step-5 notes sorted
    once by their SCC's node tuple — the block-by-block reading this card takes."""
    step_two = [n for part in parts for n in _p02_notes(part) if n.severity != "warning"]
    step_five = [n for part in parts for n in _p02_notes(part) if n.severity == "warning"]
    return [
        *step_two,
        *sorted(step_five, key=lambda note: tuple(_key(v) for v in note.locations[0].nodes)),
    ]


def _assert_composition(slug: str, ir: WorkflowIR) -> None:
    """The composed report equals §0.3's composition of each level read as a document."""
    levels = document_levels(ir)
    composed = _report(slug, ir)
    docs = [_standalone(level, inherit=slug == "termination-witness") for level in levels]
    parts = [_report(slug, doc) for doc in docs]
    failing = [part for part in parts if part.result == "fail"]
    assert (composed.result == "fail") == bool(failing), to_json(composed)
    if slug == "termination-witness":
        assert _p02_notes(composed) == _composed_p02_notes(parts)
    if slug == "dataflow-completeness":
        lists = [_p04_lists(part) for part in parts]
        for member, carried in _p04_lists(composed).items():
            assert carried == _union([entry[member] for entry in lists]), member
    if failing:
        expected = _ordered_ledger(slug, parts, levels, docs)
        assert _ledger(composed) == expected
        if slug == "dataflow-completeness":
            primary = composed.failure
            assert primary is not None
            owner = next(p for p in failing if p.failure and p.failure.location == primary.location)
            for member in ("writers_on_other_paths", "downstream_writers"):
                assert getattr(primary, member) == getattr(owner.failure, member), member
        return
    witnesses = [_witness(part) for part in parts]
    merged = _witness(composed)
    if slug == "graph-well-formed":
        for member in (
            "reachable_from_start",
            "terminal_nodes",
            "dynamic_dependent",
            "contained_nodes",
        ):
            union = _union([getattr(w, member) or () for w in witnesses])
            assert (getattr(merged, member) or ()) == union, member
    elif slug == "dataflow-completeness":
        assert merged.coverage == tuple(
            sorted(
                (entry for w in witnesses for entry in w.coverage),
                key=lambda entry: (_key(entry.node), _key(entry.key)),
            )
        )
    elif slug == "effect-safety":
        assert merged.cycles == tuple(
            sorted((c for w in witnesses for c in w.cycles), key=lambda c: _key(c[0]))
        )
        assert merged.effects == tuple(
            sorted((r for w in witnesses for r in w.effects), key=lambda r: _key(r.node))
        )
    elif slug == "determinism-replay":
        assert merged.claims == tuple(
            sorted((c for w in witnesses for c in w.claims), key=lambda c: _key(c.node))
        )
    else:
        _assert_p02_composition(merged, witnesses, levels)


def _assert_p02_composition(
    merged: TerminationWitness, witnesses: list[TerminationWitness], levels: tuple[Level, ...]
) -> None:
    """P-02's sequences compose by rule (§0.3): inventory, certificate, census."""
    rank = {"a": 0, "c": 1, "b": 2}
    entries = [
        entry
        for witness, level in zip(witnesses, levels, strict=True)
        for entry in witness.inventory
        if not (entry.form == "b" and _inherited(level) is not None)
    ]
    assert merged.inventory == tuple(sorted(entries, key=lambda entry: rank[entry.form]))
    if len(levels) == 1:
        assert merged.certificate == witnesses[0].certificate
    else:
        inner = [v for w in witnesses for v in w.certificate if v not in ("START", "END")]
        assert merged.certificate == ("START", *inner, "END")
    censuses = [w.cycles for w in witnesses]
    if any(c is None for c in censuses) or sum(len(c.cycles) for c in censuses if c) > 16:
        assert merged.cycles is None
        assert [n.kind for n in merged.notes].count("cycle-census-capped") == 1
    else:
        cycles = [cycle for c in censuses if c for cycle in c.cycles]
        assert merged.cycles is not None
        assert merged.cycles.cycles == tuple(
            sorted(cycles, key=lambda cycle: (len(cycle), tuple(_key(v) for v in cycle)))
        )
        assert "cycle-census-capped" not in [n.kind for n in merged.notes]


_NESTED = settings(max_examples=150, deadline=None, suppress_health_check=[HealthCheck.too_slow])


@_NESTED
@given(nested_documents())
def test_the_partition_holds_on_every_nested_pass(ir: WorkflowIR) -> None:
    """Acceptance box 3, property-based: on every P-01 pass over a drawn nested document the
    partition covers each level's $V$ and the union of all of them."""
    assert len(document_levels(ir)) >= 2
    report = _report("graph-well-formed", ir)
    if report.result == "pass":
        _assert_partition(_witness(report), ir)


@_NESTED
@given(nested_documents(), st.sampled_from(SLUGS))
def test_every_property_composes_its_levels_as_documents(ir: WorkflowIR, slug: str) -> None:
    """§0.3 (DEC-39): "every section evaluates every level as it evaluates a document" and
    composes the levels by rule — checked against each level read alone."""
    _assert_composition(slug, ir)


@pytest.mark.parametrize("slug", SLUGS)
@pytest.mark.parametrize("name", ["builder-subgraph", "builder-subgraph-nested"])
def test_the_committed_subgraph_goldens_compose_their_levels(name: str, slug: str) -> None:
    """The two extraction-conformance goldens that expand a mounted graph, read as data."""
    _assert_composition(
        slug, load_json(WorkflowIR, (CONFORMANCE / f"{name}.canonical.json").read_bytes())
    )


# ── P-01 per level ───────────────────────────────────────────────────────────────────────


def test_p01_reports_an_orphan_inside_a_mounted_graph_at_its_full_path() -> None:
    """PD-104 §3.1's second measured shape: a mounted graph holding a node no edge reaches.
    Before this landing the parent passed; now the child's level fails at the child's id, and
    the same parent with the carrier left opaque still passes."""
    child = _level(
        nodes=[_node("book/search"), _node("book/confirm"), _node("book/stray")],
        edges=[_edge("book/search", "book/confirm")],
        entry="book/search",
        finish="book/confirm",
    )
    ir = _parent(child)
    report = _report("graph-well-formed", ir)
    assert [condition for condition, _ in _ledger(report)] == [
        "orphan-node",
        "node-unreachable-from-start",
        "dead-end-node-not-wired-to-end",
    ]
    assert set(_anchors(report)) == {"book/stray"}
    assert _report("graph-well-formed", _stripped(ir)).result == "pass"


def test_p01_resolves_a_child_reference_against_the_child_level_only() -> None:
    """§0.3: every id reference written in a level resolves against that level's ``nodes[]`` —
    a child edge naming the enclosing level's node is the child's condition-(iv) finding."""
    child = _level(
        nodes=[_node("book/search")],
        edges=[_edge("book/search", "plan")],
        entry="book/search",
        finish="book/search",
    )
    report = _report("graph-well-formed", _parent(child))
    assert _ledger(report) == [
        (
            "edge-target-undefined",
            {"kind": "edge", "source": "book/search", "undefined_target": "plan"},
        )
    ]


def test_p01_orders_the_merged_findings_once_across_levels() -> None:
    """§0.3: the (iv)→(iii)→(i)→(ii) grouping and each block's comparator applied once over
    every level's findings — a child's (iv) before the top level's (iii), and within a block the
    ledger order over full-path ids, never level by level."""
    child = _level(
        nodes=[_node("a/one"), _node("a/two")],
        edges=[_edge("a/one", "ghost")],
        entry="a/one",
        finish="a/one",
    )
    ir = _doc(
        nodes=[_node("a", subgraph=child), _node("z_orphan"), _node("b_orphan")],
        edges=[],
        entry="a",
        finish="a",
    )
    report = _report("graph-well-formed", ir)
    conditions = [condition for condition, _ in _ledger(report)]
    assert conditions[0] == "edge-target-undefined"
    orphans = [
        anchor
        for (condition, _), anchor in zip(_ledger(report), _anchors(report), strict=True)
        if condition == "orphan-node"
    ]
    assert orphans == ["a/two", "b_orphan", "z_orphan"]


def test_p01_lists_a_childs_members_while_its_carrier_is_dynamic_dependent_above() -> None:
    """§0.3: a child's membership states the fact for its own level — so its nodes are
    ``reachable_from_start`` while the carrier itself is ``dynamic_dependent`` above."""
    child = _level(nodes=[_node("job/run")], edges=[], entry="job/run", finish="job/run")
    ir = _doc(
        nodes=[_node("plan"), _node("job", subgraph=child)],
        edges=[_dynamic("plan")],
        entry="plan",
        finish=["plan", "job"],
    )
    witness = _witness(_report("graph-well-formed", ir))
    assert witness.dynamic_dependent == ("job",)
    assert witness.reachable_from_start == ("job/run", "plan")
    _assert_partition(witness, ir)


def test_p01_reads_containment_within_each_level_only() -> None:
    """§0.3 (DEC-39): a child of a ``subgraph`` is never *contained* in the enclosing level's
    sense, while an LCEL fragment mounted inside a child is contained at the child's level."""
    child = _level(
        nodes=[_node("book/chain"), _node("book/chain/%seq[0]"), _node("book/chain/%seq[1]")],
        edges=[_edge("book/chain/%seq[0]", "book/chain/%seq[1]")],
        entry="book/chain",
        finish="book/chain",
    )
    witness = _witness(_report("graph-well-formed", _parent(child)))
    assert witness.contained_nodes == ("book/chain/%seq[0]", "book/chain/%seq[1]")
    assert witness.reachable_from_start == ("book", "book/chain", "plan")


def test_p01_leaves_the_carriers_own_verdict_to_its_own_level() -> None:
    """§0.3: the carrier is one vertex of its own level whose own verdict its interior never
    changes — a defective interior adds findings at child ids only, and a top-level defect is
    reported exactly as with the carrier opaque."""
    child = _level(
        nodes=[_node("book/a"), _node("book/b")], edges=[], entry="book/a", finish="book/a"
    )
    ir = _doc(
        nodes=[_node("plan"), _node("book", subgraph=child)],
        edges=[],
        entry="plan",
        finish="plan",
    )
    composed = _ledger(_report("graph-well-formed", ir))
    opaque = _ledger(_report("graph-well-formed", _stripped(ir)))
    assert [
        finding for finding in composed if not str(finding[1].get("node", "")).startswith("book/")
    ] == opaque
    assert {finding[1]["node"] for finding in composed if finding not in opaque} == {"book/b"}


# ── P-02 per level ───────────────────────────────────────────────────────────────────────


def test_p02_fails_a_mounted_graphs_loop_declaring_no_bound_at_its_own_level() -> None:
    """PD-104 §3.1's first measured shape: a mounted graph whose loop declares no bound. The
    parent passed before; now the child's SCC is reported under full-path ids, and the same
    parent with the carrier opaque still passes."""
    ir = _parent(_loop_child("book"))
    report = _report("termination-witness", ir)
    ((condition, location),) = _ledger(report)
    assert condition == "cycle-without-termination-witness"
    assert location["nodes"] == ["book/check", "book/work"]
    assert "blanket_only" not in location
    assert _report("termination-witness", _stripped(ir)).result == "pass"


def test_p02_a_level_declaring_none_reads_the_nearest_enclosing_declaration() -> None:
    """§0.3's form-(b) declaration-scope rule (T-W-SPEC §2.2): the top level's justified limit
    is the child's witness — a pass with the WARNING-grade note at the child's SCC, the (b)
    entry listed once, at the level that declares it — and a strict gate promotes the note."""
    ir = _parent(_loop_child("book"), runtime=_limit(25, "a booking needs at most a few laps"))
    report = _report("termination-witness", ir)
    witness = _witness(report)
    assert [entry.form for entry in witness.inventory] == ["b"]
    (note,) = witness.notes
    assert note.kind == "scc-covered-only-by-recursion-limit" and note.severity == "warning"
    assert note.locations is not None
    (location,) = note.locations
    assert to_data(location)["nodes"] == ["book/check", "book/work"]
    assert to_data(location)["blanket_only"] is True
    assert [promotion.location.nodes for promotion in strict_promotions(report)] == [
        ("book/check", "book/work")
    ]


def test_p02_a_levels_own_declaration_is_read_before_an_enclosing_one() -> None:
    """The nearer declaration is the one read (§0.3): the child's own unjustified limit is no
    witness, even beneath a justified one — the child fails and carries its own note."""
    child = _loop_child("book", runtime=_limit(9, ""))
    ir = _parent(child, runtime=_limit(25, "justified above"))
    report = _report("termination-witness", ir)
    assert [condition for condition, _ in _ledger(report)] == ["cycle-without-termination-witness"]
    assert report.failure is not None
    assert [note.kind for note in report.failure.notes or ()] == [
        "recursion-limit-without-justification"
    ]


def test_p02_a_grandchild_inherits_through_a_level_that_declares_nothing() -> None:
    """A declaration covers every level beneath it that declares none, at any depth."""
    middle = _level(
        nodes=[_node("book/inner", subgraph=_loop_child("book/inner"))],
        edges=[],
        entry="book/inner",
        finish="book/inner",
    )
    ir = _parent(middle, runtime=_limit(30, "declared once, at the top"))
    witness = _witness(_report("termination-witness", ir))
    assert [entry.form for entry in witness.inventory] == ["b"]
    assert [note.kind for note in witness.notes] == ["scc-covered-only-by-recursion-limit"]


def test_p02_a_childs_declaration_does_not_flow_up() -> None:
    """A declaration is declared for its level and the levels beneath it — never above: a top
    level loop beside a child that declares a justified limit is still unwitnessed."""
    child = _level(
        nodes=[_node("book/only")],
        edges=[],
        entry="book/only",
        finish="book/only",
        runtime=_limit(5, "the child's own budget"),
    )
    ir = _doc(
        nodes=[_node("plan"), _node("book", subgraph=child)],
        edges=[
            _edge("plan", "book"),
            _router("book", "decide(state)", {"again": "plan", "done": "END"}),
        ],
        entry="plan",
        finish=[],
    )
    report = _report("termination-witness", ir)
    ((condition, location),) = _ledger(report)
    assert condition == "cycle-without-termination-witness" and location["nodes"] == [
        "book",
        "plan",
    ]


def test_p02_composes_the_certificate_with_the_sentinels_written_once() -> None:
    """§0.3: over more than one level the certificate is ``"START"`` first, each level's residual
    in its own order with levels in evaluation order, ``"END"`` last."""
    child = _level(
        nodes=[_node("book/search"), _node("book/confirm")],
        edges=[_edge("book/search", "book/confirm")],
        entry="book/search",
        finish="book/confirm",
    )
    witness = _witness(_report("termination-witness", _parent(child)))
    assert witness.certificate == ("START", "plan", "book", "book/search", "book/confirm", "END")


def test_p02_keeps_a_one_level_certificate_exactly_as_it_was() -> None:
    """One level: the certificate is the level's own Kahn order, sentinels where it puts them —
    vector 12's empty ``finish`` leaves END with no in-edge, so END comes first, as before."""
    ir = _ir_of("12-barriers-down-project", "canonical")
    assert len(document_levels(ir)) == 1
    assert _witness(_report("termination-witness", ir)).certificate[0] == "END"


def _self_loops(carrier: str, count: int) -> dict[str, Any]:
    """A child level of ``count`` guarded self-loops — each node its own witnessed cycle."""
    ids = [f"{carrier}/n{index:02d}" for index in range(count)]
    return _level(
        nodes=[_node(node_id) for node_id in ids],
        edges=[
            _router(node_id, "'again' if steps < 3 else 'done'", {"again": node_id, "done": "END"})
            for node_id in ids
        ],
        entry=ids,
        finish=[],
        state={"steps": "int"},
    )


def test_p02_presents_the_census_while_the_total_over_levels_is_within_the_cap() -> None:
    """§0.3: the census is present iff every level's is exhaustive and their total is ≤ B."""
    ir = _doc(
        nodes=[_node("a", subgraph=_self_loops("a", 8)), _node("b", subgraph=_self_loops("b", 8))],
        edges=[_edge("a", "b")],
        entry="a",
        finish="b",
    )
    witness = _witness(_report("termination-witness", ir))
    assert witness.cycles is not None and len(witness.cycles.cycles) == 16
    assert witness.cycles.cycles[0] == ("a/n00",)
    assert "cycle-census-capped" not in [note.kind for note in witness.notes]


def test_p02_caps_the_census_once_when_the_total_over_levels_exceeds_the_cap() -> None:
    """Two levels of nine cycles each: each level alone is within B = 16, the total is not —
    the census is omitted with exactly one ``cycle-census-capped`` note."""
    ir = _doc(
        nodes=[_node("a", subgraph=_self_loops("a", 9)), _node("b", subgraph=_self_loops("b", 9))],
        edges=[_edge("a", "b")],
        entry="a",
        finish="b",
    )
    witness = _witness(_report("termination-witness", ir))
    assert witness.cycles is None
    assert [note.kind for note in witness.notes] == ["cycle-census-capped"]


def _managed_loop(*, guarded: bool) -> WorkflowIR:
    condition = "'again' if remaining_steps > 2 else 'done'" if guarded else "decide(state)"
    return _doc(
        nodes=[_node("work"), _node("check")],
        edges=[
            _edge("work", "check"),
            _router("check", condition, {"again": "work", "done": "END"}),
        ],
        entry="work",
        finish=[],
        state={"remaining_steps": {"type": "int", "managed": True}},
    )


def test_p02_a_guarded_managed_int_is_a_form_a_witness() -> None:
    """§2.3's ``state`` row (DEC-40): a managed ``int`` key is a candidate counter key under
    exactly the tests any Σ key meets — a recognized guard over it with a wired exit discharges."""
    witness = _witness(_report("termination-witness", _managed_loop(guarded=True)))
    (entry,) = witness.inventory
    assert entry.form == "a"
    assert to_data(entry)["source"]["counter_key"] == "remaining_steps"


def test_p02_the_managed_flag_alone_is_no_witness() -> None:
    """The flag contributes no witness of any form and is never form (b) (T-W-SPEC §2.1): a
    managed key that no guard names leaves the loop unwitnessed."""
    report = _report("termination-witness", _managed_loop(guarded=False))
    assert [condition for condition, _ in _ledger(report)] == ["cycle-without-termination-witness"]


def test_p02_orders_the_merged_findings_by_the_anchor_scc_once() -> None:
    """§2.3's merged key (the anchor SCC's sorted node tuple, then the condition) over every
    level's findings at once: the child's SCC ``a/…`` sorts before the top level's ``b``/``z``."""
    ir = _doc(
        nodes=[_node("a", subgraph=_loop_child("a")), _node("b"), _node("z")],
        edges=[
            _edge("a", "b"),
            _edge("b", "z"),
            _router("z", "decide(state)", {"again": "b", "done": "END"}),
        ],
        entry="a",
        finish=[],
    )
    report = _report("termination-witness", ir)
    assert [location["nodes"] for _, location in _ledger(report)] == [
        ["a/check", "a/work"],
        ["b", "z"],
    ]


# ── P-04 per level ───────────────────────────────────────────────────────────────────────


def test_p04_a_childs_reader_is_decided_over_the_childs_own_writers_and_sigma() -> None:
    """§0.3: two Σ entries of one name at two levels are two keys, and nothing is inferred
    across levels — the top level's writer of ``query`` covers no child read of ``query``."""
    child = _level(
        nodes=[_node("book/search", input=["query"])],
        edges=[],
        entry="book/search",
        finish="book/search",
        state={"query": "str"},
    )
    ir = _doc(
        nodes=[_node("plan", output=["query"]), _node("book", subgraph=child, input=["query"])],
        edges=[_edge("plan", "book")],
        entry="plan",
        finish="book",
        state={"query": "str"},
    )
    report = _report("dataflow-completeness", ir)
    assert _ledger(report) == [
        (
            "read-key-never-written-on-path",
            {
                "kind": "state-key",
                "key": "query",
                "node": "book/search",
                "path": ["START", "book/search"],
            },
        )
    ]


def test_p04_a_childs_optional_key_is_written_at_the_childs_start() -> None:
    """A child level's $I_0$ is its own ``optional`` flags (§0.3): covered, ``satisfied_by``
    START — and the carrier's own read is decided at the top level, never by its interior."""
    child = _level(
        nodes=[_node("book/search", input=["query"])],
        edges=[],
        entry="book/search",
        finish="book/search",
        state={"query": {"type": "str", "optional": True}},
    )
    ir = _doc(
        nodes=[_node("plan", output=["query"]), _node("book", subgraph=child, input=["query"])],
        edges=[_edge("plan", "book")],
        entry="plan",
        finish="book",
        state={"query": "str"},
    )
    coverage = {
        (entry.node, entry.key): entry.satisfied_by
        for entry in _witness(_report("dataflow-completeness", ir)).coverage
    }
    assert coverage == {("book", "query"): ("plan",), ("book/search", "query"): ("START",)}


def _managed_reader(*, writer: bool) -> WorkflowIR:
    nodes = [_node("agent", input=["remaining_steps"]), _node("tools")]
    if writer:
        nodes = [_node("seed", output=["remaining_steps"]), *nodes]
    edges = [_edge("agent", "tools")] + ([_edge("seed", "agent")] if writer else [])
    return _doc(
        nodes=nodes,
        edges=edges,
        entry="seed" if writer else "agent",
        finish="tools",
        state={"remaining_steps": {"type": "int", "managed": True}},
    )


def test_p04_a_managed_key_is_in_the_start_written_set() -> None:
    """§4.2/§4.4 Step 1 (DEC-40): a managed key is in $I_0$ whatever the ``output`` lists say —
    covered on every path, ``satisfied_by`` START."""
    (entry,) = _witness(_report("dataflow-completeness", _managed_reader(writer=False))).coverage
    assert (entry.node, entry.key, entry.satisfied_by) == ("agent", "remaining_steps", ("START",))


def test_p04_a_declared_writer_of_a_managed_key_rides_beside_start() -> None:
    """§4.4 Step 1 is otherwise untouched: ``writes(v)`` reads ``output`` as declared, so a
    declared upstream writer of a managed key rides ``satisfied_by`` beside START, as an
    upstream writer of a graph input does."""
    (entry,) = _witness(_report("dataflow-completeness", _managed_reader(writer=True))).coverage
    assert entry.satisfied_by == ("START", "seed")


def test_p04_the_same_key_unflagged_is_not_written_at_start() -> None:
    """The control: the same read of a key carrying no flag has no writer on its path."""
    ir = _doc(
        nodes=[_node("agent", input=["remaining_steps"]), _node("tools")],
        edges=[_edge("agent", "tools")],
        entry="agent",
        finish="tools",
        state={"remaining_steps": "int"},
    )
    assert [c for c, _ in _ledger(_report("dataflow-completeness", ir))] == [
        "read-key-never-written-on-path"
    ]


def _fan_in(*, barriers: bool) -> WorkflowIR:
    """``plan`` fans out by ``send`` to ``hotels`` and wires ``flights``; both feed ``merge``,
    which reads ``quote`` that only ``hotels`` writes — a barrier group on ``merge`` or not."""
    return _doc(
        nodes=[
            _node("plan"),
            _node(
                "hotels",
                output=["quote"],
                effect=["billable"],
                retry_policy={"max_attempts": 2, "retry_on": ["Timeout"]},
            ),
            _node("flights"),
            _node("merge", barriers=[["flights", "hotels"]] if barriers else None, input=["quote"]),
        ],
        edges=[
            _edge("plan", "hotels", "send"),
            _edge("plan", "flights"),
            _edge("hotels", "merge"),
            _edge("flights", "merge"),
        ],
        entry="plan",
        finish="merge",
        state={"quote": "str"},
    )


def test_p04_a_barrier_target_is_still_quantified_per_in_edge() -> None:
    """§4.2 "Barrier targets" (DEC-40): the member is not read, so a read written by only some
    members of a group is reported as before — the report with ``barriers`` equals the report
    without, beside the ``send`` fan-in that feeds the group."""
    with_barrier = _report("dataflow-completeness", _fan_in(barriers=True))
    assert with_barrier == _report("dataflow-completeness", _fan_in(barriers=False))
    ((condition, location),) = _ledger(with_barrier)
    assert condition == "read-key-never-written-on-path"
    assert location["node"] == "merge" and location["path"] == ["START", "plan", "flights", "merge"]


def test_p04_unions_the_coverage_cost_diagnostics_over_levels() -> None:
    """``contained_readers`` and ``outside_static_coverage`` are each the union over levels:
    a child level's contained reader and a child level's dynamic-dependent reader are named."""
    child = _level(
        nodes=[
            _node("book/route"),
            _node("book/late", input=["k"]),
            _node("book/frag"),
            _node("book/frag/%seq[0]", input=["k"]),
        ],
        edges=[_dynamic("book/route")],
        entry=["book/route", "book/frag"],
        finish=["book/route", "book/frag"],
        state={"k": "str"},
    )
    ir = _parent(child)
    witness = _witness(_report("dataflow-completeness", ir))
    assert witness.contained_readers == ("book/frag/%seq[0]",)
    assert witness.outside_static_coverage == ("book/late",)


# ── P-06 per level ───────────────────────────────────────────────────────────────────────


def _effect_child(carrier: str, *, hook: str | None) -> dict[str, Any]:
    pay, check = f"{carrier}/pay", f"{carrier}/check"
    annotations: dict[str, Any] = {"effect": ["billable"]}
    if hook is not None:
        annotations["compensation"] = {"hook": hook}
    return _level(
        nodes=[_node(pay, **annotations), _node(check), _node(f"{carrier}/refund")],
        edges=[
            _edge(pay, check),
            _router(check, "decide(state)", {"again": pay, "done": f"{carrier}/refund"}),
        ],
        entry=pay,
        finish=f"{carrier}/refund",
    )


def test_p06_flags_an_unprotected_effect_in_a_childs_cycle_at_its_full_path() -> None:
    report = _report("effect-safety", _parent(_effect_child("book", hook=None)))
    ((condition, location),) = _ledger(report)
    assert condition == "unprotected-effect-in-retry-region"
    assert location["node"] == "book/pay"


def test_p06_resolves_a_compensation_hook_within_its_own_level() -> None:
    """§0.3: a ``compensation.hook`` resolves against its level's ``nodes[]`` — a child's hook on
    a child node protects; a child's hook naming the enclosing level's node binds nothing and
    rides as ``dangling_compensation_hook`` evidence."""
    protected = _witness(
        _report("effect-safety", _parent(_effect_child("book", hook="book/refund")))
    )
    (record,) = protected.effects
    assert (record.node, record.protection, record.hook) == (
        "book/pay",
        "compensation_hook",
        "book/refund",
    )
    dangling = _report("effect-safety", _parent(_effect_child("book", hook="plan")))
    ((_, location),) = _ledger(dangling)
    assert location["dangling_compensation_hook"] == "plan"


def test_p06_attributes_no_carrier_region_to_the_childs_nodes() -> None:
    """§0.3's first recorded coverage cost: a carrier's retry region re-runs its interior, which
    no level's P-06 attributes to the child's nodes — the child's trigger node, acyclic in its own
    level, is ``none_required``; the carrier is classified by its own annotations."""
    child = _level(
        nodes=[_node("book/pay", effect=["irreversible"])],
        edges=[],
        entry="book/pay",
        finish="book/pay",
    )
    ir = _doc(
        nodes=[
            _node("plan"),
            _node(
                "book",
                subgraph=child,
                effect=["billable"],
                retry_policy={"max_attempts": 3, "retry_on": ["Timeout"]},
                idempotent={"key": "order"},
                input=["order"],
            ),
        ],
        edges=[_edge("plan", "book")],
        entry="plan",
        finish="book",
        state={"order": "str"},
    )
    effects = {record.node: record for record in _witness(_report("effect-safety", ir)).effects}
    assert effects["book"].region == "retry" and effects["book"].protection == "idempotency_key"
    assert (
        effects["book/pay"].region == "acyclic"
        and effects["book/pay"].protection == "none_required"
    )


def test_p06_a_barrier_target_beside_a_send_fan_in_reads_as_without_it() -> None:
    """§0.3 (DEC-40): the target's regions, anchor and ``fanout`` evidence are what they are
    without the member — the report with ``barriers`` equals the report without."""
    assert _report("effect-safety", _fan_in(barriers=True)) == _report(
        "effect-safety", _fan_in(barriers=False)
    )


def test_p06_orders_the_merged_findings_once_by_phase_five() -> None:
    """Phase 5's ``(severity, node, condition)`` over every level's findings: a child's FATAL
    precedes a top-level ERROR, whatever level each came from."""
    child = _level(
        nodes=[_node("z/charge", effect=["irreversible"], idempotent=True)],
        edges=[],
        entry="z/charge",
        finish="z/charge",
    )
    ir = _doc(
        nodes=[
            _node("a", effect=["billable"], retry_policy={"max_attempts": 2, "retry_on": ["E"]}),
            _node("z", subgraph=child),
        ],
        edges=[_edge("a", "z")],
        entry="a",
        finish="z",
    )
    report = _report("effect-safety", ir)
    assert [(c, loc["node"]) for c, loc in _ledger(report)] == [
        ("irreversible-with-keyless-idempotent", "z/charge"),
        ("unprotected-effect-in-retry-region", "a"),
    ]


# ── P-08 per level ───────────────────────────────────────────────────────────────────────


def test_p08_checks_a_claim_declared_inside_a_mounted_graph() -> None:
    child = _level(
        nodes=[_node("book/ask", deterministic=True, effect=["external"])],
        edges=[],
        entry="book/ask",
        finish="book/ask",
    )
    ir = _doc(
        nodes=[_node("plan", deterministic=True), _node("book", subgraph=child)],
        edges=[_edge("plan", "book")],
        entry="plan",
        finish="book",
    )
    report = _report("determinism-replay", ir)
    assert [(c, loc["node"]) for c, loc in _ledger(report)] == [
        ("deterministic-llm-seed-unpinned", "book/ask")
    ]


def test_p02_a_nearer_unjustified_declaration_shadows_a_farther_justified_one() -> None:
    """Three levels: a justified limit at the top, an unjustified one in the middle, a loop
    declaring none at the bottom. The bottom reads the nearest declaration — the middle's, which
    is no witness — so its loop fails, and the middle's note is the one note (§0.3)."""
    bottom = _loop_child("mid/low")
    middle = _level(
        nodes=[_node("mid/low", subgraph=bottom)],
        edges=[],
        entry="mid/low",
        finish="mid/low",
        runtime=_limit(9, ""),
    )
    ir = _doc(
        nodes=[_node("mid", subgraph=middle)],
        edges=[],
        entry="mid",
        finish="mid",
        runtime=_limit(30, "justified at the top"),
    )
    report = _report("termination-witness", ir)
    ((condition, location),) = _ledger(report)
    assert condition == "cycle-without-termination-witness"
    assert location["nodes"] == ["mid/low/check", "mid/low/work"]
    assert report.failure is not None
    assert [n.kind for n in report.failure.notes or ()] == ["recursion-limit-without-justification"]


def test_p02_promotes_blanket_notes_in_the_merged_order_across_levels() -> None:
    """PD-111: a level's blanket notes are sorted once over every level by node tuple, so a
    strict gate promotes a child's ``a/…`` cycle before the top level's ``x↔y``."""
    ir = _doc(
        nodes=[_node("x"), _node("y"), _node("a", subgraph=_loop_child("a"))],
        edges=[_edge("x", "y"), _router("y", "decide(state)", {"again": "x", "on": "a"})],
        entry="x",
        finish=[],
        runtime=_limit(20, "two short loops"),
    )
    report = _report("termination-witness", ir)
    assert report.result == "pass"
    assert [p.location.nodes for p in strict_promotions(report)] == [
        ("a/check", "a/work"),
        ("x", "y"),
    ]


def test_p02_lists_the_inventory_by_form_then_by_level() -> None:
    """PD-111: the inventory's union is ordered by form, then by level in evaluation order —
    a top-level ``b`` before a child's ``a/x``, each a variant-carrying self-loop."""

    def self_loop(node_id: str) -> dict[str, Any]:
        return _router(node_id, "decide(state)", {"again": node_id, "done": "END"})

    variant = {"key": "left", "measure": "left"}
    child = _level(
        nodes=[_node("a/x", variant=variant)],
        edges=[self_loop("a/x")],
        entry="a/x",
        finish=[],
        state={"left": "int"},
    )
    ir = _doc(
        nodes=[_node("b", variant=variant), _node("a", subgraph=child)],
        edges=[self_loop("b"), _edge("a", "b")],
        entry=["b", "a"],
        finish=[],
        state={"left": "int"},
    )
    witness = _witness(_report("termination-witness", ir))
    assert [(e.form, to_data(e)["element"]["node"]) for e in witness.inventory] == [
        ("c", "b"),
        ("c", "a/x"),
    ]


def test_p01_a_dangling_entry_at_two_levels_is_two_records_as_found() -> None:
    """PD-112 (filed, not ruled): an unresolved ``entry`` member is anchored at ``START``
    (DEC-12), which names no level, so the same dangling id at two levels gives two identical
    records — the anchors as DEC-12 writes them, per level."""
    child = _level(nodes=[_node("c/x")], edges=[], entry="ghost", finish="c/x")
    ir = _doc(
        nodes=[_node("plan"), _node("c", subgraph=child)],
        edges=[_edge("plan", "c")],
        entry=["plan", "ghost"],
        finish="c",
    )
    ledger = _ledger(_report("graph-well-formed", ir))
    dangling = {"kind": "edge", "source": "START", "undefined_target": "ghost"}
    assert ledger[:2] == [("edge-target-undefined", dangling)] * 2


def test_p01_a_child_finish_naming_the_level_above_is_that_levels_finding() -> None:
    """A child ``finish`` naming a top-level node resolves against the child's level only, and
    DEC-12 anchors a ``finish`` reference at the string itself."""
    child = _level(nodes=[_node("c/x")], edges=[], entry="c/x", finish=["c/x", "plan"])
    ir = _doc(
        nodes=[_node("plan"), _node("c", subgraph=child)],
        edges=[_edge("plan", "c")],
        entry="plan",
        finish="c",
    )
    assert _ledger(_report("graph-well-formed", ir)) == [
        ("edge-target-undefined", {"kind": "edge", "source": "plan", "undefined_target": "plan"})
    ]


def test_p04_interleaves_findings_of_two_levels_by_node_then_key() -> None:
    """§0.3: P-04's order applied once over every level — ``a`` (top), ``m/x`` (child), ``z``
    (top) — never the top level's findings first."""
    child = _level(
        nodes=[_node("m/x", input=["k"])],
        edges=[],
        entry="m/x",
        finish="m/x",
        state={"k": "str"},
    )
    ir = _doc(
        nodes=[_node("a", input=["k"]), _node("m", subgraph=child), _node("z", input=["k"])],
        edges=[_edge("a", "m"), _edge("m", "z")],
        entry="a",
        finish="z",
        state={"k": "str"},
    )
    assert [loc["node"] for _, loc in _ledger(_report("dataflow-completeness", ir))] == [
        "a",
        "m/x",
        "z",
    ]


def test_p08_interleaves_findings_of_two_levels_in_canonical_order() -> None:
    """P-08's canonical node order over every level's nodes at once."""
    claim: dict[str, Any] = {"deterministic": True, "effect": ["external"]}
    child = _level(nodes=[_node("m/x", **claim)], edges=[], entry="m/x", finish="m/x")
    ir = _doc(
        nodes=[_node("a", **claim), _node("m", subgraph=child), _node("z", **claim)],
        edges=[_edge("a", "m"), _edge("m", "z")],
        entry="a",
        finish="z",
    )
    assert [loc["node"] for _, loc in _ledger(_report("determinism-replay", ir))] == [
        "a",
        "m/x",
        "z",
    ]


# ── verify() over a mounted graph ────────────────────────────────────────────────────────


@pytest.mark.parametrize("strict", [False, True])
def test_verify_fails_the_two_mounted_shapes_pd_104_measured_passing(strict: bool) -> None:
    """PD-104 §3.1, measured at EX-21's landing: a parent mounting a graph whose loop declares no
    bound, and one mounting a graph holding a node no edge reaches, each exited 0. Each now exits
    1 — plain and under strict — while the same parents with the carrier opaque exit 0."""
    policy = RunPolicy(strict=StrictPolicy(mode="all")) if strict else None
    stray = _level(
        nodes=[_node("book/search"), _node("book/stray")],
        edges=[],
        entry="book/search",
        finish="book/search",
    )
    for ir in (_parent(_loop_child("book")), _parent(stray)):
        report = verify(ir, policy)
        assert report.gate.exit_code == 1, to_json(report)
        assert report.subject is not None and report.subject.ir_version == "1.2"
        assert RunReport.model_validate_json(to_json(report)) == report
        assert verify(_stripped(ir), policy).gate.exit_code == 0


def test_best_effort_is_keyed_on_p01s_one_outcome_over_every_level() -> None:
    """§0.3: a level's P-01-clean precondition is its own; ``best_effort`` (REPORT-FORMAT-SPEC
    §1.3) is keyed on P-01's one outcome over every level — a child-only P-01 FATAL qualifies
    the run's topology-consuming reports."""
    stray = _level(
        nodes=[_node("book/a"), _node("book/b")], edges=[], entry="book/a", finish="book/a"
    )
    assert verify(_parent(stray)).best_effort == TOPOLOGY_SLUGS
    assert verify(_stripped(_parent(stray))).best_effort == ()


def test_the_committed_subgraph_goldens_are_read_at_every_level() -> None:
    """The extraction goldens that expand a mounted graph (data): the child's nodes are in the
    P-01 witness, and ``builder-subgraph``'s child-declared limit is one (b) entry."""
    ir = load_json(WorkflowIR, (CONFORMANCE / "builder-subgraph.canonical.json").read_bytes())
    p01 = _witness(_report("graph-well-formed", ir))
    assert {"book/search", "book/choose%2Fconfirm"} <= set(p01.reachable_from_start)
    _assert_partition(p01, ir)
    p02 = _witness(_report("termination-witness", ir))
    assert [to_data(entry)["source"] for entry in p02.inventory] == [
        {"recursion_limit": {"value": 6, "justification": "two legs, three tries each"}}
    ]


# ── Nothing else moved ───────────────────────────────────────────────────────────────────


def test_no_condition_id_was_added() -> None:
    """The two DECs add no condition (§0.4 unchanged); every finding above is an existing ID."""
    assert EMITTABLE_CONDITION_IDS == (
        "node-unreachable-from-start",
        "dead-end-node-not-wired-to-end",
        "path-map-target-undefined",
        "cycle-without-termination-witness",
        "counter-guard-without-exit-edge",
        "read-key-never-written-on-path",
        "unprotected-effect-in-cycle",
        "unprotected-effect-in-retry-region",
        "irreversible-with-keyless-idempotent",
        "deterministic-llm-seed-unpinned",
        "deterministic-llm-temperature-unpinned",
        "orphan-node",
        "edge-target-undefined",
    )
    assert [entry.id for entry in conditions_for("termination-witness")] == [
        "cycle-without-termination-witness",
        "counter-guard-without-exit-edge",
    ]


def _without_prose(node: Any) -> Any:
    """A JSON schema with every ``description`` removed — members, types and defaults kept."""
    if isinstance(node, dict):
        return {key: _without_prose(value) for key, value in node.items() if key != "description"}
    if isinstance(node, list):
        return [_without_prose(value) for value in node]
    return node


def _schema_digest(model: type[BaseModel], *, report_format: str | None = None) -> str:
    """SHA-256 of a model's JSON schema with its prose (docstring-borne descriptions) removed.

    ``report_format``, when given, is put in place of the run report's ``report_format``
    literal before the digest is taken: the one member CLI-25 moved after this card landed.
    """
    schema = _without_prose(model.model_json_schema())
    if report_format is not None:
        member = schema["properties"]["report_format"]
        assert member == {"const": REPORT_FORMAT, "title": "Report Format", "type": "string"}
        member["const"] = report_format
    text = json.dumps(schema, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_no_envelope_member_moved_and_report_format_is_unchanged() -> None:
    """Acceptance box 4, asserted rather than assumed: DEC-39 §4 ("no ``report_format`` row
    (asserted, not assumed)") and DEC-40 §4 ("no ``report_format`` row") — the run report's and
    the property report's JSON schemas, every member, type, default and requiredness of the whole
    model family, are the ones this card started from (the digests were measured on the source
    tree before this card's change; only docstrings, which a schema carries as descriptions, were
    edited), and this card left the stamp at ``1.4``. The release's row for ``Subject.ir_version``
    admitting ``"1.2"`` was CLI-25's, which moved the ``report_format`` literal to ``1.5`` and no
    other member (``tests/verify/test_report_format_census.py``), so the run report's digest is
    taken here with that one literal read as this card left it — and still says what this card
    moved: nothing."""
    assert _schema_digest(RunReport, report_format="1.4") == (
        "ac2a6c5e7238820e3dd61aaeb70be66136125b1fc13e473f0437d1d54a5fd7f3"
    )
    assert _schema_digest(PropertyReport) == (
        "ca83e3535159a0354eeb5ad5bd1c4c0f4db395602b30453c4265f4324e645225"
    )
    assert tuple(WellFormednessWitness.model_fields) == (
        "kind",
        "reachable_from_start",
        "terminal_nodes",
        "orphan_nodes",
        "unresolved_targets",
        "dynamic_dependent",
        "contained_nodes",
    )
    assert tuple(TerminationWitness.model_fields) == (
        "kind",
        "inventory",
        "certificate",
        "notes",
        "cycles",
    )
    assert tuple(DataflowWitness.model_fields) == (
        "kind",
        "coverage",
        "outside_static_coverage",
        "contained_readers",
        "payload_readers",
    )
    assert tuple(EffectSafetyWitness.model_fields) == ("kind", "cycles", "effects")
