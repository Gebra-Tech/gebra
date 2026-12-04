"""Routing declarations that are empty or unreadable — DEC-45 §3's forms, landed by EX-37.

A routing declaration reaches extraction at three sites: a ``.branches`` router, the conditional
entry (``branches[START]``) and a node's ``StateNodeSpec.ends`` (``destinations=``). DEC-45 rules
what each emits when its declaration is **empty** — an admitted type holding no member — or
**unreadable** — a holder of any other type:

* an empty router is read as ``ends is None`` is: ``{from, kind: dynamic, condition}`` and
  ``router-without-declared-targets`` (§3.1 (a)); an empty entry likewise contributes no ``entry``
  member and warns ``conditional-entry-without-path-map`` (§3.1 (b)); an empty node declaration is
  no declaration (§3.1 (c));
* a router's or the entry's unreadable ``ends`` is refused at the object boundary,
  ``construct-not-carried``, by its type alone (§3.2);
* at a node a dict keys view and a ``deque`` are read as a tuple is (§3.3 (d)), and any other holder
  is ``{from, kind: dynamic}`` with no ``condition`` and one ``routing-declaration-unreadable``
  (§3.3 (a)).

The first half of this module asserts the forms on DEC-45 §5's shapes, on the builder path and on
the compiled path where ``compile()`` accepts the shape. The second half is the tripwire box: every
holder ``tests/sample_workflows/sentinel_declarations.py`` defines, at every site that can hold it,
extracted inside the compiled path's guarded child (``tests/routing_declarations_tripwire.py``),
and pinned from the child's report.
"""

from __future__ import annotations

import json
import types
from collections import OrderedDict, deque
from typing import Any

import pytest
from langgraph.graph import END, START

from gebra import extract
from gebra.extraction import ExtractionError, ExtractionErrorReason, ExtractionWarningCode
from gebra.extraction.envelope import CrossCheck
from gebra.ir.canonical import canonical_bytes
from gebra.ir.models import ConditionalEdge, DynamicEdge, SendEdge
from gebra.naming import type_identity
from tests.drawing_gate import GateLedger
from tests.extraction.test_compiled import _run_guarded
from tests.sample_workflows import sentinel_declarations as sd
from tests.sample_workflows import sentinel_graph as sg

#: The first seven words of the compiled path's decline for a document carrying ``dynamic``.
DYNAMIC_DECLINE = "the document carries a `kind: dynamic` edge"


def _constructs(envelope: Any) -> list[str]:
    return [
        warning.detail["construct"]
        for warning in envelope.warnings
        if warning.code is ExtractionWarningCode.UNSUPPORTED_CONSTRUCT
    ]


def _unsupported(envelope: Any, construct: str) -> list[Any]:
    return [
        warning
        for warning in envelope.warnings
        if warning.code is ExtractionWarningCode.UNSUPPORTED_CONSTRUCT
        and warning.detail["construct"] == construct
    ]


def _divergences(envelope: Any) -> tuple[Any, ...]:
    found: tuple[Any, ...] = envelope.warnings_of(ExtractionWarningCode.BUILDER_COMPILED_DIVERGENCE)
    return found


def _check(envelope: Any) -> CrossCheck:
    """The compiled-path record of the cross-check (a compiled extraction always writes one)."""
    compiled = envelope.extracted_from.compiled
    assert compiled is not None
    check: CrossCheck | None = compiled.cross_check
    assert check is not None
    return check


def _default_not_requested(workflow: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    """A default extraction: not requested, and no gate entered for a drawing (DEC-47 item (k))."""
    with monkeypatch.context() as patched:
        ledger = GateLedger.armed(patched)
        envelope = extract(workflow)
    assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (1, 0, 0), ledger
    check = _check(envelope)
    assert (check.requested, check.performed, check.declined) == (False, False, None), check
    return envelope


def _from(envelope: Any, source: str) -> list[Any]:
    return [edge for edge in envelope.ir.edges if edge.from_ == source]


def _same_document(left: Any, right: Any) -> bool:
    return canonical_bytes(left.ir) == canonical_bytes(right.ir)


def _same_topology(compiled: Any, builder: Any) -> bool:
    """The compiled path's document is the builder path's but for the compiled-level ``runtime``."""
    return canonical_bytes(compiled.ir.model_copy(update={"runtime": None})) == canonical_bytes(
        builder.ir
    )


class _CopyReturns(dict[Any, Any]):
    """A ``path_map`` whose own ``copy()`` hands the substrate ``held``."""

    def __init__(self, held: object) -> None:
        super().__init__({"go": "b"})
        self._held = held

    def copy(self) -> Any:
        return self._held


# ── §3.1 (a): the empty router ────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("empty", [{}, []], ids=["dict", "list"])
def test_an_empty_path_map_is_read_as_no_path_map(empty: object) -> None:
    """DEC-45 §5 rows 1, 3–4: the document is the ``path_map``-less twin's, byte for byte.

    ``path_map={}`` and ``path_map=[]`` reach ``BranchSpec.ends`` as an exact ``{}``; the edge is
    the targetless form, ``ir_version`` ``"1.1"``, and the warning is the same construct as the
    twin's, its ``why`` naming the empty declaration by its shape and rendering neither the holder
    nor its type.
    """
    builder = sd.router_graph(empty)
    assert type(builder.branches["a"]["route"].ends) is dict
    assert builder.branches["a"]["route"].ends == {}

    envelope = extract(builder)
    twin = extract(sd.router_graph(None))

    assert _from(envelope, "a") == [DynamicEdge(kind="dynamic", **{"from": "a"}, condition="route")]
    assert envelope.ir.ir_version == "1.1"
    assert _same_document(envelope, twin)
    assert envelope.graph_version() == twin.graph_version()
    (warning,) = _unsupported(envelope, "router-without-declared-targets")
    (twin_warning,) = _unsupported(twin, "router-without-declared-targets")
    assert warning.detail["location"] == twin_warning.detail["location"]
    assert warning.detail["ir_partial"] is True
    assert warning.node == "a"
    why = warning.detail["why"]
    assert "empty" in why
    assert "non-empty `path_map`" in why
    assert "`Literal` return hint" in why
    for rendering in (type_identity(empty), "dict", "list", "{}", "[]"):
        assert rendering not in why


def test_the_twin_with_no_path_map_keeps_its_warning_text() -> None:
    """The ``ends is None`` router's message is unchanged: the extraction tutorial prints it."""
    (warning,) = _unsupported(extract(sd.router_graph(None)), "router-without-declared-targets")

    assert warning.message == (
        "router-without-declared-targets: the router declares no targets — no `path_map`, no "
        "`Literal` return hint, no `destinations=` — so which node runs next is decided at "
        "runtime; the edge records the router and its guard, and says nothing about targets "
        "(`kind: dynamic`)"
    )


def test_an_empty_path_map_beside_a_literal_hint_is_still_the_dynamic_edge() -> None:
    """DEC-45 §5 rows 2–4: the substrate does not read the hint beside ``{}``, and neither is it carried.

    With no ``path_map`` the hint gives the twin a ``conditional`` edge; beside the empty
    ``path_map`` the router's document carries the ``dynamic`` edge, and records no codomain.
    """
    route = sd.route_with_literal_hint()
    beside = extract(sd.router_graph({}, route=route))
    hinted_twin = extract(sd.router_graph(None, route=sd.route_with_literal_hint()))

    assert _from(beside, "a") == [DynamicEdge(kind="dynamic", **{"from": "a"}, condition="route")]
    assert beside.extracted_from.router_codomains == ()
    assert [type(edge) for edge in _from(hinted_twin, "a")] == [ConditionalEdge]
    assert not _same_document(beside, hinted_twin)
    assert _constructs(beside) == ["router-without-declared-targets"]


def test_a_hand_assigned_empty_ends_is_the_empty_router() -> None:
    """DEC-45 §5 row 3: a ``BranchSpec`` assigned by hand with ``ends={}`` — the same form."""
    builder = sd.router_graph({"b": "b"})
    sd.hand_assigned(builder, "a", {})

    envelope = extract(builder)

    assert _same_document(envelope, extract(sd.router_graph(None)))
    assert _constructs(envelope) == ["router-without-declared-targets"]


@pytest.mark.drawing_gate_tripwire
def test_the_compiled_path_declines_the_comparison_for_the_empty_router(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DEC-45 §3.5: a document carrying ``dynamic`` declines the drawing's comparison.

    Asked for (DEC-47): the record is requested, not performed, and declined with the reason the
    library gives every ``dynamic`` source; no divergence is warned. Asked or not, the IR and the
    warning are the builder path's.
    """
    builder = sd.router_graph({})
    asked = extract(builder.compile(), cross_check=True)
    default = _default_not_requested(sd.router_graph({}).compile(), monkeypatch)

    check = _check(asked)
    assert (check.requested, check.performed) == (True, False)
    assert check.declined is not None
    assert check.declined.startswith(DYNAMIC_DECLINE)
    assert "(a)" in check.declined
    assert _divergences(asked) == ()
    for envelope in (asked, default):
        assert _same_topology(envelope, extract(builder))
        assert _constructs(envelope) == ["router-without-declared-targets"]


# ── §3.1 (b): the empty conditional entry ─────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "path_map",
    [{}, [], "literal"],
    ids=["dict", "list", "dict-beside-literal-hint"],
)
def test_an_empty_entry_contributes_no_entry_member_and_warns(path_map: object) -> None:
    """DEC-45 §5 row 6: ``entry: []`` — the ``ends is None`` entry's bytes — and the warning added."""
    if path_map == "literal":
        builder = sd.entry_graph({}, route=sd.route_with_literal_hint())
    else:
        builder = sd.entry_graph(path_map)

    envelope = extract(builder)
    twin = extract(sd.entry_graph(None))

    assert envelope.ir.entry == ()
    assert _same_document(envelope, twin)
    (warning,) = _unsupported(envelope, "conditional-entry-without-path-map")
    branch = "route" if path_map == "literal" else "route_entry"
    assert warning.detail["location"] == {"branch": branch, "source": START}
    assert warning.detail["ir_partial"] is True
    why = warning.detail["why"]
    assert "empty" in why
    for rendering in ("builtins:dict", "dict", "list", "{}", "[]"):
        assert rendering not in why


def test_an_empty_entry_beside_a_plain_start_edge_warns_as_the_none_entry_does() -> None:
    """DEC-45 §5 row 7: ``entry`` is the plain edge's node, and the warning is added."""
    envelope = extract(sd.entry_graph({}, plain_start=True))
    twin = extract(sd.entry_graph(None, plain_start=True))

    assert envelope.ir.entry == "b"
    assert _same_document(envelope, twin)
    assert _constructs(envelope) == _constructs(twin) == ["conditional-entry-without-path-map"]


@pytest.mark.drawing_gate_tripwire
def test_the_compiled_path_keeps_the_divergence_for_the_empty_entry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DEC-45 §3.5: no ``dynamic`` edge, so the comparison runs and warns ``finish_only_in_builder``."""
    asked = extract(sd.entry_graph({}).compile(), cross_check=True)
    default = _default_not_requested(sd.entry_graph({}).compile(), monkeypatch)

    check = _check(asked)
    assert (check.requested, check.performed, check.declined) == (True, True, None)
    (divergence,) = _divergences(asked)
    assert "finish_only_in_builder" in divergence.detail["delta"]
    for envelope in (asked, default):
        assert envelope.ir.entry == ()
        assert _constructs(envelope) == ["conditional-entry-without-path-map"]


# ── §3.2: an unread router or entry declaration is refused ─────────────────────────────────────────


def _proxy_copy(held: dict[str, str]) -> _CopyReturns:
    return _CopyReturns(types.MappingProxyType(held))


@pytest.mark.parametrize(
    ("site", "make"),
    [
        ("router", lambda: sd.router_graph(_proxy_copy({"b": "b", "c": "c"}))),
        ("router-empty", lambda: sd.router_graph(_proxy_copy({}))),
        ("entry", lambda: sd.entry_graph(_proxy_copy({"b": "b", "c": "c"}))),
        ("entry-plain-start", lambda: sd.entry_graph(_proxy_copy({"b": "b"}), plain_start=True)),
    ],
    ids=["router", "router-empty", "entry", "entry-beside-a-plain-start"],
)
@pytest.mark.parametrize("path", ["builder", "compiled"])
def test_a_router_or_entry_declaration_of_an_unread_type_is_refused(
    site: str, make: Any, path: str
) -> None:
    """DEC-45 §5 rows 8, 20: a ``path_map`` whose own ``copy()`` returns a ``MappingProxyType``.

    ``compile()`` accepts each, and both paths refuse alike (the builder reading refuses before
    any drawing): ``construct-not-carried``, the message naming the router, the holder's type and
    the ``dict`` remedy — empty or not.
    """
    builder = make()
    workflow = builder.compile() if path == "compiled" else builder

    with pytest.raises(ExtractionError) as caught:
        extract(workflow)

    assert caught.value.reason is ExtractionErrorReason.CONSTRUCT_NOT_CARRIED
    message = str(caught.value)
    assert "builtins:mappingproxy" in message
    assert "pass the targets as a dict `path_map`" in message
    assert (
        "router 'route' on node 'a'" if site.startswith("router") else "entry router 'route_entry'"
    ) in message


@pytest.mark.parametrize(
    ("ends", "compiles"),
    [(("b", "c"), False), (types.MappingProxyType({"b": "b", "c": "c"}), True)],
    ids=["tuple", "mappingproxy"],
)
def test_a_hand_assigned_branch_spec_of_an_unread_type_is_refused(
    ends: object, compiles: bool
) -> None:
    """DEC-45 §5 row 9: ``compile()`` refuses the ``tuple``; the builder reading refuses both."""
    builder = sd.router_graph({"b": "b"})
    sd.hand_assigned(builder, "a", ends)

    with pytest.raises(ExtractionError) as caught:
        extract(builder)

    assert caught.value.reason is ExtractionErrorReason.CONSTRUCT_NOT_CARRIED
    assert type_identity(ends) in str(caught.value)
    if compiles:
        compiled = sd.router_graph({"b": "b"})
        sd.hand_assigned(compiled, "a", types.MappingProxyType({"b": "b", "c": "c"}))
        with pytest.raises(ExtractionError) as again:
            extract(compiled.compile())
        assert again.value.reason is ExtractionErrorReason.CONSTRUCT_NOT_CARRIED
    else:
        with pytest.raises(AttributeError):
            builder.compile()


# ── §3.1 (c), §3.3: a node's declaration ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "destinations",
    [{}, (), [], deque(), {}.keys(), "literal-command"],
    ids=["dict", "tuple", "list", "deque", "keys-view", "dict-beside-command-literal"],
)
def test_an_empty_node_declaration_is_no_declaration(destinations: object) -> None:
    """DEC-45 §5 rows 11, 23, 32: no edge, no warning — the document of a node with none.

    ``0.2.0`` warned an empty keys view or ``deque`` unreadable; both are admitted types now, and an
    admitted type holding no member is no declaration. An empty ``destinations=`` beside a
    ``Command[Literal[...]]`` hint replaces the hint's tuple in the substrate.
    """
    if destinations == "literal-command":
        builder = sd.node_graph({}, function=sd.literal_command_node())
        assert builder.nodes["a"].ends == {}
    else:
        builder = sd.node_graph(destinations)

    envelope = extract(builder)

    assert _from(envelope, "a") == []
    assert _constructs(envelope) == []
    assert _same_document(envelope, extract(sd.node_graph(None)))


def _unread_node_holders() -> list[tuple[str, Any]]:
    return [
        ("mappingproxy", types.MappingProxyType({"b": "b", "c": "c"})),
        ("empty-mappingproxy", types.MappingProxyType({})),
        ("values-view", {"x": "b", "y": "c"}.values()),
        ("empty-values-view", {}.values()),
        ("items-view", {"b": "b"}.items()),
        ("str", "bc"),
        ("empty-str", ""),
        ("recording-mapping", sg.RecordingMapping({"b": "b", "c": "c"})),
    ]


@pytest.mark.parametrize(
    ("label", "holder"), _unread_node_holders(), ids=[label for label, _ in _unread_node_holders()]
)
def test_a_node_declaration_of_an_unread_type_is_a_dynamic_edge(label: str, holder: object) -> None:
    """DEC-45 §5 rows 12–13, 23: ``{from, kind: dynamic}``, no ``condition``, one warning.

    Empty or not: an unread holder cannot be told empty without a read extraction does not make.
    The warning names the node by its id and the holder's type, through ``type``'s own
    descriptors, with the one reason true of every holder — its type is not one this build reads.
    """
    envelope = extract(sd.node_graph(holder))

    assert _from(envelope, "a") == [DynamicEdge(kind="dynamic", **{"from": "a"})]
    assert envelope.ir.ir_version == "1.1"
    (warning,) = _unsupported(envelope, "routing-declaration-unreadable")
    assert _constructs(envelope) == ["routing-declaration-unreadable"]
    assert warning.detail["location"] == {"node": "a"}
    assert warning.detail["ir_partial"] is True
    assert warning.node == "a"
    why = warning.detail["why"]
    assert type_identity(holder) in why
    assert "not a type this build reads" in why
    assert "run its own code" not in why
    canonical = json.loads(canonical_bytes(envelope.ir))
    assert {"from": "a", "kind": "dynamic"} in canonical["edges"]


@pytest.mark.drawing_gate_tripwire
def test_the_compiled_path_declines_the_comparison_for_an_unread_node_declaration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DEC-45 §3.5: the node's ``dynamic`` edge declines the comparison; asked or not, one IR."""
    holder = types.MappingProxyType({"b": "b", "c": "c"})
    asked = extract(sd.node_graph(holder).compile(), cross_check=True)
    default = _default_not_requested(
        sd.node_graph(types.MappingProxyType({"b": "b", "c": "c"})).compile(), monkeypatch
    )

    check = _check(asked)
    assert (check.requested, check.performed) == (True, False)
    assert check.declined is not None
    assert check.declined.startswith(DYNAMIC_DECLINE)
    assert _divergences(asked) == ()
    builder_side = extract(sd.node_graph(holder))
    for envelope in (asked, default):
        assert _same_topology(envelope, builder_side)
        assert _constructs(envelope) == ["routing-declaration-unreadable"]


def _ordered_view(*names: str) -> Any:
    held: OrderedDict[str, str] = OrderedDict((name, "go") for name in names)
    held.move_to_end(names[0])
    return held.keys()


class _SubDeque(deque[Any]):
    """A plain ``deque`` subclass — read by what it stores."""


def _read_node_holders(names: tuple[str, ...]) -> list[tuple[str, Any]]:
    return [
        ("keys-view", dict.fromkeys(names, "go").keys()),
        ("ordered-dict-view", _ordered_view(*names)),
        ("mappingproxy-keys", types.MappingProxyType(dict.fromkeys(names, "go")).keys()),
        ("deque", deque(names)),
        ("deque-subclass", _SubDeque(names)),
    ]


@pytest.mark.parametrize("hint", ["command", "send"])
@pytest.mark.parametrize("order", [("c", "b"), ("b", "c")], ids=["c-b", "b-c"])
def test_a_node_keys_view_or_deque_is_read_as_its_tuple_twin(
    hint: str, order: tuple[str, str]
) -> None:
    """DEC-45 §5 row 32: byte-identical to the tuple twin, with a ``Command`` and a ``list[Send]`` hint.

    A keys view, an ``OrderedDict``'s view whose order differs from its dict's,
    ``MappingProxyType(d).keys()``, a ``deque`` and a ``deque`` subclass; the tuple twin in either
    order gives one document.
    """
    function = sd.command_node if hint == "command" else sd.send_node
    twin = extract(sd.node_graph(("b", "c"), function=function()))
    if hint == "command":
        assert _from(twin, "a") == [
            ConditionalEdge.model_validate(
                {"kind": "conditional", "from": "a", "path_map": {"b": "b", "c": "c"}}
            )
        ]
    else:
        assert sorted(edge.to for edge in _from(twin, "a") if isinstance(edge, SendEdge)) == [
            "b",
            "c",
        ]

    for label, holder in _read_node_holders(order):
        envelope = extract(sd.node_graph(holder, function=function()))
        assert _same_document(envelope, twin), label
        assert envelope.graph_version() == twin.graph_version(), label
        assert _constructs(envelope) == [], label


@pytest.mark.drawing_gate_tripwire
def test_the_compiled_path_compares_a_read_keys_view_or_deque_as_its_tuple_twin() -> None:
    """DEC-45 §5 row 32: asked for, no divergence where the tuple twin has none; empty ones warn one."""
    for label, holder in _read_node_holders(("c", "b")):
        asked = extract(sd.node_graph(holder).compile(), cross_check=True)
        check = _check(asked)
        assert (check.requested, check.performed) == (True, True), label
        assert _divergences(asked) == (), label
    for label, empty in (("keys-view", {}.keys()), ("deque", deque()), ("tuple", ())):
        asked = extract(sd.node_graph(empty).compile(), cross_check=True)
        assert _check(asked).performed is True, label
        assert len(_divergences(asked)) == 1, label


@pytest.mark.parametrize(
    ("label", "holder", "reason"),
    [
        (
            "enum-keys-view",
            lambda: {sg.RecordingDecision.TOOL: "go"}.keys(),
            "unrepresentable-node-id",
        ),
        ("enum-deque", lambda: deque([sg.RecordingDecision.TOOL]), "unrepresentable-node-id"),
        ("int-deque", lambda: deque([1]), "construct-not-carried"),
        ("int-keys-view", lambda: {1: "x"}.keys(), "construct-not-carried"),
    ],
    ids=["enum-keys-view", "enum-deque", "int-deque", "int-keys-view"],
)
def test_a_keys_view_or_deque_is_refused_where_its_tuple_twin_is(
    label: str, holder: Any, reason: str
) -> None:
    """DEC-45 §3.3 (d), §5 row 39: the members take the tuple's path, its refusals included."""
    twin_members = tuple(holder())
    with pytest.raises(ExtractionError) as caught:
        extract(sd.node_graph(holder()))
    with pytest.raises(ExtractionError) as twin:
        extract(sd.node_graph(twin_members))

    assert caught.value.reason.value == twin.value.reason.value == reason


def test_a_deque_of_two_names_with_one_nfc_form_is_refused_as_its_tuple_twin() -> None:
    """DEC-45 §5 row 39: a ``deque`` of the NFC and the NFD form of one name — ``label-collision``."""
    composed, decomposed = "é", "é"
    with pytest.raises(ExtractionError) as caught:
        extract(sd.node_graph(deque([composed, decomposed])))

    assert caught.value.reason is ExtractionErrorReason.LABEL_COLLISION


# ── the tripwires, in the compiled path's guarded child ─────────────────────────────────────────────

_TAG = "DEC45-REPORT "
_PRELUDE = "import tests.routing_declarations_tripwire as dec45\ndec45_prepared = dec45.prepare()\n"
_PROBE = (
    "import json as _json\n"
    "_dec45_counters = {'gates': _gate_inside, 'builderless_gates': _gate_outside, "
    "'drawings': _drawings, 'get_graph': _get_graphs}\n"
    f"print({_TAG!r} + _json.dumps(dec45.run(dec45_prepared, _dec45_counters)))\n"
)


@pytest.fixture(scope="module")
def report() -> dict[str, Any]:
    """The guarded child's report: its own assertions held and nothing tripped its guard."""
    result = _run_guarded(_PROBE, _PRELUDE)

    assert result.returncode == 0, result.stderr[-6000:]
    assert "WA07-TRIP" not in result.stderr, result.stderr[-6000:]
    lines = result.stdout.splitlines()
    tagged = [line for line in lines if line.startswith(_TAG)]
    assert len(tagged) == 1, result.stdout[-2000:]
    assert lines[-1] == "[]", lines[-1]
    found: dict[str, Any] = json.loads(tagged[0][len(_TAG) :])
    return found


#: The shapes the child compiles, by name — every shape `compile()` accepts on the three pinned
#: langgraph lines but the generator, whose body `compile()` runs when it iterates it; `compile()`
#: refuses the rest (a router or entry holder with no `values()`, which `validate()` calls; a node
#: target that names no node).
COMPILED = frozenset(
    {
        *(f"dec45-node-{kind}" for kind in (*sd.NODE_READ, *sd.NODE_EMPTY, *sd.NODE_END)),
        *(f"dec45-node-{kind}" for kind in sd.NODE_UNREAD if kind not in sd.BUILDER_ONLY_AT_A_NODE),
        *(f"dec45-{site}-{kind}" for site in ("router", "entry") for kind in sd.BRANCH_READ),
        *(
            f"dec45-{site}-{kind}"
            for site in ("router", "entry")
            for kind in ("recording-mapping", "proxy-over-recording-mapping")
        ),
    }
)

#: What LangGraph's drawing does to a recording key equal to ``END`` (EX-28's residue, DEC-45 §4):
#: the key stays the static write's channel object for every ``destinations=``, and the drawing
#: compares and hashes it — each call made from LangGraph's drawing module. Measured on a direct
#: ``get_graph()`` (:func:`test_the_drawing_compares_and_hashes_an_end_key`); an extraction that
#: asks for the cross-check reaches it through the gate, which declines that drawing
#: (:data:`END_KEY_DECLINE`), so no extraction records it.
END_RESIDUE = frozenset(
    {
        "EndKey.__eq__ from langgraph.pregel._draw",
        "EndKey.__ne__ from langgraph.pregel._draw",
        "EndKey.__hash__ from langgraph.pregel._draw",
    }
)
#: The drawing also sorts the key: it runs ``__lt__`` or ``__gt__`` from the same module, which one
#: (or both) depending on the process's string-hash seed — at least one on every seed 0-11
#: measured on the library's environment and cells 1-3.
END_ORDERING = frozenset(
    {"EndKey.__lt__ from langgraph.pregel._draw", "EndKey.__gt__ from langgraph.pregel._draw"}
)

#: The opening words of the gate's decline for a write to a channel named by such a key (EX-35).
END_KEY_DECLINE = "the compiled graph writes, at the node 'a', to a channel named by a tests:EndKey"


def test_the_tripwire_child_extracted_every_shape_on_every_path_it_takes(
    report: dict[str, Any],
) -> None:
    """Every shape is in the report, and the compiled path ran on exactly the shapes :data:`COMPILED` names."""
    assert set(report) == {*sd.EXTRACTABLE_SHAPES, *sd.REFUSED_SHAPES}
    assert {name for name, row in report.items() if row["compile"] == "accepted"} == COMPILED
    for name, row in report.items():
        assert ("default" in row) is (name in COMPILED), name
        assert ("asked" in row) is (name in COMPILED), name


def test_no_extraction_runs_a_method_of_a_holder_a_member_or_a_metaclass(
    report: dict[str, Any],
) -> None:
    """The tripwire box: zero records across ``extract()`` and ``graph_version()``, refusing or not.

    The ledger was emptied after the builds and after ``compile()``, and before each extraction.
    EX-28's residue — a recording key equal to ``END`` in a keys view, a ``deque`` or a tuple,
    whose ``__eq__``, ``__ne__`` and ``__hash__`` LangGraph's drawing runs (:data:`END_RESIDUE`) —
    is reached on no extraction: by default no drawing is taken, and asked, the gate declines that
    drawing with its own reason before any call.
    """
    for name, row in report.items():
        for path in ("builder", "default", "asked"):
            if path in row:
                assert row[path]["records"] == [], (name, path, row[path]["records"])
                assert row[path]["tripped"] == [], (name, path, row[path]["tripped"])
    for kind in sd.NODE_END:
        declined = report[f"dec45-node-{kind}"]["asked"]["cross_check"][2]
        assert declined is not None and declined.startswith(END_KEY_DECLINE), (kind, declined)


def test_the_compiled_extractions_ask_for_the_drawing_only_when_asked(
    report: dict[str, Any],
) -> None:
    """DEC-47 §4 item (k), counted in the child: by default no gate is entered and no drawing taken;
    asked, each compiled extraction that produces a document enters the gate for its drawing once
    and records the request — and one the builder reading refuses enters no gate either way."""
    for name in COMPILED:
        default, asked = report[name]["default"], report[name]["asked"]
        if name in sd.REFUSED_SHAPES:
            for found in (default, asked):
                assert found["outcome"] == "refused", name
                assert set(found["counts"].values()) == {0}, (name, found["counts"])
            continue
        assert default["counts"]["gates"] == 0, name
        assert default["counts"]["drawings"] == 0, name
        assert default["counts"]["get_graph"] == 0, name
        assert default["cross_check"] == [False, False, None], name
        assert asked["counts"]["gates"] == 1, name
        requested, performed, declined = asked["cross_check"]
        assert requested is True, name
        assert performed is (declined is None), name
        gate_declined = declined is not None and not declined.startswith(DYNAMIC_DECLINE)
        assert asked["counts"]["drawings"] == (0 if gate_declined else 1), name


def _document(row: dict[str, Any]) -> tuple[Any, ...]:
    return (
        row["ir_version"],
        row["edges"],
        row["entry"],
        [w for w in row["warnings"] if w[0] != "builder-compiled-divergence"],
    )


def test_each_shape_extracts_to_or_is_refused_with_its_ruled_form(report: dict[str, Any]) -> None:
    """DEC-45 §3's form per shape, on every path the shape takes, asked or not."""
    for name, row in report.items():
        site, kind = sd.EXTRACTABLE_SHAPES.get(name) or sd.REFUSED_SHAPES[name][:2]
        paths = [row[path] for path in ("builder", "default", "asked") if path in row]
        if name in sd.REFUSED_SHAPES:
            reason = sd.REFUSED_SHAPES[name][2]
            for found in paths:
                assert (found["outcome"], found["reason"]) == ("refused", reason), name
                if reason == "construct-not-carried":
                    assert type_identity(sd.holder(kind)) in found["message"], name
                    assert "pass the targets as a dict `path_map`" in found["message"], name
                    where = (
                        "router 'route' on node 'a'"
                        if site == "router"
                        else "entry router 'route_entry'"
                    )
                    assert where in found["message"], name
            continue
        documents = {json.dumps(_document(found)) for found in paths}
        assert len(documents) == 1, (name, documents)
        found = paths[0]
        assert found["outcome"] == "extracted", name
        constructs = [w[1] for w in found["warnings"] if w[0] == "unsupported-construct"]
        from_a = [edge for edge in found["edges"] if edge["from"] == "a"]
        if site == "node" and kind in sd.NODE_UNREAD:
            assert from_a == [{"kind": "dynamic", "from": "a"}], name
            assert constructs == ["routing-declaration-unreadable"], name
            (why,) = [w[2] for w in found["warnings"] if w[1] == "routing-declaration-unreadable"]
            assert type_identity(sd.holder(kind)) in why, name
        elif site == "node" and kind in sd.NODE_EMPTY:
            assert from_a == [] and constructs == [], name
        elif site == "node" and kind in sd.NODE_READ:
            assert from_a == [
                {"kind": "conditional", "from": "a", "path_map": {"b": "b", "c": "c"}}
            ], name
            assert constructs == [], name
        elif site == "node":  # a key equal to END, read as its tuple twin is
            assert [edge["kind"] for edge in from_a] == ["conditional"], name
            assert constructs == [], name
        elif site == "router" and sd.BRANCH_READ[kind] is None:
            assert from_a == [{"kind": "dynamic", "from": "a", "condition": "route"}], name
            assert constructs == ["router-without-declared-targets"], name
        elif site == "router":
            assert from_a == [
                {
                    "kind": "conditional",
                    "from": "a",
                    "condition": "route",
                    "path_map": {"b": "b", "c": "c"},
                }
            ], name
        elif sd.BRANCH_READ[kind] is None:
            assert found["entry"] == [] and constructs == ["conditional-entry-without-path-map"], (
                name
            )
        else:
            assert found["entry"] == ["b", "c"] and constructs == [], name


def test_the_compiled_path_declines_exactly_the_documents_carrying_dynamic(
    report: dict[str, Any],
) -> None:
    """DEC-45 §3.5: the asked comparison is declined for a ``dynamic``-carrying document alone,
    with one reason true of every source it names; the rule that declines it is unchanged."""
    for name in COMPILED - set(sd.REFUSED_SHAPES):
        asked = report[name]["asked"]
        dynamic = [edge["from"] for edge in asked["edges"] if edge["kind"] == "dynamic"]
        declined = asked["cross_check"][2]
        if dynamic:
            assert declined is not None and declined.startswith(DYNAMIC_DECLINE), name
            assert f"({', '.join(sorted(dynamic))})" in declined, name
        elif name not in {f"dec45-node-{kind}" for kind in sd.NODE_END}:
            assert declined is None, name


def test_a_lying_deque_adds_one_divergence_when_the_cross_check_is_asked(
    report: dict[str, Any],
) -> None:
    """DEC-45 §3.4: a ``deque`` subclass whose own methods say empty is read by what it stores, so
    LangGraph's validation and drawing, which follow its methods, disagree with the extracted
    declaration — one ``builder-compiled-divergence``, asked for the cross-check, none by default."""
    row = report["dec45-node-lying-deque"]
    divergences = [w for w in row["asked"]["warnings"] if w[0] == "builder-compiled-divergence"]
    assert len(divergences) == 1, row["asked"]["warnings"]
    assert [w for w in row["default"]["warnings"] if w[0] == "builder-compiled-divergence"] == []


def test_the_drawing_compares_and_hashes_an_end_key() -> None:
    """EX-28's residue, pinned with its reads and their module (DEC-45 §4): LangGraph's own drawing
    of the compiled graph — called here directly, outside any extraction — runs a recording
    ``END`` key's ``__eq__``, ``__ne__`` and ``__hash__`` from ``langgraph.pregel._draw``, and its
    ``__lt__`` or ``__gt__`` (the hash seed decides which), whatever holds the key; the extraction asked for the cross-check declines that drawing at its gate
    (:func:`test_no_extraction_runs_a_method_of_a_holder_a_member_or_a_metaclass`)."""
    for kind in sd.NODE_END:
        compiled = sd.at_site("node", kind).compile()
        assert compiled.checkpointer is None
        assert all(getattr(node, "cache_policy", None) is None for node in compiled.nodes.values())
        sg.LABEL_READS.clear()
        tripped = (len(sg.TRIPPED), len(sd.TRIPPED))
        compiled.get_graph(xray=True)
        drawn = set(sg.LABEL_READS)
        sg.LABEL_READS.clear()
        assert (len(sg.TRIPPED), len(sd.TRIPPED)) == tripped, (kind, sg.TRIPPED, sd.TRIPPED)
        assert drawn - END_ORDERING == END_RESIDUE, (kind, drawn)
        assert drawn & END_ORDERING, (kind, drawn)


def test_the_shapes_join_the_builder_paths_fixture_tables() -> None:
    """Every shape joins ``EXTRACTABLE_BUILDERS`` or ``REFUSED_BUILDERS``, so the builder path's own
    guarded child extracts it too, under its ledgers."""
    assert set(sd.EXTRACTABLE_SHAPES) <= set(sg.EXTRACTABLE_BUILDERS)
    assert set(sd.REFUSED_SHAPES) <= set(sg.REFUSED_BUILDERS)


# ── in-process twins and controls ────────────────────────────────────────────────────────────────


def test_every_recording_class_the_fixtures_define_has_a_control_per_hook() -> None:
    """The controls below are generated from each recording class's own namespace; this pins that
    every class the fixture module defines is among them (but the metaclass, whose hooks are fired
    on its two classes, and the ``path_map`` helper, which records nothing) and that every
    function or property each defines has its control."""
    defined = {
        value
        for value in vars(sd).values()
        if isinstance(value, type) and type.__dict__["__module__"].__get__(value) == sd.__name__
    }
    assert defined - {sd.RecordingMeta, sd._CopyReturns} == set(sd.CONTROL_FACTORIES)
    controlled = {entry for entry, _, _ in sd.RECORDER_CONTROLS}
    for cls in sd.CONTROL_FACTORIES:
        hooks = sd.recording_hooks(cls)
        assert hooks, cls
        for hook in hooks:
            assert f"{cls.__name__}.{hook}" in controlled, (cls, hook)
    for hook in sd.recording_hooks(sd.RecordingMeta):
        assert f"PlainHolder<meta>.{hook}" in controlled, hook
    sg.LABEL_READS.clear()


@pytest.mark.parametrize(
    ("entry", "factory", "operation"),
    sd.RECORDER_CONTROLS,
    ids=[entry for entry, _, _ in sd.RECORDER_CONTROLS],
)
def test_every_recorder_the_declaration_fixtures_use_does_record(
    entry: str, factory: Any, operation: Any
) -> None:
    """Armed controls: each hook writes the ledger when its operation runs."""
    held = factory()
    sg.LABEL_READS.clear()

    operation(held)

    assert any(record.startswith(entry) for record in sg.LABEL_READS), sg.LABEL_READS


def test_an_unread_node_declaration_evaluates_no_return_annotation() -> None:
    """DEC-45 §3.4: the unreadable path reads no return hint — a recording string annotation stays
    unevaluated; its readable twin evaluates it (the control)."""
    # LangGraph's `add_node` evaluates the annotation itself while building, so each graph is
    # built before the ledger is emptied.
    unread_graph = sd.node_graph(sd.PlainHolder(("b", "c")), function=sd.stringly_node())
    readable_graph = sd.node_graph(("b", "c"), function=sd.stringly_node())
    sg.LABEL_READS.clear()
    extract(unread_graph)
    unread = list(sg.LABEL_READS)
    sg.LABEL_READS.clear()
    extract(readable_graph)
    readable = list(sg.LABEL_READS)
    sg.LABEL_READS.clear()

    assert unread == []
    assert "string-annotation-evaluated" in readable


def test_a_recording_name_node_with_an_unread_declaration_records_what_its_twin_does() -> None:
    """DEC-45 §3.4: the unreadable path renders no node name — a ``RecordingName`` node records
    exactly what its twin without ``destinations=`` records."""
    name = sg.RecordingName("a")
    unread = sd.node_graph(sd.PlainHolder(("b", "c")), name=name)
    twin = sd.node_graph(None, name=sg.RecordingName("a"))
    sg.LABEL_READS.clear()
    envelope = extract(unread)
    unread_records = sorted(sg.LABEL_READS)
    sg.LABEL_READS.clear()
    extract(twin)
    twin_records = sorted(sg.LABEL_READS)
    sg.LABEL_READS.clear()

    assert _from(envelope, "a") == [DynamicEdge(kind="dynamic", **{"from": "a"})]
    assert unread_records == twin_records


def _renamed_branch(builder: Any, source: str, new_source: Any, new_name: Any) -> None:
    (name,) = list(builder.branches[source])
    spec = builder.branches[source].pop(name)
    if new_source is not source:
        del builder.branches[source]
        builder.nodes[new_source] = builder.nodes.pop(source)
    builder.branches[new_source][new_name] = spec


@pytest.mark.parametrize("site", ["router", "entry"])
def test_a_recording_branch_name_with_an_unread_declaration_records_nothing_its_twin_does_not(
    site: str,
) -> None:
    """DEC-45 §3.4: the refusal adds no read of a name — its message carries the prefix every router
    renders — so a ``RecordingName`` branch (and, at a router, source) records no call its twin with
    a one-entry ``dict`` does not."""

    def make(path_map: object) -> Any:
        if site == "router":
            builder = sd.router_graph(path_map)
            _renamed_branch(builder, "a", sg.RecordingName("a"), sg.RecordingName("route"))
        else:
            builder = sd.entry_graph(path_map)
            _renamed_branch(builder, START, START, sg.RecordingName("route_entry"))
        return builder

    unread = make(_CopyReturns(sd.PlainHolder(("b",))))
    twin = make({"go": "b"})
    sg.LABEL_READS.clear()
    with pytest.raises(ExtractionError) as caught:
        extract(unread)
    unread_records = set(sg.LABEL_READS)
    sg.LABEL_READS.clear()
    extract(twin)
    twin_records = set(sg.LABEL_READS)
    sg.LABEL_READS.clear()

    assert caught.value.reason is ExtractionErrorReason.CONSTRUCT_NOT_CARRIED
    assert unread_records <= twin_records, unread_records - twin_records


def test_an_end_key_records_nothing_on_the_builder_path_and_by_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The control for :data:`END_RESIDUE`: the same holders, the drawing not taken, record nothing."""
    for kind in sd.NODE_END:
        builder = sd.at_site("node", kind)
        compiled = sd.at_site("node", kind).compile()
        sg.LABEL_READS.clear()
        extract(builder)
        _default_not_requested(compiled, monkeypatch)
        assert sg.LABEL_READS == [], (kind, sg.LABEL_READS)


def test_the_end_key_fixtures_are_extracted_as_their_tuple_twin() -> None:
    """A key equal to ``END`` is a terminal label, as in a tuple of plain strings."""
    twin = extract(sd.node_graph(("b", END)))
    for kind in sd.NODE_END:
        assert _same_document(extract(sd.at_site("node", kind)), twin), kind
