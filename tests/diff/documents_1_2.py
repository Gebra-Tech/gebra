"""ir 1.2 documents for card SD-15's tests — constructed pairs and generated ones.

Shared by ``tests/diff/``, ``tests/snapshot/``, ``tests/lineage/`` and ``tests/audit/``, so the
four surfaces are held to one set of documents:

* :func:`mounted` — a hand-built 1.2 document with one mounted child (``book``), the shape
  PD-104 §3.2 measured, and the knobs the constructed tests turn: an edit inside the child, a
  barrier, a codomain, a managed Σ entry, a grandchild.
* :func:`restamped_floor` — a document down-projected to a floor and stamped at its own floor:
  the older document of a format-migration pair, as IR-SPEC §8 defines the pair's comparison.
* :func:`documents_1_2` — a generated 1.2 document: a ``diff_irs()`` draw for the top level,
  one or two of its nodes carrying a child (each child another draw under the carrier's
  prefix, one maybe nesting a grandchild), and optionally a barrier, a codomain and a managed
  Σ entry at the top level.
* :func:`migration_pairs` — ``(older, edited, newer)``: two ``diff_irs()`` draws ``older``
  and ``edited`` at ``"1.0"``, and ``newer`` = ``edited`` with ir 1.2 constructs added such
  that its down-projection to ``"1.0"`` is ``edited`` byte for byte (asserted when drawn). So
  ``older → newer`` is a format migration whose residual is ``older → edited`` — the edit a
  1.0 pair would classify — and a pure one when the two draws are one document.

Everything here is pure data (WA-07): strategies build IR models.
"""

from __future__ import annotations

import copy
import json
from typing import TYPE_CHECKING, Any, Final, cast

from hypothesis import assume
from hypothesis import strategies as st

from gebra.ir import WorkflowIR
from gebra.ir.canonical import canonical_bytes
from gebra.ir.models import down_project, lowest_ir_version
from tests.diff.strategies import diff_irs

if TYPE_CHECKING:
    from gebra.ir.models import IrVersion

__all__ = [
    "documents_1_2",
    "load",
    "migration_pairs",
    "mounted",
    "restamped_floor",
    "same_apart_from_stamp",
]

#: The child level of :func:`mounted`, before its knobs are turned.
_CHILD: Final[dict[str, Any]] = {
    "entry": ["book/search"],
    "finish": "book/confirm",
    "state": {
        "query": {"type": "str", "optional": True},
        "offers": {"type": "list", "reducer": "operator.add"},
    },
    "nodes": [
        {"id": "book/search", "annotations": {"input": ["query"], "output": ["offers"]}},
        {"id": "book/confirm", "annotations": {"input": ["offers"]}},
    ],
    "edges": [{"from": "book/search", "to": "book/confirm"}],
}


def load(data: dict[str, Any]) -> WorkflowIR:
    """A document from JSON-shaped data, through the loader's own validation."""
    return WorkflowIR.model_validate_json(json.dumps(data))


def mounted(
    *,
    child: dict[str, Any] | None = None,
    child_edit: str | None = None,
    barrier: bool = False,
    codomain: bool = False,
    managed: bool = False,
    grandchild: bool = False,
    top_edit: bool = False,
    dynamic: bool = False,
    acyclic: bool = False,
) -> WorkflowIR:
    """A 1.2 document whose ``book`` node mounts a graph — PD-104 §3.2's first shape.

    Args:
        child: Replace the whole child level.
        child_edit: One edit inside the child — ``"node"`` (a node and its edge added: S, F),
            ``"contract"`` (a child node's annotation: F), ``"state"`` (a child Σ key: E),
            ``"runtime"`` (the child's ``runtime``: F), ``"entry"`` (the child's START wiring:
            S) or ``"barrier"`` (a barrier inside the child: S).
        barrier: Give ``report`` a ``barriers`` group over ``book`` and ``audit``.
        codomain: Give the top-level router a ``codomain`` distinct from its ``path_map``.
        managed: Give the top-level Σ a managed entry ``remaining_steps``.
        grandchild: Mount a grandchild under ``book/confirm``.
        top_edit: An edit at the top level — a node ``notify`` and its edge (S, F).
        dynamic: Give ``audit`` a ``dynamic`` edge (ir 1.1), so the older document's floor is
            ``"1.1"`` — a store holding a 1.1 head.
        acyclic: Route the top-level router's ``again`` label to END, so no cycle is left
            for P-02 to want a witness of (the CLI's snapshot gate runs the validators).
    """
    level = copy.deepcopy(_CHILD) if child is None else copy.deepcopy(child)
    if child_edit == "node":
        level["nodes"].append({"id": "book/hold"})
        level["edges"].append({"from": "book/search", "to": "book/hold"})
        level["finish"] = ["book/confirm", "book/hold"]
    elif child_edit == "contract":
        level["nodes"][1]["annotations"]["pure"] = True
    elif child_edit == "state":
        level["state"]["seat"] = "str"
    elif child_edit == "runtime":
        level["runtime"] = {"recursion_limit": {"value": 7, "justification": "bounded"}}
    elif child_edit == "entry":
        level["entry"] = ["book/search", "book/confirm"]
    elif child_edit == "barrier":
        level["nodes"].append({"id": "book/quote"})
        level["edges"].append({"from": "book/quote", "to": "book/confirm"})
        level["entry"] = ["book/search", "book/quote"]
        level["nodes"][1]["barriers"] = [["book/quote", "book/search"]]
    elif child_edit is not None:
        raise ValueError(child_edit)
    if grandchild:
        level["nodes"][1]["subgraph"] = {
            "entry": "book/confirm/pay",
            "finish": "book/confirm/pay",
            "state": {"card": "str"},
            "nodes": [{"id": "book/confirm/pay"}],
            "edges": [],
        }
    nodes: list[dict[str, Any]] = [
        {"id": "plan", "annotations": {"output": ["query"]}},
        {"id": "book", "annotations": {"input": ["query"]}, "subgraph": level},
        {"id": "audit"},
        {"id": "report"},
    ]
    edges: list[dict[str, Any]] = [
        {"from": "plan", "to": "book"},
        {"from": "plan", "to": "audit"},
        {"from": "book", "to": "report"},
        {"from": "audit", "to": "report"},
        {
            "kind": "conditional",
            "from": "report",
            "condition": "done(query)",
            "path_map": {"again": "plan", "stop": "END"},
        },
    ]
    if barrier:
        nodes[3]["barriers"] = [["audit", "book"]]
    if codomain:
        edges[4]["codomain"] = ["again", "retry", "stop"]
    state: dict[str, Any] = {"query": "str"}
    if managed:
        state["remaining_steps"] = {"type": "int", "managed": True}
    if dynamic:
        edges.append({"kind": "dynamic", "from": "audit"})
    if acyclic:
        edges[4]["path_map"] = {"again": "END", "stop": "END"}
    if top_edit:
        nodes.append({"id": "notify"})
        edges.append({"from": "plan", "to": "notify"})
    return load(
        {
            "ir_version": "1.2",
            "entry": "plan",
            "finish": "report",
            "state": state,
            "nodes": nodes,
            "edges": edges,
        }
    )


def restamped_floor(ir: WorkflowIR, floor: str = "1.1") -> WorkflowIR:
    """``ir`` down-projected to ``floor`` and stamped at its own resulting floor — the older
    document of the pair IR-SPEC §8 defines, as an earlier release wrote it (IR-10's vectors
    hold that writer's bytes to this projection)."""
    projected = down_project(ir, cast("IrVersion", floor))
    data = json.loads(json.dumps(projected.model_dump(mode="json", by_alias=True)))
    data["ir_version"] = lowest_ir_version(projected)
    return load(_without_nulls(data))


def same_apart_from_stamp(left: WorkflowIR, right: WorkflowIR) -> bool:
    """Whether two documents' canonical forms are byte-equal once both carry one stamp."""
    stamp = left.ir_version
    return canonical_bytes(left) == canonical_bytes(right.model_copy(update={"ir_version": stamp}))


def _without_nulls(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _without_nulls(item) for key, item in value.items() if item is not None}
    if isinstance(value, list):
        return [_without_nulls(item) for item in value]
    return value


# ── Generated documents ──────────────────────────────────────────────────────────────────


def _dumped(ir: WorkflowIR) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(
        json.dumps(ir.model_dump(mode="json", by_alias=True, exclude_none=True))
    )
    return data


def _prefixed(data: dict[str, Any], carrier: str) -> dict[str, Any]:
    """A drawn level re-homed under ``carrier``: every node id given the carrier's prefix."""
    data = copy.deepcopy(data)
    data.pop("ir_version", None)

    def under(node_id: str) -> str:
        return f"{carrier}/{node_id}"

    def wiring(value: str | list[str]) -> str | list[str]:
        return under(value) if isinstance(value, str) else [under(item) for item in value]

    data["entry"] = wiring(data["entry"])
    data["finish"] = wiring(data["finish"])
    for node in data["nodes"]:
        node["id"] = under(node["id"])
        hook = (node.get("annotations") or {}).get("compensation")
        if isinstance(hook, dict) and "hook" in hook:
            hook["hook"] = under(hook["hook"])
    for edge in data["edges"]:
        edge["from"] = under(edge["from"])
        if "to" in edge:
            edge["to"] = edge["to"] if edge["to"] == "END" else under(edge["to"])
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


def _free_carriers(nodes: list[dict[str, Any]]) -> list[str]:
    """Node ids no other id of the same level extends — a child mounted there cannot collide."""
    ids = [node["id"] for node in nodes]
    return [node_id for node_id in ids if not any(o.startswith(f"{node_id}/") for o in ids)]


def _add_constructs(draw: st.DrawFn, top: dict[str, Any]) -> None:
    """Mount one or two children (one maybe nesting a grandchild) and maybe add a barrier, a
    codomain and a managed entry — each removed whole by the down-projection to 1.0/1.1."""
    carriers = _free_carriers(top["nodes"])
    chosen = draw(st.lists(st.sampled_from(carriers), min_size=1, max_size=2, unique=True))
    for carrier in chosen:
        child = _prefixed(_dumped(draw(diff_irs())), carrier)
        if draw(st.booleans()):
            inner = draw(st.sampled_from(_free_carriers(child["nodes"])))
            grandchild = _prefixed(_dumped(draw(diff_irs())), inner)
            next(node for node in child["nodes"] if node["id"] == inner)["subgraph"] = grandchild
        next(node for node in top["nodes"] if node["id"] == carrier)["subgraph"] = child

    if draw(st.booleans()):
        # A barrier on a node two or more distinct `normal` edges enter (IR-SPEC §3.11's
        # wiring MUST), over those sources — the member removed whole by the down-projection.
        sources: dict[str, set[str]] = {}
        for edge in top["edges"]:
            if edge.get("kind", "normal") == "normal" and edge["to"] != "END":
                sources.setdefault(edge["to"], set()).add(edge["from"])
        targets = sorted(target for target, found in sources.items() if len(found) >= 2)
        if targets:
            target = draw(st.sampled_from(targets))
            next(node for node in top["nodes"] if node["id"] == target)["barriers"] = [
                sorted(sources[target])
            ]

    if draw(st.booleans()):
        routers = [edge for edge in top["edges"] if edge.get("kind") == "conditional"]
        if routers:
            router = draw(st.sampled_from(routers))
            router["codomain"] = sorted({*router.get("path_map", {}), "zz-hint"})

    state = top.get("state")
    if draw(st.booleans()) and state != {}:
        # A managed entry under a key the draw does not hold — removed whole by the
        # down-projection, with a member it empties (DEC-43 §3.1). Never added to an authored
        # `state: {}`, which the projection would not restore (DEC-43 §3.2: the residual
        # there is the member's own, not this test's edit).
        merged = dict(state or {})
        merged["zz_managed"] = {"type": "int", "managed": True}
        top["state"] = merged


@st.composite
def documents_1_2(draw: st.DrawFn) -> WorkflowIR:
    """A generated ``ir_version`` 1.2 document carrying at least one mounted child."""
    top = _dumped(draw(diff_irs()))
    top["ir_version"] = "1.2"
    _add_constructs(draw, top)
    return load(top)


@st.composite
def migration_pairs(draw: st.DrawFn) -> tuple[WorkflowIR, WorkflowIR, WorkflowIR]:
    """``(older, edited, newer)`` — see the module docstring. ``edited`` is ``older`` itself
    about one draw in three, so pure format migrations are reached as often as edited ones."""
    older = draw(diff_irs())
    edited = older if draw(st.integers(0, 2)) == 0 else draw(diff_irs())
    top = _dumped(edited)
    top["ir_version"] = "1.2"
    _add_constructs(draw, top)
    newer = load(top)
    assume(lowest_ir_version(newer) == "1.2")
    projected = down_project(newer, "1.0")
    assert same_apart_from_stamp(edited, projected), "the constructs must project away exactly"
    return older, edited, newer
