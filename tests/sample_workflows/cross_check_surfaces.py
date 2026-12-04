"""The CLI's and the pytest plugin's cross-check flag, run without and with it (DEC-47; EX-43).

DEC-47 §3.2 gives the CLI's verbs that hand a live object to ``gebra.extract()`` and the pytest
plugin one flag each that asks for the builder-primary cross-check — ``--cross-check`` on
``gebra verify``, ``gebra snapshot`` and ``gebra diff``, ``--gebra-cross-check`` on the plugin
— and §3.4 has a run that passes it show, for each extraction that carries a cross-check
record, whether the comparison was performed or declined, on the run's diagnostics stream and
not in its run report. This module holds the targets and :func:`run`, which
``tests/extraction/test_cross_check_flag_surfaces.py`` calls inside the compiled path's guarded
child (``tests/extraction/test_compiled.py``'s ``_TRIPWIRE``, DEC-47 §4 item (j)) and whose
report it pins: every surface run without and with its flag, counted in the child — the
builder-primary extractions, the gate entries inside and outside one, the drawings and the
``Pregel.get_graph`` and ``Pregel.get_subgraphs`` calls — with the records the surface's own
extractions returned, what it wrote on its stream, and whether anything was recorded after an
extraction had returned.

The targets: :data:`PERFORMED`, a stock compiled graph whose drawing the gate admits and whose
comparison finds nothing; :data:`DECLINED`, ``sentinel_compiled``'s graph binding a user-defined
channel, whose drawing the gate declines; :data:`DIVERGENT`, a router-only graph with no ``END``
wiring, whose comparison warns a divergence (DEC-47 §5 row A16); and three that carry no
cross-check record — :data:`BUILDER`, an uncompiled builder, :data:`BUILDERLESS`, a hand-built
``Pregel`` with no builder, read on the compiled-only path behind the gate asked or not, and
:data:`FRAGMENT`, an LCEL runnable. Their node bodies, routers and lambda bodies record and
raise — into ``cross_check_shapes.BODIES``, or, for the armed-channel graph and the builderless
``Pregel``, into ``sentinel_graph.TRIPPED`` as their ``SentinelExecutedError`` is constructed —
and the armed channel records into ``sentinel_compiled.TRIPPED``; :func:`run` reports the
sentinel ledger's growth over the whole run.

Import safety: importing this module builds nothing and compiles nothing; :func:`build` does,
and the guarded child calls it in its prelude, before it takes ``StateGraph.compile`` away.
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from langchain_core.runnables import RunnableLambda
from langgraph.pregel import Pregel

from tests.sample_workflows import cross_check_shapes as xs
from tests.sample_workflows import sentinel_compiled as sc
from tests.sample_workflows import sentinel_graph as sg

#: The targets, set by :func:`build` — module attributes, so the CLI can name them by reference.
PERFORMED: object = None
DECLINED: object = None
DIVERGENT: object = None
BUILDER: object = None
BUILDERLESS: object = None
FRAGMENT: object = None

#: The targets whose extraction takes the builder-primary path and carries a cross-check record.
WITH_RECORD = ("PERFORMED", "DECLINED", "DIVERGENT")
#: The targets whose extraction carries no cross-check record.
WITHOUT_RECORD = ("BUILDER", "BUILDERLESS", "FRAGMENT")


def reference(name: str) -> str:
    """The CLI's import reference to the target ``name``."""
    return f"{__name__}:{name}"


def build() -> None:
    """Build and compile every target (the fixture's own step, before the guard arms)."""
    global PERFORMED, DECLINED, DIVERGENT, BUILDER, BUILDERLESS, FRAGMENT
    PERFORMED = xs._base().compile()
    DECLINED = sc.build_armed_channel_graph()
    DIVERGENT = xs.ROW_A["A16"]()
    BUILDER = xs._base()
    BUILDERLESS = sc.build_gated_pregel()
    FRAGMENT = RunnableLambda(xs.step)


def target(name: str) -> object:
    """The target ``name``, as :func:`build` left it."""
    found: object = globals()[name]
    assert found is not None, f"{name} is not built: call build() first"
    return found


# ── what one surface run did ─────────────────────────────────────────────────────────────────


@dataclass
class Observed:
    """One surface run's events in order, the records its extractions returned, and its ledgers.

    ``events`` holds ``extract`` and ``returned`` around each ``gebra.extract()`` the surface made,
    and between and around them every builder-primary extraction, gate entry (inside one or
    outside), drawing and ``Pregel.get_graph``/``Pregel.get_subgraphs`` call, in the order they
    happened. ``envelopes`` holds what each extraction returned, in order.
    """

    events: list[str] = field(default_factory=list)
    asked: list[bool] = field(default_factory=list)
    envelopes: list[Any] = field(default_factory=list)
    running: int = 0
    ledgers_at_return: list[int] | None = None
    grew_between: bool = False

    def summary(self) -> dict[str, Any]:
        """The counts, the records, and what happened outside every extraction (JSON-able)."""
        outside: list[str] = []
        depth = 0
        for event in self.events:
            if event == "extract":
                depth += 1
            elif event == "returned":
                depth -= 1
            elif depth == 0:
                outside.append(event)
        return {
            "counts": [
                self.events.count("builder-primary"),
                self.events.count("gate inside"),
                self.events.count("gate outside"),
                self.events.count("draw"),
                self.events.count("get_graph"),
            ],
            "extractions": len(self.envelopes),
            "asked": list(self.asked),
            "records": [xs.record_of(envelope) for envelope in self.envelopes],
            "outside": outside,
            "ledgers_grew_after_return": (
                None if self.ledgers_at_return is None else _ledgers() != self.ledgers_at_return
            ),
            "ledgers_grew_between_extractions": self.grew_between,
        }


def _ledgers() -> list[int]:
    """How much each of the targets' recorders has recorded so far."""
    return [len(sc.TRIPPED), len(xs.BODIES), len(xs.LEDGER), len(sg.TRIPPED)]


@contextlib.contextmanager
def _replaced(owner: Any, name: str, value: Any) -> Iterator[None]:
    original = owner.__dict__[name]
    setattr(owner, name, value)
    try:
        yield
    finally:
        setattr(owner, name, original)


@contextlib.contextmanager
def observed() -> Iterator[Observed]:
    """Record through the surface's ``gebra.extract()``, the builder-primary extraction, the gate,
    the drawing and ``Pregel``'s two getters. Each wrapper records, then calls what it replaced
    with the same arguments and returns what it returned."""
    import gebra
    import gebra.extraction
    from gebra.extraction import compiled as path
    from gebra.snapshot import engine

    seen = Observed()
    real_extract = gebra.extraction.extract
    real_builder_primary = path._extract_builder_primary
    real_gate = path._drawing_hazard
    real_draw = path._draw
    real_get_graph = Pregel.__dict__["get_graph"]
    real_get_subgraphs = Pregel.__dict__["get_subgraphs"]

    def seen_extract(*args: Any, **kwargs: Any) -> Any:
        # Between two extractions of one run (a `gebra diff` writes the first side's notes and
        # line there), a target ledger that grew is a recorder that fired after one returned.
        if seen.ledgers_at_return is not None and _ledgers() != seen.ledgers_at_return:
            seen.grew_between = True
        seen.events.append("extract")
        seen.asked.append(bool(kwargs.get("cross_check", False)))
        try:
            envelope = real_extract(*args, **kwargs)
        finally:
            seen.events.append("returned")
        seen.envelopes.append(envelope)
        seen.ledgers_at_return = _ledgers()
        return envelope

    def seen_builder_primary(*args: Any, **kwargs: Any) -> Any:
        seen.events.append("builder-primary")
        seen.running += 1
        try:
            return real_builder_primary(*args, **kwargs)
        finally:
            seen.running -= 1

    def seen_gate(*args: Any, **kwargs: Any) -> Any:
        seen.events.append("gate inside" if seen.running else "gate outside")
        return real_gate(*args, **kwargs)

    def seen_draw(*args: Any, **kwargs: Any) -> Any:
        seen.events.append("draw")
        return real_draw(*args, **kwargs)

    def seen_get_graph(self: Any, *args: Any, **kwargs: Any) -> Any:
        seen.events.append("get_graph")
        return real_get_graph(self, *args, **kwargs)

    def seen_get_subgraphs(self: Any, *args: Any, **kwargs: Any) -> Any:
        seen.events.append("get_subgraphs")
        return real_get_subgraphs(self, *args, **kwargs)

    # `gebra.extract` is bound on first access (PEP 562); the plugin reads it, the CLI reads
    # `gebra.extraction.extract` and the snapshot engine its own import of it, so the three
    # names are pointed at the recorder for the run.
    had_top_level = "extract" in vars(gebra)
    original_top_level = vars(gebra).get("extract")
    vars(gebra)["extract"] = seen_extract
    try:
        with (
            _replaced(gebra.extraction, "extract", seen_extract),
            _replaced(engine, "extract", seen_extract),
            _replaced(path, "_extract_builder_primary", seen_builder_primary),
            _replaced(path, "_drawing_hazard", seen_gate),
            _replaced(path, "_draw", seen_draw),
            _replaced(Pregel, "get_graph", seen_get_graph),
            _replaced(Pregel, "get_subgraphs", seen_get_subgraphs),
        ):
            yield seen
    finally:
        if had_top_level:
            vars(gebra)["extract"] = original_top_level
        else:
            del vars(gebra)["extract"]


# ── the surfaces ─────────────────────────────────────────────────────────────────────────────


def _divergence_free(report: dict[str, Any]) -> dict[str, Any]:
    """A run report outside its ``builder-compiled-divergence`` notes (DEC-47 §3.4)."""
    data = dict(report)
    notes = [
        note
        for note in data.pop("extraction_notes", None) or []
        if note.get("code") != "builder-compiled-divergence"
    ]
    if notes:
        data["extraction_notes"] = notes
    return data


def _stream(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    return {
        "cross_check_lines": [line for line in lines if line.startswith("cross-check")],
        "warning_codes": [
            line.split("[", 1)[1].split("]", 1)[0]
            for line in lines
            if line.startswith("extraction warning [")
        ],
        "tripped": any("WA07-TRIP" in line for line in lines),
    }


def cli(argv: list[str]) -> dict[str, Any]:
    """One CLI invocation, observed: exit code, stdout, the stderr lines, the counts."""
    from gebra.cli.app import main

    with (
        observed() as seen,
        contextlib.redirect_stdout(io.StringIO()) as stdout,
        contextlib.redirect_stderr(io.StringIO()) as stderr,
    ):
        code, error = xs._attempt(lambda: main(argv))
    found = {"exit": code, "error": error, **_stream(stderr.getvalue()), **seen.summary()}
    if "--format" in argv and argv[argv.index("--format") + 1] == "json" and code is not None:
        found["report"] = _divergence_free(json.loads(stdout.getvalue()))
    elif "--quiet" in argv:
        found["stdout"] = stdout.getvalue()
    found["_envelopes"] = seen.envelopes
    return found


def plugin_verify(name: str, *, flag: bool, strict: bool) -> dict[str, Any]:
    """The plugin's ``verify_target`` and the closing report's block for it, observed."""
    from gebra import pytest_plugin
    from gebra.verify import STRICT_ALL

    with observed() as seen:
        verification, error = xs._attempt(
            lambda: pytest_plugin.verify_target(
                target(name),
                name="ex43",
                source="ex43",
                strict=STRICT_ALL if strict else None,
                cross_check=flag,
            )
        )
        block = (
            []
            if verification is None
            else pytest_plugin._render_run("ex43", verification, cross_check=flag)
        )
    found: dict[str, Any] = {"error": error, **_stream("\n".join(b.strip() for b in block))}
    found.update(seen.summary())
    if verification is not None:
        found["exit"] = verification.report.gate.exit_code
        found["report"] = _divergence_free(verification.report.model_dump(mode="json"))
        found["carried"] = (
            None
            if verification.cross_check is None
            else [
                verification.cross_check.requested,
                verification.cross_check.performed,
                verification.cross_check.declined,
            ]
        )
    found["_envelopes"] = seen.envelopes
    return found


def plugin_resolve(name: str, *, flag: bool) -> dict[str, Any]:
    """The plugin's ``resolve_ir`` — ``gebra_graph``'s and the freshness marker's extraction —
    and the line the plugin records for the closing report from it: on a flagged run, for an
    extraction that carries a record, and on no other."""
    from gebra import pytest_plugin

    with observed() as seen:
        resolution, error = xs._attempt(
            lambda: pytest_plugin.resolve_ir(target(name), cross_check=flag)
        )
        line = (
            None
            if not flag or resolution is None or resolution.cross_check is None
            else resolution.cross_check.render()
        )
    return {"error": error, "line": line, **seen.summary(), "_envelopes": seen.envelopes}


def plugin_freshness(name: str, *, flag: bool, store: str) -> dict[str, Any]:
    """The plugin's ``check_freshness`` over an empty store, observed."""
    from gebra import pytest_plugin

    with observed() as seen:
        outcome, error = xs._attempt(
            lambda: pytest_plugin.check_freshness(target(name), store=Path(store), cross_check=flag)
        )
    state = None if outcome is None else str(outcome.state.value)
    return {"error": error, "state": state, **seen.summary(), "_envelopes": seen.envelopes}


def library_snapshot(name: str, *, store: str) -> dict[str, Any]:
    """``gebra.snapshot.snapshot()``, which keeps the library's default (DEC-47 §3.2)."""
    from gebra.snapshot import snapshot
    from gebra.store import SnapshotStore

    with observed() as seen:
        _, error = xs._attempt(
            lambda: snapshot(target(name), store=SnapshotStore.for_project(store))
        )
    return {"error": error, **seen.summary(), "_envelopes": seen.envelopes}


# ── the run ─────────────────────────────────────────────────────────────────────────────────


def _controls() -> dict[str, Any]:
    """The armed controls of :meth:`Observed.summary`'s three after-the-extraction checks (a call
    outside an extraction, a ledger grown after the last one returned, one grown between two): each
    takes the target's own drawing, or records into a target ledger itself, after an extraction
    has returned, under the same wrappers — so a check that saw nothing would be seen to fail."""
    import gebra

    found: dict[str, Any] = {}
    with observed() as seen:
        gebra.extract(target("PERFORMED"))
        target("PERFORMED").get_graph(xray=True)  # type: ignore[attr-defined]
    found["a drawing after extract() returned"] = seen.summary()["outside"]
    with observed() as seen:
        gebra.extract(target("PERFORMED"))
        xs.LEDGER.append(("control", "a recorder fired after extract() returned"))
    found["a recorder after extract() returned"] = seen.summary()["ledgers_grew_after_return"]
    xs.LEDGER.clear()
    with observed() as seen:
        gebra.extract(target("PERFORMED"))
        xs.LEDGER.append(("control", "a recorder fired between two extractions"))
        gebra.extract(target("PERFORMED"))
    found["a recorder between two extractions"] = seen.summary()["ledgers_grew_between_extractions"]
    xs.LEDGER.clear()
    mark = len(sg.TRIPPED)
    with observed() as seen:
        gebra.extract(target("PERFORMED"))
        sg.SentinelExecutedError("control: a node body recorded after extract() returned")
    found["a sentinel after extract() returned"] = seen.summary()["ledgers_grew_after_return"]
    del sg.TRIPPED[mark:]
    return found


def _documents(first: dict[str, Any], second: dict[str, Any]) -> list[bool] | None:
    """Item (i) for two arms of one surface: IR, ``graph_version`` and the envelope outside the
    cross-check record and its divergence warnings, extraction by extraction."""
    before, after = first["_envelopes"], second["_envelopes"]
    if not before or len(before) != len(after):
        return None
    return [
        all(a.ir == b.ir for a, b in zip(before, after, strict=True)),
        all(a.graph_version() == b.graph_version() for a, b in zip(before, after, strict=True)),
        all(xs.comparable(a) == xs.comparable(b) for a, b in zip(before, after, strict=True)),
    ]


def run() -> dict[str, Any]:
    """Every surface arm, without and with the flag; the parent pins the report."""
    sentinels = len(sg.TRIPPED)
    arms: dict[str, dict[str, Any]] = {}
    with tempfile.TemporaryDirectory(prefix="gebra-ex43-") as scratch:
        for name in (*WITH_RECORD, *WITHOUT_RECORD):
            ref = reference(name)
            for flag in (False, True):
                ask = ["--cross-check"] if flag else []
                tag = "flag" if flag else "plain"
                for strict in (False, True):
                    over = ["--strict"] if strict else []
                    label = f"cli verify {name} {tag}{' strict' if strict else ''}"
                    arms[label] = cli(["verify", ref, "--format", "json", *ask, *over])
                arms[f"cli verify import {name} {tag}"] = cli(
                    ["verify", "--import", ref, "--format", "json", *ask]
                )
                store = f"{scratch}/{name}-{tag}"
                arms[f"cli snapshot {name} {tag}"] = cli(["snapshot", ref, "--store", store, *ask])
                arms[f"cli snapshot import {name} {tag}"] = cli(
                    ["snapshot", "--import", ref, "--store", f"{store}-import", *ask]
                )
                for strict in (False, True):
                    label = f"plugin verify_target {name} {tag}{' strict' if strict else ''}"
                    arms[label] = plugin_verify(name, flag=flag, strict=strict)
                arms[f"plugin resolve_ir {name} {tag}"] = plugin_resolve(name, flag=flag)
                arms[f"plugin check_freshness {name} {tag}"] = plugin_freshness(
                    name, flag=flag, store=f"{scratch}/fresh-{name}-{tag}"
                )
        # One store, recorded without the flag and then with it: what is recorded is the same.
        store = f"{scratch}/both"
        arms["cli snapshot PERFORMED into one store plain"] = cli(
            ["snapshot", reference("PERFORMED"), "--store", store, "--quiet"]
        )
        arms["cli snapshot PERFORMED into one store flag"] = cli(
            ["snapshot", reference("PERFORMED"), "--store", store, "--quiet", "--cross-check"]
        )
        for flag in (False, True):
            tag = "flag" if flag else "plain"
            ask = ["--cross-check"] if flag else []
            arms[f"cli diff PERFORMED DECLINED {tag}"] = cli(
                ["diff", reference("PERFORMED"), reference("DECLINED"), *ask]
            )
            arms[f"cli diff BUILDER DIVERGENT {tag}"] = cli(
                ["diff", reference("BUILDER"), reference("DIVERGENT"), *ask]
            )
        arms["snapshot() PERFORMED"] = library_snapshot("PERFORMED", store=f"{scratch}/api")

    equal: dict[str, list[bool] | None] = {}
    for label, found in arms.items():
        if " flag" not in label:
            continue
        twin = label.replace(" flag", " plain")
        if twin in arms:
            equal[label] = _documents(arms[twin], found)
    for found in arms.values():
        del found["_envelopes"]
    return {
        "arms": arms,
        "equal": equal,
        "controls": _controls(),
        "sentinels": sg.TRIPPED[sentinels:],
        "bodies": list(xs.BODIES),
        "tripped": [call for call in sc.TRIPPED if not call.startswith("ValueType")],
    }


#: What an in-process test names a target's factory by — compiled at the test's own call.
FACTORIES: dict[str, Callable[[], object]] = {
    "PERFORMED": lambda: xs._base().compile(),
    "DECLINED": sc.build_armed_channel_graph,
    "DIVERGENT": lambda: xs.ROW_A["A16"](),
    "BUILDER": xs._base,
}
