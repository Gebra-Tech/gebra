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
drawing behind the gate, or refuses, whether asked or not. §1 rule 3 licenses the call behind
the gate (its old "no user code runs" parenthetical was corrected at DEC-19). One drawing reached
author code by the six routes A1-D19 pins — a channel's methods, a checkpointer's
``get_next_version()``, a node's cache ``key_func``, a write entry's ``mapper`` (through a literal
``Runnable.invoke``), a ``__root__`` channel's ``ValueType()`` called as a constructor, and
``RemoteGraph``'s ``get_graph()``, an HTTP request §1 rule 1 forbids outright — and by the nine
A1-D44 adds (DEC-44 §3.5): the object's own ``config``, each node's ``metadata`` and bound object,
the labels, channels, values and payloads of the static and registered writes, a mounted child's
own getters, a reducer channel's value type constructed, its operator called, and a managed
value's ``get`` called; and through a node's own members — its cache and retry policies, tags,
trace policy and timeout, the identifier read through its bound function behind a cache policy —
and a ``Send``'s timeout (PD-089 §1, PD-092).
:func:`_drawing_hazard` is the single gate in front of both call sites;
``tests/extraction/test_compiled.py`` arms one fixture per A1-D19 route and
``tests/extraction/test_gate_tests.py`` one per position DEC-44 §3.2 tests, at the root and one
``xray`` level down, so the gate is checked rather than reviewed.

What the gate lets through is a graph object whose type is ``Pregel`` or ``CompiledStateGraph``
itself, holding its members in LangGraph's shapes (DEC-44 §3.1) — at the object *and* at every
level ``xray`` would recurse into — and, inside each such level, only what DEC-44 §3.2's tests
admit: channels, savers, writers, bound objects and value types of classes LangGraph defines, a
node, a write entry, the tasks channel, a managed value, a cache policy and its key function, a
retry policy, and on a line that has them a trace and timeout policy by identity, write mappers
whose own ``__module__`` slot names LangGraph, exact containers, plain data, written channels the
level holds whose type takes its hash and comparison from ``str``, and no reducer channel the
drawing writes. Those tests narrow what a drawing may reach; they do not make the drawn path free
of the author's code. They trust the module name a class body or a function writes where they do
not test identity; a ``StateGraph`` holding an author reducer on a state key keeps its drawing on
the shape the ruling measured (one shape per environment, not reached) and on LangGraph's
source, by which its writers return no update for the drawing's empty input — not on a
verification; and what the drawing reads of what the gate admits is listed as far as it has been
measured — the reads measured so far, not a census (``tests/never_invokes_audit.md`` keeps the
list): the ``config`` a ``Pregel`` carries (plain data, since DEC-44); from langgraph 1.2.19, a
``tools_by_name`` member of each node's bound object (measured on 1.2.22: a property's body runs —
LangGraph's own on a ``ToolNode``, an author's on an object whose class names a ``langgraph``
module — and a mapping it returns is tested for truth and iterated).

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

**A direct mount is its node's subgraph where it can be expanded, and any other parent a read
finds is one node, disclosed** (ratified — DEC-19, 2026-08-03; its Ruling 1 amended by DEC-36,
2026-10-28, and DEC-39, 2026-11-03). A node bound to a compiled graph whose builder can be read
carries that graph as its ``subgraph``, read by the §3 rules (:mod:`gebra.extraction.children`);
no boundary edge is derived or invented — one would land inside ``graph_version``. A compiled
subgraph that is not expanded is its parent node only: child nodes, child edges and the child's
own ``entry``/``finish``/Σ are not emitted, and the reader is told: each such parent a subgraph
read finds gets a ``subgraph-read-as-one-node`` disclosure on the envelope's ``disclosures``
member (:mod:`gebra.extraction.disclosures`), stating that its interior was not read. A
disclosure is not a §8 warning: it leaves the §8 strict-mode bar in reach, moves no exit code and is promoted by no strict flag — and so a strict run does not fail
because a subgraph's interior was not checked, which is the fact the disclosure exists to state.
The disclosed set is what is left unexpanded of the union of the reads (DEC-36 §3.6), made at
each level of the document: the builder's direct-mount read — a node whose bound object is a
``PregelProtocol`` instance, read in :mod:`gebra.extraction.builder` on both paths that have a
builder, expanded where it is a ``langgraph.pregel.Pregel`` holding a ``StateGraph`` builder and
``no-builder`` otherwise (DEC-39 §3.4) — and §4.1's discovered parents, which the substrate
computed at compile time through sequences, lambda ``deps`` and closure nonlocals and which stay
recorded in :attr:`~gebra.extraction.envelope.CompiledSurfaces.subgraphs`, a parent only the
discovery found being ``reached-from-body`` (``compiled-only`` on the path with no builder). An
expanded child is a compiled object, so its level has a discovery of its own, on the builder path
and on this one, recorded in that level's provenance record (DEC-48 §3.6); a top level handed in
as a builder has none. ``get_subgraphs()`` therefore serves disclosure, never expansion. The
discovery is ``get_subgraphs()`` where INTROSPECTION-SPEC §1 rule 3's order admits the level and
each child that getter would reach, and the order's own read of each node's ``subgraphs`` — named
``node-subgraphs`` — where the order withholds the getter at a level it can read (DEC-44 §3.1);
at any other level neither runs. **The set is a lower bound, never a census, and this module
never states that discovery is complete**: ``get_subgraphs()`` skips a subgraph compiled with
``checkpointer=False``, which the direct-mount read still sees and expands when it is a node's
own bound object, while one compiled with ``checkpointer=False`` and reached only from inside a
node body is invisible to both — and on the compiled-only path, with no builder to read, every
``checkpointer=False`` child is. Nothing can disclose what no read can see; for that remainder
the specification text is the warning, and each disclosure repeats it.

**An asked-for cross-check compares each expanded level the one drawing shows** (§4.3 rule
2's MAY, DEC-39 §3.4): ``get_graph(xray=True)`` splices in, under ``:``-prefixed ids, a level its
getters reach whose own drawing has more than one node and a single first and last node, and an
expanded child's spliced interior is compared with that child's own level
(:func:`_level_cross_checks`), a difference warned as ``builder-compiled-divergence`` naming the
level (DEC-48 §3.3); an unexpanded mount's spliced interior is folded onto its carrier as before,
and a level the drawing does not show, or that carries a ``dynamic`` edge, is declined. No other
drawing is taken, so every level compared was keyed and tested by the one gate, at its own level
and every level below it.

**The §3 non-mirrored node-spec members are not read at all.** §3 marks ``metadata``,
``cache_policy``, ``defer``, ``timeout`` and the error-handler members "read but **not
mirrored** in ir 1.0 (no ledger slot); recorded as candidate 1.x extensions in the D-08 handoff
notes" — a docs disposition, and the handoff note is EX-15's. §4.1 separately puts two
*compiled-level* facts in provenance — ``node_error_handler_map`` and folded-defaults resolution
— and those two are carried here. Not reading what is not mirrored is the same observable
behaviour with one fewer attribute touched.
"""

from __future__ import annotations

import collections.abc
import importlib
import types
import typing
import unicodedata
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Final, cast

import langgraph.channels.binop as _binop
import langgraph.types as _langgraph_types
from langgraph._internal._cache import default_cache_key
from langgraph._internal._constants import TASKS
from langgraph._internal._runnable import RunnableCallable
from langgraph.channels.base import BaseChannel
from langgraph.channels.binop import BinaryOperatorAggregate
from langgraph.channels.topic import Topic
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START
from langgraph.graph.state import CompiledStateGraph
from langgraph.managed.is_last_step import IsLastStepManager, RemainingStepsManager
from langgraph.pregel import Pregel
from langgraph.pregel._read import PregelNode
from langgraph.pregel._write import PASSTHROUGH, ChannelWriteEntry, ChannelWriteTupleEntry
from langgraph.types import CachePolicy, RetryPolicy, Send

from gebra.annotations.inference import SourceCache
from gebra.annotations.runtime import describe_declared
from gebra.annotations.sidecar import SidecarReading
from gebra.extraction.base import ObjectFamily, stamped, type_identity
from gebra.extraction.builder import END_LABEL, read_builder
from gebra.extraction.contracts import resolve_node, settle_projection
from gebra.extraction.disclosures import (
    DIRECT_MOUNT_READ,
    GET_SUBGRAPHS_READ,
    NODE_SUBGRAPHS_READ,
    LevelReads,
    UnexpandedMount,
    UnexpandedReason,
    getter_unreadable,
    getter_withheld,
    in_disclosure_order,
    node_id_order,
    split_subgraph_disclosures,
    unexpanded_mount_disclosures,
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
from gebra.extraction.warnings import ExtractionWarning, ExtractionWarningCode, at_level
from gebra.ir.identity import (
    RESERVED_SEGMENTS,
    NodeIdError,
    escape_segment,
    join_node_id,
    split_node_id,
)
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
    Subgraph,
    WorkflowIR,
)
from gebra.naming import class_identity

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

#: The construct a ``checkpointer`` outside the substrate's domain is warned as — at the top level
#: (DEC-44 §3.3) and at an expanded child's level (DEC-48 §3.1), one construct in both records.
CHECKPOINTER_OUTSIDE_DOMAIN: Final = "checkpointer-outside-domain"

#: The substrate's domain for a graph's ``checkpointer``, as the records and the gate name it.
_CHECKPOINTER_DOMAIN: Final = "None, True, False or a BaseCheckpointSaver"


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
        one ``subgraph-read-as-one-node`` disclosure per node left as one node — of the union
        of the builder's direct-mount read and §4.1's discovery when a builder is reachable, of
        the discovery's parents alone when it is not (DEC-36 §3.6); the discovery is
        ``get_subgraphs()``, or the order's own read where §1 rule 3's order withholds the getter
        (DEC-44 §3.1) — one ``recursion-limit-bound-without-justification`` record per level
        that binds a limit no surface declares (DEC-36; DEC-48 §3.2), and one
        ``barrier-read-per-edge`` record per node carrying ``barriers`` (DEC-40 §3.3).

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
        check, drawn, divergences = _cross_check(dispatch.workflow, ir)
        checks = _level_cross_checks(ir.nodes, drawn, check)
    else:
        check, divergences = _not_requested(), ()
        checks = {carrier: (_not_requested(), ()) for carrier in extraction.levels}
    discovery = _discover_subgraphs(dispatch.workflow)
    # The mounts left unexpanded (DEC-39 §3.4), over DEC-36 §3.6's union with DEC-44 §3.1's read
    # beside the getter, at every level: one record per node, naming the reads made at its own
    # level that saw it. A direct mount the builder reading left unexpanded carries its reason, a
    # parent only a level's discovery saw is `reached-from-body`, and a node whose child this
    # document carries is disclosed by neither. Any record of another code passes through — an
    # expanded child's binding record is one. A getter that was withheld or could not be read is
    # not recorded as a read that ran. The binding records are graph-scoped and so come first in the
    # §8 order, this level's own ahead of its children's.
    top = LevelReads(
        performed=(DIRECT_MOUNT_READ, *discovery.reads),
        discovered=frozenset(discovery.parents),
        discovered_by=discovery.read,
        unseen=discovery.unseen,
    )
    carried = {node.id for node in ir.nodes if node.subgraph is not None}
    found_in_bodies = _found_in_bodies(discovery.parents, carried, extraction.unexpanded, None)
    _, others = split_subgraph_disclosures(inner.disclosures)
    disclosures = in_disclosure_order(
        (
            *others,
            *runtime.binding.disclosures,
            *unexpanded_mount_disclosures(
                (*extraction.unexpanded, *found_in_bodies),
                top=top,
                children=extraction.levels,
            ),
        )
    )
    child_levels = inner.extracted_from.child_levels
    if child_levels is not None:
        child_levels = {
            carrier: surfaces.model_copy(update={"cross_check": checks[carrier][0]})
            for carrier, surfaces in child_levels.items()
        }
    return ExtractionEnvelope(
        ir=ir,
        extracted_from=ExtractedFrom(
            source=type_identity(dispatch.workflow),
            family=ObjectFamily.COMPILED,
            sidecar=inner.extracted_from.sidecar,
            managed_state_keys=inner.extracted_from.managed_state_keys,
            child_levels=child_levels,
            compiled=CompiledSurfaces(
                subgraphs=discovery.parents,
                folded_defaults=_folded_defaults(dispatch.builder),
                error_handlers=_error_handlers(dispatch.workflow),
                cross_check=check,
                recursion_limit_binding=runtime.binding.record,
            ),
        ),
        warnings=(
            *inner.warnings,
            *runtime.warnings,
            *divergences,
            *(
                record
                for carrier in sorted(checks, key=node_id_order)
                for record in checks[carrier][1]
            ),
        ),
        disclosures=disclosures,
    )


def _found_in_bodies(
    parents: Iterable[str],
    carried: Collection[str],
    unexpanded: Iterable[UnexpandedMount],
    level: str | None,
) -> tuple[UnexpandedMount, ...]:
    """The mounts of one level only its discovery found: ``reached-from-body`` (DEC-39 §3.4).

    ``carried`` is the ids of that level's nodes that carry their subgraph, and ``level`` its
    carrier's id (``None`` at the top). A parent the discovery reports whose node carries no
    subgraph and is no direct mount left unexpanded at that level: the direct-mount read tests
    every node's bound object, so a node it did not find is bound to no ``PregelProtocol``
    instance, and its subgraph is reached from inside the node — a body, a sequence step, a
    lambda's ``deps``.
    """
    direct = {mount.node for mount in unexpanded if mount.within == level}
    return tuple(
        UnexpandedMount(parent, UnexpandedReason.REACHED_FROM_BODY, level)
        for parent in parents
        if parent not in carried and parent not in direct
    )


def _with_runtime(ir: WorkflowIR, runtime: Runtime | None) -> WorkflowIR:
    """The §3 IR with the §4.1 ``runtime`` block attached — a new document, validated.

    Rebuilt rather than mutated: the IR models are frozen (A6 PC-1), and rebuilt through the
    constructor rather than through ``model_copy`` so the result is validated exactly as an
    extraction's own output is. Nothing else moves, which is rule 3 made structural. ``None`` —
    a block none of whose members has a value — is no ``runtime`` member (DEC-48 §3.5).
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
    """The compiled-level ``runtime`` block, its warnings, and the binding's provenance.

    ``runtime`` is ``None`` where none of the block's three members has a value: no ``runtime``
    member is written that holds no member (DEC-48 §3.5).
    """

    runtime: Runtime | None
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

    ``checkpointer`` is emitted **either way** for a value in the substrate's domain — §4.1: "a
    known fact either way at compiled level, so both values are emitted explicitly; at builder
    level the slot is absent (unknown, never guessed)". That asymmetry is the whole point of the
    slot. A value outside the domain is no member and one ``unsupported-construct``
    (:func:`_checkpointer`), and a block in which none of the three members has a value — no
    declaration, no gate, and a ``checkpointer`` that is outside the domain or that the read
    finds no value for — is no ``runtime`` member at all, as at every level (DEC-48 §3.5).

    The reads are made in this order, each once: the two interrupt lists, the binding, the
    ``checkpointer``.
    """
    interrupts, warnings = _read_interrupts(compiled, node_ids)
    binding = read_binding(compiled, declared)
    checkpointer = _checkpointer(compiled)
    limit = None if declared is None else declared.limit
    return _RuntimeReading(
        runtime=(
            None
            if limit is None and interrupts is None and checkpointer.member is None
            else Runtime(
                recursion_limit=limit, interrupts=interrupts, checkpointer=checkpointer.member
            )
        ),
        warnings=(*warnings, *binding.warnings, *checkpointer.warnings),
        binding=binding,
    )


@dataclass(frozen=True)
class _CheckpointerReading:
    """The top level's ``runtime.checkpointer`` and its record (§4.1; DEC-44 §3.3).

    Attributes:
        member: ``runtime.checkpointer``, or ``None`` for no member — the read found no value, or
            found one outside the substrate's domain.
        warnings: The one ``unsupported-construct`` of a value outside the domain.
    """

    member: Checkpointer | None = None
    warnings: tuple[ExtractionWarning, ...] = ()


def _checkpointer(compiled: object) -> _CheckpointerReading:
    """``runtime.checkpointer`` — the §4.1 fact, or absence where none can be stated.

    Two values mean "no checkpointer" on the substrate and they are different declarations:
    ``None`` (none was given) and ``False`` (a subgraph explicitly declining to inherit its
    parent's). ir 1.0 carries one boolean, so both map to ``present: false`` — the slot asks
    whether one is attached, and under neither value is one. ``True`` and a
    ``BaseCheckpointSaver`` map to ``present: true``.

    An object that exposes **no** ``checkpointer`` attribute at all is the third case and is
    not the same as either. §4.1 makes presence a known fact "at compiled level"; a surface
    that cannot be read is not that level knowing, so the slot is left absent — §7.1's "absent
    (never guessed)", which is what the builder level already says. A subclass whose own code
    answers the read that way reaches this, and §2 defines the family by the Pregel *protocol*,
    so a third-party implementation can. No record accompanies it (DEC-48 §3.9 leaves that
    unruled; none is written, as before).

    A value outside the domain ``None | bool | BaseCheckpointSaver`` — ``1`` and ``0``, which
    ``compile()`` admits, among them — is a known field with an unmappable value: no member and
    one ``unsupported-construct``, never guessed (INTROSPECTION-SPEC §4.1, §8; DEC-44 §3.3).

    The member is read once, through the object's attribute access as §4.1's read always was (a
    subclass's property or ``__getattr__`` answers it — INTROSPECTION-SPEC §1's residual), and the
    value is then told apart by identity alone (:func:`_in_the_domain`): nothing of the value
    runs.
    """
    missing = object()
    checkpointer = getattr(compiled, "checkpointer", missing)
    if checkpointer is missing:
        return _CheckpointerReading()
    if checkpointer is None or checkpointer is False:
        return _CheckpointerReading(Checkpointer(present=False))
    if _in_the_domain(checkpointer):
        return _CheckpointerReading(Checkpointer(present=True))
    return _CheckpointerReading(warnings=(_outside_the_domain(checkpointer),))


def _in_the_domain(value: object) -> bool:
    """Whether a ``checkpointer`` value lies in ``None | bool | BaseCheckpointSaver``.

    By identity alone (DEC-44 §3.3): the three literals with ``is``, a saver by
    ``BaseCheckpointSaver`` found by identity among its type's MRO, read through ``type``'s own
    descriptor (:func:`_on_mro`) — never ``==``, ``in``, a truth test or ``isinstance``, which
    the value's own ``__eq__``, ``__bool__`` or ``__class__`` would answer, nor ``issubclass``,
    which can reach a metaclass's ``__subclasscheck__`` (``BaseCheckpointSaver``'s metaclass is
    ``type`` on the tested lines, where it reaches none).
    """
    if value is None or value is False or value is True:
        return True
    return _on_mro(type(value), BaseCheckpointSaver)


def _named_checkpointer(value: object) -> tuple[Any, str]:
    """A ``checkpointer`` value outside the domain as data and as text for a message.

    The data is what :func:`~gebra.annotations.runtime.describe_declared` gives — it runs
    nothing the value brings and gives what a report can carry (DEC-49 §3.1): an exact ``int``
    or ``str`` itself, anything else its description. The text renders that data, an exact
    ``int`` or ``str`` by the built-in ``repr`` (a ``str`` quoted), a description as it reads.
    """
    named = describe_declared(value)
    return named, (repr(named) if named is value else str(named))


def _outside_the_domain(value: object) -> ExtractionWarning:
    """The record of a top-level ``checkpointer`` outside the substrate's domain (DEC-44 §3.3).

    The record DEC-48 §3.1 reuses at a child's level, under the same construct, with the value
    named the same way (DEC-49 §3.3): by
    :func:`~gebra.annotations.runtime.describe_declared` — an exact ``int`` within ±(2⁵³−1) or an
    exact ``str`` UTF-8 can encode as itself, anything else by a description. At the top level no
    member states no fact — there is no enclosing
    level to inherit from — so the IR is partial there.
    """
    named, rendered = _named_checkpointer(value)
    why = (
        f"the compiled graph's checkpointer is {rendered}, which is outside the "
        f"substrate's domain ({_CHECKPOINTER_DOMAIN}), so the document's `runtime` carries no "
        "`checkpointer` member: the value maps to neither `present: true` nor `present: false`, "
        "and neither is guessed, so whether a checkpointer is attached is not stated"
    )
    return ExtractionWarning(
        code=ExtractionWarningCode.UNSUPPORTED_CONSTRUCT,
        message=f"{CHECKPOINTER_OUTSIDE_DOMAIN}: {why}",
        detail={
            "construct": CHECKPOINTER_OUTSIDE_DOMAIN,
            "location": {"attribute": "checkpointer"},
            "why": why,
            "ir_partial": True,
            "value": named,
        },
    )


def _read_interrupts(
    compiled: object, node_ids: Sequence[str], prefix: tuple[str, ...] = ()
) -> tuple[Interrupts | None, tuple[ExtractionWarning, ...]]:
    """``interrupt_before_nodes``/``interrupt_after_nodes`` → ``runtime.interrupts`` (§4.1).

    ``node_ids`` are the nodes of the object's own level, which is all the ``All`` sentinel
    names, and ``prefix`` the segments its ids begin with: empty for the object handed to
    ``extract()``, the carrier's for an expanded child (:mod:`gebra.extraction.children`).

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
    before = _gate_ids(compiled, "interrupt_before_nodes", node_ids, warnings, prefix)
    after = _gate_ids(compiled, "interrupt_after_nodes", node_ids, warnings, prefix)
    if not before and not after:
        return None, tuple(warnings)
    return Interrupts(before=before or None, after=after or None), tuple(warnings)


def _gate_ids(
    compiled: object,
    attribute: str,
    node_ids: Sequence[str],
    warnings: list[ExtractionWarning],
    prefix: tuple[str, ...],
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
        node_id = _safe_node_id(name, prefix)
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


def _discover_subgraphs(compiled: object, level: str | None = None) -> _Discovery:
    """§4.1's discovery: the node ids that carry a discovered subgraph, keyed first (DEC-44 §3.1).

    ``level`` is the id of the node that mounts ``compiled`` where it is an expanded child, whose
    level has a discovery of its own on both paths (DEC-48 §3.6) and whose ids are written under
    that node's path; ``None`` for the object handed to ``extract()``.

    The parents, not the children: a subgraph only this discovery finds is carried as its
    parent node (DEC-19 Ruling 1), and a direct mount's children are the builder reading's. The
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
        return _Discovery(unseen=getter_withheld(level))
    children = _first_children(keyed.nodes)
    if isinstance(children, str):
        return _Discovery(unseen=getter_withheld(level))
    prefix = () if level is None else split_node_id(level)
    if keyed.reason is None and _children_admitted(compiled, children):
        parents = _getter_parents(compiled, prefix)
        if parents is None:
            return _Discovery(unseen=getter_unreadable(level))
        return _Discovery(parents=parents, read=GET_SUBGRAPHS_READ)
    found: set[str] = set()
    for name, child in children:
        # A parent when its `subgraphs` is non-empty, whatever the first entry is: the read does
        # not test a child for truth, as the getter does, so it counts one the getter omits.
        if child is not _NO_CHILD:
            node_id = _safe_node_id(name, prefix)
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


def _getter_parents(compiled: object, prefix: tuple[str, ...] = ()) -> tuple[str, ...] | None:
    """``get_subgraphs()`` on an object the order admitted → the parents' node ids, or ``None``.

    ``prefix`` is the carrier's segments where the object is an expanded child.
    """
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
        node_id = _safe_node_id(name, prefix)
        if node_id is not None:
            parents.add(node_id)
    return tuple(sorted(parents, key=node_id_order))


def _folded_defaults(builder: object, prefix: tuple[str, ...] = ()) -> tuple[FoldedDefault, ...]:
    """Which node-spec members ``compile()` filled from ``set_node_defaults`` (§4.1).

    ``prefix`` is the segments each id begins with: empty for the builder of the object handed to
    ``extract()``, the carrier's for an expanded child's (:mod:`gebra.extraction.children`).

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
            node_id = _safe_node_id(name, prefix)
            if node_id is None:  # pragma: no cover - §3 already refused the name at the boundary
                continue
            if getattr(nodes[name], member, None) is default:
                folded.append(FoldedDefault(node=node_id, member=member))
    return tuple(sorted(folded, key=lambda entry: (entry.node, entry.member)))


def _error_handlers(compiled: object, prefix: tuple[str, ...] = ()) -> dict[str, str]:
    """``node_error_handler_map`` → node id → handler node id (§4.1, provenance only).

    ``prefix`` is what it is in :func:`_folded_defaults`: the carrier's segments at an expanded
    child.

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
        node_id, handler_id = _safe_node_id(node, prefix), _safe_node_id(handler, prefix)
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
    """Nodes the builder reading recorded as ``kind: dynamic`` sources (ir 1.1 — DEC-28, DEC-45).

    Not a fifth thing to compare — the reason the comparison is **declined** on such a document
    (:func:`_cross_check`). §1 rule 3 grades the drawing "heuristic for dynamic branches" (§4.2's own words: "invents implicit conditional edges", "demoted to a cross-check"); what
    is measured rather than inferred is how far that reaches at each source. At the pinned
    substrate a graph with a router that has no ``path_map`` draws ``__start__ → router`` and
    ``router → __end__`` and **nothing else at all**, dropping every declared edge downstream; an
    empty ``path_map`` draws no edge out of the router; and a node whose routing declaration is
    not read draws the targets the substrate registered for rendering (DEC-45 §3.5). In none of
    the three does the document carry targets at the source to compare the drawn ones with.
    """

    def reading(self, compared: frozenset[str] | None = None) -> dict[str, Any]:
        """This reading as reportable warning detail, deterministically ordered — over the
        ``compared`` members where a comparison covers fewer than the four."""
        members = {
            "nodes": tuple(sorted(self.nodes)),
            "edges": tuple(sorted(self.edges)),
            "entry": tuple(sorted(self.entry)),
            "finish": tuple(sorted(self.finish)),
        }
        return {
            name: held for name, held in members.items() if compared is None or name in compared
        }


def _not_requested() -> CrossCheck:
    """The record of a cross-check the caller did not ask for (DEC-47 §3.3).

    ``requested`` false, ``performed`` false, no ``declined`` — nothing was declined — and
    ``xray`` the level an asked-for cross-check passes. Made without reading the compiled object.
    """
    return CrossCheck(requested=False, performed=False, xray=CROSS_CHECK_XRAY)


def _cross_check(
    compiled: object, ir: WorkflowIR
) -> tuple[CrossCheck, object | None, tuple[ExtractionWarning, ...]]:
    """§4.3 rule 2, with §1 rule 1 given right of way when the two collide.

    Returns the record of whether the comparison happened, the drawing it was made against —
    ``None`` where none was taken — and, when the readings disagreed, the one
    ``builder-compiled-divergence`` warning §4.3 rule 3 requires. The IR is never touched: rule 3
    is "any topology divergence leaves the builder-derived IR unchanged". The drawing is handed
    on so each expanded child level can be compared with the part of it that shows that level's
    interior (:func:`_level_cross_checks`); no other drawing is taken.
    """
    declined = _drawing_hazard(compiled, xray=CROSS_CHECK_XRAY)
    if declined is not None:
        return CrossCheck(performed=False, xray=CROSS_CHECK_XRAY, declined=declined), None, ()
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
            None,
            (),
        )
    check, divergences = _compare(_builder_topology(ir), _drawn_topology(drawn), level=None)
    return check, drawn, divergences


#: The members a comparison covers where the drawing shows them all — at the top level always.
_COMPARED: Final = frozenset({"nodes", "edges", "entry", "finish"})


def _compare(
    builder_side: _Topology,
    compiled_side: _Topology,
    *,
    level: str | None,
    compared: frozenset[str] = _COMPARED,
) -> tuple[CrossCheck, tuple[ExtractionWarning, ...]]:
    """One level's comparison: the builder reading of it against the drawing's reading of it.

    ``level`` is the id of the node that mounts the level, or ``None`` for the top level; a
    divergence found at a child level names it (DEC-48 §3.3). ``compared`` is what the drawing
    shows of the level: at a child level, its ``entry`` only where the drawing keeps that level's
    own ``__start__``, and its ``finish`` only where it keeps its ``__end__``
    (:func:`_drawn_level_topology`).
    """
    where = "the document" if level is None else f"the level of carrier `{level}`"
    if builder_side.dynamic_sources:
        # §4.3 rule 2 is a SHOULD, and `CrossCheck.declined` exists so that "no divergence
        # warning" never silently means "no comparison ran". Declining rather than comparing is
        # the honest outcome here for a measured reason, not a stylistic one: a `dynamic` edge
        # declares no target, so the document has nothing at its source for the drawn edges to
        # be compared with. What the drawing does there depends on the source (measured): at a
        # router with no `path_map` it stops, and every declared edge beyond it is missing from
        # the drawn set; at an empty `path_map` it draws no edge out of the router; at a node's
        # unread routing declaration it draws the targets the substrate registered for rendering
        # (DEC-45 §3.5, §5 rows 5 and 12). Comparing would report that difference as a topology
        # disagreement on every such workflow. The reason below is decided from the document
        # alone — no declaration is read again to choose it — and is true of every source.
        return (
            CrossCheck(
                performed=False,
                xray=CROSS_CHECK_XRAY,
                declined=(
                    f"{where} carries a `kind: dynamic` edge from "
                    f"({', '.join(sorted(builder_side.dynamic_sources))}), which declares no "
                    f"target for its source, so {where} has no targets on that edge for the "
                    "drawn edges to be compared with; §4.2 grades the drawing heuristic for "
                    "dynamic branches, and a comparison would report the drawing's reading of "
                    "that source as a divergence"
                ),
            ),
            (),
        )
    record = CrossCheck(performed=True, xray=CROSS_CHECK_XRAY)
    deltas = _deltas(builder_side, compiled_side, compared)
    if not deltas:
        return record, ()
    # A child level's comparison may cover fewer members than the four (a sentinel the drawing
    # trimmed): its two readings are written over those, and the record names them.
    over = None if compared == _COMPARED else compared
    divergence = ExtractionWarning(
        code=ExtractionWarningCode.BUILDER_COMPILED_DIVERGENCE,
        message=(
            "the compiled-level drawing disagrees with the builder-derived topology "
            f"({', '.join(sorted(deltas))}); the builder reading is authoritative and the "
            "IR is unchanged"
        ),
        detail={
            "builder": builder_side.reading(over),
            "compiled": compiled_side.reading(over),
            "delta": deltas,
            **({} if over is None else {"compared": tuple(sorted(over))}),
            "xray": CROSS_CHECK_XRAY,
            "authority": (
                "DEC-06 / INTROSPECTION-SPEC §4.3 rule 3: builder wins for topology "
                "intent, so the divergence is recorded and the IR keeps the builder "
                "reading; the compiled drawing is a bounded symbolic execution and is "
                "heuristic for dynamic branches (§1 rule 3)"
            ),
        },
    )
    return record, (at_level(divergence, level),)


def _level_cross_checks(
    nodes: Sequence[Node], drawn: object | None, check: CrossCheck
) -> dict[str, tuple[CrossCheck, tuple[ExtractionWarning, ...]]]:
    """The asked-for cross-check at each expanded child level, by its carrier's id (§4.3 rule 2).

    The one drawing the cross-check takes is ``get_graph(xray=True)`` of the object handed in,
    and with ``xray`` LangGraph draws each level its own ``get_subgraphs()`` reaches through that
    level's own ``get_graph()`` and splices its interior in under ``:``-prefixed ids (§4.2). §4.3
    rule 2's MAY is taken over those ids: an expanded child's drawn interior is compared with that
    child's own level (DEC-39 §3.4), and no other drawing is taken — the request licenses the
    cross-check's drawing alone. So every level a comparison reads was keyed and tested by the gate
    of that one drawing, at that level and at every level below it, before the drawing was taken
    (:func:`_drawing_hazard` walks every depth ``xray`` reaches).

    Each level gets one record (DEC-48 §3.2's level record holds it): compared, or declined with
    why — the drawing was not taken; it does not show the level's interior, which LangGraph splices
    in only for a level its getter yields (never a mount compiled with ``checkpointer=False``)
    and whose drawing has more than one node and one first and one last node; or the level carries
    a ``dynamic`` edge, declined as the top level is. A level compared and found to disagree gets
    one ``builder-compiled-divergence``, naming the level (DEC-48 §3.3) — one record per level, as
    the top level has one per extraction.
    """
    checks: dict[str, tuple[CrossCheck, tuple[ExtractionWarning, ...]]] = {}
    for carrier, level in _child_levels(nodes):
        if drawn is None:
            declined = (
                f"the drawing this level would be compared with was not taken: {check.declined}"
            )
            checks[carrier] = (
                CrossCheck(performed=False, xray=CROSS_CHECK_XRAY, declined=declined),
                (),
            )
            continue
        builder_side = _builder_topology(level)
        compiled_side = _drawn_level_topology(drawn, split_node_id(carrier))
        if builder_side.dynamic_sources:
            # Decided from the document alone, as at the top level — whatever the drawing shows.
            checks[carrier] = _compare(builder_side, _Topology(), level=carrier)
            continue
        if compiled_side is None:
            declined = (
                "the drawing does not show this level's interior — LangGraph splices a level in "
                "only where the getter of the level above yields it and its own drawing has more "
                "than one node and a single first and last node — so there was nothing drawn to "
                "compare it with"
            )
            checks[carrier] = (
                CrossCheck(performed=False, xray=CROSS_CHECK_XRAY, declined=declined),
                (),
            )
            continue
        drawn_side, compared = compiled_side
        checks[carrier] = _compare(builder_side, drawn_side, level=carrier, compared=compared)
    return checks


def _child_levels(nodes: Sequence[Node]) -> Iterator[tuple[str, Subgraph]]:
    """Every expanded child level beneath ``nodes``, with its carrier's id, depth first."""
    for node in nodes:
        if node.subgraph is not None:
            yield node.id, node.subgraph
            yield from _child_levels(node.subgraph.nodes)


def _drawing_hazard(compiled: object, *, xray: bool) -> str | None:
    """Why ``get_graph()`` must not be called on this object, or ``None`` when it may.

    **The single never-invokes gate for both call sites**, and the reason it exists is that
    §1 rule 3's parenthetical — ``get_graph()`` "stays within never-invokes (no user code
    runs)" — is not true of langgraph 1.2.10. Read against ``pregel/_draw.py`` and
    ``pregel/_algo.py``, one call reaches user bodies by the five A1-D19 routes below, tested by
    :func:`_level_hazard` and the functions after it, and by the A1-D44 routes and a node's own
    members, which DEC-44 §3.2 tests there too (the module docstring lists them):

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

    **The routing labels** (EX-28; DEC-38 §3.10; DEC-44 §3.2): the drawing hashes, compares and
    sorts every routing label a writer declares for it, and a dict-valued ``destinations=`` hands
    it the author's own label objects. A drawing whose declared labels are not ``str`` instances
    whose type takes its hash and comparison from ``str`` itself is declined, and route 4 is
    applied to the writes a writer registers for the drawing as well as to the ones it invokes —
    each entry read only once its class is known to be one of LangGraph's by identity
    (:func:`_writer_hazard`, :func:`_entry_hazard`).

    A surface the tests cannot read is a hazard, not an absence of one; what the tests cannot see
    — a module name a class body or a function writes, a read at a position neither addendum
    names — is DEC-44 §3.5's residual, not something this gate rules out.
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
    """What a drawing of one admitted level would run, named, or ``None`` (DEC-44 §3.2).

    ``graph`` has passed the key (:func:`_key_level`): its type is ``Pregel`` or
    ``CompiledStateGraph`` by identity and its instance dictionary an exact ``dict`` in the shapes
    §3.1 (ii) names. Admission by class does not end the gate's work, because a stock level holds
    the author's objects and the drawing reads them: every member tested here is read from that
    instance dictionary, and each object it holds is tested by its type — by identity, or by the
    module its class's own namespace names — before anything of it is read (INTROSPECTION-SPEC §1
    rule 3, the paragraph on what an admitted object's drawing is further tested on). The
    order as built: route 5 (a ``__root__`` channel); the ``channels`` members — route 1, then
    route 15, the tasks channel and route 13; route 2 (the checkpointer); route 14's input
    channel; then each node, in its own order (:func:`_node_hazard`). The first reason found is
    returned; which comes first decides only the reason's wording.
    """
    members = _level_members(graph)
    channels = cast("dict[str, object]", members.get("channels"))
    nodes = cast("dict[str, PregelNode]", members.get("nodes"))
    names = _LevelNames(
        channels=tuple(name for name, _ in dict.items(channels)),
        nodes=tuple(name for name, _ in dict.items(nodes)),
        reducers=tuple(name for name, spec in dict.items(channels) if _is_reducer(spec)),
    )
    if _held(_ROOT_CHANNEL, names.channels):
        return (
            f"declares a {_ROOT_CHANNEL!r} channel, whose `ValueType` the drawing reads **and "
            "calls as a constructor** — the pydantic-validator hazard INTROSPECTION-SPEC §1 "
            "rule 4 names first"
        )
    hazard = _channels_hazard(channels)
    if hazard is not None:
        return hazard
    hazard = _checkpointer_hazard(members.get("checkpointer"))
    if hazard is not None:
        return hazard
    input_channels = members.get("input_channels")
    if type(input_channels) is str and _held(input_channels, names.reducers):
        return (
            f"reads its input into the reducer channel {input_channels!r}, which the drawing "
            f"writes {{}} to — {_WRITTEN_REDUCER}"
        )
    for name, node in dict.items(nodes):
        hazard = _node_hazard(name, node, names)
        if hazard is not None:
            return hazard
    return None


@dataclass(frozen=True)
class _LevelNames:
    """The names one admitted level holds, each an exact ``str`` the key has read.

    Attributes:
        channels: The level's channel names — the names a written channel must be one of.
        nodes: The level's node names — the names a ``Send`` target must be one of.
        reducers: The names of its reducer channels (a ``BinaryOperatorAggregate``, or a
            ``DeltaChannel`` on a line that has that class, each by identity) — route 14.
    """

    channels: tuple[str, ...]
    nodes: tuple[str, ...]
    reducers: tuple[str, ...]


#: What a reducer channel the drawing writes runs, as route 14's reasons end.
_WRITTEN_REDUCER: Final = (
    "a reducer channel the drawing writes, whose `update` calls its operator, the author's "
    "function where the author passed one, called by a drawing gebra asks for (route 14; "
    "DEC-44 §3.2)"
)


def _level_members(graph: object) -> dict[str, object]:
    """An admitted level's instance dictionary, its exact-``str``-keyed entries copied out.

    The key has already read this dictionary through the owner-checked descriptor and shown it
    an exact ``dict`` keyed by exact ``str``s, so the copy is made by ``dict.items`` and every
    later lookup is one on gebra's own ``dict`` of exact ``str`` keys.
    """
    descriptor = _PREGEL_DICTIONARY if type(graph) is Pregel else _COMPILED_DICTIONARY
    held = _exact_dictionary(graph, descriptor)
    if held is None:  # pragma: no cover - the key admitted the level on this very read
        return {}
    return {key: value for key, value in dict.items(held) if type(key) is str}


def _channels_hazard(channels: dict[str, object]) -> str | None:
    """Routes 1, 13 and 15 and the tasks channel, over one level's ``channels``.

    Each member is tested by its type, read by the built-in ``type`` and walked through
    ``type``'s own descriptors — never through the member's own attribute access. A member whose
    type has ``BaseChannel`` on its unbound MRO is a channel: its class must be one LangGraph
    defines, read from its class's own namespace (route 1); the ``__pregel_tasks`` channel, to
    which the drawing writes every ``Send``, LangGraph's ``Topic`` by identity; and a reducer
    channel's value type one the drawing may construct (route 13). Any other member is handed to
    task preparation as a managed value, whose ``get`` the drawing calls, so it must be one of
    LangGraph's two managed-value classes by identity (route 15).
    """
    foreign: list[str] = []
    for _name, spec in dict.items(channels):
        if _on_mro(type(spec), BaseChannel) and not _defined_by_langgraph(type(spec)):
            foreign.append(type_identity(spec))
    if foreign:
        return (
            f"binds the user-defined channel class(es) {', '.join(sorted(set(foreign)))}, whose "
            "methods the drawing calls — earliest `from_checkpoint`, through "
            "`channels_from_checkpoint`, before any value is asked for"
        )
    for name, spec in dict.items(channels):
        if not _on_mro(type(spec), BaseChannel):
            if spec is IsLastStepManager or spec is RemainingStepsManager:
                continue
            return (
                f"holds, as its channel {name!r}, {_member_label(spec)}, which is no channel and "
                "which the drawing hands to task preparation as a managed value and calls `get` "
                "on — a managed value is admitted only as LangGraph's `IsLastStepManager` or "
                "`RemainingStepsManager` itself (route 15; DEC-44 §3.2)"
            )
        if str.__eq__(name, TASKS) is True and type(spec) is not Topic:
            return (
                f"holds its {TASKS!r} channel as a {type_identity(spec)} rather than LangGraph's "
                "`Topic` itself, and the drawing writes every `Send` there (route 14; "
                "DEC-44 §3.2)"
            )
        if _is_reducer(spec) and not _value_type_admitted(_stripped_value_type(spec)):
            return (
                f"holds the reducer channel {name!r}, whose value type the drawing constructs — "
                "admitted, once stripped of `Annotated`, `Required` and `NotRequired` and its "
                "abstract collections mapped, only as one of the built-in types `list`, `dict`, "
                "`set`, `frozenset`, `tuple`, `str`, `int`, `float`, `bool`, `bytes`, "
                "`bytearray` and `object` or a class LangGraph defines (route 13; DEC-44 §3.2)"
            )
    return None


def _member_label(spec: object) -> str:
    """A ``channels`` member named for a reason: a class by its own package and qualified name
    (``class_identity``), any other object by its type (``type_identity``) — the same readers,
    through ``type``'s own descriptors, so the label always encodes."""
    if _on_mro(type(spec), type):
        return f"the class {class_identity(cast('type', spec))}"
    return f"a {type_identity(spec)}"


def _checkpointer_hazard(checkpointer: object) -> str | None:
    """Route 2: the level's checkpointer, read from its instance dictionary.

    ``None``, ``False`` and ``True`` are the substrate's own values (INTROSPECTION-SPEC §1 rule
    3, DEC-44 §3.3), each told apart by ``is`` alone — never ``==``, ``in``, a truth test or
    ``isinstance``, which a saver's own ``__eq__``, ``__bool__`` or attribute access answers —
    and none is a saver whose method a drawing could call: LangGraph's drawing takes
    ``get_next_version`` from the checkpointer only when it is a ``BaseCheckpointSaver`` instance
    and uses its own ``increment`` otherwise (EX-34; before it, ``True`` — a ``bool`` — was named
    "the user-defined checkpointer builtins:bool").

    A value outside the substrate's domain ``None | bool | BaseCheckpointSaver`` — one whose type
    does not have ``BaseCheckpointSaver`` among its unbound MRO, found by identity, never by
    ``isinstance`` (:func:`_in_the_domain`) — declines its level's drawing with a reason naming a
    value outside the domain (DEC-44 §3.3), the value named as its record names it
    (:func:`_named_checkpointer`); ``1`` and ``0``, which ``compile()`` admits, among them.

    A saver — any other value — must be one whose class LangGraph defines, read from the class's
    own namespace, and whose instance dictionary, where it has one, is an exact ``dict``
    carrying no method set on the instance (route 2): the drawing calls its
    ``get_next_version()`` once per write-application.
    """
    if checkpointer is None or checkpointer is False or checkpointer is True:
        return None
    kind = type(checkpointer)
    if not _on_mro(kind, BaseCheckpointSaver):
        _named, rendered = _named_checkpointer(checkpointer)
        return (
            f"binds as its checkpointer {rendered}, a value outside the substrate's domain "
            f"({_CHECKPOINTER_DOMAIN}; DEC-44 §3.3)"
        )
    if not _defined_by_langgraph(kind):
        return (
            f"binds the user-defined checkpointer {type_identity(checkpointer)}, whose "
            "`get_next_version()` the drawing calls once per write-application"
        )
    _members, shape = _instance_members(checkpointer)
    if shape is not None:
        return f"binds the checkpointer {type_identity(checkpointer)}, which {shape}"
    return None


def _node_hazard(name: str, node: PregelNode, names: _LevelNames) -> str | None:
    """What a drawing would run, hash or read through the author's code on one node.

    ``node`` is a ``PregelNode`` by identity (the key's (ii)). Its instance dictionary must be an
    exact ``dict`` keyed by exact ``str``s with no method set on the instance — LangGraph's
    cached properties read and write through it and ``PregelNode.copy`` unpacks it — and every
    member below is read from that dictionary, never through the node's attribute access (which
    would compute a cached value from members not yet tested). Then, in this order: ``metadata``
    plain data (route 8); ``triggers`` and ``channels`` in the shapes LangGraph's builders write;
    the bound object (route 9); the node's own members task preparation reads — its cache
    policy and key function (route 3), its retry policy and tags and, each on a line that has
    it, its trace policy and timeout; the writers, and the values LangGraph caches on the node in
    their place, each against the test of what it is computed from.
    """
    held = _exact_dictionary(node, _NODE_DICTIONARY)
    if held is None:
        return (
            f"holds the node {name!r} with an instance dictionary that is not an exact `dict`, "
            "through which LangGraph's cached properties and `PregelNode.copy` would read and "
            "write (DEC-44 §3.2)"
        )
    members: dict[str, object] = {}
    for key, value in dict.items(held):
        if type(key) is not str:
            return (
                f"holds the node {name!r} with an instance-dictionary key that is not an exact "
                "`str`, which the gate cannot compare without running it (DEC-44 §3.2)"
            )
        if key in _NODE_METHODS:
            return (
                f"holds the node {name!r} carrying a method set on the instance ({key!r}), which "
                "attribute access finds before LangGraph's own (DEC-44 §3.2)"
            )
        members[key] = value
    if not _plain(members.get("metadata")):
        return (
            f"holds the node {name!r} whose `metadata` is not plain data, which the drawing "
            "copies and reads through the mapping's own methods (route 8; DEC-44 §3.2)"
        )
    if not _exact_strings(members.get("triggers"), tuples=True):
        return (
            f"holds the node {name!r} whose `triggers` are not an exact `list` or `tuple` of "
            "exact `str`s, which task preparation sorts and hashes (DEC-44 §3.2)"
        )
    channels = members.get("channels")
    if type(channels) is not str and not _exact_strings(channels, tuples=False):
        return (
            f"holds the node {name!r} whose `channels` are not an exact `str` or an exact "
            "`list` of exact `str`s, which task preparation looks up by name (DEC-44 §3.2)"
        )
    hazard = _bound_hazard(name, members.get("bound", _ABSENT))
    if hazard is not None:
        return hazard
    hazard = _node_members_hazard(name, members)
    if hazard is not None:
        return hazard
    hazard = _writers_hazard(name, members.get("writers", _ABSENT), names, cached=False)
    if hazard is not None:
        return hazard
    return _cached_hazard(name, members, names)


def _bound_hazard(name: str, bound: object) -> str | None:
    """Route 9: a node's bound object, tested by its type before anything of it is read.

    The drawing reads the bound object through its own attribute access — ``tools_by_name``
    from langgraph 1.2.19, and ``get_name()`` and ``name`` where the node's id parses as a UUID
    — so the code that runs is whatever the object's class makes of an attribute read. A bound
    object with ``Pregel`` on its MRO must be ``Pregel`` or ``CompiledStateGraph`` itself (the
    key's (i)); any other must be an instance of a class LangGraph defines, read from the class's
    own namespace, whose instance dictionary, where it has one, is an exact ``dict`` with no
    method set on the instance, holding no ``tools_by_name`` key and, where it holds ``name``,
    an exact ``str`` or ``None``. This is option (b) of DEC-44 §3.2, with its stated price: a
    node bound to a LangChain runnable object — anything but a plain function, a ``ToolNode`` or
    a compiled LangGraph graph — has no drawing taken.
    """
    if bound is _ABSENT:
        return (
            f"holds the node {name!r} with no bound object in its instance dictionary, which "
            "the drawing would read through the node's own attribute access (DEC-44 §3.2)"
        )
    kind = type(bound)
    if _on_mro(kind, Pregel):
        if kind is not Pregel and kind is not CompiledStateGraph:
            return (
                f"binds, at the node {name!r}, a {type_identity(bound)}, a `Pregel` subclass rather "
                "than `Pregel` or `CompiledStateGraph` itself, which the drawing reads through "
                "its own attribute access (route 9; DEC-44 §3.2)"
            )
    elif not _defined_by_langgraph(kind):
        return (
            f"binds, at the node {name!r}, a {type_identity(bound)}, an object of a class LangGraph "
            "does not define, which the drawing reads through its own attribute access — a "
            "node's bound object is admitted only as an instance of a class LangGraph defines "
            "(route 9; DEC-44 §3.2)"
        )
    members, shape = _instance_members(bound)
    if shape is not None:
        return f"binds, at the node {name!r}, a {type_identity(bound)}, which {shape}"
    for key, value in dict.items(members):
        if str.__eq__(key, "tools_by_name") is True:
            return (
                f"binds, at the node {name!r}, a {type_identity(bound)} holding `tools_by_name` in "
                "its instance dictionary, which the drawing reads and iterates (route 9; "
                "DEC-44 §3.2)"
            )
        if str.__eq__(key, "name") is True and value is not None and type(value) is not str:
            return (
                f"binds, at the node {name!r}, a {type_identity(bound)} whose `name` is not an exact "
                "`str`, which the drawing reads (route 9; DEC-44 §3.2)"
            )
    return None


def _node_members_hazard(name: str, members: dict[str, object]) -> str | None:
    """A node's own members, which task preparation reads (DEC-44 §3.2; PD-089 §1, PD-092).

    The drawing prepares each task for execution, and task preparation tests the node's
    ``cache_policy`` and ``retry_policy`` for truth, calls the policy's ``key_func``, forms the
    cache key's identifier from the node's bound function through that object's own attribute
    access and formats it, and merges the node's ``tags``; it builds the node's runnable from its
    ``trace_policy``, which tests it for truth, and re-coerces the ``timeout`` of each node it
    copies. Each member is read from the node's instance dictionary and tested by its type before
    anything is read from it:

    * ``cache_policy`` ``None`` or LangGraph's ``CachePolicy`` by identity, and its ``key_func``,
      read then off the admitted slotted instance, LangGraph's ``default_cache_key`` by identity
      — route 3's test; a node with a cache policy is then bound to LangGraph's
      ``RunnableCallable`` by identity whose ``func`` is ``None`` (an ``async`` node's) or an
      exact function with exact-``str`` names (:func:`_identifier_hazard`);
    * ``retry_policy`` ``None`` or an exact ``list`` or ``tuple`` of ``RetryPolicy`` by identity;
      ``tags`` ``None`` or an exact ``list`` or ``tuple`` of exact ``str`` values;
    * each on a line that has its member — ``PregelNode`` holding it — ``trace_policy`` ``None``
      or LangGraph's ``TracePolicy`` by identity, and ``timeout`` ``None`` or an exact
      ``TimeoutPolicy`` with its fields in their exact shapes (:func:`_timeout_admitted`). Each
      binds on its own line's member, never as a group: the trace policy arrives in a later 1.2
      release than the timeouts (DEC-44 §3.2).
    """
    policy = members.get("cache_policy")
    if policy is not None:
        if type(policy) is not CachePolicy:
            return (
                f"binds, at the node {name!r}, a cache policy of type {type_identity(policy)}, not "
                "`None` or LangGraph's `CachePolicy` itself — task preparation tests it for truth "
                "and calls its key function (route 3; DEC-44 §3.2)"
            )
        if policy.key_func is not default_cache_key:
            return (
                "binds a cache key function other than LangGraph's `default_cache_key` at the "
                f"node {name!r}, which the drawing calls while preparing tasks (route 3; "
                "DEC-44 §3.2)"
            )
        hazard = _identifier_hazard(name, members.get("bound", _ABSENT))
        if hazard is not None:
            return hazard
    retry = members.get("retry_policy")
    if retry is not None:
        policies = _exact_items(retry)
        if policies is None or not all(type(item) is RetryPolicy for item in policies):
            return (
                f"holds the node {name!r} whose `retry_policy` is not `None` or an exact `list` "
                "or `tuple` of LangGraph's `RetryPolicy` itself, which task preparation tests "
                "for truth (DEC-44 §3.2)"
            )
    tags = members.get("tags")
    if tags is not None and not _exact_strings(tags, tuples=True):
        return (
            f"holds the node {name!r} whose `tags` are not `None` or an exact `list` or `tuple` "
            "of exact `str`s, which task preparation merges (DEC-44 §3.2)"
        )
    if _NODE_TRACE:
        trace = members.get("trace_policy")
        if trace is not None and (_TRACE_POLICY is None or type(trace) is not _TRACE_POLICY):
            return (
                f"holds the node {name!r} whose `trace_policy` is a {type_identity(trace)}, not "
                "`None` or LangGraph's `TracePolicy` itself — the drawing builds the node's "
                "runnable, which tests it for truth (DEC-44 §3.2)"
            )
    if _NODE_TIMEOUT and not _timeout_admitted(members.get("timeout")):
        return (
            f"holds the node {name!r} whose `timeout` is not `None` or LangGraph's "
            "`TimeoutPolicy` itself with `None` or exact `float` timeouts and an exact `str` "
            "`refresh_on` — the drawing re-coerces it when it copies a node that has an input "
            "mapper, reading its fields through their own attribute access (DEC-44 §3.2)"
        )
    return None


def _identifier_hazard(name: str, bound: object) -> str | None:
    """The identifier task preparation forms behind a cache policy (DEC-44 §3.2, I1).

    Task preparation forms the cache key's identifier from the node's bound function — its
    ``__qualname__`` and ``__module__`` read through that object's own attribute access, and
    formatted. A node with a cache policy must therefore be bound to LangGraph's
    ``RunnableCallable`` by identity whose ``func``, read from its instance dictionary, is
    ``None`` — an ``async`` node's, of which the identifier reads nothing of the author's — or an
    exact ``function`` whose ``__qualname__`` and ``__module__``, read through the ``function``
    type's own descriptors, are exact ``str`` values. The price, stated by DEC-44 §3.2: a node with a
    cache policy that is bound otherwise — a ``functools.partial`` or bound-method node, a
    callable instance, a ``ToolNode``, a mounted graph — has no drawing taken.
    """
    if type(bound) is not RunnableCallable:
        return (
            f"holds the node {name!r} with a cache policy, bound to a {type_identity(bound)} rather "
            "than LangGraph's `RunnableCallable` itself — task preparation forms the cache key's "
            "identifier through the bound function's own attribute access (DEC-44 §3.2)"
        )
    members, shape = _instance_members(bound)
    func = members.get("func", _ABSENT) if shape is None else _ABSENT
    if func is None:
        return None
    if type(func) is not types.FunctionType or not (
        type(_FUNCTION_QUALNAME.__get__(func)) is str
        and type(_FUNCTION_MODULE.__get__(func)) is str
    ):
        return (
            f"holds the node {name!r} with a cache policy whose bound function is not an exact "
            "function with an exact-`str` `__qualname__` and `__module__`, which task preparation "
            "reads and formats into the cache key's identifier (DEC-44 §3.2)"
        )
    return None


def _timeout_admitted(timeout: object) -> bool:
    """``None``, or LangGraph's ``TimeoutPolicy`` by identity with its fields in exact shapes.

    ``run_timeout`` and ``idle_timeout`` ``None`` or exact ``float`` values and ``refresh_on`` an exact
    ``str``, each read off the admitted slotted instance: the drawing re-coerces a node's
    timeout when it copies the node, comparing ``refresh_on`` by ``in``, and hashes each ``Send``
    it writes, ``timeout`` included (DEC-44 §3.2).
    """
    if timeout is None:
        return True
    if _TIMEOUT_POLICY is None or type(timeout) is not _TIMEOUT_POLICY:
        return False
    run_timeout: object = getattr(timeout, "run_timeout", None)
    idle_timeout: object = getattr(timeout, "idle_timeout", None)
    refresh_on: object = getattr(timeout, "refresh_on", None)
    return (
        (run_timeout is None or type(run_timeout) is float)
        and (idle_timeout is None or type(idle_timeout) is float)
        and type(refresh_on) is str
    )


def _writers_hazard(name: str, writers: object, names: _LevelNames, *, cached: bool) -> str | None:
    """A node's ``writers`` — or the ``flat_writers`` LangGraph cached from them — tested.

    An exact ``list`` or ``tuple`` of writers, iterated by the built-in types themselves (EX-28's
    container test, and the exact container DEC-44 §3.2 asks for where the gate tested
    ``isinstance(…, Iterable)`` before), each writer tested by :func:`_writer_hazard`.
    """
    member = "`flat_writers` LangGraph cached" if cached else "`writers`"
    if writers is _ABSENT:
        return (
            f"holds the node {name!r} with no {member} in its instance dictionary, which the "
            "drawing would read through the node's own attribute access (DEC-44 §3.2)"
        )
    items = _exact_items(writers)
    if items is None:
        return (
            f"holds the node {name!r} whose {member} are not an exact `list` or `tuple`, which "
            "the drawing would iterate through that object's own methods (DEC-44 §3.2)"
        )
    for writer in items:
        hazard = _writer_hazard(name, writer, names)
        if hazard is not None:
            return hazard
    return None


def _cached_hazard(name: str, members: dict[str, object], names: _LevelNames) -> str | None:
    """The values LangGraph caches on a node, each against the test of what it is computed from.

    ``PregelNode`` caches ``flat_writers``, ``node`` and ``input_cache_key`` in its instance
    dictionary the first time a drawing or a run reads them, and the drawing then reads the
    cached value in place of the members it was computed from — so a value planted there would
    pass by the writers' test. A cached value is no decline by itself: LangGraph caches these
    whenever it draws such a node, gebra's own cross-check included.
    """
    flat_writers = members.get("flat_writers", _ABSENT)
    if flat_writers is not _ABSENT:
        hazard = _writers_hazard(name, flat_writers, names, cached=True)
        if hazard is not None:
            return hazard
    runnable = members.get("node", _ABSENT)
    if (
        runnable is not _ABSENT
        and runnable is not None
        and not _defined_by_langgraph(type(runnable))
    ):
        return (
            f"holds the node {name!r} whose cached `node` is a {type_identity(runnable)}, an "
            "object of a class LangGraph does not define (DEC-44 §3.2)"
        )
    cache_key = members.get("input_cache_key", _ABSENT)
    if cache_key is not _ABSENT and not _input_cache_key_admitted(cache_key, members.get("mapper")):
        return (
            f"holds the node {name!r} whose cached `input_cache_key` is not an exact `tuple` of "
            "its own `mapper` and an exact `tuple` of exact `str`s (DEC-44 §3.2)"
        )
    return None


def _input_cache_key_admitted(cache_key: object, mapper: object) -> bool:
    """Whether a cached ``input_cache_key`` is the exact pair LangGraph computes for the node."""
    if type(cache_key) is not tuple or tuple.__len__(cast("tuple[object, ...]", cache_key)) != 2:
        return False
    first, second = tuple.__iter__(cast("tuple[object, object]", cache_key))
    return first is mapper and _exact_strings(second, tuples=True, lists=False)


def _writer_hazard(name: str, writer: object, names: _LevelNames) -> str | None:
    """What a drawing would run or hash on one writer, named, or ``None``.

    A drawing reaches a writer's contents two ways (``pregel/_draw.py``). It **invokes** a
    ``ChannelWrite``, which calls each of its entries' ``mapper`` — route 4 — and applies the
    writes. And it reads the writes a writer **declares for static analysis** through
    ``ChannelWrite.get_static_writes``, which has two carriers: the ``static`` member of a tuple
    entry — where ``add_node(..., destinations=...)`` puts its ``(channel, value, label)``
    triples — and the declaration ``ChannelWrite.register_writer`` attaches to a writer it
    marks, which is how a branch's ``(entry, label)`` pairs travel (route 11). From a declared
    write the drawing hashes and compares the label, and from a registered pair it first
    assembles the entry, which calls the entry's ``mapper`` too.

    **The writer's class first** (EX-28): a writer whose class LangGraph did not define is a
    hazard by its class, read from the class's own namespace before anything is read from the
    writer. Then its instance dictionary — an exact ``dict``, keyed by exact ``str``s, with no
    method set on the instance (the drawing calls its ``invoke``) — from which ``writes`` and the
    registered declaration are read.
    """
    if not _defined_by_langgraph(type(writer)):
        return (
            f"binds a writer of type {type_identity(writer)}, which is not one LangGraph builds, so "
            "the drawing would call or read it through that object's own methods"
        )
    members, shape = _instance_members(writer)
    if shape is not None:
        return (
            f"binds, at the node {name!r}, a writer of type {type_identity(writer)}, which {shape}"
        )
    entries = members.get("writes", _ABSENT)
    if entries is not _ABSENT:
        items = _exact_items(entries)
        if items is None:
            return (
                f"binds, at the node {name!r}, a writer whose `writes` are a "
                f"{type_identity(entries)}, not an exact `list` or `tuple`, which the drawing would "
                "iterate through that object's own methods (DEC-44 §3.2)"
            )
        for entry in items:
            hazard = _entry_hazard(name, entry, names, registered=False)
            if hazard is not None:
                return hazard
    registered = members.get(_REGISTERED_DECLARATION)
    if registered is not None:
        return _declaration_hazard(registered, width=2, node=name, names=names)
    return None


def _entry_hazard(name: str, entry: object, names: _LevelNames, *, registered: bool) -> str | None:
    """One write entry, invoked (``registered`` off) or registered with a writer.

    An entry is one of LangGraph's ``ChannelWriteEntry``, ``ChannelWriteTupleEntry`` or ``Send``
    by identity — a registered declaration's ``ChannelWriteEntry`` or ``Send`` — before any of
    its fields is read; the fields are then read through the admitted class. A
    ``ChannelWriteEntry``'s channel is a held name (:func:`_channel_hazard`), its value — unless
    LangGraph's ``PASSTHROUGH`` sentinel — and its ``skip_none`` plain data, and its ``mapper``
    LangGraph's (route 4). A ``ChannelWriteTupleEntry``'s value is ``PASSTHROUGH`` by identity,
    so that its mapper is given only the drawing's input; its mapper is route 4's and its
    ``static`` triples a declaration. A ``Send``'s target is an exact ``str`` naming a node the
    level holds, its payload plain data.
    """
    kind = type(entry)
    if kind is ChannelWriteEntry:
        written = cast("ChannelWriteEntry", entry)
        hazard = _channel_hazard(name, written.channel, names, end_allowed=registered)
        if hazard is not None:
            return hazard
        if written.value is not PASSTHROUGH and not _plain(written.value):
            return _not_plain(name, "a write entry's value")
        if not _plain(written.skip_none):
            return _not_plain(name, "a write entry's `skip_none`")
        return _mapper_hazard(written.mapper)
    if kind is Send:
        sent = cast("Send", entry)
        target: object = sent.node
        if type(target) is not str or not _held(target, names.nodes):
            return (
                f"holds, at the node {name!r}, a `Send` whose target is not an exact `str` "
                "naming a node the level holds — the drawing formats and encodes a target it "
                "holds into the task's namespace and id, and one it does not hold into a log "
                "message (DEC-44 §3.2)"
            )
        if not _plain(sent.arg):
            return _not_plain(name, "a `Send`'s payload")
        if _SEND_TIMEOUT and not _timeout_admitted(getattr(sent, "timeout", None)):
            return (
                f"holds, at the node {name!r}, a `Send` whose `timeout` is not `None` or "
                "LangGraph's `TimeoutPolicy` itself with `None` or exact `float` timeouts and an "
                "exact `str` `refresh_on` — the drawing hashes every `Send` it writes, `timeout` "
                "included (DEC-44 §3.2)"
            )
        return None
    if kind is ChannelWriteTupleEntry and not registered:
        tupled = cast("ChannelWriteTupleEntry", entry)
        if tupled.value is not PASSTHROUGH:
            return (
                f"holds, at the node {name!r}, a tuple write entry whose value is not LangGraph's "
                "`PASSTHROUGH` sentinel, so its mapper would be handed that value and could "
                "write channels no entry names, a reducer channel among them (route 14; "
                "DEC-44 §3.2)"
            )
        hazard = _mapper_hazard(tupled.mapper)
        if hazard is not None:
            return hazard
        if tupled.static is not None:
            return _declaration_hazard(tupled.static, width=3, node=name, names=names)
        return None
    if registered and kind is ChannelWriteTupleEntry:
        return (
            f"declares, in a registered declaration, a write entry of type {type_identity(entry)}, "
            "where a registered declaration admits only `ChannelWriteEntry` or `Send` itself "
            "(DEC-44 §3.2)"
        )
    if _defined_by_langgraph(kind):
        return (
            f"declares a write entry of type {type_identity(entry)}, whose class names a `langgraph` "
            "module but is none of `ChannelWriteEntry`, `ChannelWriteTupleEntry` or `Send` "
            "itself — in a registered declaration, `ChannelWriteEntry` or `Send` (DEC-44 §3.2)"
        )
    return (
        f"declares a write entry of type {type_identity(entry)}, which is not one LangGraph builds, "
        "so the drawing would read it through that object's own methods"
    )


def _mapper_hazard(mapper: object) -> str | None:
    """Route 4 on one entry's ``mapper``: ``None``, or a callable LangGraph defines."""
    if mapper is not None and not _callable_from_substrate(mapper):
        return (
            f"binds the user-defined write mapper {type_identity(mapper)}, which the drawing calls — "
            "through `ChannelWrite.invoke`, a `Runnable.invoke`, or while assembling a writer's "
            "static declaration (`ChannelWrite.get_static_writes`)"
        )
    return None


def _channel_hazard(
    name: str, channel: object, names: _LevelNames, *, end_allowed: bool
) -> str | None:
    """A written channel's name: its type's five slots, held by the level, and no reducer.

    The name must be a ``str`` instance whose type takes ``__hash__``, ``__eq__``, ``__ne__``,
    ``__lt__`` and ``__gt__`` from ``str`` itself (:func:`_str_by_slots`) — the drawing hashes,
    compares and sorts the tuples holding it — then name a channel the level holds, compared by
    ``str``'s own equality over the level's names, iterated: the drawing formats a name the
    level does not hold into a log message, which runs that name's own ``__format__`` or
    ``__str__``. ``END`` is excepted for a static or registered write, which the drawing turns
    into an edge. A held channel that is a reducer channel is route 14.
    """
    if not _str_by_slots(channel):
        return (
            f"writes, at the node {name!r}, to a channel named by a {type_identity(channel)}, whose "
            "type does not take its hash and comparison from `str` itself, which the drawing "
            "hashes, compares and sorts (DEC-44 §3.2)"
        )
    written = cast("str", channel)
    if end_allowed and str.__eq__(written, END) is True:
        return None
    if not _held(written, names.channels):
        return (
            f"writes, at the node {name!r}, to a channel the level does not hold, whose name the "
            "drawing formats into a log message through the name's own methods (DEC-44 §3.2)"
        )
    if _held(written, names.reducers):
        return (
            f"writes, at the node {name!r}, to the reducer channel {str.__str__(written)!r} — "
            f"{_WRITTEN_REDUCER}"
        )
    return None


def _not_plain(name: str, what: str) -> str:
    """The reason for a write value, flag or payload that is not plain data (routes 10–11)."""
    return (
        f"holds, at the node {name!r}, {what} that is not plain data — `None`, exact `dict`s "
        "with exact-`str` keys, exact `list`s and `tuple`s, and exact `str`, `int`, `float` and "
        "`bool` — which the drawing tests for truth, hashes or writes (routes 10–11; DEC-44 §3.2)"
    )


def _declaration_hazard(
    declared: object, *, width: int, node: str, names: _LevelNames
) -> str | None:
    """Whether the static writes one declaration carries can be drawn without running the author's code.

    ``width`` is 3 for a tuple entry's ``static`` triples, ``(channel, value, label)``, and 2 for
    a registered writer's ``(entry, label)`` pairs; LangGraph builds each declaration as an exact
    ``list`` of exact ``tuple``s. The drawing reads them by plain iteration, indexing and
    unpacking, which a subclass of either could answer with code of its own, so the gate admits an
    exact ``list`` or ``tuple`` of exact tuples — iterated and unpacked by the built-in types
    themselves — and calls any other shape a hazard: conservative in the safe direction, and no
    LangGraph builder produces one.

    **The label** (EX-28; DEC-38 §3.10; DEC-44 §3.2). The drawing hashes every declared label —
    an ``Edge`` and a ``TriggerEdge`` are tuples, kept in sets — and compares and sorts it, and
    the builder hands it a ``destinations=`` label exactly as the author wrote it. A label that is
    not a ``str`` instance is the author's object, and its hash is the author's code; a ``str``
    subclass whose type defines its own hash or comparison runs it there too, while a stock
    string-mixin enum member, which takes the five slots from ``str``, is kept (:func:`_str_by_slots`).
    An admitted enum member's ruled read (INTROSPECTION-SPEC §6) is applied by the builder reading,
    never here.

    **A triple's channel and value**: a held channel name (``END`` excepted) and plain data. **A
    registered pair's entry** is assembled through its ``mapper`` before its label is read, so it
    takes the entry tests (:func:`_entry_hazard`) — a ``ChannelWriteEntry`` or ``Send`` by
    identity.
    """
    items = _exact_items(declared)
    if items is None:
        return (
            f"declares its static writes in a {type_identity(declared)}, which is not an exact "
            "list or tuple, so the drawing would read them through that object's own methods"
        )
    for member in items:
        if type(member) is not tuple or tuple.__len__(cast("tuple[object, ...]", member)) != width:
            return (
                f"declares a static write that is a {type_identity(member)} rather than the "
                f"{width}-tuple LangGraph builds, so the drawing would read it through that "
                "object's own methods"
            )
        write = tuple(tuple.__iter__(cast("tuple[object, ...]", member)))
        label = write[-1]
        if label is not None and not _str_by_slots(label):
            if not _on_mro(type(label), str):
                return (
                    f"declares the routing label of type {type_identity(label)}, which is not a "
                    "string: the drawing hashes and compares every label it draws, and an object "
                    "that is not a string answers both with its own code — an `Enum` member's "
                    "hash reads `_name_` through the member's own attribute access (DEC-38 §3.10)"
                )
            return (
                f"declares the routing label of type {type_identity(label)}, whose type does not "
                "take its hash and comparison from `str` itself, which the drawing hashes, "
                "compares and sorts (DEC-44 §3.2)"
            )
        if width == 3:
            hazard = _channel_hazard(node, write[0], names, end_allowed=True)
            if hazard is not None:
                return hazard
            if not _plain(write[1]):
                return _not_plain(node, "a static write's value")
        else:
            hazard = _entry_hazard(node, write[0], names, registered=True)
            if hazard is not None:
                return hazard
    return None


# ── DEC-44 §3.2's reads: a type by identity, a class's own namespace, an owner-checked dictionary ──


def _delta_channel() -> type | None:
    """``DeltaChannel``, on a line that has that class (langgraph 1.2), else ``None``."""
    try:
        module = importlib.import_module("langgraph.channels.delta")
    except ImportError:  # pragma: no cover - langgraph 1.0 and 1.1 have no DeltaChannel
        return None
    found: object = getattr(module, "DeltaChannel", None)
    if type(found) is type or _on_mro(type(found), type):
        return cast("type", found)
    return None  # pragma: no cover - every 1.2 line scanned defines the class


def _is_reducer(spec: object) -> bool:
    """Whether ``spec`` is a reducer channel: a ``BinaryOperatorAggregate``, or a ``DeltaChannel``
    on a line that has that class — each by identity."""
    kind = type(spec)
    return kind is BinaryOperatorAggregate or (
        _DELTA_CHANNEL is not None and kind is _DELTA_CHANNEL
    )


def _on_mro(cls: type, base: type) -> bool:
    """Whether ``base`` is on ``cls``'s MRO, read through ``type``'s own descriptor, by identity —
    never ``issubclass``, which can reach a metaclass's ``__subclasscheck__``."""
    return any(klass is base for klass in _TYPE_MRO.__get__(cls))


def _class_module(cls: type) -> str | None:
    """The module ``cls``'s own namespace names, iterated — never probed by hashing.

    ``None`` unless the namespace holds the exact-``str`` key ``__module__`` with an exact ``str``
    value, and every key it holds is an exact ``str``: a namespace holding a key of another type
    fails the test it is read for (DEC-44 §3.1). A built-in type keeps no ``__module__`` key, so
    it is no class LangGraph defines.
    """
    module: str | None = None
    for key, value in _namespace_items(cls):
        if type(key) is not str:
            return None
        if str.__eq__(key, "__module__") is True:
            if type(value) is not str:
                return None
            module = value
    return module


def _defined_by_langgraph(cls: type) -> bool:
    """Whether ``cls`` is a class LangGraph defines, by the module its own namespace names.

    The provenance test DEC-44 §3.2 asks of a channel, a saver, a writer, a bound object, a
    cached ``node`` and a value type: read from the class, never from an instance and never
    through the class's metaclass. What it trusts is the module name a class body writes —
    ``langgraph`` is a namespace package other distributions install into (DEC-44 §3.5; the
    never-invokes audit's §5).
    """
    module = _class_module(cls)
    return module is not None and str.partition(module, ".")[0] == _SUBSTRATE_PACKAGE


#: The ``function`` type's own ``__module__`` descriptor — applied to an exact function, it
#: reads the function's own slot.
_FUNCTION_MODULE: Final = types.FunctionType.__dict__["__module__"]
_FUNCTION_QUALNAME: Final = types.FunctionType.__dict__["__qualname__"]


def _callable_from_substrate(value: object) -> bool:
    """Whether a mapper or key function is LangGraph's (routes 3, 4 and 11).

    An exact ``function``'s own ``__module__`` slot, read through the ``function`` type's
    descriptor; any other callable's class, read from its own namespace. Never the value's own
    attribute access. The slot is the author's to write (DEC-44 §3.5): what this trusts is that.
    """
    if type(value) is types.FunctionType:
        module: object = _FUNCTION_MODULE.__get__(value)
        return type(module) is str and str.partition(module, ".")[0] == _SUBSTRATE_PACKAGE
    return _defined_by_langgraph(type(value))


def _instance_members(obj: object) -> tuple[dict[str, object], str | None]:
    """``obj``'s instance dictionary, read through the owner-checked descriptor, tested.

    The descriptor is the first ``__dict__`` entry along the unbound MRO of ``obj``'s type that is
    a getset descriptor of exact type owned by the class whose namespace holds it (DEC-44 §3.1).
    An object whose MRO holds no ``__dict__`` entry has no instance dictionary: its members are
    none. One whose MRO holds such an entry but no such descriptor — a class body can bind
    ``__dict__`` itself — fails, and so does a dictionary that is not an exact ``dict``, one
    holding a key that is not an exact ``str``, or one carrying a method set on the instance
    (a key naming a function a class on the MRO defines). Returns the members and ``None``, or
    an empty mapping and the fragment saying why not.
    """
    kind = type(obj)
    entries = False
    for klass in _TYPE_MRO.__get__(kind):
        for key, entry in _namespace_items(klass):
            if type(key) is not str:
                return {}, (
                    "has a class on its MRO whose namespace holds a key that is not an exact "
                    "`str` (DEC-44 §3.1)"
                )
            if str.__eq__(key, "__dict__") is not True:
                continue
            entries = True
            if type(entry) is types.GetSetDescriptorType and entry.__objclass__ is klass:
                try:
                    held: object = entry.__get__(obj)
                except (TypeError, AttributeError):
                    return {}, (
                        "keeps an instance dictionary its owner-checked descriptor cannot read "
                        "(DEC-44 §3.1)"
                    )
                return _tested_dictionary(held, kind)
    if entries:
        return {}, (
            "keeps an instance dictionary no owner-checked descriptor on its MRO reads — a class "
            "body binds `__dict__` itself, which the MRO-first lookup would run (DEC-44 §3.1)"
        )
    return {}, None


def _tested_dictionary(held: object, kind: type) -> tuple[dict[str, object], str | None]:
    """An instance dictionary already read through its owner-checked descriptor, tested."""
    if type(held) is not dict:
        return {}, (
            "keeps its members in an instance dictionary that is not an exact `dict`, whose own "
            "methods LangGraph would run (DEC-44 §3.2)"
        )
    methods = _method_names(kind)
    members: dict[str, object] = {}
    for key, value in dict.items(cast("dict[object, object]", held)):
        if type(key) is not str:
            return {}, (
                "holds an instance-dictionary key that is not an exact `str`, which the gate "
                "cannot compare without running it (DEC-44 §3.2)"
            )
        if key in methods:
            return {}, (
                f"carries a method set on the instance ({key!r}), which attribute access finds "
                "before LangGraph's own (DEC-44 §3.2)"
            )
        members[key] = value
    return members, None


def _exact_items(container: object) -> list[object] | None:
    """An exact ``list``'s or ``tuple``'s members, iterated by the built-in type, or ``None``."""
    kind = type(container)
    if kind is list:
        return list(list.__iter__(cast("list[object]", container)))
    if kind is tuple:
        return list(tuple.__iter__(cast("tuple[object, ...]", container)))
    return None


def _exact_strings(value: object, *, tuples: bool, lists: bool = True) -> bool:
    """Whether ``value`` is an exact ``list`` (or, with ``tuples``, ``tuple``) of exact ``str``s."""
    kind = type(value)
    if not ((lists and kind is list) or (tuples and kind is tuple)):
        return False
    items = _exact_items(value)
    return items is not None and all(type(item) is str for item in items)


#: The slots a held name's type must take from ``str`` itself: the drawing hashes, compares and
#: sorts the tuples holding a channel name or a label (DEC-44 §3.2, read from LangGraph's source).
_HASHED_SLOTS: Final = ("__hash__", "__eq__", "__ne__", "__lt__", "__gt__")


def _str_by_slots(value: object) -> bool:
    """Whether ``value`` is a ``str`` instance whose type takes the five slots from ``str`` itself.

    The first class on the type's unbound MRO to define each of ``__hash__``, ``__eq__``,
    ``__ne__``, ``__lt__`` and ``__gt__`` — each namespace iterated through ``type``'s own
    descriptor — must be ``str``. A stock string-mixin enum member keeps them (its enum class
    defines ``__format__`` and ``__str__``, which the five slots do not answer); a ``str``
    subclass defining any of the five itself is declined.
    """
    kind = type(value)
    if kind is str:
        return True
    mro = _TYPE_MRO.__get__(kind)
    if not any(klass is str for klass in mro):
        return False
    for slot in _HASHED_SLOTS:
        definer: object = None
        for klass in mro:
            found = False
            for key, _value in _namespace_items(klass):
                if type(key) is not str:
                    return False
                if str.__eq__(key, slot) is True:
                    found = True
                    break
            if found:
                definer = klass
                break
        if definer is not str:
            return False
    return True


def _held(name: str, held: tuple[str, ...]) -> bool:
    """Whether ``name`` — a ``str`` instance whose comparison is ``str``'s — is one of ``held``,
    compared by ``str``'s own equality over the names, iterated (never a hashing lookup)."""
    return any(str.__eq__(name, other) is True for other in held)


# ── Route 13: a reducer channel's value type, stripped as DEC-44 §3.2 states ─────────────────

#: The built-in value types a drawing may construct, compared by identity.
_VALUE_TYPES: Final[tuple[type, ...]] = (
    list,
    dict,
    set,
    frozenset,
    tuple,
    str,
    int,
    float,
    bool,
    bytes,
    bytearray,
    object,
)

#: The abstract collections mapped to the built-in a drawing constructs for them.
_ABSTRACT_VALUE_TYPES: Final[tuple[tuple[object, type], ...]] = (
    (collections.abc.Sequence, list),
    (collections.abc.MutableSequence, list),
    (collections.abc.Set, set),
    (collections.abc.MutableSet, set),
    (collections.abc.Mapping, dict),
    (collections.abc.MutableMapping, dict),
)

#: The three alias types the strip follows, by exact type: ``typing``'s ``Annotated`` alias,
#: ``typing``'s generic alias and the built-in generic alias (``list[int]``).
_ALIAS_TYPES: Final[tuple[type, ...]] = (
    type(typing.Annotated[int, "x"]),
    type(typing.List[int]),  # noqa: UP006 - the alias type itself is what is taken
    types.GenericAlias,
)

#: ``Required`` and ``NotRequired``, as LangGraph's own strip compares them and as ``typing``
#: spells them where it has them.
_REQUIRED_FORMS: Final[tuple[object, ...]] = tuple(
    form
    for form in (
        getattr(_binop, "Required", None),
        getattr(_binop, "NotRequired", None),
        getattr(typing, "Required", None),
        getattr(typing, "NotRequired", None),
    )
    if form is not None
)

#: What the strip gives for a value type it cannot follow — admitted by no test.
_UNREACHED: Final = object()

#: How many aliases deep the strip follows before it declines.
_STRIP_DEPTH: Final = 32


def _stripped_value_type(channel: object) -> object:
    """A reducer channel's value type, stripped as DEC-44 §3.2 states, or :data:`_UNREACHED`.

    The channel is a ``BinaryOperatorAggregate`` or ``DeltaChannel`` by identity, so its ``typ``
    is read through the admitted class. An alias of one of :data:`_ALIAS_TYPES` by exact type is
    replaced by its origin — by its argument where the origin is ``Required`` or ``NotRequired`` —
    each read through ``object.__getattribute__``; the abstract ``Sequence`` and
    ``MutableSequence``, ``Set`` and ``MutableSet``, ``Mapping`` and ``MutableMapping`` are mapped
    to ``list``, ``set`` and ``dict``. It follows fewer alias forms than LangGraph's own strip, so
    a value type it does not reach — a bare ``typing.List``, an ``Optional[…]`` — is declined.
    """
    current: object = cast("BaseChannel[Any, Any, Any]", channel).typ
    depth = 0
    while any(type(current) is alias for alias in _ALIAS_TYPES):
        depth += 1
        if depth > _STRIP_DEPTH:
            return _UNREACHED
        try:
            origin: object = object.__getattribute__(current, "__origin__")
            if any(origin is form for form in _REQUIRED_FORMS):
                arguments: object = object.__getattribute__(current, "__args__")
                items = _exact_items(arguments) if type(arguments) is tuple else None
                if not items:
                    return _UNREACHED
                current = items[0]
            else:
                current = origin
        except AttributeError:
            return _UNREACHED
    for abstract, concrete in _ABSTRACT_VALUE_TYPES:
        if current is abstract:
            return concrete
    return current


def _value_type_admitted(value_type: object) -> bool:
    """One of the twelve built-ins by identity, or a class LangGraph defines (route 13)."""
    if any(value_type is admitted for admitted in _VALUE_TYPES):
        return True
    return _on_mro(type(value_type), type) and _defined_by_langgraph(cast("type", value_type))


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


#: The names ``PregelNode``'s own functions carry — an instance-dictionary key naming one is
#: a method set on the node (``PregelNode.copy`` is the one the drawing calls).
_NODE_METHODS: Final = _method_names(PregelNode)

#: ``DeltaChannel`` where the line has it, compared by identity (DEC-44 §3.2).
_DELTA_CHANNEL: Final = _delta_channel()


def _class_of(module: object, name: str) -> type | None:
    """A class ``module`` defines under ``name`` on this line, or ``None``."""
    found: object = getattr(module, name, None)
    return cast("type", found) if found is not None and _on_mro(type(found), type) else None


def _parameters(cls: type) -> tuple[str, ...]:
    """The parameter names of the ``__init__`` ``cls``'s own namespace defines — a line's members."""
    for key, value in _namespace_items(cls):
        if type(key) is str and key == "__init__" and type(value) is types.FunctionType:
            code = value.__code__
            return tuple(code.co_varnames[: code.co_argcount + code.co_kwonlyargcount])
    return ()  # pragma: no cover - PregelNode defines its own __init__ on every line


def _slots(cls: type) -> tuple[str, ...]:
    """The ``__slots__`` ``cls``'s own namespace declares, where it declares a tuple of them."""
    for key, value in _namespace_items(cls):
        if type(key) is str and key == "__slots__" and type(value) is tuple:
            return tuple(item for item in value if type(item) is str)
    return ()


#: Each node-member test binds where its own member is on the line — the trace policy's where
#: ``PregelNode`` takes ``trace_policy``, the node timeout's where it takes ``timeout``, and a
#: ``Send``'s where ``Send`` declares its ``timeout`` slot (DEC-44 §3.2, as corrected at
#: ratification) — each keyed on its member alone, never as a group. ``TracePolicy`` and
#: ``TimeoutPolicy`` are compared by identity where the line has them; where a member is on the
#: line and its class is not found, every value but ``None`` is declined (the safe direction).
_NODE_PARAMETERS: Final = _parameters(PregelNode)
_NODE_TRACE: Final = "trace_policy" in _NODE_PARAMETERS
_NODE_TIMEOUT: Final = "timeout" in _NODE_PARAMETERS
_SEND_TIMEOUT: Final = "timeout" in _slots(Send)
_TRACE_POLICY: Final = _class_of(_langgraph_types, "TracePolicy")
_TIMEOUT_POLICY: Final = _class_of(_langgraph_types, "TimeoutPolicy")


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
                f"is a {type_identity(level)}, a subclass rather than `Pregel` or "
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
                f"holds the node {name!r} as a {type_identity(node)}, which is not LangGraph's "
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


def _builder_topology(ir: WorkflowIR | Subgraph) -> _Topology:
    """The builder-derived reading of one level, label-expanded (§4.3 rule 2).

    ``ir`` is the document, whose own level this reads — an expanded child's interior is its
    carrier's ``subgraph`` and not read here — or one expanded child's level, read the same way.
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
      subgraphs that are one node at the builder reading's own level, so folding is what puts the two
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


def _drawn_level_topology(
    drawn: object, prefix: tuple[str, ...]
) -> tuple[_Topology, frozenset[str]] | None:
    """The drawing's reading of one expanded child level, and what of it can be compared.

    ``prefix`` is the segments of the level's carrier, its full path split (IR-SPEC §5.1).
    ``None`` where the drawing shows nothing of the level's interior.

    A drawn id is read as the segments of a path: LangGraph joins a spliced level's names to its
    carrier's with ``:``, which it refuses inside a node name, and each name is escaped here as a
    node id's segment is. The ids beneath ``prefix`` are the level's interior, each folded to the
    node of that level it belongs to — a deeper level's interior to its carrier, as
    :func:`_drawn_topology` folds the top level's. The level's own ``__start__`` and ``__end__``
    give its ``entry`` and ``finish`` where the drawing keeps them. LangGraph trims a spliced
    level's ``__start__`` where it has one edge and the level one first node without it, and its
    ``__end__`` likewise, and wires the carrier's edges onto those nodes instead (``draw_graph``,
    read on the tested lines): a trimmed sentinel is one of the expected deltas §8's row names, so
    that member is not compared, and the second value says which members are.
    """
    depth = len(prefix)
    start, end = (*prefix, START), (*prefix, END)
    nodes: set[str] = set()
    sentinels: set[tuple[str, ...]] = set()
    for identifier in _drawn_node_ids(drawn):
        path = _drawn_path(identifier, prefix)
        if path is None:
            continue
        if path in (start, end):
            sentinels.add(path)
        else:
            nodes.add(join_node_id(path[: depth + 1]))
    if not nodes:
        return None
    edges: set[tuple[str, str]] = set()
    entry: set[str] = set()
    finish: set[str] = set()
    for source, target in _drawn_edges(drawn):
        head, tail = _drawn_path(source, prefix), _drawn_path(target, prefix)
        if head is None or tail is None or head == end or tail == start:
            continue
        if head == start:
            if tail != end:
                entry.add(join_node_id(tail[: depth + 1]))
            continue
        if tail == end:
            finish.add(join_node_id(head[: depth + 1]))
            continue
        folded = (join_node_id(head[: depth + 1]), join_node_id(tail[: depth + 1]))
        if folded[0] == folded[1] and (len(head) > depth + 1 or len(tail) > depth + 1):
            continue  # inside a deeper level's spliced interior, which is that level's to compare
        edges.add(folded)
    compared = frozenset(
        {
            "nodes",
            "edges",
            *(("entry",) if start in sentinels else ()),
            *(("finish",) if end in sentinels else ()),
        }
    )
    topology = _Topology(
        nodes=frozenset(nodes),
        edges=frozenset(edges),
        entry=frozenset(entry),
        finish=frozenset(finish),
    )
    return topology, compared


def _drawn_path(identifier: str, prefix: tuple[str, ...]) -> tuple[str, ...] | None:
    """A drawn id as the escaped segments of a path beneath ``prefix``, or ``None`` where it is not
    one — it stands outside the level, or a name in it has no representable segment."""
    raw = identifier.split(DRAWN_SEPARATOR)
    if len(raw) <= len(prefix):
        return None
    segments: list[str] = []
    for name in raw:
        if name in RESERVED_SEGMENTS:
            segments.append(name)
            continue
        try:
            segments.append(escape_segment(name))
        except NodeIdError:
            return None
    path = tuple(segments)
    if path[: len(prefix)] != prefix or any(s in RESERVED_SEGMENTS for s in path[:-1]):
        return None
    return path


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


def _deltas(
    builder: _Topology, compiled: _Topology, compared: frozenset[str] = _COMPARED
) -> dict[str, Any]:
    """What the two readings disagree about, in both directions, over the ``compared`` members;
    empty when they agree."""
    deltas: dict[str, Any] = {}
    for name, left, right in (
        ("nodes", builder.nodes, compiled.nodes),
        ("edges", builder.edges, compiled.edges),
        ("entry", builder.entry, compiled.entry),
        ("finish", builder.finish, compiled.finish),
    ):
        if name not in compared:
            continue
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
    nodes = tuple(Node(id=node_id, annotations=contracts.get(node_id)) for node_id in node_ids)
    # IR-SPEC §8's minimal stamping, read off the built document as on the builder path: this
    # path draws rather than reads declarations, so its edges floor nothing today, and a node
    # the sidecar gives a `join_key` floors the document at "1.2" as any 1.2 construct does.
    ir = stamped(
        lambda stamp: WorkflowIR(
            ir_version=stamp,
            entry=_collapse(reading.entry),
            finish=_collapse(reading.finish),
            state=None,
            nodes=nodes,
            edges=edges,
            runtime=runtime.runtime,
        )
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
        # the whole subgraph set here, each left unexpanded as `compiled-only` (a child is never
        # extracted compiled-only, DEC-39 §3.4), and every `checkpointer=False` child is invisible
        # (DEC-36). The binding record, when there is one, is graph-scoped and comes first (§8).
        disclosures=in_disclosure_order(
            (
                *runtime.binding.disclosures,
                *unexpanded_mount_disclosures(
                    (
                        UnexpandedMount(parent, UnexpandedReason.COMPILED_ONLY)
                        for parent in discovery.parents
                    ),
                    top=LevelReads(
                        performed=discovery.reads,
                        discovered=frozenset(discovery.parents),
                        discovered_by=discovery.read,
                        unseen=discovery.unseen,
                    ),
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
        # No node of this path carries a `subgraph` (a child is never extracted compiled-only,
        # DEC-39 §3.4), so §3's carrier condition rejects every `projection` here.
        contract, rejected = settle_projection(
            node_id,
            resolved.contract,
            resolved.resolution.surfaces.get("projection"),
            carries_subgraph=False,
        )
        members = {slot: contract.slot_value(slot) for slot in contract.declared_slots()}
        # The empty case is unreachable while §4's D-011 defaults fill `pure`/`effect` for every
        # node, and it is kept because that is a property of the *chain*, not of this loop: an
        # empty `Annotations` object is not the same document as no annotations at all (§6.3).
        if members:  # pragma: no branch
            contracts[node_id] = Annotations.model_validate(members)
        warnings.extend(resolved.warnings)
        warnings.extend(rejected)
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
    boundary refusal uses, which reads that type's namespace by iterating it, never by a
    hashing lookup (``tests/never_invokes_audit.md``, EX-27's residue 3, closed by EX-30).
    Since EX-28 the gate declines every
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


def _safe_node_id(name: str, prefix: tuple[str, ...] = ()) -> str | None:
    """A source name as an IR node id, or ``None`` when the §5 grammar admits none.

    ``prefix`` is the carrier's segments where the name is an expanded child's node.

    Total where :func:`gebra.extraction.builder._node_id` refuses, and deliberately so: every
    caller here is either a diagnostic (the cross-check, provenance) or a drawn reference the
    §2 error posture keeps inside the IR as a warning. Refusing an extraction over a name the
    §3 pass already accepted would be the compiled level overruling the builder, which §4.3
    rule 1 forbids.
    """
    try:
        return join_node_id((*prefix, escape_segment(name)))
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
