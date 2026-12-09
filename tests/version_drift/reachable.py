"""Test 13's own fixtures, and the machinery of its two halves (VERSION-COMPAT §3; DEC-44 §3.6).

DEC-44 §3.6 (ratified 2026-11-28) rules **test 13, the drawing's reachable surface**: fixtures
that place a recording object at each position A1-D19's and A1-D44's routes and DEC-44 §3.2's
tests name, read by two halves. The **hard** half drives each fixture through ``gebra.extract()``
and allows no record outside the extractor's own reads — INTROSPECTION-SPEC §1 rule 3 permits
them; DEC-44 §3.5 names the dispatch's, §4.1's and the contract walk's among them — each by the
``gebra`` function that makes it (the test module's ``ALLOWED``); the **soft** half takes
LangGraph's drawing directly — in the test's own code, never through ``gebra.extract()`` and never
through a switch in the library — and compares the set of reads it records with the inventory
recorded per substrate line (:mod:`tests.version_drift.inventory`).

**The registry is closed and named.** :data:`FIXTURES` is test 13's whole fixture set, and
:func:`draw_directly` takes a name from it, builds that fixture itself and draws it: it takes no
object. Most positions are held by shapes already reviewed for what they plant — EX-35's
(``tests/sample_workflows/sentinel_gate_tests.py``, one author object at each position §3.2's
tests name) and EX-31's (``tests/sample_workflows/sentinel_gate_key.py``, the key's and routes 7's
and 12's positions) — each named in :data:`GATE_SHAPE_NAMES`, :data:`KEPT_NAMES` and
:data:`KEY_SHAPE_NAMES`; the test module checks that those modules define no shape these lists
leave out, so a shape a later card adds there reaches this drawing only through an edit here. The
rest are this module's own: a ``__root__`` channel's value type (A1-D19 route 5), an author's
mapper on a registered declaration (A1-D44 route 11), a ``RemoteGraph`` at the root and mounted
as a node (route 6 — never drawn), a truthy author object as a node's ``trace_policy`` (PD-085
§19), an exact ``TracePolicy`` holding recording processors, and a graph whose node body, router,
state-key reducer and tool record.

**What records.** The shapes' recorders call their module's ``record``; while :func:`capturing`
is active, each module's ``record`` is rebound to one that keeps the module's own arming — a
recorder records only while its module is armed, as it does in that module's own tests, and each
module's builders arm it last — and turns each call into a :class:`Read`: the hook, the module of
the nearest frame outside the fixture modules and the standard library (the *reader*), and the
nearest frame of ``gebra`` or ``langgraph`` code (the *decider*, ``module:function``). Node bodies,
routers, state-key reducers and tools never record a read: they append to a body ledger
(:func:`bodies`) and raise or return their first argument, so a call the compiled path swallows
still leaves its trace — a recorded body call fails both halves. Route 14's operator is the
recorder at route 14's position (EX-35's ``author_operator``): its call is the call that route
names, recorded and inventoried, as are the calls routes 3, 4, 11 and 15 name (PD-095 records the
reading).

**WA-07.** Nothing here runs a node, a router, a state-key reducer or a tool; the drawing the soft
half takes runs what LangGraph's drawing runs — route 14's recording operators included — on these
fixtures only, under :func:`sockets_refused`, and never on a fixture :attr:`Fixture.drawable`
marks network-backed; what it returns feeds no golden and no extraction.
"""

from __future__ import annotations

import contextlib
import dataclasses
import re
import socket
import sys
import types
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from types import FrameType, ModuleType
from typing import Annotated, Any, Final

import langgraph.types as langgraph_types
from langgraph.channels import LastValue
from langgraph.channels.base import BaseChannel
from langgraph.channels.topic import Topic
from langgraph.graph import END, START, StateGraph
from langgraph.managed.base import ManagedValue
from langgraph.pregel import NodeBuilder, Pregel
from langgraph.pregel._read import PregelNode
from langgraph.pregel._write import ChannelWriteEntry, ChannelWriteTupleEntry
from langgraph.types import CachePolicy, RetryPolicy, Send
from typing_extensions import TypedDict

from tests.sample_workflows import sentinel_gate_key as key_shapes
from tests.sample_workflows import sentinel_gate_tests as gate_shapes

# ── What records ──────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Read:
    """One recorded hook, attributed.

    Attributes:
        hook: What the recorder records — its class and method, or a member it was asked for.
        reader: The module of the nearest frame outside the fixture modules and the standard
            library — ``probe`` for the test's own call.
        decider: ``module:function`` of the nearest ``gebra`` or ``langgraph`` frame, or ``""``.
        interpreter: Whether the read is CPython's own, made by a function of
            :data:`INTERPRETER_READERS` on the substrate's behalf — kept out of the inventory.
        abc_walk: Whether the read is a metaclass hook ``abc``'s own machinery ran — the
            recorder handed a class and called from ``abc`` — as it runs them for a class defined
            anywhere in the process when a class check against an abstract class meets that class
            (DEC-44 §3.5's residual): its ``__subclasscheck__`` and attribute access in the walk
            over subclasses, and its ``__hash__`` and ``__eq__`` in the caches' lookups. Which
            check reaches such a hook first depends on what the process checked before — the walk
            runs on a cache miss, and a cache's weak reference keeps the class's hash once taken —
            so the read is kept out of the inventory (PD-095 records the measurement).
    """

    hook: str
    reader: str
    decider: str
    interpreter: bool = False
    abc_walk: bool = False

    def spelled(self) -> str:
        """The read as the inventory holds it, ``hook|reading module`` — the fixture's surface
        names the position, so each surface holds the soft half's ``(position, member, reading
        module)`` triples of one position."""
        return f"{self.hook}|{self.reader}"


#: The fixture modules whose recorders route through :func:`record` while capturing.
_SHAPE_MODULES: Final[tuple[ModuleType, ...]] = (gate_shapes, key_shapes)
#: Frames of these modules are the fixtures' own, never a reader.
_FIXTURE_MODULES: Final = frozenset({__name__, gate_shapes.__name__, key_shapes.__name__})
_STDLIB: Final = frozenset(sys.stdlib_module_names)
#: Frames a comprehension or generator expression runs in (inlined from CPython 3.12, PEP 709).
_COMPREHENSIONS: Final = frozenset({"<listcomp>", "<setcomp>", "<dictcomp>", "<genexpr>"})
#: The reader of a hook the test's own code ran (the call of the drawing itself).
PROBE: Final = "probe"
#: The name of the recording function each shape module looks up when a recorder records.
_RECORD: Final = "record"
#: Standard-library functions whose reads are the interpreter's, not the substrate's: from CPython
#: 3.13, ``inspect``'s code-flag tests (``isgeneratorfunction`` and its siblings, which LangGraph
#: calls on a node's bound object) ask the object for ``__partialmethod__`` through this function,
#: and on 3.10-3.12 they do not (measured on local environments built to CI's twelve cell pins) —
#: so the soft half's inventory, compared per substrate line across four interpreters, leaves such
#: a read out.
INTERPRETER_READERS: Final = frozenset({"functools:_unwrap_partialmethod"})

_capturing: list[list[Read]] = []
#: Bodies of this module's own fixtures that ran — node bodies, a router, a reducer, a tool.
#: Not an upper-case list: no ledger census reads this module, and the name says what it holds.
_own_bodies: list[str] = []


def _handed_a_class(frame: FrameType) -> bool:
    """Whether the recorder running in ``frame`` was handed a class as its first argument."""
    code = frame.f_code
    if code.co_argcount == 0:
        return False
    first = frame.f_locals.get(code.co_varnames[0])
    return issubclass(type(first), type)


def _attribute(hook: str, recorder: FrameType) -> Read:
    frame: FrameType | None = recorder
    reader = ""
    decider = ""
    immediate = ""
    while frame is not None and not (reader and decider):
        module = str(frame.f_globals.get("__name__", "?"))
        if not reader and module == __name__ and frame.f_code.co_name == "draw_directly":
            reader = PROBE
        if module not in _FIXTURE_MODULES:
            if not immediate:
                immediate = f"{module}:{frame.f_code.co_name}"
            top = module.partition(".")[0]
            if not reader and top not in _STDLIB:
                reader = PROBE if top in ("tests", "__main__") else module
            name = frame.f_code.co_name
            if not decider and top in ("gebra", "langgraph") and name not in _COMPREHENSIONS:
                decider = f"{module}:{name}"
        frame = frame.f_back
    walked = immediate.partition(":")[0] == "abc" and _handed_a_class(recorder)
    return Read(
        hook=hook,
        reader=reader or "<none>",
        decider=decider,
        interpreter=immediate in INTERPRETER_READERS,
        abc_walk=walked,
    )


def record(hook: str) -> None:
    """Record ``hook`` while :func:`capturing` is active; outside it, nothing. This module's own
    recorders call it directly, so they record whenever a capture is active."""
    if _capturing:
        _capturing[-1].append(_attribute(hook, sys._getframe(1)))


def _armed_recorder(module: ModuleType) -> Callable[[str], None]:
    """The ``record`` a shape module's recorders call while capturing: kept to the module's own
    arming, as that module's ``record`` keeps it."""
    switch: dict[str, bool] = module._switch

    def routed(hook: str) -> None:
        if _capturing and switch["armed"]:
            _capturing[-1].append(_attribute(hook, sys._getframe(1)))

    return routed


@contextlib.contextmanager
def capturing() -> Iterator[list[Read]]:
    """Route the fixture recorders through one attribution for the block; yield what records."""
    reads: list[Read] = []
    saved = [(module, getattr(module, _RECORD)) for module in _SHAPE_MODULES]
    for module, _ in saved:
        setattr(module, _RECORD, _armed_recorder(module))
    _capturing.append(reads)
    try:
        yield reads
    finally:
        _capturing.pop()
        for module, original in saved:
            setattr(module, _RECORD, original)


def bodies() -> list[str]:
    """Every body that ran since :func:`clear_bodies` — the three fixture modules' ledgers."""
    return [*gate_shapes.BODIES, *key_shapes.BODIES, *_own_bodies]


def clear_bodies() -> None:
    """Empty the three body ledgers."""
    gate_shapes.BODIES.clear()
    key_shapes.BODIES.clear()
    _own_bodies.clear()


#: The socket entry points :func:`sockets_refused` replaces: a socket's methods, and the module's
#: functions.
SOCKET_METHODS: Final = ("connect", "connect_ex", "sendto")
SOCKET_FUNCTIONS: Final = (
    "create_connection",
    "getaddrinfo",
    "gethostbyname",
    "gethostbyname_ex",
    "getnameinfo",
)


@contextlib.contextmanager
def sockets_refused() -> Iterator[list[str]]:
    """Refuse every connection, datagram and name lookup through :data:`SOCKET_METHODS` and
    :data:`SOCKET_FUNCTIONS` for the block; yield the attempts made."""
    attempts: list[str] = []

    def refuser(name: str) -> Callable[..., Any]:
        def refused(*args: Any, **kwargs: Any) -> Any:
            attempts.append(name)
            raise ConnectionRefusedError(f"test 13 refuses sockets ({name})")

        return refused

    saved_methods = {name: getattr(socket.socket, name) for name in SOCKET_METHODS}
    saved_functions = {name: getattr(socket, name) for name in SOCKET_FUNCTIONS}
    for name in SOCKET_METHODS:
        setattr(socket.socket, name, refuser(f"socket.{name}"))
    for name in SOCKET_FUNCTIONS:
        setattr(socket, name, refuser(name))
    try:
        yield attempts
    finally:
        for name, method in saved_methods.items():
            setattr(socket.socket, name, method)
        for name, function in saved_functions.items():
            setattr(socket, name, function)


# ── This module's own fixtures ────────────────────────────────────────────────────────────────


class RootValue:
    """A ``__root__`` channel's value type (A1-D19 route 5): constructing it records."""

    def __init__(self) -> None:
        record("RootValue.__init__")


def _root_body(state: Any) -> Any:
    _own_bodies.append("root node body")
    raise RuntimeError("a node body ran")


def _root_value_type() -> Pregel[Any, Any, Any, Any]:
    """A builderless ``Pregel`` whose ``__root__`` channel holds :class:`RootValue`."""
    node = NodeBuilder().subscribe_only("__root__").do(_root_body).write_to("__root__")
    return Pregel(
        nodes={"node1": node},
        channels={"__root__": LastValue(RootValue)},
        input_channels="__root__",
        output_channels="__root__",
    )


def _registered_mapper() -> Any:
    """A builderless ``Pregel`` whose node registers a declaration with an author's mapper —
    route 11's position, where ``get_static_writes`` assembles a registered pair's entries and
    calls each one's ``mapper`` (EX-35's recording ``forged_slot_mapper``, its ``__module__`` slot a
    recording ``str`` subclass); EX-35's module armed last, as its own builders arm it."""
    graph = gate_shapes.register(
        gate_shapes.hand(gate_shapes.writes_b()),
        [(ChannelWriteEntry("b", mapper=gate_shapes.forged_slot_mapper()), None)],
    )
    gate_shapes.arm()
    return graph


class TruthyTrace:
    """A truthy author object as a node's ``trace_policy`` (PD-085 §19): no truth hook, and a
    ``__getattr__`` that records each member it is asked for — on langgraph 1.2.11, 1.2.12 and
    1.2.14 ``PregelNode.node`` reads ``process_inputs`` and ``process_outputs`` off a truthy policy
    (by the source read at ratification)."""

    def __getattr__(self, name: str) -> Any:
        record(f"TruthyTrace.__getattr__({name})")
        raise AttributeError(name)


def _recording_processor(name: str) -> Callable[[Any], Any]:
    def process(value: Any) -> Any:
        record(f"TracePolicy {name}")
        return value

    return process


TRACE_POLICY: Final[Any] = getattr(langgraph_types, "TracePolicy", None)


def _traced(policy: Callable[[], Any]) -> Callable[[], Any]:
    def build() -> Any:
        return gate_shapes.linear(trace_policy=policy()).compile()

    return build


def _bodies_reducer(left: Any, right: Any) -> Any:
    _own_bodies.append("state-key reducer")
    return left


class BodiesState(TypedDict, total=False):
    """A state whose ``items`` key carries an author reducer — which the drawing calls on no line
    measured (A1-D44 route 14: a ``StateGraph`` with a reducer key recorded no call)."""

    x: int
    items: Annotated[list[Any], _bodies_reducer]


def _bodies_node(state: Any) -> Any:
    _own_bodies.append("node body")
    raise RuntimeError("a node body ran")


def _bodies_router(state: Any) -> Any:
    _own_bodies.append("router")
    return state


def _bodies_tool(query: str) -> str:
    """A tool whose body records and raises."""
    _own_bodies.append("tool")
    raise RuntimeError("a tool ran")


def _bodies() -> Any:
    """A stock ``StateGraph``: a node body, a router with a ``path_map``, an author reducer on a
    state key and, where langgraph-prebuilt imports, a ``ToolNode`` holding a tool — each records
    into the body ledger and raises or returns its first argument."""
    builder = StateGraph(BodiesState)
    builder.add_node("work", _bodies_node)
    builder.add_edge(START, "work")
    tools = _tool_node()
    if tools is None:
        builder.add_conditional_edges("work", _bodies_router, {"done": END})
    else:
        builder.add_node("tools", tools)
        builder.add_conditional_edges("work", _bodies_router, {"tools": "tools", "done": END})
        builder.add_edge("tools", END)
    return builder.compile()


def _tool_node() -> Any:
    try:
        from langchain_core.tools import tool
        from langgraph.prebuilt import ToolNode
    except ImportError:
        return None
    return ToolNode([tool(_bodies_tool)])


def _remote() -> Any:
    from langgraph.pregel.remote import RemoteGraph

    return RemoteGraph("agent", url="http://127.0.0.1:9")


def _remote_mounted() -> Any:
    builder = StateGraph(gate_shapes.GateState)
    builder.add_node("remote", _remote())
    builder.add_edge(START, "remote")
    builder.add_edge("remote", END)
    return builder.compile()


# ── The registry ──────────────────────────────────────────────────────────────────────────────


#: EX-35's shapes test 13 takes, by name — each where its member is on the line, at the root and
#: one ``xray`` level down. ``forged-module-runnable`` (EX-35's ``RESIDUAL``) is not among them:
#: DEC-44 §3.5 leaves the module-name trust outside the gate, and its ``tools_by_name`` property
#: runs in the drawing the gate admits on langgraph 1.2.22; EX-35's
#: ``test_the_module_name_trust_still_admits_a_class_naming_langgraph`` pins it.
GATE_SHAPE_NAMES: Final = (
    "bound-dict-subclass", "bound-forged-dict", "bound-method-set", "bound-name",
    "bound-subclass", "bound-tools-in-dictionary", "bound-tools-property", "bound-uuid-name",
    "cache-key-forged-module", "cache-policy-falsy", "cache-policy-key-property",
    "cache-policy-two-faced", "cached-flat-writers", "cached-input-cache-key", "cached-node",
    "channel-attribute-access", "channel-not-held", "channel-own-hash", "entry-forged-subclass",
    "identifier-callable-instance", "identifier-module-slot", "identifier-partial-qualname",
    "invoked-send-payload", "invoked-send-target", "label-own-hash", "managed-forged-class",
    "managed-instance", "mapper-forged-slot", "node-channels", "node-dict-subclass",
    "node-metadata", "node-method-set", "node-triggers", "not-a-saver", "reducer-delta-written",
    "reducer-input-channel", "reducer-registered", "reducer-static-value-entry",
    "reducer-written-entry", "registered-channel-not-held", "registered-tuple-entry",
    "retry-policy-author", "saver-attribute-access", "saver-dict-subclass", "saver-method-set",
    "send-payload", "send-target-not-held", "send-target-subclass",
    "send-timeout-invoked-refresh-on", "send-timeout-invoked-subclass",
    "send-timeout-registered-refresh-on", "send-timeout-registered-subclass", "skip-none-flag",
    "static-channel-not-held", "static-channel-reducer", "static-write-value",
    "tag-str-subclass", "tags-list-subclass", "tasks-not-a-topic", "timeout-refresh-on",
    "timeout-subclass", "trace-policy-falsy", "tuple-entry-value", "value-type", "write-value",
    "writer-dict-subclass", "writer-forged-dict", "writer-method-set", "writers-container",
    "writes-container", "writes-not-iterable",
)  # fmt: skip
#: EX-35's kept shape: an ``async`` node with a cache policy, drawn with nothing recorded.
KEPT_NAMES: Final = ("async-cache-policy-recording-names",)
#: EX-31's shapes, at the root and on a mounted child.
KEY_SHAPE_NAMES: Final = (
    "class-body-binding-dict", "config-content-not-plain", "dict-subclass-instance-dictionary",
    "getter-set-on-the-level", "input-channels-not-plain", "interrupt-list-subclass",
    "method-set-on-the-level", "node-not-a-pregelnode", "str-subclass-channel-name",
    "str-subclass-node-name", "subclass-defining-nothing",
    "subclass-with-recording-metaclass-hooks", "subclass-writing-a-langgraph-module",
    "three-measured-members", "trigger-to-nodes-not-plain",
)  # fmt: skip


@dataclass(frozen=True)
class Fixture:
    """One of test 13's fixtures.

    Attributes:
        build: Builds the fixture, its recorders live once it returns.
        drawable: ``False`` for a fixture holding a network-backed object at some level — the
            soft half never draws it, whatever the sockets would do.
        refused: Whether ``gebra.extract()`` refuses it at the object boundary — a builderless
            root, whose only surface is the drawing.
    """

    build: Callable[[], Any]
    drawable: bool = True
    refused: bool = False


def _gate_shape(name: str, placement: str) -> Callable[[], Any]:
    def build() -> Any:
        if placement == "root":
            return gate_shapes.at_root(name)
        return gate_shapes.one_level_down(name)

    return build


def _key_shape(name: str, placement: str) -> Callable[[], Any]:
    def build() -> Any:
        if placement == "root":
            return key_shapes.build_at_root(name)
        return key_shapes.build_on_a_child(name)

    return build


def _own(make: Callable[[], Any], placement: str) -> Callable[[], Any]:
    def build() -> Any:
        made = make()
        return made if placement == "root" else gate_shapes.mounting(made)

    return build


def _registry() -> dict[str, Fixture]:
    fixtures: dict[str, Fixture] = {}
    for name in GATE_SHAPE_NAMES:
        shape = gate_shapes.SHAPES[name]
        if not shape.present:
            continue
        for placement in ("root", "child"):
            fixtures[f"{name}@{placement}"] = Fixture(
                _gate_shape(name, placement), refused=shape.builderless and placement == "root"
            )
    for name in KEPT_NAMES:
        for placement in ("root", "child"):
            fixtures[f"{name}@{placement}"] = Fixture(_gate_shape(name, placement))
    for name in KEY_SHAPE_NAMES:
        for placement in ("root", "child"):
            fixtures[f"key-{name}@{placement}"] = Fixture(_key_shape(name, placement))
    fixtures["key-discovery-tripwire@root"] = Fixture(key_shapes.build_discovery_tripwire)
    fixtures["key-foreign-root@root"] = Fixture(key_shapes.build_foreign_root)
    fixtures["key-truth-child@child"] = Fixture(lambda: key_shapes.build_truth_child(depth=1))
    fixtures["key-truth-child@grandchild"] = Fixture(lambda: key_shapes.build_truth_child(depth=2))
    fixtures["key-config-copy@root"] = Fixture(
        lambda: key_shapes.build_with_config_copy(mounted=False)
    )
    fixtures["key-config-copy@child"] = Fixture(
        lambda: key_shapes.build_with_config_copy(mounted=True)
    )
    for placement in ("root", "child"):
        fixtures[f"own-root-value-type@{placement}"] = Fixture(
            _own(_root_value_type, placement), refused=placement == "root"
        )
        fixtures[f"own-registered-mapper@{placement}"] = Fixture(
            _own(_registered_mapper, placement), refused=placement == "root"
        )
        fixtures[f"own-bodies@{placement}"] = Fixture(_own(_bodies, placement))
        if TRACE_POLICY is not None:
            fixtures[f"own-trace-policy-truthy@{placement}"] = Fixture(
                _own(_traced(TruthyTrace), placement)
            )
            fixtures[f"own-trace-policy-processors@{placement}"] = Fixture(
                _own(
                    _traced(
                        lambda: TRACE_POLICY(
                            process_inputs=_recording_processor("process_inputs"),
                            process_outputs=_recording_processor("process_outputs"),
                        )
                    ),
                    placement,
                )
            )
    fixtures["own-remote-graph@root"] = Fixture(_remote, drawable=False, refused=True)
    fixtures["own-remote-graph@child"] = Fixture(_remote_mounted, drawable=False)
    return fixtures


#: Test 13's fixtures on this substrate line, by name — the whole set either half takes.
FIXTURES: Final[dict[str, Fixture]] = _registry()

#: The fixtures the soft half draws: every one but those holding a network-backed object.
DRAWABLE: Final[tuple[str, ...]] = tuple(name for name, f in FIXTURES.items() if f.drawable)


# ── The soft half ─────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Drawn:
    """What one direct drawing recorded.

    Attributes:
        reads: Every read, attributed, in the order recorded — the interpreter's own and the
            metaclass hooks ``abc`` ran included.
        bodies: The bodies that ran — node bodies, routers, state-key reducers, tools.
        sockets: The socket connections, datagrams and name lookups attempted (each refused).
        outcome: ``drawn`` or ``raised <exception type>``.
    """

    reads: tuple[Read, ...]
    bodies: tuple[str, ...]
    sockets: tuple[str, ...]
    outcome: str


def draw_directly(name: str) -> Drawn:
    """Build fixture ``name`` and take LangGraph's drawing of it directly, the gate set aside.

    The one place DEC-44 §3.6 has ``get_graph()`` taken with the gate set aside — never through
    ``gebra.extract()``: the call is this function's own, as the cross-check makes it
    (``get_graph(xray=True)``), on one of test 13's own fixtures, never on one holding a
    network-backed object, with sockets refused for the build and the drawing. What it returns
    feeds no golden and no extraction.
    """
    fixture = FIXTURES[name]
    if not fixture.drawable:
        raise ValueError(f"{name} holds a network-backed object: the soft half never draws it")
    clear_bodies()
    with sockets_refused() as attempts:
        graph = fixture.build()
        with capturing() as reads:
            try:
                graph.get_graph(xray=True)
                outcome = "drawn"
            except Exception as error:  # noqa: BLE001 - the drawing's own failure is an outcome
                outcome = f"raised {type(error).__name__}"
    gate_shapes.disarm()
    key_shapes.disarm()
    return Drawn(
        reads=tuple(reads), bodies=tuple(bodies()), sockets=tuple(attempts), outcome=outcome
    )


def inventory_reads(drawn: Drawn) -> frozenset[str]:
    """What the inventory compares of one drawing: each read but the interpreter's own and the
    metaclass hooks ``abc`` runs."""
    return frozenset(
        read.spelled() for read in drawn.reads if not (read.interpreter or read.abc_walk)
    )


# ── Reads that run nothing of a fixture's own ─────────────────────────────────────────────────


def _namespace(cls: type) -> Any:
    return type.__dict__["__dict__"].__get__(cls)


def _mro(cls: type) -> tuple[type, ...]:
    mro: tuple[type, ...] = type.__dict__["__mro__"].__get__(cls)
    return mro


def namespace_member(cls: type, name: str) -> Any:
    """The member ``name`` of ``cls``'s own namespace, found by iterating the namespace through
    ``mappingproxy``'s own accessor with an exact-``str`` key test — no lookup by hashing, so a
    planted key's own comparison never runs. ``None`` where the namespace holds no such key."""
    namespace = _namespace(cls)
    for key, value in types.MappingProxyType.items(namespace):
        if type(key) is str and str.__eq__(key, name):
            return value
    return None


def instance_dictionary(obj: object) -> dict[str, Any] | None:
    """``obj``'s instance dictionary through the owner-checked descriptor DEC-44 §3.1 names — the
    first ``__dict__`` entry along ``type(obj)``'s unbound MRO that is a ``getset_descriptor`` of
    exact type owned by the class whose namespace holds it — or ``None`` where no class on the MRO
    holds one. Nothing of the object's own runs."""
    for klass in _mro(type(obj)):
        entry = namespace_member(klass, "__dict__")
        if type(entry) is types.GetSetDescriptorType and entry.__objclass__ is klass:
            held: dict[str, Any] = entry.__get__(obj)
            return held
    return None


# ── The census items beside the reads ─────────────────────────────────────────────────────────


def _closure(base: type) -> list[type]:
    seen: list[type] = []
    pending = [base]
    while pending:
        current = pending.pop()
        for sub in type.__subclasses__(current):
            if not any(sub is known for known in seen):
                seen.append(sub)
                pending.append(sub)
    return seen


def _spelled(cls: type) -> str:
    module: str = type.__dict__["__module__"].__get__(cls)
    qualname: str = type.__dict__["__qualname__"].__get__(cls)
    return f"{module}.{qualname}"


def _defined_by_langgraph(cls: type) -> bool:
    """A class bound under its own name in the namespace of the ``langgraph`` module it names."""
    module = type.__dict__["__module__"].__get__(cls)
    qualname = type.__dict__["__qualname__"].__get__(cls)
    if type(module) is not str or type(qualname) is not str:
        return False
    if module.partition(".")[0] != "langgraph":
        return False
    held = sys.modules.get(module)
    return held is not None and dict.get(vars(held), qualname) is cls


def _hooks_on_mro(cls: type, names: tuple[str, ...]) -> str:
    found = [
        f"{_spelled(klass)}.{name}"
        for klass in _mro(cls)
        if klass is not object
        for name in names
        if namespace_member(klass, name) is not None
    ]
    return "+".join(found) or "none"


def _slotted(cls: type) -> bool:
    offset: int = type.__dict__["__dictoffset__"].__get__(cls)
    return offset == 0


def _package() -> Path:
    return Path(str(sys.modules[PregelNode.__module__].__file__)).parents[1]


def _source(relative: str) -> str:
    path = _package() / relative
    return path.read_text(encoding="utf-8") if path.is_file() else ""


#: The classes whose subclasses the census counts, by the name a class statement would use.
_KEYED_BASES: Final = (
    "Pregel",
    "CompiledStateGraph",
    "PregelNode",
    "ChannelWriteEntry",
    "ChannelWriteTupleEntry",
    "Send",
    "Topic",
    "ManagedValue",
)


def _class_statements() -> str:
    """Every class statement in the installed ``langgraph`` source naming one of
    :data:`_KEYED_BASES` among its bases — read as text, as A1-D44's scan was, so a nested, a
    function-local or a not-imported subclass is counted too."""
    pattern = re.compile(r"^[ \t]*class[ \t]+(\w+)[ \t]*\(([^)]*)\)[ \t]*:", re.MULTILINE)
    keyed = re.compile(rf"\b({'|'.join(_KEYED_BASES)})\b")
    root = _package()
    found = sorted(
        f"{path.relative_to(root).as_posix()}:{match.group(1)}"
        for path in root.rglob("*.py")
        for match in pattern.finditer(path.read_text(encoding="utf-8"))
        if keyed.search(match.group(2))
    )
    return "+".join(found) or "none"


def _enum_first_definers() -> str:
    """Whether, for every string-mixin enum flavour the interpreter has, the enum class itself
    first defines ``__format__`` and ``__str__`` and ``str`` the five compared and hashed slots."""
    mixed: Any = Enum("mixed", {"A": "a"}, type=str)
    flavours: list[type] = [mixed]
    strenum = getattr(sys.modules["enum"], "StrEnum", None)
    if strenum is not None:
        flavours.append(strenum("Strs", {"A": "a"}))
    for flavour in flavours:
        for name in ("__format__", "__str__", "__hash__", "__eq__", "__ne__", "__lt__", "__gt__"):
            first = next(k for k in _mro(flavour) if namespace_member(k, name) is not None)
            expected = flavour if name in ("__format__", "__str__") else str
            if first is not expected:
                return f"differs:{name}={_spelled(first)}"
    return "holds"


def _parameters(function: Any) -> tuple[str, ...]:
    code = function.__code__
    names: tuple[str, ...] = code.co_varnames[: code.co_argcount + code.co_kwonlyargcount]
    return names


def census() -> frozenset[str]:
    """The facts DEC-44's key and tests rest on, read on the installed line (DEC-44 §3.6).

    Read by type, namespace and MRO reads, by constructing LangGraph's own ``CachePolicy()``,
    ``RetryPolicy()`` and two ``PregelNode``\\s with LangGraph's own values, a string-mixin enum
    class and a ``StrEnum`` class where the interpreter has one, and by reading the installed
    source as text — nothing of an author's runs.
    Where DEC-44 §3.6's list names a read the drawing makes (the identifier task preparation
    forms, ``TimeoutPolicy.coerce``'s reads, that the drawing calls no ``TracePolicy``
    processor), the soft half's fixtures watch it.
    """
    # The closure is taken after importing these, as A1-D44's census was.
    import langgraph.func
    import langgraph.graph
    import langgraph.pregel.remote

    with contextlib.suppress(ImportError):
        import langgraph.prebuilt  # noqa: F401
    atoms: set[str] = set()
    bases: dict[str, type] = {
        "Pregel": Pregel,
        "PregelNode": PregelNode,
        "ChannelWriteEntry": ChannelWriteEntry,
        "ChannelWriteTupleEntry": ChannelWriteTupleEntry,
        "Send": Send,
        "Topic": Topic,
        "ManagedValue": ManagedValue,
    }
    for label, base in bases.items():
        found = sorted(_spelled(c) for c in _closure(base) if _defined_by_langgraph(c))
        atoms.add(f"subclasses-langgraph-defines:{label}={'+'.join(found) or 'none'}")
    atoms.add("class-statements-naming-a-keyed-base=" + _class_statements())
    channels = [c for c in [BaseChannel, *_closure(BaseChannel)] if _defined_by_langgraph(c)]
    unslotted = sorted(_spelled(c) for c in channels if not _slotted(c))
    atoms.add("channel-classes-with-an-instance-dictionary=" + ("+".join(unslotted) or "none"))
    truth = ("__bool__", "__len__")
    for cls in (Pregel, _compiled_state_graph(), PregelNode, CachePolicy):
        atoms.add(f"truth-hooks-on-mro:{cls.__name__}={_hooks_on_mro(cls, truth)}")
    cache_fields = {field.name: field for field in dataclasses.fields(CachePolicy)}
    default = _default_cache_key()
    atoms.add(f"CachePolicy-slotted={_slotted(CachePolicy)}")
    atoms.add(
        f"CachePolicy-key_func-default-is-default_cache_key={cache_fields['key_func'].default is default}"
    )
    atoms.add(f"CachePolicy()-key_func-is-default_cache_key={CachePolicy().key_func is default}")
    atoms.add("functions-named-cache_key=" + "+".join(_cache_key_functions()))
    one = RetryPolicy()
    kept = _stored_retry_policy(one)
    atoms.add(
        "PregelNode-stores-one-RetryPolicy-as="
        + (
            "an-exact-tuple-holding-it"
            if type(kept) is tuple and kept[0] is one
            else type(kept).__name__
        )
    )
    listed = [one]
    atoms.add(
        "PregelNode-stores-a-RetryPolicy-list-as="
        + ("the-list-itself" if _stored_retry_policy(listed) is listed else "another-object")
    )
    for label in ("TracePolicy", "TimeoutPolicy"):
        policy = getattr(langgraph_types, label, None)
        if policy is None:
            atoms.add(f"{label}=absent")
            continue
        atoms.add(f"{label}=slotted:{_slotted(policy)};truth-hooks:{_hooks_on_mro(policy, truth)}")
    parameters = _parameters(PregelNode.__init__)
    for member in ("trace_policy", "timeout"):
        atoms.add(f"PregelNode-takes-{member}={member in parameters}")
    slots = namespace_member(Send, "__slots__") or ()
    atoms.add(f"Send-holds-a-timeout-slot={'timeout' in slots}")
    atoms.add("Send-hash-takes=" + _send_hash_fields())
    atoms.add("trace-policy-truth-test-expressions-found-in=" + _trace_policy_truth_test())
    atoms.add("string-mixin-enum-first-definers=" + _enum_first_definers())
    return frozenset(atoms)


def _stored_retry_policy(policy: Any) -> Any:
    node = PregelNode(channels=["a"], triggers=["a"], retry_policy=policy)
    held = instance_dictionary(node)
    assert held is not None
    return dict.get(held, "retry_policy")


def _compiled_state_graph() -> type:
    from langgraph.graph.state import CompiledStateGraph

    return CompiledStateGraph


def _default_cache_key() -> Any:
    from langgraph._internal._cache import default_cache_key

    return default_cache_key


def _cache_key_functions() -> list[str]:
    names: set[str] = set()
    for path in sorted(_package().rglob("*.py")):
        names.update(re.findall(r"def (\w*cache_key\w*)\(", path.read_text(encoding="utf-8")))
    return sorted(names)


def _send_hash_fields() -> str:
    text = _source("types.py")
    start = text.find("class Send")
    found = re.search(r"def __hash__\(self\)[^:]*:\s*return hash\(\(([^)]*)\)\)", text[start:])
    if start < 0 or found is None:
        return "unread"
    return "+".join(part.strip().removeprefix("self.") for part in found.group(1).split(","))


def _trace_policy_truth_test() -> str:
    """Which of the two expressions A1-D44's text scan found testing a node's trace policy for
    truth the installed source holds: ``if self.trace_policy else None`` in ``pregel/_read.py``
    (``PregelNode.node``, langgraph 1.2.11 to 1.2.14 by that scan) and ``trace_policy or
    TracePolicy()`` in ``_internal/_runnable.py`` (the ``RunnableSeq`` constructor, from 1.2.19).
    A test spelled otherwise reads as ``none``."""
    sites = []
    if "if self.trace_policy else None" in _source("pregel/_read.py"):
        sites.append("pregel/_read.py:PregelNode.node")
    if "trace_policy or TracePolicy()" in _source("_internal/_runnable.py"):
        sites.append("_internal/_runnable.py:RunnableSeq.__init__")
    return "+".join(sites) or "none"
