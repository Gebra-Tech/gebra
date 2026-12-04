"""``--cross-check`` through the CLI's own entry point, in this process (DEC-47 §3.2, §3.4; EX-43).

The CLI's verbs that hand a live object to ``gebra.extract()`` — ``verify``, ``snapshot`` and
``diff`` — take ``--cross-check``, off by default, which asks every import-reference extraction
for the builder-primary cross-check; a run that passes it shows, on stderr, one ``cross-check:``
line for each extraction whose envelope carries a cross-check record. The guarded-child arms of
DEC-47 §4 item (h) are ``tests/extraction/test_cross_check_flag_surfaces.py``'s; these run
:func:`gebra.cli.main` here, so a test that pins the gate or a decline through the flag carries
the ``drawing_gate_tripwire`` marker (item (k)) and asserts the record its own extraction
returned and the line rendered from it, and makes no extraction of its own beside the run. The
unflagged runs count the same two functions by hand and assert ``requested`` false and no gate
entered for a drawing.

Every node body and router of the targets records and raises — into
``cross_check_shapes.BODIES``, or, for the armed-channel graph, into ``sentinel_graph.TRIPPED`` as
its ``SentinelExecutedError`` is constructed — and the armed channel records into
``sentinel_compiled.TRIPPED``: the first two are asserted unchanged by each test, and the third
empty of anything but the licensed ``ValueType`` read.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

import gebra.extraction
from gebra.cli import main
from gebra.ir import write_ir
from tests.drawing_gate import GateLedger
from tests.sample_workflows import cross_check_shapes as xs
from tests.sample_workflows import cross_check_surfaces as xcs
from tests.sample_workflows import sentinel_compiled as sc
from tests.sample_workflows import sentinel_graph as sg

NOT_REQUESTED = {"requested": False, "performed": False, "declined": None, "xray": True}
PERFORMED = {"requested": True, "performed": True, "declined": None, "xray": True}
DECLINED = {
    "requested": True,
    "performed": False,
    "declined": "the compiled graph binds the user-defined channel",
    "xray": True,
}
PERFORMED_LINE = (
    "cross-check: requested and performed — LangGraph's drawing was compared with the builder's "
    "reading"
)
DECLINED_LINE = "cross-check: requested and declined — the compiled graph binds the user-defined"


@pytest.fixture(scope="module", autouse=True)
def _targets() -> None:
    """Build the targets once; the CLI names them by import reference."""
    xcs.build()


@pytest.fixture(autouse=True)
def _nothing_ran() -> Iterator[None]:
    """No node body, router or armed-channel method ran, before or during the test."""
    assert xs.BODIES == [], xs.BODIES
    sentinels = len(sg.TRIPPED)
    yield
    assert xs.BODIES == [], xs.BODIES
    assert sg.TRIPPED[sentinels:] == [], sg.TRIPPED[sentinels:]
    assert [call for call in sc.TRIPPED if not call.startswith("ValueType")] == [], sc.TRIPPED


@pytest.fixture
def records(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any] | None]:
    """The cross-check record of every extraction the CLI makes, as the envelope it returned."""
    seen: list[dict[str, Any] | None] = []
    real = gebra.extraction.extract

    def recording(*args: Any, **kwargs: Any) -> Any:
        envelope = real(*args, **kwargs)
        seen.append(xs.record_of(envelope))
        return envelope

    monkeypatch.setattr(gebra.extraction, "extract", recording)
    return seen


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, list[str]]:
    code = main(list(argv))
    captured = capsys.readouterr()
    lines = [line for line in captured.err.splitlines() if line.startswith("cross-check")]
    return code, captured.out, lines


# ── with the flag: item (k)'s first kind, through the flag ─────────────────────────────────────


@pytest.mark.drawing_gate_tripwire
def test_verify_with_the_flag_shows_that_the_comparison_was_performed(
    capsys: pytest.CaptureFixture[str], records: list[dict[str, Any] | None]
) -> None:
    code, out, lines = _run(
        capsys, "verify", xcs.reference("PERFORMED"), "--cross-check", "--format", "json"
    )

    assert records == [PERFORMED]
    assert lines == [PERFORMED_LINE]
    assert code == json.loads(out)["gate"]["exit_code"] == 0
    assert "cross-check" not in out  # the run report carries no member for it (DEC-47 §3.4)


@pytest.mark.drawing_gate_tripwire
def test_verify_with_the_flag_shows_the_gates_decline_and_its_reason(
    capsys: pytest.CaptureFixture[str], records: list[dict[str, Any] | None]
) -> None:
    _, out, lines = _run(capsys, "verify", xcs.reference("DECLINED"), "--cross-check")

    assert records == [DECLINED]
    assert len(lines) == 1 and lines[0].startswith(DECLINED_LINE), lines
    assert "cross-check" not in out


@pytest.mark.drawing_gate_tripwire
def test_snapshot_with_the_flag_shows_its_outcome_and_records_as_before(
    capsys: pytest.CaptureFixture[str], records: list[dict[str, Any] | None], tmp_path: Path
) -> None:
    store = str(tmp_path / ".gebra")
    code, _, lines = _run(
        capsys, "snapshot", xcs.reference("PERFORMED"), "--store", store, "--cross-check"
    )

    assert code == 0 and records == [PERFORMED]
    assert lines == [PERFORMED_LINE]


@pytest.mark.drawing_gate_tripwire
def test_diff_with_the_flag_shows_each_import_sides_outcome(
    capsys: pytest.CaptureFixture[str], records: list[dict[str, Any] | None]
) -> None:
    code, _, lines = _run(
        capsys, "diff", xcs.reference("DECLINED"), xcs.reference("PERFORMED"), "--cross-check"
    )

    assert code == 0 and records == [DECLINED, PERFORMED]
    assert lines[0].startswith(DECLINED_LINE.replace("cross-check:", "cross-check (BEFORE):"))
    assert lines[1] == PERFORMED_LINE.replace("cross-check:", "cross-check (AFTER):")
    assert len(lines) == 2, lines


# ── without the flag: item (k)'s second kind, with the flagged run as the count's control ──────


def test_verify_without_the_flag_enters_no_gate_and_shows_no_line(
    capsys: pytest.CaptureFixture[str],
    records: list[dict[str, Any] | None],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ledger = GateLedger.armed(monkeypatch)

    code, _, lines = _run(capsys, "verify", xcs.reference("PERFORMED"), "--format", "json")

    assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (1, 0, 0)
    assert records == [NOT_REQUESTED] and lines == [] and code == 0
    # The count's control: the same verb with the flag, the same ledger.
    _run(capsys, "verify", xcs.reference("PERFORMED"), "--format", "json", "--cross-check")
    assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (2, 1, 0)
    assert records == [NOT_REQUESTED, PERFORMED]


def test_a_flagged_run_on_a_builder_shows_no_line(
    capsys: pytest.CaptureFixture[str], records: list[dict[str, Any] | None]
) -> None:
    """A builder carries no cross-check record, so a flagged run shows no line (DEC-47 §3.2)."""
    code, _, lines = _run(capsys, "verify", xcs.reference("BUILDER"), "--cross-check")

    assert records == [None] and lines == [] and code == 0


# ── where nothing is extracted, the flag is a usage error ──────────────────────────────────────


def test_the_flag_is_refused_where_no_subject_is_extracted(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``--cross-check`` applies to an import-reference subject only (CLI-SPEC §4.1–§4.3): on an
    IR document there is no extraction to ask, so the flag is refused rather than ignored, and
    ``display`` and ``history``, which reach no live object, do not take it."""
    monkeypatch.chdir(tmp_path)
    write_ir(gebra.extraction.extract(xs._base()).ir, Path("agent.ir.yaml"))

    for argv in (
        ("verify", "agent.ir.yaml", "--cross-check"),
        ("snapshot", "agent.ir.yaml", "--cross-check"),
        ("diff", "agent.ir.yaml", "agent.ir.yaml", "--cross-check"),
    ):
        assert main(list(argv)) == 2, argv
        err = capsys.readouterr().err
        assert "usage error" in err and "--cross-check applies to an import-reference" in err, err
    for refused in (("display", "agent.ir.yaml", "--cross-check"), ("history", "--cross-check")):
        assert main(list(refused)) == 2, refused
        assert "unknown option '--cross-check'" in capsys.readouterr().err, refused
