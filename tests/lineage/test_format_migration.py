"""Card SD-15 at lineage: a format migration is listed as one, and compared as one.

IR-SPEC §8 (ratified DEC-39 §3.7): lineage records a format-migration pair "as a format
migration — the V.S.F.E label does not bump". :func:`gebra.lineage.lineage` reads it off the
history row the recorder wrote (index only, as every step is), and :func:`gebra.lineage.compare`
returns the diff of the two stored documents, which names the migration and classifies its
residual. A store with no migration row lists exactly as it did — the JSON goldens of
``tests/lineage/golden/`` are untouched.
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path

import pytest
from hypothesis import given, settings

from gebra.ir import WorkflowIR
from gebra.lineage import compare, dump_lineage, lineage, lineage_document
from gebra.snapshot import record_document
from gebra.store import SnapshotStore
from gebra.versioning import Component, FormatMigration
from tests.diff.documents_1_2 import migration_pairs, mounted, restamped_floor

MOMENT = datetime.datetime(2026, 12, 15, tzinfo=datetime.timezone.utc)
S, F, E = Component.S, Component.F, Component.E
MIGRATION = FormatMigration(from_ir_version="1.0", to_ir_version="1.2")


def _record(store: SnapshotStore, ir: WorkflowIR) -> str:
    return record_document(ir, store=store, source="doc.yaml", extracted_at=MOMENT).version


@pytest.fixture
def migrated_store(tmp_path: Path) -> SnapshotStore:
    """1.0.0.0 (an earlier release's document) → 1.0.0.0+ir1.2 (its 1.2 re-extraction) →
    1.0.1.0 (an edit inside the mounted child)."""
    store = SnapshotStore.for_project(tmp_path)
    newer = mounted(managed=True, barrier=True)
    assert _record(store, restamped_floor(newer)) == "1.0.0.0"
    assert _record(store, newer) == "1.0.0.0+ir1.2"
    assert _record(store, mounted(managed=True, barrier=True, child_edit="contract")) == "1.0.1.0"
    return store


def test_the_listing_names_the_migration_beside_an_empty_bump_class(
    migrated_store: SnapshotStore,
) -> None:
    rows = lineage(migrated_store).entries

    assert [row.version for row in rows] == ["1.0.0.0", "1.0.0.0+ir1.2", "1.0.1.0"]
    migration_step = rows[1].step
    assert migration_step is not None
    assert migration_step.format_migration == MIGRATION
    assert migration_step.content_changed
    assert migration_step.bump_class == ()
    assert migration_step.decreased == ()
    assert migration_step.forward
    edit_step = rows[2].step
    assert edit_step is not None
    assert edit_step.format_migration is None
    assert edit_step.bump_class == (Component.F,)


def test_the_listing_document_carries_the_member_only_where_a_row_records_one(
    migrated_store: SnapshotStore,
) -> None:
    document = lineage_document(lineage(migrated_store))
    entries = document["entries"]
    assert isinstance(entries, list)
    steps = [entry.get("step") for entry in entries if isinstance(entry, dict)]

    assert steps[0] is None
    assert isinstance(steps[1], dict)
    assert steps[1]["format_migration"] == {"from_ir_version": "1.0", "to_ir_version": "1.2"}
    assert isinstance(steps[2], dict)
    assert "format_migration" not in steps[2]
    assert json.loads(dump_lineage(lineage(migrated_store))) == document


def test_compare_names_the_migration_and_classifies_its_residual(
    migrated_store: SnapshotStore,
) -> None:
    pure = compare(migrated_store, "1.0.0.0", "1.0.0.0+ir1.2")
    assert pure.format_migration == MIGRATION
    assert pure.pure_format_migration
    assert pure.before.version == "1.0.0.0"
    assert pure.after.version == "1.0.0.0+ir1.2"

    across = compare(migrated_store, "1.0.0.0", "1.0.1.0")
    assert across.format_migration == MIGRATION
    # The child edit lies inside a level the 1.0 document carried as one vertex: part of the
    # migration at the older floor's resolution (§8's disclosed blind spot), never an edit.
    assert across.pure_format_migration

    child = compare(migrated_store, "1.0.0.0+ir1.2", "1.0.1.0")
    assert child.format_migration is None
    assert child.bump_class == {F}
    assert [level.carrier for level in child.levels] == ["book"]


def test_compare_answers_a_projection_that_leaves_no_node_with_the_refusal(
    tmp_path: Path,
) -> None:
    """DEC-43 §3.6: the store records a hand-built 1.2 document whose every node lies beneath a
    non-root ``assign`` frame as a first snapshot of its own store, so ``compare`` can meet the
    pair — and answers it with the down-projection's refusal, never a diff."""
    from tests.diff.documents_1_2 import load

    store = SnapshotStore.for_project(tmp_path)
    first = _record(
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
    other = SnapshotStore.for_project(tmp_path / "other")
    hand_built = load(
        {
            "ir_version": "1.2",
            "entry": "chain/%assign[0]/x",
            "finish": "chain/%assign[0]/x",
            "nodes": [{"id": "chain/%assign[0]/x"}],
            "edges": [],
        }
    )
    second = _record(other, hand_built)
    store.write(other.read(second).model_copy(update={"version": "1.1.0.0"}))

    with pytest.raises(ValueError, match="removes every node"):
        compare(store, first, "1.1.0.0")


@settings(max_examples=40, deadline=None)
@given(pair=migration_pairs())
def test_every_generated_migration_pair_lists_and_compares_as_one(
    tmp_path_factory: pytest.TempPathFactory, pair: tuple[WorkflowIR, WorkflowIR, WorkflowIR]
) -> None:
    """The step's migration is the row's, its bump class the residual's as the labels count
    it, and ``compare`` agrees with the recorder about both."""
    older, _edited, newer = pair
    store = SnapshotStore.for_project(tmp_path_factory.mktemp("lineage"))
    first = _record(store, older)
    second = _record(store, newer)

    step = lineage(store).entries[1].step
    diff = compare(store, first, second)

    assert step is not None
    assert step.format_migration == MIGRATION == diff.format_migration
    assert set(step.bump_class or ()) == set(diff.bump_class)
    assert step.content_changed
