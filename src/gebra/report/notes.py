"""Extraction notes on the report surfaces — the label and the text every surface shares.

A run that extracted carries what extraction said as ``RunReport.extraction_notes``
(REPORT-FORMAT-SPEC §1.2; PROPERTY-CATALOG-SPEC §0.6 item 8): the extraction warnings of
INTROSPECTION-SPEC §8 and ANNOTATION-API-SPEC §4, then the disclosures an R-06 record admits as
notes (INTROSPECTION-SPEC §8).
INTROSPECTION-SPEC §8 has a disclosure "rendered wherever warnings are rendered **under its own
label, never a warning's prefix**", so the label is decided once, here, and the human surface,
the SARIF projection and the CLI's stderr lines all take it from this module rather than
spelling it three times.

A note is **never a finding** (§4.6 rule 10): nothing here grades, counts or gates one.

The one line here that is not a note is the cross-check's outcome (DEC-47 §3.4): a CLI or
pytest-plugin run that passes its cross-check flag shows whether the comparison was performed or
declined, and a decline's reason as the record gives it — the CLI for each extraction whose
envelope carries a cross-check record, the plugin's closing report once per target block and
once per ``gebra_graph`` or freshness item. That line is no extraction note, no finding and no run-report
member, and it moves no exit code; it is rendered under a label of its own, neither a warning's
nor a disclosure's, so the CLI's stderr and the plugin's closing report take it from here too.

Nothing here imports langgraph, executes anything, or opens a socket (WA-07): the input is a
validated note or record and the output is text. A validated note holds exact built-in values
only — the model converts every string, slot and ``detail`` value on the way in, through unbound
accessors — so formatting one here runs no code a workflow's names or values could carry.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any, Final, Protocol

from gebra.verify.run import ExtractionNote

__all__ = [
    "CROSS_CHECK_LABEL",
    "DISCLOSURE_LABEL",
    "WARNING_LABEL",
    "CrossCheckOutcome",
    "cross_check_line",
    "detail_text",
    "note_heading",
    "note_label",
]

#: The label an extraction warning is rendered under — the CLI's stderr prefix since CLI-04.
WARNING_LABEL: Final = "extraction warning"

#: The label an extraction disclosure is rendered under: its own, never the warning's
#: (INTROSPECTION-SPEC §8; DEC-36 §4).
DISCLOSURE_LABEL: Final = "extraction disclosure"


def note_label(note: ExtractionNote) -> str:
    """The label ``note`` is rendered under — a disclosure's own, or the warning label."""
    return DISCLOSURE_LABEL if note.is_disclosure else WARNING_LABEL


def note_heading(note: ExtractionNote) -> str:
    """``<label> [<code>]`` — how every surface introduces a note, code verbatim."""
    return f"{note_label(note)} [{note.code}]"


def detail_text(detail: Mapping[str, Any]) -> str:
    """A note's ``detail`` on one line: ``key=value`` pairs in the record's own order.

    A string value is shown as itself; any other value as compact JSON, which is the form the
    native report carries it in — so a reader sees ``applied={"effect": ["write"]}``, never a
    Python ``repr``.
    """
    return " | ".join(
        f"{key}={value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)}"
        for key, value in detail.items()
    )


#: The label the cross-check's outcome is rendered under (DEC-47 §3.4) — its own, neither a
#: warning's nor a disclosure's, so a log searched for either label never counts it.
CROSS_CHECK_LABEL: Final = "cross-check"


class CrossCheckOutcome(Protocol):
    """What the outcome line reads of a cross-check record: its three members, and nothing else.

    :class:`gebra.extraction.envelope.CrossCheck` is one — the record an envelope carries — and
    the pytest plugin's flattened twin of it is another, so neither surface imports the extractor
    to render the line.
    """

    @property
    def requested(self) -> bool: ...

    @property
    def performed(self) -> bool: ...

    @property
    def declined(self) -> str | None: ...


def cross_check_line(record: CrossCheckOutcome, *, where: str | None = None) -> str:
    """The cross-check's outcome on one line (DEC-47 §3.4), rendered from ``record`` alone.

    ``requested``, ``performed`` and ``declined`` are read and nothing else; nothing is
    re-derived from the workflow the record is about. A cross-check that was asked for reads as
    performed, or as declined with the reason the record gives, verbatim. A record that says the
    cross-check was not requested reads as that, and one that was asked for, not performed and
    gives no reason — which breaks the record's documented rule — reads as that too, rather than
    as either outcome. ``where`` names the extraction when a run makes more than one (a side of
    ``gebra diff``). The reason is copied through ``str.__str__``, which returns its characters
    as an exact ``str`` and runs none of a subclass's methods, so formatting it runs nothing.
    """
    label = CROSS_CHECK_LABEL if where is None else f"{CROSS_CHECK_LABEL} ({where})"
    if not record.requested:
        outcome = "not requested"
    elif record.performed:
        outcome = (
            "requested and performed — LangGraph's drawing was compared with the builder's reading"
        )
    elif record.declined is not None:
        outcome = "requested and declined — " + str.__str__(record.declined)
    else:
        outcome = "requested and not performed — the record gives no reason"
    return f"{label}: {outcome}"
