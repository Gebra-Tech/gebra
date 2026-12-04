"""``CompiledStateGraph`` / Pregel extraction — the INTROSPECTION-SPEC §4 rule set.

Normative authority: INTROSPECTION-SPEC §4 (§4.1 compiled-level surfaces, §4.2 the
``get_graph()`` demotion, §4.3 the ratified authority ruling), DEC-06 (the ruling's record),
§2 (dispatch and the error posture), §7.1 (which fields are Full at which level), §8 (the
``builder-compiled-divergence`` and ``compiled-only-extraction`` rows), and IR-SPEC §3.7 (the
shape of ``runtime.interrupts``/``runtime.checkpointer``) — all under the §1 never-invokes
discipline.

**Two paths, one family.** §4.3 splits the compiled family in two, and so does this module:

* **Builder-primary** (rules 1–3). ``.builder`` is reachable, so §3 defines topology, state
  schema and per-node declarations — this path runs the builder reading
  (:func:`~gebra.extraction.builder.read_builder`, what ``extract_builder`` returns the envelope
  of) on the backreference rather than re-deriving any of it, which is what makes
  "builder-authoritative-when-available" true by construction instead of by agreement. What the
  compiled level adds is layered on: the ``runtime`` block (§4.1), the provenance facts ir 1.0
  has no slot for, and the §4.2 cross-check when the caller asks for it (below).

**``runtime.recursion_limit`` is declared, never read off the compiled level** (ratified —
DEC-36). The slot comes from the builder reading — the builder's own ``__gebra_runtime__`` over
the sidecar's ``[runtime]`` table — so the builder-level and compiled-level documents of one
declared source carry the same slot (ANNOTATION-API-SPEC §6's parity), and on the compiled-only
path from the handed object's own attribute over the same table. What the compiled level adds
is a ``with_config(recursion_limit=…)`` binding, read from the object's instance dictionary, and
it **never fills the slot**: it corroborates the declared value, conflicts with it (warned, the
declaration kept), or — with no declaration — is disclosed, and in every case is recorded in
:attr:`~gebra.extraction.envelope.CompiledSurfaces.recursion_limit_binding`. LangGraph's default
limit is not on the object and is never read (:mod:`gebra.extraction.runtime`).
* **Compiled-only** (rule 4). No ``.builder``, so ``get_graph()`` is the only topology surface
  there is and "every §3-derived field is downgraded one knowability class", recorded by one
  ``compiled-only-extraction`` warning per extraction.

**Folded defaults are already in the builder — and that is a substrate fact, not a choice.**
§4.1: "folded ``set_node_defaults`` (defaults are already folded into node specs
post-``compile()``)". Verified on langgraph 1.2.10: ``compile()`` writes the graph-level
defaults into the builder's *own* ``StateNodeSpec`` objects, in place, and the folded value is
the identical object as the default. So §3's pass over the backreference reads a folded
``retry_policy`` exactly as it reads an authored one — the value needs no work here — and what
this module contributes is the *resolution*: which nodes declared it and which inherited it,
which §4.1 puts "in provenance only — no ir 1.0 slot"
(:class:`~gebra.extraction.envelope.FoldedDefault`). Identity is what tells the two apart, and
it is the only thing that can: after the fold there is no other difference to read.

**``get_graph()`` is the one call this module makes, it is gated, and on the builder-primary
path it is made only when the caller asks** (DEC-47). §4.3 rule 2 asks extraction to derive the
``get_graph(xray=True)`` edge set and compare; §4.2 demotes the getter to exactly that, on the
grounds that at the pinned version it is a bounded *symbolic execution* of the Pregel loop. A
default extraction of a compiled graph with a builder takes no drawing — no ``get_graph()`` on
the object or on any level a drawing of it would recurse into, no gate for a drawing — and
records the cross-check as not requested; ``Dispatch.cross_check``, which
``gebra.extract(..., cross_check=True)`` sets, asks for it. The compiled-only path takes its
drawing behind the gate, or refuses, whether asked or not. §1 rule 3 licenses the call and adds
that it "stays within never-invokes (no user code runs)" — **and that parenthetical is false on
langgraph 1.2.10**. One drawing reaches
user bodies by five routes (a channel's ``get()``, a checkpointer's ``get_next_version()``, a
node's cache ``key_func``, a ``ChannelWrite`` entry's ``mapper`` — through a literal
``Runnable.invoke`` — and a ``__root__`` channel's ``ValueType()`` called as a constructor), and
one route is not about bodies at all: ``RemoteGraph`` implements ``PregelProtocol`` with no
``.builder``, and *its* ``get_graph()`` performs an HTTP request, which §1 rule 1 forbids
outright. :func:`_drawing_hazard` is the single gate in front of both call sites and names all
six; ``tests/extraction/test_compiled.py`` arms one fixture per route, so the gate is checked
rather than reviewed.

What the gate lets through is a real ``langgraph.pregel.Pregel`` — at the object *and* at every
level ``xray`` would recurse into — all of whose channels, checkpointer, cache key functions and
write mappers come from LangGraph itself, whose writers and write entries are instances of
classes LangGraph defines, and whose static write declarations are exact lists or tuples of exact
tuples carrying a ``str`` label or none (EX-28: the drawing hashes and compares each declared
label and invokes each ``ChannelWrite`` writer, and a dict-valued ``destinations=`` hands it the
author's own label objects — DEC-38 §3.10 records that read outside the six). Verified as the
boundary rather than assumed: node functions, routers, pydantic state-schema validators and
reducers bound to stock channels are **not** reached by a drawing. What the drawing still reads of
what the gate admits is listed as far as it has been measured — the reads measured so far, not a
census (``tests/never_invokes_audit.md`` keeps the list): the ``config`` a ``Pregel`` carries; the
hash and comparison a ``str``-subclass label, or a ``str``-subclass target equal to ``END``,
defines for itself; from langgraph 1.2.19, a ``tools_by_name`` member of each node's bound object
(measured on 1.2.22: a property's body runs, and a mapping it returns is tested for truth and
iterated); and on a hand-built ``Pregel``, a write entry's value and ``skip_none``, a static
write's channel, an invoked or registered ``Send``'s payload, and the rendering of a LangGraph
object that is no write entry, which the gate does not read.

The two call sites are then graded differently, because their costs are:

* As a **cross-check** the call is SHOULD-grade and taken only when asked for, so a hazard
  simply declines it. A SHOULD standing down costs a diagnostic; running foreign code costs the
  invariant the whole package rests on. The decline is recorded
  (:class:`~gebra.extraction.envelope.CrossCheck`), and so is a cross-check that was not asked
  for, so "no divergence warning" never silently means "no comparison ran".
* As the **compiled-only extraction surface** it is the only surface §4.3 rule 4 has, so a
  hazard is a boundary refusal instead. That is §2's own branch rather than a new posture: §2
  raises ``ExtractionError`` for "a Pregel-protocol object with neither ``.builder`` nor a
  usable ``get_graph()``", and a getter that cannot be called without violating a MUST is not a
  usable one. What remains — a gated drawing of a stock ``Pregel`` — still reaches that
  ``Pregel``'s own channels, and *that* residue is pinned by a named test rather than narrated.

**A subgraph is carried as its parent node, and every parent read as one node is disclosed**
(ratified — DEC-19, 2026-08-03; its Ruling 1 amended by DEC-36, 2026-10-28). In ``ir_version``
1.0/1.1 output a compiled subgraph is its parent node only: child nodes, child edges and the
child's own ``entry``/``finish``/Σ are not emitted, and no boundary edge is derived or invented —
one would land inside ``graph_version``. What the amendment adds is that the reader is told:
each parent a subgraph read finds gets a ``subgraph-read-as-one-node`` disclosure on the
envelope's ``disclosures`` member (:mod:`gebra.extraction.disclosures`), stating that its
interior was not read. A disclosure is not a §8 warning, so a subgraph-bearing extraction carries
exactly the warnings it carried before, still reaches the §8 strict-mode bar, moves no exit code
and is promoted by no strict flag — and so a strict run does not fail because a mounted
subgraph's interior was not checked, which is the fact the disclosure exists to state. The
disclosed set is the union of the reads (DEC-36 §3.6): the builder's direct-mount read — a
node whose bound object is a ``langgraph.pregel.Pregel`` instance, read in
:mod:`gebra.extraction.builder` on both paths that have a builder — and §4.1's discovered
parents, which the substrate computed at compile time through sequences, lambda ``deps`` and
closure nonlocals and which stay recorded in
:attr:`~gebra.extraction.envelope.CompiledSurfaces.subgraphs`. The discovery is
``get_subgraphs()`` where INTROSPECTION-SPEC §1 rule 3's order admits the object and each child
that getter would reach, and the order's own read of each node's ``subgraphs`` — named
``node-subgraphs`` — where the order withholds the getter at a level it can read (DEC-44 §3.1);
at any other level neither runs. **The set is a lower
bound, never a census**: ``get_subgraphs()`` skips a subgraph compiled with
``checkpointer=False``, which the direct-mount read still sees when it is a node's own bound
object, while one compiled with ``checkpointer=False`` and reached only from inside a node body
is invisible to both — and on the compiled-only path, with no builder to read, every
``checkpointer=False`` child is. Nothing can disclose what no read can see; for that remainder
the specification text is the warning, and each disclosure repeats it.

**The §3 non-mirrored node-spec members are not read at all.** §3 marks ``metadata``,
``cache_policy``, ``defer``, ``timeout`` and the error-handler members "read but **not
mirrored** in ir 1.0 (no ledger slot); recorded as candidate 1.x extensions in the D-08 handoff
notes" — a docs disposition, and the handoff note is EX-15's. §4.1 separately puts two
*compiled-level* facts in provenance — ``node_error_handler_map`` and folded-defaults resolution
— and those two are carried here. Not reading what is not mirrored is the same observable
behaviour with one fewer attribute touched.
"""

from __future__ import annotations

import types
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Final, cast

from langgraph.graph import END, START
from langgraph.graph.state import CompiledStateGraph
from langgraph.pregel import Pregel
from langgraph.pregel._read import PregelNode

from gebra.annotations.inference import SourceCache
from gebra.annotations.runtime import type_label
from gebra.annotations.sidecar import SidecarReading
from gebra.extraction.base import ObjectFamily, type_identity
from gebra.extraction.builder import END_LABEL, read_builder
from gebra.extraction.contracts import resolve_node
from gebra.extraction.disclosures import (
    DIRECT_MOUNT_READ,
    GET_SUBGRAPHS_READ,
    GETTER_UNREADABLE,
    GETTER_WITHHELD,
    NODE_SUBGRAPHS_READ,
    in_disclosure_order,
    node_id_order,
    split_subgraph_disclosures,
    subgraph_disclosures,
)
from gebra.extraction.envelope import (
    CompiledSurfaces,
    CrossCheck,
    ExtractedFrom,
    ExtractionEnvelope,
    FoldedDefault,
)
from gebra.extraction.errors import ExtractionError, ExtractionErrorReason
from gebra.extraction.runtime import (
    BindingReading,
    DeclaredLimit,
    read_binding,
    read_compiled_only_declaration,
)
from gebra.extraction.sidecar import sidecar_warnings, unknown_node_warnings
from gebra.extraction.warnings import ExtractionWarning, ExtractionWarningCode
from gebra.ir.identity import RESERVED_SEGMENTS, NodeIdError, node_id_from_names
from gebra.ir.models import (
    Annotations,
    Checkpointer,
    ConditionalEdge,
    DynamicEdge,
    Edge,
    Interrupts,
    Node,
    NormalEdge,
    Runtime,
    WorkflowIR,
    lowest_ir_version,
)

if TYPE_CHECKING:
    from gebra.extraction.dispatch import Dispatch

__all__ = ["extract_compiled"]

#: The ``All`` sentinel of an interrupt gate list — the literal ``"*"`` (§4.1, A1 §3).
ALL_GATES: Final = "*"

#: The ``xray`` level §4.3 rule 2 names for the cross-check. Recorded on the warning and in
#: provenance because §8's row asks for "xray level used", which presupposes it can vary.
CROSS_CHECK_XRAY: Final = True

#: The separator LangGraph's *drawn* ids use between nesting levels. IR-SPEC §5.1 uses ``/``
#: and §4.2 says the drawn form "maps to ledger path segments"; nothing drawn is ever
#: persisted, so this constant exists only to fold a drawn id back to its top-level node for
#: the cross-check comparison.
DRAWN_SEPARATOR: Final = ":"

#: The top-level package a value must come from for a drawing to be allowed to run it.
#: Anything else is user-authored, and :func:`_drawing_hazard` names the five routes by which
#: ``draw_graph`` would reach its body.
_SUBSTRATE_PACKAGE: Final = "langgraph"

#: The channel key whose ``ValueType`` ``draw_graph`` calls as a constructor (``_draw.py``).
_ROOT_CHANNEL: Final = "__root__"

#: The attribute ``ChannelWrite.register_writer`` sets on a writer it marks, holding the
#: ``(entry, label)`` pairs that writer declares for static analysis — how a branch's declared
#: targets reach the drawing (``ChannelWrite.get_static_writes``, ``pregel/_write.py``). The gate
#: reads it as the drawing does; ``tests/extraction/test_compiled.py`` pins that a stock branch
#: writer carries its declaration here, so a substrate that renamed it fails a test rather than
#: leaving the carrier unread.
_REGISTERED_DECLARATION: Final = "_is_channel_writer"

#: The ``_NodeDefaults`` members that name a ``StateNodeSpec`` member of the same name. The
#: substrate's fourth default (``error_handler``) lands on a synthesized handler node rather
#: than on a same-named spec member, so it has no identity comparison to make.
_FOLDABLE_MEMBERS: Final = ("retry_policy", "cache_policy", "timeout")


def extract_compiled(
    dispatch: Dispatch, /, *, sidecar: SidecarReading | None = None
) -> ExtractionEnvelope:
    """Extract a compiled graph (or any Pregel object) into the core IR and its envelope.

    The §4 rule set. Which of §4.3's two readings applies is already decided — §2's dispatch
    put it in :attr:`~gebra.extraction.dispatch.Dispatch.builder`: present means rules 1–3
    (builder-authoritative, compiled-level facts layered on, the cross-check taken when
    :attr:`~gebra.extraction.dispatch.Dispatch.cross_check` asks for it and recorded either
    way — DEC-47), absent means rule 4 (compiled-only, downgraded, warned once).

    Args:
        dispatch: The §2 classification decision. ``workflow`` is the compiled object every
            compiled-level surface is read off and every boundary refusal names; ``builder``
            is the ``.builder`` backreference §4.3 rule 1 routes topology through, or ``None``
            for the rule-4 downgrade; ``cross_check`` asks for the rule-2 cross-check, which a
            dispatch with the member unset does not take.
        sidecar: The ANNOTATION §2 sidecar reading for this extraction, resolved once at the
            entry point. ``None`` — for a direct call that bypasses it — means "no sidecar".

    Returns:
        The envelope: the core IR (now carrying the ``runtime`` block §4.1 makes Full-knowable
        at this level), its provenance including the §4 compiled-only facts, the warnings, and
        one ``subgraph-read-as-one-node`` disclosure per node read as one node — over the union
        of the builder's direct-mount read and §4.1's discovery when a builder is reachable, over
        the discovery's parents alone when it is not (DEC-36 §3.6); the discovery is
        ``get_subgraphs()``, or the order's own read where §1 rule 3's order withholds the getter
        (DEC-44 §3.1).

    Raises:
        ExtractionError: at the object boundary only — a §3 refusal reached through the
            backreference, or a builderless Pregel whose ``get_graph()`` yields no usable
            drawing. Never a silent partial IR (§2).
    """
    if dispatch.builder is None:
        return _extract_compiled_only(dispatch, sidecar=sidecar)
    return _extract_builder_primary(dispatch, sidecar=sidecar)


# ── §4.3 rules 1–3: builder-authoritative, compiled facts layered on ─────────────────────


def _extract_builder_primary(
    dispatch: Dispatch, *, sidecar: SidecarReading | None
) -> ExtractionEnvelope:
    """§4.3 rule 1: "When ``.builder`` is reachable, §3 rules define the IR".

    So §3 runs first and entire, and nothing below rewrites a field it produced — the
    disagreement rule (rule 3) is "builder wins for topology intent; compiled wins for
    what-will-execute", and the only fields taken from the compiled level are the ones §3
    records absent by construction (``runtime``, §7.1) or has no slot for at all (provenance).
    A divergence is *recorded*, never resolved: the warning carries both readings and the IR
    keeps the builder's.

    The rule-2 cross-check is taken only when the dispatch asks for it (DEC-47 §3.1). Not
    asked, nothing here calls ``get_graph()`` or enters the gate for a drawing — neither the
    gate's walk of the drawing's scope nor its tests of an admitted object — and the record
    says the cross-check was not requested. §4.1's reads, subgraph discovery among them, are
    made either way: discovery keys the object and the levels its own ``get_subgraphs()`` would
    reach before that getter is called, and where §1 rule 3's order withholds it, takes the
    order's own read instead (DEC-44 §3.1; :func:`_discover_subgraphs`).
    """
    extraction = read_builder(dispatch, sidecar=sidecar)
    inner = extraction.envelope
    node_ids = tuple(node.id for node in inner.ir.nodes)
    runtime = _read_runtime(dispatch.workflow, node_ids, extraction.declared)
    ir = _with_runtime(inner.ir, runtime.runtime)
    if dispatch.cross_check:
        check, divergences = _cross_check(dispatch.workflow, ir)
    else:
        check, divergences = _not_requested(), ()
    discovery = _discover_subgraphs(dispatch.workflow)
    # DEC-36 §3.6's union, with DEC-44 §3.1's read beside the getter: the builder reading's
    # direct mounts and the discovered parents, one record per node naming the read(s) that saw
    # it; any record of another code passes through. A getter that was withheld or could not be
    # read is not recorded as a read that ran. The binding record, when there is one, is
    # graph-scoped and so comes first in the §8 order.
    direct, others = split_subgraph_disclosures(inner.disclosures)
    disclosures = in_disclosure_order(
        (
            *others,
            *runtime.binding.disclosures,
            *subgraph_disclosures(
                direct=direct,
                discovered=discovery.parents,
                discovered_by=discovery.read,
                reads_performed=(DIRECT_MOUNT_READ, *discovery.reads),
                unseen=discovery.unseen,
            ),
        )
    )
    return ExtractionEnvelope(
        ir=ir,
        extracted_from=ExtractedFrom(
            source=type_identity(dispatch.workflow),
            family=ObjectFamily.COMPILED,
            sidecar=inner.extracted_from.sidecar,
            managed_state_keys=inner.extracted_from.managed_state_keys,
            compiled=CompiledSurfaces(
                subgraphs=discovery.parents,
                folded_defaults=_folded_defaults(dispatch.builder),
                error_handlers=_error_handlers(dispatch.workflow),
                cross_check=check,
                recursion_limit_binding=runtime.binding.record,
            ),
        ),
        warnings=(*inner.warnings, *runtime.warnings, *divergences),
        disclosures=disclosures,
    )


def _with_runtime(ir: WorkflowIR, runtime: Runtime) -> WorkflowIR:
    """The §3 IR with the §4.1 ``runtime`` block attached — a new document, validated.

    Rebuilt rather than mutated: the IR models are frozen (A6 PC-1), and rebuilt through the
    constructor rather than through ``model_copy`` so the result is validated exactly as an
    extraction's own output is. Nothing else moves, which is rule 3 made structural.
    """
    return WorkflowIR(
        ir_version=ir.ir_version,
        entry=ir.entry,
        finish=ir.finish,
        state=ir.state,
        nodes=ir.nodes,
        edges=ir.edges,
        runtime=runtime,
    )


# ── §4.1: the compiled-level surfaces ────────────────────────────────────────────────────


@dataclass(frozen=True)
class _RuntimeReading:
    """The compiled-level ``runtime`` block, its warnings, and the binding's provenance."""

    runtime: Runtime
    warnings: tuple[ExtractionWarning, ...]
    binding: BindingReading


def _read_runtime(
    compiled: object, node_ids: Sequence[str], declared: DeclaredLimit | None
) -> _RuntimeReading:
    """The ``runtime`` block at the compiled level (IR-SPEC §3.5, §3.7; INTROSPECTION §4.1).

    ``interrupts`` and ``checkpointer`` are read here, Full-knowable at this level. The third
    sub-slot, ``recursion_limit``, is **declared**, never read off the compiled object: it is
    ``declared`` — what the two declaration tiers resolved to, on the builder reading or, on
    the compiled-only path, off the handed object — or absent. The compiled level contributes
    the ``with_config`` binding, which corroborates, conflicts with or (with no declaration)
    discloses, and never enters the slot (DEC-36 §3.3); the substrate's default limit is never
    read (§3.4).

    ``checkpointer`` is emitted **either way** — §4.1: "a known fact either way at compiled
    level, so both values are emitted explicitly; at builder level the slot is absent
    (unknown, never guessed)". That asymmetry is the whole point of the slot, and it is why a
    compiled extraction always carries a ``runtime`` object while a builder one carries one
    only when a declared ``recursion_limit`` resolves.
    """
    interrupts, warnings = _read_interrupts(compiled, node_ids)
    binding = read_binding(compiled, declared)
    return _RuntimeReading(
        runtime=Runtime(
            recursion_limit=None if declared is None else declared.limit,
            interrupts=interrupts,
            checkpointer=_checkpointer(compiled),
        ),
        warnings=(*warnings, *binding.warnings),
        binding=binding,
    )


def _checkpointer(compiled: object) -> Checkpointer | None:
    """``runtime.checkpointer`` — the §4.1 fact, or absence when it is not readable.

    Two values mean "no checkpointer" on the substrate and they are different declarations:
    ``None`` (none was given) and ``False`` (a subgraph explicitly declining to inherit its
    parent's). ir 1.0 carries one boolean, so both map to ``present: false`` — the slot asks
    whether one is attached, and under neither value is one.

    An object that exposes **no** ``checkpointer`` attribute at all is the third case and is
    not the same as either. §4.1 makes presence a known fact "at compiled level"; a surface
    that cannot be read is not that level knowing, so the slot is left absent — §7.1's "absent
    (never guessed)", which is what the builder level already says. No LangGraph object reaches
    this, but §2 defines the family by the Pregel *protocol*, so a third-party implementation
    can. The distinction lands in ``graph_version``, which is why it is drawn rather than
    collapsed into ``false``.

    Compared with ``is``, never ``==``: a foreign object's ``__eq__`` is arbitrary code, and
    ``x in (None, False)`` would run it.
    """
    missing = object()
    checkpointer = getattr(compiled, "checkpointer", missing)
    if checkpointer is missing:
        return None
    return Checkpointer(present=checkpointer is not None and checkpointer is not False)


def _read_interrupts(
    compiled: object, node_ids: Sequence[str]
) -> tuple[Interrupts | None, tuple[ExtractionWarning, ...]]:
    """``interrupt_before_nodes``/``interrupt_after_nodes`` → ``runtime.interrupts`` (§4.1).

    §4.1 states three rules and all three are here: the ``All`` sentinel (the literal ``"*"``)
    "MUST be expanded to the full extracted node-id list (a static, Full-knowable expansion)";
    "an empty gate list emits no member"; and "no gates at all emits no ``interrupts``
    object" — omit-normalized per IR-SPEC §6.3, which maps an empty array onto absence, so
    emitting one would be writing a form canonicalization erases.

    Members are sorted and **not** de-duplicated. IR-SPEC §6.2 classes both arrays as
    set-valued, so authored order carries no semantics and canonicalization re-sorts before
    hashing — sorting here is what keeps two extractions of one unchanged object equal *as
    models*. Deduping would go further than any §6 rule does: §6.3's representation
    normalizations are an exhaustive list and removing duplicates is not among them, and
    :mod:`gebra.ir.canonical` says so in terms for exactly these arrays. Both slots are in
    ``graph_version`` hash scope, so a local dedup would be a digest-affecting choice no spec
    licenses; carrying what the source declared is the only reading that cannot diverge.
    """
    warnings: list[ExtractionWarning] = []
    before = _gate_ids(compiled, "interrupt_before_nodes", node_ids, warnings)
    after = _gate_ids(compiled, "interrupt_after_nodes", node_ids, warnings)
    if not before and not after:
        return None, tuple(warnings)
    return Interrupts(before=before or None, after=after or None), tuple(warnings)


def _gate_ids(
    compiled: object,
    attribute: str,
    node_ids: Sequence[str],
    warnings: list[ExtractionWarning],
) -> tuple[str, ...]:
    """One interrupt gate list as sorted node ids, expanding the ``All`` sentinel."""
    declared = getattr(compiled, attribute, ())
    if isinstance(declared, str):
        if declared == ALL_GATES:
            # The one place a set *is* the right shape: §4.1's expansion is over "the full
            # extracted node-id list", which has one member per node by construction.
            return tuple(sorted(set(node_ids)))
        # The substrate types the member `All | Sequence[str]` with `All = Literal["*"]`, so a
        # different string is out of its own contract. Iterating it would gate on single
        # characters; naming it is the honest reading, and §8's row covers a known field whose
        # *value* is unmappable.
        warnings.append(
            _unsupported(
                "interrupt-gates-unrecognized",
                f"`{attribute}` holds the string {declared!r}, which is neither the `All` "
                f"sentinel {ALL_GATES!r} nor a list of node names, so no gate is projectable",
                location={"attribute": attribute},
            )
        )
        return ()
    if not isinstance(declared, Iterable):
        warnings.append(
            _unsupported(
                "interrupt-gates-unrecognized",
                f"`{attribute}` holds a {type_identity(declared)}, which is neither the "
                f"`All` sentinel nor an iterable of node names",
                location={"attribute": attribute},
            )
        )
        return ()
    gates: list[str] = []
    for name in declared:
        if not isinstance(name, str):
            warnings.append(
                _unsupported(
                    "interrupt-gate-unrepresentable",
                    f"`{attribute}` names a gate of type {type_identity(name)}; an interrupt "
                    "gate is a node id, and only a string names one",
                    location={"attribute": attribute},
                )
            )
            continue
        node_id = _safe_node_id(name)
        if node_id is None:
            warnings.append(
                _unsupported(
                    "interrupt-gate-unrepresentable",
                    f"`{attribute}` names the gate {name!r}, which has no representable node "
                    "id, so it cannot be recorded as one",
                    location={"attribute": attribute},
                )
            )
            continue
        gates.append(node_id)
    return tuple(sorted(gates))


@dataclass(frozen=True)
class _Discovery:
    """What §4.1's subgraph discovery found on one compiled object, and by which read.

    Attributes:
        parents: The node ids discovered to carry a subgraph, in node-id order; empty when no
            read ran or the read that ran found none.
        read: The read that found them — ``get-subgraphs`` (the getter) or ``node-subgraphs``
            (the order's own read, DEC-44 §3.1) — or ``None`` when neither ran.
        unseen: The sentence a disclosure appends when no read ran: the getter was withheld by
            §1 rule 3's order with no order's read possible, or the getter could not be read.
    """

    parents: tuple[str, ...] = ()
    read: str | None = None
    unseen: str | None = None

    @property
    def reads(self) -> tuple[str, ...]:
        """The read this discovery ran, as the record's ``reads_performed`` lists it."""
        return () if self.read is None else (self.read,)


def _discover_subgraphs(compiled: object) -> _Discovery:
    """§4.1's discovery: the node ids that carry a discovered subgraph, keyed first (DEC-44 §3.1).

    The parents, not the children: ir 1.0/1.1 carries each subgraph as its parent node only
    (DEC-19 Ruling 1), so recording who has one is everything this build can say honestly. The
    result is provenance (:attr:`~gebra.extraction.envelope.CompiledSurfaces.subgraphs`) and one
    half of the set the ``subgraph-read-as-one-node`` disclosures are emitted over; the other
    half is the builder's direct-mount read (DEC-36 §3.6). It is a **lower bound, never a
    census**: the substrate computed it at compile time and skipped every subgraph compiled with
    ``checkpointer=False``, and a ``checkpointer=False`` subgraph reached only from inside a node
    body is seen by no read at all. In node-id order — the ledger §6 comparator.

    **The order comes first** (INTROSPECTION-SPEC §1 rule 3, DEC-44 §3.1). ``get_subgraphs()``
    tests each child it yields for truth, so it is called only once the object and each child it
    would yield — the levels it would reach — have passed the key; the walk that keys them
    reads each node's ``subgraphs`` from the node's instance dictionary and calls nothing.
    Where the order withholds the getter, the discovery is the order's own read, recorded as
    ``node-subgraphs``: made at a level whose type passes the key's clause (i) and whose
    instance dictionary is an exact ``dict``, a node is a parent when its ``subgraphs`` is
    non-empty, and of a child only its type is taken. At a level that fails (i), or whose shape
    the read refuses, neither read runs.

    Total by construction — a getter the substrate does not expose, or one that raises, records
    no subgraph rather than failing an extraction over a provenance field — but says which:
    ``read`` is ``None`` when no read ran, so a disclosure never names a read that did not
    happen; an entry the getter yields in a shape this cannot read is skipped.
    """
    keyed = _key_level(compiled)
    if keyed.nodes is None:
        return _Discovery(unseen=GETTER_WITHHELD)
    children = _first_children(keyed.nodes)
    if isinstance(children, str):
        return _Discovery(unseen=GETTER_WITHHELD)
    if keyed.reason is None and _children_admitted(compiled, children):
        parents = _getter_parents(compiled)
        if parents is None:
            return _Discovery(unseen=GETTER_UNREADABLE)
        return _Discovery(parents=parents, read=GET_SUBGRAPHS_READ)
    found: set[str] = set()
    for name, child in children:
        # A parent when its `subgraphs` is non-empty, whatever the first entry is: the read does
        # not test a child for truth, as the getter does, so it counts one the getter omits.
        if child is not _NO_CHILD:
            node_id = _safe_node_id(name)
            if node_id is not None:
                found.add(node_id)
    return _Discovery(parents=tuple(sorted(found, key=node_id_order)), read=NODE_SUBGRAPHS_READ)


def _children_admitted(level: object, children: tuple[tuple[str, object], ...]) -> bool:
    """Whether every child ``level``'s own ``get_subgraphs()`` would yield passes the key.

    The getter reaches one level down — it tests each first child for truth — so these are the
    levels a call on ``level`` would reach (DEC-47 §4 item (l): a default extraction keys no
    other). Each is keyed once, by ``id()``; ``level`` itself, met again as a child, is already
    keyed. A first entry that is ``None`` is no level: the getter's truth test passes over it
    and runs nothing.
    """
    keyed: set[int] = {id(level)}
    for _name, child in children:
        if child is _NO_CHILD or child is None or id(child) in keyed:
            continue
        if _key_level(child).reason is not None:
            return False
        keyed.add(id(child))
    return True


def _getter_parents(compiled: object) -> tuple[str, ...] | None:
    """``get_subgraphs()`` on an object the order admitted → the parents' node ids, or ``None``."""
    getter = getattr(compiled, "get_subgraphs", None)
    if not callable(getter):
        return None
    try:
        discovered = list(getter())
    except Exception:  # noqa: BLE001 - provenance never fails an extraction
        return None
    parents: set[str] = set()
    for item in discovered:
        if not isinstance(item, tuple) or len(item) != 2:
            continue
        name = item[0]
        if not isinstance(name, str):
            continue
        node_id = _safe_node_id(name)
        if node_id is not None:
            parents.add(node_id)
    return tuple(sorted(parents, key=node_id_order))


def _folded_defaults(builder: object) -> tuple[FoldedDefault, ...]:
    """Which node-spec members ``compile()` filled from ``set_node_defaults`` (§4.1).

    The fold is in-place and lossless for the *value*, so the only readable difference between
    an inherited member and an authored one is object identity with the graph-level default —
    which is what this compares. Two consequences, both recorded rather than smoothed:
    an author who passes one policy object to both ``set_node_defaults`` and ``add_node``
    reads back as inheriting it (they did declare the same object), and a substrate that stops
    folding by reference records nothing rather than guessing.

    ``builder._node_defaults`` is a private member and no memo pins it. It is read through
    ``getattr`` with a total fallback for exactly that reason: this is provenance with no ir
    1.0 slot, so a substrate that reshapes it costs a diagnostic, never an extraction.
    """
    defaults = getattr(builder, "_node_defaults", None)
    nodes = getattr(builder, "nodes", None)
    if defaults is None or not isinstance(nodes, Mapping):
        return ()
    try:
        names = sorted(nodes)
    except TypeError:  # a foreign builder whose keys do not order — provenance, so no failure
        return ()
    folded: list[FoldedDefault] = []
    for member in _FOLDABLE_MEMBERS:
        default = getattr(defaults, member, None)
        if default is None:
            continue
        for name in names:
            node_id = _safe_node_id(name)
            if node_id is None:  # pragma: no cover - §3 already refused the name at the boundary
                continue
            if getattr(nodes[name], member, None) is default:
                folded.append(FoldedDefault(node=node_id, member=member))
    return tuple(sorted(folded, key=lambda entry: (entry.node, entry.member)))


def _error_handlers(compiled: object) -> dict[str, str]:
    """``node_error_handler_map`` → node id → handler node id (§4.1, provenance only).

    §4.1 puts this map in provenance in terms — "no ir 1.0 slot; candidate 1.x extensions" —
    so it is recorded as the substrate spells it, with both sides escaped to node ids so a
    consumer can join it against ``nodes[]`` without re-deriving the §5 grammar.
    """
    declared = getattr(compiled, "node_error_handler_map", None)
    if not isinstance(declared, Mapping):
        return {}
    handlers: dict[str, str] = {}
    for node, handler in declared.items():
        if not isinstance(node, str) or not isinstance(handler, str):
            continue
        node_id, handler_id = _safe_node_id(node), _safe_node_id(handler)
        if node_id is not None and handler_id is not None:
            handlers[node_id] = handler_id
    return handlers


# ── §4.2 / §4.3 rule 2: the cross-check ──────────────────────────────────────────────────


@dataclass(frozen=True)
class _Topology:
    """One reading's topology, at the granularity the two levels can be compared at.

    Not an IR: a set-of-incidences view of one, with ``entry``/``finish`` kept as the sentinel
    incidences they are (IR-SPEC §4.2) so that a builder's ``entry`` and a drawing's
    ``__start__`` edges are the same fact in the same slot. ``edges`` is **label-expanded**
    (§4.3 rule 2's own word): each ``path_map`` label is one logical directed edge, which is
    the form the drawn graph is already in.
    """

    nodes: frozenset[str] = frozenset()
    edges: frozenset[tuple[str, str]] = frozenset()
    entry: frozenset[str] = frozenset()
    finish: frozenset[str] = frozenset()
    dynamic_sources: frozenset[str] = frozenset()
    """Nodes the builder reading recorded as ``kind: dynamic`` sources (ir 1.1 — DEC-28).

    Not a fifth thing to compare — the reason the comparison is **declined** on such a document
    (:func:`_cross_check`). §1 rule 3 grades the drawing "heuristic for dynamic branches" (§4.2's own words: "invents implicit conditional edges", "demoted to a cross-check"); what
    is measured rather than inferred is how far that reaches, and it is further than the router:
    at the pinned substrate a graph with a targetless router draws ``__start__ → router`` and
    ``router → __end__`` and **nothing else at all**, dropping every declared edge downstream —
    so the drawn reading is not a cross-check on this document, it is a different graph.
    """

    def reading(self) -> dict[str, Any]:
        """This reading as reportable warning detail, deterministically ordered."""
        return {
            "nodes": tuple(sorted(self.nodes)),
            "edges": tuple(sorted(self.edges)),
            "entry": tuple(sorted(self.entry)),
            "finish": tuple(sorted(self.finish)),
        }


def _not_requested() -> CrossCheck:
    """The record of a cross-check the caller did not ask for (DEC-47 §3.3).

    ``requested`` false, ``performed`` false, no ``declined`` — nothing was declined — and
    ``xray`` the level an asked-for cross-check passes. Made without reading the compiled object.
    """
    return CrossCheck(requested=False, performed=False, xray=CROSS_CHECK_XRAY)


def _cross_check(
    compiled: object, ir: WorkflowIR
) -> tuple[CrossCheck, tuple[ExtractionWarning, ...]]:
    """§4.3 rule 2, with §1 rule 1 given right of way when the two collide.

    Returns the record of whether the comparison happened and, when it did and the readings
    disagreed, the one ``builder-compiled-divergence`` warning §4.3 rule 3 requires. The IR is
    never touched: rule 3 is "any topology divergence leaves the builder-derived IR unchanged".
    """
    declined = _drawing_hazard(compiled, xray=CROSS_CHECK_XRAY)
    if declined is not None:
        return CrossCheck(performed=False, xray=CROSS_CHECK_XRAY, declined=declined), ()
    drawn = _draw(compiled, xray=CROSS_CHECK_XRAY)
    if drawn is None:
        return (
            CrossCheck(
                performed=False,
                xray=CROSS_CHECK_XRAY,
                declined=(
                    "`get_graph()` did not return a readable drawing, so there was nothing to "
                    "compare the builder reading against"
                ),
            ),
            (),
        )
    builder_side = _builder_topology(ir)
    if builder_side.dynamic_sources:
        # §4.3 rule 2 is a SHOULD, and `CrossCheck.declined` exists so that "no divergence
        # warning" never silently means "no comparison ran". Declining rather than comparing is
        # the honest outcome here for a measured reason, not a stylistic one: on a document with
        # a targetless router the drawing does not merely guess the router's branch (§4.2's
        # named heuristic) — it stops there, and every declared edge beyond it is missing from
        # the drawn set. Comparing would report the drawing's own limit as a topology
        # disagreement, on every map-reduce workflow, forever.
        return (
            CrossCheck(
                performed=False,
                xray=CROSS_CHECK_XRAY,
                declined=(
                    "the builder declares a router with no static target set "
                    f"({', '.join(sorted(builder_side.dynamic_sources))}), so `get_graph()`'s "
                    "bounded symbolic execution stops at it and the drawn edge set omits the "
                    "declared topology beyond it; §4.2 grades the drawing heuristic for dynamic "
                    "branches, and a comparison against it would report that limit as a "
                    "divergence"
                ),
            ),
            (),
        )
    compiled_side = _drawn_topology(drawn)
    record = CrossCheck(performed=True, xray=CROSS_CHECK_XRAY)
    deltas = _deltas(builder_side, compiled_side)
    if not deltas:
        return record, ()
    return record, (
        ExtractionWarning(
            code=ExtractionWarningCode.BUILDER_COMPILED_DIVERGENCE,
            message=(
                "the compiled-level drawing disagrees with the builder-derived topology "
                f"({', '.join(sorted(deltas))}); the builder reading is authoritative and the "
                "IR is unchanged"
            ),
            detail={
                "builder": builder_side.reading(),
                "compiled": compiled_side.reading(),
                "delta": deltas,
                "xray": CROSS_CHECK_XRAY,
                "authority": (
                    "DEC-06 / INTROSPECTION-SPEC §4.3 rule 3: builder wins for topology "
                    "intent, so the divergence is recorded and the IR keeps the builder "
                    "reading; the compiled drawing is a bounded symbolic execution and is "
                    "heuristic for dynamic branches (§1 rule 3)"
                ),
            },
        ),
    )


def _drawing_hazard(compiled: object, *, xray: bool) -> str | None:
    """Why ``get_graph()`` must not be called on this object, or ``None`` when it may.

    **The single never-invokes gate for both call sites**, and the reason it exists is that
    §1 rule 3's parenthetical — ``get_graph()`` "stays within never-invokes (no user code
    runs)" — is not true of langgraph 1.2.10. Read against ``pregel/_draw.py`` and
    ``pregel/_algo.py``, one call reaches user bodies by five distinct routes, each guarded
    below:

    1. any user ``BaseChannel`` subclass's methods — earliest ``from_checkpoint`` through
       ``channels_from_checkpoint``, then ``apply_writes`` → ``is_available()`` → ``get()``.
    2. ``apply_writes`` → ``checkpointer.get_next_version``, once per write-application — a
       documented override point on ``BaseCheckpointSaver``, and a saver is the object most
       likely to touch a database.
    3. ``prepare_next_tasks(for_execution=True)`` → ``cache_policy.key_func(val)`` — supplied
       by ``add_node(..., cache_policy=...)``, a member §3 already names.
    4. ``ChannelWrite.invoke`` → per-entry ``mapper(value)`` — LangGraph's own for a
       ``StateGraph``-compiled node, user-supplied for a hand-built ``Pregel``.
    5. ``specs["__root__"].ValueType()`` — reads a channel property **and calls the result as
       a constructor**, which is §1 rule 4's first named hazard (pydantic validators).

    And one route that is not about bodies at all: ``langgraph.pregel.remote.RemoteGraph``
    implements ``PregelProtocol`` with no ``.builder``, and its ``get_graph()`` issues
    ``GET /assistants/{id}/graph``. §1 rule 1 forbids opening a network connection outright, so
    the first test below is on the *class*, and since DEC-44 it is §1 rule 3's key: the drawing
    may be taken only from an object whose type is ``langgraph.pregel.Pregel`` or
    ``CompiledStateGraph`` itself, by identity, holding its members in the shapes LangGraph
    writes (:func:`_key_level`) — never from an arbitrary implementation of the protocol §2
    dispatches on, and never from a user subclass, whatever its body defines. **The order**
    (:func:`_order_walk`) keys every level ``xray`` would recurse into before anything is called
    on any of them — the walk reads each node's ``subgraphs`` from its instance dictionary and
    calls no getter — and the tests below then run on each admitted level, because each is
    drawn by the same loop.

    **One read outside the six** (EX-28; DEC-38 §3.10): the drawing hashes and compares every
    routing label a writer declares for it, and a dict-valued ``destinations=`` hands it the
    author's own label objects. A drawing whose declared labels are not all ``str`` instances is
    declined, and route 4 is applied to the writes a writer registers for the drawing as well as
    to the ones it invokes — each entry read only once its class is known to be LangGraph's
    (:func:`_writer_hazard`, :func:`_entry_hazard`).

    Conservative in the safe direction throughout: a surface that cannot be read is a hazard,
    not an absence of one.
    """
    levels, declined = _order_walk(compiled, every_depth=xray)
    if declined is not None:
        return declined
    for level, graph in levels:
        hazard = _level_hazard(graph)
        if hazard is not None:
            return f"{level} {hazard}"
    return None


def _level_hazard(graph: object) -> str | None:
    """The user-authored object a drawing of ``graph`` would run, named, or ``None``."""
    specs = getattr(graph, "channels", None)
    if not isinstance(specs, Mapping):
        return (
            "exposes no readable channel mapping, so the never-invokes precondition for "
            "running `get_graph()` could not be checked"
        )
    if _ROOT_CHANNEL in specs:
        return (
            f"declares a {_ROOT_CHANNEL!r} channel, whose `ValueType` the drawing reads **and "
            "calls as a constructor** — the pydantic-validator hazard INTROSPECTION-SPEC §1 "
            "rule 4 names first"
        )
    foreign = sorted({type_identity(spec) for spec in specs.values() if not _from_substrate(spec)})
    if foreign:
        return (
            f"binds the user-defined channel class(es) {', '.join(foreign)}, whose methods the "
            "drawing calls — earliest `from_checkpoint`, through `channels_from_checkpoint`, "
            "before any value is asked for"
        )
    checkpointer = getattr(graph, "checkpointer", None)
    if checkpointer is not None and checkpointer is not False and not _from_substrate(checkpointer):
        return (
            f"binds the user-defined checkpointer {type_identity(checkpointer)}, whose "
            "`get_next_version()` the drawing calls once per write-application"
        )
    nodes = getattr(graph, "nodes", None)
    if not isinstance(nodes, Mapping):
        return (
            "exposes no readable node mapping, so the never-invokes precondition for running "
            "`get_graph()` could not be checked"
        )
    for node in nodes.values():
        hazard = _node_hazard(node)
        if hazard is not None:
            return hazard
    return None


def _node_hazard(node: object) -> str | None:
    """What a drawing would run or hash on one node: a cache key function, and what its writers hold.

    The cache key function is route 3. Each writer is then read by :func:`_writer_hazard`: its
    write mappers (route 4) and the static writes it declares for the drawing, whose labels the
    drawing hashes and compares (EX-28; DEC-38 §3.10).
    """
    policy = getattr(node, "cache_policy", None)
    key_func = getattr(policy, "key_func", None) if policy is not None else None
    if key_func is not None and not _from_substrate(key_func):
        return (
            f"binds the user-defined cache key function {type_identity(key_func)}, which the "
            "drawing calls while preparing tasks"
        )
    writers = getattr(node, "writers", None)
    if not isinstance(writers, Iterable):
        return None
    for writer in writers:
        hazard = _writer_hazard(writer)
        if hazard is not None:
            return hazard
    return None


def _writer_hazard(writer: object) -> str | None:
    """What a drawing would run or hash on one writer, named, or ``None``.

    A drawing reaches a writer's contents two ways (``pregel/_draw.py``). It **invokes** a
    ``ChannelWrite``, which calls each of its entries' ``mapper`` — route 4. And it reads the
    writes a writer **declares for static analysis** through ``ChannelWrite.get_static_writes``,
    which has two carriers: the ``static`` member of a write entry — where ``add_node(...,
    destinations=...)`` puts its ``(channel, value, label)`` triples — and the declaration
    ``ChannelWrite.register_writer`` attaches to a writer it marks, which is how a branch's
    ``(entry, label)`` pairs travel. From a declared write the drawing hashes and compares the
    label, and from a registered pair it first assembles the entry, which calls the entry's
    ``mapper`` too. Both carriers are read here, by :func:`_declaration_hazard`.

    **The writer's class first** (EX-28). The drawing invokes every writer that is a
    ``ChannelWrite`` — a subclass's own ``invoke`` included — and reads every other writer while
    it prepares the node, so a writer whose class LangGraph did not define — the author's, or
    another package's — is a hazard by its class, decided from the class alone
    (:func:`_class_from_substrate`) before anything is read from it.
    Every writer LangGraph builds — a ``ChannelWrite``, or the runnable a branch registers — is
    an instance of a LangGraph class.
    """
    if not _class_from_substrate(type(writer)):
        return (
            f"binds a writer of type {type_identity(writer)}, which is not one LangGraph "
            "builds, so the drawing would call or read it through that object's own methods"
        )
    entries = getattr(writer, "writes", None)
    if isinstance(entries, Iterable):
        for entry in entries:
            hazard = _entry_hazard(entry)
            if hazard is not None:
                return hazard
            static = getattr(entry, "static", None)
            if static is not None:
                hazard = _declaration_hazard(static, width=3)
                if hazard is not None:
                    return hazard
    registered = getattr(writer, _REGISTERED_DECLARATION, None)
    if registered is not None:
        return _declaration_hazard(registered, width=2)
    return None


def _entry_hazard(entry: object) -> str | None:
    """Route 4 on one write entry: its class first, then — only on LangGraph's own — its ``mapper``.

    The drawing reads an entry through its own class — ``isinstance`` tests on it, its fields,
    and on a type it does not know a message that renders it — so an entry whose class LangGraph
    did not define (a foreign object, a subclass of LangGraph's entry with a ``mapper`` property
    of its own, or another package's class) is a hazard by its class, decided from the class alone
    (:func:`_class_from_substrate`) before anything is read from the entry. Every entry LangGraph
    builds — ``ChannelWriteEntry``, ``ChannelWriteTupleEntry``, ``Send`` — is an instance of a
    LangGraph class, so its ``mapper``, when it has one, is read through that class's own field
    and takes route 4's test.
    """
    if not _class_from_substrate(type(entry)):
        return (
            f"declares a write entry of type {type_identity(entry)}, which is not one LangGraph "
            "builds, so the drawing would read it through that object's own methods"
        )
    mapper = getattr(entry, "mapper", None)
    if mapper is not None and not _from_substrate(mapper):
        return (
            f"binds the user-defined write mapper {type_identity(mapper)}, which the drawing "
            "calls — through `ChannelWrite.invoke`, a `Runnable.invoke`, or while assembling a "
            "writer's static declaration (`ChannelWrite.get_static_writes`)"
        )
    return None


def _declaration_hazard(declared: object, *, width: int) -> str | None:
    """Whether the static writes one declaration carries can be drawn without running the author's code.

    ``width`` is 3 for a write entry's ``static`` triples, ``(channel, value, label)``, and 2 for
    a registered writer's ``(entry, label)`` pairs; LangGraph builds each declaration as an exact
    ``list`` of exact ``tuple``s. The drawing reads them by plain iteration, indexing and
    unpacking, which a subclass of either could answer with code of its own, so the gate admits an
    exact ``list`` or ``tuple`` of exact tuples — iterated and unpacked by the built-in types
    themselves — and calls any other shape a hazard: conservative in the safe direction, and no
    LangGraph builder produces one.

    **The label** (EX-28; DEC-38 §3.10). The drawing hashes every declared label — an ``Edge``
    and a ``TriggerEdge`` are tuples, kept in sets — and compares it with the edge's target, and
    the builder hands it a ``destinations=`` label exactly as the author wrote it: a dict-valued
    ``destinations=`` reaches ``static`` raw, where a branch's labels arrive rendered by the
    substrate's own ``str()``. A label that is not a ``str`` instance — tested as
    ``issubclass(type(label), str)``, which reads the object's type slot and nothing of the
    object — is the author's object, and its hash is the author's code: an ``Enum`` member's
    reads ``_name_`` through the member's own attribute access. So the drawing is declined
    whatever the object is, as a user-defined channel class is declined whatever its body does,
    and an admitted enum member's ruled read (INTROSPECTION-SPEC §6) is applied by the builder
    reading, never here: it reads the stored value and certifies nothing about the member's own
    methods. A ``str`` instance is admitted, as INTROSPECTION-SPEC §6 reads one as a string
    label; the drawing still runs the hash and comparison a ``str`` subclass defines for itself,
    which this gate does not read.

    **A registered pair's entry** is assembled through its ``mapper`` before its label is read,
    so the entry takes the test a ``ChannelWrite``'s own entries take (:func:`_entry_hazard`):
    its class, read from the class alone, then route 4 on its ``mapper``.
    """
    kind = type(declared)
    if kind is not list and kind is not tuple:
        return (
            f"declares its static writes in a {type_identity(declared)}, which is not an exact "
            "list or tuple, so the drawing would read them through that object's own methods"
        )
    for member in list(cast("list[object]", declared)):
        if type(member) is not tuple or len(cast("tuple[object, ...]", member)) != width:
            return (
                f"declares a static write that is a {type_identity(member)} rather than the "
                f"{width}-tuple LangGraph builds, so the drawing would read it through that "
                "object's own methods"
            )
        write = cast("tuple[object, ...]", member)
        label = write[-1]
        if label is not None and not issubclass(type(label), str):
            return (
                f"declares the routing label of type {type_identity(label)}, which is not a "
                "string: the drawing hashes and compares every label it draws, and an object "
                "that is not a string answers both with its own code — an `Enum` member's hash "
                "reads `_name_` through the member's own attribute access (DEC-38 §3.10)"
            )
        if width == 2:
            hazard = _entry_hazard(write[0])
            if hazard is not None:
                return hazard
    return None


# ── §1 rule 3: the gate's key and the order (ratified — DEC-44 §3.1) ────────────────────
#
# Two kinds of read, and only two. A type, a class namespace or an instance dictionary is read
# through unbound accessors — `type`'s own `__mro__` and `__dict__` descriptors, the owner-checked
# instance-dictionary descriptor, `mappingproxy.items`, and `dict.items`, `list.__iter__` and
# `tuple.__iter__` on a container already shown exact — each iterated, never probed by hashing,
# and one holding a key that is not an exact `str` failing the test it is read for. Every other
# member is read through the attribute access of an object the key has admitted.

#: The label a decline reason gives the object handed in, as the gate's message shape has it.
_ROOT_LEVEL: Final = "the compiled graph"

#: The separator LangGraph's ``get_subgraphs(recurse=True)`` puts between nested node names
#: (``NS_SEP``) — kept so a child level's label reads as it did when that getter named it.
_NAMESPACE_SEPARATOR: Final = "|"

#: ``type``'s own MRO and namespace descriptors, taken once: applied to a class they read its
#: slots without any hook of its metaclass running.
_TYPE_MRO: Final = type.__dict__["__mro__"]
_TYPE_NAMESPACE: Final = type.__dict__["__dict__"]

#: The members DEC-44 §3.1 (ii) requires in plain data, beside ``nodes`` and ``channels``.
_PLAIN_MEMBERS: Final = (
    "config",
    "input_channels",
    "interrupt_before_nodes",
    "interrupt_after_nodes",
    "trigger_to_nodes",
)

#: The tail every key failure carries: what the decline means for this object.
_FOREIGN: Final = (
    "so it is a foreign object under INTROSPECTION-SPEC §1 rule 3's key (DEC-44 §3.1) and "
    "neither of its getters is called nor a drawing of it taken"
)


def _namespace_items(cls: type) -> Iterable[tuple[object, object]]:
    """``cls``'s own namespace, iterated through ``mappingproxy.items`` — never probed by hashing.

    A class namespace is a ``mappingproxy``, which ``dict.items`` refuses; the proxy's own
    ``items`` iterates the exact ``dict`` it wraps.
    """
    namespace = cast("types.MappingProxyType[object, object]", _TYPE_NAMESPACE.__get__(cls))
    return types.MappingProxyType.items(namespace)


def _owned_dictionary(cls: type) -> types.GetSetDescriptorType:
    """The owner-checked instance-dictionary descriptor ``cls``'s MRO carries (DEC-44 §3.1).

    The first class-namespace entry ``__dict__`` along the unbound MRO that is a getset
    descriptor of exact type owned by the class whose namespace holds it — an entry a class body
    binds itself is passed over, as INTROSPECTION-SPEC §3 (iv) reads it. Found once, at import,
    on LangGraph's own classes: the key reads an instance dictionary only of an object whose
    type it has already shown to be one of them, by identity, so the descriptor found here is
    the one that object's MRO carries.
    """
    for klass in _TYPE_MRO.__get__(cls):
        for key, entry in _namespace_items(klass):
            if type(key) is not str or key != "__dict__":
                continue
            if type(entry) is types.GetSetDescriptorType and entry.__objclass__ is klass:
                return entry
            break
    raise TypeError(  # pragma: no cover - every LangGraph class read here carries one
        f"{cls.__qualname__} instances carry no instance dictionary"
    )


#: The descriptors the key reads a level's and a node's instance dictionary through —
#: ``Runnable``'s for both graph classes at the pins (A1-D44), ``PregelNode``'s own for a node.
_PREGEL_DICTIONARY: Final = _owned_dictionary(Pregel)
_COMPILED_DICTIONARY: Final = _owned_dictionary(CompiledStateGraph)
_NODE_DICTIONARY: Final = _owned_dictionary(PregelNode)


def _exact_dictionary(
    obj: object, descriptor: types.GetSetDescriptorType
) -> dict[object, object] | None:
    """``obj``'s instance dictionary through ``descriptor``, or ``None`` unless an exact ``dict``."""
    try:
        held: object = descriptor.__get__(obj)
    except (TypeError, AttributeError):  # pragma: no cover - the type was checked by identity
        return None
    return cast("dict[object, object]", held) if type(held) is dict else None


def _method_names(cls: type) -> frozenset[str]:
    """The names of the functions the classes on ``cls``'s MRO define in their own namespaces.

    A function is a value of exact type ``function``, ``staticmethod`` or ``classmethod``
    (DEC-44 §3.1 (ii)). An instance-dictionary key naming one is a method set on the instance:
    attribute access finds the instance's entry before the class's function, so a getter or a
    drawing would call it in the function's place.
    """
    names: set[str] = set()
    for klass in _TYPE_MRO.__get__(cls):
        for key, value in _namespace_items(klass):
            kind = type(value)
            if type(key) is str and (
                kind is types.FunctionType or kind is staticmethod or kind is classmethod
            ):
                names.add(key)
    return frozenset(names)


def _plain(value: object) -> bool:
    """Whether ``value`` is plain data (INTROSPECTION-SPEC §1 rule 3; DEC-44 §3.1 (ii)).

    ``None``, or an exact ``dict`` with exact-``str`` keys and plain-data values, an exact
    ``list`` or ``tuple`` of plain data, or an exact ``str``, ``int``, ``float`` or ``bool`` —
    walked through the containers' unbound accessors, never hashed, compared or called. A
    container met twice on the walk's path is not plain, so a cycle ends the walk; one shared
    by two branches, never on one path twice, is read twice. The walk keeps its own stack, so
    nesting depth costs no recursion.
    """
    pending: list[tuple[object, bool]] = [(value, False)]
    path: set[int] = set()
    while pending:
        item, leaving = pending.pop()
        if leaving:
            path.discard(id(item))
            continue
        kind = type(item)
        if item is None or kind is str or kind is int or kind is float or kind is bool:
            continue
        members: list[object] = []
        if kind is dict:
            for key, member in dict.items(cast("dict[object, object]", item)):
                if type(key) is not str:
                    return False
                members.append(member)
        elif kind is list:
            members.extend(list.__iter__(cast("list[object]", item)))
        elif kind is tuple:
            members.extend(tuple.__iter__(cast("tuple[object, ...]", item)))
        else:
            return False
        if id(item) in path:
            return False
        path.add(id(item))
        pending.append((item, True))
        pending.extend((member, False) for member in members)
    return True


@dataclass(frozen=True)
class _Keyed:
    """One level as the key read it.

    Attributes:
        reason: Why the level is a foreign object — a fragment the gate's message shape puts
            after the level's label — or ``None`` when it is a stock-substrate object.
        nodes: The level's ``nodes``, read from an exact instance dictionary in the shape (ii)
            names — an exact ``dict`` keyed by exact ``str``s holding ``PregelNode``s by
            identity — for a level whose type passes (i); ``None`` otherwise, which is also
            when the order's own read cannot be made at this level.
    """

    reason: str | None
    nodes: dict[str, PregelNode] | None = None


def _key_level(level: object) -> _Keyed:
    """INTROSPECTION-SPEC §1 rule 3's key on one level, before anything of it is called.

    (i) ``type(level)``, by the built-in one-argument ``type`` and never ``level.__class__``,
    is ``Pregel`` or ``CompiledStateGraph`` itself, compared by ``is`` against the two classes
    this module's imports bind — no ``==``, ``in``, hashing lookup, ``issubclass`` or
    ``isinstance``, each of which can run a foreign metaclass's hooks or the object's own
    ``__class__``. (ii) its instance dictionary, read through the owner-checked descriptor, is
    an exact ``dict`` keyed by exact ``str``s that holds no method set on the instance, its
    ``nodes`` and ``channels`` exact ``dict``s keyed by exact ``str``s, each node a
    ``PregelNode`` by identity, and ``config``, ``input_channels``, the two interrupt lists and
    ``trigger_to_nodes`` plain data. Every user subclass is foreign, whatever its body defines —
    one that defines nothing, or only ``get_subgraphs``, or that writes a ``langgraph`` module
    name, included. What the gate then tests of an admitted level (DEC-44 §3.2) is
    :func:`_level_hazard`'s.
    """
    kind = type(level)
    if kind is Pregel:
        descriptor = _PREGEL_DICTIONARY
    elif kind is CompiledStateGraph:
        descriptor = _COMPILED_DICTIONARY
    elif any(klass is Pregel for klass in _TYPE_MRO.__get__(kind)):
        return _Keyed(
            reason=(
                f"is a {type_label(level)}, a subclass rather than `Pregel` or "
                "`CompiledStateGraph` itself — the key admits those two classes by identity "
                f"alone, whatever a subclass's body defines — {_FOREIGN}"
            )
        )
    else:
        return _Keyed(
            reason=(
                "is not a `langgraph.pregel.Pregel`, so what its `get_graph()` does is its own "
                "business — a `PregelProtocol` implementation may reach the network for it "
                "(`RemoteGraph` does), which INTROSPECTION-SPEC §1 rule 1 forbids outright"
            )
        )
    held = _exact_dictionary(level, descriptor)
    if held is None:
        return _Keyed(
            reason=f"keeps its members in an instance dictionary that is not an exact `dict`, {_FOREIGN}"
        )
    methods = _method_names(kind)
    found: dict[str, object] = {}
    set_on_instance: list[str] = []
    for key, value in dict.items(held):
        if type(key) is not str:
            return _Keyed(
                reason=(
                    "holds an instance-dictionary key that is not an exact `str`, which the "
                    f"key cannot compare without running it, {_FOREIGN}"
                )
            )
        if key in methods:
            set_on_instance.append(key)
        if key == "nodes" or key == "channels" or key in _PLAIN_MEMBERS:
            found[key] = value
    nodes, shape = _node_shape(found.get("nodes", _ABSENT))
    if set_on_instance:
        reason: str | None = (
            f"carries a method set on the instance (`{set_on_instance[0]}`), which attribute "
            f"access finds before LangGraph's own, {_FOREIGN}"
        )
    elif shape is not None:
        reason = f"{shape}, {_FOREIGN}"
    elif not _exact_string_keys(found.get("channels", _ABSENT)):
        reason = f"holds `channels` that are not an exact `dict` keyed by exact `str`s, {_FOREIGN}"
    else:
        reason = next(
            (
                f"holds `{member}` content that is not plain data — `None`, exact `dict`s with "
                "exact-`str` keys, exact `list`s and `tuple`s, and exact `str`, `int`, "
                f"`float` and `bool` — {_FOREIGN}"
                for member in _PLAIN_MEMBERS
                if not _plain(found.get(member))
            ),
            None,
        )
    return _Keyed(reason=reason, nodes=nodes)


#: A member the instance dictionary does not hold, told apart from one holding ``None``.
_ABSENT: Final = object()


def _exact_string_keys(mapping: object) -> bool:
    """Whether ``mapping`` is an exact ``dict`` whose keys are all exact ``str``s."""
    if type(mapping) is not dict:
        return False
    return all(type(key) is str for key, _ in dict.items(cast("dict[object, object]", mapping)))


def _node_shape(nodes: object) -> tuple[dict[str, PregelNode] | None, str | None]:
    """A level's ``nodes`` in the shape (ii) names, or ``None`` and the fragment saying why not."""
    if not _exact_string_keys(nodes):
        return None, "holds `nodes` that are not an exact `dict` keyed by exact `str`s"
    for name, node in dict.items(cast("dict[str, object]", nodes)):
        if type(node) is not PregelNode:
            return None, (
                f"holds the node {name!r} as a {type_label(node)}, which is not LangGraph's "
                "`PregelNode` itself"
            )
    return cast("dict[str, PregelNode]", nodes), None


#: What :func:`_first_children` gives for a node whose ``subgraphs`` is empty — told apart from a
#: first entry that is ``None``: the order's read names a node a parent whatever its non-empty
#: ``subgraphs`` holds first (INTROSPECTION-SPEC §1 rule 3, Order).
_NO_CHILD: Final = object()


def _first_children(
    nodes: dict[str, PregelNode],
) -> tuple[tuple[str, object], ...] | str:
    """Each node's first ``subgraphs`` entry, read from its instance dictionary — the order's read.

    The child as ``get_subgraphs()`` takes it, ``node.subgraphs[0]`` where the list is non-empty
    (:data:`_NO_CHILD` where it is empty), but read without the getter: the node's instance
    dictionary through ``PregelNode``'s own descriptor, an exact ``dict`` iterated for the
    exact-``str`` key ``subgraphs``, whose value must be an exact ``list`` or ``tuple``. Nothing
    of a child is read here — not even its truth, which the getter tests. A fragment naming the
    node is returned instead where the shape is another one, which the order cannot read without
    calling into the node.
    """
    children: list[tuple[str, object]] = []
    for name, node in dict.items(nodes):
        held = _exact_dictionary(node, _NODE_DICTIONARY)
        if held is None:
            return (
                f"holds the node {name!r} with an instance dictionary that is not an exact `dict`"
            )
        subgraphs: object = _ABSENT
        for key, value in dict.items(held):
            if type(key) is not str:
                return (
                    f"holds the node {name!r} with an instance-dictionary key that is not an "
                    "exact `str`"
                )
            if key == "subgraphs":
                subgraphs = value
        kind = type(subgraphs)
        first: object
        if kind is list:
            listed = cast("list[object]", subgraphs)
            first = next(list.__iter__(listed), _NO_CHILD)
        elif kind is tuple:
            held_tuple = cast("tuple[object, ...]", subgraphs)
            first = next(tuple.__iter__(held_tuple), _NO_CHILD)
        else:
            return f"holds the node {name!r} whose `subgraphs` is not an exact `list` or `tuple`"
        children.append((name, first))
    return tuple(children)


def _order_walk(
    root: object, *, every_depth: bool
) -> tuple[tuple[tuple[str, object], ...], str | None]:
    """INTROSPECTION-SPEC §1 rule 3's order: every level a drawing would reach, keyed first.

    Returns the admitted levels with their labels, in the order the walk met them, and the
    first reason a level is foreign — ``None`` when every level passes. With ``every_depth``
    off the drawing is one level deep (``xray=False``: ``Pregel.get_graph`` gathers subgraphs
    only when ``xray`` is set), so the object alone is keyed; with it on, each node's first
    ``subgraphs`` entry is a level the drawing recurses into, keyed before any of it is read
    (:func:`_first_children`). The walk keys each level once, on a visited set keyed by
    ``id()``, so it hashes no level; a level met again on the walk's path is a cycle,
    through which ``get_subgraphs(recurse=True)`` and an ``xray`` drawing would recurse without
    end, so the drawing is declined there. The walk writes nothing into the document, so a
    cyclic mount gains no warning.
    """
    keyed = _key_level(root)
    if keyed.reason is not None or keyed.nodes is None:
        return (), f"{_ROOT_LEVEL} {keyed.reason}"
    levels: list[tuple[str, object]] = [(_ROOT_LEVEL, root)]
    if not every_depth:
        return tuple(levels), None
    try:
        declined = _walk_below(
            _ROOT_LEVEL, keyed.nodes, "", path=(id(root),), visited={id(root)}, levels=levels
        )
    except RecursionError:
        declined = (
            f"{_ROOT_LEVEL} nests its mounts deeper than the order's walk can follow, so the "
            "levels a drawing would reach could not all be keyed"
        )
    return tuple(levels), declined


def _walk_below(
    label: str,
    nodes: dict[str, PregelNode],
    prefix: str,
    *,
    path: tuple[int, ...],
    visited: set[int],
    levels: list[tuple[str, object]],
) -> str | None:
    """Key the children of one admitted level, depth first; the first decline, or ``None``."""
    children = _first_children(nodes)
    if isinstance(children, str):
        return f"{label} {children}, so the order cannot find what a drawing would reach below it"
    for name, child in children:
        # No level below: an empty `subgraphs`, or a first entry of `None`, which the drawing's
        # `get_subgraphs()` passes over by its truth test — run by the interpreter alone.
        if child is _NO_CHILD or child is None:
            continue
        here = f"{prefix}{name}"
        if id(child) in path:
            return (
                f"{label} mounts, at {name!r}, a level the order's walk has already met on its "
                "path, through which `get_subgraphs(recurse=True)` and an `xray` drawing would "
                "recurse without end"
            )
        if id(child) in visited:
            continue
        child_label = f"the subgraph at {here!r}"
        keyed = _key_level(child)
        if keyed.reason is not None or keyed.nodes is None:
            return f"{child_label} {keyed.reason}"
        visited.add(id(child))
        levels.append((child_label, child))
        declined = _walk_below(
            child_label,
            keyed.nodes,
            f"{here}{_NAMESPACE_SEPARATOR}",
            path=(*path, id(child)),
            visited=visited,
            levels=levels,
        )
        if declined is not None:
            return declined
    return None


def _from_substrate(value: object) -> bool:
    """Whether ``value`` comes from LangGraph itself rather than from the user.

    ``__module__`` off the value where it has one of its own — a function or a class carries
    it, and that is what a mapper or a key function is — and off its type otherwise, which is
    where an *instance* of a channel or a saver answers from. A value that answers with
    anything but a string is treated as foreign: this is the safe direction, and it is the
    answer an exotic metaclass gets rather than an ``AttributeError`` out of ``extract()``.
    """
    module = getattr(value, "__module__", None)
    if not isinstance(module, str):
        module = getattr(type(value), "__module__", None)
    return isinstance(module, str) and module.partition(".")[0] == _SUBSTRATE_PACKAGE


#: ``type``'s own ``__module__`` descriptor, taken once: applied to a class it reads the class's
#: module without going through the class's metaclass (EX-28's entry test).
_TYPE_MODULE: Final = type.__dict__["__module__"]


def _class_from_substrate(cls: type[object]) -> bool:
    """Whether ``cls`` is a class LangGraph defines — decided from the class, never an instance.

    :func:`_from_substrate` reads ``__module__`` off the value it is handed, which on an instance
    of the author's class is that class's own attribute access. This reads the class's module
    through ``type``'s own descriptor and requires an exact ``str``, so no ``__getattribute__``
    of the instance and no hook of the class's metaclass runs; what it trusts is the same
    ``__module__`` provenance the gate trusts everywhere (``tests/never_invokes_audit.md`` §5). A
    heap class keeps its module in its own namespace, so the read is a lookup there — the
    lookup :func:`gebra.naming.type_identity` makes too (EX-27's residue 3, EX-30's). A class
    whose namespace holds no ``__module__`` key (one ``type()`` built under globals with no
    ``__name__``), or whose descriptor read fails any other way, is not LangGraph's: a surface
    that cannot be read is a hazard, never an exception out of ``extract()``.
    """
    try:
        module = _TYPE_MODULE.__get__(cls)
    except Exception:  # noqa: BLE001 - an unreadable provenance is a hazard, as everywhere here
        return False
    return type(module) is str and module.partition(".")[0] == _SUBSTRATE_PACKAGE


def _draw(compiled: object, *, xray: bool) -> object | None:
    """``get_graph()``, called once and totally — the §4.2 cross-check/extraction surface.

    ``except Exception`` rather than a bare call because the drawing is a 250-step bounded
    symbolic execution of a foreign object; a substrate that raises inside it must cost a
    diagnostic, not an extraction. It is deliberately **not** ``BaseException``: a tripwire
    sentinel that derives from ``BaseException`` must escape this, and the fixtures that
    derive from ``Exception`` record before they raise so a swallowed one still fails the run.
    """
    getter = getattr(compiled, "get_graph", None)
    if not callable(getter):
        return None
    try:
        drawn: object = getter(xray=xray)
    except Exception:  # noqa: BLE001 - see the docstring: a drawing never fails an extraction
        return None
    return drawn


def _builder_topology(ir: WorkflowIR) -> _Topology:
    """The builder-derived reading, label-expanded (§4.3 rule 2).

    A ``dynamic`` edge contributes no incidence — it declares no target to expand — and is
    recorded in :attr:`_Topology.dynamic_sources` instead, which is what keeps the drawing's
    invented branch out of the delta rather than out of sight.
    """
    edges: set[tuple[str, str]] = set()
    finish: set[str] = set(_sentinel_members(ir.finish))
    dynamic_sources: set[str] = set()
    for edge in ir.edges:
        source = getattr(edge, "from_", None) or ""
        if isinstance(edge, NormalEdge):
            edges.add((source, edge.to))
            continue
        if isinstance(edge, ConditionalEdge):
            for target in edge.path_map.values():
                if target == END_LABEL:
                    finish.add(source)
                else:
                    edges.add((source, target))
            continue
        if isinstance(edge, DynamicEdge):
            dynamic_sources.add(source)
            continue
        edges.add((source, edge.to))
    return _Topology(
        nodes=frozenset(node.id for node in ir.nodes),
        edges=frozenset(edges),
        entry=frozenset(_sentinel_members(ir.entry)),
        finish=frozenset(finish),
        dynamic_sources=frozenset(dynamic_sources),
    )


def _sentinel_members(wired: str | Sequence[str]) -> tuple[str, ...]:
    """``entry``/``finish`` in either canonical representation, as a tuple (IR-SPEC §6.3)."""
    return (wired,) if isinstance(wired, str) else tuple(wired)


def _drawn_topology(drawn: object) -> _Topology:
    """The compiled-level reading, folded to the granularity the builder reading is at.

    Two normalizations, both inside §4.3 rule 2's "modulo ``__start__``/``__end__`` and known
    implicit-edge heuristics":

    * A drawn id is folded to its first ``:``-separated segment. §4.2: "Drawn ``:``-prefixed
      ids map to ledger path segments" — under ``xray`` the drawing expands *inside* the
      subgraphs the builder reading holds as single nodes, so folding is what puts the two
      readings at one granularity instead of reporting the expansion itself as a disagreement.
    * An edge whose endpoints fold to one node **and** at least one of whose endpoints was
      expanded is subgraph-internal — an artifact of that expansion with no counterpart at
      this level. A genuine top-level self-loop has neither endpoint expanded and survives,
      which is why the test is on the expansion rather than on the folded equality alone.
    """
    edges: set[tuple[str, str]] = set()
    entry: set[str] = set()
    finish: set[str] = set()
    nodes: set[str] = set()
    for identifier in _drawn_node_ids(drawn):
        folded = _fold(identifier)
        if folded is not None:
            nodes.add(folded)
    for source, target in _drawn_edges(drawn):
        expanded = DRAWN_SEPARATOR in source or DRAWN_SEPARATOR in target
        if source == START and target == END:
            continue
        if source == START:
            folded = _fold(target)
            if folded is not None:
                entry.add(folded)
            continue
        if target == END:
            folded = _fold(source)
            if folded is not None:
                finish.add(folded)
            continue
        head, tail = _fold(source), _fold(target)
        if head is None or tail is None or (expanded and head == tail):
            continue
        edges.add((head, tail))
    return _Topology(
        nodes=frozenset(nodes),
        edges=frozenset(edges),
        entry=frozenset(entry),
        finish=frozenset(finish),
    )


def _fold(identifier: str) -> str | None:
    """A drawn id as the top-level node id it belongs to, or ``None`` when it is a sentinel."""
    top = identifier.partition(DRAWN_SEPARATOR)[0]
    if top in RESERVED_SEGMENTS:
        return None
    return _safe_node_id(top)


def _drawn_node_ids(drawn: object) -> tuple[str, ...]:
    """The drawn graph's node ids, each a built-in ``str``. Reads two attributes, calls nothing."""
    nodes = getattr(drawn, "nodes", None)
    if not isinstance(nodes, Mapping):
        return ()
    return tuple(text for text in map(_drawn_text, nodes) if text is not None)


def _drawn_edges(drawn: object) -> tuple[tuple[str, str], ...]:
    """The drawn graph's ``(source, target)`` pairs. Reads attributes and calls nothing."""
    edges = getattr(drawn, "edges", None)
    if not isinstance(edges, Iterable):
        return ()
    pairs: list[tuple[str, str]] = []
    for edge in edges:
        source = _drawn_text(getattr(edge, "source", None))
        target = _drawn_text(getattr(edge, "target", None))
        if source is not None and target is not None:
            pairs.append((source, target))
    return tuple(pairs)


def _drawn_text(value: object) -> str | None:
    """A drawn id or label as a built-in ``str``, or ``None`` when it is not a ``str`` instance.

    Tested as ``issubclass(type(value), str)``, never ``isinstance(value, str)``: on a miss
    ``isinstance`` reads ``__class__`` through the value's own attribute access, and a drawn
    edge's ``data`` is whatever object the author declared as its label (EX-28; DEC-38 §3.10).
    A ``str`` subclass is projected through ``"".join((value,))``, which reads its buffer at C
    level and returns a built-in ``str`` without calling one of its methods — so the
    comparisons, hashing and normalization that follow run ``str``'s own code, the reading
    INTROSPECTION-SPEC §6 gives a ``str``-instance label (DEC-32's str-subclass clause).
    """
    if not issubclass(type(value), str):
        return None
    return "".join((cast("str", value),))


def _deltas(builder: _Topology, compiled: _Topology) -> dict[str, Any]:
    """What the two readings disagree about, in both directions; empty when they agree."""
    deltas: dict[str, Any] = {}
    for name, left, right in (
        ("nodes", builder.nodes, compiled.nodes),
        ("edges", builder.edges, compiled.edges),
        ("entry", builder.entry, compiled.entry),
        ("finish", builder.finish, compiled.finish),
    ):
        only_builder = tuple(sorted(left - right))
        only_compiled = tuple(sorted(right - left))
        if only_builder:
            deltas[f"{name}_only_in_builder"] = only_builder
        if only_compiled:
            deltas[f"{name}_only_in_compiled"] = only_compiled
    return deltas


# ── §4.3 rule 4: the compiled-only downgrade ─────────────────────────────────────────────


@dataclass
class _DrawnReading:
    """What one pass over a drawn graph has read — the compiled-only counterpart of §3's."""

    node_ids: dict[str, str] = field(default_factory=dict)
    normal_edges: set[tuple[str, str]] = field(default_factory=set)
    conditional_edges: list[Edge] = field(default_factory=list)
    entry: set[str] = field(default_factory=set)
    finish: set[str] = field(default_factory=set)
    warnings: list[ExtractionWarning] = field(default_factory=list)
    end_labelled: bool = False


def _extract_compiled_only(
    dispatch: Dispatch, *, sidecar: SidecarReading | None
) -> ExtractionEnvelope:
    """§4.3 rule 4: "A Pregel object with no ``.builder`` extracts compiled-only".

    "…with every §3-derived field downgraded one knowability class; the downgrade is recorded
    by the ``compiled-only-extraction`` warning (§8), emitted once per extraction." Read
    against §7.1, that sentence fixes what this path may and may not say:

    * **Topology** is Full at builder level and is taken here from a bounded symbolic
      execution, so it lands one class down — Declared-trusted, which is what the warning
      records. It is what the drawing declares, with no target invented.
    * **Σ** has no source at all. §3's ``state`` row reads a ``StateGraph``'s channels *and*
      its schemas and input schema; a raw Pregel carries channels with no declaration of which
      of them are state, and no spec states the difference. So ``state`` is absent — §0's
      Runtime-only discipline, "the IR MUST model its absence honestly, never guess" — rather
      than a guess dressed as a downgrade.
    * **Contracts** are resolved with no bound object. §3 reaches the decorator and
      tool-carried tiers through ``StateNodeSpec.runnable``, which this family has no
      counterpart for that any spec names, so those tiers withdraw and the D-011 defaults
      apply — §7.1's "Declared-trusted; D-011 default → Inferred-warned" is *literally* the
      one-class downgrade, so this is the rule applied rather than a second decision. The
      ``gebra.toml`` tier still applies: a sidecar is a §2 surface, not a §3-derived field,
      and dropping a declaration an author wrote in a file would be a silent loss.

    The compiled-level slots are **not** downgraded: ``runtime.interrupts`` and
    ``runtime.checkpointer`` are Full "at the compiled level only" (§7.1), and this *is* that
    level. ``runtime.recursion_limit`` is declared rather than derived, so it is not a
    §3-derived field either: with no builder to carry it, the declaration is read off the
    handed object itself — "only an object with no builder carries the attribute itself"
    (ANNOTATION-API-SPEC §1a) — over the sidecar's ``[runtime]`` table, which is what makes the
    table the surface for a graph whose code an adopter cannot annotate (§2, §6).
    """
    workflow = dispatch.workflow
    hazard = _drawing_hazard(workflow, xray=False)
    if hazard is not None:
        raise ExtractionError.for_object(
            workflow,
            "this Pregel object has no `.builder` backreference, and its `get_graph()` — the "
            f"only surface §4.3 rule 4 has — cannot be called: {hazard}. INTROSPECTION-SPEC §1 "
            "rule 1 is a MUST and §2's own dispatch already refuses a Pregel-protocol object "
            "with no usable `get_graph()`, so this build refuses rather than running it",
            reason=ExtractionErrorReason.NO_EXTRACTABLE_SURFACE,
            family=ObjectFamily.COMPILED,
        )
    drawn = _draw(workflow, xray=False)
    if drawn is None:
        raise ExtractionError.for_object(
            workflow,
            "this Pregel object has no `.builder` backreference and its `get_graph()` did not "
            "return a readable drawing, so there is no surface to extract from "
            "(INTROSPECTION-SPEC §2, §4.3 rule 4)",
            reason=ExtractionErrorReason.NO_EXTRACTABLE_SURFACE,
            family=ObjectFamily.COMPILED,
        )
    annotations = SidecarReading() if sidecar is None else sidecar
    reading = _read_drawn(drawn, workflow=workflow)
    if not reading.node_ids:
        raise ExtractionError.for_object(
            workflow,
            "this graph draws no node, so there is nothing to extract: the IR requires at "
            "least one node (IR-SPEC §2.1, INTROSPECTION-SPEC §2)",
            reason=ExtractionErrorReason.EMPTY_NODE_SET,
            family=ObjectFamily.COMPILED,
        )
    node_ids = tuple(sorted(reading.node_ids.values()))
    contracts, contract_warnings = _resolve_without_builder(node_ids, annotations)
    declaration = read_compiled_only_declaration(workflow, annotations)
    runtime = _read_runtime(workflow, node_ids, declaration.declared)
    edges: tuple[Edge, ...] = (
        *(
            NormalEdge(kind="normal", **{"from": source}, to=target)
            for source, target in sorted(reading.normal_edges)
        ),
        *reading.conditional_edges,
    )
    ir = WorkflowIR(
        # IR-SPEC §8's minimal stamping, through the one helper rather than a literal: this
        # path draws rather than reads declarations, so it emits no `dynamic` edge today and
        # the answer is "1.0" — said by the policy, so a future drawn-router reading cannot
        # leave a stale version behind it.
        ir_version=lowest_ir_version(edges),
        entry=_collapse(reading.entry),
        finish=_collapse(reading.finish),
        state=None,
        nodes=tuple(Node(id=node_id, annotations=contracts.get(node_id)) for node_id in node_ids),
        edges=edges,
        runtime=runtime.runtime,
    )
    discovery = _discover_subgraphs(workflow)
    return ExtractionEnvelope(
        ir=ir,
        extracted_from=ExtractedFrom(
            source=type_identity(workflow),
            family=ObjectFamily.COMPILED,
            sidecar=None if annotations.path is None else str(annotations.path),
            compiled=CompiledSurfaces(
                subgraphs=discovery.parents,
                error_handlers=_error_handlers(workflow),
                recursion_limit_binding=runtime.binding.record,
            ),
        ),
        warnings=(
            *sidecar_warnings(annotations),
            _compiled_only_warning(workflow),
            *reading.warnings,
            *declaration.warnings,
            *runtime.warnings,
            *contract_warnings,
            *unknown_node_warnings(annotations, node_ids),
        ),
        # §4.3 rule 4 has no builder, so no direct-mount read: the discovered parents — the
        # getter's, or the order's read where the order withholds the getter (DEC-44 §3.1) — are
        # the whole subgraph set here, and every `checkpointer=False` child is invisible
        # (DEC-36). The binding record, when there is one, is graph-scoped and comes first (§8).
        disclosures=in_disclosure_order(
            (
                *runtime.binding.disclosures,
                *subgraph_disclosures(
                    discovered=discovery.parents,
                    discovered_by=discovery.read,
                    reads_performed=discovery.reads,
                ),
            )
        ),
    )


def _compiled_only_warning(workflow: object) -> ExtractionWarning:
    """The one ``compiled-only-extraction`` record — "emitted once per extraction" (§8).

    Once is structural rather than counted: this is the single construction site, called from
    the single place §2's dispatch can reach the rule-4 path.
    """
    return ExtractionWarning(
        code=ExtractionWarningCode.COMPILED_ONLY_EXTRACTION,
        message=(
            f"{type_identity(workflow)} exposes no `.builder` backreference, so it was "
            "extracted from the compiled level alone and every builder-derived field is one "
            "knowability class less certain"
        ),
        detail={
            "object_type": type_identity(workflow),
            "extraction_level": "compiled",
            "downgrade": (
                "every §3-derived field *with a compiled-level source* drops one knowability "
                "class, Runtime-only being the lattice floor: topology comes from "
                "`get_graph()`, a bounded symbolic execution of the Pregel loop, so it is "
                "Declared-trusted rather than Full"
            ),
            "absent": ("state",),
            "state_absent": (
                "Σ's only source is builder-level, so §4.3 rule 4's downgrade does not reach "
                "it and §0's never-guess discipline governs: a raw Pregel declares nowhere "
                "which channels are Σ, and `get_input_jsonschema()` is not a Σ source — it "
                "reflects the input schema, is not total (a single-channel object answers a "
                "bare string schema), and the channel mapping mixes state with plumbing "
                "(ratified — DEC-19)"
            ),
            "contracts_defaulted": (
                "the decorator and tool-carried tiers are reached through "
                "`StateNodeSpec.runnable`, which this family has no counterpart for, so those "
                "tiers withdraw and the D-011 defaults apply; a `gebra.toml` entry still wins "
                "its slots"
            ),
        },
    )


def _resolve_without_builder(
    node_ids: Sequence[str], sidecar: SidecarReading
) -> tuple[dict[str, Annotations], tuple[ExtractionWarning, ...]]:
    """The ANNOTATION §3 chain with no bound object — sidecar tier plus the D-011 defaults."""
    contracts: dict[str, Annotations] = {}
    warnings: list[ExtractionWarning] = []
    cache = SourceCache()
    for node_id in node_ids:
        resolved = resolve_node(
            node_id,
            None,
            sidecar_entry=sidecar.entries.get(node_id),
            state_schema=None,
            cache=cache,
        )
        members = {
            slot: resolved.contract.slot_value(slot) for slot in resolved.contract.declared_slots()
        }
        # The empty case is unreachable while §4's D-011 defaults fill `pure`/`effect` for every
        # node, and it is kept because that is a property of the *chain*, not of this loop: an
        # empty `Annotations` object is not the same document as no annotations at all (§6.3).
        if members:  # pragma: no branch
            contracts[node_id] = Annotations.model_validate(members)
        warnings.extend(resolved.warnings)
    return contracts, tuple(warnings)


def _read_drawn(drawn: object, *, workflow: object) -> _DrawnReading:
    """One pass over a drawn graph — the compiled-only topology reading.

    The drawn graph is already in the label-expanded form the IR's ``path_map`` denotes, so
    the pass groups its conditional edges back per source: a drawn edge's ``data`` **is** the
    ``path_map`` label the declaration carried (verified on langgraph 1.2.10), and an
    unlabelled one falls to the identity map ``{target: target}`` — the substrate's own
    conversion for a list-valued ``path_map``, and the convention §3's ``ends`` row already
    reads across. No ``condition`` is emitted: ``condition`` is "the declared branch name" and
    a drawing carries none, so inventing one would put a string this build made up inside
    ``graph_version``.
    """
    reading = _DrawnReading()
    for identifier in _drawn_node_ids(drawn):
        if identifier in RESERVED_SEGMENTS:
            continue
        node_id = _safe_node_id(identifier)
        if node_id is None:
            reading.warnings.append(
                _unsupported(
                    "drawn-node-unrepresentable",
                    f"the drawn node {identifier!r} has no representable node id, so it cannot "
                    "be carried",
                    location={"node": identifier},
                    ir_partial=True,
                )
            )
            continue
        reading.node_ids[identifier] = node_id
    routers: dict[str, dict[str, str]] = {}
    for edge in _drawn_edge_records(drawn):
        _read_drawn_edge(edge, reading, routers)
    for source in sorted(routers):
        path_map = routers[source]
        # A source only enters `routers` by having a label written to it, so the empty case is
        # unreachable — and it is kept because DEC-18 ruled `path_map: {}` out *in terms*, so
        # emitting one is the failure this guard names rather than a defensive nicety.
        if path_map:  # pragma: no branch
            reading.conditional_edges.append(
                ConditionalEdge(
                    kind="conditional", **{"from": source}, codomain=None, path_map=path_map
                )
            )
    _warn_missing_wiring(reading)
    return reading


@dataclass(frozen=True)
class _DrawnEdge:
    """One drawn edge, read down to the members the IR can use."""

    source: str
    target: str
    label: str | None
    conditional: bool
    unspelled: str | None = None
    """The type of a label that is not a ``str`` instance, named; ``None`` for every other edge.

    The drawn path spells string labels only — INTROSPECTION-SPEC §6's admission of an ``Enum``
    member is applied on the builder path, and DEC-38 §3.10 applies it on the drawn path nowhere
    — so such a row is read as an unlabelled one and warned (:func:`_read_drawn_edge`).
    """


def _drawn_edge_records(drawn: object) -> tuple[_DrawnEdge, ...]:
    """The drawn edges as records. Attribute reads only; nothing on the edge is called.

    The source, target and label are each read by :func:`_drawn_text` — a type-slot test and a
    C-level copy — so a label the author declared as an object of their own (a dict-valued
    ``destinations=`` reaches the drawing raw) has no attribute read and no method run here:
    not its ``__class__``, which ``isinstance`` read before EX-28, and none of its methods. Its
    type is named for the warning by :func:`gebra.naming.type_identity`, the spelling every
    boundary refusal uses, whose lookup in that type's namespace is a recorded route of its own
    (``tests/never_invokes_audit.md``, EX-27's residue 3). Since EX-28 the gate declines every
    drawing whose declared labels are not ``str`` instances, so such a label reaches this
    reading only from a drawing the substrate did not make.
    """
    edges = getattr(drawn, "edges", None)
    if not isinstance(edges, Iterable):
        return ()
    records: list[_DrawnEdge] = []
    for edge in edges:
        source = _drawn_text(getattr(edge, "source", None))
        target = _drawn_text(getattr(edge, "target", None))
        if source is None or target is None:
            continue
        conditional = getattr(edge, "conditional", False) is True
        data = getattr(edge, "data", None)
        label = _drawn_text(data)
        # Only a conditional row carries a label into the IR, so only its type is named.
        unspelled = conditional and data is not None and label is None
        records.append(
            _DrawnEdge(
                source=source,
                target=target,
                label=label or None,
                conditional=conditional,
                unspelled=type_identity(data) if unspelled else None,
            )
        )
    return tuple(sorted(records, key=lambda record: (record.source, record.target)))


def _read_drawn_edge(
    edge: _DrawnEdge, reading: _DrawnReading, routers: dict[str, dict[str, str]]
) -> None:
    """One drawn edge into the reading: a sentinel incidence, a normal edge, or a router row."""
    if edge.source == START and edge.target == END:
        reading.warnings.append(
            _unsupported(
                "start-to-end-edge",
                "the drawing wires START directly to END; ir 1.0 records sentinel incidences "
                "through `entry`/`finish` node ids, and neither sentinel is a node id",
                location={"edge": {"from": START, "to": END}},
                ir_partial=True,
            )
        )
        return
    if edge.source == START:
        target = _drawn_reference(edge.target, reading, where="entry wiring")
        if target is not None:
            reading.entry.add(target)
        return
    if edge.conditional and edge.unspelled is not None:
        # INTROSPECTION-SPEC §2's posture for a supported object: a construct the IR cannot map is
        # warned inside the IR — never a silent partial IR, and no refusal past the boundary — and
        # DEC-38 §3.10 applies its enum read on the drawn path nowhere. So the row is read as an
        # unlabelled one, by the convention below, and the warning says so. (DEC-32's
        # Consequences record the drawn reading's never-refuse totality as the reason its
        # collision rule stays open there; they rule nothing about this row.)
        reading.warnings.append(
            _unsupported(
                "drawn-label-unrepresentable",
                f"the drawing labels its conditional row from {edge.source!r} to "
                f"{edge.target!r} with an object of type {edge.unspelled}, which is not a "
                "string; the drawn path spells string labels only, so the row is read as an "
                "unlabelled one and the declared label is not carried",
                location={"edge": {"from": edge.source, "to": edge.target}},
                ir_partial=True,
            )
        )
    if edge.target == END:
        source = _drawn_reference(edge.source, reading, where="finish wiring")
        if source is None:
            return
        if edge.conditional and edge.label is not None:
            routers.setdefault(source, {})[_path_map_label(edge.label)] = END_LABEL
            reading.end_labelled = True
        else:
            reading.finish.add(source)
        return
    source = _drawn_reference(edge.source, reading, where="edge source")
    target = _drawn_reference(edge.target, reading, where="edge target")
    if source is None or target is None:
        return
    if edge.conditional:
        label = edge.label if edge.label is not None else edge.target
        routers.setdefault(source, {})[_path_map_label(label)] = target
        return
    reading.normal_edges.add((source, target))


def _drawn_reference(identifier: str, reading: _DrawnReading, *, where: str) -> str | None:
    """A drawn endpoint as a node id, or ``None`` when it has no ir 1.0 form."""
    if identifier in RESERVED_SEGMENTS:
        reading.warnings.append(
            _unsupported(
                "reserved-drawn-target",
                f"the drawing's {where} names the reserved sentinel {identifier!r}; ir 1.0 has "
                "no carrier for it and the segment is never emitted",
                location={"reference": identifier},
                ir_partial=True,
            )
        )
        return None
    node_id = _safe_node_id(identifier)
    if node_id is None:
        reading.warnings.append(
            _unsupported(
                "drawn-node-unrepresentable",
                f"the drawing's {where} names {identifier!r}, which has no representable node id",
                location={"reference": identifier},
                ir_partial=True,
            )
        )
    return node_id


def _warn_missing_wiring(reading: _DrawnReading) -> None:
    """The §2 missing-wiring warnings, read off the drawing instead of off a builder.

    Scoped exactly as DEC-18 scoped them: the finish side fires only when the drawing shows no
    END incidence of either kind, so a graph that reaches END only through a labelled router
    row is ``finish: []`` and warning-free.
    """
    if not reading.entry:
        reading.warnings.append(
            _unsupported(
                "missing-start-wiring",
                "the drawing wires START to no node, so no entry point is statically knowable",
                location={"sentinel": START},
                ir_partial=True,
            )
        )
    if not reading.finish and not reading.end_labelled:
        reading.warnings.append(
            _unsupported(
                "missing-finish-wiring",
                "the drawing wires no node to END and no router row targets it, so no terminal "
                "wiring is statically knowable",
                location={"sentinel": END},
                ir_partial=True,
            )
        )


def _collapse(wired: set[str]) -> str | tuple[str, ...]:
    """A wired sentinel set in its canonical representation (IR-SPEC §6.3)."""
    if len(wired) == 1:
        return next(iter(wired))
    return tuple(sorted(wired))


# ── shared helpers ───────────────────────────────────────────────────────────────────────


def _path_map_label(label: str) -> str:
    """A drawn router label as an IR ``path_map`` key — NFC-normalized, never coerced.

    The same forced reading :func:`gebra.extraction.builder._path_map_label` applies one level
    up, and for the same reason: IR-SPEC §6.3 puts ``path_map`` labels in the NFC identifier
    role and canonicalization **refuses** a label that is not in that form rather than
    normalizing one, so emitting the drawn bytes verbatim would produce an IR that §2 says must
    exist and that raises ``CanonicalizationError`` the moment anyone asks it for a
    ``graph_version``.

    The **unlabelled** row's fallback is the drawn *source name*, normalized here and escaped
    nowhere — deliberately the same spelling ``_read_declared_destinations`` produces for the
    equivalent tuple-valued ``ends`` (label = the declared name, value = its escaped node id),
    so one graph read through the builder and through its own drawing produces one
    ``path_map``. Keying it with the escaped id instead would put two spellings of one routing
    declaration into ``graph_version``.
    """
    return unicodedata.normalize("NFC", label)


def _safe_node_id(name: str) -> str | None:
    """A source name as an IR node id, or ``None`` when the §5 grammar admits none.

    Total where :func:`gebra.extraction.builder._node_id` refuses, and deliberately so: every
    caller here is either a diagnostic (the cross-check, provenance) or a drawn reference the
    §2 error posture keeps inside the IR as a warning. Refusing an extraction over a name the
    §3 pass already accepted would be the compiled level overruling the builder, which §4.3
    rule 1 forbids.
    """
    try:
        return node_id_from_names([name])
    except NodeIdError:
        return None


def _unsupported(
    construct: str,
    why: str,
    *,
    location: Mapping[str, Any],
    ir_partial: bool = False,
    node: str | None = None,
) -> ExtractionWarning:
    """One ``unsupported-construct`` carrying its §8 row's four facts."""
    return ExtractionWarning(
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
