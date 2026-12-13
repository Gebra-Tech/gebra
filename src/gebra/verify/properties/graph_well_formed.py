"""P-01 ``graph-well-formed`` — the topology gate (PROPERTY-CATALOG-SPEC §1).

**Claim class DEFENSIBLE, severity FATAL, always** (§1.3): both are read off the §0.4
registry at emission, never restated here. P-01 asserts well-formedness of the **definition**
only — no behavioural claim (§1.4's closing note; D-018: Gebra verifies,
LangGraph runs). What it checks is the catalog's four conditions over the sentinel-augmented
graph $G^*$ — the three node-quantified ones over the **top-level projection** $V_{top}$ (§0.3
containment convention; ratified — DEC-33, 2026-09-06), the reference-quantified one over the
whole of $V$:

* **(i)** every top-level node is reachable from ``START`` — ``node-unreachable-from-start``;
* **(ii)** ``END`` is reachable from every top-level node that has *no outgoing edge* —
  ``dead-end-node-not-wired-to-end``. Sinks only, catalog-literal: a *trap component* (every
  member with ``out_degree > 0``, none able to reach ``__end__``) is deliberately out of
  scope, ruled at PD-007 Q1 / VAL-D1 so that cycle-adjacent structural defects stay P-02's
  (one root cause, one report — DEC-05 D2);
* **(iii)** no orphan top-level nodes, under **Reading A** (ratified — walkthrough #2, DEC-11):
  membership in ``entry``/``finish`` *is* edge participation, so a finish-only node with no
  explicit edge is wired, not an orphan — ``orphan-node``;
* **(iv)** every reference names a node that exists — ``path-map-target-undefined`` for a
  ``path_map`` value, ``edge-target-undefined`` for the other four sites (``entry`` ids,
  ``finish`` ids, an edge's ``from``, a ``normal``/``send`` edge's ``to``), which is DEC-12's
  ratified scope. A reference naming a *contained* id resolves like any other, and a dangling
  target sourced at a contained node is still this condition's finding, anchored at that edge.

**Every level is checked as a document of its own** (ir 1.2 — §0.3's subgraph-levels convention;
§1.2 as amended; ratified — DEC-39, 2026-11-03). A carrier that expands a mounted graph
(``nodes[].subgraph``) is one vertex of its own level, and its subdocument is a level with its
own ``entry``/``finish`` — its own START and END — its own $V$ and its own edges: the four
conditions are evaluated at the top level first and then at each subdocument recursively
(:func:`~gebra.verify.graph.document_levels`), the carrier's interior never entering the
enclosing level's $G^*$. So a child's interior well-formedness is P-01's, anchored at the
children's full-path ids — §1.2: "a carrier that expands it … has its interior well-formedness
checked as a level of its own", the state crossing between the two levels staying P-10's — and a
carrier that does not expand (``positive-03``, a 1.0 document) stays one opaque vertex whose
interior no section reads. Every reference a level writes resolves against that level's own
``nodes[]``: a child's edge naming a node of another level is that child level's condition-(iv)
finding. One property is still one report: every level's findings are merged and the
(iv)→(iii)→(i)→(ii) ordering of Step 5, with each block's comparator, is applied once over the
merged list — full-path ids make the comparator total across levels — and on a pass each witness
list is the union of the levels' own, sorted by the ledger §6 comparator, so the partition below
holds over the union of every level's $V$ and a child's membership states the fact for its own
level (``reachable_from_start`` means reachable from that level's START). A level's P-01-clean
precondition is its own; the run report's ``best_effort`` stays keyed on this one outcome over
every level. On a document with no ``subgraph`` member there is one level and nothing here moves.

**A contained node answers through its containment root** (§0.3; ratified — DEC-33, 2026-09-06;
PD-058). A node whose id has a proper path prefix, segment-wise over IR-SPEC §5.1's split-safe
``/``, that is itself a member of $V$ is a constituent of that root — an LCEL fragment's
children mount by path containment and never by edge (INTROSPECTION-SPEC §5 rule 4), the same
relation §1.2 names for a carrier that does not expand — so conditions (i)–(iii) quantify over
$V_{top} = \\{ n \\in V : n \\text{ is not contained} \\}$ and report nothing for a contained
node, whose interior well-formedness is P-10's territory. The convention is read **within each
level** over that level's own $V$: a child of a ``subgraph`` is not a member of the enclosing
level's $V$ and is never contained in that sense, while an LCEL fragment mounted inside a child is
contained at the child's level (§0.3; DEC-39). The split is the shared model's
(:attr:`~gebra.verify.graph.GraphModel.top_level_nodes`), read here and by P-04 alike; $V$, $G^*$
and Step 1 stay whole, which is why a mounted fragment's own sibling edge is not a condition-(iv)
finding. The coverage cost is surfaced, never silent: the pass witness's optional
``contained_nodes`` lists $V \\setminus V_{top}$, and on every pass ``reachable_from_start`` ⊎
``dynamic_dependent`` ⊎ ``contained_nodes`` $= V$ (§1.3; PD-056 — ``reachable_from_start`` is the
static ``START``-closure restricted to $V_{top}$, keeping its name's plain meaning).

**The ``dynamic`` edge (ir 1.1 — ratified DEC-28, 2026-08-09; PD-041) is read under the ruled
semantics, never dropped.** §0.3's one convention: the edge contributes no member to $G^*$ —
its targets are Runtime-only — while its source *participates*: wired for condition (iii)
(Step 2's ``dynamic`` term), never a sink for condition (ii) (Step 4's ``id ∉
dynamic_sources``), and, when statically reachable, the trigger of condition (i)'s
over-approximation (Step 3): "the dispatcher may target any node at runtime, so static
unreachability stops being a DEFENSIBLE claim — (i) MUST NOT fire for any node". The coverage
that costs — a genuinely disconnected island goes unflagged on such a document — is surfaced
rather than silent, on the witness's optional ``dynamic_dependent`` member (emitted only when
non-empty, DEC-11 discipline, never verdict-bearing). Dropping the edge *quietly* would have
reported ``node-unreachable-from-start`` for every node only the edge's source may reach — the
false
FATAL DEC-28 clause 1 forbids by name and the same trap DEC-18 rejected edge omission for. An
unresolved dispatcher is not a participant: Step 1 checks ``e.from ∈ V`` before its ``dynamic``
branch, so it is an ``edge-target-undefined`` finding and nothing more.

**P-01 is cycle-agnostic and never enumerates cycles** (§1.1, §1.5). The whole check is one
graph build, one forward BFS and two degree scans, plus the ledger §6 sorts and one segment
split per id for $V_{top}$ — O(|V| log |V| + |E*| + |V|·s) for a maximum segment depth $s$,
independent of |Σ|. Nothing here touches the shared module's SCC, condensation or
anchor-cycle machinery, and ``tests/verify/test_graph_well_formed.py`` asserts that
structurally rather than by inspection: those derivations are memoized, so their *absence* from
a model P-01 has run over is direct evidence none was asked for. A second test counts every
adjacency read on a graph carrying 2^60 simple cycles and finds it bounded by a small multiple
of the vertex count.

**The graph is VAL-03's, not this module's** (§1.4 Step 1 is
:func:`~gebra.verify.graph.build_graph_model`'s job): label expansion, the (m1)–(m5) sentinel
wiring and the unresolved-reference records all come from
:mod:`gebra.verify.graph`, so P-01, P-02, P-04 and P-06 agree on the graph by construction.
This module supplies only the property semantics — which record becomes which finding, in
which order, and what the pass witness says.

**The degradation convention is P-01's own** (§0.3's P-01-clean precondition): "P-01 drops
dangling-target edges", so the model is built with ``carry_unresolved_references=False`` and
conditions (i)–(iii) run on the resolvable subgraph. That is what DEC-12 closed the
phantom-node hole with: an unresolved reference emits a finding and inserts nothing, so a
non-``V`` id can never leak into a passing witness's ``terminal_nodes``. §0.3 is explicit
that this convention is local — P-02 and P-04 carry the phantom instead — and that
"cross-validator agreement on ill-formed input is NOT promised".

Nothing here executes a node, calls a model, or opens a network connection (WA-07): the input is a
validated :class:`~gebra.ir.WorkflowIR` and the output is structured values. P-01 reads ``entry``,
``finish``, ``nodes[].id`` and ``edges[].{from,to,kind,path_map}`` at every level, and
``nodes[].subgraph`` only to enumerate the levels — nothing else (§1.3 "Not read": ``state``,
``annotations``, ``runtime``, and ``condition`` router strings; nor, from ir 1.2,
``nodes[].barriers``, which contributes no member to $G^*$, or an edge's ``codomain`` — §0.3,
DEC-40, members no extraction in this release writes) — every one of them through the shared
model. A fixture's ``source_snippet`` is never read, let alone run.
"""

from __future__ import annotations

from typing import Final

from gebra.ir import WorkflowIR
from gebra.verify.base import ConditionId, NodeId, PropertySlug, to_display
from gebra.verify.conditions import emit_co_failure, emit_failure
from gebra.verify.graph import (
    END_VERTEX,
    START_VERTEX,
    GraphModel,
    UnresolvedReference,
    build_graph_model,
    document_levels,
    ledger_sort_key,
)
from gebra.verify.locations import NodeLocation, P01EdgeLocation
from gebra.verify.registry import register_validator
from gebra.verify.report import CoFailure, PropertyReport
from gebra.verify.witnesses import WellFormednessWitness

__all__ = [
    "DEAD_END_NODE_NOT_WIRED_TO_END",
    "EDGE_TARGET_UNDEFINED",
    "NODE_UNREACHABLE_FROM_START",
    "ORPHAN_NODE",
    "PATH_MAP_TARGET_UNDEFINED",
    "PROPERTY_SLUG",
    "check_graph_well_formed",
]

#: The catalog slug this module answers for (Verification-Properties §1.3).
PROPERTY_SLUG: Final[PropertySlug] = "graph-well-formed"

#: Condition (i) — §0.4 RATIFIED (``negative-01``; ``mixed/04``).
NODE_UNREACHABLE_FROM_START: Final[ConditionId] = "node-unreachable-from-start"

#: Condition (ii) — §0.4 RATIFIED (``negative-02``).
DEAD_END_NODE_NOT_WIRED_TO_END: Final[ConditionId] = "dead-end-node-not-wired-to-end"

#: Condition (iii) — §0.4 PROPOSED tier, ratified and emittable by DEC-11.
ORPHAN_NODE: Final[ConditionId] = "orphan-node"

#: Condition (iv) on a ``path_map`` value — §0.4 RATIFIED (``negative-03``; ``mixed/04``).
PATH_MAP_TARGET_UNDEFINED: Final[ConditionId] = "path-map-target-undefined"

#: Condition (iv) on the other four reference sites — §0.4 PROPOSED tier, ratified and
#: emittable by DEC-12 (2026-07-31), which fixed its scope: ``entry`` ids, ``finish`` ids,
#: edge ``from`` fields, and ``normal``/``send`` edge ``to`` fields.
EDGE_TARGET_UNDEFINED: Final[ConditionId] = "edge-target-undefined"

#: One §1.4 finding, before packaging: the condition and its anchor. The pseudocode's
#: ``finding(...)`` — deliberately not a :class:`~gebra.verify.report.Failure` yet, because
#: which one is the primary is decided only after all four blocks are ordered (Step 5).
_Finding = tuple[ConditionId, P01EdgeLocation | NodeLocation]

#: Step 5's DEC-12 sort key for an F_iv finding: the source's resolvability in its level's
#: $V \cup \{$``__start__``$\}$ first, then the ledger §6 bytes of ``(source, label ?? "",
#: undefined_target)``.
_IvKey = tuple[bool, bytes, bytes, bytes]


# ── The check (§1.4) ─────────────────────────────────────────────────────────────────────


def check_graph_well_formed(ir: WorkflowIR, *, model: GraphModel | None = None) -> PropertyReport:
    """Check the four §1 conditions over every level's sentinel-augmented graph (§1.4; §0.3).

    The five steps of the pseudocode, in order, at every level of the document (§0.3's
    subgraph-levels convention — DEC-39): build the level's $G^*$ with the labels expanded and
    condition (iv)'s unresolved references recorded (Step 1, VAL-03's
    :func:`~gebra.verify.graph.build_graph_model`); the condition-(iii) orphan scan under
    Reading A (Step 2); one forward BFS for condition (i) — or, on a level with a reachable
    ``dynamic`` edge, DEC-28's over-approximation and the witness's ``dynamic_dependent``
    diagnostic (Step 3); one out-degree scan for condition (ii) (Step 4); and the root-cause
    ordering (iv)→(iii)→(i)→(ii) that names the primary, applied **once over the findings of
    every level merged**, or the pass witness whose three node lists partition the union of
    every level's $V$ (Step 5). Steps 2–4 quantify over each level's own $V_{top}$ (§0.3
    containment convention — DEC-33, read within the level); Steps 1 and 5's graph reads are
    over the whole of the level's $V$. A document with no ``subgraph`` member has one level,
    and every step is exactly what it was.

    Args:
        ir: A validated workflow IR at any admitted ``ir_version``. Only ``entry``,
            ``finish``, ``nodes[].id`` and ``edges[].{from,to,kind,path_map}`` are read (§1.3),
            at every level — ``nodes[].subgraph`` is followed to enumerate the levels, and
            nothing else of it is read; ``edges[].kind`` distinguishes ``dynamic`` (no target
            fields) from the other three.
        model: A pre-built model of the *same* ``ir``'s top level, when a caller already has
            one — two builds of one IR are equal values, so sharing changes no result. It must
            be built with ``carry_unresolved_references=False``, which is P-01's own §0.3
            degradation convention; a model carrying phantoms is P-02's or P-04's and is
            refused rather than silently mis-analysed. Every other level's model is built
            here, under the same convention.

    Returns:
        One :class:`~gebra.verify.report.PropertyReport` over every level: ``pass`` with the
        5-key :class:`~gebra.verify.witnesses.WellFormednessWitness` plus its two optional
        members when they are non-empty, or ``fail`` with the root-cause-ordered primary
        finding and every further finding as a same-property ``co_failure`` (§0.3 packaging;
        findings are never dropped).

    Raises:
        ValueError: if ``model`` carries phantom vertices for unresolved references.
    """
    levels = document_levels(ir)
    graphs = [_model_for(ir, model)] + [
        build_graph_model(level.document, carry_unresolved_references=False) for level in levels[1:]
    ]

    # §0.3 (DEC-39): "a section's findings over every level are merged into one list and its
    # own ordering rule — condition grouping, severity key and id comparator alike — is applied
    # once over that merged list, full-path ids making the comparator total across levels, never
    # level by level". P-01's rule is the (iv)→(iii)→(i)→(ii) grouping of Step 5 with each
    # block's own comparator, so each block is gathered over every level and sorted once.
    # On one level each sort reproduces the order the block was emitted in.
    block_iv: list[tuple[_IvKey, _Finding]] = []
    block_iii: list[_Finding] = []
    block_i: list[_Finding] = []
    block_ii: list[_Finding] = []
    reachable: set[str] = set()
    terminal: set[str] = set()
    dynamic_dependent: set[str] = set()
    contained: set[str] = set()
    for graph in graphs:
        unreachable, level_dynamic_dependent = _condition_i(graph)
        block_iv.extend(_condition_iv(graph))  # Step 1's F_iv, keyed by Step 5's DEC-12 key
        block_iii.extend(_condition_iii(graph))  # Step 2 — orphans, Reading A + DEC-28's term
        block_i.extend(unreachable)  # Step 3 — reachability from the level's START
        block_ii.extend(_condition_ii(graph))  # Step 4 — sinks not wired to the level's END
        # §1.4 Step 5, per level (ratified — DEC-33, 2026-09-06; PD-056): the level's static
        # START-closure ∩ its V_top, its END's predecessors, its DEC-28 and DEC-33 lists.
        reachable |= graph.descendants(START_VERTEX) & graph.top_level_nodes
        terminal |= set(graph.predecessors(END_VERTEX))
        dynamic_dependent |= set(level_dynamic_dependent)
        contained |= graph.contained_nodes

    findings: list[_Finding] = [
        *(finding for _, finding in sorted(block_iv, key=lambda keyed: keyed[0])),
        *sorted(block_iii, key=_node_key),
        *sorted(block_i, key=_node_key),
        *sorted(block_ii, key=_node_key),
    ]

    if findings:
        (condition, location), *rest = findings
        co_failures: tuple[CoFailure, ...] = tuple(
            emit_co_failure(PROPERTY_SLUG, other_condition, other_location)
            for other_condition, other_location in rest
        )
        return PropertyReport.failing(
            PROPERTY_SLUG,
            emit_failure(PROPERTY_SLUG, condition, location, co_failures=co_failures or None),
        )

    # §1.4 Step 5 (ratified — DEC-33, 2026-09-06; PD-056): `reachable_from_start` is the static
    # START-closure ∩ V_top — the member keeps its name's plain meaning — and the three node
    # lists partition V on every pass: reachable_from_start ⊎ dynamic_dependent ⊎
    # contained_nodes == V. Statically, every top-level node outside the closure would have
    # filled F_i; under DEC-28's over-approximation it is `dynamic_dependent` instead (Step 3);
    # a contained node is `contained_nodes` whether or not the closure reaches it — the ∩ V_top
    # is what keeps the three lists disjoint. Over levels (§0.3 — DEC-39) each list is the union
    # of the levels' own, sorted by the ledger §6 comparator: the levels' node sets are disjoint
    # (ids are unique over the whole document — DEC-22, read over the tree), so the partition
    # holds over the union of every level's V, and a child's membership states the fact for its
    # own level — reachable from that level's START, a predecessor of that level's END.
    return PropertyReport.passing(
        PROPERTY_SLUG,
        WellFormednessWitness(
            kind="well-formedness",
            reachable_from_start=_sorted_ids(reachable),
            # Read off each level's G, which the containment convention leaves whole — so a
            # contained `finish` id lands here *and* in `contained_nodes` (§1.3: not a
            # partition member).
            terminal_nodes=_sorted_ids(terminal),
            # Empty by construction: a non-empty one would have filled `failure` instead.
            orphan_nodes=(),
            unresolved_targets=(),
            # Both "emitted only when non-empty" (DEC-28 clause 1; DEC-33; DEC-11 discipline).
            # The PC-4 profile drops the `None`, so a flat 1.0 witness serializes exactly as it
            # always has — the five-key form, byte for byte.
            dynamic_dependent=_sorted_ids(dynamic_dependent) or None,
            contained_nodes=_sorted_ids(contained) or None,
        ),
    )


def _model_for(ir: WorkflowIR, model: GraphModel | None) -> GraphModel:
    """The top level's graph P-01 runs on — §1.4 Step 1, with §0.3's local degradation convention.

    Building it here rather than taking one is the default because a validator handed no
    model must still work; taking one lets a caller that already built the top level's model
    pay for the build once.
    """
    if model is None:
        return build_graph_model(ir, carry_unresolved_references=False)
    if model.carried:
        raise ValueError(
            "P-01 runs on the resolvable subgraph: PROPERTY-CATALOG-SPEC §0.3 gives it the "
            "convention 'P-01 drops dangling-target edges', and DEC-12 closed the phantom "
            "path by which an unresolvable reference could otherwise leak a non-V id into a "
            f"passing witness. This model carries {sorted(model.carried)!r} — build it with "
            "carry_unresolved_references=False (P-02's and P-04's convention is the other "
            "one, and §0.3 does not promise the two agree on ill-formed input)."
        )
    return model


# ── Step 1 / Step 5 — condition (iv), the unresolved references ──────────────────────────


def _condition_iv(graph: GraphModel) -> list[tuple[_IvKey, _Finding]]:
    """F_iv: one finding per unresolved reference, keyed for the DEC-12 order (§1.4 Steps 1, 5).

    **Emission is complete — no collapse.** Every recorded reference becomes its own finding
    (DEC-12; §0.3's findings-are-never-dropped rule). The shared model already mirrors §1.4
    Step 1's one asymmetry — a ``normal``/``send`` edge whose ``from`` is unresolved has its
    ``to`` skipped, while a conditional edge's labels are still resolved and checked — so the
    record list is one-to-one with the findings emitted here.

    The key is Step 5's, as amended by DEC-12: a leading member puts findings whose
    ``location.source`` resolves in $V \\cup \\{$``__start__``$\\}$ before findings whose source
    is itself unresolved, so the primary stays at an actionable edit site; the ledger §6
    comparator over ``(source, label ?? "", undefined_target)`` applies within each group.
    "Resolves" is read against **this level's** $V$ (§0.3: every id reference written in a level
    resolves against that level's ``nodes[]`` — DEC-39), and the caller sorts every level's keyed
    findings together, once; within one level the records come back in emission order and the
    sort is what orders them, exactly as before.
    """
    anchors = graph.node_ids | {START_VERTEX}
    return [
        (
            (
                reference.source not in anchors,
                ledger_sort_key(reference.source),
                ledger_sort_key(reference.label or ""),
                ledger_sort_key(reference.reference),
            ),
            _reference_finding(reference),
        )
        for reference in graph.unresolved
    ]


def _reference_finding(reference: UnresolvedReference) -> _Finding:
    """One unresolved reference as its §1.3 condition and ``P01EdgeLocation``.

    The role → condition-ID mapping is DEC-12's scope statement read directly: a ``path_map``
    value keeps its own ID, and the other four sites are one condition, because DEC-05 D4
    reserves a distinct ID only for a *diagnostically distinct* failure and "a reference names
    a node that does not exist" is one defect four ways.

    The anchor is the record's, not re-derived: ``source`` is the vertex a person would edit
    (``__start__`` for a bad ``entry`` id, the id itself for a bad ``finish`` id or an
    unresolved edge ``from``, the router for a dangling label), projected to its report-side
    spelling, and ``undefined_target`` is the string that resolves to nothing. The anchor's own
    ``target`` stays omitted, per §0.3's dangling-label rule.
    """
    condition = (
        PATH_MAP_TARGET_UNDEFINED if reference.role == "path-map-target" else EDGE_TARGET_UNDEFINED
    )
    return (
        condition,
        P01EdgeLocation(
            kind="edge",
            source=to_display(reference.source),
            label=reference.label,
            undefined_target=reference.reference,
        ),
    )


# ── Step 2 — condition (iii), orphans under Reading A ────────────────────────────────────


def _condition_iii(graph: GraphModel) -> list[_Finding]:
    """F_iii: nodes participating in no edge at all (§1.4 Step 2; Reading A, DEC-11).

    Reading A counts the implicit sentinel wirings as participation, so the test is
    ``explicit + sentinel == 0`` where ``explicit`` is the in+out degree over edges built from
    ``ir.edges`` and ``sentinel`` is membership in ``entry``/``finish``. Both halves are asked
    of the shared model rather than of the IR: for an id in $V$, carrying an ``entry`` or
    ``finish`` wiring edge is exactly being a member of that list, so P-01 need not read
    ``ir.entry`` at all (:meth:`~gebra.verify.graph.GraphModel.degree` documents the
    equivalence).

    The splitter case §1.3 names — a single-node graph with ``entry == finish == n`` and no
    edges — passes here, which is what makes this Reading A rather than Reading B.

    Step 2's third term is DEC-28's: ``dynamic ← [id ∈ dynamic_sources]`` — "a dynamic edge
    wires its source". The edge inserted no member, so neither degree count sees it; membership
    in :attr:`~gebra.verify.graph.GraphModel.dynamic_sources` is what says the node
    participates. A dispatcher with no other edge and no sentinel wiring is therefore *not* an
    orphan — which is exactly the false FATAL edge-omission would have produced (PD-041
    rationale 3).

    The loop is ``for id in sorted(V_top)`` (DEC-33): a contained node with no edge of its own
    — every constituent an extractor emits, since a fragment mounts by containment and never by
    edge — is not an orphan; its containment root answers for its wiring. The ``negative-04``
    orphan is a top-level id and fails here exactly as before.
    """
    return [
        (ORPHAN_NODE, NodeLocation(kind="node", node=vertex))
        for vertex in _sorted_top_level(graph)
        if graph.degree(vertex, origins=("edges",)) == 0
        and graph.degree(vertex, origins=("entry", "finish")) == 0
        and vertex not in graph.dynamic_sources
    ]


# ── Step 3 — condition (i), forward reachability from START ──────────────────────────────


def _condition_i(graph: GraphModel) -> tuple[list[_Finding], tuple[NodeId, ...]]:
    """F_i, or its DEC-28 over-approximation: ``(findings, dynamic_dependent)`` (§1.4 Step 3).

    One BFS closure, O(|V| + |E*|). Unresolved references contributed no edge (Step 1), so a
    node reachable only through a dangling reference is correctly unreachable here — which is
    the cascade ``negative-03`` and ``mixed/04`` pin, reported alongside its root cause rather
    than instead of it.

    **The dynamic-dispatch over-approximation** (ratified — DEC-28 clause 1; PD-041). When
    some ``dynamic`` edge's *source* is statically reachable, the dispatcher may target any node
    at runtime, so static unreachability stops being a DEFENSIBLE claim and condition (i) MUST
    NOT fire for any node: the findings list is empty and the nodes it would have named are
    returned as ``dynamic_dependent`` for the witness — the coverage cost, priced in the DEC,
    surfaced rather than silent. When no dispatcher is reachable the dispatch can never run,
    and (i) runs as written with an empty second member. Exactly one of the two is non-empty,
    and on an ir 1.0 document the second always is.

    Both quantifications are over $V_{top}$ (DEC-33 (F), narrowing DEC-28's ``V ∖ reachable``
    deliberately): the diagnostic tracks the domain of the condition whose cost it prices, so a
    contained node is neither a finding nor a ``dynamic_dependent`` member — it is the witness's
    ``contained_nodes``, and the three lists stay disjoint.
    """
    reachable = graph.descendants(START_VERTEX)
    unreachable = tuple(vertex for vertex in _sorted_top_level(graph) if vertex not in reachable)
    if graph.reachable_dynamic_sources():
        return [], tuple(to_display(vertex) for vertex in unreachable)
    return [
        (NODE_UNREACHABLE_FROM_START, NodeLocation(kind="node", node=vertex))
        for vertex in unreachable
    ], ()


# ── Step 4 — condition (ii), sinks not wired to END ──────────────────────────────────────


def _condition_ii(graph: GraphModel) -> list[_Finding]:
    """F_ii: nodes with no outgoing edge in $G^*$ (§1.4 Step 4).

    Catalog-literal, and the ``finish`` wiring is why one scan suffices: a node listed in
    ``finish`` carries an edge to ``__end__``, so it is never a sink and needs no separate
    test. A node that is neither wired onward nor in ``finish`` strands execution — the
    ``negative-02`` case.

    Step 4's ``id ∉ dynamic_sources`` is DEC-28's: "a dynamic edge's source has a runtime
    out-route and is never a dead end". Its out-degree in $G^*$ is what the static edges make
    it — possibly zero — so the exclusion is by membership, not by degree. The comprehension's
    domain is $V_{top}$ (DEC-33 (G)): a contained sink — the last child of a ``seq`` frame's
    generated chain, say — is interior to its root and is not a dead end of the enclosing flow.

    Trap components are **not** checked here. §1.7 open item 4 names the gap, PD-007 Q1
    (VAL-D1, ratified 2026-07-24) disposed it, and DEC-12's closing line confirms it in the
    vault — "condition (ii) (trap components) … confirmed as written, no scope change". The
    strict alternative $V \\setminus \\texttt{ancestors}(\\texttt{\\_\\_end\\_\\_})$ would widen
    P-01's formal scope over structures P-02 already owns (DEC-05 D2: one root cause, one
    report), and it is drafted as a Phase-1 item instead. The gap is deliberate and named, not
    an oversight to close locally: closing it needs its own vault ruling.
    """
    return [
        (DEAD_END_NODE_NOT_WIRED_TO_END, NodeLocation(kind="node", node=vertex))
        for vertex in _sorted_top_level(graph)
        if not graph.out_edges(vertex) and vertex not in graph.dynamic_sources
    ]


# ── Helpers ──────────────────────────────────────────────────────────────────────────────


def _node_key(finding: _Finding) -> bytes:
    """The ledger §6 key of a node-anchored finding — Steps 2–4's ``sorted(V_top)`` order.

    Blocks (iii), (i) and (ii) anchor at a :class:`~gebra.verify.locations.NodeLocation`, and
    each is emitted per level in that level's ledger order; sorting the merged block by this key
    is §0.3's "applied once over that merged list" (DEC-39), and on one level it changes nothing.
    """
    _, location = finding
    if not isinstance(location, NodeLocation):  # pragma: no cover — blocks (iii)/(i)/(ii) only
        raise TypeError(f"a node-quantified P-01 finding anchors at a node, not {location!r}")
    return ledger_sort_key(location.node)


def _sorted_ids(ids: set[str] | frozenset[str]) -> tuple[NodeId, ...]:
    """A union of levels' node ids in ledger §6 order, report-side spelling — a witness list.

    §0.3 (DEC-39): node-quantified witness lists "take the union over levels, each level
    contributing its own set and the union sorted by the section's own comparator". P-01's
    comparator is the ledger's; on one level the result is the level's own list, in the order
    :attr:`~gebra.verify.graph.GraphModel.vertices` already carried.
    """
    return tuple(to_display(vertex) for vertex in sorted(ids, key=ledger_sort_key))


def _sorted_top_level(graph: GraphModel) -> tuple[str, ...]:
    """$V_{top}$ in ledger §6 order — the ``sorted(V_top)`` every one of Steps 2–4 iterates.

    §1.4 Step 2 opens with ``V_top ← { n ∈ V : no proper segment-prefix of n is in V }`` (§0.3
    containment convention; ratified — DEC-33, 2026-09-06) and Steps 2–4 quantify over it; the
    set itself is the shared model's, :attr:`~gebra.verify.graph.GraphModel.top_level_nodes`,
    computed once per document. Read off :attr:`~gebra.verify.graph.GraphModel.vertices`, which
    is already sorted by that comparator, so the O(|V| log |V|) term of §1.5 is paid once by the
    model rather than three times here.
    """
    top_level = graph.top_level_nodes
    return tuple(vertex for vertex in graph.vertices if vertex in top_level)


# Registration is what dispatch runs on, so it happens once, at import (registry note N8).
# It is deliberately not made re-entrant: `register_validator` refuses a second registration
# rather than replacing one silently, and the only way this line runs twice is two module
# identities for this file — a duplicated package on `sys.path`, or a reload — which is an
# environment defect worth failing loudly at import rather than resolving by guesswork.
register_validator(PROPERTY_SLUG, check_graph_well_formed)
