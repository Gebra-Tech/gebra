"""What a hook on an author's class does to an extraction, one interpreter to a case (DEC-51).

A type check asks the hooks of the subclasses of the class it names, and ``abc`` keeps the answer
for the process (DEC-51 §3.5): the cases of :mod:`tests.sample_workflows.class_hooks` each run in a
child of their own, and this module reads what each one printed.

* **A hook that raises for a child's type** and not for the root's leaves ``gebra.extract()`` as
  raised, asked by the check made of every fragment child (§3.3): both forms of hook, in every kind
  of frame. One that raises for every type is met at the dispatch, before any fragment is walked.
* **A hook that answers** has the child it answers for disclosed as a graph read as one node, and
  moves no byte the version is computed over (§3.5).
  The other class checks a newly read object meets — whether a node is a ``RunnableLambda``, whether
  what a passthrough holds or a lambda's body names is a ``Runnable`` — ask a hook the same way.
* **A hook on a subclass of the assign's or the each's composite base** is asked about an object no
  kind names on pydantic 2.11 alone (§3.6), as is one on a subclass of a tool's, a prompt template's
  or a language model's base. The suite's own environments run later lines, where neither form is
  asked; the case asserts what each line gives, so it says the same thing where it is run under
  2.11. One that answers is asked there too, and is not believed: the two composite bases name an
  object by its type.
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Final

import pytest
from pydantic.version import VERSION as PYDANTIC_VERSION

import gebra
from tests.sample_workflows.class_hooks import CASES, FORMS, FRAMES

ROOT: Final = Path(__file__).resolve().parents[2]

_EMIT_FRAME: Final = "extraction/lcel.py:_emit_frame"
_WALK: Final = "extraction/contracts.py:walk"
_FOLLOWABLE: Final = "extraction/contracts.py:_followable"
_CONSIDER: Final = "extraction/lcel.py:consider"
_DIGESTS: Final = "extraction/digests.py:digests_for"
_FOREIGN_COMPOSITE: Final = "extraction/lcel.py:_warn_foreign_composite"
_CLASSIFY: Final = "extraction/dispatch.py:classify"

#: Whether this environment's pydantic asks an author's hook when an ``isinstance`` names a pydantic
#: class and the object is a model of another: 2.11 does, and no later line tested.
ASKS_ON_A_MISS: Final = tuple(int(part) for part in PYDANTIC_VERSION.split(".")[:2]) < (2, 12)


def _run(name: str) -> dict[str, Any]:
    done = subprocess.run(
        [sys.executable, "-m", "tests.sample_workflows.class_hooks", name],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        return {"case": name, "failed": done.stderr}
    printed: dict[str, Any] = json.loads(done.stdout)
    return printed


@pytest.fixture(scope="module")
def outcomes() -> Mapping[str, dict[str, Any]]:
    """Every case, run once, each in its own interpreter."""
    with ThreadPoolExecutor(max_workers=8) as pool:
        return dict(zip(CASES, pool.map(_run, CASES), strict=True))


@pytest.mark.parametrize("name", list(CASES))
def test_a_case_runs_to_its_end_and_no_body_runs(
    name: str, outcomes: Mapping[str, dict[str, Any]]
) -> None:
    outcome = outcomes[name]
    assert "failed" not in outcome, outcome["failed"]
    assert outcome["case"] == name
    assert outcome["ran"] == []
    # A hook extraction asked nothing is live: called by itself after it, it records.
    assert outcome["live"] is True


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("frame", list(FRAMES))
def test_a_hook_that_raises_for_a_childs_type_leaves_as_raised(
    frame: str, form: str, outcomes: Mapping[str, dict[str, Any]]
) -> None:
    """DEC-51 §3.3, §5 rows 14 and 27 (b): the instance made before the extraction is what leaves
    it, asked for once, about the child's type, by the check the walk makes of every child."""
    outcome = outcomes[f"raises-for-a-child-{frame}-{form}"]
    assert outcome["outcome"] == "raised"
    assert outcome["the_armed_instance"] is True
    assert outcome["asked"] == [["ForeignRunnable", _EMIT_FRAME]]


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("place", ["root", "step"])
@pytest.mark.parametrize("frame", ["assign", "each"])
def test_a_hook_the_contract_walk_asks_leaves_as_raised_beneath_a_frame_too(
    frame: str, place: str, form: str, outcomes: Mapping[str, dict[str, Any]]
) -> None:
    """DEC-51 §3.1, §3.3: ANNOTATION-API-SPEC §6's walk asks of each node whether it is a
    ``RunnableLambda``, and so asks a hook on an author's subclass of that class about the node's
    type — on every release for a chain's step, and for what an ``assign`` or an ``each`` holds now
    that it is a node."""
    outcome = outcomes[f"raises-in-the-walk-{frame}-{place}-{form}"]
    assert outcome["outcome"] == "raised"
    assert outcome["the_armed_instance"] is True
    assert outcome["asked"] == [["ForeignRunnable", _WALK]]


#: Where a hook on an author's ``Runnable`` subclass is asked of an object that is none.
_ASKED_OF_A_HELD_OBJECT: Final[dict[str, str]] = {
    "passthrough-root": _FOLLOWABLE,
    "passthrough-in-an-assign": _FOLLOWABLE,
    "lambda-in-an-assign": _CONSIDER,
}


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("where", list(_ASKED_OF_A_HELD_OBJECT))
def test_a_hook_asked_of_what_an_object_holds_leaves_as_raised(
    where: str, form: str, outcomes: Mapping[str, dict[str, Any]]
) -> None:
    """DEC-51 §3.3: whether a callable a passthrough holds is a ``Runnable`` is asked by the
    contract walk, and whether an object a lambda's body names is one, by the fragment walk."""
    outcome = outcomes[f"raises-for-a-held-object-{where}-{form}"]
    assert outcome["outcome"] == "raised"
    assert outcome["the_armed_instance"] is True
    assert outcome["asked"] == [["ForeignCallable", _ASKED_OF_A_HELD_OBJECT[where]]]


_HELD_IN_A_STEP: Final = ["%seq[0]", "%seq[1]", "%seq[1]/%assign[held]"]


@pytest.mark.parametrize(
    ("case", "nodes"),
    [
        ("raises-in-the-walk-assign-root", ["%assign[held]"]),
        ("raises-in-the-walk-assign-step", _HELD_IN_A_STEP),
        ("raises-in-the-walk-each-root", ["%each[0]"]),
        ("raises-in-the-walk-each-step", ["%seq[0]", "%seq[1]", "%seq[1]/%each[0]"]),
        ("raises-for-a-held-object-passthrough-root", ["%leaf[0]"]),
        ("raises-for-a-held-object-passthrough-in-an-assign", _HELD_IN_A_STEP),
        ("raises-for-a-held-object-lambda-in-an-assign", _HELD_IN_A_STEP),
    ],
)
def test_the_same_workflows_under_no_hook_give_their_documents(case: str, nodes: list[str]) -> None:
    """The twins of the two tests above, in a process that holds no hooking class."""
    envelope = gebra.extract(CASES[f"{case}-subclasshook"].build())
    assert [node.id for node in envelope.ir.nodes] == nodes


#: The bases the contract walk and the digests ask each node's object about, and which asks.
_ASKED_OF_A_BASE: Final[dict[str, str]] = {"tool": _WALK, "prompt": _DIGESTS, "model": _DIGESTS}


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("base", list(_ASKED_OF_A_BASE))
def test_a_hook_on_a_tools_a_prompts_or_a_models_base_is_asked_on_pydantic_2_11_alone(
    base: str, form: str, outcomes: Mapping[str, dict[str, Any]]
) -> None:
    """DEC-51 §3.1, §3.6: the other class checks an assign's branch meets. On 2.11 each asks an
    author's subclass of its base about a pydantic model, and a hook that raises leaves as raised;
    a later line asks none."""
    outcome = outcomes[f"raises-on-{base}-in-an-assign-{form}"]
    if ASKS_ON_A_MISS:
        assert outcome["outcome"] == "raised"
        assert outcome["the_armed_instance"] is True
        assert outcome["asked"] == [["ForeignModel", _ASKED_OF_A_BASE[base]]]
        return
    assert outcome["asked"] == []
    assert outcome["outcome"] == "document"
    assert outcome["nodes"] == ["%seq[0]", "%seq[1]", "%seq[1]/%assign[held]"]


@pytest.mark.parametrize("frame", list(FRAMES))
def test_the_same_child_under_no_hook_is_a_node_of_its_frame(frame: str) -> None:
    """The twin of the test above, in a process that holds no hooking class."""
    build, child = FRAMES[frame]
    envelope = gebra.extract(build())
    assert child in [node.id for node in envelope.ir.nodes]
    assert envelope.disclosures == ()


@pytest.mark.parametrize("form", list(FORMS))
def test_a_hook_that_raises_for_every_type_is_met_at_the_dispatch(
    form: str, outcomes: Mapping[str, dict[str, Any]]
) -> None:
    """The control: the root's own type is asked about first, before any fragment is walked, so
    only a hook that tells the two types apart reaches the check of a child."""
    outcome = outcomes[f"raises-for-every-type-{form}"]
    assert outcome["outcome"] == "raised"
    assert outcome["the_armed_instance"] is True
    assert outcome["asked"] == [["RunnableSequence", _CLASSIFY]]


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize(
    ("frame", "nodes"), [("seq", ["%seq[0]", "%seq[1]"]), ("assign", ["%assign[held]"])]
)
def test_a_hook_that_answers_writes_a_disclosure_and_moves_no_version(
    frame: str, nodes: list[str], form: str, outcomes: Mapping[str, dict[str, Any]]
) -> None:
    """DEC-51 §3.5, §5 row 15: the check takes the answer it is given, so a prompt template the
    hook calls a ``Pregel`` is disclosed as a graph read as one node. The document is the one a hook
    that declines leaves, and the one a process with no hook gives."""
    answers = outcomes[f"answers-for-a-prompt-{frame}-{form}"]
    declines = outcomes[f"declines-for-a-prompt-{frame}-{form}"]
    unhooked = gebra.extract(CASES[f"declines-for-a-prompt-{frame}-{form}"].build())

    for outcome in (answers, declines):
        assert outcome["outcome"] == "document"
        assert outcome["asked"] == [["ChatPromptTemplate", _EMIT_FRAME]]
        assert outcome["nodes"] == nodes == [node.id for node in unhooked.ir.nodes]
        assert outcome["version"] == unhooked.graph_version()
    assert answers["disclosed"] == [["subgraph-read-as-one-node", nodes[0]]]
    assert declines["disclosed"] == []


#: A composite a hook calls a graph: the ids of its document, its own, and its class.
_ANSWERED_COMPOSITES: Final[dict[str, tuple[list[str], str, str]]] = {
    "a-chain-in-an-assign": (
        ["%assign[held]", "%assign[held]/%seq[0]", "%assign[held]/%seq[1]"],
        "%assign[held]",
        "RunnableSequence",
    ),
    "an-assign-in-a-chain": (
        ["%seq[0]", "%seq[1]", "%seq[1]/%assign[held]"],
        "%seq[1]",
        "RunnableAssign",
    ),
}


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("composite", list(_ANSWERED_COMPOSITES))
def test_a_composite_a_hook_calls_a_graph_is_disclosed_and_its_children_are_nodes(
    composite: str, form: str, outcomes: Mapping[str, dict[str, Any]]
) -> None:
    """Pinned as the tree gives it (open note PD-129). The check is made of every child, one that a
    kind names included: a hook that answers for a composite's type has it disclosed as a graph read
    as one node, and what it holds is in the document beside the disclosure. The document is the one
    a process with no hook gives."""
    nodes, disclosed, asked = _ANSWERED_COMPOSITES[composite]
    outcome = outcomes[f"answers-for-{composite}-{form}"]
    unhooked = gebra.extract(CASES[f"answers-for-{composite}-{form}"].build())

    assert outcome["outcome"] == "document"
    assert outcome["asked"] == [[asked, _EMIT_FRAME]]
    assert outcome["nodes"] == nodes == [node.id for node in unhooked.ir.nodes]
    assert outcome["disclosed"] == [["subgraph-read-as-one-node", disclosed]]
    assert outcome["version"] == unhooked.graph_version()


@pytest.mark.parametrize("form", list(FORMS))
def test_the_admission_of_a_leaf_asks_no_hook(
    form: str, outcomes: Mapping[str, dict[str, Any]]
) -> None:
    """INTROSPECTION-SPEC §2 row 3: that an object is a leaf, and of no composite base, is read
    by identity off the MRO of its type. An ``issubclass`` against ``RunnableLambda``, which is no
    pydantic model, would ask a hook on an author's subclass of it. The first to ask one about the
    leaf's type is the contract walk, which asks it of every node."""
    outcome = outcomes[f"raises-for-a-leaf-{form}"]
    assert outcome["outcome"] == "raised"
    assert outcome["the_armed_instance"] is True
    assert outcome["asked"] == [["ChatPromptTemplate", _WALK]]


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("place", ["root", "step"])
@pytest.mark.parametrize("base", ["assign", "each"])
def test_a_hook_on_a_composite_bases_subclass_is_asked_on_pydantic_2_11_alone(
    base: str, place: str, form: str, outcomes: Mapping[str, dict[str, Any]]
) -> None:
    """DEC-51 §3.3 and §3.6, §5 row 27 (a): an object no kind names is asked whether it is of the
    assign's or the each's base. Pydantic 2.11 runs ``abc``'s check for that, of an object that is a
    pydantic model, and the check asks an author's subclass of the base: a hook that raises there
    leaves as raised. A later line asks no hook: the object is refused at the root with its class
    named, and is a plain node in a chain."""
    outcome = outcomes[f"raises-on-{base}-{place}-{form}"]
    if ASKS_ON_A_MISS:
        assert outcome["outcome"] == "raised"
        assert outcome["the_armed_instance"] is True
        assert outcome["asked"] == [["ForeignModel", _FOREIGN_COMPOSITE]]
        return
    assert outcome["asked"] == []
    _is_an_object_no_kind_names(outcome, place)


@pytest.mark.parametrize("form", list(FORMS))
@pytest.mark.parametrize("place", ["root", "step"])
@pytest.mark.parametrize("base", ["assign", "each"])
def test_a_hook_on_a_composite_bases_subclass_names_no_object(
    base: str, place: str, form: str, outcomes: Mapping[str, dict[str, Any]]
) -> None:
    """INTROSPECTION-SPEC §2 row 3 names a *subclass* of either base by its kind. A hook that
    answers for a type that is none is asked on 2.11, once, and changes nothing: the outcome is the
    one of a line that asks no hook."""
    outcome = outcomes[f"answers-on-{base}-{place}-{form}"]
    assert outcome["asked"] == ([["ForeignModel", _FOREIGN_COMPOSITE]] if ASKS_ON_A_MISS else [])
    _is_an_object_no_kind_names(outcome, place)


def _is_an_object_no_kind_names(outcome: Mapping[str, Any], place: str) -> None:
    if place == "root":
        assert outcome["outcome"] == "refused"
        assert outcome["reason"] == "construct-not-carried"
        assert outcome["of"].endswith(":ForeignModel")
    else:
        assert outcome["outcome"] == "document"
        assert outcome["nodes"] == ["%seq[0]", "%seq[1]"]
        assert outcome["disclosed"] == []
        assert outcome["constructs"] == []
