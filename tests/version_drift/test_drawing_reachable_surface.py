"""Drift test 13 — the drawing's reachable surface (VERSION-COMPAT §3; DEC-44 §3.6; EX-39).

DEC-44 §3.6 (ratified 2026-11-28) rules a thirteenth drift test beside the twelve of
VERSION-COMPAT §3, the living document taking its row by the commit that cites DEC-44. LangGraph's
drawing reaches an author's code by the routes A1-D19 and A1-D44 pin, and the gate
(``gebra.extraction.compiled``) tests the positions those routes and DEC-44 §3.2's tests name. The
drawing's reads are known by measurement, not by census, so this test watches them on every
matrix cell, on the fixtures of :mod:`tests.version_drift.reachable` — a recording object at each
of those positions. Unlike tests 1-12 it compares no core IR with a golden.

* **Hard** (:func:`test_drift_drawing_reachable_surface`, and its default twin): ``gebra.extract()``
  of every fixture records nothing outside :data:`ALLOWED` — the extractor's own reads, which
  INTROSPECTION-SPEC §1 rule 3 permits and DEC-44 §3.5 names among them the dispatch's, §4.1's and
  the contract walk's, each attributed to the ``gebra`` function that makes it — runs no node
  body, router, reducer or tool, and tries no socket. Asked for the cross-check, each fixture
  enters the gate, whose own reason declines it (or refuses a builderless root at the object
  boundary), or the drawing is performed with nothing recorded; by default a builder-primary
  extraction enters no gate and records the cross-check as not requested (DEC-47 §3.1, §4 item
  (k)). A failure blocks the frozen cell and opens a version-gap issue through
  ``tests/version_drift/conftest.py``.
* **Soft** (:func:`test_drift_drawing_reachable_surface_soft`): the drawing taken directly by
  :func:`tests.version_drift.reachable.draw_directly` — the gate set aside, in the test's own code,
  on test 13's own fixtures, never on one holding a network-backed object, sockets refused, feeding
  no golden and no extraction — records ``(position, member, reading module)``; the set per
  fixture is compared exactly with the inventory recorded for the installed langgraph line
  (:mod:`tests.version_drift.inventory`). A difference is a soft divergence — a CI annotation and a
  version-gap issue while the cell stays green — and the ceiling-extension commit that meets one
  cites the issue and either names the DEC-44 §3.2 test that decides the new read's position or
  waits for the gate's card. A body run or a socket tried fails it.
* **Census** (:func:`test_drift_drawing_reachable_surface_census`, soft): the facts the gate's key
  and tests rest on (A1-D44), read on the installed line.

On the twelve frozen cells these run through the blocking ``pytest`` gate; on the single ``--pre``
cell the job-level ``continue-on-error`` is the ``xfail(strict=False)`` semantics, as for tests
1-12 (``tests/test_compat_matrix.py`` pins it). A read at a position no fixture occupies is seen by
neither half. PD-095 records the readings this test takes.
"""

from __future__ import annotations

import ast
import socket
import sys
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar, Final, cast

import pytest
from langchain_core.runnables import Runnable
from langgraph.channels import BinaryOperatorAggregate
from langgraph.channels.base import BaseChannel

from gebra.extraction import (
    CrossCheck,
    ExtractionEnvelope,
    ExtractionError,
    ExtractionErrorReason,
    extract,
)
from gebra.extraction import compiled as compiled_path
from tests import substrate
from tests.drawing_gate import GateLedger
from tests.sample_workflows import sentinel_gate_key as key_shapes
from tests.sample_workflows import sentinel_gate_tests as gate_shapes
from tests.version_drift import conftest, inventory, reachable

#: The §3 name of test 13, which every soft divergence it records carries.
TEST: Final = "test_drift_drawing_reachable_surface"

#: The extractor's own reads — INTROSPECTION-SPEC §1 rule 3 permits them, made before or without
#: the gate on admitted and foreign objects alike; DEC-44 §3.5 names the dispatch's, §4.1's and the
#: contract walk's among them — each by the ``gebra`` function that makes it: the §2 dispatch's
#: class checks and its ``builder`` read; the §4.1 reads of ``checkpointer``, the interrupt lists
#: and ``node_error_handler_map``. Of an expanded child all three are read too (EX-21, EX-45), its
#: ``checkpointer`` by ``_read_checkpointer``; what else of a child a function listed here reads,
#: ``tests/extraction/test_child_tripwires.py`` pins. Beside them:
#: the direct-mount read's class check; and the §3 contract walk's
#: and the digest walk's reads of a bound object (``__dict__``, ``__wrapped__``, ``func``,
#: ``afunc``, ``bound``, ``coroutine``) and their class checks. A record is allowed only when the
#: nearest ``gebra`` or ``langgraph`` frame above the recorder is one of these: a ``langgraph``
#: frame there — the drawing — or any other ``gebra`` function, the gate's own included, is not.
ALLOWED: Final = frozenset(
    {
        "gebra.extraction.dispatch:classify",
        "gebra.extraction.dispatch:_builder_backreference",
        "gebra.extraction.compiled:_checkpointer",
        "gebra.extraction.compiled:_gate_ids",
        "gebra.extraction.compiled:_error_handlers",
        "gebra.extraction.builder:_mounts_compiled_graph",
        "gebra.extraction.children:_read_checkpointer",
        "gebra.extraction.contracts:walk",
        "gebra.extraction.contracts:_inward",
        "gebra.extraction.contracts:_followable",
        "gebra.annotations.contract:read_contract",
        "gebra.extraction.digests:digests_for",
    }
)

FIXTURES: Final = sorted(reachable.FIXTURES)

#: The socket entry points as they are before any guard — the controls check that the guard has
#: replaced each one before they call it, so a broken guard sends nothing anywhere.
_REAL_FUNCTIONS: Final = {name: getattr(socket, name) for name in reachable.SOCKET_FUNCTIONS}
_REAL_METHODS: Final = {name: getattr(socket.socket, name) for name in reachable.SOCKET_METHODS}


@pytest.fixture(autouse=True)
def _ledgers() -> Iterator[None]:
    """Every test starts with empty body ledgers and ends with no body run."""
    reachable.clear_bodies()
    yield
    gate_shapes.disarm()
    key_shapes.disarm()
    assert reachable.bodies() == []


@dataclass(frozen=True)
class Extracted:
    """One hard-half extraction of one fixture.

    Attributes:
        envelope: The document, where the extraction returned one.
        refusal: The refusal, where it refused at the object boundary.
        reads: What recorded during ``gebra.extract()``, attributed.
        sockets: The socket connections, datagrams and name lookups attempted (each refused).
        reasons: What the gate for a drawing returned, each time it was entered.
    """

    envelope: ExtractionEnvelope | None
    refusal: ExtractionError | None
    reads: tuple[reachable.Read, ...]
    sockets: tuple[str, ...]
    reasons: tuple[str | None, ...]


def _extract(name: str, *, asked: bool, monkeypatch: pytest.MonkeyPatch) -> Extracted:
    """Build fixture ``name`` and extract it — asked for the cross-check, or with no keyword at all
    (the default) — recording what the gate returns each time it runs; the wrapper reads none of
    the gate's arguments."""
    reasons: list[str | None] = []
    gate = compiled_path._drawing_hazard

    def counted_gate(*args: Any, **kwargs: Any) -> str | None:
        reason = gate(*args, **kwargs)
        reasons.append(reason)
        return reason

    monkeypatch.setattr(compiled_path, "_drawing_hazard", counted_gate)
    envelope: ExtractionEnvelope | None = None
    refusal: ExtractionError | None = None
    with reachable.sockets_refused() as attempts:
        workflow = reachable.FIXTURES[name].build()
        with reachable.capturing() as reads:
            try:
                envelope = extract(workflow, cross_check=True) if asked else extract(workflow)
            except ExtractionError as error:
                refusal = error
    return Extracted(envelope, refusal, tuple(reads), tuple(attempts), tuple(reasons))


def outside_the_allow_list(reads: tuple[reachable.Read, ...]) -> list[reachable.Read]:
    """The reads no function of :data:`ALLOWED` made — a drawing's, the gate's, any other."""
    return [read for read in reads if read.decider not in ALLOWED]


def _record(envelope: ExtractionEnvelope | None) -> CrossCheck:
    assert envelope is not None
    surfaces = envelope.extracted_from.compiled
    assert surfaces is not None and surfaces.cross_check is not None
    return surfaces.cross_check


def _refused_by_the_gate(observed: Extracted) -> None:
    refusal = observed.refusal
    assert refusal is not None, "a builderless root is refused at the object boundary"
    assert refusal.reason is ExtractionErrorReason.NO_EXTRACTABLE_SURFACE
    gate_reasons = [reason for reason in observed.reasons if reason is not None]
    assert gate_reasons and any(reason in str(refusal) for reason in gate_reasons), str(refusal)


# ── The hard half ───────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", FIXTURES)
@pytest.mark.drawing_gate_tripwire
def test_drift_drawing_reachable_surface(name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """§3 test 13, hard: ``gebra.extract()`` asked for the cross-check records nothing outside the
    allow-list, runs no body and tries no socket; the gate is entered, and its own reason declines
    the drawing or refuses a builderless root — or the drawing is performed, nothing recorded."""
    observed = _extract(name, asked=True, monkeypatch=monkeypatch)

    assert outside_the_allow_list(observed.reads) == [], observed.reads
    assert reachable.bodies() == []
    assert observed.sockets == ()
    assert observed.reasons, "no gate for a drawing was entered"
    if reachable.FIXTURES[name].refused:
        _refused_by_the_gate(observed)
        return
    check = _record(observed.envelope)
    assert check.requested is True, check
    if check.performed:
        assert check.declined is None and observed.reasons[-1] is None, check
    else:
        assert check.declined is not None and check.declined in observed.reasons, check


@pytest.mark.parametrize("name", FIXTURES)
def test_drift_drawing_reachable_surface_by_default(
    name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """§3 test 13, hard, by default (DEC-47 §4 item (k)'s second kind): nothing outside the
    allow-list, no body, no socket; a builder-primary extraction enters no gate for a drawing and
    records the cross-check as not requested, and a builderless root takes the compiled-only path,
    whose drawing is gated asked or not, and is refused the same way."""
    ledger = GateLedger.armed(monkeypatch)
    observed = _extract(name, asked=False, monkeypatch=monkeypatch)

    assert outside_the_allow_list(observed.reads) == [], observed.reads
    assert reachable.bodies() == []
    assert observed.sockets == ()
    if reachable.FIXTURES[name].refused:
        _refused_by_the_gate(observed)
        return
    assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (1, 0, 0)
    check = _record(observed.envelope)
    assert (check.requested, check.performed, check.declined) == (False, False, None), check


def test_the_allow_list_holds_what_a_foreign_root_has_read() -> None:
    """The allow-list is not vacuous: a foreign root handed in with its builder has its ``builder``
    read by the dispatch and its ``checkpointer``, interrupt lists and ``node_error_handler_map``
    by §4.1's reads, through its own attribute access — each attributed to its ``gebra``
    function."""
    with reachable.capturing() as reads:
        extract(reachable.FIXTURES["key-foreign-root@root"].build(), cross_check=True)

    deciders = {read.decider for read in reads}
    assert deciders >= {
        "gebra.extraction.dispatch:_builder_backreference",
        "gebra.extraction.compiled:_checkpointer",
        "gebra.extraction.compiled:_gate_ids",
        "gebra.extraction.compiled:_error_handlers",
    }
    assert outside_the_allow_list(tuple(reads)) == []


def test_a_read_outside_the_allow_list_is_named() -> None:
    """The check itself: a drawing's read, the gate's, an unlisted ``gebra`` function's, an
    unattributed one and a metaclass hook ``abc``'s walk ran — under the drawing's decider or the
    gate's — are each outside; an allowed function's is not."""
    reads = (
        reachable.Read("x", "langgraph.pregel._algo", "langgraph.pregel._algo:prepare_single_task"),
        reachable.Read("x", "gebra.extraction.compiled", "gebra.extraction.compiled:_node_hazard"),
        reachable.Read("x", "gebra.extraction.compiled", "gebra.extraction.compiled:_draw"),
        reachable.Read("x", "probe", ""),
        reachable.Read(
            "Meta.__subclasscheck__",
            "langgraph._internal._runnable",
            "langgraph._internal._runnable:is_async_generator",
            abc_walk=True,
        ),
        reachable.Read(
            "Meta.__subclasscheck__",
            "gebra.extraction.compiled",
            "gebra.extraction.compiled:_drawing_hazard",
            abc_walk=True,
        ),
        reachable.Read("x", "gebra.extraction.dispatch", "gebra.extraction.dispatch:classify"),
    )

    assert outside_the_allow_list(reads) == list(reads[:6])


# ── The soft half ───────────────────────────────────────────────────────────────────────────


def _soft_half() -> None:
    observed: dict[str, frozenset[str]] = {}
    for name in reachable.DRAWABLE:
        drawn = reachable.draw_directly(name)
        assert drawn.bodies == (), (name, drawn.bodies)
        assert drawn.sockets == (), (name, drawn.sockets)
        assert not [read for read in drawn.reads if read.decider.startswith("gebra")], name
        observed[name] = reachable.inventory_reads(drawn)

    inventory.soft_exact_set(TEST, "drawing-reachable-fixtures", frozenset(observed))
    line = (substrate.LANGGRAPH_VERSION[0], substrate.LANGGRAPH_VERSION[1])
    recorded = inventory.INVENTORIES["drawing-reachable-fixtures"].recorded.get(line)
    if recorded is None:
        return  # the fixture-set surface reports a line never inventoried, once
    for name in sorted(observed):
        if name in recorded:
            inventory.soft_exact_set(TEST, inventory.REACHABLE_READS + name, observed[name])


def test_drift_drawing_reachable_surface_soft() -> None:
    """§3 test 13, soft: the drawing taken directly on each drawable fixture, the gate set aside;
    the reads per fixture compared exactly with the installed line's inventory — a difference is a
    soft divergence, never a failure. A body run, a socket tried or a read ``gebra`` made fails
    the test."""
    _soft_half()


def test_a_moved_read_names_its_fixture_and_a_line_never_inventoried_is_reported_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """How a new read on a line is reported: a read the inventory does not hold is one soft
    divergence on that fixture's own surface — the cell stays green — and a line with no recorded
    inventory is one divergence on the fixture-set surface, no per-fixture line beside it. Staged
    on a patched ledger, so nothing reaches the run's own summary."""
    staged: list[inventory.SoftDivergence] = []
    monkeypatch.setattr(inventory, "DIVERGENCES", staged)
    monkeypatch.delenv(conftest.REPORT_FILE_VARIABLE, raising=False)
    surfaces = cast(dict[str, inventory.SurfaceInventory], inventory.INVENTORIES)
    line = (substrate.LANGGRAPH_VERSION[0], substrate.LANGGRAPH_VERSION[1])
    surface = inventory.REACHABLE_READS + "node-metadata@root"
    recorded = surfaces[surface].recorded
    if line not in recorded:  # an uninventoried line (e.g. a future --pre resolution)
        pytest.skip(f"no recorded test-13 inventory for installed line {line}")
    dropped = min(recorded[line])
    monkeypatch.setitem(
        surfaces,
        surface,
        inventory.SurfaceInventory(
            owner=inventory.LANGGRAPH, recorded={**recorded, line: recorded[line] - {dropped}}
        ),
    )

    _soft_half()

    assert [divergence.surface for divergence in staged] == [surface]
    assert f"gained {[dropped]}" in staged[0].sentence()
    staged.clear()

    fixtures = surfaces["drawing-reachable-fixtures"].recorded
    monkeypatch.setitem(
        surfaces,
        "drawing-reachable-fixtures",
        inventory.SurfaceInventory(
            owner=inventory.LANGGRAPH, recorded={k: v for k, v in fixtures.items() if k != line}
        ),
    )

    _soft_half()

    assert [divergence.surface for divergence in staged] == ["drawing-reachable-fixtures"]
    assert staged[0].recorded is None
    assert "never been inventoried" in staged[0].sentence()


def test_drift_drawing_reachable_surface_census() -> None:
    """§3 test 13's census items (A1-D44's facts the key and the tests rest on), soft."""
    inventory.soft_exact_set(TEST, "drawing-reachable-census", reachable.census())


# ── The soft half's conditions, and the machinery's own controls ─────────────────────────────


def test_the_soft_half_takes_test_13s_own_fixtures_only() -> None:
    """The drawing is taken by name from the closed registry — never of an object handed in, never
    of a fixture holding a network-backed object — and the module that takes it imports nothing of
    ``gebra``, so no extraction and no switch in the library is on that path."""
    with pytest.raises(KeyError):
        reachable.draw_directly("not-a-fixture")
    for name, fixture in reachable.FIXTURES.items():
        if not fixture.drawable:
            with pytest.raises(ValueError, match="network-backed"):
                reachable.draw_directly(name)

    tree = ast.parse(Path(reachable.__file__).read_text(encoding="utf-8"))
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    } | {node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    assert not any(module.partition(".")[0] == "gebra" for module in imported), imported


def test_the_registry_names_every_shape_its_source_modules_define() -> None:
    """The reused shapes are named in the registry one by one, and the two shape modules define no
    shape the names leave out — a shape a later card adds there reaches the drawing with the gate
    set aside only through an edit to the names, and so through this test and the audit's review.
    The one shape left out by name is EX-35's module-name residual."""
    assert len(set(reachable.GATE_SHAPE_NAMES)) == len(reachable.GATE_SHAPE_NAMES)
    assert set(reachable.GATE_SHAPE_NAMES) == set(gate_shapes.SHAPES)
    assert set(reachable.KEPT_NAMES) == set(gate_shapes.KEPT)
    assert set(reachable.KEY_SHAPE_NAMES) == set(key_shapes.SHAPES)
    assert set(gate_shapes.RESIDUAL) == {"forged-module-runnable"}
    assert not [name for name in reachable.FIXTURES if name.startswith("forged-module-runnable")]


def _held_remote(graph: object, seen: list[object]) -> bool:
    """Whether a ``RemoteGraph`` is held at any level of ``graph``: by type identity along the
    unbound MRO, and from instance dictionaries read through the owner-checked descriptor with
    ``dict``'s own accessors and exact containers — so no hook of a fixture's own runs."""
    from langgraph.pregel.remote import RemoteGraph

    if any(graph is known for known in seen):
        return False
    seen.append(graph)
    if any(klass is RemoteGraph for klass in type.__dict__["__mro__"].__get__(type(graph))):
        return True
    held = reachable.instance_dictionary(graph)
    nodes = dict.get(held, "nodes") if held is not None else None
    if type(nodes) is not dict:
        return False
    for node in dict.values(nodes):
        members = reachable.instance_dictionary(node)
        if members is None:
            continue
        candidates = [dict.get(members, "bound")]
        subgraphs = dict.get(members, "subgraphs")
        if type(subgraphs) is list or type(subgraphs) is tuple:
            candidates.extend(subgraphs)
        if any(_held_remote(candidate, seen) for candidate in candidates if candidate is not None):
            return True
    return False


def test_no_drawable_fixture_holds_a_network_backed_object() -> None:
    """Never on a network-backed shape at any level: no drawable fixture holds a ``RemoteGraph``
    at its root or below, and the two that do are the two the soft half refuses to draw — each
    built with sockets refused, none trying one, and walked with nothing of its own recorded."""
    holding: set[str] = set()
    with reachable.sockets_refused() as attempts:
        for name, fixture in reachable.FIXTURES.items():
            graph = fixture.build()
            with reachable.capturing() as reads:
                found = _held_remote(graph, [])
            assert reads == [], (name, reads)
            if found:
                holding.add(name)
            gate_shapes.disarm()
            key_shapes.disarm()

    assert attempts == []
    assert holding == {"own-remote-graph@root", "own-remote-graph@child"}
    assert all(not reachable.FIXTURES[name].drawable for name in holding)


def _is_guarded(owner: Any, name: str, real: Callable[..., Any]) -> bool:
    """Whether the guard has replaced entry point ``name`` — read off the ``socket`` module for a
    function, and off the socket's class for a method (an instance hands out a fresh bound method,
    which is never the class's own object). Attribute reads only; nothing is called."""
    holder = owner if owner is socket else type(owner)
    return getattr(holder, name) is not real


def _guarded_call(owner: Any, name: str, real: Callable[..., Any], *args: Any) -> None:
    """Call ``owner.name`` only once the guard has replaced it, expecting the refusal."""
    assert _is_guarded(owner, name, real), f"{name} is not guarded: not called"
    with pytest.raises(ConnectionRefusedError):
        getattr(owner, name)(*args)


def test_the_guard_check_reads_each_entry_point_without_calling_it() -> None:
    """The check the socket controls make before each call reports each of the eight entry points
    unguarded outside the guard and guarded inside it — a method read off the socket's class — by
    attribute reads alone, so a guard that missed one stops the control before any call."""
    stream = socket.socket()
    try:
        entries: list[tuple[Any, str, Callable[..., Any]]] = [
            (socket, name, real) for name, real in _REAL_FUNCTIONS.items()
        ]
        entries += [(stream, name, real) for name, real in _REAL_METHODS.items()]
        assert len(entries) == 8
        assert not any(_is_guarded(owner, name, real) for owner, name, real in entries)
        with reachable.sockets_refused() as attempts:
            assert all(_is_guarded(owner, name, real) for owner, name, real in entries)
    finally:
        stream.close()

    assert attempts == []


def test_sockets_are_refused_and_then_restored() -> None:
    """The guard refuses each of its eight entry points — connections and a datagram by a socket's
    three methods, a connection and four name lookups by the module's functions — records each,
    and puts each one back. Each call is made only after checking that the guard replaced it, so
    a broken guard sends nothing anywhere."""
    with reachable.sockets_refused() as attempts:
        _guarded_call(
            socket, "create_connection", _REAL_FUNCTIONS["create_connection"], ("127.0.0.1", 9)
        )
        _guarded_call(socket, "getaddrinfo", _REAL_FUNCTIONS["getaddrinfo"], "localhost", 9)
        _guarded_call(socket, "gethostbyname", _REAL_FUNCTIONS["gethostbyname"], "localhost")
        _guarded_call(socket, "gethostbyname_ex", _REAL_FUNCTIONS["gethostbyname_ex"], "localhost")
        _guarded_call(socket, "getnameinfo", _REAL_FUNCTIONS["getnameinfo"], ("127.0.0.1", 9), 0)
        stream = socket.socket()
        datagram = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            _guarded_call(stream, "connect", _REAL_METHODS["connect"], ("127.0.0.1", 9))
            _guarded_call(stream, "connect_ex", _REAL_METHODS["connect_ex"], ("127.0.0.1", 9))
            _guarded_call(datagram, "sendto", _REAL_METHODS["sendto"], b"x", ("127.0.0.1", 9))
        finally:
            stream.close()
            datagram.close()

    assert attempts == [
        "create_connection",
        "getaddrinfo",
        "gethostbyname",
        "gethostbyname_ex",
        "getnameinfo",
        "socket.connect",
        "socket.connect_ex",
        "socket.sendto",
    ]
    for name, real in _REAL_FUNCTIONS.items():
        assert getattr(socket, name) is real, name
    for name, real in _REAL_METHODS.items():
        assert getattr(socket.socket, name) is real, name


class _SocketMeta(Mapping[str, str]):
    """A node's ``metadata`` (route 8) whose length the drawing reads; reading it tries a name
    lookup — only once the guard has replaced the lookup — and records what became of it."""

    tried: ClassVar[list[str]] = []

    def __getitem__(self, key: str) -> str:
        return "team"

    def __iter__(self) -> Iterator[str]:
        return iter(("owner",))

    def __len__(self) -> int:
        if socket.getaddrinfo is _REAL_FUNCTIONS["getaddrinfo"]:
            _SocketMeta.tried.append("unguarded: not tried")
            return 1
        try:
            socket.getaddrinfo("localhost", 9)
            _SocketMeta.tried.append("resolved")
        except ConnectionRefusedError:
            _SocketMeta.tried.append("refused")
        return 1


def test_the_drawing_is_taken_with_sockets_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """A name lookup a planted object tries while LangGraph draws it is refused and counted: the
    guard holds over the drawing itself, not only over the fixture's build. The probe fixture is
    added to the registry for this test alone."""
    _SocketMeta.tried.clear()
    fixture = reachable.Fixture(lambda: gate_shapes.linear(metadata=_SocketMeta()).compile())
    monkeypatch.setitem(reachable.FIXTURES, "socket-probe@root", fixture)

    drawn = reachable.draw_directly("socket-probe@root")

    assert _SocketMeta.tried and set(_SocketMeta.tried) == {"refused"}
    assert set(drawn.sockets) == {"getaddrinfo"}


def test_every_body_records_when_it_runs() -> None:
    """The body ledgers are live: this module's five bodies — the two node bodies and the tool
    raise, the router and the state-key reducer return their first argument — and each shape
    module's ``body`` record when they run, once each."""
    with pytest.raises(RuntimeError):
        reachable._bodies_node({})
    assert reachable._bodies_router({"x": 1}) == {"x": 1}
    assert reachable._bodies_reducer([1], [2]) == [1]
    with pytest.raises(RuntimeError):
        reachable._bodies_tool("q")
    with pytest.raises(RuntimeError):
        reachable._root_body({})
    with pytest.raises(RuntimeError):
        gate_shapes.body({})
    with pytest.raises(RuntimeError):
        key_shapes.body({})

    assert len(reachable.bodies()) == 7
    reachable.clear_bodies()


def test_the_capture_keeps_each_modules_arming_and_attributes_each_read() -> None:
    """A shape module's recorder records only while its module is armed, as in that module's own
    tests; one fired by the test's own code reads as the probe's, with no decider; one fired by
    LangGraph's code reads as that module's — the decider its function."""
    gate_shapes.disarm()
    with reachable.capturing() as reads:
        gate_shapes.RecValue().__bool__()
    assert reads == []

    gate_shapes.arm()
    with reachable.capturing() as reads:
        gate_shapes.RecValue().__bool__()
        channel = BinaryOperatorAggregate(list, operator=gate_shapes.author_operator)
        channel.update([["update"]])

    assert reads[0] == reachable.Read("RecValue.__bool__", reachable.PROBE, "")
    assert reads[1].hook == "author reducer operator"
    assert reads[1].reader == "langgraph.channels.binop"
    assert reads[1].decider.startswith("langgraph.channels.binop:")


def test_a_metaclass_hook_abc_runs_is_marked_and_an_instances_class_read_is_not() -> None:
    """The ``abc`` mark is the metaclass hook ``abc`` runs: a class check of a fresh class against
    ``Runnable`` (an abstract class) has ``abc`` walk its subclasses — EX-31's recording
    metaclasses among them, their module armed — and each hook so run is marked; an instance's
    ``__class__`` that ``isinstance`` reads through ``abc`` is the instance's own read, and is
    not."""
    key_shapes.arm()
    gate_shapes.arm()
    fresh = type("Fresh", (), {})
    with reachable.capturing() as reads:
        isinstance(fresh(), Runnable)
        isinstance(gate_shapes.ForgedManaged(), BaseChannel)

    walked = [read for read in reads if read.abc_walk]
    assert walked, reads
    assert all(read.hook.startswith(("HookMeta.", "ForeignMeta.")) for read in walked), walked
    assert any(read.hook.endswith(".__subclasscheck__") for read in walked)
    (instance_read,) = [read for read in reads if read.hook == "ForgedManaged.__class__"]
    assert instance_read.abc_walk is False


def test_only_the_interpreters_own_read_is_left_out_of_the_inventory() -> None:
    """From CPython 3.13 ``inspect`` asks a bound object for ``__partialmethod__`` through
    ``functools._unwrap_partialmethod``; that read alone is marked the interpreter's and left out
    of the inventory, and below 3.13 there is none."""
    drawn = reachable.draw_directly("bound-forged-dict@root")

    interpreter = {read.hook for read in drawn.reads if read.interpreter}
    if sys.version_info >= (3, 13):
        assert interpreter == {"ForgedDictBound.__getattr__(__partialmethod__)"}
    else:
        assert interpreter == set()
    assert reachable.inventory_reads(drawn) == {
        read.spelled() for read in drawn.reads if not (read.interpreter or read.abc_walk)
    }


def test_the_inventory_is_recorded_for_the_four_pinned_lines() -> None:
    """The recorded inventory holds the four pinned cells' langgraph lines — the three frozen at F2
    and cell 4's 1.3 line (GOV-19) — every recorded fixture is one of test 13's own, and each
    line's per-fixture surfaces are the fixtures it names."""
    fixtures = inventory.INVENTORIES["drawing-reachable-fixtures"].recorded
    census = inventory.INVENTORIES["drawing-reachable-census"].recorded

    assert set(fixtures) == set(census) == {(1, 0), (1, 1), (1, 2), (1, 3)}
    names = set().union(*fixtures.values())
    surfaces = {
        key[len(inventory.REACHABLE_READS) :]
        for key in inventory.INVENTORIES
        if key.startswith(inventory.REACHABLE_READS)
    }
    assert surfaces == names
    line = (substrate.LANGGRAPH_VERSION[0], substrate.LANGGRAPH_VERSION[1])
    if line in fixtures:
        assert fixtures[line] <= set(reachable.DRAWABLE)
    held = {
        read
        for key, surface in inventory.INVENTORIES.items()
        if key.startswith(inventory.REACHABLE_READS) or key == "drawing-reachable-census"
        for reads in surface.recorded.values()
        for read in reads
    }
    assert held and not any("," in read or "\n" in read for read in held)
