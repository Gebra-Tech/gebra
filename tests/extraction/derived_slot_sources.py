"""Sources for EX-23's tests: the three derived 1.2 slots and the shapes DEC-50 rules beside them.

Builders only. Nothing here imports gebra and nothing here runs a graph: every node body, router,
reducer and manager ``get`` written here records into :data:`RAN` and raises, so a test can say
that nothing ran. Every source is made fresh by each call, and none is named ``build_…`` — the
cross-check census reads every such factory of ``tests/sample_workflows`` (EX-44), and these are
EX-23's own.

A :class:`Shape` is a ``build()`` giving a clean builder and, for a shape no public declaration
gives, a ``plant`` — the hand edit applied to the builder on the builder path and to the compiled
graph's own ``builder`` after a clean ``compile()`` on the compiled and child paths, since
``compile()`` refuses most planted builders (DEC-50 §5 row 6). :func:`source` gives the object a
path hands to ``gebra.extract()``:

* ``builder`` — the builder itself;
* ``compiled`` — the builder compiled: the builder-primary compiled path (INTROSPECTION-SPEC §4.3
  rule 1), with no cross-check asked for, so no drawing is taken;
* ``child`` — the compiled graph mounted as node ``sub`` of a parent builder, START → sub → END:
  an expanded child level (DEC-39), whose ids carry the ``sub/`` prefix.

The module is imported by the tests and, unchanged, by the scratch script that measured the
development line's documents before EX-23 — the digests the tests pin as that line's.
"""

from __future__ import annotations

import enum
import operator
import typing
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any, Literal, Optional, Union

from langgraph.graph import END, START, StateGraph
from langgraph.managed import IsLastStep, RemainingSteps
from langgraph.managed.base import ManagedValue
from langgraph.types import Send
from typing_extensions import NotRequired, TypedDict

#: Everything a source's own code was asked to do — empty after any extraction.
RAN: list[str] = []

#: The three paths of DEC-50 §4 ("on the builder path, on the builder-primary compiled path and at
#: an expanded child level").
PATHS = ("builder", "compiled", "child")

#: NFC and NFD spellings of one identifier, and a key holding a lone surrogate (DEC-50 §5).
NFC_E = "é"
NFD_E = "é"
SURROGATE_KEY = "k\ud800"


def _ran(what: str) -> AssertionError:
    RAN.append(what)
    return AssertionError(f"{what} ran during extraction")


def node(state: Any) -> Any:
    """A node body: records and raises."""
    raise _ran("node body")


def raising_router(name: str, hint: object = None) -> Callable[..., Any]:
    """A router named ``name`` whose return annotation is ``hint`` (none when ``None``)."""

    def router(state: Any) -> Any:
        raise _ran(f"router {name!r}")

    router.__name__ = name
    router.__qualname__ = name
    router.__annotations__ = {"state": dict} if hint is None else {"state": dict, "return": hint}
    return router


class ArmedInt(ManagedValue[int]):
    """A user manager whose value parameter is ``int``; its ``get`` records and raises."""

    @staticmethod
    def get(scratchpad: Any) -> int:
        raise _ran("ArmedInt.get")


class ArmedBool(ManagedValue[bool]):
    """A user manager whose value parameter is ``bool``; its ``get`` records and raises."""

    @staticmethod
    def get(scratchpad: Any) -> bool:
        raise _ran("ArmedBool.get")


class ArmedBare(ManagedValue):  # type: ignore[type-arg]  # names no value parameter
    """A bare user manager (no value parameter); its ``get`` records and raises."""

    @staticmethod
    def get(scratchpad: Any) -> Any:
        raise _ran("ArmedBare.get")


class Unspelled:
    """A class whose qualified name holds a lone surrogate (DEC-50 §3.4)."""


Unspelled.__qualname__ = "Q\ud800"


class ArmedUnspelled(ManagedValue[Unspelled]):
    """A manager whose ``V`` renders with a lone surrogate in a class's qualified name."""

    @staticmethod
    def get(scratchpad: Any) -> Any:
        raise _ran("ArmedUnspelled.get")


class ArmedUnspelledList(ManagedValue[list[Unspelled]]):
    """A manager whose ``V`` renders with a lone surrogate in a member of a parameterized ``V``."""

    @staticmethod
    def get(scratchpad: Any) -> Any:
        raise _ran("ArmedUnspelledList.get")


def armed_add(left: Any, right: Any) -> Any:
    """A reducer: records and raises."""
    raise _ran("armed_add")


MANAGED_INT = Annotated[int, ArmedInt]
MANAGED_BOOL = Annotated[bool, ArmedBool]
MANAGED_BARE = Annotated[int, ArmedBare]
ADDED = Annotated[int, operator.add]


class ParentState(TypedDict):
    """The parent level of the child path."""

    x: int


@dataclass(frozen=True)
class Shape:
    """A source: ``build()`` a clean builder; ``plant`` the hand edit, if any (module docstring).

    ``compile_first`` compiles the builder before ``plant`` on the builder path too — a declaration
    added after ``compile()`` (DEC-46 §3.5) — and ``paths`` names the paths the shape is read on.
    """

    build: Callable[[], StateGraph[Any]]
    plant: Callable[[StateGraph[Any]], None] | None = None
    compile_first: bool = False
    paths: tuple[str, ...] = PATHS


def source(shape: Shape, path: str) -> object:
    """The object ``path`` hands to ``gebra.extract()`` for ``shape``: a fresh one each call."""
    if path == "builder":
        builder = shape.build()
        if shape.compile_first:
            builder.compile()
        if shape.plant is not None:
            shape.plant(builder)
        return builder
    compiled = shape.build().compile()
    if shape.plant is not None:
        shape.plant(compiled.builder)
    if path == "compiled":
        return compiled
    assert path == "child", path
    parent = StateGraph(ParentState)
    parent.add_node("sub", compiled)
    parent.add_edge(START, "sub")
    parent.add_edge("sub", END)
    return parent


def _wired(builder: StateGraph[Any], name: str = "n") -> StateGraph[Any]:
    builder.add_node(name, node)
    builder.add_edge(START, name)
    builder.add_edge(name, END)
    return builder


def _state(name: str, members: dict[Any, Any]) -> type:
    return TypedDict(name, members)  # type: ignore[operator, no-any-return]  # functional form


# ── barriers (DEC-40 §3.3; DEC-50 §3.6, §3.8) ─────────────────────────────────────────────


def _abc() -> StateGraph[Any]:
    """Nodes ``a``, ``b``, ``c``: START → a, START → b, c → END — no group."""
    builder = StateGraph(ParentState)
    for name in ("a", "b", "c"):
        builder.add_node(name, node)
    builder.add_edge(START, "a")
    builder.add_edge(START, "b")
    builder.add_edge("c", END)
    return builder


def barrier_graph() -> StateGraph[Any]:
    """Every group form at once: a group into ``c`` declared twice (a permuted duplicate), a
    one-member group into ``d``, a group into END, and a plain edge from a member beside its
    group (``a`` → ``c``) — DEC-40 §3.3's carrier and every case it writes no group for."""
    builder = StateGraph(ParentState)
    for name in ("a", "b", "c", "d"):
        builder.add_node(name, node)
    builder.add_edge(START, "a")
    builder.add_edge(START, "b")
    builder.add_edge(["a", "b"], "c")
    builder.add_edge(["b", "a"], "c")
    builder.add_edge("a", "c")
    builder.add_edge(["a"], "d")
    builder.add_edge(["c", "d"], END)
    return builder


def barrier_order_graph() -> StateGraph[Any]:
    """Three groups into ``t`` and one into ``s``: the canonical order of members and groups
    (IR-SPEC §6.2), whatever the declaration order — and the disclosures in node-id order."""
    builder = StateGraph(ParentState)
    for name in ("z", "b", "a", "s", "t"):
        builder.add_node(name, node)
    for name in ("z", "b", "a"):
        builder.add_edge(START, name)
    builder.add_edge(["z", "a", "b"], "t")
    builder.add_edge(["z", "b"], "t")
    builder.add_edge(["b", "a"], "t")
    builder.add_edge(["b", "z"], "s")
    builder.add_edge(["t", "s"], END)
    return builder


def end_only_group_graph() -> StateGraph[Any]:
    """Groups into END alone, and a one-member group: no ``barriers``, no warning (DEC-40 §4)."""
    builder = _abc()
    builder.add_edge(["a", "b"], END)
    builder.add_edge(["a"], "c")
    builder.add_edge("b", "c")
    return builder


def empty_group_graph(target: str) -> Callable[[], StateGraph[Any]]:
    """``add_edge([], target)`` beside the plain wiring (DEC-50 §3.8)."""

    def build() -> StateGraph[Any]:
        builder = _abc()
        builder.add_edge("a", "c")
        builder.add_edge("b", "c")
        builder.add_edge([], target)
        return builder

    return build


def plain_join_graph() -> StateGraph[Any]:
    """The control: ``_abc`` with plain edges a → c and b → c, no group."""
    builder = _abc()
    builder.add_edge("a", "c")
    builder.add_edge("b", "c")
    return builder


def plant_group(group: object) -> Callable[[StateGraph[Any]], None]:
    """Plant one member into ``builder.waiting_edges`` by hand (``add_edge`` refuses each)."""

    def plant(builder: StateGraph[Any]) -> None:
        builder.waiting_edges.add(group)  # type: ignore[arg-type]

    return plant


def plant_holder(holder: object) -> Callable[[StateGraph[Any]], None]:
    """Replace ``builder.waiting_edges`` itself by hand."""

    def plant(builder: StateGraph[Any]) -> None:
        builder.waiting_edges = holder  # type: ignore[assignment]

    return plant


# ── the codomain (DEC-40 §3.1; DEC-50 §3.5, §3.7, §3.11) ─────────────────────────────────


class Decision(enum.Enum):
    """A plain enum whose stored values are exact ``str``s — the admitted label form (DEC-38)."""

    GO = "a"
    STOP = "z"


def routed(
    hint: object, path_map: object, *, name: str = "route", parameter: object = dict
) -> Callable[[], StateGraph[Any]]:
    """Node ``s`` routes by ``name`` (hinted ``hint``) through ``path_map`` to ``a``/``b``/``c`` —
    its parameter annotated ``parameter`` once the substrate has read the router, which
    ``add_conditional_edges`` does by evaluating every annotation on it."""

    def build() -> StateGraph[Any]:
        builder = StateGraph(ParentState)
        for each in ("s", "a", "b", "c"):
            builder.add_node(each, node)
        builder.add_edge(START, "s")
        for each in ("a", "b", "c"):
            builder.add_edge(each, END)
        router = raising_router(name, hint)
        builder.add_conditional_edges("s", router, path_map)  # type: ignore[arg-type]
        router.__annotations__["state"] = parameter
        return builder

    return build


def routed_entry(
    hint: object, path_map: object, *, name: str = "route"
) -> Callable[[], StateGraph[Any]]:
    """A conditional entry routing by ``name`` through ``path_map`` to ``a``/``c``."""

    def build() -> StateGraph[Any]:
        builder = StateGraph(ParentState)
        for each in ("a", "c"):
            builder.add_node(each, node)
            builder.add_edge(each, END)
        builder.add_conditional_edges(START, raising_router(name, hint), path_map)  # type: ignore[arg-type]
        return builder

    return build


def destinations_graph(destinations: dict[str, str]) -> StateGraph[Any]:
    """Node ``a`` declares ``destinations={target: label}`` (rendered only by the substrate)."""
    builder = StateGraph(ParentState)
    builder.add_node("a", node, destinations=destinations)
    builder.add_node("c", node)
    builder.add_edge(START, "a")
    builder.add_edge("c", END)
    return builder


#: Hints of DEC-40 §3.1's walk: (id, hint, the ``path_map``'s labels, the codomain written).
CODOMAIN_HINTS: tuple[tuple[str, object, tuple[str, ...], tuple[str, ...] | None], ...] = (
    ("distinct", Literal["b", "a", "z"], ("a", "b"), ("a", "b", "z")),
    ("agreeing", Literal["b", "a"], ("a", "b"), None),
    ("agreeing-after-nfc", Literal[NFD_E, "a"], (NFC_E, "a"), None),
    # typing's own union and optional forms, deliberately — the walk dispatches on their class
    ("optional", Optional[Literal["a", "z"]], ("a", "b"), ("a", "z")),  # noqa: UP045
    ("union-of-literals", Union[Literal["a"], Literal["z"], None], ("a", "b"), ("a", "z")),  # noqa: PYI030, UP007
    ("pep604-union", Literal["a"] | Literal["z"] | None, ("a", "b"), ("a", "z")),  # noqa: PYI030
    ("annotated", Annotated[Literal["a", "z"], "doc"], ("a", "b"), ("a", "z")),
    ("annotated-member", Union[Annotated[Literal["z"], "doc"], None], ("a", "b"), ("z",)),  # noqa: UP007
    ("enum-member", Literal[Decision.GO, Decision.STOP], ("a", "b"), ("a", "z")),
    ("plain-str", str, ("a", "b"), None),
    ("nested-literal", list[Literal["z"]], ("a", "b"), None),
)

#: Hints the codomain rule gives no codomain, warned: (id, hint).
UNSPELLABLE_HINTS: tuple[tuple[str, object], ...] = (
    ("int-member", Literal[1, "a"]),
    ("lone-surrogate-member", Literal[SURROGATE_KEY, "a"]),
    ("mixed-union", Union[Literal["a", "b"], int]),  # noqa: UP007 - typing's own union class
)


# ── managed values (DEC-40 §3.4; DEC-46; DEC-50 §3.2–§3.4, §3.9) ──────────────────────────


def managed_graph(members: dict[Any, Any], name: str = "M") -> Callable[[], StateGraph[Any]]:
    """One node ``n``, START → n → END, over the state schema ``members``."""

    def build() -> StateGraph[Any]:
        return _wired(StateGraph(_state(name, members)))

    return build


class PrebuiltAgentState(TypedDict):
    """The prebuilt agent's shape: every ``create_react_agent`` graph carries this key."""

    messages: list[str]
    remaining_steps: NotRequired[RemainingSteps]


class PlainStepsState(TypedDict):
    """The negative vector: a plain channel that only shares the managed key's name."""

    messages: list[str]
    remaining_steps: int


class StockManagedState(TypedDict):
    """Both stock managers and a user one beside a plain key."""

    x: int
    remaining_steps: NotRequired[RemainingSteps]
    is_last_step: NotRequired[IsLastStep]
    budget: NotRequired[MANAGED_INT]


class KeylessState(TypedDict):
    """A state schema with no key at all."""


def keyless_graph() -> StateGraph[Any]:
    """A ``StateGraph`` over a keyless schema — no ``state`` member (DEC-43 §3.3)."""
    return _wired(StateGraph(KeylessState))


def bare_only_graph() -> StateGraph[Any]:
    """A schema whose only key is managed by a bare manager: the Σ the omission empties."""
    return _wired(StateGraph(_state("BareOnly", {"steps": NotRequired[MANAGED_BARE]})))


class _RemainingSub(ArmedInt):
    """A subclass of a user manager — ``V`` read off the base that names it."""


# DEC-46's instances: one raw key both ways (a builder ``compile()`` refuses, so builder path only).
def held_both_ways_by_node_schema(managed_in_state: bool) -> Callable[[], StateGraph[Any]]:
    """The state schema and a node's ``input_schema`` declare ``k`` the two ways."""

    def build() -> StateGraph[Any]:
        state = {"x": int, "k": MANAGED_INT if managed_in_state else int}
        other = {"k": int if managed_in_state else MANAGED_INT}
        builder: StateGraph[Any] = StateGraph(_state("Held", state))
        builder.add_node("n", node, input_schema=_state("NodeIn", other))
        builder.add_edge(START, "n")
        builder.add_edge("n", END)
        return builder

    return build


def held_both_ways_by_annotation(managed_in_state: bool) -> Callable[[], StateGraph[Any]]:
    """The state schema and a node function's own parameter annotation declare ``k``."""

    def build() -> StateGraph[Any]:
        members = {"x": int, "k": MANAGED_INT if managed_in_state else int}
        annotated = _state("Annotated", {"k": int if managed_in_state else MANAGED_INT})

        def annotated_node(state: Any) -> Any:
            raise _ran("annotated node body")

        # The annotation as an object, not the text this module's future import would leave.
        annotated_node.__annotations__ = {"state": annotated}
        builder: StateGraph[Any] = StateGraph(_state("Held", members))
        builder.add_node("n", annotated_node)
        builder.add_edge(START, "n")
        builder.add_edge("n", END)
        return builder

    return build


def held_both_ways_by_two_nodes(managed_first: bool) -> Callable[[], StateGraph[Any]]:
    """Two nodes' input schemas declare ``k`` the two ways; the state schema not at all."""

    def build() -> StateGraph[Any]:
        first = {"x": int, "k": MANAGED_INT if managed_first else int}
        second = {"k": int if managed_first else MANAGED_INT}
        builder = StateGraph(ParentState)
        builder.add_node("n", node, input_schema=_state("First", first))
        builder.add_node("m", node, input_schema=_state("Second", second))
        builder.add_edge(START, "n")
        builder.add_edge("n", "m")
        builder.add_edge("m", END)
        return builder

    return build


def held_both_ways_by_graph_schema(which: str) -> Callable[[], StateGraph[Any]]:
    """The graph's own ``input_schema`` or ``output_schema``, distinct from the state schema, is
    the plain side (LangGraph refuses a managed key there)."""

    def build() -> StateGraph[Any]:
        plain = _state("Plain", {"x": int, "k": int})
        keywords = {"input_schema": plain} if which == "input" else {"output_schema": plain}
        return _wired(StateGraph(_state("Held", {"x": int, "k": MANAGED_INT}), **keywords))

    return build


def held_both_ways_bare() -> StateGraph[Any]:
    """The shape with a bare manager: no ``V`` is read for it, so none is missing (DEC-46 §3.4)."""
    return held_both_ways_with({"k": MANAGED_BARE}, {"k": int})


def held_both_ways_reducer() -> StateGraph[Any]:
    """The shape whose plain side is a reducer channel: the channel's entry, reducer and all."""
    return held_both_ways_with({"k": ADDED}, {"k": MANAGED_INT})


def held_both_ways_with(state: dict[str, Any], node_schema: dict[str, Any]) -> StateGraph[Any]:
    builder: StateGraph[Any] = StateGraph(_state("Held", {"x": int, **state}))
    builder.add_node("n", node, input_schema=_state("NodeIn", node_schema))
    builder.add_edge(START, "n")
    builder.add_edge("n", END)
    return builder


def late_declaration(state: dict[str, Any], late: dict[str, Any]) -> Shape:
    """A declaration added after ``compile()``: node ``m`` with ``input_schema=late`` (DEC-46 §3.5)."""

    def build() -> StateGraph[Any]:
        return _wired(StateGraph(_state("Early", {"x": int, **state})))

    def plant(builder: StateGraph[Any]) -> None:
        builder.add_node("m", node, input_schema=_state("Late", late))
        builder.add_edge("n", "m")
        builder.add_edge("m", END)

    return Shape(build, plant, compile_first=True)


def two_raw_keys(
    channel_key: str, managed_key: str, *, one_schema: bool, managed_first: bool = False
) -> Callable[[], StateGraph[Any]]:
    """Two raw keys of one NFC form, one in each mapping — across schemas or within one."""

    def build() -> StateGraph[Any]:
        if one_schema:
            pairs = [(channel_key, int), (managed_key, MANAGED_INT)]
            if managed_first:
                pairs.reverse()
            return _wired(StateGraph(_state("One", {"x": int, **dict(pairs)})))
        builder: StateGraph[Any] = StateGraph(_state("Across", {"x": int, channel_key: int}))
        builder.add_node("n", node, input_schema=_state("NodeIn", {managed_key: MANAGED_INT}))
        builder.add_edge(START, "n")
        builder.add_edge("n", END)
        return builder

    return build


def send_router(name: str = "fan") -> Callable[..., Any]:
    """A ``Send``-hinted router (classified ``send``)."""
    return raising_router(name, list[Send])


class PairState(TypedDict):
    """The pair sources' state: one plain key and the prebuilt agent's managed one."""

    x: int
    remaining_steps: NotRequired[RemainingSteps]


#: The slots a pair source carries (DEC-45 §3.7's routed pair; IR-SPEC §5.3).
PAIR_SLOTS = ("managed", "barrier", "codomain")


def pair_source(slot: str, *, empty_router: bool) -> StateGraph[Any]:
    """A source carrying one derived 1.2 slot — a managed value, an all-of barrier into ``d`` or a
    distinct ``Literal`` codomain on ``d``'s router — and, with ``empty_router``, also a router on
    ``a`` with an empty ``path_map``, the shape to which DEC-45 adds a ``dynamic`` edge."""
    builder: StateGraph[Any] = StateGraph(PairState if slot == "managed" else ParentState)
    for name in ("a", "b", "c", "d"):
        builder.add_node(name, node)
    builder.add_edge(START, "a")
    builder.add_edge("a", "b")
    builder.add_edge("a", "c")
    if slot == "barrier":
        builder.add_edge(["b", "c"], "d")
    else:
        builder.add_edge("b", "d")
        builder.add_edge("c", "d")
    if slot == "codomain":
        router = raising_router("verdict", Literal["x", "y", "z"])
        builder.add_conditional_edges("d", router, {"x": END, "y": END})
    else:
        builder.add_edge("d", END)
    if empty_router:
        builder.add_conditional_edges("a", raising_router("open", None), {})
    return builder


# ── the registry the tests and the development-line measurement both read ───────────────


def _with_destinations(label: str) -> Callable[[], StateGraph[Any]]:
    return lambda: destinations_graph({"c": label})


def _steps(state: type) -> Callable[[], StateGraph[Any]]:
    return lambda: _wired(StateGraph(state))


#: Every shape a test reads on the development line's terms — by the digest of the document it
#: extracted to before EX-23, or by the refusal it raised there — keyed by a stable name.
SHAPES: dict[str, Shape] = {
    # the three slots
    "barriers": Shape(barrier_graph),
    "barrier-order": Shape(barrier_order_graph),
    "end-and-one-member-groups": Shape(end_only_group_graph),
    "plain-join": Shape(plain_join_graph),
    "empty-group-into-end": Shape(empty_group_graph(END)),
    "empty-group-into-a-node": Shape(empty_group_graph("c")),
    "prebuilt-agent-steps": Shape(_steps(PrebuiltAgentState)),
    "plain-steps-channel": Shape(_steps(PlainStepsState)),
    "stock-and-user-managers": Shape(_steps(StockManagedState)),
    "managed-subclass": Shape(managed_graph({"x": int, "m": Annotated[int, _RemainingSub]})),
    "bare-manager": Shape(managed_graph({"x": int, "m": MANAGED_BARE})),
    "keyless": Shape(keyless_graph),
    "bare-only": Shape(bare_only_graph),
    "codomain-distinct": Shape(routed(Literal["b", "a", "z"], {"a": "a", "b": "b"})),
    # DEC-50 §3.2: two managed keys of one NFC form, no channel
    "collision-one-manager": Shape(
        managed_graph(
            {"x": int, NFC_E: NotRequired[RemainingSteps], NFD_E: NotRequired[RemainingSteps]}
        )
    ),
    "collision-two-managers": Shape(
        managed_graph(
            {"x": int, NFC_E: NotRequired[RemainingSteps], NFD_E: NotRequired[IsLastStep]}
        )
    ),
    "collision-no-utf8": Shape(
        managed_graph(
            {
                "x": int,
                NFC_E + "\ud800": NotRequired[RemainingSteps],
                NFD_E + "\ud800": NotRequired[RemainingSteps],
            }
        )
    ),
    # DEC-50 §3.3: a managed key with no UTF-8 form
    "managed-no-utf8": Shape(managed_graph({"x": int, SURROGATE_KEY: NotRequired[RemainingSteps]})),
    # DEC-50 §3.4: a value parameter whose rendering has no UTF-8 form
    "value-parameter-no-utf8": Shape(
        managed_graph({"x": int, "m": Annotated[Any, ArmedUnspelled]})
    ),
    "value-parameter-member-no-utf8": Shape(
        managed_graph({"x": int, "m": Annotated[Any, ArmedUnspelledList]})
    ),
    # DEC-50 §3.5: the member and the label
    "member-no-utf8": Shape(routed(Literal[SURROGATE_KEY, "a"], {"a": "a", "c": "c"})),
    "member-no-utf8-empty-path-map": Shape(routed(Literal[SURROGATE_KEY, "a"], {})),
    "member-int": Shape(routed(Literal[1, "a"], {"a": "a", "c": "c"})),
    "member-mixed-union": Shape(
        routed(Union[Literal["a", "b"], int], {"a": "a", "c": "c"})  # noqa: UP007 - typing's own
    ),
    "label-no-utf8-router": Shape(routed(str, {SURROGATE_KEY: "a", "c": "c"})),
    "label-no-utf8-destinations": Shape(_with_destinations(SURROGATE_KEY)),
    "label-no-utf8-entry": Shape(routed_entry(None, {SURROGATE_KEY: "a", "go": "c"})),
    "label-entry-control": Shape(routed_entry(None, {"x": "a", "go": "c"})),
    "label-no-utf8-send": Shape(routed(list[Send], {SURROGATE_KEY: "c"})),
    "label-send-control": Shape(routed(list[Send], {"go": "c"})),
    # §6's classification still reads `Annotated` metadata, on its type alone (DEC-40 §4 (vi)):
    # `Send` there licenses `send`; a string there asks for the evaluation, which a parameter
    # annotation naming nothing degrades
    "annotated-send-metadata": Shape(routed(Annotated[str, Send], {"a": "a", "b": "b"})),
    "annotated-send-alias-metadata": Shape(
        routed(Annotated[str, list[Send]], {"a": "a", "b": "b"})
    ),
    "annotated-string-metadata-send": Shape(
        routed(Annotated[list[Send], "doc"], {"a": "a", "b": "b"}, parameter="Undefined")
    ),
    "annotated-string-metadata-literal": Shape(
        routed(Annotated[Literal["a", "b"], "doc"], {"a": "a", "b": "b"}, parameter="Undefined")
    ),
    # ... and a `Callable[...]` alias there as `get_args` read it: its return type, not its
    # parameter list
    "annotated-callable-send-metadata": Shape(
        routed(Annotated[str, typing.Callable[[], Send]], {"a": "a", "b": "b"})
    ),
    "annotated-abc-callable-send-metadata": Shape(
        routed(Annotated[str, Callable[[], Send]], {"a": "a", "b": "b"})
    ),
    "annotated-callable-parameter-send-metadata": Shape(
        routed(Annotated[str, Callable[[Send], int]], {"a": "a", "b": "b"})
    ),
    "annotated-callable-string-metadata-literal": Shape(
        routed(
            Annotated[Literal["a", "b"], typing.Callable[[], "X"]],  # noqa: F821
            {"a": "a", "b": "b"},
            parameter="Undefined",
        )
    ),
    # DEC-50 §3.6: groups planted by hand
    "group-member-names-no-node": Shape(_abc, plant_group((("a", "ghost"), "c"))),
    "group-target-names-no-node": Shape(_abc, plant_group((("a", "b"), "ghost"))),
    "end-group-member-names-no-node": Shape(_abc, plant_group((("a", "ghost"), END))),
    "empty-group-into-no-node": Shape(_abc, plant_group(((), "ghost"))),
    "group-start-member": Shape(_abc, plant_group(((START, "a"), "c"))),
    "group-end-member": Shape(_abc, plant_group(((END, "a"), "c"))),
    "group-start-target": Shape(_abc, plant_group((("a", "b"), START))),
    "group-int-member": Shape(_abc, plant_group((("a", 7), "c"))),
    "group-int-target": Shape(_abc, plant_group((("a", "b"), 7))),
    "group-no-utf8-member": Shape(_abc, plant_group((("a", "n\ud800"), "c"))),
    "group-frozenset-members": Shape(_abc, plant_group((frozenset({"a", "b"}), "c"))),
    "group-list": Shape(_abc, plant_holder([[("a", "b"), "c"]])),
    "group-of-one-item": Shape(_abc, plant_group((("a", "b"),))),
    "group-of-three-items": Shape(_abc, plant_group((("a", "b"), "c", "x"))),
    # DEC-50 §3.9: a managed key that is no str
    "managed-int-key": Shape(managed_graph({"x": int, 2: NotRequired[RemainingSteps]})),
    "control-x": Shape(managed_graph({"x": int})),
    # DEC-50 §3.10: a branch name with no UTF-8 form
    "branch-no-utf8": Shape(routed(None, {"a": "a", "c": "c"}, name="r\ud800")),
    "branch-no-utf8-targetless": Shape(routed(None, None, name="r\ud800")),
    "branch-no-utf8-send": Shape(routed(list[Send], {"c": "c"}, name="r\ud800")),
    "branch-no-utf8-entry": Shape(routed_entry(None, {"x": "a", "go": "c"}, name="r\ud800")),
    "branch-entry-control": Shape(routed_entry(None, {"x": "a", "go": "c"}, name="route_ok")),
    # DEC-46's instances: one raw key both ways — a builder `compile()` refuses
    "held-node-schema-managed-in-state": Shape(
        held_both_ways_by_node_schema(True), paths=("builder",)
    ),
    "held-node-schema-plain-in-state": Shape(
        held_both_ways_by_node_schema(False), paths=("builder",)
    ),
    "held-annotation-managed-in-state": Shape(
        held_both_ways_by_annotation(True), paths=("builder",)
    ),
    "held-annotation-plain-in-state": Shape(
        held_both_ways_by_annotation(False), paths=("builder",)
    ),
    "held-two-nodes-managed-first": Shape(held_both_ways_by_two_nodes(True), paths=("builder",)),
    "held-two-nodes-plain-first": Shape(held_both_ways_by_two_nodes(False), paths=("builder",)),
    "held-graph-input-schema": Shape(held_both_ways_by_graph_schema("input"), paths=("builder",)),
    "held-graph-output-schema": Shape(held_both_ways_by_graph_schema("output"), paths=("builder",)),
    "held-bare": Shape(held_both_ways_bare, paths=("builder",)),
    "held-reducer": Shape(held_both_ways_reducer, paths=("builder",)),
    "held-no-utf8": Shape(
        lambda: held_both_ways_with({SURROGATE_KEY: MANAGED_INT}, {SURROGATE_KEY: int}),
        paths=("builder",),
    ),
    # DEC-46's instances: a declaration added after `compile()`, every path
    "late-plain": late_declaration({"k": MANAGED_INT}, {"k": int}),
    "late-managed": late_declaration({"k": int}, {"k": MANAGED_INT}),
    "late-bare": late_declaration({"k": MANAGED_BARE}, {"k": int}),
    "late-reducer": late_declaration({"k": ADDED}, {"k": MANAGED_INT}),
    # DEC-46's second form: two raw keys of one NFC form, one in each mapping
    "two-keys-across-managed-nfd": Shape(two_raw_keys(NFC_E, NFD_E, one_schema=False)),
    "two-keys-across-managed-nfc": Shape(two_raw_keys(NFD_E, NFC_E, one_schema=False)),
    "two-keys-one-schema": Shape(two_raw_keys(NFC_E, NFD_E, one_schema=True)),
    "two-keys-one-schema-managed-first": Shape(
        two_raw_keys(NFC_E, NFD_E, one_schema=True, managed_first=True)
    ),
}
