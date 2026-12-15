"""Card SD-15 at the recorder: a format migration is recorded as one, and a child is a level.

IR-SPEC §8 (ratified DEC-39 §3.7): "the store, the diff, lineage and the freshness audit record
it as a format migration — the V.S.F.E label does not bump". The recorder writes a pure format
migration under the store's current counters with the ``+ir<minor>`` suffix — a file of its
own, so the snapshot it migrates is never rewritten (PD-012: the store is append-only) — and
the history row of the migrated snapshot records the two floors, moving ``store_version`` to
``"1.1"``. A non-empty residual bumps what it moves, and its row records the migration too.
Between two 1.2 documents an edit inside a mounted child is a change like any other (DEC-39
§4), recorded with the counters it moves — never refused as a coverage defect (PD-104 §3.2).

The live half extracts sentinel-guarded workflows (every node body raises if it runs, recording
into ``sentinel_graph.TRIPPED`` first): a direct mount and an all-of barrier, each recorded as an
earlier release's document would be and then re-snapshot from its source.
"""

from __future__ import annotations

import datetime
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings

from gebra.extraction import extract
from gebra.ir import WorkflowIR
from gebra.snapshot import SnapshotError, SnapshotErrorReason, record_document, snapshot
from gebra.store import SnapshotStore
from gebra.versioning import Component, FormatMigration
from tests.diff.documents_1_2 import load, migration_pairs, mounted, restamped_floor
from tests.sample_workflows import sentinel_graph
from tests.sample_workflows.sentinel_graph import build_barrier_graph
from tests.sample_workflows.sentinel_subgraphs import build_direct_mount_parent

MOMENT = datetime.datetime(2026, 12, 15, tzinfo=datetime.timezone.utc)
S, F, E = Component.S, Component.F, Component.E


@pytest.fixture
def store(tmp_path: Path) -> SnapshotStore:
    return SnapshotStore.for_project(tmp_path)


@pytest.fixture(autouse=True)
def _no_sentinel_ran() -> Iterator[None]:
    sentinel_graph.TRIPPED.clear()
    yield
    assert sentinel_graph.TRIPPED == [], "extraction ran a node body"


def _record(store: SnapshotStore, ir: WorkflowIR, source: str = "doc.yaml") -> Any:
    return record_document(ir, store=store, source=source, extracted_at=MOMENT)


def test_a_pure_format_migration_is_recorded_under_the_current_counters(
    store: SnapshotStore,
) -> None:
    """PD-104 §3.2's first pair at the recorder: it used to exit 2 ("no version movement").
    Now the 1.2 document is recorded as a format migration — no counter moves, a new file
    carries it, and the 1.0 snapshot's bytes do not move."""
    newer = mounted(barrier=True, codomain=True, managed=True)
    older = restamped_floor(newer)
    first = _record(store, older)
    stored_bytes = first.path.read_bytes()
    meta_before = store.meta_path.read_text(encoding="utf-8")
    assert "store_version: '1.0'" in meta_before or 'store_version: "1.0"' in meta_before

    outcome = _record(store, newer)

    assert outcome.recorded
    assert outcome.version == "1.0.0.0+ir1.2"
    assert outcome.previous == "1.0.0.0"
    assert outcome.bump_class == frozenset()
    assert outcome.format_migration == FormatMigration(from_ir_version="1.0", to_ir_version="1.2")
    assert outcome.path.name == "1.0.0.0+ir1.2.yaml"
    assert first.path.read_bytes() == stored_bytes  # no in-place rewrite
    meta = store.read_meta()
    assert meta.store_version == "1.1"
    assert meta.current == "1.0.0.0+ir1.2"
    (row_before, row) = meta.history
    assert row_before.format_migration is None
    assert row.format_migration is not None
    assert (row.format_migration.from_ir_version, row.format_migration.to_ir_version) == (
        "1.0",
        "1.2",
    )
    assert store.read("1.0.0.0+ir1.2").ir == newer
    assert store.check().ok


def test_the_migrated_snapshot_is_the_baseline_later_edits_bump_from(
    store: SnapshotStore,
) -> None:
    """The first 1.2 document is where interior edits become diffable (§8): unchanged, it
    records nothing; an edit inside the child bumps the counters the label carried."""
    newer = mounted()
    _record(store, restamped_floor(newer))
    _record(store, newer)

    again = _record(store, newer)
    assert not again.recorded
    assert again.version == "1.0.0.0+ir1.2"

    edited = _record(store, mounted(child_edit="node"))
    assert edited.version == "1.1.1.0"
    assert edited.previous == "1.0.0.0+ir1.2"
    assert edited.format_migration is None
    assert store.read_meta().history[-1].format_migration is None


@pytest.mark.parametrize(
    ("child_edit", "label"),
    [("node", "1.1.1.0"), ("contract", "1.0.1.0"), ("state", "1.0.0.1"), ("runtime", "1.0.1.0")],
)
def test_an_edit_only_inside_a_child_is_recorded_with_the_counters_it_moves(
    store: SnapshotStore, child_edit: str, label: str
) -> None:
    """PD-104 §3.2's second pair at the recorder: two 1.2 documents that differ only inside a
    child used to exit 2 with the coverage-defect refusal. Equal floors: no migration, and the
    child's level is classified — topology S, contracts and ``runtime`` F, Σ E."""
    _record(store, mounted())

    outcome = _record(store, mounted(child_edit=child_edit))

    assert outcome.version == label
    assert outcome.format_migration is None
    assert store.read_meta().store_version == "1.0"


def test_a_migration_beside_an_edit_bumps_the_edit_and_records_the_migration(
    store: SnapshotStore,
) -> None:
    _record(store, restamped_floor(mounted()))

    outcome = _record(store, mounted(top_edit=True))

    assert outcome.version == "1.1.1.0"
    assert outcome.bump_class == {S, F}
    assert outcome.format_migration == FormatMigration(from_ir_version="1.0", to_ir_version="1.2")
    row = store.read_meta().history[-1]
    assert row.version == "1.1.1.0"
    assert row.format_migration is not None


def test_a_dynamic_edge_that_raises_the_floor_is_a_migration_and_an_s_move(
    store: SnapshotStore,
) -> None:
    """DEC-45 §3.8: a ``dynamic`` edge the re-extraction gains raises a 1.0 document's floor to
    1.1 — a format migration (the 1.1 event names no extraction-populated construct, so nothing is
    down-projected) and a workflow change, its residual the edge, an S move. Documents built by
    hand: the 1.0 document an earlier release wrote, and the same with the ruled edge."""
    older = restamped_floor(mounted(acyclic=True))
    _record(store, older)
    data = older.model_dump(mode="json", by_alias=True, exclude_none=True)
    data["edges"].append({"kind": "dynamic", "from": "audit"})
    data["ir_version"] = "1.1"
    newer = load(data)

    from gebra.audit import Freshness, freshness

    check = freshness(newer, store=store)
    assert check.state is Freshness.STALE
    assert check.moved == (S,)
    outcome = _record(store, newer)

    assert outcome.version == "1.1.0.0"
    assert outcome.bump_class == {S}
    assert outcome.format_migration == FormatMigration(from_ir_version="1.0", to_ir_version="1.1")
    row = store.read_meta().history[-1]
    assert row.format_migration is not None
    assert row.format_migration.to_ir_version == "1.1"


def test_the_stamp_only_pair_is_still_refused(store: SnapshotStore) -> None:
    older = restamped_floor(mounted())
    _record(store, older)

    with pytest.raises(SnapshotError) as refused:
        _record(store, older.model_copy(update={"ir_version": "1.2"}))

    assert refused.value.reason is SnapshotErrorReason.NO_VERSION_MOVEMENT
    assert "ir_version stamp and in nothing else" in str(refused.value)
    assert len(store.read_meta().history) == 1


def test_a_projection_that_leaves_no_node_is_refused_and_nothing_is_written(
    store: SnapshotStore,
) -> None:
    """DEC-43 §3.6: the recorder answers ``down_project``'s refusal — a ValueError naming the
    cause — and writes nothing."""
    _record(
        store,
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
        _record(store, hand_built)

    assert [row.version for row in store.read_meta().history] == ["1.0.0.0"]


# ── Live: re-snapshotting an unchanged source after an earlier release's snapshot ──────────


@pytest.mark.parametrize(
    "build", [build_direct_mount_parent, build_barrier_graph], ids=["mounted-graph", "barrier"]
)
def test_re_snapshotting_an_unchanged_source_records_a_format_migration(
    store: SnapshotStore, build: Any
) -> None:
    """The source extracts to a 1.2 document today; the snapshot an earlier release wrote of
    it is that document at its older floor (IR-SPEC §8's down-projection, which IR-10's
    invariance vectors hold to the earlier writer's bytes). Re-snapshotting records a format
    migration — and never runs a node."""
    envelope = extract(build())
    assert envelope.ir.ir_version == "1.2"
    older = restamped_floor(envelope.ir)
    _record(store, older, source="earlier-release")

    outcome = snapshot(build(), store=store, source="tests:build", extracted_at=MOMENT)

    assert outcome.version == "1.0.0.0+ir1.2"
    assert outcome.bump_class == frozenset()
    assert outcome.format_migration is not None
    assert outcome.format_migration.to_ir_version == "1.2"
    # Nothing ran: the extractions above recorded no sentinel. The armed control, in the same
    # test: the node bodies this very source binds — read off a fresh build of it, one per level
    # it holds (the top level's `plan_step`; for the mounted graph, its child level's
    # `book_leg` too) — each record into TRIPPED and raise when called, so an empty ledger
    # above is evidence (the autouse fixture checks it again at teardown).
    assert sentinel_graph.TRIPPED == []
    source = build()
    bodies = [source.nodes["plan_step"].runnable.func]
    if "legs" in source.nodes:
        bodies.append(source.nodes["legs"].runnable.builder.nodes["book_leg"].runnable.func)
    for body in bodies:
        with pytest.raises(sentinel_graph.SentinelExecutedError):
            body({"query": "q", "plan": "", "answer": ""})
        assert sentinel_graph.TRIPPED != []
        sentinel_graph.TRIPPED.clear()


# ── Generated: every migration pair is recorded as one ─────────────────────────────────────


@settings(max_examples=40, deadline=None)
@given(pair=migration_pairs())
def test_every_generated_migration_pair_is_recorded_as_one(
    tmp_path_factory: pytest.TempPathFactory, pair: tuple[WorkflowIR, WorkflowIR, WorkflowIR]
) -> None:
    """A pure pair is recorded under the counters with the suffix; an edited one bumps exactly
    what the 1.0 pair would; both rows record the migration's floors."""
    older, edited, newer = pair
    store = SnapshotStore.for_project(tmp_path_factory.mktemp("migration"))
    _record(store, older)
    from gebra.diff import workflow_diff

    as_today = workflow_diff(older, edited)

    outcome = _record(store, newer)

    assert outcome.format_migration == FormatMigration(from_ir_version="1.0", to_ir_version="1.2")
    assert outcome.bump_class == as_today.bump_class
    if as_today.has_changes:
        assert "+ir" not in outcome.version
    else:
        assert outcome.version == "1.0.0.0+ir1.2"
    row = store.read_meta().history[-1]
    assert row.format_migration is not None
    assert store.read_meta().store_version == "1.1"
