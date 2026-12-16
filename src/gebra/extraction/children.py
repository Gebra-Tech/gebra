"""Subgraph child expansion — a mounted compiled graph as its carrier's ``subgraph`` (IR 1.2).

Normative authority: INTROSPECTION-SPEC §3 row (iv) and §4.1's subgraph bullet (which mounts are
expanded, by which reads, and what is left unexpanded), §2 (the termination rule) and §8 (the
disclosure, and "A record about a child level"); IR-SPEC §3.8, §4.2 and §5.1 (the subdocument, its
level, and full-path ids) — as DEC-39 ratified them, with DEC-48 §3.1–§3.6 and DEC-49 §3 on a
child level's ``checkpointer``, binding, provenance record, records and ``runtime``. All under the
§1 never-invokes discipline.

**What is expanded.** A node whose bound object is a ``langgraph.pregel.Pregel`` instance whose
own instance dictionary holds a ``StateGraph`` ``builder``. The child is a document of its own
level: its ids, edges, ``entry``/``finish``, Σ and contracts are read off that builder by the rules
the top level is read by (:func:`gebra.extraction.builder._read`), every id written as a full path
under the carrier's, and its gates, its ``checkpointer`` and its own ``recursion_limit``
declaration become the level's ``runtime``. The carrier stays one vertex of its own level, with the
edges and the contract it has without the member, and no edge joins the two levels. A child's own
mounts are read the same way, to any depth.

**What is left unexpanded** is carried as the one node it is without the member and disclosed
with its reason (:class:`~gebra.extraction.disclosures.UnexpandedReason`): no such ``builder`` —
a ``Pregel`` without one, or a mount that is a ``PregelProtocol`` instance and no ``Pregel``
(``RemoteGraph``, another implementation of the protocol), which the direct-mount read's protocol
form finds for disclosure alone; a ``builder`` already on the path of levels being read, which
would not end; a ``checkpointer`` no value could be read for; or a reading of the child that
refused at the §3 boundary. On its own such a graph is refused; mounted, the refusal is the
child's, so the parent still extracts. Only a typed §2 refusal is caught
(:data:`_BOUNDARY_REFUSALS`) — every other exception the child's reading raises is this
extraction's, and propagates. A subgraph an expanded level's own discovery finds under a node
whose bound object is no ``PregelProtocol`` instance — reached from inside the node — is
disclosed ``reached-from-body`` (DEC-39 §3.4; DEC-48 §3.6).

**What is read, and how** (WA-07). This module never invokes, streams or draws the mounted
object; the one method of it that is called is LangGraph's own ``get_subgraphs()``, by the level's
discovery, and only where the object and every graph that getter would reach are LangGraph's own
stock objects (below). Its ``builder`` is read out of its instance dictionary, through the
descriptor
``Pregel``'s MRO carries and an iteration with an exact-``str`` key test, so no property,
``__getattr__`` or planted key answers for it. Its ``checkpointer`` is read next, as §4.1 reads a
top-level compiled object's, through the object's own attribute access, which a subclass of the
author's can answer with code of its own (INTROSPECTION-SPEC §1's residual); the value is
classified by identity alone, and one outside the domain is named as itself where it is a plain
number or string, else by its type. Then the builder is read as a top-level builder is, its own
mounts are expanded, and last come the surfaces §4.1 reads of a top-level compiled object: the two
interrupt lists, with the same residual; the builder's declared ``recursion_limit``, out of its
instance dictionary; the object's ``with_config`` binding, out of its own; and, with that residual
again, the builder's folded node defaults and the object's ``node_error_handler_map``, each by the
function that reads the top level's. Last, the level's own subgraph discovery, by the function
that makes the top level's (:func:`~gebra.extraction.compiled._discover_subgraphs`): the level and
each child its ``get_subgraphs()`` would reach are keyed first (INTROSPECTION-SPEC §1 rule 3's
order), the getter is called only where every one passes, the order's own read of each node's
``subgraphs`` is made where it withholds the getter and can be made, and nothing at a level the
key refuses by its type — a user subclass's getters and truth hooks are never reached.
``tests/extraction/test_child_tripwires.py`` arms these reads one and two levels down,
``tests/extraction/test_child_provenance_tripwires.py`` what the binding and provenance reads
reach, and ``tests/extraction/test_child_discovery.py`` the discovery and the protocol mount.

**What a level records beside the document** (DEC-48 §3.2). The binding never fills the level's
``recursion_limit``: it is compared with the declaration on the child's own builder — no enclosing
level's, and not the sidecar's — and corroborates it, conflicts with it or, with none, is
disclosed. It, the handler map, the folded defaults and the parents the level's discovery found
are provenance, one :class:`~gebra.extraction.envelope.CompiledSurfaces` for each level the
document carries, under its carrier's id in
:attr:`~gebra.extraction.envelope.ExtractedFrom.child_levels`; none is made of a mount left
unexpanded, and what one raises is the extraction's, as it is at the top level — but for the
getter's own exceptions, which the discovery catches and records as an unreadable getter, as at
the top level (DEC-48 §3.6).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, TypeAlias, cast

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import StateGraph

from gebra.annotations.runtime import describe_declared
from gebra.annotations.sidecar import SidecarReading
from gebra.extraction.builder import _mounts_compiled_graph, _mounts_protocol, _read, _Reading
from gebra.extraction.compiled import (
    CHECKPOINTER_OUTSIDE_DOMAIN,
    _discover_subgraphs,
    _error_handlers,
    _folded_defaults,
    _found_in_bodies,
    _read_interrupts,
)
from gebra.extraction.disclosures import (
    DIRECT_MOUNT_READ,
    LevelReads,
    UnexpandedMount,
    UnexpandedReason,
)
from gebra.extraction.envelope import CompiledSurfaces
from gebra.extraction.errors import ExtractionError, ExtractionErrorReason
from gebra.extraction.runtime import (
    _PREGEL_DICTIONARY,
    _instance_dictionary,
    _member,
    read_binding,
)
from gebra.extraction.runtime import read_builder_declaration as _read_declaration
from gebra.extraction.warnings import ExtractionWarning, ExtractionWarningCode, at_level
from gebra.ir.identity import split_node_id
from gebra.ir.models import Checkpointer, Runtime

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["CHECKPOINTER_OUTSIDE_DOMAIN", "ExpansionPath", "expand_mounts"]

#: The builders whose levels are being read, the root's first, each with the id of its level's
#: carrier (``None`` at the top). INTROSPECTION-SPEC §2 keys the walk on builder identity; the
#: builders themselves are held, so no identity is reused while the walk runs, and a re-entry is
#: found with ``is`` — a ``StateGraph`` subclass may define ``__eq__`` and ``__hash__``.
ExpansionPath: TypeAlias = "tuple[tuple[StateGraph[Any], str | None], ...]"

#: The typed §2 refusals a child's reading can end in (DEC-39 §3.4). The other reasons are about
#: the object handed to ``extract()`` or about the build, so one raised here is no refusal of the
#: child's and propagates.
_BOUNDARY_REFUSALS: Final = frozenset(
    {
        ExtractionErrorReason.EMPTY_NODE_SET,
        ExtractionErrorReason.CONSTRUCT_NOT_CARRIED,
        ExtractionErrorReason.UNREPRESENTABLE_NODE_ID,
        ExtractionErrorReason.LABEL_COLLISION,
    }
)

#: The refusals that stand at the node whose routing was being read (DEC-49 §3.6): a label with
#: no spelling, two that collide, a declaration held in a type this build does not read. A name
#: with no representable id — a routing target among them — stands at the child's level instead.
_REFUSED_AT_A_NODE: Final = frozenset(
    {ExtractionErrorReason.CONSTRUCT_NOT_CARRIED, ExtractionErrorReason.LABEL_COLLISION}
)

#: No value, told apart from ``None`` — which is a ``checkpointer`` value.
_NO_VALUE: Final = object()


def expand_mounts(reading: _Reading, *, sidecar: SidecarReading, path: ExpansionPath) -> None:
    """Expand each direct mount of one level that has been read (§3 row (iv); §4.1).

    Each child lands on ``reading`` — its subdocument and its provenance record under its carrier's
    id, its warnings after the level's own, its disclosures and unexpanded mounts beside the
    level's. Mounts are taken in the order of their ids.

    Args:
        reading: The level, every §3 row of it read.
        sidecar: The extraction's one sidecar reading; a child node's entry is keyed by its
            full path.
        path: The levels being read, this one last.
    """
    for node in sorted(reading.nodes, key=lambda read: read.node_id):
        bound = getattr(node.spec, "runnable", None)
        if _mounts_compiled_graph(bound):
            _expand(node.node_id, bound, reading, sidecar=sidecar, path=path)
        elif _mounts_protocol(bound):
            reading.unexpanded.append(
                UnexpandedMount(node.node_id, UnexpandedReason.NO_BUILDER, reading.carrier)
            )
    # Which of the level's nodes carry a `subgraph` is known only now: ANNOTATION-API-SPEC §3's
    # carrier condition is settled here, once per level (DEC-39 §3.5).
    reading.settle_carriers()


def _expand(
    carrier: str,
    mounted: object,
    reading: _Reading,
    *,
    sidecar: SidecarReading,
    path: ExpansionPath,
) -> None:
    """One mount: the child as ``carrier``'s ``subgraph``, or the reason it has none.

    The order is the ruled one: the ``builder``, the walk's path, then the ``checkpointer`` —
    read, and its domain tested, before anything inside the child is (DEC-48 §3.1), so a mount
    left unexpanded for one of the first three has no interior read.
    """
    builder = _mounted_builder(mounted)
    within = reading.carrier
    if builder is None:
        reading.unexpanded.append(UnexpandedMount(carrier, UnexpandedReason.NO_BUILDER, within))
        return
    for entered, level in path:
        if entered is builder:
            reading.unexpanded.append(
                UnexpandedMount(carrier, UnexpandedReason.RE_ENTERED, within, enclosing=level)
            )
            return
    checkpointer = _read_checkpointer(mounted, carrier)
    if checkpointer is None:
        reading.unexpanded.append(
            UnexpandedMount(carrier, UnexpandedReason.CHECKPOINTER_UNREADABLE, within)
        )
        return
    child = _Reading(carrier=carrier, prefix=split_node_id(carrier))
    try:
        _read(builder, child, workflow=mounted, sidecar=sidecar)
    except ExtractionError as refusal:
        if not _is_the_childs(refusal):
            raise
        reading.unexpanded.append(_refused(carrier, refusal, within=within, at=child.at))
        return
    # Past the catch: what a deeper mount refuses is caught at that mount, and what an author's
    # object raises there is no refusal of this child's.
    expand_mounts(child, sidecar=sidecar, path=(*path, (builder, carrier)))
    _adopt(reading, carrier, mounted, builder, child, checkpointer)


def _adopt(
    reading: _Reading,
    carrier: str,
    mounted: object,
    builder: StateGraph[Any],
    child: _Reading,
    checkpointer: _ChildCheckpointer,
) -> None:
    """A child that was read, taken into the level that mounts it.

    Its ``runtime`` is its own facts only (IR-SPEC §3.8): its gates over its own nodes, its
    ``checkpointer``, and the ``recursion_limit`` declared on its builder — the sidecar's
    ``[runtime]`` table is the top level's. A ``runtime`` that would hold none of the three is
    not written (DEC-48 §3.5).

    Its ``with_config`` binding, its handler map, its folded defaults and the parents its own
    discovery found go into the level's own provenance record, which every level taken in has,
    whatever the reads find (DEC-48 §3.2, §3.6); the discovery is made last, and a parent it
    found that is no direct mount of the level is disclosed ``reached-from-body``.
    """
    node_ids = tuple(sorted(node.node_id for node in child.nodes))
    interrupts, gate_warnings = _read_interrupts(mounted, node_ids, child.prefix)
    declaration = _read_declaration(builder, SidecarReading())
    limit = None if declaration.declared is None else declaration.declared.limit
    binding = read_binding(mounted, declaration.declared, carrier)
    runtime = (
        None
        if limit is None and interrupts is None and checkpointer.member is None
        else Runtime(recursion_limit=limit, interrupts=interrupts, checkpointer=checkpointer.member)
    )
    reading.subgraphs[carrier] = child.subgraph(runtime)
    folded = _folded_defaults(builder, child.prefix)
    handlers = _error_handlers(mounted, child.prefix)
    discovery = _discover_subgraphs(mounted, carrier)
    reading.child_levels[carrier] = CompiledSurfaces(
        subgraphs=discovery.parents,
        folded_defaults=folded,
        error_handlers=handlers,
        recursion_limit_binding=binding.record,
    )
    reading.child_levels.update(child.child_levels)
    reading.levels[carrier] = LevelReads(
        performed=(DIRECT_MOUNT_READ, *discovery.reads),
        discovered=frozenset(discovery.parents),
        discovered_by=discovery.read,
        unseen=discovery.unseen,
    )
    reading.levels.update(child.levels)
    found = _found_in_bodies(discovery.parents, child.subgraphs, child.unexpanded, carrier)
    reading.warnings.extend(
        (
            *checkpointer.warnings,
            *child.warnings,
            *_of_the_level(declaration.warnings, carrier),
            *_of_the_level(gate_warnings, carrier),
            *binding.warnings,
        )
    )
    reading.disclosures.extend((*binding.disclosures, *child.disclosures))
    reading.unexpanded.extend((*child.unexpanded, *found))


def _of_the_level(
    records: Sequence[ExtractionWarning], carrier: str
) -> tuple[ExtractionWarning, ...]:
    """Records whose subject is the child's level, each naming it (DEC-48 §3.3)."""
    return tuple(at_level(record, carrier) for record in records)


def _is_the_childs(refusal: ExtractionError) -> bool:
    """Whether a refusal met while a child was read is that reading's own (DEC-39 §3.4).

    It is in gebra's error, for one of the four reasons and in a plain message. One that a
    property of the author's raised may be of their own class, or hold a reason or a message of
    theirs; it is told by identity and type, so nothing of it runs, and it propagates.
    """
    return (
        type(refusal) is ExtractionError
        and all(type(name) is str for name in dict.keys(refusal.__dict__))
        and any(refusal.reason is reason for reason in _BOUNDARY_REFUSALS)
        and len(refusal.args) == 1
        and type(refusal.args[0]) is str
    )


def _refused(
    carrier: str, refusal: ExtractionError, *, within: str | None, at: str | None
) -> UnexpandedMount:
    """The ``child-refused`` record of a child whose own reading refused (§4.1).

    The construct is named by its full path where it has one — the node whose router or routing
    declaration was refused — and by the carrier's where it has none: a name with no
    representable id, the child's conditional entry, an empty node set (DEC-48 §3.6, DEC-49
    §3.6). ``at`` is the node whose routing was being read, so a refused *target* — which takes
    the carrier's path — can still say which node declares it.
    """
    at_the_node = at is not None and refusal.reason in _REFUSED_AT_A_NODE
    return UnexpandedMount(
        carrier,
        UnexpandedReason.CHILD_REFUSED,
        within,
        child_reason=refusal.reason.value,
        child_message=str(refusal),
        construct=at if at_the_node else carrier,
        declared_at=None if at_the_node else at,
    )


# ── The mounted object's own reads ───────────────────────────────────────────────────────


def _mounted_builder(mounted: object) -> StateGraph[Any] | None:
    """A mounted ``Pregel``'s ``StateGraph`` builder, or ``None`` — §3 row (iv)'s read.

    Out of the object's instance dictionary, through the descriptor ``Pregel``'s MRO carries: an
    object that only claims the class and is no ``Runnable``, the descriptor's owner at the pins,
    is refused by it and has no builder here; a ``Runnable`` that claims it is read as the mount
    check's ``isinstance`` admits it. Never ``vars()``,
    ``getattr`` or a hashing probe, so a property, a ``__getattr__`` or a planted key is reached
    by none of it; the value counts by its type alone.
    """
    namespace = _instance_dictionary(mounted, _PREGEL_DICTIONARY)
    held = None if namespace is None else _member(namespace, "builder")
    return cast("StateGraph[Any]", held) if issubclass(type(held), StateGraph) else None


@dataclass(frozen=True)
class _ChildCheckpointer:
    """A child's ``checkpointer`` as its level carries it (IR-SPEC §3.8; DEC-48 §3.1).

    Attributes:
        member: ``runtime.checkpointer``, or ``None`` for no member.
        warnings: The one ``unsupported-construct`` of a value outside the domain. Written only
            with the level, so a child that goes on to refuse carries no record of it.
    """

    member: Checkpointer | None = None
    warnings: tuple[ExtractionWarning, ...] = ()


def _read_checkpointer(mounted: object, carrier: str) -> _ChildCheckpointer | None:
    """A mounted child's ``checkpointer``, or ``None`` when the read finds no value.

    The read is §4.1's at the top level, a ``getattr``: a property or ``__getattr__`` of the
    author's subclass runs, one raising ``AttributeError`` is the no-value case, and any other
    exception propagates. The value is then told apart by identity alone — the three literals
    with ``is``, a saver among its type's unbound MRO — never by ``==``, ``in``, a truth test,
    ``isinstance`` or ``issubclass``, so nothing of the value runs.

    ``None`` is no member: the child inherits the saver its run is lent, so the enclosing level's
    slot is the fact. ``False`` is ``{present: false}``, and ``True`` and a saver of its own
    ``{present: true}``. A value outside that domain is no member either, with a warning.
    """
    value: object = getattr(mounted, "checkpointer", _NO_VALUE)
    if value is _NO_VALUE:
        return None
    if value is None:
        return _ChildCheckpointer()
    if value is False:
        return _ChildCheckpointer(Checkpointer(present=False))
    if value is True or any(
        held is BaseCheckpointSaver for held in type.__dict__["__mro__"].__get__(type(value))
    ):
        return _ChildCheckpointer(Checkpointer(present=True))
    return _ChildCheckpointer(warnings=(_outside_the_domain(value, carrier),))


def _outside_the_domain(value: object, carrier: str) -> ExtractionWarning:
    """The record of a child's ``checkpointer`` outside the substrate's domain (DEC-48 §3.1).

    The value is named by :func:`~gebra.annotations.runtime.describe_declared`, which runs
    nothing the value brings and gives what a report can carry (DEC-49 §3.1): a plain number or
    string as itself, anything else by its type.
    """
    named = describe_declared(value)
    why = (
        f"the mounted graph's checkpointer is {repr(named) if named is value else named}, which "
        "is outside the substrate's domain (None, True, False or a BaseCheckpointSaver), so this "
        "level's `runtime` carries no `checkpointer` member; at a child's level that absence "
        "reads as inheriting the saver its run is given — on a reading of LangGraph's source on "
        "the tested lines, never a run"
    )
    return at_level(
        ExtractionWarning(
            code=ExtractionWarningCode.UNSUPPORTED_CONSTRUCT,
            message=f"{CHECKPOINTER_OUTSIDE_DOMAIN}: {why}",
            detail={
                "construct": CHECKPOINTER_OUTSIDE_DOMAIN,
                "location": {"attribute": "checkpointer"},
                "why": why,
                "ir_partial": False,
                "value": named,
            },
        ),
        carrier,
    )
