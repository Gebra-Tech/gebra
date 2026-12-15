"""The whole-workflow diff — topology, contracts and Σ together, with the V.S.F.E bump class.

This is the card's engine: :func:`workflow_diff` puts SD-04's topology diff beside the
contract and state-schema deltas of :mod:`gebra.diff.contracts` and :mod:`gebra.diff.state`,
and **derives the V.S.F.E bump class from those categories** — S when the topology moved, F
when a contract did, E when Σ did (brief D-11 In-Scope 4–5, W6; SOW §1's vocabulary table).

**The bump class is read off the deltas, not computed a second time.** Each delta is built to
mirror its component's canonical slice exactly (see those modules), so
:attr:`WorkflowDiff.bump_class` is a union over "is this delta non-empty", and the invariant
that matters — ``bump_class == changed_components(before, after)``, the version engine's own
answer — is a *test*, not a definition. It has to be: if the two ever disagreed in the
direction of under-reporting, one workflow content would land under a label another content
already has, and PD-012 makes that label a file name.

**One category exists only to keep that true**, and is worth stating plainly.
:attr:`~WorkflowDiff.regrouped` reports that the authored ``edges[]`` array moved while every
expanded route stayed put. IR-SPEC §2.4 has consumers label-expand conditional edges "before
any graph algorithm runs", so two routers merged into one — or one split into two, or an
empty ``path_map`` router added — leave the routing graph identical and the canonical bytes
different. The graph diff is right to report nothing; the S counter is right to move, because
S counts the ``edges`` field. Without this flag the derivation would silently drop that case.

**And two document classes are refused rather than reported.** The deltas mirror their slices
on every document whose node ids are unique — which IR-SPEC §2.1 makes a MUST (ratified
DEC-22), with §6.2's sort totality following from it. A document repeating an id has no total
canonical node order, so the tied entries' authored order reaches the digest (which §6.4
excludes), and every delta here is keyed by id, so reporting one would collapse it and
under-report both S and F. :func:`~gebra.diff.topology.resolve_subject` refuses it before
anything else runs, and refuses on the same terms a document stamped below the ``ir_version``
its constructs require (§2.5 note 7, DEC-34). Both checks are floors rather than the
enforcement point: each constraint is on the model itself (cards IR-07 and IR-08), so no
*loaded* document can violate either — the floors cover a model built past validation with
``model_copy(update=...)``, which this engine can still be handed.

**A ``dynamic`` edge is diffed, not declined.** The ir 1.1 kind (DEC-28) has no target, and
its descriptor says so — :class:`~gebra.diff.models.EdgeRef` with ``target=None`` — so two
documents differing only in such an edge report it under ``topology.edges`` and bump S, never
diffing as unchanged (PD-059, card SD-13; the decline it replaced was PD-044 D11's interim
posture).

**ir 1.2: every member is in a slice, and each child level is diffed** (card SD-15; DEC-39
§4, DEC-40 §4). A node's ``barriers`` groups are topology, reported by
:attr:`WorkflowDiff.barriers`; a mounted child's ``subgraph`` is a document of its own level,
diffed by the same steps and reported per carrier in :attr:`WorkflowDiff.levels`, its topology
bumping S, its contracts and ``runtime`` F and its Σ E. So two 1.2 documents that differ only
inside a child are classified like any pair, never refused as a coverage defect.

**And one hash-scope member is outside every slice: the ``ir_version`` stamp.** IR-SPEC §8 keeps
format migrations out of the V.S.F.E label ("two migration regimes, never conflated"), so a
working definition that differs from a stored one in its stamp alone — an over-stamped twin,
admitted at the loader by DEC-34 — moves the digest and no counter. That pair is one exception
to ``has_changes == not identical``: :attr:`WorkflowDiff.stamp_only` names it, both anchors
carry the stamps, and every surface above this engine reports it as what it is rather than as
a change (the recorder's ``no-version-movement``, ``gebra diff``'s stamp line, the freshness
check's ``restamped`` state — PD-059 D7b as ratified).

**The other exception is the pure format migration** (IR-SPEC §8, ratified DEC-39 §3.7; card
SD-15). When the newer document's floor — the lowest ``ir_version`` its constructs require — is
above the older's, the pair is a format migration
(:func:`~gebra.versioning.classify.format_migration`), carried on
:attr:`WorkflowDiff.format_migration`, and every delta here is the pair's *residual*: the
older document against the newer one down-projected to the older's floor
(:func:`~gebra.ir.models.down_project`). An empty residual is a pure format migration
(:attr:`WorkflowDiff.pure_format_migration`): the digests differ, no counter moves, and the
recorder writes it as a format migration rather than refusing it. A non-empty residual is a
format migration *and* a workflow change, its deltas classified as any pair's are. The
anchors always name the two documents as handed in.

**What this diff never says is whether a change is safe.** P-12 ``evolution-safety`` has no
validator in this release (its registry row is ``deferred-to-phase-1``; the Phase-0
deferral was ratified in PD-006 R4 with the owner's signature), and PD-006's checklist §S2
requires the diff to carry "the deferred-P-12 marker and no
safe/breaking wording". :attr:`WorkflowDiff.evolution_safety` is that marker, and it is
deliberately **not a new shape**: it is the same structured
:class:`~gebra.verify.registry.NotImplementedMarker` the property registry answers with for
every property with no validator in this release (``status="deferred-to-phase-1"``), so a
per-version audit export
carrying P-01…P-13 markers and a diff carry one vocabulary, not two. The field sits exactly
where a classification would go — occupied by the statement that there is none.

So a reader gets three structural facts and one honest absence: *what* moved, *which counters*
that bumps, and that nothing here graded the change.

Nothing in this module imports langgraph, opens a socket, or executes anything (WA-07): the
inputs are IR models and snapshots, and there is no user object in reach to invoke.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from gebra.diff.contracts import ContractsDelta, contracts_delta
from gebra.diff.levels import BarriersChanged, LevelDiff, barriers_delta, level_diffs
from gebra.diff.models import DiffAnchor, TopologyDiff
from gebra.diff.state import StateDelta, state_delta
from gebra.diff.topology import DiffSubject, resolve_subject, topology_deltas
from gebra.ir.canonical import canonical_foreign_bytes
from gebra.verify.registry import NotImplementedMarker, not_implemented
from gebra.versioning.classify import canonical_view, down_projected, format_migration
from gebra.versioning.models import Component, FormatMigration, Version

__all__ = [
    "EVOLUTION_SAFETY_DEFERRED",
    "WorkflowDiff",
    "workflow_diff",
]

#: The deferred-P-12 marker every :class:`WorkflowDiff` carries — the property registry's own
#: answer for ``evolution-safety``, reused rather than restated. PD-006 R4 (owner-signed,
#: 2026-07-24) reads brief D-11's P-12 clauses down to SOW §8's exclusion for Phase 0, and its
#: checklist §S2 requires this marker in diff output. Immutable (a frozen ``ReportModel``), so
#: one instance is shared by every diff.
EVOLUTION_SAFETY_DEFERRED: Final[NotImplementedMarker] = not_implemented("evolution-safety")


@dataclass(frozen=True, slots=True)
class WorkflowDiff:
    """Everything that moved between two workflow definitions, and which counters that bumps.

    The three *component slices* partition the ``graph_version`` hash scope: between them, S,
    F and E cover the whole canonical document except ``ir_version``, which IR-SPEC §8 puts in
    the other migration regime entirely ("two migration regimes, never conflated" — a format
    migration is not a workflow migration). The *deltas* mirror those slices on every document
    this engine accepts (see the module docstring on the two it refuses) — at every level, since
    ir 1.2 (:attr:`barriers`, :attr:`levels`) — and that is what makes :attr:`has_changes` and
    ``not`` :attr:`identical` the same answer here, with two exceptions: a pair differing in the
    ``ir_version`` stamp alone (:attr:`stamp_only`), and a pure format migration
    (:attr:`pure_format_migration`). Neither is identical, and neither has changes.

    Attributes:
        topology: Nodes, edges and START/END wiring — SD-04's diff, over networkx.
        contracts: ``nodes[].annotations`` and the graph-level ``runtime`` block.
        state: The state schema Σ.
        regrouped: Whether the authored ``edges[]`` array moved while every expanded route
            stayed put — routers merged or split, or an empty ``path_map`` router added or
            dropped. Nothing routes differently; the digest and the S counter still move (see
            the module docstring). Independent of :attr:`topology`: both can be non-empty.
        evolution_safety: The deferred-P-12 marker (:data:`EVOLUTION_SAFETY_DEFERRED`). Not a
            verdict, and not a pass — the structured statement that no safe/breaking
            classification was reached, because no P-12 validator ships in this release.
        barriers: The top-level nodes whose ``barriers`` groups moved (ir 1.2, IR-SPEC §3.11)
            — topology, so S (DEC-40 §4; card SD-15).
        levels: Each top-level carrier whose ``subgraph`` differs, diffed as a level of its
            own and recursively (ir 1.2, IR-SPEC §3.8; DEC-39 §4; card SD-15).
        format_migration: The pair's two floors when it is a format migration (IR-SPEC §8,
            DEC-39 §3.7) — the newer document's lowest sufficient ``ir_version`` above the
            older's — and ``None`` otherwise. When set, every delta above is the residual: the
            older document against the newer one down-projected to the older's floor.
    """

    topology: TopologyDiff
    contracts: ContractsDelta = field(default_factory=ContractsDelta)
    state: StateDelta = field(default_factory=StateDelta)
    regrouped: bool = False
    evolution_safety: NotImplementedMarker = field(default=EVOLUTION_SAFETY_DEFERRED)
    barriers: tuple[BarriersChanged, ...] = ()
    levels: tuple[LevelDiff, ...] = ()
    format_migration: FormatMigration | None = None

    @property
    def before(self) -> DiffAnchor:
        """The side compared from, named by its recomputed ``graph_version`` (and its
        V.S.F.E label, when it came from a snapshot)."""
        return self.topology.before

    @property
    def after(self) -> DiffAnchor:
        """The side compared to."""
        return self.topology.after

    @property
    def bump_class(self) -> frozenset[Component]:
        """Which of S, F and E this diff bumps — derived from the categories above.

        ``S`` iff the topology moved, the routers were regrouped or a node's ``barriers``
        moved; ``F`` iff a node contract or the ``runtime`` block moved; ``E`` iff Σ moved —
        and each also iff it moved in a child level (:attr:`levels`, the same reading per
        level). Never ``V``: the frozen package defines S, F and E and says nothing about what
        V counts, so the version engine carries it through untouched
        (:class:`~gebra.versioning.models.Component`). On a format-migration pair it is the
        residual's class (:attr:`format_migration`).

        Equal to :func:`~gebra.versioning.classify.changed_components` over the same pair —
        held by property test rather than by construction, because the whole point of
        deriving it here is that the two can be checked against each other.
        """
        selected: set[Component] = set()
        if self.topology.has_changes or self.regrouped or self.barriers:
            selected.add(Component.S)
        if self.contracts:
            selected.add(Component.F)
        if self.state:
            selected.add(Component.E)
        for level in self.levels:
            selected |= level.bump_class
        return frozenset(selected)

    def bump(self, current: Version) -> Version:
        """``current`` with every component of :attr:`bump_class` incremented by one.

        The one-call surface a snapshot writer wants: ``current`` is the label of the
        snapshot being compared against — the store's *current* version, for
        :mod:`gebra.snapshot` — and the result is the label the working workflow gets. Nothing is
        reset — S, F and E are independent counters over their own domains (D-11 In-Scope 2's
        "and/or"), so ``1.4.2.0`` with a topology and a schema change becomes ``1.5.2.1``.

        An identical pair returns ``current`` unchanged. Whether an unchanged workflow is
        re-snapshot at all is :mod:`gebra.snapshot`'s idempotency policy, not this engine's.

        Raises:
            VersionFormatError: with reason ``TOO_LONG`` if the bumped label could no longer
                be a snapshot's file name.
        """
        return current.bump(*self.bump_class)

    @property
    def identical(self) -> bool:
        """Whether the two sides carry one ``graph_version`` — byte-equal canonical content.

        ``True`` implies every delta is empty and :attr:`bump_class` is empty (the engine
        short-circuits on it).
        """
        return self.topology.identical

    @property
    def has_changes(self) -> bool:
        """Whether anything the counters count moved — equivalently, whether any counter bumps.

        Unlike :attr:`TopologyDiff.has_changes <gebra.diff.models.TopologyDiff.has_changes>`,
        which is silent about contracts and Σ, this one is total over the three V.S.F.E
        slices: it is ``False`` exactly when :attr:`identical` is ``True`` — except on two
        pairs whose digests differ while no counter moves: one that differs in the
        ``ir_version`` stamp alone, the one hash-scope member outside every slice
        (:attr:`stamp_only`), and a pure format migration, whose residual is empty
        (:attr:`pure_format_migration`). That agreement, and its two exceptions, are checked
        over constructed and generated pairs, not assumed — the diff-level face of the version
        engine's covering property.
        """
        return bool(self.bump_class)

    @property
    def stamp_only(self) -> bool:
        """Whether the two sides differ in their ``ir_version`` stamp and in nothing else.

        One of the two cases :attr:`identical` and :attr:`has_changes` are both ``False``: the
        digests differ (the stamp is inside IR-SPEC §6.4's scope) while no V.S.F.E counter
        moves (§8 keeps format migrations out of the label), and the two documents' floors are
        equal — a pair whose floors differ is a format migration (:attr:`format_migration`),
        never this. Every surface above this engine reports the pair as a stamp move and
        nothing more — the recorder refuses it as ``no-version-movement``, ``gebra diff``
        renders one line naming both stamps, the freshness check answers ``restamped`` with the
        remedy the recorder honours (PD-059 D7b as ratified). The two stamps are on
        :attr:`before` and :attr:`after`, and the answer reads them: it is ``True`` only when
        they differ, which is what the anchors carry them for. The deltas mirror their slices
        (held by test against :func:`~gebra.versioning.classify.changed_components`), so on
        every pair this engine accepts that is no format migration the stamps differ exactly
        when the digests differ and no delta does; were that covering property ever to fail,
        the pair would show as neither identical nor changed nor stamp-only nor a format
        migration — the coverage defect the recorder already names, never a stamp move
        reported over two equal stamps.
        """
        return (
            not self.identical
            and not self.has_changes
            and self.format_migration is None
            and self.before.ir_version != self.after.ir_version
        )

    @property
    def pure_format_migration(self) -> bool:
        """Whether the pair is a format migration whose residual is empty (IR-SPEC §8).

        The newer document's floor is above the older's, and once the newer one is
        down-projected to the older's floor the two canonical forms are byte-equal apart from
        ``ir_version`` — so the digests differ and no V.S.F.E counter moves. The comparison is
        made at the older floor's resolution: an edit inside a construct the older minor
        could not carry is not seen by it (IR-SPEC §8's disclosed blind spot). The store records it as a format migration (the V.S.F.E label does
        not bump — DEC-39 §3.7), the freshness check answers ``migrated``, and ``gebra diff``
        renders the one line :meth:`~gebra.versioning.models.FormatMigration.phrase` writes.
        """
        return self.format_migration is not None and not self.identical and not self.has_changes


def workflow_diff(before: DiffSubject, after: DiffSubject) -> WorkflowDiff:
    """The full delta from ``before`` to ``after``, with its V.S.F.E bump class.

    Args:
        before: The side compared from — a ``WorkflowIR``, or a ``Snapshot`` whose ``version``
            label then appears on the anchor.
        after: The side compared to.

    Returns:
        The delta. ``added`` members throughout are present only on the ``after`` side;
        swapping the arguments swaps those members and the before/after halves of every
        changed entry, and leaves :attr:`~WorkflowDiff.bump_class` the same — a bump class
        names domains that moved, not a direction they moved in — except on a format-migration
        pair, which is one-directional (IR-SPEC §8): swapped, the newer document is the
        ``before`` side, nothing is down-projected, and the diff reports what it sees.

    Raises:
        ValueError: if a ``Snapshot``'s stored ``graph_version`` is not the digest of its own
            IR (IR-SPEC §6.1 step 9) — refused rather than diffed under a wrong anchor — or,
            on a format-migration pair, if the down-projection of ``after`` would leave no node
            (DEC-43 §3.6: a hand-built document with no projection, so no residual to report).
        CanonicalizationError: if an IR carries a value the canonical form refuses (IR-SPEC
            §6.1 step 5); such a document has no digest to anchor on.
    """
    before_ir, before_anchor = resolve_subject(before)
    after_ir, after_anchor = resolve_subject(after)
    if before_anchor.graph_version == after_anchor.graph_version:
        return WorkflowDiff(
            topology=topology_deltas(
                before_ir, after_ir, before_anchor=before_anchor, after_anchor=after_anchor
            )
        )

    # The residual (IR-SPEC §8): on a format-migration pair the newer side is compared at the
    # older's floor, and the anchors still name the two documents as handed in.
    migration = format_migration(before_ir, after_ir)
    compared = down_projected(before_ir, after_ir)
    topology = topology_deltas(
        before_ir, compared, before_anchor=before_anchor, after_anchor=after_anchor
    )
    before_view = canonical_view(before_ir)
    after_view = canonical_view(compared)
    return WorkflowDiff(
        topology=topology,
        contracts=contracts_delta(before_view, after_view),
        state=state_delta(before_view, after_view),
        regrouped=not topology.edges
        and canonical_foreign_bytes(before_view["edges"])
        != canonical_foreign_bytes(after_view["edges"]),
        barriers=barriers_delta(before_view, after_view),
        levels=level_diffs(before_ir, compared, before_view, after_view),
        format_migration=migration,
    )
