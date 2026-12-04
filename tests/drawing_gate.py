"""DEC-47 §4 item (k): a tripwire for the drawing gate fails when no gate for a drawing was entered.

DEC-47 (ratified 2026-12-01; landed by EX-41) changed the builder-primary path's default: a
default ``gebra.extract()`` of a compiled graph with a builder calls no ``get_graph()`` and
enters no hazard gate for a drawing, and a caller asks for the cross-check with
``cross_check=True``. A test that pins the gate or LangGraph's drawing on that path — a *gate or
drawing tripwire*, the first of item (k)'s three kinds — asks for it, and without the request
would pass with neither run, which item (k) forbids. A test carrying the
:data:`DRAWING_GATE_TRIPWIRE` marker carries the check that keeps it honest
(``tests/conftest.py`` arms it): during the test, a gate for a drawing —
:func:`gebra.extraction.compiled._drawing_hazard` — was entered at least once, and, where the
test made a builder-primary extraction, at least once inside one. So a marked test whose
extractions stop entering the gate turns red by itself, whatever else it asserts, and so does a
marked test whose ledger was never armed. ``tests/extraction/test_drawing_gate.py`` holds the
check's armed controls.

For the test's duration the check rebinds two functions of ``gebra.extraction.compiled`` — the
builder-primary extraction and the gate — to wrappers, each counting, then calling the library's
own function with the same arguments and returning its result, reading none of those arguments;
the hook reads the test item's marker and stash. Which tests carry the marker comes from item
(k)'s census (card EX-41) — every test in which a default extraction entered the
builder-primary cross-check before EX-41 changed the default, each assigned one of the three
kinds: each test it assigns the first kind
alone carries it, and where the mark sits on a whole test function, so do that function's other
parameters; beside them, the check's four controls in ``tests/extraction/test_drawing_gate.py``
carry it, by design and in no census. A test that extracts in a child process cannot be counted
from here, so the three guarded children, which the census assigns the first two kinds at once,
count in the child.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

if TYPE_CHECKING:
    import pytest

#: The marker a gate or drawing tripwire carries (item (k)'s first kind).
DRAWING_GATE_TRIPWIRE: Final = "drawing_gate_tripwire"

#: The marker's registration line (``pytest --markers``).
MARKER_HELP: Final = (
    f"{DRAWING_GATE_TRIPWIRE}: a gate or drawing tripwire on the builder-primary path "
    "(DEC-47 §4 item (k)); fails the test when no gate for a drawing was entered during it"
)


@dataclass
class GateLedger:
    """What one marked test's extractions did at the drawing gate — counts only.

    Attributes:
        builder_primary: Builder-primary extractions made (INTROSPECTION-SPEC §4.3 rules 1–3).
        depth: How many builder-primary extractions are running now (re-entry is counted).
        gate_inside: Gate entries made inside a builder-primary extraction — the cross-check's.
        gate_outside: Gate entries made outside one — the compiled-only path's (rule 4).
    """

    builder_primary: int = 0
    depth: int = 0
    gate_inside: int = 0
    gate_outside: int = 0

    @classmethod
    def armed(cls, monkeypatch: pytest.MonkeyPatch) -> GateLedger:
        """A ledger counting through the two wrapped functions until ``monkeypatch`` undoes them."""
        from gebra.extraction import compiled

        ledger = cls()
        extract_builder_primary = compiled._extract_builder_primary
        drawing_hazard = compiled._drawing_hazard

        def counted_extraction(*args: Any, **kwargs: Any) -> Any:
            ledger.builder_primary += 1
            ledger.depth += 1
            try:
                return extract_builder_primary(*args, **kwargs)
            finally:
                ledger.depth -= 1

        def counted_gate(*args: Any, **kwargs: Any) -> Any:
            if ledger.depth:
                ledger.gate_inside += 1
            else:
                ledger.gate_outside += 1
            return drawing_hazard(*args, **kwargs)

        monkeypatch.setattr(compiled, "_extract_builder_primary", counted_extraction)
        monkeypatch.setattr(compiled, "_drawing_hazard", counted_gate)
        return ledger

    def problem(self) -> str | None:
        """Why this test fails item (k)'s check, or ``None`` when a gate for a drawing was entered."""
        if self.builder_primary and not self.gate_inside:
            return (
                f"this test is a gate or drawing tripwire on the builder-primary path (DEC-47 §4 "
                f"item (k)), and none of its {self.builder_primary} builder-primary "
                "extraction(s) entered a gate for a drawing — so it no longer exercises what it "
                "pins; ask for the cross-check (`cross_check=True`) where it extracts"
            )
        if not self.builder_primary and not self.gate_outside:
            return (
                "this test is a gate or drawing tripwire (DEC-47 §4 item (k)), and no gate for "
                "a drawing was entered during it"
            )
        return None
