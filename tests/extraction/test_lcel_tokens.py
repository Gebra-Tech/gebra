"""The §5.2 tokens of ``ir_version`` 1.2 — ``assign``, ``each``, ``leaf`` — and their tripwires.

Normative authority: DEC-40 §3.5 (ratified 2026-11-10) and the specification text it applied —
IR-SPEC §5.2, §5.3, §8; INTROSPECTION-SPEC §2 row 3, §4.1, §5 rules 1 and 3, §8 — with DEC-40 §4's
EX-25 bullet naming the tripwires this module carries, and §3.11 the recorded exclusion.

* **The admissions.** ``assign`` and ``each`` by exact type; the assign's mapper by class identity
  alone, against the subscription evaluated while the mapper is held; ``leaf`` at the root only, for
  three exact types and four base classes found by identity on the unbound MRO of the object's type
  — no ``isinstance``, no attribute read of the object, so a ``__class__`` liar keeps the refusal.
* **What is read.** Nothing of an object to name a leaf; what is then read of the named node — its
  contract chain and its digests — is what the same object is read for as a fragment child.
* **A compiled graph met as a fragment child** is one node, never expanded, disclosed once at its
  id, its ``builder`` never read.
* **The stamp and the pair.** The stamp is the built document's own floor, so an id that carries one
  of the three tokens makes it ``"1.2"``; a chain holding an ``assign`` or ``each`` child re-extracts
  to a format migration of the document ``gebra`` 0.2.0 wrote, with no residual (DEC-40 §3.7;
  DEC-45 §3.7).

Every fixture here is defined in this module, every body raises, and every recorder is armed only
after its object is built; each recorder has an armed control that shows it recording.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
from collections import Counter
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, ClassVar, Final

import pytest
from langchain_core.language_models import BaseLanguageModel
from langchain_core.output_parsers import BaseOutputParser, StrOutputParser
from langchain_core.output_parsers.base import BaseGenerationOutputParser
from langchain_core.prompts import BasePromptTemplate, ChatPromptTemplate, PromptTemplate
from langchain_core.runnables import (
    Runnable,
    RunnableBinding,
    RunnableBranch,
    RunnableLambda,
    RunnableParallel,
    RunnablePassthrough,
)
from langchain_core.runnables.base import RunnableEach, RunnableEachBase, RunnableGenerator
from langchain_core.runnables.passthrough import RunnableAssign, RunnablePick
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.pregel import Pregel
from pydantic import BaseModel
from pydantic.version import VERSION as PYDANTIC_VERSION
from typing_extensions import TypedDict

import gebra
from gebra.extraction import (
    ExtractionDisclosureCode,
    ExtractionEnvelope,
    ExtractionError,
    ExtractionErrorReason,
    ExtractionWarningCode,
    lcel,
    stock,
)
from gebra.extraction.disclosures import (
    FRAGMENT_WALK_READ,
    FRAGMENT_WALK_UNSEEN,
    INTERIOR_NOT_READ,
    LOWER_BOUND,
)
from gebra.extraction.lcel import FragmentKind, kind_of
from gebra.extraction.stock import (
    LEAF_BASE_CLASSES,
    LEAF_EXACT_CLASSES,
    is_assign_mapper,
    is_leaf,
)
from gebra.ir.canonical import canonical_bytes
from gebra.ir.identity import parse_node_id
from gebra.ir.models import WorkflowIR, down_project, lowest_ir_version
from gebra.ir.serialization import dump_json, load_json
from gebra.versioning.classify import changed_components, format_migration
from tests.extraction import lcel_token_sources as sources
from tests.sample_workflows import sentinel_digests as sd
from tests.sample_workflows import sentinel_lcel as sl
from tests.sample_workflows.sentinel_graph import SentinelExecutedError

#: Every armed read a fixture of this module observed: (what, the reading function's name).
RECORDED: list[tuple[str, str]] = []

#: Every body of this module that ran — recorded before it raises.
RAN: list[str] = []


@pytest.fixture(autouse=True)
def _ledgers() -> Any:
    """No body runs and no stray record survives a test; the digest fixtures' ledger too."""
    RECORDED.clear()
    RAN.clear()
    sd.TRIPPED.clear()
    sl.TRIPPED.clear()
    yield
    assert RAN == [], RAN
    assert sd.TRIPPED == [], sd.TRIPPED
    assert sl.TRIPPED == [], sl.TRIPPED


def _body(value: Any) -> Any:
    RAN.append("_body")
    raise SentinelExecutedError("a fragment body ran — extraction must never invoke runnables")


async def _async_body(value: Any) -> Any:
    RAN.append("_async_body")
    raise SentinelExecutedError("a fragment body ran — extraction must never invoke runnables")


def _generator_body(chunks: Iterator[Any]) -> Iterator[Any]:
    yield from ()  # a generator function whose first step records and raises
    RAN.append("_generator_body")
    raise SentinelExecutedError("a generator ran — extraction must never run a generator")


def _caller() -> str:
    """The name of the function that made the read being recorded (two frames up).

    A read ``abc`` makes for an ``isinstance``/``issubclass`` check is credited to the function that
    called the check, not to ``ABCMeta``'s own Python-level ``__instancecheck__`` — so a check's
    ``__class__`` read is attributed to the frame that asked it (the never-invokes pre-review's
    round 2).
    """
    frame = sys._getframe(2)
    while frame.f_code.co_name in {"__instancecheck__", "__subclasscheck__"} and frame.f_back:
        frame = frame.f_back
    return frame.f_code.co_name


def ids(envelope: ExtractionEnvelope) -> list[str]:
    return [node.id for node in envelope.ir.nodes]


def constructs(envelope: ExtractionEnvelope) -> list[str]:
    return [
        str(warning.detail["construct"])
        for warning in envelope.warnings_of(ExtractionWarningCode.UNSUPPORTED_CONSTRUCT)
    ]


# ── the recording fixtures ───────────────────────────────────────────────────────────────


class _Armed:
    """Arms a recorder after its object is built: construction reads attributes freely."""

    on: ClassVar[bool] = False


class RecordingTool(BaseTool):
    """A genuine ``BaseTool`` subclass whose every attribute read is recorded once armed."""

    name: str = "recording_tool"
    description: str = "Never run."

    def _run(self, *args: Any, **kwargs: Any) -> Any:
        return _body(args)

    def __getattribute__(self, name: str) -> Any:
        if _Armed.on:
            RECORDED.append((name, _caller()))
        return super().__getattribute__(name)


class ClassLiar:
    """An object of no LangChain class whose ``__class__`` claims one — every read recorded."""

    claims: ClassVar[type] = ChatPromptTemplate

    def __getattribute__(self, name: str) -> Any:
        RECORDED.append((name, _caller()))
        if name == "__class__":
            return type(self).claims
        return object.__getattribute__(self, name)


def liar_claiming(claimed: type) -> ClassLiar:
    """A :class:`ClassLiar` whose ``__class__`` answers ``claimed``."""
    impostor: ClassLiar = type("Liar", (ClassLiar,), {"claims": claimed})()
    return impostor


class GraphLiar(ClassLiar):
    """Claims a compiled graph; its ``builder`` raises, so a read of it fails the test."""

    claims = CompiledStateGraph

    @property
    def builder(self) -> Any:
        RAN.append("GraphLiar.builder")
        raise SentinelExecutedError("a fragment child's builder was read")


class RunnableLiar(ClassLiar):
    """:class:`GraphLiar`'s twin: claims a plain ``Runnable`` — no compiled graph, no disclosure."""

    claims = Runnable

    @property
    def builder(self) -> Any:
        RAN.append("RunnableLiar.builder")
        raise SentinelExecutedError("a fragment child's builder was read")


def spoofing_mapper_class() -> type[RunnableParallel[dict[str, Any]]]:
    """A subclass of the stock parametrization, its generic metadata reassigned after creation to
    the parametrization's own — declined; every attribute read raises once armed.

    Made inside a function, so the subscription its base names is no module-scope one: pydantic
    writes a module-namespace reference for a subscription that runs at module scope, which would
    keep the parametrization alive for the process (DEC-40 §3.5's own warning) — and the test
    below that drops a mapper and collects its class could then never see it go.
    """

    class SpoofingMapper(RunnableParallel[dict[str, Any]]):
        def __getattribute__(self, name: str) -> Any:
            if _Armed.on:
                RECORDED.append((name, _caller()))
                raise SentinelExecutedError(f"the spoofing mapper's {name!r} was read")
            return super().__getattribute__(name)

    SpoofingMapper.__pydantic_generic_metadata__ = {
        **RunnableParallel[dict[str, Any]].__pydantic_generic_metadata__
    }
    return SpoofingMapper


class RecordingEach(RunnableEach):  # type: ignore[type-arg]
    """A ``RunnableEach`` subclass whose ``bound`` read is recorded once armed, and answers
    ``AttributeError`` — which a member read made with a default takes for the member's absence."""

    def __getattribute__(self, name: str) -> Any:
        if _Armed.on and name == "bound":
            RECORDED.append((name, _caller()))
            raise AttributeError("the each subclass's bound is armed")
        return super().__getattribute__(name)


class SchemaRaisingTool(BaseTool):
    """A ``BaseTool`` subclass whose ``args_schema`` raises once armed."""

    name: str = "schema_raising_tool"
    description: str = "Never run."

    def _run(self, *args: Any, **kwargs: Any) -> Any:
        return _body(args)

    def __getattribute__(self, name: str) -> Any:
        if _Armed.on and name == "args_schema":
            RECORDED.append((name, _caller()))
            raise RuntimeError("args_schema is armed")
        return super().__getattribute__(name)


class GenerationParser(BaseGenerationOutputParser[str]):
    def parse_result(self, result: Any, *, partial: bool = False) -> str:
        return _body(result)  # type: ignore[no-any-return]


@pytest.fixture
def armed() -> Any:
    """Arms the recorders for the test's body and disarms them after it, failing or not."""
    _Armed.on = True
    try:
        yield
    finally:
        _Armed.on = False


class _GraphState(TypedDict, total=False):
    question: str


def _graph_node(state: _GraphState) -> _GraphState:
    RAN.append("_graph_node")
    raise SentinelExecutedError("a compiled graph's node ran")


def compiled_graph() -> Any:
    builder = StateGraph(_GraphState)
    builder.add_node("graph_node", _graph_node)
    builder.add_edge(START, "graph_node")
    builder.add_edge("graph_node", END)
    return builder.compile()


def _prompt() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages([("system", "Answer {question}."), ("human", "{q}")])


# ── leaf: the seven categories, and the admission's reads ────────────────────────────────


def test_the_seven_leaf_categories_are_the_ruled_ones() -> None:
    """DEC-40 §3.5: three exact types and four base classes — "seven admitted leaf categories"."""
    assert LEAF_EXACT_CLASSES == (RunnablePassthrough, RunnablePick, RunnableGenerator)
    assert LEAF_BASE_CLASSES == (BasePromptTemplate, BaseOutputParser, BaseLanguageModel, BaseTool)


LEAF_ROOTS: dict[str, Callable[[], Any]] = {
    "passthrough": lambda: RunnablePassthrough(),
    "pick": lambda: RunnablePick(["question"]),
    "generator": lambda: RunnableGenerator(_generator_body),
    "chat-prompt": _prompt,
    "string-prompt": lambda: PromptTemplate.from_template("Answer {question}."),
    "parser": lambda: StrOutputParser(),
    "chat-model": lambda: sd.ArmedChatModel(),
    "tool": sl.sentinel_tool,
    "tool-subclass": lambda: RecordingTool(),
}


@pytest.mark.parametrize("name", sorted(LEAF_ROOTS))
def test_each_leaf_category_is_the_one_node_leaf_document(name: str) -> None:
    """INTROSPECTION-SPEC §2 row 3 and §5 rule 3: a whole-object root the admission names is the
    one-node document ``%leaf[0]``, entry and finish alike, stamped ``"1.2"`` by the token."""
    envelope = gebra.extract(LEAF_ROOTS[name]())

    assert ids(envelope) == ["%leaf[0]"]
    assert envelope.ir.entry == envelope.ir.finish == "%leaf[0]"
    assert envelope.ir.ir_version == "1.2" == lowest_ir_version(envelope.ir)
    assert envelope.disclosures == ()
    assert constructs(envelope) == []


def test_is_leaf_takes_the_three_exact_classes_and_not_their_subclasses() -> None:
    """``stock.is_leaf`` on its own: the three exact classes by identity — a subclass of one is
    not admitted (DEC-40 §3.5: "exact type") — and the four base families by membership."""
    for exact in LEAF_EXACT_CLASSES:
        assert is_leaf(exact) is True
    assert is_leaf(sl.PassthroughSubclass) is False
    assert is_leaf(type("PickSubclass", (RunnablePick,), {})) is False
    assert is_leaf(RecordingTool) is True
    assert is_leaf(sd.ArmedChatModel) is True
    assert is_leaf(GenerationParser) is False
    assert is_leaf(RunnableLambda) is False


@pytest.mark.parametrize("place", ["root", "chain-step"])
def test_the_walk_reads_no_member_of_a_leaf(place: str, armed: None) -> None:
    """A leaf composes nothing the §5 walk reads (DEC-40 §3.5), so the walk — ``kind_of``,
    ``_emit_frame``, ``_children`` — reads no member of it: at the root nothing at all, and as a
    chain step only its ``__class__``, once, for the concrete-class ``Pregel`` check every fragment
    child gets (INTROSPECTION-SPEC §4.1). What else is read of it is its contract chain's and its
    digests' reads, made from ``contracts`` and ``digests``. The controls: the same object read by a
    frame of this module, and an ``abc`` check made by this test, credited to it."""
    _Armed.on = False
    tool = RecordingTool()
    workflow: Any = tool if place == "root" else RunnableLambda(_body) | tool
    _Armed.on = True

    gebra.extract(workflow)

    walk_frames = {"kind_of", "_emit_frame", "_children", "_map_children", "_degenerate_id"}
    by_the_walk = [(what, reader) for what, reader in RECORDED if reader in walk_frames]
    assert RECORDED, "the contract chain reads the tool's members"
    assert by_the_walk == ([] if place == "root" else [("__class__", "_emit_frame")])
    RECORDED.clear()
    _ = tool.name
    probed: object = tool
    assert not isinstance(probed, Pregel)
    me = "test_the_walk_reads_no_member_of_a_leaf"
    assert RECORDED == [("name", me), ("__class__", me)]
    RECORDED.clear()


def test_a_bindings_overlay_stops_at_an_each() -> None:
    """DEC-40 §3.5: a ``RunnableEach`` is no ``RunnableBindingBase`` and "contributes nothing to
    §7.4 (c)'s overlay" — and, as every frame of another kind does, it ends the binding chain
    (PD-028 D7's contiguity): a binding placed directly around an each does not lay its ``kwargs``
    on the model beneath the each, whose digest is the bare model's."""
    model = sd.ArmedChatModel()
    bare = {n.id: n.annotations for n in gebra.extract(_prompt() | model).ir.nodes}
    wrapped = gebra.extract(RunnableBinding(bound=model.map(), kwargs={"stop": ["z"]}))

    annotations = {n.id: n.annotations for n in wrapped.ir.nodes}
    assert list(annotations) == ["%bind[0]", "%bind[0]/%each[0]"]
    assert (
        annotations["%bind[0]/%each[0]"].config_digest  # type: ignore[union-attr]
        == bare["%seq[1]"].config_digest  # type: ignore[union-attr]
    )


def test_an_each_root_warns_its_contract_uncarried_as_a_binding_root_does() -> None:
    """Pinned as found for a binding root and as built for an each root: the frame-root warning
    walks the root's wrapper chain, which follows ``bound``, so an each or a binding whose wrapped
    function declares a contract is warned ``fragment-root-contract-not-carried`` — while its child,
    ``%each[0]`` or ``%bind[0]``, carries the contract. The each root takes the binding's pattern
    (INTROSPECTION-SPEC §5 rule 4)."""

    @gebra.contract(reads=["q"], writes=["a"], effects=["write"])
    def declared(value: Any) -> Any:
        return _body(value)

    for root, child in (
        (RunnableLambda(declared).map(), "%each[0]"),
        (RunnableLambda(declared).bind(k=1), "%bind[0]"),
    ):
        envelope = gebra.extract(root)
        (node,) = envelope.ir.nodes
        assert node.id == child
        assert node.annotations is not None and node.annotations.output == ("a",)
        assert constructs(envelope) == ["fragment-root-contract-not-carried"]


def test_a_leaf_root_carries_the_digest_the_same_object_carries_in_a_chain() -> None:
    """DEC-40 §3.5's vector "a bare prompt root (``prompt_digest`` on ``%leaf[0]``)", and a chat
    model's ``config_digest`` beside it: what is read of a ``%leaf[0]`` is what the same object is
    read for as a fragment child, so each digest is the one the object carries in ``prompt |
    model`` (§7.4 (a))."""
    prompt, model = _prompt(), sd.ArmedChatModel()
    chained = {n.id: n.annotations for n in gebra.extract(prompt | model).ir.nodes}
    prompt_root = gebra.extract(prompt).ir.nodes[0].annotations
    model_root = gebra.extract(model).ir.nodes[0].annotations

    assert prompt_root is not None and model_root is not None
    assert prompt_root.prompt_digest is not None and model_root.config_digest is not None
    assert prompt_root.prompt_digest == chained["%seq[0]"].prompt_digest  # type: ignore[union-attr]
    assert model_root.config_digest == chained["%seq[1]"].config_digest  # type: ignore[union-attr]


def test_the_leaf_admission_reads_nothing_of_the_object(armed: None) -> None:
    """DEC-40 §3.5: class membership read on the unbound MRO of ``type(obj)``, "never
    ``isinstance``" — so nothing of a genuine subclass is read to name it; the armed control is the
    same object answering an ``isinstance`` miss, which reads its ``__class__``."""
    _Armed.on = False
    tool = RecordingTool()
    _Armed.on = True

    assert is_leaf(type(tool)) is True
    assert kind_of(tool) is FragmentKind.LEAF
    assert RECORDED == []
    probed: object = tool
    assert not isinstance(probed, BasePromptTemplate)
    assert ("__class__", "test_the_leaf_admission_reads_nothing_of_the_object") in RECORDED


def test_the_leaf_admission_names_no_isinstance_and_no_attribute_read() -> None:
    """The admission's own code: no ``isinstance``, ``issubclass``, ``getattr`` or ``hasattr``
    in the functions that decide a ``leaf`` — read off their code objects — and, with the
    module-level ``isinstance`` of both modules replaced by a recorder, none called (DEC-40 §4's
    "the leaf admission asserted to make no ``isinstance`` call"). The control is ``_base_kind``,
    which names a composite subclass by ``isinstance`` and is recorded."""
    banned = {"isinstance", "issubclass", "getattr", "hasattr"}

    def names(code: Any) -> set[str]:
        nested = (const for const in code.co_consts if hasattr(const, "co_names"))
        return set(code.co_names).union(*(names(inner) for inner in nested))

    deciding = (is_leaf, kind_of, lcel._on_a_composite_base, lcel._derives_from, stock.is_binding)
    for function in deciding:
        assert banned.isdisjoint(names(function.__code__)), function.__name__

    calls: list[str] = []

    def recording_isinstance(value: object, kinds: Any) -> bool:
        calls.append(type(value).__name__)
        return isinstance(value, kinds)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(stock, "isinstance", recording_isinstance, raising=False)
        patch.setattr(lcel, "isinstance", recording_isinstance, raising=False)
        for build in LEAF_ROOTS.values():
            assert kind_of(build()) is FragmentKind.LEAF
        assert calls == []
        lcel._base_kind(sl.ArmedLambdaSubclass(sl.summarize_fragment))
    assert calls, "the control: _base_kind's isinstance was not recorded"


#: What an object can claim to be that the 1.2 tokens admit, or name by a base of their own.
CLAIMS: Final[dict[str, type]] = {
    "prompt": ChatPromptTemplate,
    "chat-model": sd.ArmedChatModel,
    "parser": StrOutputParser,
    "tool": RecordingTool,
    "passthrough": RunnablePassthrough,
    "pick": RunnablePick,
    "generator": RunnableGenerator,
    "assign": RunnableAssign,
    "each": RunnableEach,
    "each-base": RunnableEachBase,
}


@pytest.mark.parametrize("claim", list(CLAIMS))
def test_a_class_liar_at_the_root_keeps_the_typed_refusal(claim: str) -> None:
    """DEC-40 §3.5, §4 and INTROSPECTION-SPEC §2 row 3: a ``__class__`` liar claiming a class the 1.2
    tokens name is not admitted, nor named by a base — both read the MRO of ``type(obj)``, which the
    lie cannot reach — and keeps the refusal of 1.0/1.1 output, the class named by its own type. The
    admission itself read nothing; what the extraction read is the liar's ``__class__``, by the
    ``isinstance`` probes the dispatch and the composite-kind check make of every root. The control:
    the lie passes an ``isinstance`` — but for a pydantic class on pydantic 2.11, which asks an
    object for ``__pydantic_decorators__`` first (DEC-51 §5 row 18), and the liar has none."""
    claimed = CLAIMS[claim]
    impostor = liar_claiming(claimed)
    RECORDED.clear()

    assert kind_of(impostor) is None
    assert RECORDED == []
    with pytest.raises(ExtractionError) as caught:
        gebra.extract(impostor)

    assert caught.value.reason is ExtractionErrorReason.CONSTRUCT_NOT_CARRIED
    assert caught.value.object_type == "tests:Liar"
    asked = {what for what, _ in RECORDED}
    assert asked - {"__pydantic_decorators__"} == {"__class__"}
    assert not {reader for _, reader in RECORDED} & {
        "kind_of",
        "is_leaf",
        "_on_a_composite_base",
        "_is_a_subclass",
        "_derives_from",
    }
    refused_by_pydantic = issubclass(claimed, BaseModel) and "__pydantic_decorators__" in asked
    assert isinstance(impostor, claimed) is not refused_by_pydantic


@pytest.mark.parametrize("claim", ["assign", "each", "each-base"])
def test_a_class_liar_in_a_chain_is_a_plain_step(claim: str) -> None:
    """The same of a chain's step that claims an assign or an each: it is no subclass of either, so
    no composition is said to be unread, and the document is the one it had before 1.2. The
    control: an object claiming a ``RunnableLambda``, one of the seven older bases, is taken at its
    word as it always was — named and warned, at the root and in a chain."""
    envelope = gebra.extract(RunnableLambda(_body) | liar_claiming(CLAIMS[claim]))  # type: ignore[operator]

    assert ids(envelope) == ["%seq[0]", "%seq[1]"]
    assert envelope.ir.ir_version == "1.0"
    assert constructs(envelope) == []

    root = gebra.extract(liar_claiming(RunnableLambda))
    step = gebra.extract(RunnableLambda(_body) | liar_claiming(RunnableLambda))  # type: ignore[operator]
    assert ids(root) == ["%lambda[0]"]
    assert constructs(root) == constructs(step) == ["lcel-composition-not-stock"]


@pytest.mark.parametrize(
    ("composite", "kind"),
    [(RunnableLambda, FragmentKind.LAMBDA), (RunnableBinding, FragmentKind.BIND)],
    ids=["lambda", "binding"],
)
def test_a_composite_subclass_with_a_leaf_base_is_named_by_its_composite_kind(
    composite: type[Any], kind: FragmentKind
) -> None:
    """DEC-40 §3.5: a subclass of a composite base is, "as today", named by its base kind and
    warned — whatever leaf base it also derives from, since it holds composition this path
    declines to read, and a ``leaf`` would assert there is none. The composite base is found on the
    same unbound MRO as the leaf base, so the leaf admission answers no ``leaf``; the object is
    made without its initializer, so nothing of it runs."""
    mixed: Any = type("MixedParser", (composite, BaseOutputParser), {"parse": lambda s, t: t})
    instance = object.__new__(mixed)

    assert is_leaf(mixed) is True
    assert kind_of(instance) is None
    assert lcel._base_kind(instance) is kind


def test_a_generation_parser_root_stays_refused() -> None:
    """DEC-40 §3.11, the recorded exclusion: a ``BaseGenerationOutputParser`` subclass is a
    ``BaseLLMOutputParser`` outside ``BaseOutputParser``, so no ``leaf`` names it at the root."""
    assert BaseOutputParser not in GenerationParser.__mro__

    with pytest.raises(ExtractionError) as caught:
        gebra.extract(GenerationParser())

    assert caught.value.reason is ExtractionErrorReason.CONSTRUCT_NOT_CARRIED
    assert caught.value.object_type == "tests:GenerationParser"


def test_a_leaf_inside_a_frame_is_named_by_its_frame() -> None:
    """IR-SPEC §5.2: ``leaf`` is root only — inside a frame a leaf is named by its frame, so no
    child id changes at 1.2, and a document whose leaves are all children stays at its floor."""
    envelope = gebra.extract(RunnableLambda(_body) | RunnablePassthrough() | _prompt())

    assert ids(envelope) == ["%seq[0]", "%seq[1]", "%seq[2]"]
    assert envelope.ir.ir_version == "1.0"


def test_a_leaf_under_a_carrier_is_no_whole_object_root() -> None:
    """The rule-4 seam: under a carrier the object is no family-3 root, so the ``leaf`` token does
    not name it, and its reading refuses as it did before 1.2 (no builder path calls the seam)."""
    with pytest.raises(ExtractionError):
        lcel.stitch_fragment(RunnablePassthrough(), carrier=("node",))
    reading = lcel.stitch_fragment(RunnableLambda(_body), carrier=("node",))
    assert list(reading.nodes) == ["node/%lambda[0]"]


# ── leaf: the opaque bodies a root holds ─────────────────────────────────────────────────


def test_a_root_passthrough_function_and_a_generator_co_emit_opaque_lambda() -> None:
    """DEC-40 §3.5, §3.11 (finding 1, the root case only): a ``%leaf[0]`` passthrough carrying a
    function, or a generator, holds an opaque body — ``opaque-lambda`` beside the default, on the
    slots that fell to it; a bare passthrough holds none; the same object as a fragment child stays
    as before 1.2; a declared contract on the function leaves nothing to default."""

    def opaque(envelope: ExtractionEnvelope) -> list[str | None]:
        return [w.node for w in envelope.warnings_of(ExtractionWarningCode.OPAQUE_LAMBDA)]

    with_function = gebra.extract(RunnablePassthrough(_body))
    with_async = gebra.extract(RunnablePassthrough(afunc=_async_body))
    generator = gebra.extract(RunnableGenerator(_generator_body))
    bare = gebra.extract(RunnablePassthrough())
    as_child = gebra.extract(RunnablePick(["q"]) | RunnablePassthrough(_body))

    @gebra.contract(reads=["q"], writes=[], effects=[])
    def declared(value: Any) -> Any:
        return _body(value)

    with_contract = gebra.extract(RunnablePassthrough(declared))

    assert opaque(with_function) == ["%leaf[0]"]
    assert opaque(with_async) == ["%leaf[0]"]
    assert opaque(generator) == ["%leaf[0]"]
    (record,) = with_function.warnings_of(ExtractionWarningCode.OPAQUE_LAMBDA)
    assert "a passthrough's function" in record.message
    assert record.detail["defaults"]
    (record,) = generator.warnings_of(ExtractionWarningCode.OPAQUE_LAMBDA)
    assert "a generator's function" in record.message
    assert opaque(bare) == []
    assert opaque(as_child) == []
    assert opaque(with_contract) == []


def test_a_root_passthroughs_function_is_read_for_its_writes_as_in_a_chain() -> None:
    """INTROSPECTION-SPEC §2 row 3: what is read of a ``%leaf[0]`` is what the same object is read for
    as a child. So the inference reads a passthrough's function, and one with no write in it is
    ``pure`` at both places — with the ``opaque-lambda`` record beside it at the root — where the
    same function in a ``RunnableLambda`` takes the default."""
    root = gebra.extract(RunnablePassthrough(_body)).ir.nodes[0].annotations
    chain = gebra.extract(RunnableLambda(_body) | RunnablePassthrough(_body))
    held = {node.id: node.annotations for node in chain.ir.nodes}

    assert root is not None and root == held["%seq[1]"]
    assert root.model_dump(exclude_none=True) == {"pure": True}
    default = held["%seq[0]"]
    assert default is not None
    assert default.model_dump(exclude_none=True) == {"effect": ("write",)}


def test_a_contract_declared_on_a_generators_function_is_not_read(tmp_path: Path) -> None:
    """§6's walk asks an object for ``func`` and ``afunc``, and a generator holds its function in
    neither: a contract declared on it reaches no node, at the root or as a chain step, on any
    release. So the root's ``opaque-lambda`` record says the function is not asked for a contract and
    names the sidecar alone — and an entry keyed by ``%leaf[0]`` is the node's contract, with nothing
    left to default. A passthrough's record names both surfaces, and both are read."""

    @gebra.contract(reads=["q"], writes=["a"], effects=["network"])
    def declared(chunks: Iterator[Any]) -> Iterator[Any]:
        yield from _generator_body(chunks)

    root = gebra.extract(RunnableGenerator(declared))
    step = gebra.extract(RunnableLambda(_body) | RunnableGenerator(declared))
    for envelope, node in ((root, "%leaf[0]"), (step, "%seq[1]")):
        (annotations,) = [n.annotations for n in envelope.ir.nodes if n.id == node]
        assert annotations is not None
        assert (annotations.effect, annotations.output) == (("write",), None)

    (record,) = root.warnings_of(ExtractionWarningCode.OPAQUE_LAMBDA)
    assert "is not asked for a contract" in record.message
    assert "declares no contract" not in record.message
    assert "gebra.toml" in record.detail["attachment_options"]
    assert "@gebra.contract" not in record.detail["attachment_options"]
    (other,) = gebra.extract(RunnablePassthrough(_body)).warnings_of(
        ExtractionWarningCode.OPAQUE_LAMBDA
    )
    assert "declares no contract" in other.message
    assert "@gebra.contract" in other.detail["attachment_options"]
    assert "gebra.toml" in other.detail["attachment_options"]

    sidecar = tmp_path / "gebra.toml"
    sidecar.write_text(
        'schema = "gebra-sidecar-v1"\n[nodes."%leaf[0]"]\nreads = ["q"]\nwrites = ["a"]\n'
        'effects = ["network"]\n',
        encoding="utf-8",
    )
    keyed = gebra.extract(RunnableGenerator(declared), sidecar=sidecar)
    (node_annotations,) = [n.annotations for n in keyed.ir.nodes]
    assert node_annotations is not None
    assert (node_annotations.effect, node_annotations.output) == (("network",), ("a",))
    assert keyed.warnings_of(ExtractionWarningCode.OPAQUE_LAMBDA) == ()


# ── assign: the mapper, by class identity ────────────────────────────────────────────────


def test_the_mapper_is_admitted_by_class_identity_alone(armed: None) -> None:
    """INTROSPECTION-SPEC §5 rule 3 (DEC-40 §3.5): the stock parametrization both constructors
    build and the bare class are admitted; a subclass of the parametrization is declined though
    its ``__pydantic_generic_metadata__`` names ``RunnableParallel`` as its origin and an
    ``isinstance`` would admit it — and nothing of a mapper is read to decide."""
    _Armed.on = False
    stock_mapper = RunnablePassthrough.assign(ctx=RunnableLambda(_body)).mapper
    chained = RunnableLambda(_body).assign(x=RunnableLambda(_body))
    spoofing = spoofing_mapper_class()
    spoof = spoofing(a=RunnableLambda(_body))
    _Armed.on = True

    assert is_assign_mapper(stock_mapper) is True
    assert is_assign_mapper(chained.last.mapper) is True  # type: ignore[attr-defined]
    assert is_assign_mapper(RunnableParallel(a=RunnableLambda(_body))) is True
    assert is_assign_mapper(spoof) is False
    assert RECORDED == []
    _Armed.on = False
    assert spoofing.__pydantic_generic_metadata__["origin"] is RunnableParallel
    assert isinstance(spoof, RunnableParallel)


@pytest.mark.parametrize("place", ["root", "chain-step"])
def test_a_spoofing_mapper_is_declined_and_nothing_raises(place: str, armed: None) -> None:
    """DEC-40 §4's tripwire: a subclass of ``RunnableParallel[dict[str, Any]]``, its generic
    metadata reassigned after creation and every attribute read raising, mounted as an assign's
    mapper — an ``assign`` frame with no children, ``lcel-composition-not-stock``, nothing raised
    and nothing of the mapper read. The control reads the mapper's ``steps__`` and is recorded."""
    _Armed.on = False
    spoof = spoofing_mapper_class()(a=RunnableLambda(_body))
    assign = RunnableAssign(mapper=spoof)
    workflow: Runnable[Any, Any] = assign if place == "root" else RunnableLambda(_body) | assign
    _Armed.on = True

    envelope = gebra.extract(workflow)

    expected = ["%assign[0]"] if place == "root" else ["%seq[0]", "%seq[1]"]
    assert ids(envelope) == expected
    (warning,) = envelope.warnings_of(ExtractionWarningCode.UNSUPPORTED_CONSTRUCT)
    assert warning.detail["construct"] == "lcel-composition-not-stock"
    assert warning.detail["location"] == {
        "parent": "<fragment root>" if place == "root" else "%seq[1]"
    }
    assert "tests:spoofing_mapper_class.<locals>.SpoofingMapper" in warning.message
    assert RECORDED == []
    with pytest.raises(SentinelExecutedError):
        _ = spoof.steps__
    assert RECORDED == [("steps__", "test_a_spoofing_mapper_is_declined_and_nothing_raises")]
    RECORDED.clear()


#: The scenario of the next test, in a fresh interpreter: there nothing but the stock constructors
#: subscribes ``RunnableParallel[dict[str, Any]]``, and each does so inside a function, so the
#: parametrization lives only while a mapper holds it (DEC-40 §3.5) — a test process that imported
#: a module subscribing it at module scope would keep it alive and could not arrange the drop.
_TWO_ASSIGNS = """
import gc, weakref
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
import gebra

def body(value):
    raise AssertionError("a body ran")

first = RunnablePassthrough.assign(ctx=RunnableLambda(body))
print([node.id for node in gebra.extract(first).ir.nodes])
held = weakref.ref(type(first.mapper))
del first
gc.collect()
print("collected", held() is None)
second = RunnablePassthrough.assign(ctx=RunnableLambda(body))
print("new class", held() is None or type(second.mapper) is not held())
print([node.id for node in gebra.extract(second).ir.nodes])
"""


def test_two_stock_assigns_one_after_the_other_are_both_frames() -> None:
    """DEC-40 §4's tripwire: the mapper test never compares against a remembered class. In a fresh
    interpreter, the first assign's parametrization is collected once its mapper is dropped —
    nothing of gebra held it, though gebra had read that mapper — and the second assign's mapper is
    a new class object, admitted all the same."""
    result = subprocess.run(
        [sys.executable, "-c", _TWO_ASSIGNS],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "['%assign[ctx]']",
        "collected True",
        "new class True",
        "['%assign[ctx]']",
    ]


#: The other half: a mapper of an author's own class while no stock mapper is alive, so the
#: subscription the mapper test evaluates finds nothing in pydantic's cache and builds the class
#: again. The profile function records the names pydantic hands ``RunnableParallel.model_rebuild``.
_NO_STOCK_ASSIGN_ALIVE = """
import gc, sys
from langchain_core.runnables import RunnableLambda, RunnableParallel
from langchain_core.runnables.passthrough import RunnableAssign
import gebra

asked, rebuilt, armed = [], [], False

def body(value):
    raise AssertionError("a body ran")

class OwnParallel(RunnableParallel):
    def __getattribute__(self, name):
        if armed:
            asked.append(name)
        return super().__getattribute__(name)

def alive():
    gc.collect()
    return [one.__name__ for one in type.__subclasses__(RunnableParallel)]

def watch(frame, event, _):
    if event == "call" and frame.f_code.co_name == "model_rebuild":
        names = frame.f_locals
        if names["cls"] is RunnableParallel:
            rebuilt.append(sorted(names["_types_namespace"] or ()))

root = RunnableAssign(mapper=OwnParallel(ctx=RunnableLambda(body)))
print(alive())
armed = True
sys.setprofile(watch)
envelope = gebra.extract(root)
sys.setprofile(None)
print("the mapper was asked for", asked)
armed = False
print([node.id for node in envelope.ir.nodes])
print([one.detail["construct"] for one in envelope.warnings if "construct" in one.detail])
print("rebuilt over the names", rebuilt)
print(alive())
"""


def test_a_mapper_of_another_class_is_declined_with_no_stock_one_alive() -> None:
    """DEC-51 §5 row 22: the subscription is then a miss, and pydantic builds the parametrization
    while the check runs — over stock classes alone. Nothing of the author's mapper is read, the
    names pydantic is handed are none (the frame it takes them from holds nothing), and the class
    it built is gone after the next collection."""
    result = subprocess.run(
        [sys.executable, "-c", _NO_STOCK_ASSIGN_ALIVE],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "['OwnParallel']",
        "the mapper was asked for []",
        "['%assign[0]']",
        "['lcel-composition-not-stock']",
        "rebuilt over the names [[]]",
        "['OwnParallel']",
    ]


#: Whether this environment's pydantic keeps the parametrizations it makes in a context variable,
#: so one to a thread: the 2.11 and 2.12 lines do, and the later ones tested keep one for the process.
ONE_CLASS_PER_THREAD: Final = tuple(int(p) for p in PYDANTIC_VERSION.split(".")[:2]) < (2, 13)


@pytest.mark.parametrize("place", ["root", "chain-step"])
def test_a_stock_assign_built_in_another_thread(place: str) -> None:
    """The identity rule compares against the class the subscription gives where extraction runs
    (INTROSPECTION-SPEC §5 rule 3). Where pydantic keeps that class for the process, a stock assign
    built in another thread is read as one built here. Where it keeps one per thread, the mapper's
    class is another of the same name: the mapper is declined and warned, nothing of it read. An
    assign built here is read on every line: the control."""

    def build() -> Any:
        assign = RunnablePassthrough.assign(ctx=RunnableLambda(_body))
        return assign if place == "root" else RunnableLambda(_body) | assign

    elsewhere: list[Any] = []
    worker = threading.Thread(target=lambda: elsewhere.append(build()))
    worker.start()
    worker.join()
    here = build()

    prefix = [] if place == "root" else ["%seq[0]", "%seq[1]"]
    read = [*prefix, "%assign[ctx]" if place == "root" else "%seq[1]/%assign[ctx]"]
    assert ids(gebra.extract(here)) == read
    envelope = gebra.extract(elsewhere[0])
    if ONE_CLASS_PER_THREAD:
        assert ids(envelope) == (["%assign[0]"] if place == "root" else prefix)
        assert constructs(envelope) == ["lcel-composition-not-stock"]
    else:
        assert ids(envelope) == read
        assert constructs(envelope) == []


# ── assign: the branch keys ──────────────────────────────────────────────────────────────

#: Two keys IR-SPEC §5's grammar has no selector for.
UNSPELLABLE: Final[dict[str, str]] = {"empty": "", "a-lone-surrogate": "a\ud800"}

#: A frame of two branches under two keys, and the ids those take by key and by index.
KEYED_FRAMES: Final[dict[str, tuple[Callable[[dict[str, Any]], Any], str, list[str]]]] = {
    "assign-root": (lambda held: RunnablePassthrough.assign(**held), "%assign", []),
    "assign-step": (
        lambda held: RunnableLambda(_body) | RunnablePassthrough.assign(**held),
        "%seq[1]/%assign",
        ["%seq[0]", "%seq[1]"],
    ),
    "parallel-root": (lambda held: RunnableParallel(**held), "%map", []),
    "parallel-step": (
        lambda held: RunnableLambda(_body) | RunnableParallel(**held),
        "%seq[1]/%map",
        ["%seq[0]", "%seq[1]"],
    ),
    "parallel-in-an-each": (
        lambda held: RunnableEach(bound=RunnableParallel(**held)),
        "%each[0]/%map",
        ["%each[0]"],
    ),
    "parallel-in-an-assign": (
        lambda held: (
            RunnableLambda(_body) | RunnablePassthrough.assign(held=RunnableParallel(**held))
        ),
        "%seq[1]/%assign[held]/%map",
        ["%seq[0]", "%seq[1]", "%seq[1]/%assign[held]"],
    ),
}


@pytest.mark.parametrize("key", list(UNSPELLABLE))
@pytest.mark.parametrize("frame", list(KEYED_FRAMES))
def test_a_key_with_no_spelling_sends_the_whole_frame_to_indices(frame: str, key: str) -> None:
    """INTROSPECTION-SPEC §5 rule 3: an assign's branches are named as a parallel's are, and "the
    key-usability rule sends the whole frame to indices". A key a node id cannot spell — a selector is
    never empty, and holds no surrogate — is one, and the frame says so. The control is the same
    frame under two keys that can be spelled."""
    build, prefix, above = KEYED_FRAMES[frame]

    def held(second: str) -> dict[str, Any]:
        return {"first": RunnableLambda(_body), second: RunnableLambda(_body)}

    envelope = gebra.extract(build(held(UNSPELLABLE[key])))
    keyed = gebra.extract(build(held("second")))

    assert ids(envelope) == [*above, f"{prefix}[0]", f"{prefix}[1]"]
    assert constructs(envelope) == ["lcel-map-key-not-carried"]
    assert ids(keyed) == [*above, f"{prefix}[first]", f"{prefix}[second]"]
    assert constructs(keyed) == []


def test_the_rag_idiom_reaches_its_digest_carriers() -> None:
    """DEC-40 §4's tripwire and §3.5's vector: the stock ``RunnablePassthrough.assign(ctx=prompt |
    model)`` — at the root and as a chain step — carries the prompt's and the model's digests on
    ``…%assign[ctx]/%seq[0]`` and ``…/%seq[1]``, each the digest the same object carries in the
    plain ``prompt | model`` (§7.4 (a): a digest lands on the node whose own object carries it)."""
    prompt, model = _prompt(), sd.ArmedChatModel()
    plain = {node.id: node.annotations for node in gebra.extract(prompt | model).ir.nodes}
    root = gebra.extract(RunnablePassthrough.assign(ctx=prompt | model))
    chained = gebra.extract(RunnableLambda(_body) | RunnablePassthrough.assign(ctx=prompt | model))

    for envelope, prefix in ((root, ""), (chained, "%seq[1]/")):
        annotations = {node.id: node.annotations for node in envelope.ir.nodes}
        on_prompt = annotations[f"{prefix}%assign[ctx]/%seq[0]"]
        on_model = annotations[f"{prefix}%assign[ctx]/%seq[1]"]
        assert on_prompt is not None and on_model is not None
        assert on_prompt.prompt_digest == plain["%seq[0]"].prompt_digest  # type: ignore[union-attr]
        assert on_model.config_digest == plain["%seq[1]"].config_digest  # type: ignore[union-attr]
        assert on_prompt.prompt_digest is not None and on_model.config_digest is not None
        assert envelope.ir.ir_version == "1.2"


# ── each ─────────────────────────────────────────────────────────────────────────────────


def test_an_each_holding_a_binding_carries_the_models_digest() -> None:
    """DEC-40 §3.5's vector: an each holding a binding — the binding is ``%each[0]`` and the model
    ``…/%bind[0]``, its ``config_digest`` the one the same binding gives it outside an each: the
    each contributes nothing to §7.4 (c)'s overlay, and a ``.bind()`` on it sits inside its child."""
    model = sd.ArmedChatModel()
    plain = {
        n.id: n.annotations for n in gebra.extract(_prompt() | model.bind(stop=["x"])).ir.nodes
    }
    bare = {n.id: n.annotations for n in gebra.extract(_prompt() | model).ir.nodes}
    prompt: Runnable[Any, Any] = _prompt()
    mapped = gebra.extract(prompt | model.bind(stop=["x"]).map())
    pushed = gebra.extract(model.map().bind(stop=["x"]))
    unbound = gebra.extract(model.map())

    inside = {n.id: n.annotations for n in mapped.ir.nodes}
    assert ids(mapped) == ["%seq[0]", "%seq[1]", "%seq[1]/%each[0]", "%seq[1]/%each[0]/%bind[0]"]
    assert (
        inside["%seq[1]/%each[0]/%bind[0]"].config_digest  # type: ignore[union-attr]
        == plain["%seq[1]/%bind[0]"].config_digest  # type: ignore[union-attr]
    )
    assert ids(pushed) == ["%each[0]", "%each[0]/%bind[0]"]
    assert (
        {n.id: n.annotations for n in pushed.ir.nodes}["%each[0]/%bind[0]"].config_digest  # type: ignore[union-attr]
        == plain["%seq[1]/%bind[0]"].config_digest  # type: ignore[union-attr]
    )
    assert ids(unbound) == ["%each[0]"]
    assert (
        unbound.ir.nodes[0].annotations.config_digest  # type: ignore[union-attr]
        == bare["%seq[1]"].config_digest  # type: ignore[union-attr]
    )


@pytest.mark.parametrize("place", ["root", "chain-step"])
def test_an_each_subclasss_bound_is_read_once_by_the_wrapper_walk(place: str, armed: None) -> None:
    """Who reads an each subclass's ``bound``, and what a read without an answer is.

    ANNOTATION-API-SPEC §6's wrapper walk reads it once, as it reads the wrapper members of every
    node, and no function of the §5 walk does. A read that raises ``AttributeError`` is the member's
    absence (DEC-51 §3.1), so the object is one without it: ``%each[0]`` at the root by its base
    kind, or its step's node, warned ``lcel-composition-not-stock``. The each tripwire is another
    shape, a ``bound`` that raises if it is run: the ``each-subclass`` cases of the guarded table. A
    ``bound`` whose read raises anything else is in ``test_lcel_reads.py``.
    """
    _Armed.on = False
    each = RecordingEach(bound=RunnableLambda(_body))
    workflow: Any = each if place == "root" else RunnableLambda(_body) | each
    _Armed.on = True

    envelope = gebra.extract(workflow)

    assert ids(envelope) == (["%each[0]"] if place == "root" else ["%seq[0]", "%seq[1]"])
    assert constructs(envelope) == ["lcel-composition-not-stock"]
    assert RECORDED == [("bound", "_inward")]


class OwnEach(RunnableEachBase):  # type: ignore[type-arg]
    """An author's each over the base ``RunnableEach`` itself derives from."""


@pytest.mark.parametrize("place", ["root", "chain-step"])
def test_a_subclass_of_the_eachs_base_is_named_by_its_kind_and_warned(place: str) -> None:
    """INTROSPECTION-SPEC §5 rule 3: subclasses of ``RunnableEachBase`` are named by their base kind
    and warned — one that is no ``RunnableEach`` too. The record names the class the token does
    admit, and which reads are made of the object all the same."""
    each = OwnEach(bound=RunnableLambda(_body))
    envelope = gebra.extract(each if place == "root" else RunnableLambda(_body) | each)

    assert ids(envelope) == (["%each[0]"] if place == "root" else ["%seq[0]", "%seq[1]"])
    assert envelope.ir.ir_version == ("1.2" if place == "root" else "1.0")
    (record,) = envelope.warnings_of(ExtractionWarningCode.UNSUPPORTED_CONSTRUCT)
    assert record.detail["construct"] == "lcel-composition-not-stock"
    assert "tests:OwnEach rather than the stock RunnableEach the 'each' token" in record.message
    assert "its contract chain still reads its wrapper members" in record.message


# ── a tool whose schema cannot be read ───────────────────────────────────────────────────


def test_a_tool_subclass_with_a_raising_args_schema_is_warned_never_raised(armed: None) -> None:
    """DEC-40 §4's tripwire: a ``BaseTool`` subclass whose ``args_schema`` raises — the leaf's
    contract chain reads it, as it reads a tool child's, and records ``tool-schema-unreadable``;
    nothing raised."""
    _Armed.on = False
    tool = SchemaRaisingTool()
    _Armed.on = True

    envelope = gebra.extract(tool)

    assert ids(envelope) == ["%leaf[0]"]
    rules = [
        warning.detail.get("rule")
        for warning in envelope.warnings_of(ExtractionWarningCode.ANNOTATION_INVALID)
    ]
    assert rules == ["tool-schema-unreadable"]
    assert RECORDED == [("args_schema", "_tool_contribution")]


def test_a_tool_leaf_round_trips_to_its_canonical_bytes() -> None:
    """A tool leaf loads back to the same canonical bytes. (Its model loads back holding a ``list``
    where extraction wrote a ``tuple`` in ``args_schema``, as it does for the same tool as a
    fragment child.)"""
    ir = gebra.extract(sl.sentinel_tool()).ir

    assert canonical_bytes(load_json(WorkflowIR, dump_json(ir))) == canonical_bytes(ir)


# ── a compiled graph met as a fragment child ─────────────────────────────────────────────


GRAPH_PLACES: dict[str, tuple[Callable[[Any], Any], str, str]] = {
    "sequence-step": (lambda g: RunnableLambda(_body) | g, "%seq[1]", "1.0"),
    "parallel-branch": (
        lambda g: RunnableParallel(graph=g, other=RunnableLambda(_body)),
        "%map[graph]",
        "1.0",
    ),
    "branch-body": (
        lambda g: RunnableBranch((_body, g), RunnableLambda(_body)),
        "%branch[0]",
        "1.0",
    ),
    "fallback": (lambda g: RunnableLambda(_body).with_fallbacks([g]), "%fallback[1]", "1.0"),
    "retried": (lambda g: g.with_retry(), "%retry[0]", "1.0"),
    "bound": (lambda g: RunnableBinding(bound=g), "%bind[0]", "1.0"),
    "captured-by-a-lambda": (lambda g: _capturing(g), "%lambda[0]", "1.0"),
    "assign-branch": (lambda g: RunnablePassthrough.assign(graph=g), "%assign[graph]", "1.2"),
    "each-bound": (lambda g: RunnableEach(bound=g), "%each[0]", "1.2"),
}


def _capturing(held: Any) -> Any:
    """A lambda whose body names ``held``."""

    def names_it(value: Any) -> Any:
        return _body((held, value))

    return RunnableLambda(names_it)


@pytest.mark.parametrize("place", sorted(GRAPH_PLACES))
def test_a_compiled_graph_fragment_child_is_one_node_disclosed_once(place: str) -> None:
    """INTROSPECTION-SPEC §4.1 and §8 (DEC-40 §3.5): one node named by its frame, never expanded,
    disclosed ``subgraph-read-as-one-node`` with reason ``reached-from-body`` once, at the child's
    id, the §5 walk the read that saw it and the read made; its nodes never run."""
    build, node, stamp = GRAPH_PLACES[place]

    envelope = gebra.extract(build(compiled_graph()))

    assert node in ids(envelope)
    assert not [i for i in ids(envelope) if i.startswith(f"{node}/")]
    assert envelope.ir.ir_version == stamp
    (record,) = envelope.disclosures
    assert record.code is ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE
    assert record.node == node
    assert record.detail["reason"] == "reached-from-body"
    assert record.detail["seen_by"] == record.detail["reads_performed"] == (FRAGMENT_WALK_READ,)
    assert record.detail["interior_not_read"] == INTERIOR_NOT_READ
    assert record.detail["lower_bound"] == LOWER_BOUND
    assert record.message.startswith(f"node `{node}` mounts or reaches a compiled subgraph")
    assert record.message.endswith(FRAGMENT_WALK_UNSEEN)
    assert envelope.warnings_of(ExtractionWarningCode.UNSUPPORTED_CONSTRUCT) == ()


@pytest.mark.parametrize(
    ("hide", "warned"),
    [
        (lambda g: OwnEach(bound=g), ["lcel-composition-not-stock"]),
        (
            lambda g: RunnableAssign(mapper=spoofing_mapper_class()(graph=g)),
            ["lcel-composition-not-stock"],
        ),
        (lambda g: RunnableBranch((g, RunnableLambda(_body)), RunnableLambda(_body)), []),
    ],
    ids=["a-declined-composite", "a-declined-mapper", "a-branchs-condition"],
)
def test_what_a_records_lower_bound_leaves_out(
    hide: Callable[[Any], Any], warned: list[str]
) -> None:
    """The sentence a record on an LCEL fragment ends with names where a graph stands unseen: held by
    a composite the walk declines, or as a branch's condition. Beside a graph the walk does meet, a
    second one held so has no record; the first one's says such a one is invisible."""
    envelope = gebra.extract(compiled_graph() | hide(compiled_graph()))

    (record,) = envelope.disclosures
    assert record.node == "%seq[0]"
    assert constructs(envelope) == warned
    assert "a composite it declines, a branch's condition" in record.message


def test_a_class_liar_claiming_a_compiled_graph_is_one_node_and_its_builder_is_never_read() -> None:
    """DEC-40 §4's tripwire: a ``__class__`` liar claiming ``CompiledStateGraph`` as a sequence
    step — one node, disclosed once, its ``builder`` never read (the fixture's ``builder`` raises).
    The disclosure shows the concrete-class ``isinstance`` read the lie and believed it — the liar's
    own type is no ``Pregel``. What is read of it — each name, by each reader, as many times — is
    exactly what is read of a twin claiming a plain ``Runnable``, which is not disclosed; among it one
    ``__class__`` read by ``_emit_frame``, the concrete check's, which the twin's check makes too."""

    def read_names(impostor: ClassLiar) -> tuple[ExtractionEnvelope, Counter[tuple[str, str]]]:
        chain = RunnableLambda(_body) | impostor  # type: ignore[operator]
        RECORDED.clear()
        envelope = gebra.extract(chain)
        return envelope, Counter(RECORDED)

    envelope, reads = read_names(GraphLiar())
    twin_envelope, twin_reads = read_names(RunnableLiar())
    RECORDED.clear()

    assert ids(envelope) == ids(twin_envelope) == ["%seq[0]", "%seq[1]"]
    assert [d.node for d in envelope.disclosures] == ["%seq[1]"]
    assert twin_envelope.disclosures == ()
    assert reads == twin_reads
    assert reads[("__class__", "_emit_frame")] == 1
    assert not [what for what, _ in reads if what == "builder"]


def test_one_graph_held_twice_is_disclosed_once_per_mount() -> None:
    """ "Once per mount, at the fragment child's id": two children holding one graph object are two
    mounts, two records in node-id order."""
    graph = compiled_graph()

    envelope = gebra.extract(RunnableParallel(a=graph, b=graph))

    assert [d.node for d in envelope.disclosures] == ["%map[a]", "%map[b]"]


# ── the stamp ────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", sorted(sl.FRAGMENT_CASES))
def test_the_stamp_is_the_documents_floor(name: str) -> None:
    """IR-SPEC §8 (DEC-40 §3.6): the emitter stamps the lowest sufficient minor, read off the built
    document (DEC-51 §3.11). An ``assign``, ``each`` or ``leaf`` segment in a node id requires
    ``"1.2"``, and in these cases nothing else does; a child that carries a declared 1.2 slot under
    ids of the older tokens is in ``test_declared_slots.py``."""
    envelope = gebra.extract(sl.FRAGMENT_CASES[name].build())
    tokens = {
        segment.synthetic_kind
        for node in envelope.ir.nodes
        for segment in parse_node_id(node.id).segments
    }

    assert (envelope.ir.ir_version == "1.2") is bool(tokens & {"assign", "each", "leaf"})
    assert envelope.ir.ir_version == lowest_ir_version(envelope.ir)


# ── the pairs: what gebra 0.2.0 wrote, and the re-extraction ─────────────────────────────

TAKEN = json.loads((Path(__file__).parent / "lcel_tokens_0_2_0.json").read_text(encoding="utf-8"))[
    "sources"
]

PAIRS = ("assign-child", "runnable-assign-child", "each-child", "each-binding-child")


@pytest.mark.parametrize("name", PAIRS)
def test_an_assign_or_each_child_re_extracts_to_a_pure_format_migration(name: str) -> None:
    """IR-SPEC §5.3 and §8 (DEC-40 §3.7): the document the released 0.2.0 wrote and this line's
    re-extraction are a format-migration pair, 1.0 → 1.2; the frame's child keeps its id, the ids
    beneath it are new, and the newer document down-projected to the older floor is the older
    document byte for byte apart from ``ir_version`` — no residual, no S, F or E move. (DEC-45 §3.7
    asks the same of a source that also holds a shape it adds an edge to. None here does: those
    are builder-path routing shapes, and the §5 walk runs on no builder's node; see the next
    test.)"""
    older = WorkflowIR.model_validate_json(TAKEN[name]["document"])
    newer = gebra.extract(sources.SOURCES[name]()).ir

    migration = format_migration(older, newer)
    assert migration is not None
    assert (migration.from_ir_version, migration.to_ir_version) == ("1.0", "1.2")
    assert changed_components(older, newer) == frozenset()
    projected = down_project(newer, "1.0").model_copy(update={"ir_version": "1.0"})
    assert canonical_bytes(projected) == canonical_bytes(older)
    assert {node.id for node in older.nodes} < {node.id for node in newer.nodes}


def test_no_builder_node_is_read_by_the_fragment_walk() -> None:
    """Why DEC-45 §3.7's pair has no ``assign``/``each`` instance in this build: a builder node
    bound to a chain holding an assign is one node on the builder path — the §5 walk is not wired
    into a ``StateNodeSpec.runnable`` read (``lcel.stitch_fragment``'s seam has no builder caller)
    — so no document this build writes carries an ``assign`` or ``each`` id beside a builder's
    routing, the shapes DEC-45 adds an edge to."""
    builder = StateGraph(_GraphState)
    chain: Runnable[Any, Any] = RunnablePassthrough.assign(extra=RunnableLambda(_body))
    builder.add_node("chain", chain)
    builder.add_edge(START, "chain")
    builder.add_edge("chain", END)

    envelope = gebra.extract(builder)

    assert ids(envelope) == ["chain"]
    assert envelope.ir.ir_version == "1.0"


def test_a_compiled_graph_child_re_extracts_to_the_same_document() -> None:
    """The disclosure rides outside hash scope: a chain holding a compiled graph re-extracts to the
    bytes 0.2.0 wrote, and only the envelope gains the record."""
    older = WorkflowIR.model_validate_json(TAKEN["graph-child"]["document"])
    envelope = gebra.extract(sources.SOURCES["graph-child"]())

    assert canonical_bytes(envelope.ir) == canonical_bytes(older)
    assert [d.node for d in envelope.disclosures] == ["%seq[1]"]


@pytest.mark.parametrize("name", ("passthrough-root", "prompt-root", "assign-root", "each-root"))
def test_a_root_0_2_0_refused_gets_a_first_document_never_a_pair(name: str) -> None:
    """IR-SPEC §5.3 (DEC-40): "a bare runnable 1.0/1.1 refused at the root — a ``leaf``, or an
    ``assign``/``each`` root — yields a first document, never a pair": 0.2.0 refused each of these
    at the root, and this line writes a ``"1.2"`` document for it."""
    assert TAKEN[name]["refused"] == "construct-not-carried"

    newer = gebra.extract(sources.SOURCES[name]()).ir

    assert newer.ir_version == "1.2"
    assert len(newer.nodes) >= 1
