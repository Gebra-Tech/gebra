"""What an export and a freshness check answer with, and how they refuse.

Three value types and one error, all frozen dataclasses of plain data — the same posture
:mod:`gebra.lineage` and :mod:`gebra.snapshot` take, and for the same reason: two equal
answers are one value with one rendering, and nothing here reads a clock or a directory.

The audit export deliberately has **no model of its own for the document**. That document is
``REPORT-FORMAT-SPEC`` §1's :class:`~gebra.verify.RunReport` in the §6 snapshot profile —
ratified at CLI-01, superseding SD-07's provisional schema — so :class:`ExportOutcome` carries
the report rather than a shape wrapping it, and there is no second version line anywhere in
this package.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING

from gebra.versioning.models import Component, FormatMigration

if TYPE_CHECKING:
    from gebra.diff.workflow import WorkflowDiff
    from gebra.verify import RunReport

__all__ = [
    "AuditError",
    "AuditErrorReason",
    "ExportOutcome",
    "Freshness",
    "FreshnessOutcome",
]


class AuditErrorReason(str, Enum):
    """Why an export was refused — a stable code to branch on, never message text.

    Like :class:`~gebra.store.store.StoreErrorReason` and
    :class:`~gebra.lineage.engine.LineageErrorReason` these are artifact-integrity codes, not
    condition IDs: the PROPERTY-CATALOG-SPEC §0.4 registry neither contains nor needs them,
    and no verification envelope reports one. An export that cannot be written is a fault in
    the store or in this build, never a finding about the workflow.
    """

    REPORT_MISSING = "report-missing"
    """No export has been written for that version yet."""

    REPORT_UNREADABLE = "report-unreadable"
    """The file is there and is not a run report — unparseable, or carrying an unknown member."""

    SNAPSHOT_MISSING = "snapshot-missing"
    """An export names a version the store's index does not hold — nothing to validate against."""

    SUBJECT_MISSING = "subject-missing"
    """The report carries no ``subject``, so it cannot name the version it is about (§6.2)."""

    NO_VERDICT = "no-verdict"
    """The run reached no verdict (exit 2), so there is nothing about the version to audit.

    §2.4: "Exit ``2`` means no verdict was reached … Partial outcomes are deliberately not
    carried: exit 2 is 'no verdict', and a half-populated list invites reading one anyway." A
    file at the audit path is read as *the* audit record of a stored version, so writing an
    outcome-less one there is that same failure one level up — indistinguishable, to anything
    that lists ``reports/``, from a version that was audited.
    """

    INPUT_MODE = "input-mode"
    """``subject.input_mode`` is not ``"snapshot"`` — the profile's first obligation (§6.2)."""

    VERSION_MISMATCH = "version-mismatch"
    """``subject.version`` is not the V.S.F.E label the file is named for (§6.2 obligation 1)."""

    DIGEST_MISMATCH = "digest-mismatch"
    """``subject.graph_version`` is not the stored snapshot's (§6.2 obligation 2).

    §6.2 says what that means, in terms: "a report whose digest disagrees with its snapshot is
    a corrupt store, not a stale report".
    """


class AuditError(ValueError):
    """An export could not be produced, written or read back.

    Attributes:
        reason: The :class:`AuditErrorReason` — what to branch on.
        path: The file the fault is about.
    """

    def __init__(self, message: str, *, reason: AuditErrorReason, path: Path) -> None:
        super().__init__(message)
        self.reason = reason
        self.path = path


@dataclass(frozen=True)
class ExportOutcome:
    """One stored version, exported: the document and the file it went to.

    Attributes:
        version: The V.S.F.E label the export is about — the snapshot's own, which is also its
            file base name (PD-012).
        path: ``.gebra/reports/<version>.report.json``, as
            :meth:`~gebra.store.store.SnapshotStore.report_path` computes it.
        report: The document that was written, in memory. It is the
            :class:`~gebra.verify.RunReport` of REPORT-FORMAT-SPEC §1 and nothing wrapping it,
            so a caller that wants the gate, the thirteen outcomes or the SARIF projection has
            them without re-reading the file.
    """

    version: str
    path: Path
    report: RunReport


class Freshness(str, Enum):
    """What a freshness check found — five states, because none of them is another.

    An empty store is *not* a stale one: nothing changed, nothing was ever recorded, and the
    two want different words and different remedies. Collapsing them would tell a first-time
    user their definition had drifted. And a working definition that is the stored content
    under another ``ir_version`` stamp is *not* stale either: no content moved, no V.S.F.E
    counter moves (IR-SPEC §8 keeps format migrations out of the label), and the recorder
    refuses to record it — so calling it stale would prescribe a remedy the recorder declines
    (PD-059 D7b as ratified). Nor is a working definition that is a pure format migration of
    the stored one (card SD-15): read at the stored floor — the lowest ``ir_version`` the
    stored document's constructs require — it differs in nothing, no counter moves, and the
    recorder records it as a format migration.
    """

    FRESH = "fresh"
    """The store's current snapshot has the working definition's ``graph_version``."""

    STALE = "stale"
    """The store holds a snapshot and it is of different content — the case the CI check exists for."""

    UNSNAPSHOTTED = "unsnapshotted"
    """The store holds nothing, so there is no snapshot for the definition to agree with."""

    RESTAMPED = "restamped"
    """The working definition is the current snapshot's content under another ``ir_version``
    stamp — the digests differ, nothing the counters count does. The remedy is the caller's:
    re-stamp the working definition to the stored stamp, or record it after a real change."""

    MIGRATED = "migrated"
    """The working definition is a pure format migration of the current snapshot (IR-SPEC §8;
    card SD-15): its floor is above the stored one's, and once it is down-projected to the
    stored floor nothing differs, so no V.S.F.E counter moves. That comparison is made at the
    stored floor's resolution: an edit inside a construct the stored format could not carry —
    a node added inside a mounted graph the stored document holds as one node — is not seen
    by it (§8's disclosed blind spot). The remedy the recorder honours: record it, and the
    store writes the format migration under the current counters with a migration suffix."""


@dataclass(frozen=True)
class FreshnessOutcome:
    """The answer to "has this definition been snapshotted since it last changed?".

    The three optional members after ``state`` are populated exactly as far as the state supports, and
    that is enforced in :meth:`__post_init__` rather than left as a convention — an outcome
    that reported a stored digest for an empty store, or a diff for a fresh one, would be
    saying something no check could have observed.

    Attributes:
        state: Which of the four :class:`Freshness` cases holds.
        graph_version: The IR-SPEC §6 digest of the **working** definition — what was checked.
        store: The store directory the check was made against.
        version: The V.S.F.E label of the store's current snapshot; ``None`` when there is none.
        snapshot_graph_version: That snapshot's digest; ``None`` when there is none.
        diff: What the engine found between the stored snapshot and the working definition —
            present on :attr:`Freshness.STALE`, where the whole point is being able to say
            which of S/F/E moved (and, on a format-migration pair, its floors — the residual's
            class is what moved), on :attr:`Freshness.RESTAMPED`, where it carries the two
            stamps and the fact that nothing else moved (its ``stamp_only`` is true), and on
            :attr:`Freshness.MIGRATED`, where it carries the migration's two floors and an
            empty residual (its ``pure_format_migration`` is true). Absent when fresh, because
            equal digests are equal canonical forms and the diff engine short-circuits on
            exactly that comparison rather than building a graph to confirm it.
    """

    state: Freshness
    graph_version: str
    store: Path
    version: str | None = None
    snapshot_graph_version: str | None = None
    diff: WorkflowDiff | None = None

    def __post_init__(self) -> None:
        """Refuse an outcome that says more, or less, than its own state supports."""
        has_snapshot = self.state is not Freshness.UNSNAPSHOTTED
        if has_snapshot != (self.version is not None):
            raise ValueError("`version` names the current snapshot iff the store holds one")
        if has_snapshot != (self.snapshot_graph_version is not None):
            raise ValueError("`snapshot_graph_version` is the current snapshot's iff there is one")
        differs = self.state in (Freshness.STALE, Freshness.RESTAMPED, Freshness.MIGRATED)
        if differs != (self.diff is not None):
            raise ValueError(
                "a diff is carried exactly when the definition and the snapshot differ"
            )
        if self.state is Freshness.FRESH and self.snapshot_graph_version != self.graph_version:
            raise ValueError("a fresh outcome's two digests are one digest")
        if differs and self.snapshot_graph_version == self.graph_version:
            raise ValueError(f"a {self.state.value} outcome's two digests differ")
        if self.diff is not None and (
            (self.state is Freshness.RESTAMPED) != self.diff.stamp_only
            or (self.state is Freshness.MIGRATED) != self.diff.pure_format_migration
        ):
            raise ValueError(
                "a restamped outcome carries a stamp-only diff, a migrated outcome a pure format "
                "migration, and a stale outcome a diff that moved content — the state and the "
                "diff must tell one story"
            )

    @property
    def fresh(self) -> bool:
        """Whether the store already holds this definition — what a CI check fails on when
        false, except on :attr:`Freshness.RESTAMPED` and :attr:`Freshness.MIGRATED`, which the
        gate passes with a warning."""
        return self.state is Freshness.FRESH

    @property
    def format_migration(self) -> FormatMigration | None:
        """The pair's two floors when the working definition's floor is above the stored one's
        (IR-SPEC §8; card SD-15) — on a migrated outcome, and on a stale one whose residual
        moved content. ``None`` otherwise."""
        return None if self.diff is None else self.diff.format_migration

    @property
    def moved(self) -> tuple[Component, ...]:
        """Which V.S.F.E components moved, in label order; empty unless stale.

        Read off the diff's own bump class, so the components a message shows and the counters
        a re-snapshot would bump are one derivation (SD-02, SD-05). In label order rather than
        the frozenset's, which is :class:`~gebra.lineage.models.LineageStep`'s convention and
        the only order a V.S.F.E reader expects. Empty on a restamped outcome by definition.
        """
        if self.diff is None:
            return ()
        return tuple(component for component in Component if component in self.diff.bump_class)

    @property
    def stamps(self) -> tuple[str | None, str | None]:
        """The stored snapshot's and the working definition's ``ir_version``, when compared.

        Read off the diff's two anchors, so the stamps a message names are the ones the engine
        digested. ``(None, None)`` when no comparison was made (fresh, or an empty store).
        """
        if self.diff is None:
            return (None, None)
        return (self.diff.before.ir_version, self.diff.after.ir_version)

    @property
    def working_stamp_is_higher(self) -> bool | None:
        """On a restamped outcome, whether the *working* definition carries the higher stamp.

        The direction decides which remedy leads (:meth:`summary`, and the pytest gate's
        footer, which follows it): a working definition stamped above the stored one was
        over-stamped by hand and can simply be re-stamped down, while a stored snapshot stamped
        above the working one cannot be matched by an extraction — emitters MUST stamp the
        lowest sufficient minor (IR-SPEC §8) — so a real change is the remedy that leads.
        ``None`` on every other state.
        """
        if self.state is not Freshness.RESTAMPED:
            return None
        stored_stamp, working_stamp = self.stamps
        return _stamp_rank(working_stamp) > _stamp_rank(stored_stamp)

    def summary(self) -> str:
        """The check's answer as text — what a failing CI item prints, or a restamped one warns with.

        Says what was compared, what differs, and what to do about it. What it never says is
        whether the change is safe or breaking: P-12 ``evolution-safety`` is deferred out of
        Phase 0 (SOW §8; PD-006 R4), so a freshness check reports that content moved and which
        counters it moved, and stops there.
        """
        working = f"  working definition  {_elide(self.graph_version)}"
        store = f"  store               {self.store}"
        if self.state is Freshness.UNSNAPSHOTTED:
            lines = [
                (
                    "the store holds no snapshot, so the working definition has nothing to be "
                    "fresh against"
                ),
                store,
                working,
                "  record the first one: gebra.snapshot.snapshot(workflow, store=store)",
            ]
            return "\n".join(lines)
        stored = f"  snapshot {self.version:<10} {_elide(str(self.snapshot_graph_version))}"
        if self.state is Freshness.FRESH:
            lines = [
                "the store's current snapshot is the working definition",
                store,
                stored,
                working,
            ]
            return "\n".join(lines)
        if self.state is Freshness.RESTAMPED:
            # The pair PD-059 D7b names: the digests differ by the format stamp alone. Not
            # "changed" — no content moved — and not a recording the recorder would make, so
            # the remedy is the caller's and both stamps are named (IR-SPEC §8). Which remedy
            # comes first depends on the direction: an extracted working definition carries
            # the lowest sufficient stamp (§8's MUST on emitters), so when the *stored* stamp
            # is the higher one, re-stamping the working definition upward is a hand edit a
            # document may carry but no extraction produces — the real-change remedy leads.
            stored_stamp, working_stamp = self.stamps
            if not self.working_stamp_is_higher:
                remedy = (
                    "  record it after a real change: gebra.snapshot.snapshot(workflow, "
                    f"store=store) — or re-stamp a hand-authored working definition to "
                    f"ir_version {stored_stamp} (an extracted one carries the lowest "
                    "sufficient stamp and cannot be re-stamped upward by extraction)"
                )
            else:
                remedy = (
                    f"  re-stamp the working definition to ir_version {stored_stamp}, or record "
                    "it after a real change: gebra.snapshot.snapshot(workflow, store=store)"
                )
            lines = [
                (
                    "the working definition is the stored content under another ir_version "
                    "stamp — only the format stamp moved, nothing the counters count did"
                ),
                store,
                f"{stored}  ir_version {stored_stamp}",
                f"{working}  ir_version {working_stamp}",
                (
                    "  moved               the ir_version stamp alone — no content and no V.S.F.E "
                    "counter (IR-SPEC §8), so the store records nothing for it"
                ),
                remedy,
            ]
            return "\n".join(lines)
        migration = self.format_migration
        if self.state is Freshness.MIGRATED and migration is not None:
            # A pure format migration (IR-SPEC §8; card SD-15): the working definition's floor
            # is above the stored one's and its down-projection leaves no residual. Not
            # "changed" — read at the stored floor nothing differs — and the recorder records
            # it, so the remedy is the recorder's and the gate passes with this as a warning.
            stored_stamp, working_stamp = self.stamps
            lines = [
                (
                    "the working definition is a format migration of the stored snapshot — "
                    f"read at ir_version {migration.from_ir_version} it differs in nothing, so "
                    "no V.S.F.E counter moves"
                ),
                store,
                f"{stored}  ir_version {stored_stamp}",
                f"{working}  ir_version {working_stamp}",
                (
                    f"  moved               {migration.phrase()} (IR-SPEC §8) — nothing else at "
                    f"ir_version {migration.from_ir_version}; an edit inside a construct that "
                    "version could not carry is not seen by this comparison"
                ),
                (
                    "  record it: gebra.snapshot.snapshot(workflow, store=store) — the store "
                    f"keeps {self.version} and records the migrated definition as "
                    f"{_migrated_label(str(self.version), migration.to_ir_version)}, no "
                    "counter bumped"
                ),
            ]
            return "\n".join(lines)
        # An empty bump class beside two different digests, on a STALE outcome, is not the
        # stamp-only pair (that is RESTAMPED, above, and the value refuses to be built the
        # other way); it would be the diff engine's covering property failing — the shape the
        # recorder refuses as a coverage defect — and a check that printed an empty list there
        # would read as "nothing moved" beside two digests that say otherwise.
        moved = (
            ", ".join(component.value for component in self.moved)
            or "nothing the counters count — a coverage defect in the diff engine, not a "
            "workflow change; the store cannot record it"
        )
        lines = [
            (
                "the working definition is not the snapshot the store holds — it changed and "
                "was not re-snapshotted"
            ),
            store,
            stored,
            working,
            f"  moved               {moved}",
        ]
        if migration is not None:
            # A format migration *and* a workflow change (IR-SPEC §8): the counters above are
            # the residual's — the working definition down-projected to the stored floor.
            lines.append(
                f"  beside              {migration.phrase()} — the counters above are what "
                f"moved once the working definition is read at ir_version "
                f"{migration.from_ir_version} (IR-SPEC §8)"
            )
        lines.append("  record it: gebra.snapshot.snapshot(workflow, store=store)")
        return "\n".join(lines)


def _migrated_label(current: str, to_ir_version: str) -> str:
    """The label the recorder writes a pure format migration under, from the current one —
    or a description of it when the current label has no counters to carry."""
    from gebra.versioning import VersionFormatError, migration_label, parse_store_label

    try:
        return migration_label(parse_store_label(current)[0], to_ir_version)
    except VersionFormatError:
        return f"its counters with the suffix +ir{to_ir_version}"


def _stamp_rank(stamp: str | None) -> int:
    """Where a stamp sits in :data:`~gebra.ir.IR_VERSIONS`' ascending order; ``-1`` if nowhere.

    Only the *order* of two stamps is read, to choose which remedy leads (above); a stamp this
    build does not read cannot reach a freshness outcome, since the engine's floor refuses it
    first, so ``-1`` is defensive rather than a case.
    """
    from gebra.ir import IR_VERSIONS

    return IR_VERSIONS.index(stamp) if stamp in IR_VERSIONS else -1


def _elide(digest: str, *, keep: int = 16) -> str:
    """``sha256:5db68464…`` — enough hex to tell two digests apart in a message.

    The same elision the pytest plugin applies for the same reason: a message a person reads
    is not a place to compare 64 hex digits, and the full digest is on the outcome.
    """
    algorithm, _, hexdigest = digest.partition(":")
    if not hexdigest or len(hexdigest) <= keep:
        return digest
    return f"{algorithm}:{hexdigest[:keep]}…"
