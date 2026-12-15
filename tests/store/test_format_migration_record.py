"""Card SD-15 at the store layer: the history row's ``format_migration`` and ``store_version``.

DEC-39 §3.8 puts the format migration's record in the store's layout (PD-012), never in the
§4.1 envelope: the row of the snapshot that records a migrated document names the two floors.
The member is optional and written as no member at all when absent, so every store a release
before it wrote reads and writes byte for byte as it did; a store holding such a row is stamped
``store_version: "1.1"`` — the lowest layout its rows need — and a ``"1.0"`` stamp over one is
refused at load, as a ``"1.0"`` reader would refuse the member.
"""

from __future__ import annotations

import pydantic
import pytest

from gebra.store import (
    FormatMigrationRecord,
    SnapshotRecord,
    StoreMeta,
    dump_meta,
    load_meta,
)

DIGEST = "sha256:" + "a" * 64
OTHER = "sha256:" + "b" * 64


def _row(
    version: str, digest: str, migration: FormatMigrationRecord | None = None
) -> SnapshotRecord:
    return SnapshotRecord(
        version=version,
        graph_version=digest,
        created_at="2026-12-15T00:00:00Z",
        format_migration=migration,
    )


MIGRATION = FormatMigrationRecord(from_ir_version="1.1", to_ir_version="1.2")


def test_a_row_without_the_member_writes_no_member() -> None:
    meta = StoreMeta().appended(_row("1.0.0.0", DIGEST))

    text = dump_meta(meta)

    assert "format_migration" not in text
    assert "store_version: '1.0'" in text
    assert load_meta(text) == meta


def test_appending_a_migration_row_moves_the_layout_to_1_1_and_round_trips() -> None:
    meta = StoreMeta().appended(_row("1.0.0.0", DIGEST))
    migrated = meta.appended(_row("1.0.0.0+ir1.2", OTHER, MIGRATION))

    text = dump_meta(migrated)

    assert migrated.store_version == "1.1"
    assert "from_ir_version: '1.1'" in text
    assert "to_ir_version: '1.2'" in text
    assert load_meta(text) == migrated
    # Never lowered by a later row that records none.
    assert migrated.appended(_row("1.1.0.0", DIGEST)).store_version == "1.1"


def test_a_1_0_layout_carrying_a_migration_row_is_refused() -> None:
    with pytest.raises(pydantic.ValidationError, match="store_version '1.1'"):
        StoreMeta(
            store_version="1.0",
            current="1.0.0.0+ir1.2",
            history=(_row("1.0.0.0+ir1.2", OTHER, MIGRATION),),
        )


@pytest.mark.parametrize("value", ["1.3", "2.0", "", "1"])
def test_a_floor_this_build_does_not_read_is_refused(value: str) -> None:
    with pytest.raises(pydantic.ValidationError):
        FormatMigrationRecord(from_ir_version=value, to_ir_version="1.2")  # type: ignore[arg-type]
