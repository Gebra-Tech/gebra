"""Reading a mounted child's binding and provenance: the tripwires (WA-07; EX-45; DEC-48 §3.2).

Three reads, made at every expanded level on the builder path and the compiled one: the child
object's ``config``, for a ``with_config`` binding, out of its instance dictionary; the child
object's ``node_error_handler_map``; and its builder's folded node defaults. The first runs nothing
of the author's (DEC-48 §4's fifth group). The other two are the top level's own functions, made
through attribute access and the containers' own methods (INTROSPECTION-SPEC §1's residual), so
they run of an author's object what they run of it at the top level — pinned here, exactly, one and
two levels down, beside what the same compiled graph extracted alone records (its sixth group, with
the further fixtures the card lists).

The recorder, the places and the recording objects are ``test_child_tripwires``'s, whose own groups
hold the rest of what is read of a mounted graph. Each test makes the barred read itself, as the
armed control. A floor, not a census (DEC-48 §3.9): whether INTROSPECTION-SPEC §1's residual
reaches a method of an *element* — a name's comparison or hash, a map entry's class — no record
says (PD-099), and nothing here rules it.
"""

from __future__ import annotations

import sys
import types
from collections import Counter
from collections.abc import Callable, Iterator, Mapping
from itertools import pairwise
from typing import Any

import pytest
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import RetryPolicy

from gebra import ExtractionError, extract
from gebra.extraction import (
    BindingOutcome,
    CompiledSurfaces,
    ExtractionDisclosureCode,
    ExtractionEnvelope,
    ExtractionErrorReason,
    ExtractionWarningCode,
)
from tests import substrate
from tests.extraction.test_child_expansion import Leg, _around, _body, _leg
from tests.extraction.test_child_tripwires import (
    EVERYWHERE,
    ComparedByMeta,
    HashesAs,
    Number,
    Observed,
    ObservedBuilder,
    ReadByMeta,
    Recording,
    RecordingDict,
    Text,
    Unreadable,
    _carrier,
    _claiming,
    _during,
    _extracted,
    _hooks,
    _ledgers,  # noqa: F401 - the autouse fixture, for this module too
    _placed,
    _reclass,
    _record,
    _refusing,
)

Ledger = list[tuple[str, str]]

#: The functions that make the two provenance reads, and the one that escapes a name they find.
HANDLERS = "gebra.extraction.compiled:_error_handlers"
DEFAULTS = "gebra.extraction.compiled:_folded_defaults"
ESCAPING = "gebra.ir.identity:escape_segment"


def _levels(envelope: ExtractionEnvelope) -> dict[str, CompiledSurfaces]:
    held = envelope.extracted_from.child_levels
    return {} if held is None else dict(held)


def _recorded(envelope: ExtractionEnvelope, place: str) -> CompiledSurfaces:
    """The provenance record of the level mounted at ``place``."""
    return _levels(envelope)[_carrier(place)[-1]]


def _handlers(envelope: ExtractionEnvelope, place: str) -> dict[str, str]:
    """That level's handler map, its full paths cut to the names the fixtures give."""
    at = f"{_carrier(place)[-1]}/"
    found = _recorded(envelope, place).error_handlers
    assert all(name.startswith(at) for pair in found.items() for name in pair)
    return {node[len(at) :]: handler[len(at) :] for node, handler in found.items()}


def _folded(envelope: ExtractionEnvelope, place: str) -> list[tuple[str, str]]:
    """That level's folded defaults, likewise."""
    at = f"{_carrier(place)[-1]}/"
    found = _recorded(envelope, place).folded_defaults
    assert all(entry.node.startswith(at) for entry in found)
    return [(entry.node[len(at) :], entry.member) for entry in found]


def _of_the_reads(seen: Ledger) -> Ledger:
    """The part of a ledger the two provenance reads, and the escaping they call, made."""
    return [entry for entry in seen if entry[1] in {HANDLERS, DEFAULTS, ESCAPING}]


# ── The binding (DEC-48 §4's fifth group) ────────────────────────────────────────────────


class Counted(Number):
    """A number whose conversions and arithmetic record too."""

    def __int__(self) -> int:
        _record("number.__int__")
        return int.__int__(self)

    def __index__(self) -> int:
        _record("number.__index__")
        return int.__index__(self)

    def __add__(self, other: int) -> int:
        _record("number.__add__")
        return int.__add__(self, other)


class Listed:
    """No ``dict``: an object whose class read and iteration record."""

    @property  # type: ignore[misc]
    def __class__(self) -> Any:
        _record("config.__class__")
        return dict

    def __iter__(self) -> Iterator[str]:
        _record("config.__iter__")
        return iter(("recursion_limit",))


#: A child's ``config``, the value its binding is read as or the construct its level is warned of,
#: the barred read and the hooks that read must record.
CONFIGS: dict[str, tuple[Callable[[], Any], int | str | None, Callable[[Any], Any], set[str]]] = {
    "a-dict-of-the-authors": (
        lambda: RecordingDict({"recursion_limit": Counted(7)}),
        7,
        lambda v: (
            v.get("recursion_limit"),
            dict.__getitem__(v, "recursion_limit") == 7,
            hash(dict.__getitem__(v, "recursion_limit")),
            int(dict.__getitem__(v, "recursion_limit")) + 0,
            dict.__getitem__(v, "recursion_limit") + 0,
            dict.__getitem__(v, "recursion_limit").__index__(),
        ),
        {
            "dict.get",
            "number.__eq__",
            "number.__hash__",
            "number.__int__",
            "number.__add__",
            "number.__index__",
        },
    ),
    "a-text-key": (
        lambda: {Text("recursion_limit"): 7},
        None,
        lambda v: (v.get("recursion_limit"), [hash(key) for key in v]),
        {"text.__eq__", "text.__hash__"},
    ),
    "a-key-hashing-as-it": (
        lambda: {HashesAs("recursion_limit"): 9, "recursion_limit": 7},
        7,
        lambda v: v.get("recursion_limit"),
        {"key[recursion_limit].__eq__"},
    ),
    "no-dict": (
        Listed,
        "recursion-limit-binding-unreadable",
        lambda v: (isinstance(v, dict), list(v)),
        {"config.__class__", "config.__iter__"},
    ),
    "an-object-that-records": (
        Recording,
        "recursion-limit-binding-unreadable",
        lambda v: (v == 1, bool(v), hash(v), f"{v}"),
        {"__eq__", "__bool__", "__hash__", "__format__"},
    ),
    "bound-to-a-text": (
        lambda: {"recursion_limit": Text("7")},
        "recursion-limit-binding-unusable",
        lambda v: (v["recursion_limit"] == "7", f"{v['recursion_limit']}"),
        {"text.__eq__", "text.__format__"},
    ),
    "bound-to-what-claims-an-int": (
        lambda: {"recursion_limit": _claiming(int)},
        "recursion-limit-binding-unusable",
        lambda v: isinstance(v["recursion_limit"], int),
        {"__class__"},
    ),
    "bound-to-what-its-metaclass-reads": (
        lambda: {"recursion_limit": ReadByMeta()},
        "recursion-limit-binding-unusable",
        lambda v: type(v["recursion_limit"]).__module__,
        {"type.__module__"},
    ),
    "bound-to-what-its-metaclass-compares": (
        lambda: {"recursion_limit": ComparedByMeta()},
        "recursion-limit-binding-unusable",
        lambda v: type(v["recursion_limit"]) == int,
        {"type.__eq__"},
    ),
}


@pytest.mark.parametrize("name", sorted(CONFIGS))
@EVERYWHERE
def test_reading_a_childs_binding_runs_nothing_of_it(name: str, place: str) -> None:
    """DEC-48 §4's fifth group: the ``config`` read is the one instance-dictionary lookup DEC-36
    rules, so no method of the mapping, of a key or of the value bound runs — and what it found is
    written, so the silence is over a read that was made, but for the ``str``-subclass key, whose
    read finds no binding."""
    make, read, barred, hooks = CONFIGS[name]
    value = make()
    child = _leg().compile()

    envelope, seen = _extracted(
        _placed(child, place), lambda: vars(child).__setitem__("config", value)
    )

    assert seen == []
    record = _recorded(envelope, place).recursion_limit_binding
    warned = envelope.warnings_of(ExtractionWarningCode.UNSUPPORTED_CONSTRUCT)
    if isinstance(read, str):
        assert record is None
        assert [(w.detail["construct"], w.detail["level"]) for w in warned] == [
            (read, _carrier(place)[-1])
        ]
    else:
        assert warned == ()
        assert (None if record is None else record.value) == read
        assert record is None or type(record.value) is int
    assert hooks <= _hooks(lambda: barred(value))


class Configured(CompiledStateGraph[Any, Any, Any, Any]):
    """A compiled graph whose ``config`` is a property that fails, over what its dictionary holds."""

    @property
    def config(self) -> Any:  # type: ignore[override]
        _record("config")
        raise RuntimeError("the author's own failure")


@pytest.mark.parametrize("planted", [False, True], ids=["stock-keys", "with-a-key-hashing-as-it"])
@EVERYWHERE
def test_a_property_named_config_is_not_run(planted: bool, place: str) -> None:
    """The read is of the dictionary and not of the name: the property neither answers nor fails,
    and a key that only hashes as ``config`` is asked nothing."""
    child = _leg().compile().with_config(recursion_limit=7)

    def arm() -> None:
        _reclass(child, Configured)()
        if planted:
            held: dict[Any, Any] = {HashesAs("config"): None, **vars(child)}
            child.__dict__ = held

    envelope, seen = _extracted(_placed(child, place), arm)

    assert seen == []
    record = _recorded(envelope, place).recursion_limit_binding
    assert record is not None
    assert (record.value, record.outcome) == (7, BindingOutcome.DISCLOSED)
    assert _hooks(lambda: child.config) == {"config"}
    if planted:
        assert _hooks(lambda: child.__dict__.get("config")) == {"key[config].__eq__"}


# ── The handler map (the sixth group; the placed fixtures) ───────────────────────────────


class Mapped(Mapping[Any, Any]):
    """A mapping of the author's own, with no ``items`` of its own."""

    def __init__(self, held: dict[Any, Any]) -> None:
        self._held = held

    def __getitem__(self, key: Any) -> Any:
        _record("mapping.__getitem__")
        return self._held[key]

    def __iter__(self) -> Iterator[Any]:
        _record("mapping.__iter__")
        return iter(self._held)

    def __len__(self) -> int:
        _record("mapping.__len__")
        return len(self._held)


class Pair:
    """Two values in no tuple."""

    def __iter__(self) -> Iterator[str]:
        _record("pair.__iter__")
        return iter(("search", "write"))


class View:
    """What :class:`Itemized` answers for its items: an iterator of the author's own."""

    def __init__(self) -> None:
        self._left = [Pair()]

    def __iter__(self) -> View:
        _record("view.__iter__")
        return self

    def __next__(self) -> Pair:
        _record("view.__next__")
        if not self._left:
            raise StopIteration
        return self._left.pop()


class Itemized(dict[Any, Any]):
    """A dictionary whose ``items`` answers objects of the author's own."""

    def items(self) -> Any:
        _record("dict.items")
        return View()


class NoMapping:
    """No mapping: an object whose class read answers what it is told to, with ``items``."""

    def __init__(self, claimed: type) -> None:
        self._claimed = claimed

    @property  # type: ignore[misc]
    def __class__(self) -> Any:
        _record("mapping.__class__")
        return self._claimed

    def items(self) -> Any:
        _record("mapping.items")
        return [("search", "write")]


class Entry:
    """A map entry that is no string: its class read answers what it is told to."""

    def __init__(self, claimed: type, truth: bool = True) -> None:
        self._claimed, self._truth = claimed, truth

    @property  # type: ignore[misc]
    def __class__(self) -> Any:
        _record("entry.__class__")
        return self._claimed

    def __bool__(self) -> bool:
        _record("entry.__bool__")
        return self._truth


class Rewritten(Text):
    """A string whose ``replace`` answers one of its own class."""

    __slots__ = ()

    def replace(self, *args: Any, **kwargs: Any) -> Any:
        _record("text.replace")
        return Rewritten(str.replace(self, *args, **kwargs))


FOUND = {"search": "write"}

#: A child's ``node_error_handler_map``, what reading it runs, the handlers read of it, the barred
#: read and the hooks that read must record.
HANDLER_MAPS: dict[
    str, tuple[Callable[[], Any], Ledger, dict[str, str], Callable[[Any], Any], set[str]]
] = {
    "a-dict-of-the-authors": (
        lambda: RecordingDict(FOUND),
        [("dict.items", HANDLERS)],
        FOUND,
        lambda v: v.get("search"),
        {"dict.get"},
    ),
    "a-mapping-with-no-items": (
        lambda: Mapped(FOUND),
        [("mapping.__iter__", HANDLERS), ("mapping.__getitem__", HANDLERS)],
        FOUND,
        len,
        {"mapping.__len__"},
    ),
    "items-of-the-authors": (
        Itemized,
        [
            ("dict.items", HANDLERS),
            ("view.__iter__", HANDLERS),
            ("view.__next__", HANDLERS),
            ("pair.__iter__", HANDLERS),
            ("view.__next__", HANDLERS),
        ],
        FOUND,
        lambda v: list(next(v.items())),
        {"dict.items", "view.__next__", "pair.__iter__"},
    ),
    "no-mapping-that-claims-dict": (
        lambda: NoMapping(dict),
        [("mapping.__class__", HANDLERS), ("mapping.items", HANDLERS)],
        FOUND,
        lambda v: (isinstance(v, dict), v.items()),
        {"mapping.__class__", "mapping.items"},
    ),
    "no-mapping": (
        lambda: NoMapping(NoMapping),
        [("mapping.__class__", HANDLERS)],
        {},
        lambda v: v.items(),
        {"mapping.items"},
    ),
    "text-entries": (
        lambda: {Text("search"): Text("write")},
        [],
        FOUND,
        lambda v: [(bool(t), len(t), t.replace("a", "a"), hash(t)) for t in (*v, *v.values())],
        {"text.__bool__", "text.__len__", "text.replace", "text.__hash__"},
    ),
    "a-replace-answering-a-text": (
        lambda: {Rewritten("search"): Rewritten("write")},
        [],
        FOUND,
        lambda v: [len(t.replace("%", "%25").replace("/", "%2F")) for t in v],
        {"text.replace", "text.__len__"},
    ),
    "a-text-with-no-id": (
        lambda: {Text(""): "write", "search": Text("")},
        [],
        {},
        lambda v: [bool(t) for t in v if t != "search"],
        {"text.__bool__", "text.__ne__"},
    ),
    "a-key-that-is-no-string": (
        lambda: {Entry(Entry): "write"},
        [("entry.__class__", HANDLERS)],
        {},
        lambda v: [bool(key) for key in v],
        {"entry.__bool__"},
    ),
    "a-value-that-is-no-string": (
        lambda: {"search": Entry(Entry)},
        [("entry.__class__", HANDLERS)],
        {},
        lambda v: bool(v["search"]),
        {"entry.__bool__"},
    ),
    "a-false-key-that-claims-str": (
        lambda: {Entry(str, truth=False): "write"},
        [("entry.__class__", HANDLERS), ("entry.__bool__", ESCAPING)],
        {},
        lambda v: [isinstance(key, str) for key in v],
        {"entry.__class__"},
    ),
    "a-false-value-that-claims-str": (
        lambda: {"search": Entry(str, truth=False)},
        [("entry.__class__", HANDLERS), ("entry.__bool__", ESCAPING)],
        {},
        lambda v: isinstance(v["search"], str),
        {"entry.__class__"},
    ),
}


@pytest.mark.parametrize("name", sorted(HANDLER_MAPS))
@EVERYWHERE
def test_reading_a_childs_handler_map_runs_what_it_runs_at_the_top(name: str, place: str) -> None:
    """DEC-48 §4's sixth group, the map and its entries: pinned in order, and the same as the same
    compiled graph extracted alone. A ``str``-subclass entry runs nothing since EX-30 — its ids are
    escaped from its built-in reading, under the carrier's path here."""
    make, ran, found, barred, hooks = HANDLER_MAPS[name]
    child: Any = _leg().compile()

    envelope, seen = _extracted(
        _placed(child, place), lambda: setattr(child, "node_error_handler_map", make())
    )
    _, alone = _extracted(child, lambda: setattr(child, "node_error_handler_map", make()))

    assert seen == alone == ran
    assert _handlers(envelope, place) == found
    assert hooks <= _hooks(lambda: barred(make()))


class ByProperty(CompiledStateGraph[Any, Any, Any, Any]):
    """A compiled graph whose handler map is a property."""

    @property
    def node_error_handler_map(self) -> Any:  # type: ignore[override, unused-ignore]
        _record("node_error_handler_map")
        return FOUND


class ByGetattr(CompiledStateGraph[Any, Any, Any, Any]):
    """A compiled graph that answers for any member it lacks."""

    def __getattr__(self, name: str) -> Any:
        _record(f"__getattr__[{name}]")
        if name == "node_error_handler_map":
            return FOUND
        raise AttributeError(name)


@EVERYWHERE
def test_a_handler_map_property_of_a_childs_class_runs_once(place: str) -> None:
    child: Any = _leg().compile()

    envelope, seen = _extracted(_placed(child, place), _reclass(child, ByProperty))

    assert seen == [("node_error_handler_map", HANDLERS)]
    assert _handlers(envelope, place) == FOUND
    assert _hooks(lambda: child.node_error_handler_map) == {"node_error_handler_map"}


@pytest.mark.parametrize("absent", [False, True], ids=["as-compiled", "with-it-absent"])
@EVERYWHERE
def test_a_getattr_of_a_childs_class_answers_where_the_member_is_absent(
    absent: bool, place: str
) -> None:
    """The lookup reaches ``__getattr__`` where the object holds no such member — every compiled
    graph of langgraph 1.0 and 1.1 — and not where it does. Counted over the names the same child
    is asked for left unexpanded."""
    asked = ("__getattr__[node_error_handler_map]", HANDLERS)
    child, opaque = _leg().compile(), _leg().compile()

    def arm(held: Any) -> Callable[[], None]:
        def plant() -> None:
            if absent:
                vars(held).pop("node_error_handler_map", None)
            held.__class__ = ByGetattr

        return plant

    envelope, seen = _extracted(_placed(child, place), arm(child))
    del vars(opaque)["builder"]
    _, baseline = _extracted(_placed(opaque, place), arm(opaque))

    reached = absent or not substrate.HAS_NODE_ERROR_HANDLER
    assert Counter(seen) - Counter(baseline) == Counter([asked] if reached else [])
    assert _handlers(envelope, place) == (FOUND if reached else {})
    assert _hooks(lambda: getattr(child, "no_such_member", None)) == {"__getattr__[no_such_member]"}


@EVERYWHERE
def test_a_handler_map_of_a_class_not_met_before_reaches_the_hooks_abc_runs(place: str) -> None:
    """INTROSPECTION-SPEC §1's residual, at a child: the ``isinstance`` against ``Mapping`` misses,
    so ``abc`` asks each of its subclasses, an author's among them, for a class it has not cached —
    once, the second check of the class being answered from that cache."""
    on = [True]

    class Hooked(Mapping[Any, Any]):
        @classmethod
        def __subclasshook__(cls, other: type) -> Any:
            if on:
                _record("__subclasshook__")
            return NotImplemented

        def __getitem__(self, key: Any) -> Any:
            raise KeyError(key)

        def __iter__(self) -> Iterator[Any]:
            return iter(())

        def __len__(self) -> int:
            return 0

    class Fresh:
        pass

    class Control:
        pass

    child: Any = _leg().compile()
    workflow = _placed(child, place)
    try:
        envelope, seen = _extracted(
            workflow, lambda: setattr(child, "node_error_handler_map", Fresh())
        )
        _, again = _extracted(workflow)
        control = _hooks(lambda: isinstance(Control(), Mapping))
    finally:
        on.clear()

    assert seen == [("__subclasshook__", HANDLERS)]
    assert again == []
    assert _handlers(envelope, place) == {}
    assert control == {"__subclasshook__"}
    assert issubclass(Hooked, Mapping)


# ── The folded defaults (the sixth group; the placed fixtures) ───────────────────────────

#: A retry policy a node declares and the planted defaults hold: the one object, so the node reads
#: as inheriting it — on every line, langgraph 1.0 and 1.1 having no node defaults of their own.
POLICY = RetryPolicy(max_attempts=2)


def _defaults(**held: Any) -> Any:
    return types.SimpleNamespace(
        **{"retry_policy": POLICY, "cache_policy": None, "timeout": None, **held}
    )


def _declaring(*names: str) -> StateGraph[Any]:
    """A graph over ``names``, in a chain, whose first node declares :data:`POLICY`."""
    graph: StateGraph[Any] = StateGraph(Leg)
    for position, name in enumerate(names):
        graph.add_node(name, _body(str.__str__(name)), retry_policy=None if position else POLICY)
    graph.add_edge(START, names[0])
    for source, target in pairwise(names):
        graph.add_edge(source, target)
    graph.add_edge(names[-1], END)
    return graph


class Colliding(Text):
    """A name that hashes as every other of its class, and answers a comparison from its right."""

    __slots__ = ()

    def __hash__(self) -> int:
        _record("text.__hash__")
        return 7

    def __gt__(self, other: str) -> bool:
        _record("text.__gt__")
        return str.__gt__(self, other)


class Watched:
    """Node defaults whose every member read records."""

    def __getattribute__(self, name: str) -> Any:
        _record(f"defaults.{name}")
        return POLICY if name == "retry_policy" else None


class Nodes:
    """Nodes held in no mapping, whose class read answers what it is told to."""

    def __init__(self, held: dict[str, Any], claimed: type) -> None:
        self._held, self._claimed = held, claimed

    @property  # type: ignore[misc]
    def __class__(self) -> Any:
        _record("nodes.__class__")
        return self._claimed

    def items(self) -> Any:
        _record("nodes.items")
        return self._held.items()

    def __iter__(self) -> Iterator[str]:
        _record("nodes.__iter__")
        return iter(self._held)

    def __len__(self) -> int:
        _record("nodes.__len__")
        return len(self._held)

    def __getitem__(self, name: str) -> Any:
        _record("nodes.__getitem__")
        return self._held[name]


class Spec:
    """A node's spec, whose every member read records."""

    def __init__(self, spec: Any) -> None:
        object.__setattr__(self, "_spec", spec)

    def __getattribute__(self, name: str) -> Any:
        _record(f"spec.{name}")
        return getattr(object.__getattribute__(self, "_spec"), name)


class DefaultsByProperty(StateGraph[Any]):
    """A builder whose node defaults are a property."""

    @property
    def _node_defaults(self) -> Any:  # type: ignore[override, unused-ignore]
        _record("_node_defaults")
        return _defaults()


class NodesByProperty(StateGraph[Any]):
    """A builder whose nodes are a property."""

    @property
    def nodes(self) -> Any:  # type: ignore[override]
        _record("nodes")
        return vars(self)["nodes"]


def _held(
    name: str, make: Callable[[StateGraph[Any]], Any], *, defaults: bool = True
) -> Callable[[StateGraph[Any]], None]:
    """A planting: the builder's member ``name`` replaced, beside planted defaults or none."""

    def plant(graph: StateGraph[Any]) -> None:
        vars(graph)["_node_defaults"] = _defaults() if defaults else None
        vars(graph)[name] = make(graph)

    return plant


def _classed(cls: type) -> Callable[[StateGraph[Any]], None]:
    def plant(graph: StateGraph[Any]) -> None:
        vars(graph)["_node_defaults"] = _defaults()
        graph.__class__ = cls

    return plant


def _specced(graph: StateGraph[Any]) -> None:
    vars(graph)["_node_defaults"] = _defaults()
    graph.nodes["search"] = Spec(graph.nodes["search"])  # type: ignore[assignment]


def _nodes_of(claimed: type) -> Callable[[StateGraph[Any]], None]:
    return _held("nodes", lambda graph: Nodes(dict(graph.nodes), claimed))


PLAIN = ("search", "write")
INHERITED = [("search", "retry_policy")]
READ_NODES = "gebra.extraction.builder:_read_nodes"

#: What is planted on a child's builder, the names of its nodes, every call the reading of that
#: builder then records (by function, counted), the defaults read as folded, the barred read and
#: the hooks that read must record.
BUILDERS: dict[
    str,
    tuple[
        Callable[[StateGraph[Any]], None],
        tuple[str, ...],
        dict[tuple[str, str], int],
        list[tuple[str, str]],
        Callable[[StateGraph[Any]], Any],
        set[str],
    ],
] = {
    "defaults-in-a-property": (
        _classed(DefaultsByProperty),
        PLAIN,
        {("_node_defaults", DEFAULTS): 1},
        INHERITED,
        lambda graph: getattr(graph, "_node_defaults"),  # noqa: B009 - the barred read
        {"_node_defaults"},
    ),
    "nodes-in-a-property": (
        _classed(NodesByProperty),
        PLAIN,
        {("nodes", READ_NODES): 1, ("nodes", DEFAULTS): 1},
        INHERITED,
        lambda graph: graph.nodes,
        {"nodes"},
    ),
    "defaults-of-the-authors": (
        _held("_node_defaults", lambda _graph: Watched()),
        PLAIN,
        {
            ("defaults.retry_policy", DEFAULTS): 1,
            ("defaults.cache_policy", DEFAULTS): 1,
            ("defaults.timeout", DEFAULTS): 1,
        },
        INHERITED,
        lambda graph: vars(graph)["_node_defaults"].error_handler,
        {"defaults.error_handler"},
    ),
    "nodes-in-a-dict-of-the-authors": (
        _held("nodes", lambda graph: RecordingDict(graph.nodes)),
        PLAIN,
        {
            ("dict.items", READ_NODES): 1,
            ("dict.__iter__", DEFAULTS): 1,
            ("dict.__len__", DEFAULTS): 1,
            ("dict.__getitem__", DEFAULTS): 2,
        },
        INHERITED,
        lambda graph: graph.nodes.get("search"),
        {"dict.get"},
    ),
    "nodes-in-no-mapping-that-claims-dict": (
        _nodes_of(dict),
        PLAIN,
        {
            ("nodes.items", READ_NODES): 1,
            ("nodes.__class__", DEFAULTS): 1,
            ("nodes.__iter__", DEFAULTS): 1,
            ("nodes.__len__", DEFAULTS): 1,
            ("nodes.__getitem__", DEFAULTS): 2,
        },
        INHERITED,
        lambda graph: isinstance(graph.nodes, Mapping),
        {"nodes.__class__"},
    ),
    "nodes-in-no-mapping": (
        _nodes_of(Nodes),
        PLAIN,
        {("nodes.items", READ_NODES): 1, ("nodes.__class__", DEFAULTS): 1},
        [],
        lambda graph: (iter(graph.nodes), len(graph.nodes)),
        {"nodes.__iter__", "nodes.__len__"},
    ),
    "nodes-in-no-mapping-beside-no-defaults": (
        _held("nodes", lambda graph: Nodes(dict(graph.nodes), Nodes), defaults=False),
        PLAIN,
        {("nodes.items", READ_NODES): 1},
        [],
        lambda graph: isinstance(graph.nodes, Mapping),
        {"nodes.__class__"},
    ),
    "a-default-of-the-authors": (
        _held("_node_defaults", lambda _graph: _defaults(retry_policy=Recording())),
        PLAIN,
        {},
        [],
        lambda graph: (bool(vars(graph)["_node_defaults"].retry_policy), hash(POLICY)),
        {"__bool__"},
    ),
    "a-spec-of-the-authors": (
        _specced,
        PLAIN,
        {
            ("spec.ends", "gebra.extraction.builder:_read_declared_destinations"): 1,
            ("spec.retry_policy", "gebra.extraction.builder:_read_node_specs"): 1,
            ("spec.runnable", "gebra.extraction.builder:_read_contracts"): 1,
            ("spec.runnable", "gebra.extraction.builder:_read_digests"): 1,
            ("spec.runnable", "gebra.extraction.children:expand_mounts"): 1,
            ("spec.retry_policy", DEFAULTS): 1,
        },
        INHERITED,
        lambda graph: graph.nodes["search"].cache_policy,
        {"spec.cache_policy"},
    ),
    "text-names": (
        _held("_node_defaults", lambda _graph: _defaults()),
        (Text("search"), Text("write")),
        {("text.__lt__", DEFAULTS): 1, ("text.__hash__", DEFAULTS): 2},
        INHERITED,
        lambda graph: [(len(name), name.replace("a", "a")) for name in graph.nodes],
        {"text.__len__", "text.replace"},
    ),
    "text-names-that-answer-replace-with-one": (
        _held("_node_defaults", lambda _graph: _defaults()),
        (Rewritten("search"), Rewritten("write")),
        {("text.__lt__", DEFAULTS): 1, ("text.__hash__", DEFAULTS): 2},
        INHERITED,
        lambda graph: [name.replace("a", "a") for name in graph.nodes],
        {"text.replace"},
    ),
}


@pytest.mark.parametrize("name", sorted(BUILDERS))
@EVERYWHERE
def test_reading_a_childs_folded_defaults_runs_what_it_runs_at_the_top(
    name: str, place: str
) -> None:
    """DEC-48 §4's sixth group, the builder: its ``_node_defaults`` and ``nodes``, what they hold
    and the names — pinned by the function that makes each call, and the same as the same compiled
    graph extracted alone."""
    plant, names, ran, found, barred, hooks = BUILDERS[name]
    graph = _declaring(*names)
    child = graph.compile()

    envelope, seen = _extracted(_placed(child, place), lambda: plant(graph))
    _, alone = _extracted(child)

    assert Counter(seen) == Counter(ran)
    assert Counter(seen) - Counter(alone) == Counter()
    assert _folded(envelope, place) == found
    assert hooks <= _hooks(lambda: barred(graph))


@EVERYWHERE
def test_a_name_that_collides_and_compares_from_its_right_runs_both(place: str) -> None:
    """The placed fixture: a ``str``-subclass name added ahead of an exact one, with ``__gt__``,
    ``__eq__`` and a colliding ``__hash__``. The sort asks the reflected comparison, and the lookup
    of one colliding name compares it with the other — by the folded-defaults read alone, the
    builder reading taking each name's built-in reading first (EX-30). Not by count: how many
    comparisons a sort makes of three names is the interpreter's."""
    graph = _declaring(Colliding("n1"), "m", Colliding("n2"))
    child = graph.compile()
    names = list(graph.nodes)

    envelope, seen = _extracted(
        _placed(child, place),
        lambda: vars(graph).__setitem__("_node_defaults", _defaults()),
    )
    _, alone = _extracted(child)

    ran = {"text.__lt__", "text.__gt__", "text.__hash__", "text.__eq__"}
    assert set(seen) == set(alone) == {(hook, DEFAULTS) for hook in ran}
    assert _folded(envelope, place) == [("n1", "retry_policy")]
    assert _hooks(lambda: (names[0].replace("n", "n"), len(names[0]))) == {
        "text.replace",
        "text.__len__",
    }


@pytest.mark.parametrize("absent", [False, True], ids=["ahead-of-it", "with-it-absent"])
@EVERYWHERE
def test_a_key_hashing_as_a_builders_node_defaults_is_compared_by_that_read(
    absent: bool, place: str
) -> None:
    """The placed fixture, on the builder: a key that is no string and hashes as the member's
    name, met first by the lookup whether the member is there or not."""
    graph = _declaring(*PLAIN)
    child = graph.compile()

    def arm() -> None:
        kept = [(name, value) for name, value in vars(graph).items() if name != "_node_defaults"]
        stood = [] if absent else [("_node_defaults", _defaults())]
        held: dict[Any, Any] = {HashesAs("_node_defaults"): None, **dict([*stood, *kept])}
        graph.__dict__ = held

    envelope, seen = _extracted(_placed(child, place), arm)

    assert set(seen) == {("key[_node_defaults].__eq__", DEFAULTS)}
    assert _folded(envelope, place) == ([] if absent else INHERITED)
    assert _hooks(lambda: getattr(graph, "_node_defaults", None)) == {"key[_node_defaults].__eq__"}


class AskedBuilder(StateGraph[Any]):
    """A builder that answers for any member it lacks."""

    def __getattr__(self, name: str) -> Any:
        _record(f"__getattr__[{name}]")
        raise AttributeError(name)


@pytest.mark.parametrize("absent", [False, True], ids=["as-built", "with-it-absent"])
@EVERYWHERE
def test_a_getattr_of_a_childs_builder_is_asked_where_the_member_is_absent(
    absent: bool, place: str
) -> None:
    graph = _leg()
    child = graph.compile()

    def arm() -> None:
        if absent:
            vars(graph).pop("_node_defaults", None)
        graph.__class__ = AskedBuilder

    envelope, seen = _extracted(_placed(child, place), arm)

    reached = absent or not substrate.HAS_NODE_DEFAULTS
    assert seen == ([("__getattr__[_node_defaults]", DEFAULTS)] if reached else [])
    assert _folded(envelope, place) == []
    assert _hooks(lambda: getattr(graph, "no_such_member", None)) == {"__getattr__[no_such_member]"}


def _tagged(base: type, tag: str) -> type:
    """``base``, its every attribute read recorded under ``tag``."""

    def read(self: Any, name: str) -> Any:
        _record(f"{tag}.{name}")
        return object.__getattribute__(self, name)

    return type(f"Tagged{base.__name__}", (base,), {"__getattribute__": read})


@pytest.mark.parametrize("path", ["builder", "compiled"])
def test_a_levels_provenance_is_read_after_its_interior(path: str) -> None:
    """DEC-48 §3.2's "after the level's ``checkpointer`` test (§3.1) and its interior have been
    read": the level two down — the one above's interior — is read whole before the level above's
    handler map and node defaults are, and those come after that level's own §3 reading."""
    inner = _leg().compile()
    middle = _around(inner, "leg", Leg)
    outer = middle.compile()
    parent = _around(outer)

    def arm() -> None:
        inner.__class__ = _tagged(CompiledStateGraph, "inner")
        outer.__class__ = _tagged(CompiledStateGraph, "outer")
        middle.__class__ = _tagged(StateGraph, "outer-builder")

    _, seen = _extracted(parent if path == "builder" else parent.compile(), arm)

    hooks = [hook for hook, _ in seen]
    last_of_the_interior = max(at for at, hook in enumerate(hooks) if hook.startswith("inner."))
    assert hooks.index("outer.checkpointer") < hooks.index("outer-builder.nodes")
    for read in ("outer.node_error_handler_map", "outer-builder._node_defaults"):
        assert hooks.count(read) == 1
        assert hooks.index(read) > last_of_the_interior
    assert hooks.index("outer-builder._node_defaults") > hooks.index("outer-builder.branches")
    assert "inner.node_error_handler_map" in hooks


# ── A mount left unexpanded is asked for neither (DEC-48 §3.2, §4) ───────────────────────

#: The reads this module is about, as the mounted object's and its builder's recorders name them.
PROVENANCE = {("node_error_handler_map", HANDLERS), ("_node_defaults", DEFAULTS)}


def _unread() -> Any:
    """A child whose ``checkpointer`` gives no value, its class to be set once it is mounted."""
    return _leg().compile()


class UnreadableObserved(Unreadable):
    """A compiled graph with no ``checkpointer`` to give, whose every attribute read records."""

    def __getattribute__(self, name: str) -> Any:
        _record(name)
        return object.__getattribute__(self, name)


#: Each reason a mount is left unexpanded for that the mount's own object decides: the child, and
#: what it is made once the graphs around it are compiled.
LEFT: dict[str, tuple[Callable[[], Any], type, bool]] = {
    "checkpointer-unreadable": (_unread, UnreadableObserved, False),
    "child-refused": (_refusing, Observed, False),
    "no-builder": (_unread, Observed, True),
}


@pytest.mark.parametrize("reason", sorted(LEFT))
@EVERYWHERE
def test_a_mount_left_unexpanded_is_asked_for_neither(reason: str, place: str) -> None:
    """Neither the object's handler map nor its builder's node defaults is read, no binding is
    recorded or disclosed, and the level has no record — while the same graph expanded is asked
    for both, once each, by recorders that are the same classes'."""
    make, cls, opaque = LEFT[reason]
    child, control = make(), _leg().compile()
    graph, expanded = vars(child)["builder"], vars(control)["builder"]

    def arm(held: Any, builder: Any, kind: type) -> Callable[[], None]:
        def plant() -> None:
            vars(held)["config"] = {"recursion_limit": 7}
            builder.__class__ = ObservedBuilder
            held.__class__ = kind

        return plant

    workflow = _placed(child, place)
    if opaque:
        del vars(child)["builder"]
    envelope, seen = _extracted(workflow, arm(child, graph, cls))
    shown, both = _extracted(_placed(control, place), arm(control, expanded, Observed))

    (record,) = envelope.disclosures_of(ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE)
    assert (record.node, record.detail["reason"]) == (_carrier(place)[-1], reason)
    assert PROVENANCE.isdisjoint(seen)
    assert {"node_error_handler_map", "_node_defaults"}.isdisjoint(hook for hook, _ in seen)
    assert _of_the_reads(seen) == []
    assert _carrier(place)[-1] not in _levels(envelope)
    assert envelope.disclosures == (record,)
    assert Counter(both)[("node_error_handler_map", HANDLERS)] == 1
    assert Counter(both)[("_node_defaults", DEFAULTS)] == 1
    assert _carrier(place)[-1] in _levels(shown)
    assert _hooks(lambda: getattr(graph, "_node_defaults", None)) == {"_node_defaults"}


@EVERYWHERE
def test_a_mount_that_re_enters_a_level_is_asked_for_neither(place: str) -> None:
    """The fourth reason: the level its builder is read at has its own reads made, once; the mount
    inside it that would enter that builder again has none."""
    graph = _leg()
    again = graph.compile().with_config(recursion_limit=7)
    graph.add_node("again", again)
    graph.add_edge("write", "again")
    child = graph.compile()

    def arm() -> None:
        again.__class__ = Observed
        graph.__class__ = ObservedBuilder

    envelope, seen = _extracted(_placed(child, place), arm)

    at = _carrier(place)[-1]
    (record,) = envelope.disclosures
    assert (record.node, record.detail["reason"]) == (f"{at}/again", "re-entered")
    assert [entry for entry in seen if entry in PROVENANCE] == [("_node_defaults", DEFAULTS)]
    assert at in _levels(envelope) and f"{at}/again" not in _levels(envelope)
    assert _hooks(lambda: getattr(again, "node_error_handler_map")) == {  # noqa: B009
        "node_error_handler_map"
    }


# ── What these reads raise ───────────────────────────────────────────────────────────────


class Boom(Exception):
    """The author's own failure."""


#: Each planted failure, as it is raised — what shows that a failure a read passes was reached.
REACHED: list[BaseException] = []


def _raise(error: BaseException) -> Any:
    REACHED.append(error)
    raise error


def _property(base: type, member: str, error: BaseException) -> type:
    return type("Failing", (base,), {member: property(lambda self: _raise(error))})


def _there_alone(base: type, member: str, error: BaseException) -> type:
    """``base`` whose ``member`` fails for the folded-defaults read and answers any other."""

    def read(self: Any) -> Any:
        reader = sys._getframe(1).f_code.co_name
        return _raise(error) if reader == "_folded_defaults" else vars(self)[member]

    return type("Failing", (base,), {member: property(read)})


def _class_of(error: BaseException, **members: Any) -> Any:
    """An object whose class read fails."""
    return type("Classless", (), {"__class__": property(lambda self: _raise(error)), **members})()


def _dict(error: BaseException, method: str, held: Any = ()) -> Any:
    """A dictionary whose ``method`` fails."""
    return type("Failing", (dict,), {method: lambda self, *args: _raise(error)})(held)


class Unordered(str):
    """A name that fails to be compared, while armed."""

    __slots__ = ()
    raised: list[BaseException] = []  # noqa: RUF012

    def __lt__(self, other: str) -> bool:
        if self.raised:
            _raise(self.raised[0])
        return str.__lt__(self, other)

    def __hash__(self) -> int:
        return str.__hash__(self)


def _mapped(make: Callable[[BaseException], Any]) -> Callable[[Any, BaseException], None]:
    """A planting on the child: the handler map ``make`` gives for the error."""
    return lambda child, error: setattr(child, "node_error_handler_map", make(error))


def _built(
    make: Callable[[StateGraph[Any], BaseException], Any], member: str = "nodes"
) -> Callable[[Any, BaseException], None]:
    """A planting on the child's builder: its ``member``, beside planted defaults."""

    def plant(child: Any, error: BaseException) -> None:
        graph = vars(child)["builder"]
        vars(graph)["_node_defaults"] = _defaults()
        vars(graph)[member] = make(graph, error)

    return plant


def _reclassed(member: str, *, of_the_builder: bool, there_alone: bool = False) -> Any:
    def plant(child: Any, error: BaseException) -> None:
        held = vars(child)["builder"] if of_the_builder else child
        base = StateGraph if of_the_builder else CompiledStateGraph
        held.__class__ = (_there_alone if there_alone else _property)(base, member, error)

    return plant


def _names_fail(child: Any, error: BaseException) -> None:
    vars(vars(child)["builder"])["_node_defaults"] = _defaults()
    Unordered.raised[:] = [error]


def _member_fails(graph: StateGraph[Any], error: BaseException) -> Any:
    """Node defaults one of whose members fails to be read."""
    del graph
    return type("Failing", (), {"retry_policy": property(lambda self: _raise(error))})()


def _spec_fails(graph: StateGraph[Any], error: BaseException) -> Any:
    """Nodes whose first spec fails to be read for a member the §3 reading does not read."""
    vars(graph)["_node_defaults"] = _defaults(retry_policy=None, cache_policy=object())
    spec = graph.nodes["search"]
    held = type(
        "Failing",
        (),
        {
            **{name: getattr(spec, name) for name in ("runnable", "ends", "retry_policy")},
            "cache_policy": property(lambda self: _raise(error)),
        },
    )()
    return {**graph.nodes, "search": held}


ANY = (Boom("the author's"), RuntimeError("the author's"), AttributeError("the author's"))
BUT_ABSENCE = ANY[:2]


def _an_abstract_class_test_lets_absence_out() -> bool:
    """Whether this interpreter's ``isinstance`` against an abstract class lets out an
    ``AttributeError`` that the object's own ``__class__`` read raises.

    The two reads test their holder by ``isinstance(…, Mapping)``, and what that test does with
    such an error is the interpreter's: CPython 3.10.20, 3.11.15, 3.12.13, 3.13.3, 3.13.15 and
    3.14.6 let it out (measured 2026-12-11); on 3.13.18 the extraction did not raise it (CI's run
    on pull request 40; CPython's gh-153772, by its description). Where the interpreter lets it
    out the vectors hold the extraction to raising it; where it passes it, to the class read made
    and the holder read as absent. DEC-48 §3.2 rules the read "what it is at the top level" and
    names the map's case as propagating (PD-108).
    """
    try:
        isinstance(_class_of(AttributeError("the probe's")), Mapping)
    except AttributeError:
        return True
    return False


#: What a holder's own failing class read raises out of the extraction: any of the three where
#: the interpreter's abstract class test lets an ``AttributeError`` out, and the other two where
#: it passes one. It is ``BUT_ABSENCE`` itself there, not a copy: ``PASSED`` takes a point by that
#: identity, which is what moves the ``AttributeError`` case from the one test to the other.
OF_A_HOLDERS_CLASS = ANY if _an_abstract_class_test_lets_absence_out() else BUT_ABSENCE

#: Points of the two reads an author's object can fail at, a floor and no census: the planting, and
#: the failures that are the extraction's. Any other the read passes, as it does at the top level
#: (DEC-48 §3.2).
FAILING: dict[str, tuple[Callable[[Any, BaseException], None], tuple[BaseException, ...]]] = {
    "the-map": (_reclassed("node_error_handler_map", of_the_builder=False), BUT_ABSENCE),
    "the-maps-class": (_mapped(_class_of), OF_A_HOLDERS_CLASS),
    "the-maps-items": (_mapped(lambda error: _dict(error, "items")), ANY),
    "a-keys-class": (_mapped(lambda error: {_class_of(error): "write"}), BUT_ABSENCE),
    "a-values-class": (_mapped(lambda error: {"search": _class_of(error)}), BUT_ABSENCE),
    "the-defaults": (_reclassed("_node_defaults", of_the_builder=True), BUT_ABSENCE),
    "the-nodes": (_reclassed("nodes", of_the_builder=True, there_alone=True), BUT_ABSENCE),
    "the-nodes-class": (
        _built(lambda graph, error: _class_of(error, items=dict(graph.nodes).items)),
        OF_A_HOLDERS_CLASS,
    ),
    "the-nodes-iterator": (_built(lambda graph, error: _dict(error, "__iter__", graph.nodes)), ANY),
    "a-names-order": (_names_fail, ANY),
    "a-defaults-member": (_built(_member_fails, "_node_defaults"), BUT_ABSENCE),
    "a-lookup": (_built(lambda graph, error: _dict(error, "__getitem__", graph.nodes)), ANY),
    "a-specs-member": (_built(_spec_fails), BUT_ABSENCE),
}

#: Beside those: failures the read passes, by point — an absent member, an order there is none of.
PASSED = {
    "the-nodes-iterator": TypeError("the author's"),
    "a-names-order": TypeError("the author's"),
    **{
        name: AttributeError("the author's")
        for name, (_, raised) in FAILING.items()
        if raised is BUT_ABSENCE
    },
}


@pytest.fixture
def _disarmed() -> Iterator[None]:
    Unordered.raised.clear()
    REACHED.clear()
    yield
    Unordered.raised.clear()
    REACHED.clear()


def _typed() -> ExtractionError:
    """A refusal of the kind a child's own reading may end in — raised, here, by the author."""
    return ExtractionError(
        "the author's own", reason=ExtractionErrorReason.CONSTRUCT_NOT_CARRIED, object_type="t:x"
    )


@pytest.mark.parametrize("point", ["the-maps-class", "the-nodes-class"])
def test_a_holders_class_absence_is_held_one_way_or_the_other(point: str) -> None:
    """A holder's ``AttributeError`` case is in exactly one of the two tests below, by what this
    interpreter's abstract class test does with it."""
    raises = any(type(e) is AttributeError for e in FAILING[point][1])
    assert raises is _an_abstract_class_test_lets_absence_out()
    assert (point in PASSED) is not raises


@pytest.mark.usefixtures("_disarmed")
@pytest.mark.parametrize(
    ("point", "error"),
    [
        pytest.param(name, error, id=f"{name}-{type(error).__name__}")
        for name, (_, raised) in sorted(FAILING.items())
        for error in (*raised, _typed())
    ],
)
@EVERYWHERE
def test_what_a_provenance_read_raises_is_the_extractions(
    point: str, error: BaseException, place: str
) -> None:
    """DEC-48 §3.2 and §3.7: caught at no mount, however deep, and though it be a typed refusal —
    the parent's extraction raises it, as the same compiled graph's does at the top level."""
    plant, _ = FAILING[point]
    child = _declaring(Unordered("search"), Unordered("write")).compile()
    workflow = _placed(child, place)
    plant(child, error)

    for handed in (workflow, child):
        with pytest.raises(type(error)) as raised:
            extract(handed)
        assert raised.value is error


@pytest.mark.usefixtures("_disarmed")
@pytest.mark.parametrize("point", sorted(PASSED))
@EVERYWHERE
def test_what_a_provenance_read_passes_is_read_as_absent(point: str, place: str) -> None:
    """The failures the reads do pass, as they do at the top level: an ``AttributeError`` out of a
    member's own read, and a ``TypeError`` out of the sort."""
    plant, error = FAILING[point][0], PASSED[point]
    child = _declaring(Unordered("search"), Unordered("write")).compile()
    workflow = _placed(child, place)
    plant(child, error)

    envelopes = []
    for handed in (workflow, child):
        REACHED.clear()
        envelopes.append(extract(handed))
        assert REACHED and all(failure is error for failure in REACHED)

    assert _handlers(envelopes[0], place) == {}
    assert _folded(envelopes[0], place) == []


#: A handler map whose entries the read cannot take, and what it raises of them by itself.
UNREADABLE: dict[str, tuple[Callable[[], Any], type[Exception], Ledger]] = {
    "entries-of-three": (
        lambda: type("Triples", (dict,), {"items": lambda self: [("a", "b", "c")]})(),
        ValueError,
        [],
    ),
    "a-key-that-claims-str": (
        lambda: {Entry(str): "write"},
        TypeError,
        [("entry.__class__", HANDLERS), ("entry.__bool__", ESCAPING)],
    ),
    "a-value-that-claims-str": (
        lambda: {"search": Entry(str)},
        TypeError,
        [("entry.__class__", HANDLERS), ("entry.__bool__", ESCAPING)],
    ),
}


@pytest.mark.parametrize("name", sorted(UNREADABLE))
@EVERYWHERE
def test_a_handler_map_the_read_cannot_take_raises_for_the_parent(name: str, place: str) -> None:
    """The read's own failures — a key that claims ``str`` is escaped, which no such object can be
    — with what ran before each pinned, and the same of the same graph extracted alone."""
    make, raises, ran = UNREADABLE[name]
    child: Any = _leg().compile()
    workflow = _placed(child, place)
    child.node_error_handler_map = make()

    for handed in (workflow, child):
        raised: list[type[Exception]] = []

        def read(handed: Any = handed, raised: list[type[Exception]] = raised) -> None:
            try:
                extract(handed)
            except Exception as error:  # noqa: BLE001 - its type is what is asserted
                raised.append(type(error))

        seen = _during(read)
        assert (raised, seen) == ([raises], ran)
    assert _hooks(lambda: isinstance(Entry(str), str)) == {"entry.__class__"}
