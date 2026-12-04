"""The cross-check's outcome line (DEC-47 §3.4; EX-43): rendered from a record's three members.

:func:`gebra.report.notes.cross_check_line` is what the CLI's stderr and the pytest plugin's
closing report both show on a run that passed its cross-check flag. It reads the record's
``requested``, ``performed`` and ``declined`` and nothing else, so each of the record's four
shapes reads as itself, and a reason that is a ``str`` subclass is copied through
``str.__str__``, which runs none of the subclass's methods — shown here by a recording reason,
with the recorder's own control.
"""

from __future__ import annotations

from gebra.extraction.envelope import CrossCheck
from gebra.pytest_plugin import CrossCheckRecord
from gebra.report.notes import (
    CROSS_CHECK_LABEL,
    DISCLOSURE_LABEL,
    WARNING_LABEL,
    cross_check_line,
)

PERFORMED_LINE = (
    "cross-check: requested and performed — LangGraph's drawing was compared with the builder's "
    "reading"
)


def test_each_record_shape_reads_as_itself() -> None:
    assert cross_check_line(CrossCheckRecord(requested=False, performed=False)) == (
        "cross-check: not requested"
    )
    assert cross_check_line(CrossCheckRecord(requested=True, performed=True)) == PERFORMED_LINE
    declined = CrossCheckRecord(requested=True, performed=False, declined="the gate said no")
    assert cross_check_line(declined, where="AFTER") == (
        "cross-check (AFTER): requested and declined — the gate said no"
    )
    # Asked, not performed and no reason breaks the record's documented rule; it reads as that.
    assert cross_check_line(CrossCheckRecord(requested=True, performed=False)) == (
        "cross-check: requested and not performed — the record gives no reason"
    )


def test_the_envelopes_own_record_renders_the_same_line() -> None:
    """The library's record and the plugin's flattened twin render alike, member for member."""
    for requested, performed, declined in (
        (False, False, None),
        (True, True, None),
        (True, False, "the compiled graph binds the user-defined channel"),
    ):
        record = CrossCheck(requested=requested, performed=performed, declined=declined)
        twin = CrossCheckRecord(requested=requested, performed=performed, declined=declined)
        assert cross_check_line(record) == cross_check_line(twin) == twin.render()


def test_the_label_is_neither_a_warnings_nor_a_disclosures() -> None:
    assert CROSS_CHECK_LABEL == "cross-check"
    assert CROSS_CHECK_LABEL not in (WARNING_LABEL, DISCLOSURE_LABEL)
    assert not PERFORMED_LINE.startswith((WARNING_LABEL, DISCLOSURE_LABEL))


def test_a_str_subclass_reason_runs_none_of_its_methods() -> None:
    calls: list[str] = []

    class Recording(str):
        def __str__(self) -> str:
            calls.append("__str__")
            return "X"

        def __format__(self, spec: str) -> str:
            calls.append("__format__")
            return "X"

        def __add__(self, other: str) -> str:
            calls.append("__add__")
            return "X"

        def __radd__(self, other: str) -> str:
            calls.append("__radd__")
            return "X"

    reason = Recording("the gate said no")
    line = cross_check_line(CrossCheckRecord(requested=True, performed=False, declined=reason))

    assert line == "cross-check: requested and declined — the gate said no"
    assert calls == []
    # The recorder's control: formatted or concatenated the ordinary way, the reason records.
    assert f"{reason}" == "X" and "a " + reason == "X"
    assert calls == ["__format__", "__radd__"]
