"""Structural diff between workflow definitions — topology, contracts, state schema.

Given two snapshots or IRs, :func:`~gebra.diff.workflow.workflow_diff` reports everything that
moved and which V.S.F.E counters that bumps (brief D-11 In-Scope 4–5, W5–W6)::

    from gebra.diff import workflow_diff

    diff = workflow_diff(store.read("1.0.0.0"), store.read("1.1.0.0"))

    diff.topology.nodes.added        # ("audit",)
    diff.contracts.changed           # (NodeContractChanged(node="book_flight", …),)
    diff.state.added                 # (StateKeyRef(key="hotel", …),)
    diff.bump_class                  # frozenset({Component.S, Component.F, Component.E})
    str(diff.bump(Version.parse("1.4.2.0")))    # '1.5.3.1'

The three deltas partition the ``graph_version`` hash scope, which is what lets the bump class
be *derived* from them: S from :attr:`~gebra.diff.workflow.WorkflowDiff.topology` (SD-04's
diff over networkx, plus the ``regrouped`` flag for authoring changes the routing graph
normalizes away), F from :mod:`~gebra.diff.contracts`, E from :mod:`~gebra.diff.state`.
:func:`~gebra.diff.topology.topology_diff` remains available on its own for a caller that
wants only the graph.

**Anchoring, stated precisely.** Node identity is the id and nothing else: a renamed node is a
new node (IR-SPEC §5.3), reported as one removal plus one addition — no similarity matching
exists here. Both sides are named by their recomputed §6 content digest, and each side taken
from a snapshot carries its V.S.F.E label on the anchor; a snapshot whose stored digest
disagrees with its own IR is refused rather than diffed under a wrong anchor.

**What a diff never says** is whether a change is safe. P-12 ``evolution-safety`` has no
validator in this release (its registry row is ``deferred-to-phase-1``; the Phase-0
deferral was ratified by PD-006 R4), and every diff carries
:data:`~gebra.diff.workflow.EVOLUTION_SAFETY_DEFERRED` — the property registry's own
structured not-implemented marker — in the slot where a classification would go. The engine
reports structure and which counters move; nothing here grades a change.

**Two document classes are refused rather than diffed.** Node ids MUST be unique within a
document (IR-SPEC §2.1, ratified DEC-22), and :class:`~gebra.ir.models.WorkflowIR` enforces
that at validation. One that repeats an id has no identity to anchor on — and every delta
here is keyed by id — so :func:`~gebra.diff.topology.resolve_subject` raises rather than
under-report it, for the models that reach it past validation; it raises on the same terms
for a model stamped below the ``ir_version`` its constructs require (§2.5 note 7, DEC-34).

**A ``dynamic`` edge is diffed like any other** (ir 1.1 — DEC-28; ruled PD-059, card SD-13):
the graph carries it on its source vertex (:data:`~gebra.diff.graph.DYNAMIC_ATTRIBUTE`), and
its :class:`~gebra.diff.models.EdgeRef` carries ``target=None`` — the kind declares no target,
and the descriptor says so rather than inventing a head or dropping the edge.

**ir 1.2 is diffed per level, and a re-extraction is a format migration** (card SD-15). A
node's ``barriers`` groups are reported as topology
(:class:`~gebra.diff.levels.BarriersChanged`); each mounted child's ``subgraph`` is diffed as a
level of its own (:class:`~gebra.diff.levels.LevelDiff`), its topology S, its contracts and
``runtime`` F, its Σ E. A pair whose newer document's floor is above the older's is a format
migration (IR-SPEC §8): :attr:`~gebra.diff.workflow.WorkflowDiff.format_migration` names its
floors, the deltas are its residual, and an empty residual is
:attr:`~gebra.diff.workflow.WorkflowDiff.pure_format_migration` — no counter moves.

Nothing in this package imports langgraph, opens a socket, or executes anything (WA-07). Its
inputs are IR models; networkx is in reach by design — it is the representation brief D-11
mandates — and the tripwires in ``tests/diff/`` pin that the substrate and the network stay
out.
"""

from gebra.diff.contracts import (
    ContractsDelta,
    NodeContractChanged,
    NodeContractRef,
    RuntimeDelta,
    SlotChange,
    contracts_diff,
)
from gebra.diff.graph import (
    DYNAMIC_ATTRIBUTE,
    END_LITERAL,
    END_VERTEX,
    START_VERTEX,
    EdgeOrigin,
    VertexRole,
    topology_graph,
    wired_set,
)
from gebra.diff.levels import BarriersChanged, LevelDiff
from gebra.diff.models import (
    DiffAnchor,
    EdgeChanged,
    EdgeKind,
    EdgeRef,
    EdgesDelta,
    NodesDelta,
    TopologyDiff,
    WiringDelta,
    ledger_sort_key,
)
from gebra.diff.state import (
    KeyDeclaration,
    StateDelta,
    StateKeyChanged,
    StateKeyRef,
    state_diff,
)
from gebra.diff.topology import DiffSubject, resolve_subject, topology_diff
from gebra.diff.workflow import EVOLUTION_SAFETY_DEFERRED, WorkflowDiff, workflow_diff

__all__ = [
    "DYNAMIC_ATTRIBUTE",
    "END_LITERAL",
    "END_VERTEX",
    "EVOLUTION_SAFETY_DEFERRED",
    "START_VERTEX",
    "BarriersChanged",
    "ContractsDelta",
    "DiffAnchor",
    "DiffSubject",
    "EdgeChanged",
    "EdgeKind",
    "EdgeOrigin",
    "EdgeRef",
    "EdgesDelta",
    "KeyDeclaration",
    "LevelDiff",
    "NodeContractChanged",
    "NodeContractRef",
    "NodesDelta",
    "RuntimeDelta",
    "SlotChange",
    "StateDelta",
    "StateKeyChanged",
    "StateKeyRef",
    "TopologyDiff",
    "VertexRole",
    "WiringDelta",
    "WorkflowDiff",
    "contracts_diff",
    "ledger_sort_key",
    "resolve_subject",
    "state_diff",
    "topology_diff",
    "topology_graph",
    "wired_set",
    "workflow_diff",
]
