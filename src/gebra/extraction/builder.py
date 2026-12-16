"""``StateGraph`` (builder) extraction — the INTROSPECTION-SPEC §3 rule set.

Normative authority: INTROSPECTION-SPEC §3 (the per-attribute mapping table), §2 (the
degenerate-input rule and the error posture), §8 (the warnings taxonomy), and IR-SPEC §4.2
(what ``entry``/``finish`` mean as sentinel incidences), all under the §1 never-invokes
discipline and DEC-06's builder-authoritative ruling.

**The whole path is attribute reads and the ``isinstance`` checks §1 rule 3 licenses.** §1 rule 3
fixes the permitted operations; this module uses a narrow subset of them — it reads
``builder.nodes``, ``.edges``, ``.waiting_edges`` and ``.branches``, plus four members of each
``StateNodeSpec``, and class-checks what it finds there — and invokes no method of those
objects. No node function, router or ``Runnable`` is invoked, ``compile()`` is never called (§1
rule 2), no type hint is evaluated, and no network connection is opened. What an ``isinstance``
on an author's object can still reach — an attribute access on the object, and ``abc`` hooks
outside it — is stated, as measured, at :func:`_mounts_compiled_graph`.
``tests/extraction/test_builder.py`` is the tripwire that holds this to account, in a fresh
interpreter where every sentinel raises and ``StateGraph.compile`` is taken away.

**Reading the code against the spec.** :func:`_read` is a transcription of §3's table, one
private function per row, so a reviewer can check the rows off one at a time. The rows that
belong to other cards are named where they would go rather than left to be noticed:

* ``StateNodeSpec.runnable`` — §3 reads this member "for exactly four purposes", and this
  path performs three of them. **Contract attachment** (ii), through
  :mod:`gebra.extraction.contracts`, which walks the ANNOTATION §6 wrapper chain and runs the
  §3 precedence chain (decorator > tool-carried > sidecar > inference) over what it finds — so
  a node's ``annotations`` carries the resolved contract together with the ``retry_policy`` §3
  projects from the builder, and a node with neither carries none at all. **Digest
  computation** (iii), through :mod:`gebra.extraction.digests`. And **subgraph expansion and
  disclosure** (iv), through :mod:`gebra.extraction.children`: a node whose bound object is itself
  a compiled graph is a directly mounted subgraph, carried with that graph as its ``subgraph`` —
  read by these same rules — or, where it is left unexpanded, as that one node, disclosed with the
  reason (ratified — DEC-39). Fragment discovery (i) is not wired at this level.
* ``.channels``/state schema — read here, by :mod:`gebra.extraction.state`, which owns the
  §3 ``state`` row end to end (the type/reducer/optional projection, the §6.3 collapse, and
  the managed values, marked Σ entries from ir 1.2 — DEC-40 §3.4, DEC-46, DEC-50).
* ``runtime`` — interrupts and the checkpointer are compiled-level surfaces that §3 records
  as "absent (never guessed) at builder level" (§7.1). ``recursion_limit`` is the one
  ``runtime`` sub-slot that is declared rather than compiled-level, "emitted at every level
  where a declaration resolves" (§3, ratified — DEC-36): the builder's own
  ``__gebra_runtime__``, read from its instance dictionary, over the sidecar's ``[runtime]``
  table (:mod:`gebra.extraction.runtime`). So the block is present here exactly when a
  declaration resolves, carrying that slot alone, and absent otherwise.

**Where this path stops — the boundary refusals, and why only these.** §2 puts hard failure
at the object boundary and nowhere else ("extraction is total over supported objects"), so a
construct this path cannot map is warned inside the IR rather than raised. These routing and
wiring shapes are still refused, because for each every other option is ruled out in terms:

* A non-string routing label outside the one form INTROSPECTION-SPEC §6 admits. ir 1.0/1.1
  types a ``path_map`` key ``str`` and the substrate types it ``Hashable``; §6 spells a ``str``
  instance verbatim and a plain ``Enum`` member whose stored value is an exact ``str`` by that
  value (DEC-32, amended by DEC-38 — the dispatch is
  :func:`gebra.extraction.routing.spell_routing_label`), and refuses everything else. Coercing
  would fix a digest surface by improvisation *and* run the label's own ``__str__``.
* A routing *target* that is not a string. Targets are node names or END; the admission is
  for labels only (DEC-38 §3.5), so a member in a target position is refused before any
  comparison, hashing or escaping can run one of its methods.
* Two declared routing labels resolving to one ``path_map`` key after projection — NFC
  normalization, or an admitted enum member's stored value meeting a string label (DEC-32
  ruling 2, its reach restated at DEC-38: an error, never a merge — a merged key silently drops
  a declared edge from ``graph_version``).
* A ``.branches`` router's or the conditional entry's ``BranchSpec.ends`` that is neither
  ``None`` nor a ``dict`` (DEC-45 §3.2): there the declaration binds dispatch, and the IR can
  carry a declared target set only as read, so a holder this path does not read is refused by
  its type alone, empty or not — never emitted as ``kind: dynamic``, which would state that
  targets the author declared are not statically known.
* A ``path_map`` label a ``conditional`` edge carries, or a branch name written as its
  ``condition``, whose NFC form holds a lone surrogate (DEC-50 §3.5, §3.10): IR-SPEC §6.1 step 6
  cannot encode it, and the declaration binds dispatch, so it has no carrier.
* A ``waiting_edges`` group or member holder that is no ``tuple``, read no further, or a member
  or target that is no ``str`` or has no node id (DEC-50 §3.6).

Inside an expanded child each of these is the child's refusal and not the parent's: the child is
left unexpanded and disclosed (:mod:`gebra.extraction.children`).

Everything else extracts. In particular ``StateNodeSpec.ends`` — which the substrate fills
from ``destinations=`` **and from a ``Command[Literal[...]]`` return annotation** — is
emitted, not refused, a holder of a type this path does not read included (DEC-45 §3.3: a
``dynamic`` edge with no ``condition``); and a router that declares **no** targets is no longer
refused either (below), an empty ``path_map`` included (DEC-45 §3.1).

**§6's classification, which is this module's other half.** Two rules meet on every routing
declaration:

* *The kind.* :mod:`gebra.extraction.routing` reads the declaration's own **declared
  return-type hint** — never its body (§6, §1) — and a hint naming ``Send`` classifies the
  declaration ``kind: send``. Everything else, including an unreadable hint and no hint at
  all, is ``kind: conditional``: the pole §6 sends an unclassifiable router to, because a
  conditional edge over declared targets claims strictly less than a send template does.
* *The targets.* Classification "licenses the kind only": emitting either kind needs declared
  targets. A declaration with none is §6's targetless form and emits
  ``{from, kind: dynamic, condition}`` (ratified — DEC-28, 2026-08-09, ir 1.1; PD-041
  resolves the disposition DEC-18 D4 deferred) plus the ``unsupported-construct`` §8 keeps for
  dynamic dispatch. The DEC-18 fences are untouched and are why the new kind exists at all:
  ``path_map: {}`` would silently assert "complete and empty" on a ``conditional`` edge, and
  omitting the edge would delete the router from hash scope and turn a warning into a P-01
  FATAL false positive. The ``dynamic`` kind has no ``path_map`` member to leave empty and is
  in hash scope like any other edge.

**And §6's third rule, the codomain.** A ``Literal[...]`` return hint declaring a codomain
*distinct* from the declared ``path_map`` is written, from ``ir_version`` 1.2, as the edge's
``codomain`` member (ratified — DEC-40 §3.1) — never merged into ``path_map``; an agreeing hint
restates the edge and is written nowhere, and a hint that declares no codomain — a member the
dispatch cannot spell, or a union mixing a ``Literal`` with another member — is warned and
carries none, never a partial set. The rule is a ``.branches`` router's only: a node routing
declaration (``StateNodeSpec.ends``) is keyed by its *targets*, and the ``Command[Literal[...]]``
hint beside it names goto targets too, so comparing that hint with the declaration's labels would
find a disagreement on every ``destinations=`` dict whose labels are not its targets. The
provenance record ``extracted_from.router_codomains`` that 1.0/1.1 output wrote for a distinct
hint is no longer written — beside a carried ``codomain`` or for a hint with none (DEC-50 §3.11);
the envelope member stays.

**The other two 1.2 slots.** A ``waiting_edges`` all-of barrier is carried on its target node's
``barriers`` member beside the node's ordinary in-edges, disclosed ``barrier-read-per-edge``, and
``barrier-flattened`` is never emitted (DEC-40 §3.3; :func:`_read_waiting_edges`); a managed
value the builder holds as no channel is a Σ entry marked ``managed`` (DEC-40 §3.4;
:mod:`gebra.extraction.state`). Every 1.2 construct floors the document's stamp at ``"1.2"``, and
a document carrying none stamps as before — the stamp is read off the built document
(:func:`~gebra.extraction.base.stamped`).

**The two declared 1.2 slots.** ``projection`` and ``join_key`` reach a node through the
ANNOTATION-API-SPEC §3 chain like every annotatable slot (:func:`_read_contracts`). ``join_key``
needs nothing more; a ``projection`` stays only on a node whose IR entry carries a ``subgraph``
— §3's carrier condition, which can be read only once the level's mounts are expanded
(:meth:`_Reading.settle_carriers`, called at the end of
:func:`~gebra.extraction.children.expand_mounts`); on any other node it is rejected with an
``annotation-invalid`` (DEC-39 §3.5).
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Final, Literal, NamedTuple, NoReturn, TypeGuard, cast

from langgraph.graph import END, START
from langgraph.pregel import Pregel
from langgraph.pregel.protocol import PregelProtocol
from langgraph.types import RetryPolicy as SubstrateRetryPolicy

from gebra.annotations.contract import NodeContract
from gebra.annotations.inference import SourceCache
from gebra.annotations.resolve import Surface
from gebra.annotations.sidecar import SidecarReading
from gebra.extraction.base import ObjectFamily, holds_lone_surrogate, stamped, type_identity
from gebra.extraction.contracts import resolve_level_node, settle_projection, state_schema_of
from gebra.extraction.digests import NodeDigests, digests_for
from gebra.extraction.disclosures import (
    DIRECT_MOUNT_READ,
    NO_GETTER_ON_A_BUILDER,
    ExtractionDisclosure,
    LevelReads,
    UnexpandedMount,
    barrier_read_per_edge,
    in_disclosure_order,
    node_id_order,
    unexpanded_mount_disclosures,
)
from gebra.extraction.envelope import (
    CompiledSurfaces,
    ExtractedFrom,
    ExtractionEnvelope,
)
from gebra.extraction.errors import ExtractionError, ExtractionErrorReason
from gebra.extraction.routing import RouterHint, declared_return_hint, spell_routing_label
from gebra.extraction.runtime import DeclaredLimit, read_builder_declaration
from gebra.extraction.sidecar import sidecar_warnings, unknown_node_warnings
from gebra.extraction.state import read_state
from gebra.extraction.warnings import ExtractionWarning, ExtractionWarningCode, at_level
from gebra.ir.canonical import canonical_foreign_bytes
from gebra.ir.identity import RESERVED_SEGMENTS, NodeIdError, escape_segment, join_node_id
from gebra.ir.models import (
    Annotations,
    ConditionalEdge,
    DynamicEdge,
    Edge,
    Node,
    NormalEdge,
    RetryPolicy,
    Runtime,
    SendEdge,
    StateField,
    Subgraph,
    WorkflowIR,
)

if TYPE_CHECKING:
    from langgraph.graph.state import StateGraph

    from gebra.extraction.dispatch import Dispatch

__all__ = ["BuilderExtraction", "extract_builder", "read_builder"]

#: The IR spelling of the END sentinel inside a ``path_map`` (IR-SPEC §2.4/§4.2 (m3)).
#:
#: The substrate stores the raw ``"__end__"`` in ``BranchSpec.ends``, while the ledger and
#: IR-SPEC bless only the literal ``"END"``; §3 says "``BranchSpec.ends`` → ``path_map`` when
#: present" and never states the translation. This is the forced reading recorded with
#: DEC-18: ``"__end__"`` is a reserved segment the IR never emits (§5.1), so passing it
#: through would make P-01 report a target that does not exist — one direction is viable and
#: this is it.
END_LABEL: Final = "END"

#: The dict keys view type, taken from an exact ``dict`` and never from a holder (DEC-45 §3.4):
#: its metaclass is ``type``, and its one subclass is ``odict_keys``, a C type Python code cannot
#: derive from.
_DICT_KEYS: Final[type[Any]] = type({}.keys())


def extract_builder(
    dispatch: Dispatch, /, *, sidecar: SidecarReading | None = None
) -> ExtractionEnvelope:
    """Extract an uncompiled ``StateGraph`` into the core IR and its provenance envelope.

    The §3 rule set, and only it: topology, entry/finish wiring, and the per-node surfaces
    the builder itself declares. The builder's own compiled-only surfaces are recorded absent
    (§2 dispatch table, "§3 only"), never guessed; a graph it mounts is a compiled object, whose
    own are read with it (:mod:`gebra.extraction.children`).

    Args:
        dispatch: The §2 classification decision. Its ``builder`` is the ``StateGraph`` §3
            applies to and is what this path reads; ``workflow`` is what any boundary
            refusal names, per §2.
        sidecar: The ANNOTATION §2 sidecar reading for this extraction — already discovered,
            parsed and validated by the entry point. Its **path** is recorded in
            ``extracted_from``, its findings ride the envelope, and its entries are the §3
            tier-3 contribution to each node's resolved contract — filling only the slots the
            decorator and the tool-carried schema left open (DEC-07). ``None`` — for a direct
            call that bypasses the entry point — means "no sidecar", not "not looked for":
            this path never runs the discovery walk itself, since §2 puts exactly one lookup
            per extraction and the entry point is where it happens.

    Returns:
        The envelope: the core IR, its provenance, the structured warnings and the
        disclosures. Warning order is by source: the sidecar's own file-level findings, then
        the §3 reading's, then the graph-level declaration's (an ill-formed
        ``__gebra_runtime__``, a sidecar ``[runtime]`` object that differs from it), then the
        unmatched-key findings — which come last because they are the one sidecar fact that
        cannot be known before the node set exists, every level's nodes included. Within the §3
        reading, an expanded child's own warnings follow its parent's. The disclosures are, in the
        §8 order, one ``recursion-limit-bound-without-justification`` record per expanded child
        that binds a limit its own builder does not declare (DEC-48 §3.2), and one
        ``subgraph-read-as-one-node`` record per mount left unexpanded, at any level (DEC-39) —
        at the top level the direct-mount read is the only subgraph read, since an uncompiled
        builder has no ``get_subgraphs()`` to ask, and at each expanded child level, a compiled
        object, that level's own discovery is made beside it (DEC-48 §3.6) — and one
        ``barrier-read-per-edge`` record per node carrying ``barriers``, at any level (DEC-40
        §3.3). ``runtime`` carries ``recursion_limit`` alone when a declaration resolves, and is
        absent otherwise.

    Raises:
        ExtractionError: at the object boundary — a node name, a routing target or a
            ``waiting_edges`` member or target with no representable node id (a target that is
            not a string has none), a ``waiting_edges`` group or member holder that is no
            ``tuple``, a routing label §6's dispatch cannot spell, a ``conditional`` edge's label
            or a router's branch name holding a lone surrogate, or two routing labels that
            collide after projection. Never a silent partial IR (§2); nothing about the sidecar
            is ever raised (§2 puts that surface wholly at warning grade).
    """
    return read_builder(dispatch, sidecar=sidecar).envelope


@dataclass(frozen=True)
class BuilderExtraction:
    """The §3 extraction and the facts the compiled path layers on that it cannot re-derive.

    Attributes:
        envelope: What :func:`extract_builder` returns.
        declared: The ``runtime.recursion_limit`` declaration the ladder resolved and the surface
            it came from, or ``None``. The compiled path needs the surface — a binding that
            contradicts the declaration names it (ANNOTATION-API-SPEC §3) — and reading the
            builder's dictionary a second time to learn it would also report its findings
            twice.
        unexpanded: The mounts left unexpanded, at every level — the direct mounts, and a child
            level's mounts only that level's discovery found. The compiled path discloses them
            itself, since its own read of the top level may have seen the same nodes.
        levels: The subgraph reads each expanded child level made, by its carrier's id — the
            direct-mount read and the level's own discovery (DEC-48 §3.6).
    """

    envelope: ExtractionEnvelope
    declared: DeclaredLimit | None
    unexpanded: tuple[UnexpandedMount, ...] = ()
    levels: dict[str, LevelReads] = field(default_factory=dict)


def read_builder(
    dispatch: Dispatch, /, *, sidecar: SidecarReading | None = None
) -> BuilderExtraction:
    """:func:`extract_builder`'s reading, with the resolved declaration beside the envelope.

    The one place the §3 rule set runs: :func:`extract_builder` returns its envelope, and the
    builder-primary compiled path (§4.3 rule 1) layers its compiled-level facts on the same
    reading, so the two documents of one source cannot disagree about anything §3 decides.
    """
    builder = dispatch.builder
    if builder is None:  # pragma: no cover - classify() sets it for every BUILDER dispatch
        raise ExtractionError.for_object(
            dispatch.workflow,
            "the builder extraction path was reached without a StateGraph to read",
            reason=ExtractionErrorReason.EXTRACTOR_NOT_REGISTERED,
            family=ObjectFamily.BUILDER,
        )
    annotations = SidecarReading() if sidecar is None else sidecar
    reading = _Reading()
    _read(builder, reading, workflow=dispatch.workflow, sidecar=annotations)
    expand_mounts(reading, sidecar=annotations, path=((builder, None),))
    declaration = read_builder_declaration(builder, annotations)
    # The top level handed in as a builder has no getter of its own; each expanded child level's
    # reads are its own (DEC-48 §3.6).
    top = LevelReads(performed=(DIRECT_MOUNT_READ,), unseen=NO_GETTER_ON_A_BUILDER)
    ir = reading.ir(
        None
        if declaration.declared is None
        else Runtime(recursion_limit=declaration.declared.limit)
    )
    envelope = ExtractionEnvelope(
        ir=ir,
        extracted_from=ExtractedFrom(
            source=type_identity(dispatch.workflow),
            family=ObjectFamily.BUILDER,
            sidecar=None if annotations.path is None else str(annotations.path),
            managed_state_keys=reading.managed_state_keys,
            child_levels=reading.levels_by_carrier(),
        ),
        warnings=(
            *sidecar_warnings(annotations),
            *reading.warnings,
            *declaration.warnings,
            *unknown_node_warnings(annotations, _every_id(ir.nodes)),
        ),
        disclosures=in_disclosure_order(
            (
                *reading.disclosures,
                *unexpanded_mount_disclosures(reading.unexpanded, top=top, children=reading.levels),
            )
        ),
    )
    return BuilderExtraction(
        envelope=envelope,
        declared=declaration.declared,
        unexpanded=tuple(reading.unexpanded),
        levels=dict(reading.levels),
    )


def _every_id(nodes: Sequence[Node]) -> Iterator[str]:
    """Every node id of a document, its subgraph levels' included — what a sidecar can key."""
    for node in nodes:
        yield node.id
        if node.subgraph is not None:
            yield from _every_id(node.subgraph.nodes)


class _NodeRead(NamedTuple):
    """One node as the builder reading holds it: the name's built-in ``str`` reading, the
    node id escaped from it, and the node's ``StateNodeSpec`` — taken together from one
    iteration of ``builder.nodes``, so no later row looks a node up by its name (a lookup
    hashes the name object, and a ``str`` subclass's own ``__hash__`` would run)."""

    name: str
    node_id: str
    spec: Any


@dataclass
class _Reading:
    """What one pass over a builder has read so far — one level of a document.

    A mutable collector rather than threaded return values, because four §3 rows contribute
    to overlapping outputs: ``.edges`` and ``.waiting_edges`` both produce ``normal`` edges
    *and* finish members, and ``.edges`` and ``.branches[START]`` both produce entry members.
    Keeping one collector lets each row function stay a readable transcription of its row.

    Every collection is emitted in a **sorted** order rather than in the substrate's
    iteration order. That is not cosmetic: ``builder.edges`` and ``builder.waiting_edges``
    are ``set``s, whose iteration order varies with the process's string-hash seed, so an
    unsorted emission would make two extractions of one unchanged builder compare unequal as
    models. Canonicalization sorts everything again before hashing (IR-SPEC §6.2), so this
    fixes the *model*, which is what a test, a golden or a cache compares.

    The comparator here is Python's own code-point order, not the UTF-16 code-unit order
    §6.2 fixes for canonical form. The two differ only between supplementary-plane characters
    and U+E000–U+FFFF, and the difference is unobservable: what the model needs is *a* total
    deterministic order, and canonicalization re-sorts before any byte is hashed, so the two
    can never disagree about a digest or a golden.
    """

    nodes: list[_NodeRead] = field(default_factory=list)
    """One entry per ``builder.nodes`` key, in the builder's order (§3 row 1)."""

    normal_edges: set[tuple[str, str]] = field(default_factory=set)
    barriers: dict[str, set[tuple[str, ...]]] = field(default_factory=dict)
    """Each node's ``waiting_edges`` groups of two or more distinct members, by target id — each
    group its members' ids in node-id order, so a permuted duplicate is the same group (§3
    ``.waiting_edges``; DEC-40 §3.3)."""

    conditional_edges: list[Edge] = field(default_factory=list)
    """Every routing-declaration edge, in reading order — ``conditional``, ``send``, ``dynamic``.

    The name is §3's ("one ``conditional`` edge group per §6") and predates the classification;
    what it holds is the whole §6 output for the ``.branches`` and ``ends`` rows, which is a
    single list precisely because the kind is decided per declaration rather than per row.
    """

    entry: set[str] = field(default_factory=set)
    finish: set[str] = field(default_factory=set)
    retry_policies: dict[str, RetryPolicy] = field(default_factory=dict)
    contracts: dict[str, NodeContract] = field(default_factory=dict)
    """The ANNOTATION §3 resolved contract per node id — the four tiers, already elected."""

    projection_surfaces: dict[str, Surface] = field(default_factory=dict)
    """The tier each resolved ``projection`` came from, by node id — what §3's carrier
    condition names when it rejects one (:meth:`settle_carriers`)."""

    digests: dict[str, NodeDigests] = field(default_factory=dict)
    """What INTROSPECTION §7.4 had to say per node id — only the carriers get an entry."""

    state: dict[str, str | StateField] | None = None
    """Σ in canonical representation, or ``None`` when the schema declares no key (§2.2)."""

    managed_state_keys: tuple[str, ...] = ()
    """The managed-value keys, for the top level's provenance list (§3; DEC-40 §3.4)."""

    carrier: str | None = None
    """The id of the node whose mounted graph this level is; ``None`` at the top level."""

    prefix: tuple[str, ...] = ()
    """The carrier's segments, which every id of this level begins with (IR-SPEC §3.8, §5.1)."""

    subgraphs: dict[str, Subgraph] = field(default_factory=dict)
    """The expanded children of this level, by carrier id — §3 row (iv)."""

    child_levels: dict[str, CompiledSurfaces] = field(default_factory=dict)
    """The provenance record of each expanded child, here and beneath, by carrier id (DEC-48
    §3.2)."""

    disclosures: list[ExtractionDisclosure] = field(default_factory=list)
    """The binding disclosures of the expanded children, each naming its level, and the
    ``barrier-read-per-edge`` record of each node carrying ``barriers``, here and beneath, each
    naming its node."""

    unexpanded: list[UnexpandedMount] = field(default_factory=list)
    """The mounts left unexpanded, here and beneath — §3 row (iv) and each child level's
    discovery (§4.1), disclosed."""

    levels: dict[str, LevelReads] = field(default_factory=dict)
    """The subgraph reads of each expanded child level beneath this one, by carrier id."""

    at: str | None = None
    """The node whose routing is being read, so a refusal raised meanwhile can be placed."""

    warnings: list[ExtractionWarning] = field(default_factory=list)
    end_labelled: bool = False
    """Whether some ``path_map`` label is valued ``"END"`` — the (m3) half of the D2 test."""

    conditional_entry: bool = False
    """Whether ``branches[START]`` exists at all — the other half of the D2 entry test."""

    def warn_unsupported(
        self,
        construct: str,
        why: str,
        *,
        location: Mapping[str, Any],
        ir_partial: bool,
        node: str | None = None,
        of_the_level: bool = False,
    ) -> None:
        """Record one ``unsupported-construct``, carrying its §8 row's four facts.

        ``of_the_level`` says the record's subject is this level itself — its wiring, its
        conditional entry — rather than a node of it, which is what a child's record then has to
        name (§8, "A record about a child level"; DEC-48 §3.3). A record that names a node, in
        ``node`` or in its ``location``, is placed by that node's full path already.
        """
        record = ExtractionWarning(
            code=ExtractionWarningCode.UNSUPPORTED_CONSTRUCT,
            message=f"{construct}: {why}",
            node=node,
            detail={
                "construct": construct,
                "location": dict(location),
                "why": why,
                "ir_partial": ir_partial,
            },
        )
        self.warnings.append(at_level(record, self.carrier) if of_the_level else record)

    def shown(self, name: str, node_id: str) -> str:
        """How this level's messages name a node: as its source does at the top level, and by its
        full path inside a child, where the same name may stand at every level."""
        return name if self.carrier is None else node_id

    def ir(self, runtime: Runtime | None = None) -> WorkflowIR:
        """Assemble the core IR from what was read (IR-SPEC §2.1).

        ``runtime`` is the one block this reading does not collect itself: at builder level it
        carries ``recursion_limit`` alone, when a declaration resolves (§3, DEC-36), and is
        ``None`` — the slot absent — otherwise.
        """
        edges = self._edges()
        nodes = self._nodes()
        # IR-SPEC §8's minimal-stamping policy (ratified — DEC-28; DEC-39 §3.3; DEC-40 §3.6): the
        # lowest minor sufficient for what this document actually contains, read off the built
        # document — so the stamp cannot disagree with it: there is no second place to keep in
        # step, and a declared `projection` or `join_key` floors it as any 1.2 construct does.
        return stamped(
            lambda stamp: WorkflowIR(
                ir_version=stamp,
                entry=_collapse(self.entry),
                finish=_collapse(self.finish),
                state=self.state,
                nodes=nodes,
                edges=edges,
                runtime=runtime,
            )
        )

    def subgraph(self, runtime: Runtime | None) -> Subgraph:
        """This level as its carrier's ``subgraph`` (IR-SPEC §3.8): the same six members, under
        the same rules, its ``runtime`` the caller's to read. An empty Σ is no ``state`` member
        (DEC-43 §3.3), as at the top level."""
        return Subgraph(
            entry=_collapse(self.entry),
            finish=_collapse(self.finish),
            state=self.state,
            nodes=self._nodes(),
            edges=self._edges(),
            runtime=runtime,
        )

    def settle_carriers(self) -> None:
        """§3's carrier condition over this level, once its mounts are expanded (DEC-39 §3.5).

        A ``projection`` stays on a node whose IR entry carries a ``subgraph`` — a direct mount
        this level expanded — and is rejected with an ``annotation-invalid`` on any other node:
        a node with no mount, and a mount left unexpanded, whatever its reason. The record
        follows the level's own records and its children's, which are in by now.
        """
        for node_id in sorted(self.contracts):
            contract = self.contracts[node_id]
            if contract.projection is None:
                continue
            kept, warnings = settle_projection(
                node_id,
                contract,
                self.projection_surfaces.get(node_id),
                carries_subgraph=node_id in self.subgraphs,
            )
            self.contracts[node_id] = kept
            self.warnings.extend(warnings)

    def groups(self, node_id: str) -> tuple[tuple[str, ...], ...] | None:
        """The node's ``barriers`` in canonical order (IR-SPEC §6.2), or ``None`` for none:
        each group's members as an identifier set — node-id order, the UTF-16 code units — and
        the groups by the ``edges[]`` comparator, each group's own canonical serialization."""
        held = self.barriers.get(node_id)
        if held is None:
            return None
        return tuple(sorted(held, key=_group_order))

    def levels_by_carrier(self) -> dict[str, CompiledSurfaces] | None:
        """The expanded children's provenance records in the node-id order of their carriers (the
        ledger §6 comparator), or ``None`` where no child was expanded."""
        carriers = sorted(self.child_levels, key=node_id_order)
        return {carrier: self.child_levels[carrier] for carrier in carriers} or None

    def _nodes(self) -> tuple[Node, ...]:
        return tuple(
            Node(
                id=node_id,
                annotations=_annotations(
                    self.retry_policies.get(node_id),
                    self.contracts.get(node_id),
                    self.digests.get(node_id),
                ),
                subgraph=self.subgraphs.get(node_id),
                barriers=self.groups(node_id),
            )
            for node_id in sorted(node.node_id for node in self.nodes)
        )

    def _edges(self) -> tuple[Edge, ...]:
        normal = tuple(
            NormalEdge(kind="normal", **{"from": source}, to=target)
            for source, target in sorted(self.normal_edges)
        )
        return (*normal, *self.conditional_edges)


def _group_order(group: tuple[str, ...]) -> bytes:
    """A ``barriers`` group's sort key: its own canonical JCS serialization (IR-SPEC §6.2's
    ``edges[]`` comparator), its members node ids — exact ``str``s with a UTF-8 form."""
    return canonical_foreign_bytes(list(group))


def _collapse(wired: set[str]) -> str | tuple[str, ...]:
    """A wired sentinel set in its canonical representation (IR-SPEC §6.3).

    "``entry``/``finish`` serialize as a scalar node id iff the wired set is a singleton, and
    as a list otherwise … ``gebra.extract()`` emits these collapsed forms **directly**." So
    the collapse happens here rather than being left to canonicalization: an extracted model
    is compared against goldens and against other extractions as a *model*, and only one of
    the two representations is the canonical one.

    The empty set collapses to the empty list — the ratified form for "no statically known
    sentinel wiring" (DEC-18), and the reason the list branch carries no lower bound.
    """
    if len(wired) == 1:
        return next(iter(wired))
    return tuple(sorted(wired))


def _annotations(
    retry_policy: RetryPolicy | None,
    contract: NodeContract | None,
    digests: NodeDigests | None,
) -> Annotations | None:
    """The node's ``annotations``: the resolved contract, the retry policy, the §7.4 digests.

    Three sources, and none of them can collide: ``retry_policy`` is the one slot §3 projects
    from the builder and ``prompt_digest``/``config_digest`` are the two the extractor computes
    (§7.4), and ANNOTATION §1 puts all three "out of annotation reach" precisely so that the
    declaration surfaces cannot reach them ("extracted or computed, never annotated").
    Everything else comes from the ANNOTATION §3 chain, already elected per slot.

    A node with none of the three carries no ``annotations`` object rather than an empty one,
    so the absence round-trips through omit-normalization as absence (IR-SPEC §6.3). An *empty*
    resolved contract is the same absence: §3 fills a slot or leaves it open, and a contract
    that filled none says nothing.
    """
    members: dict[str, object] = (
        {slot: contract.slot_value(slot) for slot in contract.declared_slots()}
        if contract is not None
        else {}
    )
    if retry_policy is not None:
        members["retry_policy"] = retry_policy
    if digests is not None:
        if digests.prompt is not None:
            members["prompt_digest"] = digests.prompt
        if digests.config is not None:
            members["config_digest"] = digests.config
    if not members:
        return None
    return Annotations.model_validate(members)


def _read(
    builder: StateGraph[Any],
    reading: _Reading,
    *,
    workflow: object,
    sidecar: SidecarReading,
) -> None:
    """One pass over the builder — §3's table, row by row, in dependency order.

    ``reading`` says which level of the document the pass is for: an empty one for the top
    level, one holding its carrier for an expanded child's. That level's own mounts are its
    caller's to expand next (:func:`~gebra.extraction.children.expand_mounts`), so a refusal
    raised here is this level's and no other's.
    """
    _read_nodes(builder, reading, workflow=workflow)
    _read_node_specs(builder, reading, workflow=workflow)
    _read_edges(builder, reading, workflow=workflow)
    _read_waiting_edges(builder, reading, workflow=workflow)
    _read_branches(builder, reading, workflow=workflow)
    _read_state(builder, reading)
    _read_contracts(builder, reading, sidecar=sidecar)
    _read_digests(builder, reading)
    _warn_missing_wiring(reading)


def _read_contracts(
    builder: StateGraph[Any], reading: _Reading, *, sidecar: SidecarReading
) -> None:
    """``StateNodeSpec.runnable`` → the resolved node contract (§3 row 2, purpose ii).

    INTROSPECTION §3 reads this member "for exactly four purposes", and this is the second:
    "**contract attachment** — the innermost user callable is located by following
    ``functools.wraps``/``__wrapped__`` chains per ANNOTATION-API-SPEC §6, then
    ``__gebra_contract__`` and the DEC-08 shallow-inference patterns are read from it". Purpose
    (iii), digest computation, is :func:`_read_digests`; purpose (iv), subgraph expansion, is
    :func:`~gebra.extraction.children.expand_mounts`; purpose (i), fragment discovery, is not
    wired at this level (see :func:`_read_digests`).

    :mod:`gebra.extraction.contracts` is the whole rule set; this is the seam that gives it
    the three things only a builder pass knows: the node id each contract is filed under, the
    ``gebra.toml`` entry keyed by that id (§2's lookup ran once, at the entry point), and the
    graph's own state schema, which §4's full-state-annotation exclusion needs.

    It runs after the topology and state rows so that a reader meets a node's contract after
    the graph it sits in, and one :class:`~gebra.annotations.inference.SourceCache` is shared
    across the pass — a graph's nodes usually live in a handful of files, and §4 bounds
    inference per node rather than the parsing around it.

    Node **order** does not reach the result: each node is resolved from its own four tiers
    and nothing is threaded between them, which is half of why extracting the same workflow
    twice — or before and after ``.compile()`` — yields the same resolved contracts (§6).
    """
    schema = state_schema_of(builder)
    cache = SourceCache()
    for node in sorted(reading.nodes, key=_by_name):
        node_id = node.node_id
        resolved = resolve_level_node(
            node_id,
            getattr(node.spec, "runnable", None),
            sidecar_entry=sidecar.entries.get(node_id),
            state_schema=schema,
            cache=cache,
            carrier=reading.carrier,
        )
        reading.contracts[node_id] = resolved.contract
        reading.warnings.extend(resolved.warnings)
        surface = resolved.resolution.surfaces.get("projection")
        if resolved.contract.projection is not None and surface is not None:
            reading.projection_surfaces[node_id] = surface


def _read_digests(builder: StateGraph[Any], reading: _Reading) -> None:
    """``StateNodeSpec.runnable`` → ``prompt_digest``/``config_digest`` (§3 row 2, purpose iii).

    §3's third purpose for this member: "**digest computation** — ``prompt_digest``/
    ``config_digest`` are computed over templates/config reachable from it (ledger §3) per the
    §7.4 semantics (DEC-15)". :mod:`gebra.extraction.digests` is the whole rule set; this is
    the seam that hands it the node id and the bound object, once per node.

    **What "reachable from it" reaches at this level, said exactly.** §7.4 (a) computes a
    digest "after §5 stitching" for the node whose *own bound object* is the template or the
    model, and this path does no §5 stitching: purpose (i) — fragment discovery inside a
    ``StateNodeSpec.runnable`` — is not wired (:mod:`gebra.extraction.lcel` extracts a fragment
    handed to ``extract()`` and takes the rule-4 mount path, but no builder-level extraction
    calls it). So a node bound *directly* to a template or a model is a carrier and a node
    bound to a chain that merely contains one is not — which is (a)'s own "never aggregated
    onto parents" rather than a shortfall of it, and it is the forward-compatible direction:
    when §5 discovery lands here, the contained template gets its own child node and the digest
    appears there, on a node that does not exist today, instead of moving off one that does.
    """
    for node in sorted(reading.nodes, key=_by_name):
        node_id = node.node_id
        digests = digests_for(node_id, getattr(node.spec, "runnable", None))
        reading.warnings.extend(digests.warnings)
        if digests:
            reading.digests[node_id] = digests


def _mounts_compiled_graph(bound: object) -> bool:
    """Whether ``bound`` is a ``langgraph.pregel.Pregel`` instance — the ruled ``isinstance``.

    The direct-mount read (§3 row 2, purpose iv). It sees what ``get_subgraphs()`` cannot — a
    subgraph compiled with ``checkpointer=False`` mounted directly — and cannot see what the
    getter can: a subgraph a node holds through a sequence, a lambda's ``deps`` or a closure. On
    an uncompiled builder it is the only subgraph read there is, so every such subgraph goes
    unseen there, and each disclosure says so.

    The read DEC-36 §3.6 rules and A1-D36 measured, ``isinstance(runnable,
    langgraph.pregel.Pregel)``: a class check §1 rule 3 licenses, against the concrete class
    the §4.3 drawing gate admits and the substrate's own ``checkpointer=False`` exclusion is
    keyed on, so it classifies what compile-time discovery treats as a stock subgraph —
    a virtual subclass registered with ``Pregel.register``, or an object whose ``__class__``
    answers ``Pregel``, included. Every stock compiled graph is one. What this read admits is
    expanded, or disclosed as left unexpanded, by
    :func:`~gebra.extraction.children.expand_mounts`. A non-``Pregel`` implementation of the Pregel
    protocol (``RemoteGraph``) is not one; the read's protocol form, :func:`_mounts_protocol`,
    finds it next, for disclosure alone (DEC-39 §3.4).

    Of the object itself it reads one attribute, ``__class__``, and calls nothing beyond that
    attribute access. **Its residual, measured** (``tests/extraction/test_disclosures.py`` pins
    each part):

    1. *The part INTROSPECTION-SPEC §3 row (iv) names for every* ``isinstance`` *on a bound
       object:* ``__class__`` is read through the object's own attribute access whenever the
       object's type is not exactly ``Pregel`` — on every miss, and on every hit through a
       subclass, which is what every stock compiled graph is — so a ``__getattribute__``
       override or a ``__class__`` property of the author's runs for that one name.
    2. *A part §3 row (iv) does not name:* ``Pregel`` is an ``abc`` class, so a check of a type
       its caches do not hold — the type's first check, and again after any
       ``ABCMeta.register`` call anywhere in the process — can run author code outside the
       object: ``__subclasscheck__`` on the metaclass, and ``__subclasshook__``, of any class in
       ``Pregel``'s subclass tree or registered with ``Pregel.register``; and, since those
       caches hash and compare the object's type, ``__hash__`` and ``__eq__`` on that type's
       metaclass.

    The contract walk's own ``isinstance`` tests on the same object carry the same residual
    (:mod:`gebra.extraction.contracts`), and they run first.
    """
    return isinstance(bound, Pregel)


def _mounts_protocol(bound: object) -> bool:
    """Whether ``bound``, which is no ``Pregel`` instance, is a ``PregelProtocol`` one — the
    direct-mount read's protocol form (INTROSPECTION-SPEC §3 row (iv); DEC-39 §3.4).

    DEC-36 §3.6's concrete-class read widened to the protocol for the disclosure alone: such a
    mount — a ``RemoteGraph``, another implementation of the protocol — is never expanded, so it
    is carried as its one node and disclosed ``no-builder`` on both paths, where before only the
    compiled path's discovery could find it. It is asked only of an object the concrete read
    did not admit. Of the object itself it reads one attribute, ``__class__``, through the
    object's own attribute access, and calls nothing beyond that access; as an ``isinstance``
    against an ``abc`` class it also carries the other half of :func:`_mounts_compiled_graph`'s
    residual — on a check of a type ``abc``'s caches do not hold, the ``abc`` hooks of the
    classes in the protocol's subclass tree and registry, and the hashing and comparison of the
    object's type through its metaclass (``tests/extraction/test_child_tripwires.py`` pins the
    ``__class__`` read, and ``tests/extraction/test_disclosures.py`` the two hooks and the type's
    ``__hash__``; its ``__eq__``, on the type's next check, is not pinned, as for the first form).
    """
    return isinstance(bound, PregelProtocol)


def _read_state(builder: StateGraph[Any], reading: _Reading) -> None:
    """``.channels``/state schema → the ``state`` block (§3 row 10).

    The row itself is :mod:`gebra.extraction.state`; this is the seam. It runs after the
    topology rows so that the state warnings follow the topology ones in the envelope, which
    is the order a reader meets the graph in — and before the missing-wiring check, which is
    a statement about the whole reading.
    """
    state = read_state(builder)
    reading.state = state.state
    reading.managed_state_keys = state.managed
    reading.warnings.extend(at_level(record, reading.carrier) for record in state.warnings)


def _read_nodes(builder: StateGraph[Any], reading: _Reading, *, workflow: object) -> None:
    """``.nodes`` → one ``nodes[]`` entry per key (§3 row 1).

    The reserved ``__start__``/``__end__`` never appear here — the substrate refuses them as
    node names — so the ledger §5 escaping of a literal ``/`` or ``%`` is the only
    transformation a top-level name ever needs.

    Each name is taken as its built-in ``str`` reading (:func:`_source_text`) as it is read,
    and its spec with it, so the later rows neither sort, compare nor look up the name object.

    §2's one content refusal is made here for an expanded child: a child with no node has
    nothing to extract. The handed object's own empty node set is refused before any reading
    begins (:mod:`gebra.extraction.dispatch`).
    """
    for name, spec in builder.nodes.items():
        text = _source_text(name)
        node_id = _node_id(text, prefix=reading.prefix, workflow=workflow, role="node name")
        reading.nodes.append(_NodeRead(text, node_id, spec))
    if reading.carrier is not None and not reading.nodes:
        raise ExtractionError.for_object(
            workflow,
            "the mounted graph's builder has no nodes, so there is nothing to extract: the IR "
            "requires at least one node (IR-SPEC §2.1, INTROSPECTION-SPEC §2)",
            reason=ExtractionErrorReason.EMPTY_NODE_SET,
            family=ObjectFamily.COMPILED,
        )


def _read_node_specs(builder: StateGraph[Any], reading: _Reading, *, workflow: object) -> None:
    """The ``StateNodeSpec`` rows §3 maps: ``retry_policy`` and ``ends``.

    ``metadata``, ``cache_policy``, ``defer``, ``timeout`` and the error-handler members are
    the row §3 marks "read but **not mirrored** in ir 1.0 (no ledger slot)" — so they are not
    read at all, which is the same observable behaviour and one fewer attribute touched.
    """
    for name, node_id, spec in reading.nodes:
        reading.at = node_id
        _read_declared_destinations(spec, name, node_id, reading, workflow=workflow)
        reading.at = None
        policy = _project_retry_policy(spec.retry_policy, node_id, reading)
        if policy is not None:
            reading.retry_policies[node_id] = policy


def _read_declared_destinations(
    spec: Any,
    name: str,
    node_id: str,
    reading: _Reading,
    *,
    workflow: object,
) -> None:
    """``StateNodeSpec.ends`` → one routing edge group, kind per §6 (§3 row 4 → §6).

    §3 routes this row to §6: "Static routing declaration → ``conditional``/``send`` edges per
    §6; dict-valued ``ends`` supplies ``path_map``". §6 decides which: the node function's own
    **declared return-type hint** licenses ``kind: send`` when it names ``Send``, and
    "``destinations=`` without a ``Send`` hint" is ``kind: conditional``. Both live shapes reach
    here — ``add_node(…, destinations=("book_leg",))`` on a function hinted ``-> list[Send]``,
    and the ``Command[Literal[...]]`` idiom, which names no ``Send`` and so is conditional.

    **Why this is not refused.** The member is not only populated by ``destinations=``: the
    substrate also fills it from a ``Command[Literal[...]]`` **return annotation**, with no
    argument at the call site — verified on the pinned substrate. Refusing the member would
    therefore refuse the whole ``Command``-routing idiom, and §2 puts hard failure at the
    object boundary only: "extraction is total over supported objects", with unmappable
    constructs warned "inside the IR", never raised.

    There is no ``BranchSpec`` behind this declaration and so no branch name, so the edge
    carries no ``condition``: ``condition`` is "the declared branch name", and inventing one
    would put a string this build made up inside ``graph_version``.

    **The dict's orientation is the substrate's: keys are targets, values are labels.**
    ``add_node`` documents a dict-valued ``destinations=`` as ``{target node: edge label}``, its
    own ``validate()`` checks the keys as targets, its drawing labels each target's edge with the
    value, and the vendored A1 memo records the same orientation. So ``{"tool": "go to the
    tool"}`` is ``path_map: {"go to the tool": "tool"}`` — the edge to ``tool``, labelled. (This
    path read the dict the other way round until EX-27 corrected it — a changelog-named
    correction that moves ``graph_version`` for a graph declaring a dict whose labels are not
    its targets; PD-067's ruling.) A label is spelled by the dispatch every label takes, so a
    label value that is an admitted enum member carries its stored value, and two targets
    declared under one label are a ``LABEL_COLLISION``: a ``path_map`` cannot hold both edges.

    **One recorded reading.** §3 says only "*dict-valued* ``ends`` supplies ``path_map``",
    and a ``Command[Literal[...]]`` hint yields a **tuple**. The tuple projects to the
    identity map ``{target: target}`` — which is the substrate's own conversion for the
    equivalent list-valued ``path_map`` of ``add_conditional_edges`` (verified: ``["n2"]``
    becomes ``{"n2": "n2"}``), so it is that convention read across rather than a new one.
    It is latitude resolved, not semantics improvised, and it is recorded as such.

    **What is read, and how** (WA-07; DEC-38 §3.2's discipline, the re-probe PD-067
    records). The member is the author's own object, stored as handed to ``add_node``, so it
    is read only through unbound accessors of a type it has been checked to be — see
    :func:`_declared_destinations` — and never through a truthiness test or a bound method,
    which a ``dict`` or ``tuple`` subclass could answer with code of its own.

    An empty ``ends`` of a type this path reads — ``()``, which every node that declares no
    routing carries, or an empty ``dict``, ``tuple``, ``list``, ``set``, ``frozenset``, dict keys
    view or ``deque`` — and an ``ends`` that is ``None`` are **no declaration** (DEC-45 §3.1
    (c)): no edge and no warning. The substrate reads them as no declaration too, and a
    ``dynamic`` edge there would be one on every plain node in every graph.

    An ``ends`` of any other type is **unreadable**, empty or not — telling it empty would take a
    read this path does not make — and is a ``{from, kind: dynamic}`` edge with no
    ``condition`` plus one ``routing-declaration-unreadable`` (DEC-45 §3.3), from the type test
    alone: that path reads neither the node's return hint (a ``dynamic`` edge takes no §6
    classification) nor renders its name. A node routes by the ``Command`` it returns, whatever
    ``destinations=`` holds, so its targets are decided at run time; for a node that returns no
    ``Command``, or a holder that holds nothing, the edge over-approximates (DEC-45 §3.3 (a)).

    No codomain is recorded for this declaration: §6's codomain-capture rule is a ``.branches``
    router's (the module docstring says why), so :func:`_emit_routing` is told so.
    """
    ends = getattr(spec, "ends", None)
    shown = reading.shown(name, node_id)
    declared = _declared_destinations(ends, name=shown, workflow=workflow)
    if declared is None:
        _emit_unread_node_declaration(ends, node_id, reading)
        return
    if not declared:
        return
    where = f"node {_source_text(shown)!r}'s routing declaration"
    hint = _router_hint(spec, reading, where=where, node=node_id)
    path_map: dict[str, str] = {}
    seen_labels: set[str] = set()
    for declared_label, target in declared:
        label = _path_map_label(declared_label, workflow=workflow, where=where)
        _refuse_label_collision(label, seen_labels, workflow=workflow, where=where)
        resolved = _path_map_target(
            _routing_target(target, workflow=workflow, where=where),
            reading,
            workflow=workflow,
            location={"node": node_id, "label": label},
            where=where,
            kind=hint.kind,
        )
        if resolved is not None:
            path_map[label] = resolved
    if not path_map:
        return
    _emit_routing(
        reading,
        node_id,
        path_map,
        hint,
        condition=None,
        where=where,
        codomain=False,
        workflow=workflow,
    )


def _declared_destinations(
    ends: object, *, name: str, workflow: object
) -> list[tuple[object, object]] | None:
    """A node's ``StateNodeSpec.ends``, as ``(label, target)`` pairs read without running it.

    ``None`` when the member is of a type this path does not read (DEC-45 §3.3) — the caller
    emits the ``dynamic`` edge and its warning — and an empty list when it declares nothing.

    The sort reads the member's identity, its type and an admitted type's own storage, and
    nothing else (DEC-45 §3.4): ``ends is None``, then ``issubclass(type(ends), C)`` for the
    built-in ``C`` — types whose metaclass is ``type``, so the holder class's metaclass is never
    consulted, where an ``isinstance`` would read the holder's ``__class__`` through its own
    attribute access and an abstract base class would run its own ``__subclasscheck__``. A
    **dict** — ``destinations={target: label}`` — is iterated as ``dict.items(ends)``, which
    reads the hash table directly whatever ``dict`` subclass holds it, and inverted into
    ``(label, target)`` pairs. A **sequence of names** — a ``destinations=`` tuple, or the tuple
    a ``Command[Literal[...]]`` hint makes — is iterated through its built-in type's own unbound
    ``__iter__`` (:func:`_sequence_members`: ``tuple``, ``list``, ``set``, ``frozenset``, the
    dict keys view type and ``deque``), each name paired with itself; repeated names collapse as
    the substrate's own list-to-dict conversion collapses them, and a set's names are sorted,
    since its iteration order is the process's string-hash seed — which is also why a set
    holding anything but strings is refused whole, with ``UNREPRESENTABLE_NODE_ID``, before any
    member is read as a label: which member a label read met first would otherwise decide the
    refusal's reason, and the seed would decide which member came first. **Anything else** — a
    ``MappingProxyType``, a dict values or items view, a string, a generator, any other mapping
    or object — is of no type this path reads, and nothing about it is read but its type.

    Size is never asked of the object and no truthiness test runs on it: an empty declaration is
    an empty list *this* function built.
    """
    if ends is None:
        return []
    kind = type(ends)
    if issubclass(kind, dict):
        return [(label, target) for target, label in dict.items(cast(dict[object, object], ends))]
    members = _sequence_members(ends)
    if members is None:
        return None
    unordered = issubclass(kind, (set, frozenset))
    if unordered and not all(issubclass(type(member), str) for member in members):
        raise ExtractionError.for_object(
            workflow,
            f"node {_source_text(name)!r}'s routing declaration is a {type_identity(ends)} "
            "holding a target that is not a string; a routing target is a node name or END, so "
            "this build refuses before reading any member (INTROSPECTION-SPEC §6, DEC-38: the "
            "admission of an Enum member is for labels only) — declare the targets by name",
            reason=ExtractionErrorReason.UNREPRESENTABLE_NODE_ID,
            family=ObjectFamily.BUILDER,
        )
    names = _distinct_names(members, unordered=unordered)
    return [(name, name) for name in names]


def _sequence_members(ends: object) -> list[object] | None:
    """The members of a sequence of names, read through the built-in type's own iterator.

    ``tuple``, ``list``, ``set``, ``frozenset``, the dict keys view type and ``deque`` (the last
    two admitted by DEC-45 §3.3 (d)), each admitted by ``issubclass``: ``tuple.__iter__(ends)``
    and its siblings call the built-in type's C iterator on the object, so a subclass that
    overrides ``__iter__`` (or ``__len__``, or ``__bool__``) is never asked, and the members are
    what the object stores. A keys view is read through ``dict_keys.__iter__`` — the type taken
    from an exact ``dict``, :data:`_DICT_KEYS`, never from the holder — which on an
    ``OrderedDict``'s view (``odict_keys``, a C subclass Python code cannot derive from) runs
    neither that view type's own iterator nor any key's method, and yields the keys of the
    ``dict`` table under it in that table's order; the canonical document does not depend on the
    order (DEC-45 §3.4). ``None`` for any other type — nothing about it is read.
    """
    kind = type(ends)
    if issubclass(kind, tuple):
        return list(tuple.__iter__(cast(tuple[object, ...], ends)))
    if issubclass(kind, list):
        return list(list.__iter__(cast(list[object], ends)))
    if issubclass(kind, set):
        return list(set.__iter__(cast(set[object], ends)))
    if issubclass(kind, frozenset):
        return list(frozenset.__iter__(cast(frozenset[object], ends)))
    if issubclass(kind, _DICT_KEYS):
        return list(_DICT_KEYS.__iter__(ends))
    if issubclass(kind, deque):
        return list(deque.__iter__(cast(deque[object], ends)))
    return None


def _emit_unread_node_declaration(ends: object, node_id: str, reading: _Reading) -> None:
    """A node's ``ends`` of a type this path does not read → ``{from, kind: dynamic}`` (DEC-45 §3.3).

    No ``condition``: a node's routing declaration has no branch name. One
    ``routing-declaration-unreadable`` names the node by its id and the holder's type, read
    through ``type``'s own descriptors (:func:`~gebra.extraction.base.type_identity`), and gives
    the one reason true of every holder it can name — its type is not one this path reads —
    chosen by no read beyond the sort's. Nothing else is read: not the holder, not the node's
    return hint, not its name.
    """
    reading.conditional_edges.append(DynamicEdge(kind="dynamic", **{"from": node_id}))
    reading.warn_unsupported(
        "routing-declaration-unreadable",
        f"the node's routing declaration is a {type_identity(ends)}, not a type this build "
        "reads (a dict, tuple, list, set, frozenset, dict keys view or deque), so no target "
        "is derived from it; the edge records that the node may route at runtime and says "
        "nothing about targets (`kind: dynamic`)",
        location={"node": node_id},
        ir_partial=True,
        node=node_id,
    )


def _distinct_names(members: list[object], *, unordered: bool) -> list[object]:
    """Declared target names with repeats collapsed; a string member projected to a built-in ``str``.

    A string member goes through ``"".join((member,))`` before it is compared with anything, so
    the comparison is ``str.__eq__`` whatever subclass it was. A member that is not a string is
    kept as it is and in place — read as a label it is refused by the label dispatch, or, when
    the dispatch admits it, by the target guard — and nothing here hashes or compares it. An
    unordered container reaches this function holding strings only (the caller refuses it
    otherwise), and its names are sorted.
    """
    names: list[object] = []
    seen: set[str] = set()
    for member in members:
        if not issubclass(type(member), str):
            names.append(member)
            continue
        name = "".join((cast(str, member),))
        if name not in seen:
            seen.add(name)
            names.append(name)
    if unordered and len(seen) == len(names):
        return [*sorted(seen)]
    return names


def _project_retry_policy(
    declared: object,
    node_id: str,
    reading: _Reading,
) -> RetryPolicy | None:
    """``StateNodeSpec.retry_policy`` → the minimal ledger projection (§3; ratified DEC-18).

    Two of the substrate's shapes do not fit the slot, and §3 now states both rules:
    a ``Sequence[RetryPolicy]`` projects its **first** policy (the substrate's first-match
    semantics) with one warning recording the count dropped, and a **callable** ``retry_on``
    — which includes the library default, so it is the commonest shape of all — projects
    ``retry_on: []`` with one warning naming the opaque trigger set.

    The empty ``retry_on`` MUST be read paired with that warning: the substrate's own runtime
    reads a literal empty sequence as "retries on nothing", so the core-IR-only reading is
    the inverse of the fact. §3 states the pairing; this is the emitter half of it.

    The order of the two tests below is load-bearing: the substrate's ``RetryPolicy`` is a
    ``NamedTuple``, so a single policy *is* a ``Sequence`` and would otherwise be read as a
    sequence of its own six fields. The concrete type is asked about first.
    """
    if declared is None:
        return None
    if isinstance(declared, SubstrateRetryPolicy):
        return _project_one_retry_policy(declared, node_id, reading)
    if isinstance(declared, Sequence):
        policies = tuple(declared)
        if not policies:
            # Nothing was attached, so nothing was dropped: the flattening warning below
            # records a *count dropped*, and emitting it here would put a workflow outside
            # the strict-mode bar for a declaration its author did not make.
            return None
        if len(policies) > 1:
            reading.warn_unsupported(
                "retry-policy-sequence-flattened",
                f"{len(policies)} retry policies are attached and ir 1.0 carries one; the "
                "first is projected, matching the substrate's first-match semantics",
                location={"node": node_id},
                ir_partial=True,
                node=node_id,
            )
        if isinstance(policies[0], SubstrateRetryPolicy):
            return _project_one_retry_policy(policies[0], node_id, reading)
        declared = policies[0]
    # Out of the substrate's own contract for the slot, which types it
    # `RetryPolicy | Sequence[RetryPolicy] | None`. §3 requires extraction to tolerate what it
    # does not recognise rather than fail on it, and §8's row covers known node-spec fields
    # carrying unmappable *values* (DEC-18) — so the slot is left absent and the fact is
    # warned, which is also the honest reading: nothing about this policy is known. Reading
    # `max_attempts` off it instead would be a duck-typed call into a foreign object.
    reading.warn_unsupported(
        "retry-policy-unrecognized",
        f"the attached retry policy is a {type_identity(declared)}, which is neither a "
        "substrate retry policy nor a sequence of them, so nothing about it is projectable",
        location={"node": node_id},
        ir_partial=True,
        node=node_id,
    )
    return None


def _project_one_retry_policy(policy: Any, node_id: str, reading: _Reading) -> RetryPolicy:
    """One ``RetryPolicy`` → ``{max_attempts, retry_on}``; the four timing members are dropped.

    The timing members (``initial_interval``, ``backoff_factor``, ``max_interval``,
    ``jitter``) are "deliberately not mirrored — they are timing, not semantics, and carry no
    verification content" (IR-SPEC §3.2), so their absence needs no warning.
    """
    return RetryPolicy(
        max_attempts=policy.max_attempts,
        retry_on=_project_retry_on(policy.retry_on, node_id, reading),
    )


def _project_retry_on(declared: object, node_id: str, reading: _Reading) -> tuple[str, ...]:
    """``retry_on`` → opaque exception-name strings, or ``()`` + a warning when it is opaque.

    The substrate types the member ``type[Exception] | Sequence[type[Exception]] |
    Callable[[Exception], bool]``. Only the first two forms name exceptions; the third is a
    predicate whose trigger set is a body, and bodies are never read (§1). Note the order of
    the tests below: an exception *class* is itself callable, so "is it a class" has to be
    asked first.

    Nothing here is ever ``str()``-ed. A value that is not an exception type is *named* by
    its class identity, which reads two attributes of its type and calls nothing on the value
    itself — the same discipline ``_project_retry_policy`` applies to a foreign policy.

    The name is the class's ``__qualname__`` — the exception's name as Python spells it,
    which is what §3's "opaque exception-name strings" asks for and all a reader needs to
    match it against a traceback. It is deliberately not the ``package:qualname`` class
    identity §7.4 fixes for *digest input*: that spelling answers "which class exactly", a
    question the slot is explicitly opaque about. Two same-named exceptions from different
    modules therefore project to one string; gebra imposes no algebra on these values, so
    nothing here reasons over the collision, but it is a reading a conformance suite should
    pin rather than rediscover.

    A name whose spelling holds a lone surrogate makes the whole trigger set opaque — ``retry_on:
    []`` with the warning a callable takes, never a partial set (ratified — DEC-50 §3.10):
    :func:`_retry_on_names` tests the names the projection read. Each class's ``__qualname__`` is
    read once, through the class's own attribute access, and a declared sequence is iterated by
    its own methods — the projection's reads, which DEC-50 §3.10 names and leaves as found.
    """
    if _is_exception_type(declared):
        return _retry_on_names((declared.__qualname__,), node_id, reading)
    if isinstance(declared, Sequence) and not isinstance(declared, (str, bytes)):
        members = tuple(declared)
        if all(_is_exception_type(item) for item in members):
            # Includes the empty sequence, which projects to `retry_on: []` with **no**
            # warning — and under the DEC-18 pairing rule that is the literal reading, "this
            # policy retries on nothing". Unpaired empty and paired empty are different
            # facts, which is exactly why the rule makes the pairing normative.
            return _retry_on_names(tuple(item.__qualname__ for item in members), node_id, reading)
        # A partly-recognizable sequence is still an opaque trigger set: projecting only the
        # members that *are* exception types would claim the set is exactly those, a stronger
        # statement than the declaration makes. So the whole slot falls to the opaque form.
        return _opaque_retry_on(
            "the retry trigger set holds values that are not exception types "
            f"({', '.join(type_identity(item) for item in members if not _is_exception_type(item))})",
            node_id,
            reading,
        )
    if callable(declared):
        return _opaque_retry_on(
            "the retry trigger set is a callable predicate rather than declared exception "
            "types, so what it triggers on is a body, and bodies are never read",
            node_id,
            reading,
        )
    # Neither an exception type, nor a sequence, nor a predicate — e.g. a `set`, which is a
    # collection the substrate's own type for the member does not admit. Named by its type
    # rather than iterated: iterating it would run its `__iter__`, and `str()`-ing it would
    # run its `__str__` — neither is on §1 rule 3's closed list, and the result would land in
    # `graph_version` (an `object.__repr__` carries a memory address, so the digest would
    # differ between processes for one unchanged builder).
    return _opaque_retry_on(
        f"the retry trigger set is a {type_identity(declared)}, which is neither an "
        "exception type, a sequence of them, nor a predicate",
        node_id,
        reading,
    )


def _retry_on_names(names: tuple[Any, ...], node_id: str, reading: _Reading) -> tuple[str, ...]:
    """The projected exception names, or the opaque set where one cannot be spelled (DEC-50 §3.10).

    The test is made after the projection's own reads, with no second read of a class: on
    ``str.__str__`` of each name the projection read, taken only where ``issubclass(type(name),
    str)`` — so no method of a ``str``-subclass ``__qualname__`` runs — and decided on the exact
    copy's code points (:func:`~gebra.extraction.base.holds_lone_surrogate`), which asks no
    codec. A name holding a lone surrogate has no spelling IR-SPEC §6.1 step 6 can encode, and a
    set that named the others alone would claim to be exactly those, so the whole set is
    opaque. The names are returned as read otherwise, as before.
    """
    for name in names:
        if not issubclass(type(name), str):
            continue
        text = str.__str__(name)
        if holds_lone_surrogate(text):
            return _opaque_retry_on(
                f"the retry trigger set names an exception class whose name, {text!a}, "
                "holds a code point IR-SPEC §6.1 step 6 cannot encode, a lone surrogate, so the "
                "set cannot be spelled in full and is not projected in part",
                node_id,
                reading,
            )
    return cast("tuple[str, ...]", names)


def _opaque_retry_on(why: str, node_id: str, reading: _Reading) -> tuple[str, ...]:
    """Record an opaque trigger set and return the empty projection (ratified DEC-18).

    One emission point for every way a trigger set can be unreadable, so the pairing rule is
    stated once: ``retry_on: []`` **with** this warning means "declared policy, trigger set
    opaque"; without it, it means the literal empty set.
    """
    reading.warn_unsupported(
        "retry-on-opaque",
        f"{why}, so `retry_on: []` records a declared policy with an opaque trigger set — "
        'never "retries on nothing", which is what an unwarned `retry_on: []` means',
        location={"node": node_id},
        ir_partial=True,
        node=node_id,
    )
    return ()


def _read_edges(builder: StateGraph[Any], reading: _Reading, *, workflow: object) -> None:
    """``.edges`` → ``normal`` edges, plus the ``entry``/``finish`` members (§3 row 6).

    "Each ``(a, b)`` with ``a, b ∉ {START, END}`` → ``{from: a, to: b, kind: normal}``;
    ``(START, x)`` pairs derive ``entry``; ``(x, END)`` pairs derive ``finish``."

    One pair is in none of those three cases and §3 does not name it: ``(START, END)``, which
    the substrate accepts. It is a sentinel-to-sentinel incidence, and ir 1.0 has no carrier
    for one — an ``entry`` or ``finish`` member would have to name a reserved segment, which
    §5.1 says the IR never emits. So it is dropped with the warning §8 keeps for exactly this
    ("a supported object contains a construct extraction cannot map"), and the IR is honestly
    partial at that location.
    """
    for source, target in sorted(
        (_source_text(source), _source_text(target)) for source, target in builder.edges
    ):
        if source == START and target == END:
            reading.warn_unsupported(
                "start-to-end-edge",
                "an edge wires START directly to END; ir 1.0 records sentinel incidences "
                "through `entry`/`finish` node ids, and neither sentinel is a node id",
                location={"edge": {"from": START, "to": END}},
                ir_partial=True,
                of_the_level=True,
            )
        elif source == START:
            reading.entry.add(
                _node_id(target, prefix=reading.prefix, workflow=workflow, role="entry wiring")
            )
        elif target == END:
            reading.finish.add(
                _node_id(source, prefix=reading.prefix, workflow=workflow, role="finish wiring")
            )
        else:
            reading.normal_edges.add(
                (
                    _node_id(source, prefix=reading.prefix, workflow=workflow, role="edge source"),
                    _node_id(target, prefix=reading.prefix, workflow=workflow, role="edge target"),
                )
            )


def _read_waiting_edges(builder: StateGraph[Any], reading: _Reading, *, workflow: object) -> None:
    """``.waiting_edges`` → one ``normal`` edge per member, and the group on its target (§3 row 7).

    "Expand per ``_all_edges``: each source in the tuple yields one ``normal`` edge to the
    target", into the edge set, at every ``ir_version``. From 1.2 (DEC-40 §3.3) a group whose
    target is a node and whose distinct members number two or more is also carried on that node
    as one ``barriers`` group — its members deduplicated and ordered over their ids, never over
    the names, and two groups of one member set one group — and each such node is disclosed once,
    ``barrier-read-per-edge``, in node-id order. A one-member group adds no group: the edge is
    the whole fact. Nothing is flattened, so ``barrier-flattened`` is never emitted — the code
    stays in the closed vocabulary for 1.0/1.1 documents.

    A group whose target is END contributes each member to ``finish`` and no group, warned
    nowhere: the substrate attaches no channel for an END target, so it compiles as plain
    ``(x, END)`` pairs do — an empty one, ``add_edge([], END)``, contributing nothing (DEC-50
    §3.8). An empty group into a node compiles a channel available at birth, which has no
    carrier: ``unsupported-construct`` (``waiting-edge-group-empty``).

    A group not into END whose target, or one of whose members, names no node of this level —
    tested on the ids, exact ``str``s, against the ids :func:`_read_nodes` took in its one
    iteration of ``builder.nodes`` — is a group only a hand can place (``add_edge`` refuses the
    name and ``compile()`` the builder): its edges are written as every group's are, a dangling
    endpoint among them, and no group or disclosure is (IR-SPEC §3.11 refuses a member naming no
    node, and a target naming none has no node to carry it), with one ``unsupported-construct``
    (``waiting-edge-group-names-no-node``) naming the group by its ids (DEC-50 §3.6).

    Each group is read by :func:`_waiting_group` before anything sorts, compares, hashes,
    escapes or renders a name of it. ``builder.waiting_edges`` itself is iterated as the holder
    iterates, as every release has read it (DEC-50 §3.14).
    """
    groups = sorted(_waiting_group(group, workflow=workflow) for group in builder.waiting_edges)
    on_a_node = frozenset(node.node_id for node in reading.nodes)
    for sources, target in groups:
        members = frozenset(
            _node_id(source, prefix=reading.prefix, workflow=workflow, role="waiting-edge source")
            for source in sources
        )
        if target == END:
            reading.finish.update(members)
            continue
        target_id = _node_id(
            target, prefix=reading.prefix, workflow=workflow, role="waiting-edge target"
        )
        ordered = tuple(sorted(members, key=node_id_order))
        unplaced = tuple(name for name in (*ordered, target_id) if name not in on_a_node)
        if unplaced:
            reading.normal_edges.update((member, target_id) for member in ordered)
            reading.warn_unsupported(
                "waiting-edge-group-names-no-node",
                f"the builder's `waiting_edges` holds an all-of group into `{target_id}` over "
                f"{list(ordered)} that names {list(dict.fromkeys(unplaced))}, which this level's "
                "nodes hold no entry for; `add_edge` refuses such a name and `compile()` refuses "
                "the builder, so the group was placed by hand: its edges are written, one per "
                "member, and no `barriers` group is, which names nodes of its level only",
                location={"group": {"members": ordered, "target": target_id}},
                ir_partial=True,
            )
            continue
        if not ordered:
            reading.warn_unsupported(
                "waiting-edge-group-empty",
                "the builder declares an all-of wait over no node into this node (an empty "
                "`add_edge([], …)` group), which compiles a channel available at birth; a "
                "`barriers` group carries two or more members and no edge has an empty source, "
                "so the declaration has no carrier",
                location={"node": target_id},
                ir_partial=True,
                node=target_id,
            )
            continue
        reading.normal_edges.update((member, target_id) for member in ordered)
        if len(ordered) > 1:
            reading.barriers.setdefault(target_id, set()).add(ordered)
    for target_id in sorted(reading.barriers, key=node_id_order):
        held = reading.groups(target_id)
        if held is not None:
            reading.disclosures.append(barrier_read_per_edge(target_id, held))


def _waiting_group(group: object, *, workflow: object) -> tuple[tuple[str, ...], str]:
    """One member of ``builder.waiting_edges`` as ``(member names, target name)``, each an exact
    ``str`` — or a refusal, before anything else touches the group (DEC-50 §3.6).

    The group and its member holder are read only where ``issubclass(type(x), tuple)``, through
    the unbound ``tuple.__iter__`` — never their own ``__iter__``, ``__len__`` or
    ``__getitem__`` — and a holder of any other type is read no further: it holds wiring the
    substrate compiles, which unread has no carrier, and the object is refused at the boundary.
    The group's items are unpacked as a list; a group of a length other than two raises the
    untyped ``ValueError`` of that unpacking, as every release raises one — a shape no frozen
    sentence rules (DEC-50 §3.11; PD-114), pinned as found. Each member and the target is tested
    by ``issubclass(type(name), str)`` as it is read (:func:`_waiting_name`).
    """
    if not issubclass(type(group), tuple):
        _refuse_waiting_holder(group, role="group", workflow=workflow)
    sources, target = [*tuple.__iter__(cast("tuple[object, ...]", group))]
    if not issubclass(type(sources), tuple):
        _refuse_waiting_holder(sources, role="member holder", workflow=workflow)
    members = tuple(
        _waiting_name(source, role="waiting-edge source", workflow=workflow)
        for source in tuple.__iter__(cast("tuple[object, ...]", sources))
    )
    return members, _waiting_name(target, role="waiting-edge target", workflow=workflow)


def _waiting_name(name: object, *, role: str, workflow: object) -> str:
    """A ``waiting_edges`` member or target as its exact ``str`` copy (:func:`_source_text`), or
    the refusal of a name that is no ``str`` — which has no node id — its type named through
    ``type``'s own descriptors (DEC-50 §3.6; the untyped ``TypeError`` every earlier release
    raised there)."""
    if issubclass(type(name), str):
        return _source_text(cast(str, name))
    raise ExtractionError.for_object(
        workflow,
        f"the {role} of a `waiting_edges` group is a {type_identity(name)}, which is no node "
        "name, so it has no representable node id (INTROSPECTION-SPEC §3, DEC-50 §3.6) — a "
        "group names its members and target by node name",
        reason=ExtractionErrorReason.UNREPRESENTABLE_NODE_ID,
        family=ObjectFamily.BUILDER,
    )


def _refuse_waiting_holder(found: object, *, role: str, workflow: object) -> NoReturn:
    """Refuse a ``waiting_edges`` group, or a group's member holder, that is no ``tuple`` (DEC-50
    §3.6): read no further, it holds wiring the substrate compiles that has no carrier unread —
    refused as a name that is no ``str`` is, its type named through ``type``'s own descriptors."""
    raise ExtractionError.for_object(
        workflow,
        f"a `waiting_edges` {role} is a {type_identity(found)}, which is not a tuple; this build "
        "reads an all-of group and its members only from tuples, as `add_edge` stores them, so "
        "the wiring it holds has no carrier and is refused by its type alone "
        "(INTROSPECTION-SPEC §3, DEC-50 §3.6) — declare the group with `add_edge([...], target)`",
        reason=ExtractionErrorReason.CONSTRUCT_NOT_CARRIED,
        family=ObjectFamily.BUILDER,
    )


def _read_branches(builder: StateGraph[Any], reading: _Reading, *, workflow: object) -> None:
    """``.branches`` → the entry, and one ``conditional`` edge group per declared branch (§3 row 9).

    Two different rows of §3 meet here. ``branches[START]`` "derives the entry": its declared
    ``path_map`` targets *are* the entry set, and when ``ends is None`` the entry is the empty
    form plus the dynamic-entry warning. Every other source is a router, which §3 sends to §6
    as "one ``conditional`` edge group".

    Branch names are unique per source (the substrate refuses duplicates), so ``(from,
    condition)`` identifies a group even under the ``"condition"`` fallback that an unnamed
    callable gets — but consumers must not key on ``condition`` alone, which is why two
    routers on one node stay two edges here.
    """
    sources = sorted(
        ((_source_text(source), routers) for source, routers in builder.branches.items()),
        key=_by_first,
    )
    for source, routers in sources:
        named = sorted(
            ((_source_text(name), spec) for name, spec in routers.items()), key=_by_first
        )
        for name, spec in named:
            if source == START:
                reading.conditional_entry = True
                _read_conditional_entry(spec, name, reading, workflow=workflow)
            else:
                _read_router(spec, source, name, reading, workflow=workflow)
                reading.at = None


def _read_conditional_entry(
    spec: Any,
    name: str,
    reading: _Reading,
    *,
    workflow: object,
) -> None:
    """``branches[START]`` → the entry members, or the empty form plus its warning.

    §3: "``entry`` = the declared ``path_map`` targets; when ``ends is None``, extraction
    emits the empty-list form ``entry: []`` … plus ``unsupported-construct`` scoped to
    dynamic entry dispatch, carrying the branch name."

    A declared target of END is dropped with its own warning: START-to-END is the same
    unrepresentable sentinel incidence a plain ``(START, END)`` edge is, reached by another
    route.

    This site reads its targets itself rather than through :func:`_path_map_target`, so it
    takes the target guard itself, before the reserved-segment test: a target that is not a
    string is refused there and a string target is read as a built-in ``str``
    (:func:`_routing_target`; DEC-38 §3.5). The labels take the same dispatch as every other
    label, and the ``ends`` mapping is read as the router's is — see :func:`_branch_ends`.

    An empty ``dict`` is read as ``ends is None`` is (DEC-45 §3.1 (b)): no ``entry`` member and
    the same construct, its ``why`` naming the empty declaration by its shape and rendering
    neither the holder nor its type. An ``ends`` that is neither ``None`` nor a ``dict`` is
    refused, as at a router (DEC-45 §3.2).
    """
    ends = spec.ends
    if ends is None:
        reading.warn_unsupported(
            "conditional-entry-without-path-map",
            "the entry router declares no targets, so which node runs first is decided at "
            "runtime and no entry wiring is statically knowable",
            location={"branch": name, "source": START},
            ir_partial=True,
            of_the_level=True,
        )
        return
    where = f"entry router {_source_text(name)!r}"
    declared = _branch_ends(ends)
    if declared is None:
        _refuse_unread_branch(ends, where=where, workflow=workflow)
    if not declared:
        reading.warn_unsupported(
            "conditional-entry-without-path-map",
            "the entry router's declared target map is empty, which declares no targets, so "
            "which node runs first is decided at runtime, as for an entry router with neither "
            "a `path_map` nor a `Literal` return hint, and no entry wiring is statically "
            "knowable from it; to declare targets, pass a non-empty `path_map`, or no "
            "`path_map` beside a `Literal` return hint",
            location={"branch": name, "source": START},
            ir_partial=True,
            of_the_level=True,
        )
        return
    for declared_label, declared_target in declared:
        label = _path_map_label(declared_label, workflow=workflow, where=where)
        target = _routing_target(declared_target, workflow=workflow, where=where)
        if target in RESERVED_SEGMENTS:
            # Including END: an entry member names a node, and a START→END incidence has no
            # ir 1.0 carrier at all — the same unrepresentable shape a plain `(START, END)`
            # edge is, reached by another route.
            reading.warn_unsupported(
                "reserved-entry-target",
                f"the entry router's {label!r} label targets the reserved sentinel "
                f"{target!r}; `entry` names node ids, and no sentinel is one",
                location={"branch": name, "source": START, "label": label},
                ir_partial=True,
                of_the_level=True,
            )
            continue
        reading.entry.add(
            _node_id(
                target, prefix=reading.prefix, workflow=workflow, role="conditional entry target"
            )
        )


def _read_router(
    spec: Any,
    source: str,
    name: str,
    reading: _Reading,
    *,
    workflow: object,
) -> None:
    """One ``BranchSpec`` → one edge, kind per §6 (§3 row 9 → §6).

    ``condition`` is the declared branch name — the extracted form of the ledger's "declared
    guard/router expression string". The router body is never read and never persisted (§6:
    "Guards are opaque references"); its *declared return-type hint* is, which is the whole
    difference between reading a declaration and reading an implementation.

    A branch that declares no targets is §6's targetless form and emits
    ``{from, kind: dynamic, condition}`` (ratified — DEC-28, 2026-08-09; PD-041), which is
    where a ``Send``-hinted router with no ``path_map`` — the canonical map-reduce — lands too:
    §6 licenses the kind from the hint but still requires declared targets to emit one, and
    there are none. The edge stays in hash scope and the ``unsupported-construct`` §8 keeps for
    dynamic dispatch says what is not known.

    The declared ``ends`` mapping is whatever the substrate's ``path_map.copy()`` returned —
    the author's own ``dict`` subclass, when it overrides ``copy`` — so it is read through
    :func:`_branch_ends` and never through a method of its own. Each label takes §6's
    dispatch, each target the guard (:func:`_routing_target`) before :func:`_path_map_target`
    compares it with anything.

    An empty ``dict`` — what an empty ``path_map``, dict or list, becomes, beside a ``Literal``
    hint or not — is read as ``ends is None`` is (DEC-45 §3.1 (a)): the substrate routes it by
    the router's return value, as it routes ``ends is None``, and registers no static target for
    either, so the edge is the targetless form and the document is the ``path_map``-less twin's
    (with no hint). Its warning is the same construct, its ``why`` naming the empty declaration
    by its shape, never the holder or its type. An ``ends`` that is neither ``None`` nor a
    ``dict`` is refused at the boundary (DEC-45 §3.2): the declaration binds dispatch, and an
    unread one has no carrier. The hint and the message prefix are read before ``ends``, for
    every router, so neither form adds a read of the routing callable or of a name.
    """
    source_id = _node_id(source, prefix=reading.prefix, workflow=workflow, role="router source")
    reading.at = source_id
    shown = reading.shown(_source_text(source), source_id)
    where = f"router {_source_text(name)!r} on node {shown!r}"
    hint = _router_hint(spec, reading, where=where, node=source_id)
    ends = spec.ends
    if ends is None:
        _emit_targetless_router(
            reading,
            source_id,
            name,
            where=where,
            workflow=workflow,
            why=(
                "the router declares no targets — no `path_map`, no `Literal` return hint, no "
                "`destinations=` — so which node runs next is decided at runtime; the edge "
                "records the router and its guard, and says nothing about targets "
                "(`kind: dynamic`)"
            ),
        )
        return
    declared = _branch_ends(ends)
    if declared is None:
        _refuse_unread_branch(ends, where=where, workflow=workflow)
    if not declared:
        _emit_targetless_router(
            reading,
            source_id,
            name,
            where=where,
            workflow=workflow,
            why=(
                "the router's declared target map is empty, which declares no targets, so which "
                "node runs next is decided at runtime, as for a router with neither a `path_map` "
                "nor a `Literal` return hint; the "
                "edge records the router and its guard, and says nothing about targets "
                "(`kind: dynamic`); to declare targets, pass a non-empty `path_map`, or no "
                "`path_map` beside a `Literal` return hint"
            ),
        )
        return
    path_map: dict[str, str] = {}
    seen_labels: set[str] = set()
    for declared_label, target in declared:
        label = _path_map_label(declared_label, workflow=workflow, where=where)
        _refuse_label_collision(label, seen_labels, workflow=workflow, where=where)
        resolved = _path_map_target(
            _routing_target(target, workflow=workflow, where=where),
            reading,
            workflow=workflow,
            location={"branch": name, "source": source_id, "label": label},
            where=where,
            kind=hint.kind,
        )
        if resolved is not None:
            path_map[label] = resolved
    if not path_map:
        # A non-empty declaration every label of which named a target with no carrier, each
        # dropped with its own warning (the all-dropped rule; DEC-45 §3.9 leaves it unchanged).
        # An empty declaration never reaches this line — it is the targetless form above — and
        # neither does an unread one, which is refused. An edge with an empty `path_map` is
        # exactly the shape DEC-18 D4 ruled out in terms, and `kind: dynamic` would state that
        # targets the author declared are not statically known — at a router, whose declaration
        # binds its dispatch, the reason DEC-45 §3.2 (b) upholds (PD-046's, weighing its option
        # (d)) — so the group is not emitted at all.
        return
    _emit_routing(
        reading,
        source_id,
        path_map,
        hint,
        condition=name,
        where=where,
        codomain=True,
        workflow=workflow,
    )


def _emit_targetless_router(
    reading: _Reading, source_id: str, name: str, *, where: str, workflow: object, why: str
) -> None:
    """``{from, kind: dynamic, condition}`` and its ``router-without-declared-targets`` (DEC-28).

    The form of a router whose ``ends`` is ``None`` and, since DEC-45 §3.1 (a), of one whose
    ``ends`` is an empty ``dict``; the two differ in the warning's ``why`` alone. Like every
    edge that writes ``condition``, it takes the branch-name test first (:func:`_condition`).
    """
    reading.conditional_edges.append(
        DynamicEdge(
            kind="dynamic",
            **{"from": source_id},
            condition=_condition(name, where=where, workflow=workflow),
        )
    )
    reading.warn_unsupported(
        "router-without-declared-targets",
        why,
        location={"branch": name, "source": source_id},
        ir_partial=True,
        node=source_id,
    )


def _branch_ends(ends: object) -> list[tuple[object, object]] | None:
    """A ``BranchSpec.ends`` mapping as ``(label, target)`` pairs, read without running it.

    The substrate builds this member as a ``dict`` — a copy of the declared ``path_map``, the
    identity map of a list, or the map of a ``Literal`` hint — and ``copy()`` is the author's
    when the ``path_map`` was a ``dict`` subclass that overrides it. So the mapping is admitted
    by ``issubclass(type(ends), dict)`` and read as ``dict.items(ends)``, which iterates the
    hash table directly: a subclass's own ``items``, ``__iter__``, ``__len__`` or ``__bool__``
    never runs (measured in the re-probe PD-067 records), and the entries are what it stores —
    the substrate's own reading follows the holder's methods, so a subclass that answers
    otherwise is read by what it stores (DEC-45 §3.4). An empty list is an empty declaration.

    ``None`` when the member is not a ``dict`` — reachable through a ``path_map`` whose own
    ``copy()`` returns something else, or a ``BranchSpec`` assigned into ``builder.branches`` by
    hand: nothing about it is read but its type, and both callers refuse it
    (:func:`_refuse_unread_branch`). Before EX-37 such a member was warned and omitted
    (``0.2.0``), and before EX-27 its own ``items()`` was run (``0.1.1``).
    """
    if issubclass(type(ends), dict):
        return list(dict.items(cast(dict[object, object], ends)))
    return None


def _refuse_unread_branch(ends: object, *, where: str, workflow: object) -> NoReturn:
    """Refuse a router's or the conditional entry's ``ends`` of a type this path does not read.

    DEC-45 §3.2: the declaration binds dispatch — the substrate maps a returned label through
    it — and the IR can carry a declared target set only as read, so a holder that is neither
    ``None`` nor a ``dict`` is refused at the object boundary, by its type alone, empty or not.
    The message names the router (``where``, already rendered for every router), the holder's
    type through ``type``'s own descriptors, and the remedy.
    """
    raise ExtractionError.for_object(
        workflow,
        f"{where} holds its declared targets in a {type_identity(ends)}, which is not a dict; "
        "a router's declared targets bind its dispatch and this build reads them only from a "
        "dict, so the declaration has no carrier and is refused by its type alone, empty or "
        "not (INTROSPECTION-SPEC §3, DEC-45 §3.2) — pass the targets as a dict `path_map` "
        "(LangGraph converts a list of target names to one)",
        reason=ExtractionErrorReason.CONSTRUCT_NOT_CARRIED,
        family=ObjectFamily.BUILDER,
    )


def _router_hint(spec: Any, reading: _Reading, *, where: str, node: str | None) -> RouterHint:
    """§6's declared-return-hint read on one routing declaration, with its degradation warned.

    :mod:`gebra.extraction.routing` is the rule; this is the seam, and the one thing it adds is
    that a hint which *could not be read* does not pass silently. §1 rule 3 requires the
    degradation and says nothing about reporting it, but the two cases are different facts: no
    hint at all is a declaration the author did not make, while an unevaluable hint is one they
    did make and this extraction could not use — and the second changes the edge's kind, which
    is in hash scope. So it takes §8's `unsupported-construct` row, whose four facts it has.
    """
    # No truthiness test on a foreign object (WA-07 pre-review F1, 2026-08-10): `or`
    # would dispatch to a user `__bool__`/`__len__`, which INTROSPECTION §1 rule 3's
    # permitted-operations list does not license. Explicit None checks only.
    routing_callable = getattr(spec, "path", None)
    if routing_callable is None:
        routing_callable = getattr(spec, "runnable", None)
    hint = declared_return_hint(routing_callable)
    if hint.degraded is not None:
        reading.warn_unsupported(
            "router-hint-unevaluable",
            f"{where}: {hint.degraded}, so §6's send/conditional classification ran as the "
            "no-hint case and the edge carries the conservative kind; §1 rule 3 requires the "
            "degradation, and nothing was retried, patched or evaluated in a second namespace",
            location={"router": where, "source": node},
            ir_partial=True,
            node=node,
        )
    return hint


def _emit_routing(
    reading: _Reading,
    source_id: str,
    path_map: dict[str, str],
    hint: RouterHint,
    *,
    condition: str | None,
    where: str,
    codomain: bool,
    workflow: object,
) -> None:
    """One declared-target routing declaration as edges, kind per §6's classification.

    ``conditional`` keeps the ``path_map`` verbatim — the labels are the declaration, and §6
    has extraction "preserve labels verbatim" and expand nothing. ``codomain`` says whether
    §6's codomain-capture rule applies to the declaration at all, carried explicitly by the
    caller: ``True`` for a ``.branches`` router, ``False`` for a node routing declaration, whose
    hint names goto targets rather than labels (the module docstring). Where it applies, the
    edge's ``codomain`` is :func:`_codomain`'s.

    Two strings of the declaration are tested for a lone surrogate where the document writes
    them (DEC-50 §3.5, §3.10): the branch name, which every edge of a router writes as
    ``condition`` (:func:`_condition`), and on a ``conditional`` edge each ``path_map`` label
    (:func:`_refuse_unencodable_labels`). A ``send`` template carries no label, so its labels
    are not tested for one.

    ``send`` is a **template**: §6 says "emit one ``{from, to, kind: send}`` edge per declared
    target", and a send edge has no ``path_map``, so the labels have nowhere to ride. Three
    consequences, each handled rather than absorbed:

    * *Targets are deduplicated.* Two labels naming one target declare one template, and two
      identical send edges would be two copies of one fact in hash scope. Emission order is the
      declaration's, so it is deterministic without sorting.
    * *A label that is not its own target is lost, and says so.* A list/tuple declaration
      projects to the identity map (``["book_leg"]`` → ``{"book_leg": "book_leg"}``), where
      nothing is lost and nothing is warned — that is the shape §6's own worked example uses. A
      dict declaration with a *distinct* label (``{"leg": "book_leg"}``) loses the label, which
      is one ``unsupported-construct``, once for the declaration rather than once per label.
    * *The branch name rides as ``condition``.* §3 fixes ``condition`` for every
      ``.branches``-derived edge ("``condition`` = the declared branch name") and §6 decides
      only the kind, so the refinement does not drop it; on ``send`` the member is inert
      declared content (IR-SPEC §2.4) and it keeps ``(from, condition)`` identifying the edge
      group, which two send-hinted routers on one node otherwise would not.
    """
    if condition is not None:
        condition = _condition(condition, where=where, workflow=workflow)
    if hint.kind == "conditional":
        _refuse_unencodable_labels(path_map, where=where, workflow=workflow)
        reading.conditional_edges.append(
            ConditionalEdge(
                kind="conditional",
                **{"from": source_id},
                codomain=(
                    _codomain(reading, source_id, path_map, hint, condition=condition, where=where)
                    if codomain
                    else None
                ),
                condition=condition,
                path_map=path_map,
            )
        )
        return
    # A target is an id, which begins with its level's path; a label is the source's own word.
    relabelled = sorted(
        label for label, target in path_map.items() if "/".join((*reading.prefix, label)) != target
    )
    if relabelled:
        reading.warn_unsupported(
            "send-template-labels-dropped",
            f"{where} is classified `kind: send` by its declared return hint, and a send "
            "template carries a target rather than a label map, so the declared label(s) "
            f"{relabelled} have no ir 1.0 carrier; the targets they named are emitted",
            location={"source": source_id, "labels": tuple(relabelled)},
            ir_partial=True,
            node=source_id,
        )
    emitted: set[str] = set()
    for target in path_map.values():
        if target in emitted:
            continue
        emitted.add(target)
        reading.conditional_edges.append(
            SendEdge(kind="send", **{"from": source_id}, to=target, condition=condition)
        )


def _codomain(
    reading: _Reading,
    source_id: str,
    path_map: dict[str, str],
    hint: RouterHint,
    *,
    condition: str | None,
    where: str,
) -> tuple[str, ...] | None:
    """§6's codomain-capture rule from ``ir_version`` 1.2 (DEC-40 §3.1): the edge's ``codomain``.

    The hint's label set where it differs from the ``path_map``'s key set — both sides NFC, by
    the one dispatch — in canonical order, an identifier set (IR-SPEC §6.2: UTF-16 code units,
    every label already tested and holding no lone surrogate); ``None`` where the two agree (the
    substrate fills ``ends`` from a ``Literal`` hint when no ``path_map`` was declared, so an
    agreeing hint restates the edge) or where the hint declares none. Never merged into
    ``path_map``; the slot narrows no edge.

    A ``Literal`` hint that declares no codomain — a member the dispatch cannot spell, one whose
    spelling holds a lone surrogate (DEC-50 §3.5), or a union mixing a ``Literal`` with another
    member — carries none, never a partial set, and is warned ``unsupported-construct``
    (``router-codomain-unspellable``) naming the router, the hint's offending member by its
    position and type, and why. A hint that could not be read is the no-hint case: no codomain
    and none of this rule's warnings — :func:`_router_hint` has warned the failed read once
    (DEC-50 §3.7).

    No ``router_codomains`` record is written, beside a carried ``codomain`` (one carrier per
    fact — INTROSPECTION-SPEC §6) or for a hint this rule gives none (DEC-50 §3.11): the envelope
    member stays, as DEC-40 §4 keeps it, and no extraction writes it.
    """
    if hint.codomain_refusal is not None:
        reading.warn_unsupported(
            "router-codomain-unspellable",
            f"{where} has a `Literal` return hint that declares no codomain — "
            f"{hint.codomain_refusal}; a codomain is never a partial set, so the edge carries its "
            "`path_map` alone and no `codomain` (INTROSPECTION-SPEC §6, DEC-40 §3.1)",
            location={"branch": condition, "source": source_id},
            ir_partial=True,
            node=source_id,
        )
        return None
    if not hint.codomain or set(hint.codomain) == set(path_map):
        return None
    return tuple(sorted(hint.codomain, key=node_id_order))


def _condition(name: str, *, where: str, workflow: object) -> str:
    """A router's branch name as the edge's ``condition``, or the refusal of one that holds a
    lone surrogate (INTROSPECTION-SPEC §3 ``.branches``; DEC-50 §3.10).

    ``name`` is the ``builder.branches`` key's exact copy (:func:`_source_text`, which gives what
    ``str.__str__`` gives, running no method of a ``str`` subclass) — the test is made on it,
    taken only where ``issubclass(type(name), str)``, and never by reading the router's ``name``
    again. ``condition`` names the edge group with its source, so a name IR-SPEC §6.1 step 6
    cannot encode has no carrier: neither the edge without it nor the substrate's own fallback
    ``"condition"`` could keep two groups of one source apart, so the object is refused at the
    boundary, as a node name with no representable id is — inside an expanded child, the child is
    disclosed ``child-refused``. A key that is no ``str`` is not tested here (as found). The
    conditional entry writes no ``condition``, so its router's name is not tested.
    """
    if issubclass(type(name), str) and holds_lone_surrogate(str.__str__(name)):
        raise ExtractionError.for_object(
            workflow,
            f"the {where} has a branch name holding a lone surrogate, which IR-SPEC §6.1 step 6 "
            "cannot encode; the edge's `condition` is the branch name and names the edge group "
            "with its source, so the declaration has no carrier and is refused "
            "(INTROSPECTION-SPEC §3, DEC-50 §3.10) — give the router a name UTF-8 can encode",
            reason=ExtractionErrorReason.CONSTRUCT_NOT_CARRIED,
            family=ObjectFamily.BUILDER,
        )
    return name


def _refuse_unencodable_labels(path_map: dict[str, str], *, where: str, workflow: object) -> None:
    """Refuse a ``conditional`` edge's ``path_map`` label that holds a lone surrogate (DEC-50 §3.5).

    A label is part of a declaration the substrate dispatches through, and one IR-SPEC §6.1 step
    6 cannot encode has no carrier: the key is refused at the boundary as §6's dispatch (3)
    refuses a key with none — never dropped, which would state fewer routes than the substrate
    dispatches. Made where the document writes the key, on the label's exact copy (the dispatch's
    spelling, an exact NFC ``str``): a conditional entry's labels and a ``send``-classified
    declaration's are written by no member and never reach this test.
    """
    for label in path_map:
        if holds_lone_surrogate(label):
            raise ExtractionError.for_object(
                workflow,
                f"the {where} declares a routing label holding a lone surrogate, which IR-SPEC "
                "§6.1 step 6 cannot encode; a `path_map` key is part of a declaration the "
                "substrate dispatches through, so the label has no carrier and is refused "
                "(INTROSPECTION-SPEC §6, DEC-50 §3.5) — use a label UTF-8 can encode",
                reason=ExtractionErrorReason.CONSTRUCT_NOT_CARRIED,
                family=ObjectFamily.BUILDER,
            )


def _warn_missing_wiring(reading: _Reading) -> None:
    """The §2 missing-wiring warning, scoped to genuinely undeclared wiring (ratified DEC-18).

    The scoping is the whole content of the rule. On the finish side the warning fires "iff
    the node set has *no* END incidence at all — neither an (m2) ``finish`` member nor an
    (m3) ``path_map`` label valued ``"END"``", so a workflow that terminates entirely through
    its routers extracts ``finish: []`` **warning-free**: nothing about it is undeclared, and
    a warning there would put every conditionally-terminated workflow permanently outside the
    strict-mode bar for a defect it does not have.

    On the entry side it fires for an unwired START with no conditional entry — a conditional
    entry with no declared targets has already carried its own dynamic-dispatch warning, and
    §2 is explicit that it gets that one "instead, never this one".
    """
    if not reading.entry and not reading.conditional_entry:
        reading.warn_unsupported(
            "missing-start-wiring",
            "no edge wires START to a node and no conditional entry is declared, so no entry "
            "point is statically knowable",
            location={"sentinel": START},
            ir_partial=True,
            of_the_level=True,
        )
    if not reading.finish and not reading.end_labelled:
        reading.warn_unsupported(
            "missing-finish-wiring",
            "no node is wired to END and no path_map label targets it, so no terminal wiring "
            "is statically knowable",
            location={"sentinel": END},
            ir_partial=True,
            of_the_level=True,
        )


def _path_map_target(
    target: str,
    reading: _Reading,
    *,
    workflow: object,
    location: Mapping[str, Any],
    where: str,
    kind: Literal["send", "conditional"] = "conditional",
) -> str | None:
    """A declared routing target as an edge target, or ``None`` when it has no carrier.

    Three cases, and only the first two are representable. ``END`` becomes the blessed
    ``"END"`` literal — the (m3) incidence, and the forced spelling recorded with DEC-18.
    An ordinary name becomes its escaped node id, whether or not a node by that name exists:
    an unresolvable *reference* is P-01's ``edge-target-undefined`` to report, not
    extraction's to refuse.

    ``START`` is the third case. The substrate accepts ``{"loop": START}`` on an uncompiled
    builder — it only rejects it at ``compile()``, which is never called — and ir 1.0 has no
    carrier for an edge *into* START: §4.2 (m5) gives START no incoming edges, and §5.1
    reserves the segment and says extraction never emits it. So the label is dropped with the
    §8 warning kept for a construct that cannot be mapped, exactly as a ``(START, END)`` edge
    is. Refusing instead would be the one thing this module says it does not do — turn a
    dangling reference into a boundary error and leave P-01 nothing to report.

    ``kind`` is what §6's classification changes about the END case, and only that case: the
    ``"END"`` literal is blessed **for ``path_map`` values only** (IR-SPEC §2.5 as corrected at
    DEC-27), so a ``send`` template — whose target is a ``to``, a plain node id — has no carrier
    for it and drops it with its own warning rather than writing a reference every downstream
    reader would resolve as a node named ``END``. The substrate rejects ``Send(END, …)`` at
    runtime anyway (§6), so nothing is lost that could have run; what would have been lost is
    the honesty of the record.

    ``target`` arrives as a built-in ``str``: every caller runs :func:`_routing_target` on the
    declared object first, so the comparison, the reserved-segment test and the escaping below
    only ever see ``str``'s own methods.
    """
    if target == END:
        if kind == "send":
            reading.warn_unsupported(
                "send-template-targets-end",
                f"{where} is classified `kind: send` and declares END as a target; a send "
                "template's target is a node id and the `END` literal is blessed for path_map "
                "values only, so the declaration has no ir 1.0 carrier and is dropped",
                location=location,
                ir_partial=True,
            )
            return None
        reading.end_labelled = True
        return END_LABEL
    if target in RESERVED_SEGMENTS:
        reading.warn_unsupported(
            "reserved-routing-target",
            f"{where} targets the reserved sentinel {target!r}; ir 1.0 has no carrier for an "
            "edge into it, and the segment is never emitted",
            location=location,
            ir_partial=True,
        )
        return None
    return _node_id(target, prefix=reading.prefix, workflow=workflow, role="path_map target")


def _is_exception_type(value: object) -> TypeGuard[type[BaseException]]:
    """Whether ``value`` is a declared exception class — the only thing ``retry_on`` names.

    Two ``isinstance``/``issubclass`` checks and nothing else. ``issubclass`` dispatches on
    the *second* argument's metaclass, and ``BaseException``'s is plain ``type``, so no user
    ``__subclasscheck__`` runs here.
    """
    return isinstance(value, type) and issubclass(value, BaseException)


def _path_map_label(label: object, *, workflow: object, where: str) -> str:
    """A declared branch label as an IR ``path_map`` key — read, never coerced.

    The substrate types ``path_map`` keys ``Hashable``, not ``str``, so a label may be an
    enum member, an ``int``, a ``bool``, or any user object. ir 1.0 types the key ``str`` and
    puts it in the NFC identifier role (IR-SPEC §6.3), and INTROSPECTION-SPEC §6 rules the
    spelling by one dispatch, in this order and no other (DEC-32, amended by DEC-38):

    1. a ``str`` instance — ``str`` subclasses and string-mixin enum members included — carries
       its verbatim value;
    2. a plain ``Enum`` member whose stored value is an exact ``str`` carries that stored value
       — so ``AgentDecision.END = "finished"`` is the label ``"finished"``, never ``"END"`` and
       never ``"AgentDecision.END"``, and the plain enum extracts byte-identical to its
       string-mixin twin and to the plain-string graph;
    3. every other key is refused at the object boundary rather than coerced.

    :func:`gebra.extraction.routing.spell_routing_label` is that dispatch, shared with the
    codomain read so a key and its codomain member carry one spelling. It reads the label's
    type slot, the MRO and namespaces of its class and the member's own instance dictionary,
    all through unbound accessors, and nothing else: no ``isinstance`` (which reads
    ``__class__`` through the object's own attribute access when the type check fails), no
    ``str()``, ``repr()``, ``format()``, ``.name``, ``.value`` or ``getattr``.

    Both halves of the refusal matter. Coercing would improvise a digest-affecting spelling:
    the key lands verbatim in ``path_map``, which is in ``graph_version`` hash scope, so
    choosing ``str(label)`` here would silently fix what two conforming extractors must agree
    on (§1.2). And ``str()`` would *call* the label's ``__str__`` — arbitrary user code, which
    §1's closed operation list does not admit and which the never-invokes tripwires exist to
    catch. The refusal names the label's type and why it has no spelling, never a rendering of
    the label.

    Every spelled label is NFC-normalized. The normalization is not optional and not a choice:
    IR-SPEC §6.3 puts ``path_map`` labels in the NFC identifier role, and canonicalization
    *refuses* a label that is not in that form rather than normalizing one. Emitting the
    authored bytes would therefore produce an IR that §2 says must exist and that raises
    ``CanonicalizationError`` the moment anyone asks it for a ``graph_version`` — extraction
    total in name only. §5.1 already applies the same rule one level down, normalizing a
    node-id segment before escaping it.
    """
    spelling = spell_routing_label(label)
    if spelling.label is not None:
        return spelling.label
    raise ExtractionError.for_object(
        workflow,
        f"the {where} declares the non-string routing label of type "
        f"{type_identity(label)}, which ir cannot spell: {spelling.refusal}. A path_map key "
        "is a string, or a plain Enum member whose stored value is a str, spelled as that "
        "value (INTROSPECTION-SPEC §6; DEC-32 as amended by DEC-38); every other key is "
        "refused rather than coerced, because a coerced spelling would land inside "
        "graph_version. Use string labels, or a str-valued Enum (plain or string-mixin), with "
        "the router returning the same members or strings (e.g. 'yes'/'no' instead of "
        "True/False)",
        reason=ExtractionErrorReason.CONSTRUCT_NOT_CARRIED,
        family=ObjectFamily.BUILDER,
    )


def _routing_target(target: object, *, workflow: object, where: str) -> str:
    """A declared routing target as a built-in ``str``, or a refusal before anything touches it.

    INTROSPECTION-SPEC §6 (DEC-38 §3.5): "A ``path_map`` **value** (a routing target) that is
    not a ``str`` instance is likewise refused, before any comparison, hashing or escaping runs
    on it — targets are node names or ``END``, and the admission is for keys only." Two routes
    put a member there: a ``Literal[E.A]`` return hint on a router with no ``path_map``
    (``ends = {E.A: E.A}``), and a node routing declaration naming one. On a member,
    ``target == END`` would run its ``__eq__``, the reserved-segment test would hash it
    (``Enum.__hash__`` reads ``_name_`` through the member's own attribute access), and the
    escaping would fail with a raw ``TypeError`` out of ``extract()`` — so the test here is
    ``issubclass(type(target), str)``, which reads nothing from the object, and it runs at every
    target-reading site, ahead of each of those operations. A target with no name at all has no
    node id, so the reason is ``UNREPRESENTABLE_NODE_ID``.

    A ``str`` target — a ``str`` subclass included — is projected through
    ``"".join((target,))`` first, the C-level read DEC-32 gives a label: a subclass's own
    ``__eq__`` and ``__hash__`` would otherwise run under ``== END`` and the reserved-segment
    test, and NFC hands a subclass object back unchanged on CPython 3.10–3.13.
    """
    if issubclass(type(target), str):
        return "".join((cast(str, target),))
    raise ExtractionError.for_object(
        workflow,
        f"the {where} routes to a target of type {type_identity(target)}; a routing target "
        "is a node name or END, so it has no node id and this build refuses before reading "
        "it (INTROSPECTION-SPEC §6, DEC-38: the admission of an Enum member is for labels "
        "only) — route to the node's name, and keep the enum member for the label",
        reason=ExtractionErrorReason.UNREPRESENTABLE_NODE_ID,
        family=ObjectFamily.BUILDER,
    )


def _refuse_label_collision(
    label: str, seen_labels: set[str], *, workflow: object, where: str
) -> None:
    """Refuse two declared labels that resolve to one ``path_map`` key (DEC-32, DEC-38).

    The check runs over the **projected** labels — what :func:`_path_map_label` made of each
    declared key — so it sees every collision the projection itself produces: distinct authored
    spellings sharing one NFC form (composed vs decomposed accents being the live case), an
    admitted enum member's stored value meeting a string label (``{E.TOOL: …, "tool": …}``,
    which the substrate keeps as two keys), members of two enum classes with one stored value,
    and, on a ``destinations=`` dict, two targets declared under one label. Keeping the last
    writer would silently drop a declared edge from ``graph_version``: a partial IR through the
    back door, which §2's posture forbids. The collision is a fact about the handed object,
    never the build, so the fix is the caller's — rename one label.

    ``label`` and every member of ``seen_labels`` are built-in ``str`` objects (the projection
    returns nothing else), so the membership test runs ``str``'s own hash and comparison only.
    """
    if label in seen_labels:
        raise ExtractionError.for_object(
            workflow,
            f"the {where} declares two routing labels that resolve to the single "
            f"path_map key {label!r} after projection (NFC normalization, or an Enum "
            "member's stored value); a merged key would silently drop a declared edge from "
            "graph_version, so this build refuses — rename one label (a collision is an "
            "error, never a merge; DEC-32, DEC-38)",
            reason=ExtractionErrorReason.LABEL_COLLISION,
            family=ObjectFamily.BUILDER,
        )
    seen_labels.add(label)


def _node_id(name: str, *, workflow: object, role: str, prefix: tuple[str, ...] = ()) -> str:
    """A source name as an IR node id — NFC-normalized, then percent-escaped (ledger §5).

    The one place a name becomes an id, so node ids and the references that point at them are
    escaped by the same rule and compare by byte equality (§5.1). ``prefix`` is the segments of
    the carrier whose mounted graph declares the name — a child's id is its full path, wherever
    it is written (IR-SPEC §3.8) — and is empty at the top level.

    A reference to a name that no node declares is *not* refused here: it is escaped and
    emitted, because "whether a reference resolves" is P-01's verdict (its
    ``edge-target-undefined`` family), not extraction's. What is refused is a name with no
    representable id at all — the substrate admits an empty node name, and ``""`` is not a
    node id under any grammar, so no future build will carry it either.
    """
    try:
        return join_node_id((*prefix, escape_segment(name)))
    except NodeIdError as error:
        raise ExtractionError.for_object(
            workflow,
            f"the {role} {_source_text(name)!r} has no representable node id: {error}",
            reason=ExtractionErrorReason.UNREPRESENTABLE_NODE_ID,
            family=ObjectFamily.BUILDER,
        ) from error


def _source_text(name: str) -> str:
    """A node or branch name as its built-in ``str`` reading, before it is rendered or sorted.

    ``"".join((name,))`` — the C-level read DEC-38 §3.5 gives a routing target — copies what
    a ``str`` instance stores into an exact ``str``, a subclass included, so a message, a
    sort's comparisons or a record built from the copy runs none of a subclass's own
    ``__repr__``, ``__lt__`` or other methods; for a plain ``str`` the copy is the name itself,
    and the text a message renders is unchanged. A name that is not a ``str`` instance is
    returned as it is: the substrate stores one where the author's own object supplies it,
    and a key placed in the builder by hand can be one.
    """
    candidate: object = name
    if issubclass(type(candidate), str):
        return "".join((cast(str, candidate),))
    return name


def _by_name(node: _NodeRead) -> str:
    """A node read's sort key: its name's built-in reading, the order the rows read nodes in."""
    return node.name


def _by_first(pair: tuple[str, Any]) -> str:
    """A ``(name, value)`` pair's sort key — the name alone, so the value is never compared."""
    return pair[0]


# Imported last: the expansion reads each child by this module's `_read`, and a child's
# compile-time surfaces through `gebra.extraction.compiled`, which imports this module. Not
# imported where it is called, where it could find a copy of itself that this module's
# extraction was not loaded with.
from gebra.extraction.children import expand_mounts
