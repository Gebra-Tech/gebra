"""``--gebra-cross-check`` through a real inner pytest session, in this process (DEC-47; EX-43).

The pytest plugin takes ``--gebra-cross-check``, off by default, which asks every extraction the
session makes for the builder-primary cross-check; a run that passes it shows, in the closing
``gebra`` report, one ``cross-check:`` line once per target block for the marker's items and
``gebra_verification``, and once per item for ``gebra_graph`` and the freshness marker, wherever
the extraction carries a cross-check record. The guarded-child arms of DEC-47 §4
item (h) are ``tests/extraction/test_cross_check_flag_surfaces.py``'s; these run inner sessions
through ``pytester`` in this process, so the extractions they make are this process's: a test that
pins the gate or a decline through the flag carries the ``drawing_gate_tripwire`` marker (item
(k)) and asserts the records its inner session's extractions returned and the line the closing
report rendered from them. The unflagged sessions count the same two functions by hand and assert
``requested`` false and no gate entered for a drawing, with the flagged session as the count's
control. Every node body and router of the targets records and raises — into
``cross_check_shapes.BODIES``, or, for the armed-channel graph, into ``sentinel_graph.TRIPPED`` as
its ``SentinelExecutedError`` is constructed — and the armed channel records into
``sentinel_compiled.TRIPPED``; each test asserts the first two unchanged and the third empty of
anything but the licensed ``ValueType`` read.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

import gebra
from tests.drawing_gate import GateLedger
from tests.sample_workflows import cross_check_shapes as xs
from tests.sample_workflows import sentinel_compiled as sc
from tests.sample_workflows import sentinel_graph as sg

pytest_plugins = ["pytester"]

#: The repository root, injected into every inner test file so that it imports the targets.
REPO_ROOT = Path(__file__).resolve().parents[2]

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

_PREAMBLE = f"""
import sys
sys.path.insert(0, {str(REPO_ROOT)!r})
import pytest
from tests.sample_workflows.cross_check_surfaces import FACTORIES
"""


def _marked(name: str) -> str:
    """An inner test file marking the target ``name``: one item per wedge property."""
    return (
        _PREAMBLE
        + f"""
@pytest.mark.gebra(name="ex43")
def test_gebra():
    return FACTORIES[{name!r}]()
"""
    )


def _fixtures(name: str) -> str:
    """An inner test file asking ``gebra_graph``, ``gebra_verification`` and the freshness marker
    about ``name``."""
    return (
        _PREAMBLE
        + f"""
@pytest.fixture
def gebra_workflow():
    return FACTORIES[{name!r}]()

def test_graph(gebra_graph):
    assert gebra_graph.nodes

def test_verification(gebra_verification):
    assert gebra_verification.report

@pytest.mark.gebra_freshness(name="ex43", store=".gebra")
def test_fresh():
    return FACTORIES[{name!r}]()
"""
    )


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
    """The cross-check record of every extraction the inner session makes, as it returned it."""
    seen: list[dict[str, Any] | None] = []
    real = gebra.extract  # bound on first access (PEP 562); the plugin reads this name

    def recording(*args: Any, **kwargs: Any) -> Any:
        envelope = real(*args, **kwargs)
        seen.append(xs.record_of(envelope))
        return envelope

    monkeypatch.setattr(gebra, "extract", recording)
    return seen


def _lines(result: pytest.RunResult) -> list[str]:
    return [line.strip() for line in result.outlines if line.strip().startswith("cross-check")]


# ── with the flag: item (k)'s first kind, through the flag ─────────────────────────────────────


@pytest.mark.drawing_gate_tripwire
def test_a_flagged_session_shows_that_each_comparison_was_performed(
    pytester: pytest.Pytester, records: list[dict[str, Any] | None]
) -> None:
    pytester.makepyfile(test_agent=_marked("PERFORMED"))

    result = pytester.runpytest("--gebra-cross-check")

    assert result.ret == 0
    assert records == [PERFORMED] * len(records) and len(records) >= 5, records
    # The closing report's one block for the target carries one line (DEC-47 §3.4).
    assert _lines(result) == [PERFORMED_LINE]


@pytest.mark.drawing_gate_tripwire
def test_a_flagged_session_shows_the_gates_decline_and_its_reason(
    pytester: pytest.Pytester, records: list[dict[str, Any] | None]
) -> None:
    pytester.makepyfile(test_agent=_marked("DECLINED"))

    flagged = pytester.runpytest("--gebra-cross-check")

    assert records == [DECLINED] * len(records) and len(records) >= 5, records
    lines = _lines(flagged)
    assert len(lines) == 1 and lines[0].startswith(DECLINED_LINE), lines


@pytest.mark.drawing_gate_tripwire
def test_the_fixtures_and_the_freshness_marker_show_their_lines_too(
    pytester: pytest.Pytester, records: list[dict[str, Any] | None]
) -> None:
    """``gebra_graph``, ``gebra_verification`` and the freshness marker each ask, and each shows
    its line: under the item for the first and the last, in the target's block for the second."""
    pytester.makepyfile(test_agent=_fixtures("DECLINED"))

    result = pytester.runpytest("--gebra-cross-check")

    assert records == [DECLINED, DECLINED, DECLINED], records
    lines = _lines(result)
    assert len(lines) == 3 and all(line.startswith(DECLINED_LINE) for line in lines), lines
    result.stdout.fnmatch_lines(
        [
            "*test_agent.py::test_verification#gebra_workflow",
            f"  {DECLINED_LINE}*",
            "*test_agent.py::test_graph",
            f"  {DECLINED_LINE}*",
            "*test_agent.py::test_fresh",
            f"  {DECLINED_LINE}*",
        ]
    )


@pytest.mark.drawing_gate_tripwire
def test_a_flagged_freshness_item_shows_the_divergence_beside_its_line(
    pytester: pytest.Pytester, records: list[dict[str, Any] | None]
) -> None:
    """The freshness marker shows no other extraction note, so the ``builder-compiled-divergence``
    warning an asked-for comparison raised is shown beside its line — as ``gebra_graph`` and
    ``gebra_verification`` show it among their notes — and never a performed line alone."""
    pytester.makepyfile(test_agent=_fixtures("DIVERGENT"))

    result = pytester.runpytest("--gebra-cross-check")

    assert records == [PERFORMED, PERFORMED, PERFORMED], records
    assert _lines(result) == [PERFORMED_LINE] * 3
    divergence = "note: extraction warning [[]builder-compiled-divergence[]]*"
    result.stdout.fnmatch_lines(
        ["*test_agent.py::test_fresh", f"  {PERFORMED_LINE}", f"  {divergence}"]
    )
    warned = [line for line in result.outlines if "[builder-compiled-divergence]" in line]
    assert len(warned) == 3, warned


# ── without the flag: item (k)'s second kind, with the flagged session as the count's control ──


def test_an_unflagged_session_enters_no_gate_and_shows_no_line(
    pytester: pytest.Pytester,
    records: list[dict[str, Any] | None],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ledger = GateLedger.armed(monkeypatch)
    pytester.makepyfile(test_agent=_marked("PERFORMED"))

    plain = pytester.runpytest()

    extractions = ledger.builder_primary
    assert extractions >= 5 and (ledger.gate_inside, ledger.gate_outside) == (0, 0)
    assert records == [NOT_REQUESTED] * extractions and _lines(plain) == []
    # The count's control, and DEC-47 §3.4's exit code: the same session with the flag.
    flagged = pytester.runpytest("--gebra-cross-check")
    assert (ledger.builder_primary, ledger.gate_inside) == (2 * extractions, extractions)
    assert flagged.ret == plain.ret == 0
    assert _lines(flagged) == [PERFORMED_LINE]


def test_unflagged_fixtures_and_freshness_enter_no_gate_and_show_no_line(
    pytester: pytest.Pytester,
    records: list[dict[str, Any] | None],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``gebra_graph``, ``gebra_verification`` and the freshness marker without the flag: three
    builder-primary extractions, none asked, no gate entered for a drawing, no line — with the
    flagged session as the count's control."""
    ledger = GateLedger.armed(monkeypatch)
    pytester.makepyfile(test_agent=_fixtures("PERFORMED"))

    plain = pytester.runpytest()

    assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (3, 0, 0)
    assert records == [NOT_REQUESTED] * 3 and _lines(plain) == []
    flagged = pytester.runpytest("--gebra-cross-check")
    assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (6, 3, 0)
    assert records[3:] == [PERFORMED] * 3 and _lines(flagged) == [PERFORMED_LINE] * 3
    assert flagged.ret == plain.ret


def test_a_flagged_session_on_a_builder_shows_no_line(
    pytester: pytest.Pytester, records: list[dict[str, Any] | None]
) -> None:
    """A builder carries no cross-check record, so a flagged session shows no line."""
    pytester.makepyfile(test_agent=_marked("BUILDER"))

    result = pytester.runpytest("--gebra-cross-check")

    assert result.ret == 0 and records == [None] * len(records) and len(records) >= 5
    assert _lines(result) == []


def test_the_flag_is_declared_with_its_help(pytester: pytest.Pytester) -> None:
    """``--gebra-cross-check`` is in the plugin's option group, help and all."""
    result = pytester.runpytest("--help")

    result.stdout.fnmatch_lines(["*--gebra-cross-check*"])
