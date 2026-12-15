"""Card SD-15 at the freshness check: a format migration is ``migrated``, a child edit stale.

IR-SPEC §8 (ratified DEC-39 §3.7): the freshness audit records a format-migration pair "as a
format migration". A working definition whose floor is above the stored snapshot's and whose
down-projection leaves no residual answers :attr:`~gebra.audit.Freshness.MIGRATED`: no
workflow content moved, no counter moves, and the remedy is one the recorder honours — record
it. A residual that moved content answers ``stale`` with the residual's counters and the
migration named beside them. Between two 1.2 documents an edit inside a mounted child is a
change like any other (DEC-39 §4): ``stale``, with the counters it moves, and the recorder takes
it — the remedy the outcome names exists (PD-059 D7b: "never fails without a remedy"; PD-104
§3.2 measured the failure with a remedy the recorder refused).
"""

from __future__ import annotations

import datetime
from pathlib import Path

import pytest
from hypothesis import given, settings

from gebra.audit import Freshness, freshness
from gebra.ir import WorkflowIR
from gebra.snapshot import record_document
from gebra.store import SnapshotStore
from gebra.versioning import Component, FormatMigration
from tests.diff.documents_1_2 import migration_pairs, mounted, restamped_floor

MOMENT = datetime.datetime(2026, 12, 15, tzinfo=datetime.timezone.utc)
S, F, E = Component.S, Component.F, Component.E
PHRASE = "format migration: ir_version 1.0 -> 1.2"


def _store_holding(path: Path, ir: WorkflowIR) -> SnapshotStore:
    store = SnapshotStore.for_project(path)
    record_document(ir, store=store, source="doc.yaml", extracted_at=MOMENT)
    return store


def test_a_pure_format_migration_is_migrated_with_the_recorders_remedy(tmp_path: Path) -> None:
    """PD-104 §3.2's first pair at the freshness check: it passed with a warning whose remedy —
    re-stamp to 1.0 — the loader refuses. Now: ``migrated``, and the remedy is a re-snapshot,
    which the recorder takes (asserted by taking it)."""
    newer = mounted(codomain=True, managed=True)
    store = _store_holding(tmp_path, restamped_floor(newer))

    outcome = freshness(newer, store=store)

    assert outcome.state is Freshness.MIGRATED
    assert not outcome.fresh
    assert outcome.moved == ()
    assert outcome.format_migration == FormatMigration(from_ir_version="1.0", to_ir_version="1.2")
    assert outcome.stamps == ("1.0", "1.2")
    summary = outcome.summary()
    assert PHRASE in summary
    assert "gebra.snapshot.snapshot(workflow, store=store)" in summary
    assert "re-stamp" not in summary

    recorded = record_document(newer, store=store, source="doc.yaml", extracted_at=MOMENT)
    assert recorded.version == "1.0.0.0+ir1.2"
    assert freshness(newer, store=store).state is Freshness.FRESH


def test_a_migration_beside_an_edit_is_stale_with_the_residuals_counters(tmp_path: Path) -> None:
    store = _store_holding(tmp_path, restamped_floor(mounted()))

    outcome = freshness(mounted(top_edit=True), store=store)

    assert outcome.state is Freshness.STALE
    assert outcome.moved == (S, F)
    assert outcome.format_migration is not None
    summary = outcome.summary()
    assert "moved               S, F" in summary
    assert PHRASE in summary


@pytest.mark.parametrize(
    ("child_edit", "moved"),
    [("node", (S, F)), ("contract", (F,)), ("state", (E,)), ("runtime", (F,)), ("entry", (S,))],
)
def test_an_edit_only_inside_a_child_is_stale_and_the_recorder_takes_it(
    tmp_path: Path, child_edit: str, moved: tuple[Component, ...]
) -> None:
    """PD-104 §3.2's second pair at the freshness check: it failed with a remedy the recorder
    refused. Now the counters it names are the ones the recorder bumps."""
    store = _store_holding(tmp_path, mounted())
    working = mounted(child_edit=child_edit)

    outcome = freshness(working, store=store)

    assert outcome.state is Freshness.STALE
    assert outcome.moved == moved
    assert outcome.format_migration is None
    assert "coverage defect" not in outcome.summary()
    recorded = record_document(working, store=store, source="doc.yaml", extracted_at=MOMENT)
    assert recorded.recorded
    assert freshness(working, store=store).state is Freshness.FRESH


def test_a_projection_that_leaves_no_node_is_refused_not_answered(tmp_path: Path) -> None:
    """DEC-43 §3.6, as the card records it: every surface that calls the down-projection
    answers its refusal. The freshness check and the plugin's programmatic half raise the
    helper's ``ValueError`` — a fault to report, never a freshness verdict (the
    ``gebra_freshness`` item lets it propagate, as it does the two document refusals
    ``check_freshness`` already names)."""
    from gebra.pytest_plugin import check_freshness
    from tests.diff.documents_1_2 import load

    store = _store_holding(
        tmp_path,
        load(
            {
                "ir_version": "1.0",
                "entry": "chain",
                "finish": "chain",
                "nodes": [{"id": "chain"}],
                "edges": [],
            }
        ),
    )
    hand_built = load(
        {
            "ir_version": "1.2",
            "entry": "chain/%assign[0]/x",
            "finish": "chain/%assign[0]/x",
            "nodes": [{"id": "chain/%assign[0]/x"}],
            "edges": [],
        }
    )

    with pytest.raises(ValueError, match="removes every node"):
        freshness(hand_built, store=store)
    with pytest.raises(ValueError, match="removes every node"):
        check_freshness(hand_built, store=store.path)


def test_the_restamped_state_is_untouched(tmp_path: Path) -> None:
    older = restamped_floor(mounted())
    store = _store_holding(tmp_path, older)

    outcome = freshness(older.model_copy(update={"ir_version": "1.2"}), store=store)

    assert outcome.state is Freshness.RESTAMPED
    assert outcome.format_migration is None


def test_a_migrated_outcome_must_carry_a_pure_format_migration(tmp_path: Path) -> None:
    """The outcome's invariants tell one story: a migrated state with a diff that moved
    content, or a stale one with a pure migration, is refused at construction."""
    from gebra.audit.models import FreshnessOutcome
    from gebra.diff import workflow_diff

    older = restamped_floor(mounted())
    pure = workflow_diff(older, mounted())
    edited = workflow_diff(older, mounted(top_edit=True))
    common = {
        "graph_version": pure.after.graph_version,
        "store": tmp_path,
        "version": "1.0.0.0",
        "snapshot_graph_version": pure.before.graph_version,
    }
    with pytest.raises(ValueError, match="one story"):
        FreshnessOutcome(state=Freshness.STALE, diff=pure, **common)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="one story"):
        FreshnessOutcome(
            state=Freshness.MIGRATED,
            diff=edited,
            **{**common, "graph_version": edited.after.graph_version},  # type: ignore[arg-type]
        )


@settings(max_examples=40, deadline=None)
@given(pair=migration_pairs())
def test_every_generated_migration_pair_is_migrated_or_stale_by_its_residual(
    tmp_path_factory: pytest.TempPathFactory, pair: tuple[WorkflowIR, WorkflowIR, WorkflowIR]
) -> None:
    from gebra.diff import workflow_diff

    older, edited, newer = pair
    store = _store_holding(tmp_path_factory.mktemp("fresh"), older)
    as_today = workflow_diff(older, edited)

    outcome = freshness(newer, store=store)

    assert outcome.format_migration == FormatMigration(from_ir_version="1.0", to_ir_version="1.2")
    if as_today.has_changes:
        assert outcome.state is Freshness.STALE
        assert set(outcome.moved) == set(as_today.bump_class)
    else:
        assert outcome.state is Freshness.MIGRATED
        assert outcome.moved == ()
    assert PHRASE in outcome.summary()
