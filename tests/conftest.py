"""Shared test configuration for the gebra test suite."""

from collections.abc import Generator, Iterator
from pathlib import Path

import pytest
from hypothesis import settings

from tests.drawing_gate import DRAWING_GATE_TRIPWIRE, MARKER_HELP, GateLedger

# Hypothesis auto-loads a "ci" profile when the CI env var is set, and that profile
# suppresses HealthCheck.too_slow. The suite's doctrine is the opposite — the metaproperty
# tables pin "no health check suppressed" as part of the acceptance box — and every derived
# ``settings(...)`` inherits from whichever profile is current at import. Registering and
# force-loading the suite's own profile here (conftest imports after plugin init, before any
# test module) keeps the pinned tables governing on every runner: hypothesis defaults, with
# the empty suppression explicit rather than inherited. If too_slow ever fires on slow
# hardware, that is a real signal to tune the test explicitly, never to suppress.
settings.register_profile("gebra", parent=settings.get_profile("default"), suppress_health_check=())
settings.load_profile("gebra")

# Golden property-fixture corpus, vendored as a snapshot from
# Gebra-Tech/initial-documents (09-RnD-Docs/fixtures/properties/).
# Provenance, snapshot commit, and the vendored-over-submodule decision are
# vendored from the specification vault; treated as read-only.
FIXTURES_DIR = Path(__file__).parent / "fixtures" / "properties"


def pytest_configure(config: pytest.Config) -> None:
    """Register the suite's own marker for DEC-47 §4 item (k) (``tests/drawing_gate.py``)."""
    config.addinivalue_line("markers", MARKER_HELP)


#: Where a marked test's ledger waits between its setup and the end of its call.
_GATE_LEDGER = pytest.StashKey[GateLedger]()


@pytest.fixture(autouse=True)
def _drawing_gate_tripwire(request: pytest.FixtureRequest) -> Iterator[None]:
    """Count a gate or drawing tripwire's gate entries (DEC-47 §4 item (k)).

    Only a test carrying the ``drawing_gate_tripwire`` marker is counted, and only such a test
    asks for ``monkeypatch`` here. The count is made through
    :class:`tests.drawing_gate.GateLedger`, which calls the library's own functions and records
    how often; :func:`pytest_runtest_call` reads it once the test body has passed.
    """
    if request.node.get_closest_marker(DRAWING_GATE_TRIPWIRE) is not None:
        monkeypatch: pytest.MonkeyPatch = request.getfixturevalue("monkeypatch")
        request.node.stash[_GATE_LEDGER] = GateLedger.armed(monkeypatch)
    yield


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call(item: pytest.Item) -> Generator[None, object, object]:
    """Fail a gate or drawing tripwire whose body passed with no gate for a drawing entered.

    The check runs after the body, so a test that is red for its own reasons reports those, and
    it fails the test itself — not its teardown — so the report names the test as failed. A
    marked test whose ledger was never armed fails too: a check that did not run is not a pass.
    """
    result = yield
    if item.get_closest_marker(DRAWING_GATE_TRIPWIRE) is not None:
        ledger = item.stash.get(_GATE_LEDGER, None)
        problem = (
            "this test is a gate or drawing tripwire (DEC-47 §4 item (k)), and its gate ledger "
            "was never armed, so whether a gate for a drawing was entered is unknown"
            if ledger is None
            else ledger.problem()
        )
        if problem is not None:
            pytest.fail(problem, pytrace=False)
    return result
