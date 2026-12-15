"""The generated ``WorkflowIR`` the diff's property tests draw from.

:func:`diff_irs` was written for ``tests/diff/test_workflow_properties.py`` (card SD-05) and
moved here unchanged at card SD-15, so the ir 1.2 builders in
:mod:`tests.diff.documents_1_2` can draw from it without importing a test module mid-draw.

Pure data (WA-07): strategies build IR models.
"""

from __future__ import annotations

from typing import Final

from hypothesis import strategies as st

from gebra.ir.models import (
    Annotations,
    Checkpointer,
    ConditionalEdge,
    Interrupts,
    Node,
    NormalEdge,
    RecursionLimit,
    Runtime,
    SendEdge,
    StateField,
    WorkflowIR,
)
from tests.versioning.test_classify_properties import INTEGERS, NODE_IDS, TEXT, node_contracts

__all__ = ["CONDITIONS", "LABELS", "diff_irs"]

#: Deliberately tiny alphabets for guards and router labels: two independently drawn edges
#: should collide on a source, a condition and a label often enough that parallel routes,
#: ambiguous pairings and re-grouped routers are all reachable.
CONDITIONS: Final = st.sampled_from(["g", "h"])
LABELS: Final = st.sampled_from(["a", "b", "c"])


@st.composite
def diff_irs(draw: st.DrawFn) -> WorkflowIR:
    """A generated ``WorkflowIR`` shaped for *diffing*, not just for versioning.

    Wider than the SD-02 strategy in the three places this card's deltas have categories the
    version engine does not: several edges may share a source (so routers can be merged or
    split), Σ values carry reducers, and the empty-versus-absent pairs — ``annotations: {}``,
    ``runtime: {}``, ``state: {}`` against each one's absence — are all reachable, because
    canonicalization keeps them apart and so must the deltas.
    """
    ids = draw(st.lists(NODE_IDS, min_size=1, max_size=3, unique=True))
    contracts = st.none() | st.just(Annotations()) | node_contracts()
    nodes = tuple(Node(id=node_id, annotations=draw(contracts)) for node_id in ids)

    sources = st.sampled_from(ids)
    targets = st.sampled_from([*ids, "END"])
    edge = (
        st.builds(
            lambda source, to, condition: NormalEdge(
                kind="normal", **{"from": source}, to=to, condition=condition
            ),
            sources,
            targets,
            st.none() | CONDITIONS,
        )
        | st.builds(
            lambda source, to, condition: SendEdge(
                kind="send", **{"from": source}, to=to, condition=condition
            ),
            sources,
            targets,
            st.none() | CONDITIONS,
        )
        | st.builds(
            lambda source, condition, path_map: ConditionalEdge(
                kind="conditional", **{"from": source}, condition=condition, path_map=path_map
            ),
            sources,
            st.none() | CONDITIONS,
            st.dictionaries(LABELS, targets, max_size=3),
        )
    )
    edges = tuple(draw(st.lists(edge, max_size=4)))

    values = TEXT | st.builds(
        StateField,
        type=TEXT,
        reducer=st.none() | TEXT,
        optional=st.none() | st.booleans(),
    )
    state = draw(st.none() | st.dictionaries(TEXT, values, max_size=3))
    runtime = draw(
        st.none()
        | st.builds(
            Runtime,
            recursion_limit=st.none()
            | st.builds(RecursionLimit, value=INTEGERS, justification=TEXT),
            interrupts=st.none()
            | st.builds(Interrupts, before=st.lists(st.sampled_from(ids), max_size=2).map(tuple)),
            checkpointer=st.none() | st.builds(Checkpointer, present=st.booleans()),
        )
    )
    return WorkflowIR(
        ir_version="1.0",
        entry=draw(st.sampled_from(ids) | st.just(tuple(ids))),
        finish=draw(st.sampled_from(ids) | st.just(tuple(ids))),
        state=state,
        nodes=nodes,
        edges=edges,
        runtime=runtime,
    )
