"""The ir 1.2 delta carriers — a node's ``barriers``, and each mounted child's own level.

Card SD-15 gives the diff engine two carriers it did not have, so that the bump class it
derives keeps mirroring the version engine's slices on ir 1.2 documents
(:mod:`gebra.versioning.classify`):

* **``barriers`` → S** (DEC-40 §4). A node's all-of groups (IR-SPEC §3.11) are what the node
  waits on before it runs, which is wiring: the S slice carries the member, and
  :class:`BarriersChanged` reports each node whose groups differ between the two sides — a
  node that gained or lost the member included, its absent side spelled ``()``.
* **A child level per carrier** (DEC-39 §4: "the S/F/E slices descend into ``subgraph`` per
  level (child topology → S, child contracts and ``runtime`` → F, child ``state`` → E)").
  :class:`LevelDiff` is one carrier's ``subgraph`` compared across the pair by exactly the
  steps the top level is — its nodes, ``entry``/``finish`` wiring and edges over networkx
  (:func:`~gebra.diff.topology.level_topology`), its contracts and ``runtime``
  (:mod:`gebra.diff.contracts`), its Σ (:mod:`gebra.diff.state`), its own ``barriers``, and its
  own carriers' levels beneath it. A child the other side does not carry is compared against
  no level at all, so every member it holds is reported added or removed.

Each carrier is keyed by its id, which is a full §5 path at every level (IR-SPEC §3.8), so
two levels are never confused and a level's report names exactly the nodes it holds. Every
tuple is sorted by the ledger §6 comparator; nothing here reads a clock or iterates a set
into a result unsorted.

Nothing in this module imports langgraph, opens a socket, or executes anything (WA-07): the
inputs are IR models and their canonical views.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from gebra.diff.contracts import ContractsDelta, contracts_delta
from gebra.diff.models import EdgesDelta, NodesDelta, WiringDelta, ledger_sort_key
from gebra.diff.state import StateDelta, state_delta
from gebra.diff.topology import level_topology
from gebra.ir.canonical import canonical_foreign_bytes
from gebra.versioning.models import Component

if TYPE_CHECKING:
    from gebra.diff.topology import LevelDocument
    from gebra.ir.models import Subgraph

__all__ = [
    "BarriersChanged",
    "LevelDiff",
    "barriers_delta",
    "level_diffs",
]


@dataclass(frozen=True, slots=True)
class BarriersChanged:
    """One node whose ``barriers`` groups differ between the two sides (IR-SPEC §3.11).

    Attributes:
        node: The node's id (a full path, at a child level).
        before: Its groups on the before side, in canonical order (each group's members
            sorted, the groups sorted by their canonical bytes — §6.2); ``()`` where the node
            carries no ``barriers`` member or is not on that side.
        after: The same on the after side.
    """

    node: str
    before: tuple[tuple[str, ...], ...]
    after: tuple[tuple[str, ...], ...]

    def sort_key(self) -> bytes:
        """The ledger §6 order of the node id."""
        return ledger_sort_key(self.node)


def barriers_delta(
    before_view: Mapping[str, Any], after_view: Mapping[str, Any]
) -> tuple[BarriersChanged, ...]:
    """Every node of one level whose ``barriers`` differ, between two canonical views.

    Compared by canonical bytes, as every delta in this package is (IR-SPEC §1.2). A view is a
    whole document's or one ``subgraph`` object's; an empty mapping is a level the side does
    not carry.
    """
    before = _barriers_by_id(before_view)
    after = _barriers_by_id(after_view)
    changed = [
        BarriersChanged(node=node, before=before.get(node, ()), after=after.get(node, ()))
        for node in before.keys() | after.keys()
        if canonical_foreign_bytes([list(group) for group in before.get(node, ())])
        != canonical_foreign_bytes([list(group) for group in after.get(node, ())])
    ]
    return tuple(sorted(changed, key=BarriersChanged.sort_key))


def _barriers_by_id(view: Mapping[str, Any]) -> dict[str, tuple[tuple[str, ...], ...]]:
    """Each node carrying ``barriers`` in a canonical view, its groups as tuples."""
    nodes: list[Any] = view.get("nodes", [])
    return {
        node["id"]: tuple(tuple(group) for group in node["barriers"])
        for node in nodes
        if "barriers" in node
    }


@dataclass(frozen=True, slots=True)
class LevelDiff:
    """One carrier's ``subgraph``, compared across the pair — a level's whole delta.

    The same categories the top-level :class:`~gebra.diff.workflow.WorkflowDiff` reports, at
    the child's own level (IR-SPEC §3.8; DEC-39 §4), and the bump class read off them the same
    way: S from the topology, the ``regrouped`` flag and ``barriers``; F from the contracts and
    the child's ``runtime``; E from the child's Σ — each also from the levels beneath it.

    Attributes:
        carrier: The id of the node whose ``subgraph`` this is.
        present_before: Whether the before side's carrier holds a ``subgraph`` — ``False``
            for a child gained whole (and for a carrier the before side does not hold).
        present_after: The same on the after side.
        nodes: The child's nodes added, removed and rewired.
        entry: The child's own START wiring.
        finish: The child's own END wiring.
        edges: The child's expanded edges.
        regrouped: The child's ``edges[]`` moved while every expanded route stayed put (the
            top level's flag, at this level). Never set on a child gained or lost whole.
        barriers: The child's nodes whose ``barriers`` moved.
        contracts: The child's node contracts and its ``runtime`` block.
        state: The child's Σ.
        levels: The child's own carriers whose levels differ, recursively.
    """

    carrier: str
    present_before: bool
    present_after: bool
    nodes: NodesDelta = field(default_factory=NodesDelta)
    entry: WiringDelta = field(default_factory=WiringDelta)
    finish: WiringDelta = field(default_factory=WiringDelta)
    edges: EdgesDelta = field(default_factory=EdgesDelta)
    regrouped: bool = False
    barriers: tuple[BarriersChanged, ...] = ()
    contracts: ContractsDelta = field(default_factory=ContractsDelta)
    state: StateDelta = field(default_factory=StateDelta)
    levels: tuple[LevelDiff, ...] = ()

    @property
    def topology_moved(self) -> bool:
        """Whether this level's own topology moved — nodes, wiring, edges or barriers."""
        return bool(
            self.nodes or self.entry or self.finish or self.edges or self.regrouped
        ) or bool(self.barriers)

    @property
    def bump_class(self) -> frozenset[Component]:
        """Which of S, F and E this level — and every level beneath it — moves."""
        selected: set[Component] = set()
        if self.topology_moved:
            selected.add(Component.S)
        if self.contracts:
            selected.add(Component.F)
        if self.state:
            selected.add(Component.E)
        for level in self.levels:
            selected |= level.bump_class
        return frozenset(selected)

    def sort_key(self) -> bytes:
        """The ledger §6 order of the carrier id."""
        return ledger_sort_key(self.carrier)


def level_diffs(
    before: LevelDocument | Subgraph | None,
    after: LevelDocument | Subgraph | None,
    before_view: Mapping[str, Any],
    after_view: Mapping[str, Any],
) -> tuple[LevelDiff, ...]:
    """The child levels of one level that differ between the two sides, in ledger order.

    ``before``/``after`` are the level's models (``None`` for a level the side does not
    carry) and the views their canonical forms. A carrier whose ``subgraph`` is byte-equal on
    both sides contributes nothing; any other carrier on either side contributes one
    :class:`LevelDiff`, computed by :func:`level_diff`.
    """
    before_children = _children(before)
    after_children = _children(after)
    before_views = _child_views(before_view)
    after_views = _child_views(after_view)
    diffs: list[LevelDiff] = []
    for carrier in before_children.keys() | after_children.keys():
        before_child = before_views.get(carrier)
        after_child = after_views.get(carrier)
        if (
            before_child is not None
            and after_child is not None
            and canonical_foreign_bytes(before_child) == canonical_foreign_bytes(after_child)
        ):
            continue
        diffs.append(
            level_diff(
                carrier,
                before_children.get(carrier),
                after_children.get(carrier),
                before_child or {},
                after_child or {},
            )
        )
    return tuple(sorted(diffs, key=LevelDiff.sort_key))


def level_diff(
    carrier: str,
    before: Subgraph | None,
    after: Subgraph | None,
    before_view: Mapping[str, Any],
    after_view: Mapping[str, Any],
) -> LevelDiff:
    """One carrier's ``subgraph`` across the pair — see :class:`LevelDiff`."""
    nodes, entry, finish, edges = level_topology(before, after)
    whole = before is None or after is None
    return LevelDiff(
        carrier=carrier,
        present_before=before is not None,
        present_after=after is not None,
        nodes=nodes,
        entry=entry,
        finish=finish,
        edges=edges,
        regrouped=not whole
        and not edges
        and canonical_foreign_bytes(before_view.get("edges"))
        != canonical_foreign_bytes(after_view.get("edges")),
        barriers=barriers_delta(before_view, after_view),
        contracts=contracts_delta(before_view, after_view),
        state=state_delta(before_view, after_view),
        levels=level_diffs(before, after, before_view, after_view),
    )


def _children(level: LevelDocument | Subgraph | None) -> dict[str, Subgraph]:
    """Each node of a level that carries a ``subgraph``, by id."""
    if level is None:
        return {}
    return {node.id: node.subgraph for node in level.nodes if node.subgraph is not None}


def _child_views(view: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    """Each node of a canonical level view that carries a ``subgraph``, by id."""
    nodes: list[Any] = view.get("nodes", [])
    return {node["id"]: node["subgraph"] for node in nodes if "subgraph" in node}
