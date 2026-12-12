"""Armed controls for DEC-47 §4 item (k)'s check (``tests/drawing_gate.py``, ``tests/conftest.py``).

A check nobody trips proves nothing. The first test is marked as a gate or drawing tripwire and
extracts a compiled graph, asking for the cross-check (DEC-47), with the builder-primary
cross-check replaced by a record that says it was not requested — no gate, no drawing — so its
body passes and the check must fail it:
``xfail(strict=True)`` with ``raises`` set to the failure the check raises turns a check that
did not fire into a red XPASS. The second is the same extraction left alone: the gate is entered
and the check passes it. The third makes that replaced extraction and then extracts a builderless
object, whose gate entry on the compiled-only path must not count for the builder-primary
extraction made before it, so the check must fail it too; the fourth does the same after a
builder-primary extraction that raised. The rest drive the ledger's verdict and the hook's
never-armed branch directly. Every test here builds, compiles and extracts only; every node and
router body these tests build raises ``SentinelExecutedError``, which records into the sentinel
graph's ``TRIPPED`` as it is constructed, and that ledger is asserted empty after each test.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import cast

import pytest
from langgraph.graph import START, StateGraph

from gebra.extraction import (
    CrossCheck,
    ExtractionError,
    ExtractionErrorReason,
    ExtractionWarning,
    extract,
)
from gebra.extraction import compiled as compiled_path
from gebra.extraction.compiled import CROSS_CHECK_XRAY
from tests import conftest
from tests.drawing_gate import DRAWING_GATE_TRIPWIRE, GateLedger
from tests.sample_workflows import sentinel_compiled as sc
from tests.sample_workflows import sentinel_graph as sg


@pytest.fixture(autouse=True)
def _clear_tripped() -> Iterator[None]:
    """Every test starts with an empty sentinel ledger and ends with none fired.

    Every node and router body these tests build records into this ledger before it raises (the
    module docstring says so), so a raise an ``except`` swallowed still fails the test here —
    the three strict-xfail controls included, whose expected failure is the check's and could
    otherwise hide one.
    """
    sg.TRIPPED.clear()
    yield
    assert sg.TRIPPED == [], sg.TRIPPED


def _not_taken(
    workflow: object, ir: object
) -> tuple[CrossCheck, object | None, tuple[ExtractionWarning, ...]]:
    """The builder-primary cross-check replaced by the record of one not requested (DEC-47
    §3.3): no gate, no drawing — and so none handed on for a child level to be compared with."""
    return CrossCheck(requested=False, performed=False, xray=CROSS_CHECK_XRAY), None, ()


def _cross_check_of(workflow: object) -> CrossCheck:
    """The record of a builder-primary extraction that asks for the cross-check."""
    surfaces = extract(workflow, cross_check=True).extracted_from.compiled
    assert surfaces is not None and surfaces.cross_check is not None
    return surfaces.cross_check


@pytest.mark.drawing_gate_tripwire
@pytest.mark.xfail(
    strict=True,
    raises=pytest.fail.Exception,
    reason="the check fails a marked test whose extraction entered no gate for a drawing",
)
def test_the_check_fails_a_marked_test_whose_extraction_entered_no_gate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Item (k)'s red half in miniature: the body passes, and only the check can fail the test."""
    monkeypatch.setattr(compiled_path, "_cross_check", _not_taken)

    assert _cross_check_of(sg.build_sentinel_graph().compile()).performed is False


@pytest.mark.drawing_gate_tripwire
def test_the_check_passes_a_marked_test_whose_extraction_entered_the_gate() -> None:
    """The same extraction left alone enters the gate for its drawing, and the check passes it."""
    check = _cross_check_of(sg.build_sentinel_graph().compile())

    assert (check.requested, check.performed, check.declined) == (True, True, None)


@pytest.mark.drawing_gate_tripwire
@pytest.mark.xfail(
    strict=True,
    raises=pytest.fail.Exception,
    reason="a compiled-only gate entered after a builder-primary extraction is not that one's",
)
def test_the_check_fails_a_marked_test_whose_only_gate_was_entered_after_its_extraction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The ledger's count of running extractions, armed: a gate entered later is counted outside.

    The builder-primary extraction enters no gate; the builderless object extracted after it
    enters one on the compiled-only path. A ledger that went on counting the finished extraction
    as running would count that entry inside it and pass the test, and the strict xfail turns red.
    """
    monkeypatch.setattr(compiled_path, "_cross_check", _not_taken)

    assert _cross_check_of(sg.build_sentinel_graph().compile()).performed is False
    assert extract(sc.build_gated_pregel()).ir.nodes


@pytest.mark.drawing_gate_tripwire
@pytest.mark.xfail(
    strict=True,
    raises=pytest.fail.Exception,
    reason="a compiled-only gate entered after a builder-primary extraction raised is not its",
)
def test_the_check_fails_a_marked_test_whose_only_gate_was_entered_after_a_raised_one() -> None:
    """The count's other exit, armed: an extraction that raised has stopped running.

    The builder-primary extraction is refused by the builder reading — two ``destinations=``
    labels that resolve to one ``path_map`` key (``LABEL_COLLISION``) — before any gate; the
    builderless object extracted after it enters one on the compiled-only path. A ledger that
    counted the raised extraction as still running would count that entry inside it and pass the
    test, and the strict xfail turns red.
    """
    builder: StateGraph[sg.SentinelState] = StateGraph(sg.SentinelState)
    builder.add_node(
        "plan_step",
        sg.raiser("plan_step"),
        destinations={"act_step": "next", "review_step": "next"},
    )
    builder.add_node("act_step", sg.raiser("act_step"))
    builder.add_node("review_step", sg.raiser("review_step"))
    builder.add_edge(START, "plan_step")

    with pytest.raises(ExtractionError) as refused:
        extract(builder.compile(), cross_check=True)

    assert refused.value.reason is ExtractionErrorReason.LABEL_COLLISION
    assert extract(sc.build_gated_pregel()).ir.nodes


@pytest.mark.parametrize(
    ("ledger", "fails"),
    [
        (GateLedger(builder_primary=1), True),
        (GateLedger(builder_primary=1, gate_outside=1), True),
        (GateLedger(builder_primary=2, gate_inside=1), False),
        (GateLedger(), True),
        (GateLedger(gate_outside=1), False),
    ],
    ids=[
        "builder-primary-no-gate",
        "builder-primary-only-a-compiled-only-gate",
        "builder-primary-one-gate",
        "no-extraction-no-gate",
        "compiled-only-gate",
    ],
)
def test_the_ledger_names_a_problem_exactly_when_the_gate_it_needs_was_not_entered(
    ledger: GateLedger, fails: bool
) -> None:
    """A builder-primary extraction needs a gate entered inside one; otherwise any gate will do."""
    assert (ledger.problem() is not None) is fails


class _MarkedItem:
    """The two members the hook reads, on an item whose ledger was never armed."""

    def __init__(self) -> None:
        self.stash = pytest.Stash()

    def get_closest_marker(self, name: str) -> pytest.Mark | None:
        return pytest.mark.drawing_gate_tripwire.mark if name == DRAWING_GATE_TRIPWIRE else None


def test_a_marked_test_whose_ledger_was_never_armed_fails() -> None:
    """The hook's other branch: a check that did not run is not a pass."""
    hook = conftest.pytest_runtest_call(cast("pytest.Item", _MarkedItem()))
    next(hook)

    with pytest.raises(pytest.fail.Exception, match="never armed"):
        hook.send(None)
