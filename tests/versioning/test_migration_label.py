"""The store label of a format migration, and the one phrase that names one (card SD-15).

IR-SPEC §8 (ratified DEC-39 §3.7): the store records a pure format migration "as a format
migration — the V.S.F.E label does not bump". PD-012 makes the label a file name, so the
migrated snapshot is written under the store's current counters with a ``+ir<minor>`` suffix —
the SemVer build-metadata form, which carries no precedence. The V.S.F.E grammar itself is
unchanged: :meth:`Version.parse` still refuses anything but four counters.
"""

from __future__ import annotations

import pytest

from gebra.store.models import SnapshotRecord
from gebra.versioning import (
    MAX_LABEL_LENGTH,
    MIGRATION_SUFFIX,
    FormatMigration,
    Version,
    VersionFormatError,
    VersionFormatErrorReason,
    migration_label,
    parse_store_label,
)


def test_a_migration_label_carries_the_counters_unchanged() -> None:
    label = migration_label(Version.parse("1.3.2.0"), "1.2")

    assert label == "1.3.2.0+ir1.2"
    assert MIGRATION_SUFFIX == "+ir"
    assert parse_store_label(label) == (Version(1, 3, 2, 0), "1.2")


def test_a_plain_label_parses_with_no_migration() -> None:
    assert parse_store_label("1.3.2.0") == (Version(1, 3, 2, 0), None)


def test_the_v_s_f_e_grammar_is_unchanged() -> None:
    """A migration label is a store label, never a V.S.F.E label."""
    with pytest.raises(VersionFormatError) as refused:
        Version.parse("1.3.2.0+ir1.2")
    assert refused.value.reason is VersionFormatErrorReason.MALFORMED


@pytest.mark.parametrize(
    ("label", "reason"),
    [
        ("1.3.2.0+ir01.2", VersionFormatErrorReason.MALFORMED),
        ("1.3.2.0+ir1.2.3", VersionFormatErrorReason.MALFORMED),
        ("1.3.2.0+x1.2", VersionFormatErrorReason.MALFORMED),
        ("1.3.2.0+ir", VersionFormatErrorReason.MALFORMED),
        ("01.3.2.0+ir1.2", VersionFormatErrorReason.MALFORMED),
        ("1.03.2.0", VersionFormatErrorReason.LEADING_ZERO),
        ("draft", VersionFormatErrorReason.MALFORMED),
    ],
)
def test_a_store_label_outside_the_grammar_is_refused(
    label: str, reason: VersionFormatErrorReason
) -> None:
    with pytest.raises(VersionFormatError) as refused:
        parse_store_label(label)
    assert refused.value.reason is reason


def test_a_migration_label_too_long_for_a_file_name_is_refused() -> None:
    counters = Version(1, 10**28, 10**28, 0)
    assert len(str(counters)) <= MAX_LABEL_LENGTH
    with pytest.raises(VersionFormatError) as refused:
        migration_label(counters, "1.2")
    assert refused.value.reason is VersionFormatErrorReason.TOO_LONG


def test_a_migration_label_naming_no_version_is_refused() -> None:
    with pytest.raises(VersionFormatError) as refused:
        migration_label(Version(1, 0, 0, 0), "one.two")
    assert refused.value.reason is VersionFormatErrorReason.MALFORMED


def test_the_store_accepts_a_migration_label_as_a_file_base_name() -> None:
    """The store's path-safety floor admits ``+`` (SD-01), so the label is a file name."""
    record = SnapshotRecord(
        version=migration_label(Version(1, 0, 0, 0), "1.2"),
        graph_version="sha256:" + "0" * 64,
        created_at="2026-12-15T00:00:00Z",
    )
    assert record.version == "1.0.0.0+ir1.2"


def test_the_one_phrase_names_both_floors() -> None:
    migration = FormatMigration(from_ir_version="1.1", to_ir_version="1.2")
    assert migration.phrase() == "format migration: ir_version 1.1 -> 1.2"
