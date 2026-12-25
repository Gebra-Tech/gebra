"""EX-30 — message paths: naming a type and rendering a name run none of the author's code.

Two routes on which composing a message reached an author's object (PD-067, owner's rulings at
EX-27's landing, item 4; PD-076 item 2 and its round-2 item 1; CLI-12's never-invokes routing):

* **Naming a type** — :func:`gebra.naming.type_identity`, which names a type in every boundary
  refusal, in warnings and in ``extracted_from.source``, and whose spelling is digest input
  (INTROSPECTION-SPEC §7.4 (c)/(d)). Its module is read by iterating the class's own namespace
  with an exact-``str`` key test, and each name is used only through its built-in ``str``
  reading (DEC-38 §3.2); a name UTF-8 cannot encode is substituted outside the digest, and kept
  as it is in the digest's reading (:func:`gebra.naming.digest_type_identity`).
* **Rendering a name** — the builder's ``where`` strings, the two sorts of the node names, the
  barrier read (the group's member ids on its target's ``barriers`` and its
  ``barrier-read-per-edge`` record), the two refusals that render a name, and ``escape_segment``
  read a ``str``-subclass name through its built-in ``str`` reading (DEC-38 §3.5).

Every fixture records rather than raises, so a call that should not happen is seen, and each
recorder has an armed control here. Nothing in this module compiles a graph it extracts after
the recorders are cleared, invokes a node, or opens a connection: the node bodies raise.
"""

from __future__ import annotations

import ast
import enum
import gc
import sys
import types
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, TypedDict, cast

import pytest
from langchain_core.prompts import PromptTemplate
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from gebra import naming
from gebra.extraction import ExtractionEnvelope, ExtractionError, extract, to_json
from gebra.extraction import builder as builder_module
from gebra.extraction.disclosures import ExtractionDisclosureCode
from gebra.ir.canonical import graph_version
from gebra.ir.identity import escape_segment
from gebra.naming import class_identity, digest_type_identity, type_identity
from tests.sample_workflows import sentinel_runtime as sr

SRC = Path(__file__).resolve().parents[2] / "src"

# ── Recorders ────────────────────────────────────────────────────────────────────────────

#: (hook, the calling module and function) — every call a recorder below saw while armed.
CALLS: list[tuple[str, str]] = []
_armed = {"on": False}


def _caller() -> str:
    frame: types.FrameType | None = sys._getframe(2)
    while frame is not None and frame.f_globals.get("__name__") == __name__:
        frame = frame.f_back
    if frame is None:  # pragma: no cover - a recorder is always called from somewhere
        return "<none>"
    return f"{frame.f_globals.get('__name__')}:{frame.f_code.co_name}"


def _record(hook: str) -> None:
    if _armed["on"]:
        CALLS.append((hook, _caller()))


class RecordingNodeName(str):
    """A ``str``-subclass node or branch name: every method a reading could call records."""

    __slots__ = ()

    def __repr__(self) -> str:
        _record("__repr__")
        return str.__repr__(self)

    def __str__(self) -> str:
        _record("__str__")
        return str.__str__(self)

    def __format__(self, spec: str) -> str:
        _record("__format__")
        return str.__format__(self, spec)

    def __hash__(self) -> int:
        _record("__hash__")
        return str.__hash__(self)

    def __eq__(self, other: object) -> bool:
        _record("__eq__")
        return str.__eq__(self, other)

    def __ne__(self, other: object) -> bool:
        _record("__ne__")
        return str.__ne__(self, other)

    def __lt__(self, other: str) -> bool:
        _record("__lt__")
        return str.__lt__(self, other)

    def __gt__(self, other: str) -> bool:
        _record("__gt__")
        return str.__gt__(self, other)

    def __le__(self, other: str) -> bool:
        _record("__le__")
        return str.__le__(self, other)

    def __ge__(self, other: str) -> bool:
        _record("__ge__")
        return str.__ge__(self, other)

    def __len__(self) -> int:
        _record("__len__")
        return str.__len__(self)

    def __bool__(self) -> bool:
        _record("__bool__")
        return str.__len__(self) > 0

    def __iter__(self) -> Iterator[str]:
        _record("__iter__")
        return str.__iter__(self)

    def __contains__(self, other: object) -> bool:
        _record("__contains__")
        return str.__contains__(self, cast(str, other))

    def __getitem__(self, index: Any) -> str:
        _record("__getitem__")
        return str.__getitem__(self, index)

    def __add__(self, other: str) -> str:
        _record("__add__")
        return str.__add__(self, other)

    def replace(self, *args: Any, **kwargs: Any) -> str:
        _record("replace")
        return str.replace(self, *args, **kwargs)

    def encode(self, *args: Any, **kwargs: Any) -> bytes:
        _record("encode")
        return str.encode(self, *args, **kwargs)

    def partition(self, separator: str) -> tuple[str, str, str]:
        _record("partition")
        return str.partition(self, separator)

    def split(self, *args: Any, **kwargs: Any) -> list[str]:
        _record("split")
        return str.split(self, *args, **kwargs)

    def startswith(self, *args: Any) -> bool:
        _record("startswith")
        return str.startswith(self, *args)

    def join(self, iterable: Any) -> str:
        _record("join")
        return str.join(self, iterable)


class _SpelledModuleKey(str):
    """A namespace key spelled ``__module__`` whose own hash and comparison record — the planted
    key EX-27's never-invokes pre-review named (finding 5). It answers as ``str`` does, so the
    class statement's own ``__module__`` lookup finds it and writes no exact-``str`` key beside
    it: the class's only ``__module__`` entry is held under this key."""

    __slots__ = ()

    def __hash__(self) -> int:
        sr.HOOKS.append(("spelled-module-key.__hash__", "?"))
        return str.__hash__(self)

    def __eq__(self, other: object) -> bool:
        sr.HOOKS.append(("spelled-module-key.__eq__", "?"))
        return str.__eq__(self, other)


#: A class whose namespace holds its ``__module__`` only under :class:`_SpelledModuleKey`.
SpelledModuleKey: type = type(
    "SpelledModuleKey", (), {_SpelledModuleKey("__module__"): "spelled.mod"}
)


class _RecordingNameMeta(type):
    """A metaclass recording every attribute read of its classes and the hooks a rendering of
    the class, a hashing lookup of it or a comparison with it would run."""

    def __getattribute__(cls, name: str) -> Any:
        sr.HOOKS.append((f"meta.__getattribute__({name})", "?"))
        return type.__getattribute__(cls, name)

    def __eq__(cls, other: object) -> bool:
        sr.HOOKS.append(("meta.__eq__", "?"))
        return type.__eq__(cls, other)

    def __hash__(cls) -> int:
        sr.HOOKS.append(("meta.__hash__", "?"))
        return type.__hash__(cls)

    def __repr__(cls) -> str:
        sr.HOOKS.append(("meta.__repr__", "?"))
        return type.__repr__(cls)

    def __str__(cls) -> str:
        sr.HOOKS.append(("meta.__str__", "?"))
        return type.__repr__(cls)

    def __format__(cls, spec: str) -> str:
        sr.HOOKS.append(("meta.__format__", "?"))
        return type.__format__(cls, spec)


class MetaNamed(metaclass=_RecordingNameMeta):
    """A class whose metaclass records — a reading of the class through its own attribute access
    (``cls.__qualname__``, ``cls.__module__``) would reach it."""


class ModuleIsADotlessString:
    """Its ``__module__`` is a :class:`~tests.sample_workflows.sentinel_runtime.RecordingText` with
    no ``.`` in it: ``str.partition`` hands such an object back unsplit, so a spelling built from
    it without a copy would format the subclass itself."""


ModuleIsADotlessString.__module__ = sr.RecordingText("hostile")


class _ClaimsStr:
    """A ``__module__`` that is no string but whose ``__class__`` answers ``str``: ``isinstance``
    reads it and admits the object, and its own methods then answer for a string's."""

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        sr.HOOKS.append(("claims-str.__class__", "?"))
        return str


class ModuleClaimsStr:
    """Its ``__module__`` is a :class:`_ClaimsStr` — no string, claiming to be one."""


ModuleClaimsStr.__module__ = _ClaimsStr()  # type: ignore[assignment]


class _AnswersOtherwise(str):
    """A ``str`` subclass whose own methods answer otherwise than what it stores, each
    recording: its renderings, ``partition`` and ``replace``."""

    __slots__ = ()

    def __format__(self, spec: str) -> str:
        sr.HOOKS.append(("answers-otherwise.__format__", "?"))
        return "OTHERWISE"

    def __repr__(self) -> str:
        sr.HOOKS.append(("answers-otherwise.__repr__", "?"))
        return "'OTHERWISE'"

    def partition(self, separator: str) -> tuple[str, str, str]:
        sr.HOOKS.append(("answers-otherwise.partition", "?"))
        return ("OTHERWISE", "", "")

    def replace(self, *args: Any, **kwargs: Any) -> str:
        sr.HOOKS.append(("answers-otherwise.replace", "?"))
        return "otherwise"


class QualnameAnswersOtherwise:
    """Its ``__qualname__`` is an :class:`_AnswersOtherwise`."""


class ModuleAnswersOtherwise:
    """Its ``__module__`` is an :class:`_AnswersOtherwise`."""


QualnameAnswersOtherwise.__qualname__ = _AnswersOtherwise("QualnameAnswersOtherwise")
ModuleAnswersOtherwise.__module__ = _AnswersOtherwise("answersmod")


#: Each hostile class a type naming must name without running anything, and its spelling.
HOSTILE: dict[str, tuple[type, str]] = {
    "module-is-a-string": (sr.HOSTILE_NAMED["module-is-a-string"], "hostile:ModuleIsAString"),
    "module-is-an-object": (sr.HOSTILE_NAMED["module-is-an-object"], ":ModuleIsAnObject"),
    "qualname-is-a-string": (sr.HOSTILE_NAMED["qualname-is-a-string"], "tests:QualnameIsAString"),
    "planted-module-key": (sr.HOSTILE_NAMED["planted-module-key"], "tests:PlantedModuleKey"),
    "spelled-module-key": (SpelledModuleKey, ":SpelledModuleKey"),
    "metaclass-records": (MetaNamed, "tests:MetaNamed"),
    "module-is-a-dotless-string": (ModuleIsADotlessString, "hostile:ModuleIsADotlessString"),
    "module-claims-str": (ModuleClaimsStr, ":ModuleClaimsStr"),
    "qualname-answers-otherwise": (QualnameAnswersOtherwise, "tests:QualnameAnswersOtherwise"),
    "module-answers-otherwise": (ModuleAnswersOtherwise, "answersmod:ModuleAnswersOtherwise"),
}

#: The three readings of a type's name — messages, a class itself, digest input — each given
#: an instance of the class.
READINGS: dict[str, Callable[[object], str]] = {
    "type_identity": type_identity,
    "class_identity": lambda value: class_identity(type(value)),
    "digest_type_identity": digest_type_identity,
}


# ── Boxes 1 and 2: the four routes in the type naming, and two more hostile shapes ────────


@pytest.mark.parametrize("reading", sorted(READINGS))
@pytest.mark.parametrize("route", sorted(HOSTILE))
def test_a_hostile_types_name_is_read_with_nothing_of_it_run(route: str, reading: str) -> None:
    """A ``str``-subclass ``__module__`` (its ``partition`` and ``__format__``), a ``__module__``
    that is no string (its ``__class__``, through ``isinstance``), a ``str``-subclass
    ``__qualname__`` (its ``__format__``), a planted key that hashes as ``__module__`` and one
    spelled ``__module__`` (their ``__eq__``, under a hashing lookup), a recording metaclass, a
    ``str``-subclass module ``partition`` hands back unsplit, a ``__module__`` whose ``__class__``
    claims ``str``, and a ``__qualname__`` and a ``__module__`` whose own methods answer otherwise:
    each is named with zero recorded calls, by all three readings, as an exact ``str`` — by what
    each name stores. A namespace holding its ``__module__`` only under a ``str``-subclass key,
    and a ``__module__`` that is no string, name no module."""
    cls, spelling = HOSTILE[route]
    instance = cls()
    sr.HOOKS.clear()

    named = READINGS[reading](instance)

    assert sr.HOOKS == []
    assert named == spelling
    assert type(named) is str


#: The read each hostile shape bars, made directly — the reads the type naming made before
#: EX-30. The red half of the test above: each runs the author's code.
_BARRED: dict[str, tuple[str, Callable[[type], object]]] = {
    "module-is-a-string": (
        "text.partition",
        lambda cls: type.__dict__["__module__"].__get__(cls).partition("."),
    ),
    "module-is-an-object": (
        "module-object.__class__",
        lambda cls: isinstance(type.__dict__["__module__"].__get__(cls), str),
    ),
    "qualname-is-a-string": (
        "text.__format__",
        lambda cls: f"{type.__dict__['__qualname__'].__get__(cls)}",
    ),
    "planted-module-key": (
        "planted-module-key.__eq__",
        lambda cls: type.__dict__["__module__"].__get__(cls),
    ),
    "spelled-module-key": (
        "spelled-module-key.__eq__",
        lambda cls: type.__dict__["__module__"].__get__(cls),
    ),
    "metaclass-records": ("meta.__getattribute__(__qualname__)", lambda cls: cls.__qualname__),
    "module-is-a-dotless-string": (
        "text.__format__",
        lambda cls: f"{type.__dict__['__module__'].__get__(cls).partition('.')[0]}",
    ),
    "module-claims-str": (
        "claims-str.__class__",
        lambda cls: isinstance(type.__dict__["__module__"].__get__(cls), str),
    ),
    "qualname-answers-otherwise": (
        "answers-otherwise.__format__",
        lambda cls: f"{type.__dict__['__qualname__'].__get__(cls)}",
    ),
    "module-answers-otherwise": (
        "answers-otherwise.partition",
        lambda cls: type.__dict__["__module__"].__get__(cls).partition("."),
    ),
}


@pytest.mark.parametrize("route", sorted(HOSTILE))
def test_each_hostile_shape_runs_the_authors_code_on_the_read_it_bars(route: str) -> None:
    """Armed controls: the hashing lookup of ``__module__``, a ``str`` subclass's ``partition``
    and ``__format__``, ``isinstance`` on a non-string, and an attribute read through the
    metaclass each record — so the zero the test above asserts is a measurement."""
    entry, barred = _BARRED[route]
    cls = HOSTILE[route][0]
    sr.HOOKS.clear()

    barred(cls)

    assert entry in [name for name, _ in sr.HOOKS]
    sr.HOOKS.clear()


def _pre_ex30_spelling(cls: type) -> str:
    """The type naming as it read a class before EX-30 — for classes whose names it read
    without running anything (an exact ``str`` in each slot), which is all this is used on."""
    module = type.__dict__["__module__"].__get__(cls)
    package = module.partition(".")[0] if isinstance(module, str) else ""
    name = type.__dict__["__qualname__"].__get__(cls)
    return f"{package}:{name if isinstance(name, str) else '<unnamed>'}"


def _names_are_exact_strings(cls: type) -> bool:
    """Whether both names ``cls`` carries are exact ``str`` objects — read unbound, so a class
    whose names would run code under the old reading is set aside before it is read."""
    if type(type.__dict__["__qualname__"].__get__(cls)) is not str:
        return False
    if not type.__dict__["__flags__"].__get__(cls) & (1 << 9):
        return type(type.__dict__["__module__"].__get__(cls)) is str
    namespace = type.__dict__["__dict__"].__get__(cls)
    keys = [key for key, _ in types.MappingProxyType.items(namespace)]
    found = [
        entry
        for key, entry in types.MappingProxyType.items(namespace)
        if type(key) is str and key == "__module__"
    ]
    return all(type(key) is str for key in keys) and len(found) == 1 and type(found[0]) is str


def _every_class() -> list[type]:
    """Every class reachable from ``object`` in this process: the stock substrate's, the
    standard library's, gebra's and the suite's own."""
    seen: dict[int, type] = {}
    stack: list[type] = [object]
    while stack:
        cls = stack.pop()
        if id(cls) in seen:
            continue
        seen[id(cls)] = cls
        stack.extend(type.__subclasses__(cls))
    return list(seen.values())


#: Top-level packages whose classes the census below must have met, each at least this often.
_STOCK_FLOORS = {
    "builtins": 100,
    "langgraph": 50,
    "langchain_core": 50,
    "pydantic": 20,
    "gebra": 50,
}


def test_every_class_with_plain_names_keeps_its_spelling_in_both_readings() -> None:
    """Every class reachable from ``object`` in this process whose two names are exact
    strings and whose namespace holds exact-``str`` keys only — the substrate's, the standard
    library's and gebra's that are loaded among them — is spelled by the digest reading exactly
    as the type naming spelled it before EX-30, and by the message reading too wherever that
    spelling encodes. Only a class whose names were set to something else by hand can move."""
    gc.collect()
    met: dict[str, int] = {}
    checked = 0
    for cls in _every_class():
        if not _names_are_exact_strings(cls):
            continue
        before = _pre_ex30_spelling(cls)
        # The digest reading of a class itself: the reader both public functions wrap.
        assert naming._spelling(cls, encodable=False) == before, cls
        if naming._encodes(before):
            assert class_identity(cls) == before, cls
        checked += 1
        package = before.partition(":")[0]
        met[package] = met.get(package, 0) + 1
    assert checked > 2000
    for package, floor in _STOCK_FLOORS.items():
        assert met.get(package, 0) >= floor, (package, met.get(package, 0))


def test_the_digest_reading_and_the_message_reading_agree_on_plain_names() -> None:
    """On values of classes whose names are exact strings, the digest reading is the message
    reading — so retiring ``type_label`` left every stock class one spelling."""
    values: tuple[object, ...] = (
        1, "x", True, None, 1.5, {}, [], (), b"", len, int, StateGraph, ExtractionError,
    )  # fmt: skip
    for value in values:
        assert digest_type_identity(value) == type_identity(value)
    builder: StateGraph[Any] = StateGraph(_State)
    assert type_identity(builder) == digest_type_identity(builder) == "langgraph:StateGraph"


# ── Box 3: a name UTF-8 cannot encode ────────────────────────────────────────────────────


class _State(TypedDict):
    x: int


def _body(state: _State) -> _State:
    raise AssertionError("a node body ran under extraction")


def _router(state: _State) -> str:
    raise AssertionError("a router ran under extraction")


@pytest.mark.parametrize(
    ("route", "message", "digest"),
    [
        (
            "module-holds-a-surrogate",
            ":ModuleHoldsASurrogate",
            "hostile\ud800module:ModuleHoldsASurrogate",
        ),
        ("qualname-holds-a-surrogate", "tests:<unnamed>", "tests:Qualname\ud800"),
    ],
)
def test_a_lone_surrogate_is_substituted_in_messages_and_kept_in_the_digest_reading(
    route: str, message: str, digest: str
) -> None:
    """The message reading names such a type by a spelling UTF-8 encodes; the digest reading
    keeps what the class's names hold, for §7.4 (d)'s rule to meet (DEC-44; EX-36)."""
    value = sr.UNENCODABLE_NAMED[route]()

    assert type_identity(value) == message
    assert class_identity(type(value)) == message
    type_identity(value).encode("utf-8")
    assert digest_type_identity(value) == digest


class DottedSurrogate:
    """Its ``__module__`` holds a lone surrogate after its first ``.`` — past the top-level
    package, the only part of the module the spelling uses."""


DottedSurrogate.__module__ = "pkg.sub\ud800"


def test_a_lone_surrogate_past_the_top_level_package_reaches_neither_reading() -> None:
    """Both readings spell the top-level package, which encodes here, so the message reading
    and the digest reading agree on ``"pkg:DottedSurrogate"`` (EX-19's ``type_label`` tested the
    whole module and gave ``":DottedSurrogate"``)."""
    value = DottedSurrogate()

    assert type_identity(value) == digest_type_identity(value) == "pkg:DottedSurrogate"


def _surrogate_class(base: type, route: str) -> type:
    """A subclass of ``base`` whose ``__module__`` or ``__qualname__`` holds a lone surrogate."""
    cls = type("Surrogate" + base.__name__, (base,), {})
    cls.__module__ = __name__  # an ABCMeta base would otherwise give "abc", its __new__'s module
    if route == "module-holds-a-surrogate":
        cls.__module__ = "pkg\ud800mod"
    else:
        cls.__qualname__ = "Surrogate\ud800"
    return cls


def _contract_carrier(route: str) -> StateGraph[Any]:
    def a(state: _State) -> _State:
        raise AssertionError("a node body ran under extraction")

    a.__gebra_contract__ = sr.UNENCODABLE_NAMED[route]()  # type: ignore[attr-defined]
    builder: StateGraph[Any] = StateGraph(_State)
    builder.add_node("a", a)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder


def _unreadable_destinations(route: str) -> StateGraph[Any]:
    builder: StateGraph[Any] = StateGraph(_State)
    builder.add_node("a", _body, destinations=sr.UNENCODABLE_NAMED[route]())
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder


def _surrogate_builder(route: str) -> StateGraph[Any]:
    builder: StateGraph[Any] = _surrogate_class(StateGraph, route)(_State)
    builder.add_node("a", _body)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder


def _surrogate_compiled(route: str) -> CompiledStateGraph[Any, Any, Any, Any]:
    builder: StateGraph[Any] = StateGraph(_State)
    builder.add_node("a", _body)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    compiled = builder.compile()
    compiled.__class__ = _surrogate_class(CompiledStateGraph, route)
    return compiled


def _surrogate_prompt(route: str) -> StateGraph[Any]:
    """A node bound to a ``PromptTemplate`` subclass named so: its class is outside §7.4 (b)'s
    closed vocabulary, and its own class identity reaches only the gap warning (DEC-44 §3.4)."""
    prompt_class = cast(type[PromptTemplate], _surrogate_class(PromptTemplate, route))
    template = prompt_class.from_template("hello {x}")
    builder: StateGraph[Any] = StateGraph(_State)
    builder.add_node("p", cast(Any, template))
    builder.add_edge(START, "p")
    builder.add_edge("p", END)
    return builder


#: The positions an extraction names such a type at — a warning's message and ``detail``, and
#: ``extracted_from.source`` on the builder and compiled paths.
_EXTRACTING: dict[str, Callable[[str], Any]] = {
    "hand-set-contract": _contract_carrier,
    "prompt-gap": _surrogate_prompt,
    "unreadable-destinations": _unreadable_destinations,
    "builder-source": _surrogate_builder,
    "compiled-source": _surrogate_compiled,
}


@pytest.mark.parametrize("route", sorted(sr.UNENCODABLE_NAMED))
@pytest.mark.parametrize("position", sorted(_EXTRACTING))
def test_a_type_named_by_a_lone_surrogate_leaves_an_envelope_that_encodes(
    position: str, route: str
) -> None:
    """A hand-set ``__gebra_contract__`` (its warning's message and ``carrier``), an unreadable
    ``destinations=`` holder (``routing-declaration-unreadable``), a prompt template outside
    §7.4 (b)'s vocabulary (its gap warning's ``offender``), and the extracted object's own type
    (``extracted_from.source``, builder and compiled paths) — each of a type whose name holds a
    lone surrogate: nothing raises, the envelope encodes as UTF-8 and reloads equal."""
    workflow = _EXTRACTING[position](route)

    envelope = extract(workflow)

    rendered = to_json(envelope)
    rendered.encode("utf-8")
    assert ExtractionEnvelope.model_validate_json(rendered) == envelope
    if position.endswith("-source"):
        named = "StateGraph" if position == "builder-source" else "CompiledStateGraph"
        surrogate = route == "module-holds-a-surrogate"
        expected = f":Surrogate{named}" if surrogate else "tests:<unnamed>"
        assert envelope.extracted_from.source == expected
    if position == "prompt-gap":
        expected = (
            ":SurrogatePromptTemplate"
            if route == "module-holds-a-surrogate"
            else ("tests:<unnamed>")
        )
        (gap,) = [
            w
            for w in envelope.warnings
            if w.detail.get("construct") == "prompt-template-not-carried"
        ]
        assert gap.detail["location"]["offender"] == expected


def _router_holding(holder: object) -> StateGraph[Any]:
    builder: StateGraph[Any] = StateGraph(_State)
    builder.add_node("a", _body)
    builder.add_node("b", _body)
    builder.add_edge(START, "a")
    builder.add_conditional_edges("a", _router, {"go": "b"})
    spec = builder.branches["a"]["_router"]
    builder.branches["a"]["_router"] = spec._replace(ends=holder)  # type: ignore[arg-type]
    builder.add_edge("b", END)
    return builder


@pytest.mark.parametrize("route", sorted(sr.UNENCODABLE_NAMED))
def test_a_refusal_naming_such_a_type_carries_a_message_that_encodes(route: str) -> None:
    """A router's unread declaration held in such a type, and such an object handed to
    ``extract()`` itself: the refusal's message and its ``object_type`` encode as UTF-8."""
    with pytest.raises(ExtractionError) as unread:
        extract(_router_holding(sr.UNENCODABLE_NAMED[route]()))
    with pytest.raises(ExtractionError) as foreign:
        extract(sr.UNENCODABLE_NAMED[route]())

    for caught in (unread.value, foreign.value):
        str(caught).encode("utf-8")
        caught.object_type.encode("utf-8")
    assert foreign.value.object_type == type_identity(sr.UNENCODABLE_NAMED[route]())


# ── Box 4: node and branch names that are recording `str` subclasses ──────────────────────


def _named_router(name: str) -> Callable[[_State], str]:
    def route(state: _State) -> str:
        raise AssertionError("a router ran under extraction")

    route.__name__ = name
    return route


def _shapes(name: Callable[[str], str]) -> dict[str, Callable[[], StateGraph[Any]]]:
    """The shapes the box names, every node and branch name made by ``name``."""

    def nodes_barrier_router() -> StateGraph[Any]:
        builder: StateGraph[Any] = StateGraph(_State)
        for node in ("a", "b", "c"):
            builder.add_node(name(node), _body)
        builder.add_edge(START, name("a"))
        builder.add_edge([name("a"), name("b")], name("c"))
        builder.add_conditional_edges(
            name("a"), _named_router(name("route")), {"go": name("b"), "stop": END}
        )
        # A second router on the same node, so the routers' names are sorted against each other.
        builder.add_conditional_edges(name("a"), _named_router(name("check")), {"x": name("c")})
        builder.add_edge(name("c"), END)
        return builder

    def conditional_entry() -> StateGraph[Any]:
        builder: StateGraph[Any] = StateGraph(_State)
        builder.add_node(name("a"), _body)
        builder.add_node(name("b"), _body)
        builder.add_conditional_edges(
            START, _named_router(name("entry")), {"one": name("a"), "two": name("b")}
        )
        builder.add_edge(name("a"), END)
        builder.add_edge(name("b"), END)
        return builder

    def destinations() -> StateGraph[Any]:
        builder: StateGraph[Any] = StateGraph(_State)
        builder.add_node(name("a"), _body, destinations=(name("b"),))
        builder.add_node(name("b"), _body)
        builder.add_edge(START, name("a"))
        builder.add_edge(name("b"), END)
        return builder

    def reserved_target() -> StateGraph[Any]:
        builder: StateGraph[Any] = StateGraph(_State)
        builder.add_node(name("a"), _body)
        builder.add_node(name("b"), _body)
        builder.add_edge(START, name("a"))
        builder.add_conditional_edges(
            name("a"), _named_router(name("route")), {"go": name("b"), "back": START}
        )
        builder.add_edge(name("b"), END)
        return builder

    return {
        "nodes-barrier-router": nodes_barrier_router,
        "conditional-entry": conditional_entry,
        "destinations": destinations,
        "reserved-target": reserved_target,
    }


def _refusing(name: Callable[[str], str]) -> dict[str, Callable[[], StateGraph[Any]]]:
    """The two refusals that render a name: a node name with no node id, and a node's
    unordered declaration holding a target that is not a string."""

    def empty_name() -> StateGraph[Any]:
        builder: StateGraph[Any] = StateGraph(_State)
        builder.add_node(name(""), _body)
        builder.add_edge(START, name(""))
        builder.add_edge(name(""), END)
        return builder

    def set_declaration() -> StateGraph[Any]:
        builder: StateGraph[Any] = StateGraph(_State)
        builder.add_node(name("a"), _body, destinations=frozenset({1, 2}))  # type: ignore[call-overload]
        builder.add_node(name("b"), _body)
        builder.add_edge(START, name("a"))
        builder.add_edge(name("b"), END)
        return builder

    return {"empty-name": empty_name, "set-declaration": set_declaration}


#: Every hook :class:`RecordingNodeName` defines.
_EVERY_HOOK = frozenset(
    name
    for name, member in vars(RecordingNodeName).items()
    if isinstance(member, types.FunctionType)
)
_ORDERING = frozenset({"__lt__", "__gt__", "__le__", "__ge__"})
_RENDERING = frozenset({"__repr__", "__str__", "__format__"})
BOX_SITES: dict[str, frozenset[str]] = {
    # the three `where` sites
    "gebra.extraction.builder:_read_declared_destinations": _EVERY_HOOK,
    "gebra.extraction.builder:_read_conditional_entry": _EVERY_HOOK,
    "gebra.extraction.builder:_read_router": _EVERY_HOOK,
    # the two sorts of the node names
    "gebra.extraction.builder:_read_contracts": _ORDERING,
    "gebra.extraction.builder:_read_digests": _ORDERING,
    # the barrier read (EX-23: the group on its target and its disclosure, no record of a name —
    # before it, the `barrier-flattened` record's rendering)
    "gebra.extraction.builder:_read_waiting_edges": _EVERY_HOOK,
    "gebra.extraction.builder:_waiting_group": _EVERY_HOOK,
    "gebra.extraction.builder:_waiting_name": _EVERY_HOOK,
    # the two refusals
    "gebra.extraction.builder:_node_id": _EVERY_HOOK,
    "gebra.extraction.builder:_declared_destinations": _EVERY_HOOK,
    # the node-id escaping
    "gebra.ir.identity:escape_segment": _EVERY_HOOK,
}

#: What these shapes record outside the box — a floor, not a census: the compiled path's
#: folded-defaults read sorts the builder's node names on the lines whose builder holds
#: ``_node_defaults`` (langgraph 1.2 and 1.3), and looks each one up where a node default is set
#: (DEC-48 §5 row 16), which none of these shapes does — both open on PD-099, outside this card's
#: box. The builder reading itself calls nothing of the name, on either path. A call from any
#: other function is red.
RESIDUE: dict[str, frozenset[str]] = {
    "gebra.extraction.compiled:_folded_defaults": frozenset({"__eq__", "__hash__"}) | _ORDERING,
}


def _extract_recording(workflow: object, **keywords: Any) -> tuple[Any, list[tuple[str, str]]]:
    CALLS.clear()
    _armed["on"] = True
    try:
        try:
            outcome: Any = extract(workflow, **keywords)
        except ExtractionError as error:
            outcome = error
    finally:
        _armed["on"] = False
    calls = list(CALLS)
    CALLS.clear()
    return outcome, calls


def _built(build: Callable[[], StateGraph[Any]], path: str) -> object:
    builder = build()
    return builder.compile() if path == "compiled" else builder


#: ``compile()`` refuses a ``path_map`` target of START, so that shape is the builder path's.
_BUILDER_ONLY = frozenset({"reserved-target"})
_PATHS = ("builder", "compiled", "compiled-cross-check")
_SHAPE_PATHS = [
    (shape, path)
    for shape in sorted(_shapes(str))
    for path in _PATHS
    if path == "builder" or shape not in _BUILDER_ONLY
]


@pytest.mark.parametrize(("shape", "path"), _SHAPE_PATHS)
def test_a_recording_name_reaches_none_of_the_boxs_sites(shape: str, path: str) -> None:
    """The three ``where`` sites, the two sorts of the node names, the three barrier-read
    functions and ``escape_segment``: no call of a ``str``-subclass node or branch name comes from
    any of them, on the builder path and the compiled path (with the cross-check asked for and
    not). On the builder path no call comes at all; on the compiled path every call that comes
    is the folded-defaults read's (:data:`RESIDUE`)."""
    workflow = _built(_shapes(RecordingNodeName)[shape], path.partition("-")[0])

    _, calls = _extract_recording(workflow, cross_check=path.endswith("cross-check"))

    from_box = sorted(
        (hook, caller) for hook, caller in calls if hook in BOX_SITES.get(caller, frozenset())
    )
    assert from_box == []
    outside = sorted(
        (hook, caller) for hook, caller in calls if hook not in RESIDUE.get(caller, frozenset())
    )
    assert outside == []
    if path == "builder":
        assert calls == []


@pytest.mark.parametrize(
    ("shape", "path"), [pair for pair in _SHAPE_PATHS if pair[1] != "compiled-cross-check"]
)
def test_a_recording_names_document_and_records_are_its_plain_twins(shape: str, path: str) -> None:
    """The same shape with plain ``str`` names extracts to the same document and the same
    warnings — messages included — so the built-in reading renders what the name stores, and
    the text a plain name renders is unchanged."""
    recording = _built(_shapes(RecordingNodeName)[shape], path.partition("-")[0])
    plain = _built(_shapes(str)[shape], path.partition("-")[0])
    got, _ = _extract_recording(recording)
    twin = extract(plain)

    assert got.ir == twin.ir
    assert [(w.code, w.message, w.detail) for w in got.warnings] == [
        (w.code, w.message, w.detail) for w in twin.warnings
    ]


@pytest.mark.parametrize("path", ("builder", "compiled"))
def test_the_barrier_carries_exact_str_names(path: str) -> None:
    """A barrier of ``str``-subclass names (DEC-40 §3.3): the target's ``barriers`` and its
    ``barrier-read-per-edge`` record hold the members' ids as exact ``str`` objects, and the
    record's message is the text plain names render — where before EX-23 the
    ``barrier-flattened`` record's ``detail`` and message carried them."""
    envelope, _ = _extract_recording(
        _built(_shapes(RecordingNodeName)["nodes-barrier-router"], path)
    )

    assert [w for w in envelope.warnings if w.code.value == "barrier-flattened"] == []
    (node,) = (node for node in envelope.ir.nodes if node.barriers)
    assert [type(member) for member in node.barriers[0]] == [str, str]
    (record,) = envelope.disclosures_of(ExtractionDisclosureCode.BARRIER_READ_PER_EDGE)
    assert type(record.node) is str and record.node == "c"
    assert [type(member) for member in record.detail["groups"][0]] == [str, str]
    assert record.message.startswith("node `c` carries a barrier: the builder declares each group")
    assert '`[["a", "b"]]`' in record.message


def test_a_where_site_renders_the_name_a_plain_name_renders() -> None:
    """A router's ``where`` prefix reaches a warning for a target it cannot carry: the text is
    the plain name's, and the recording name's own rendering never ran."""
    envelope, calls = _extract_recording(_shapes(RecordingNodeName)["reserved-target"]())

    (reserved,) = [
        w for w in envelope.warnings if w.detail.get("construct") == "reserved-routing-target"
    ]
    assert reserved.message.startswith(
        "reserved-routing-target: router 'route' on node 'a' targets the reserved sentinel "
        "'__start__';"
    )
    assert [call for call in calls if call[0] in _RENDERING] == []


@pytest.mark.parametrize(
    ("shape", "path"),
    # compile() itself refuses a declaration that names no node, so that one is builder-only.
    [("empty-name", "builder"), ("empty-name", "compiled"), ("set-declaration", "builder")],
)
def test_the_two_refusals_name_a_recording_name_as_a_plain_one(shape: str, path: str) -> None:
    """A node name with no node id, and a node's unordered declaration holding a non-string:
    each refusal's message is its plain twin's, word for word, and no call of the name comes
    from the refusal or from ``escape_segment``."""
    recording = _built(_refusing(RecordingNodeName)[shape], path)
    plain = _built(_refusing(str)[shape], path)

    refused, calls = _extract_recording(recording)
    with pytest.raises(ExtractionError) as twin:
        extract(plain)

    assert isinstance(refused, ExtractionError)
    assert str(refused) == str(twin.value)
    assert [call for call in calls if call[0] in BOX_SITES.get(call[1], frozenset())] == []


def test_the_two_refusals_render_the_text_they_rendered_before() -> None:
    """The plain twins' refusals, pinned: the text a plain ``str`` name renders is unchanged."""
    with pytest.raises(ExtractionError) as empty:
        extract(_refusing(str)["empty-name"]())
    with pytest.raises(ExtractionError) as unordered:
        extract(_refusing(str)["set-declaration"]())

    assert str(empty.value).startswith("the node name '' has no representable node id: ")
    assert str(unordered.value).startswith(
        "node 'a''s routing declaration is a builtins:frozenset holding a target that is not a "
        "string; "
    )


def _sites(name: Callable[[str], str]) -> dict[str, Callable[[], object]]:
    """Each named site called directly, handed the name object itself rather than the reading
    the builder pass gives it — so a site's own read is measured, not the pass's."""
    entry = _shapes(name)["conditional-entry"]()
    routed = _shapes(name)["nodes-barrier-router"]()
    declared = _shapes(name)["destinations"]()
    entry_name, entry_spec = next(iter(entry.branches[START].items()))
    router_source, routers = next(
        (source, routers) for source, routers in routed.branches.items() if source != START
    )
    router_name, router_spec = next(iter(routers.items()))
    node_name, node_spec = next(iter(declared.nodes.items()))
    reading = builder_module._Reading
    return {
        "_read_conditional_entry": lambda: builder_module._read_conditional_entry(
            entry_spec, entry_name, reading(), workflow=entry
        ),
        "_read_router": lambda: builder_module._read_router(
            router_spec, router_source, router_name, reading(), workflow=routed
        ),
        "_read_declared_destinations": lambda: builder_module._read_declared_destinations(
            node_spec, node_name, "a", reading(), workflow=declared
        ),
        "_node_id": lambda: builder_module._node_id(name(""), workflow=entry, role="node name"),
        "_declared_destinations": lambda: builder_module._declared_destinations(
            frozenset({1, 2}), name=name("a"), workflow=declared
        ),
    }


@pytest.mark.parametrize("site", sorted(_sites(str)))
def test_each_named_site_handed_the_name_object_itself_calls_none_of_its_methods(
    site: str,
) -> None:
    """The three ``where`` sites and the two refusals, each called with a ``str``-subclass name
    as it stands in the builder: the site reads the name through its built-in ``str`` reading
    itself, so nothing of the name runs, whatever its caller handed it; the refusals' messages
    are their plain twins'."""
    call = _sites(RecordingNodeName)[site]
    twin = _sites(str)[site]
    _armed["on"] = True
    CALLS.clear()
    try:
        try:
            call()
            message = None
        except ExtractionError as error:
            message = str(error)
    finally:
        _armed["on"] = False

    assert CALLS == []
    if message is not None:
        with pytest.raises(ExtractionError) as plain:
            twin()
        assert message == str(plain.value)


class NameAnswersOtherwise(str):
    """A ``str``-subclass node name whose own ``replace``, ``__repr__`` and ``__format__`` answer
    otherwise than what it stores."""

    __slots__ = ()

    def __repr__(self) -> str:
        return "'OTHERWISE'"

    def __format__(self, spec: str) -> str:
        return "OTHERWISE"

    def replace(self, *args: Any, **kwargs: Any) -> str:
        return "otherwise"


@pytest.mark.parametrize("path", ("builder", "compiled"))
def test_a_name_whose_own_methods_answer_otherwise_is_read_by_what_it_stores(path: str) -> None:
    """Node ids, edges, the ``barriers`` member and the warnings' messages come from what the
    name stores, so
    the document is its plain twin's (before EX-30 the name's own ``replace`` gave every node one
    id and the document was refused at validation)."""
    names = ("a/x", "b", "c")
    shaped = _built(lambda: _barrier(tuple(NameAnswersOtherwise(n) for n in names)), path)
    plain = _built(lambda: _barrier(names), path)

    got = extract(shaped)
    twin = extract(plain)

    assert got.ir == twin.ir
    assert [n.id for n in got.ir.nodes] == ["a%2Fx", "b", "c"]
    assert [w.message for w in got.warnings] == [w.message for w in twin.warnings]


class _Named(str, enum.Enum):
    """A ``str``-mixin enum, as node names: LangGraph's own type, stock code."""

    A = "a"
    B = "b"
    C = "c"


def _barrier(names: tuple[str, ...]) -> StateGraph[Any]:
    a, b, c = names
    builder: StateGraph[Any] = StateGraph(_State)
    for node in names:
        builder.add_node(node, _body)
    builder.add_edge(START, a)
    builder.add_edge([a, b], c)
    builder.add_edge(c, END)
    return builder


def test_a_str_mixin_enum_member_as_a_node_name_renders_as_its_value() -> None:
    """A stock case the built-in reading changes the wording of: a ``str``-mixin enum member used
    as a node name is rendered in a message as the string it is (``'a'``), where its own
    ``Enum.__repr__`` gave ``<_Named.A: 'a'>`` before EX-30; its node id, and the document's
    ``graph_version``, are its plain twin's, as before."""
    members = (_Named.A, _Named.B, _Named.C)
    envelope = extract(_barrier(members))
    twin = extract(_barrier(("a", "b", "c")))

    # From EX-23 the barrier's record is its `barrier-read-per-edge` disclosure, by ids.
    (record,) = envelope.disclosures_of(ExtractionDisclosureCode.BARRIER_READ_PER_EDGE)
    assert record.message == twin.disclosures[0].message
    assert '`[["a", "b"]]`' in record.message
    assert envelope.ir == twin.ir
    assert graph_version(envelope.ir) == graph_version(twin.ir)


def test_escape_segment_reads_a_str_subclass_through_its_built_in_reading() -> None:
    """``escape_segment`` copies a ``str`` subclass before its emptiness test, its normalization
    and its two replacements, so none of the subclass's own methods runs; the escaped segment is
    the plain name's, and an empty subclass is refused as an empty name is."""
    _armed["on"] = True
    CALLS.clear()
    try:
        escaped = escape_segment(RecordingNodeName("a/b%c"))
        with pytest.raises(ValueError, match="non-empty"):
            escape_segment(RecordingNodeName(""))
    finally:
        _armed["on"] = False

    assert CALLS == []
    assert escaped == escape_segment("a/b%c") == "a%2Fb%25c"
    assert type(escaped) is str


def test_every_recording_hook_records() -> None:
    """Armed control: each hook the box's assertions read as absent does record when called."""
    name = RecordingNodeName("ab")
    _armed["on"] = True
    CALLS.clear()
    try:
        calls: list[Callable[[], object]] = [
            lambda: repr(name),
            lambda: str(name),
            lambda: format(name, ""),
            lambda: hash(name),
            lambda: name == "x",
            lambda: name != "x",
            lambda: name < "x",
            lambda: name > "x",
            lambda: name <= "x",
            lambda: name >= "x",
            lambda: len(name),
            lambda: bool(name),
            lambda: iter(name),
            lambda: "a" in name,
            lambda: name[0],
            lambda: name + "x",
            lambda: name.replace("a", "b"),
            lambda: name.encode(),
            lambda: name.partition("a"),
            lambda: name.split("a"),
            lambda: name.startswith("a"),
            lambda: name.join(["x"]),
        ]
        for call in calls:
            call()
    finally:
        _armed["on"] = False

    assert {hook for hook, _ in CALLS} == _EVERY_HOOK
    assert len(_EVERY_HOOK) == len(calls) == 22
    CALLS.clear()


def test_the_recorder_records_the_reads_the_builder_made_before() -> None:
    """Armed control of the recorder: ``repr()``, ``sorted()`` and the emptiness test and
    ``replace`` that ``escape_segment`` made, each called directly on a name object, record.
    That the shapes above reached each site before EX-30 is the red run against the library as
    it was, not this test."""
    name = RecordingNodeName("a")
    _armed["on"] = True
    CALLS.clear()
    try:
        repr(name)
        sorted([name, RecordingNodeName("b")])
        name.replace("%", "%25")
        bool(name)
    finally:
        _armed["on"] = False

    assert {hook for hook, _ in CALLS} >= {"__repr__", "__lt__", "replace", "__bool__"}
    CALLS.clear()


# ── The two readings' call sites ─────────────────────────────────────────────────────────


def _calls_in(path: Path, name: str) -> list[str]:
    """``module:function`` of every call of ``name`` in ``path``."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: list[str] = []

    def visit(node: ast.AST, scope: str) -> None:
        for child in ast.iter_child_nodes(node):
            inner = scope
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                inner = child.name
            if (
                isinstance(child, ast.Call)
                and isinstance(child.func, ast.Name)
                and child.func.id == name
            ):
                found.append(f"{path.relative_to(SRC).as_posix()}:{inner}")
            visit(child, inner)

    visit(tree, "<module>")
    return found


def test_only_the_digest_input_sites_read_the_unsubstituted_spelling() -> None:
    """The digest reading is called at exactly the two places §7.4 writes a class identity
    into digest input — the config surface's ``"provider"`` and Coercion K's marker — and every
    other type naming in the package is the message reading (EX-19's ``type_label`` and
    ``class_label`` are retired into it). The provider's place is ``_config_input``, which
    ``config_form`` hands its reads to since EX-36 (DEC-44 §3.4); the marker's is
    ``_identity_marker``, which ``_coerce`` hands its last row to since EX-29 — that row, and an
    ``Enum`` member whose own dictionary stores no value (DEC-52 §3.2), write the same marker."""
    calls = sorted(
        call for path in SRC.rglob("*.py") for call in _calls_in(path, "digest_type_identity")
    )
    assert calls == [
        "gebra/extraction/digests.py:_config_input",
        "gebra/extraction/digests.py:_identity_marker",
    ]
    for path in SRC.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "type_label" not in text and "class_label" not in text, path
