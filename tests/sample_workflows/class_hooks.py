"""Hooks an author's class answers for a type check, one case to a process (DEC-51 §3.3, §3.5).

Extraction asks of every fragment child whether it is a ``Pregel`` (INTROSPECTION-SPEC §5 rule 3),
and of an object no §5.2 kind names whether it is of a composite base's family. Such a check asks
the hooks of the *subclasses* of the class it names: an author's ``__subclasshook__``, or a
``__subclasscheck__`` on an author's metaclass. ``abc`` keeps each answer for the process, so a hook
is asked about a type once, and only by the first check that gets that far: a case is worth
something in a process of its own alone, which is why this module is run and not imported::

    python -m tests.sample_workflows.class_hooks CASE [CASE …]

runs the first case it is given and prints one JSON object on one line. Without a case it prints the
names of :data:`CASES`. Importing it makes no hooking class: one is made by the case, before its
workflow, held in :data:`HELD` — a class nothing holds is collected at a moment the interpreter
chooses — and answers as if it had no hook until the workflow is built.

Every body raises, and records in ``sentinel_graph.TRIPPED``.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Final

from langchain_core.language_models import BaseLanguageModel
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.prompts import BasePromptTemplate, ChatPromptTemplate
from langchain_core.runnables import (
    Runnable,
    RunnableBranch,
    RunnableLambda,
    RunnableParallel,
    RunnablePassthrough,
    RunnableSequence,
    RunnableSerializable,
)
from langchain_core.runnables.base import RunnableBinding, RunnableEach, RunnableEachBase
from langchain_core.runnables.passthrough import RunnableAssign
from langchain_core.tools import BaseTool
from langgraph.pregel import Pregel

import gebra
from gebra.extraction import ExtractionError
from tests.sample_workflows import sentinel_graph
from tests.sample_workflows.sentinel_reads import AuthorReadError, asker, body


class ForeignRunnable(Runnable[Any, Any]):
    """An author's ``Runnable`` of no composite base and no leaf family: no §5.2 kind names it."""

    def invoke(self, input: Any, config: Any = None, **kwargs: Any) -> Any:
        return body(input)


class ForeignModel(RunnableSerializable[Any, Any]):
    """The same as a pydantic model. Pydantic 2.11 answers for an object that is none by itself, and
    asks ``abc`` — and so a hook — about one that is."""

    def invoke(self, input: Any, config: Any = None, **kwargs: Any) -> Any:
        return body(input)


class ForeignCallable:
    """A callable object of an author's, no ``Runnable``: what a passthrough can hold."""

    def __call__(self, value: Any) -> Any:
        return body(value)


#: The object a lambda's body names, for the ``lambda`` frame below.
NAMED: Final = ForeignRunnable()


def names_the_child(value: Any) -> Any:
    return body((NAMED, value))


#: An object a lambda's body names that is no ``Runnable``, and so no child.
NAMED_CALLABLE: Final = ForeignCallable()


def names_a_callable(value: Any) -> Any:
    return body((NAMED_CALLABLE, value))


# ── the hook ─────────────────────────────────────────────────────────────────────────────


class _Armed:
    """What a hook does once the workflow is built: which types it answers for, and with what."""

    on: bool = False
    #: The types the hook acts on, or ``None`` for every type.
    about: tuple[type, ...] | None = None
    #: What it raises; ``None`` for a hook that answers.
    error: BaseException | None = None
    #: What an answering hook says of those types.
    answer: Any = NotImplemented


ARMED: Final = _Armed()

#: Every question a hook was asked while armed, of a type it acts on: (the type, the asker).
ASKED: Final[list[tuple[str, str]]] = []

#: The hooking classes, held for the life of the process.
HELD: Final[set[type]] = set()


def _hook(candidate: type) -> Any:
    """What either form of hook does when it is asked about ``candidate``."""
    if not ARMED.on or (ARMED.about is not None and candidate not in ARMED.about):
        return NotImplemented
    ASKED.append((candidate.__name__, asker()))
    if ARMED.error is not None:
        raise ARMED.error
    return ARMED.answer


def _subclasshook(base: type) -> type:
    """An author's subclass of ``base`` that defines ``__subclasshook__``."""

    def __subclasshook__(cls: type, candidate: type) -> Any:
        return _hook(candidate)

    return type(base)(
        f"HookOn{base.__name__}", (base,), {"__subclasshook__": classmethod(__subclasshook__)}
    )


def _subclasscheck(base: type) -> type:
    """An author's subclass of ``base`` whose metaclass defines ``__subclasscheck__``."""
    metaclass: Any = type(base)

    class Checking(metaclass):  # type: ignore[misc]
        def __subclasscheck__(cls, candidate: type) -> Any:
            answer = _hook(candidate)
            return super().__subclasscheck__(candidate) if answer is NotImplemented else answer

    made: type = Checking(f"CheckOn{base.__name__}", (base,), {})
    return made


#: The two forms a hook has, by the name of the method.
FORMS: Final[dict[str, Callable[[type], type]]] = {
    "subclasshook": _subclasshook,
    "subclasscheck": _subclasscheck,
}


@contextmanager
def _armed() -> Iterator[None]:
    ARMED.on = True
    try:
        yield
    finally:
        ARMED.on = False


# ── the frames a child stands in ─────────────────────────────────────────────────────────


def _step(child: Any) -> Any:
    return RunnableLambda(body) | child


def _in_assign(child: Any) -> Any:
    return RunnablePassthrough.assign(held=child)


def _model() -> Any:
    return FakeListChatModel(responses=["x"])


def _prompt() -> Any:
    return ChatPromptTemplate.from_messages([("human", "{question}")])


#: Every kind of frame with one :class:`ForeignRunnable` as a child, and the child's node id.
FRAMES: Final[dict[str, tuple[Callable[[], Any], str]]] = {
    "seq": (lambda: _step(ForeignRunnable()), "%seq[1]"),
    "map": (lambda: RunnableParallel(held=ForeignRunnable()), "%map[held]"),
    "branch": (
        lambda: RunnableBranch((body, ForeignRunnable()), RunnableLambda(body)),
        "%branch[0]",
    ),
    "lambda": (lambda: RunnableLambda(names_the_child), "%lambda[0]"),
    "retry": (lambda: ForeignRunnable().with_retry(), "%retry[0]"),
    "fallback": (
        lambda: ForeignRunnable().with_fallbacks([RunnableLambda(body)]),
        "%fallback[0]",
    ),
    "bind": (lambda: RunnableBinding(bound=ForeignRunnable()), "%bind[0]"),
    "assign": (lambda: RunnablePassthrough.assign(held=ForeignRunnable()), "%assign[held]"),
    "each": (lambda: RunnableEach(bound=ForeignRunnable()), "%each[0]"),
}


# ── the cases ────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class HookCase:
    """One hook, one workflow, and what the hook does of which types.

    Attributes:
        on: The class whose author's subclass holds the hook.
        form: Which of :data:`FORMS` it is.
        build: Builds the workflow, once the hooking class is made.
        about: The types the hook acts on, or ``None`` for every type.
        answers: What it says of them; a hook with none raises.
    """

    on: type
    form: str
    build: Callable[[], Any]
    about: tuple[type, ...] | None
    answers: Any = None


CASES: Final[dict[str, HookCase]] = {
    # A hook of either form that raises for a child's type alone, in every kind of frame.
    **{
        f"raises-for-a-child-{frame}-{form}": HookCase(Pregel, form, build, (ForeignRunnable,))
        for form in FORMS
        for frame, (build, _) in FRAMES.items()
    },
    # The control: one that raises for every type is met at the dispatch, by the root's own.
    **{
        f"raises-for-every-type-{form}": HookCase(Pregel, form, FRAMES["seq"][0], None)
        for form in FORMS
    },
    # One that answers for a prompt's type, in a chain and in an assign; and one that says nothing.
    **{
        f"{word}-for-a-prompt-{frame}-{form}": HookCase(
            Pregel, form, build, (ChatPromptTemplate,), answer
        )
        for word, answer in (("answers", True), ("declines", NotImplemented))
        for form in FORMS
        for frame, build in (
            ("seq", lambda: _prompt() | _model()),
            ("assign", lambda: RunnablePassthrough.assign(held=_prompt())),
        )
    },
    # One that answers for the type of a composite, which stands as a child and has children.
    **{
        f"answers-for-{name}-{form}": HookCase(Pregel, form, build, (about,), True)
        for form in FORMS
        for name, about, build in (
            (
                "a-chain-in-an-assign",
                RunnableSequence,
                lambda: _in_assign(RunnableLambda(body) | RunnableLambda(body)),
            ),
            (
                "an-assign-in-a-chain",
                RunnableAssign,
                lambda: _step(_in_assign(RunnableLambda(body))),
            ),
        )
    },
    # A hook on a ``RunnableLambda`` subclass, asked by the contract walk about each node it reads.
    **{
        f"raises-in-the-walk-{frame}-{place}-{form}": HookCase(
            RunnableLambda, form, build, (ForeignRunnable,)
        )
        for form in FORMS
        for frame, place, build in (
            ("assign", "root", lambda: _in_assign(ForeignRunnable())),
            ("assign", "step", lambda: _step(_in_assign(ForeignRunnable()))),
            ("each", "root", lambda: RunnableEach(bound=ForeignRunnable())),
            ("each", "step", lambda: _step(RunnableEach(bound=ForeignRunnable()))),
        )
    },
    # One on a ``Runnable`` subclass, asked of what a passthrough holds and a lambda's body names.
    **{
        f"raises-for-a-held-object-{where}-{form}": HookCase(
            Runnable, form, build, (ForeignCallable,)
        )
        for form in FORMS
        for where, build in (
            ("passthrough-root", lambda: RunnablePassthrough(ForeignCallable())),
            (
                "passthrough-in-an-assign",
                lambda: _step(_in_assign(RunnablePassthrough(ForeignCallable()))),
            ),
            (
                "lambda-in-an-assign",
                lambda: _step(_in_assign(RunnableLambda(names_a_callable))),
            ),
        )
    },
    # One on a subclass of each base the contract walk and the digests ask a pydantic model about.
    **{
        f"raises-on-{name}-in-an-assign-{form}": HookCase(
            base, form, lambda: _step(_in_assign(ForeignModel())), (ForeignModel,)
        )
        for name, base in (
            ("tool", BaseTool),
            ("prompt", BasePromptTemplate),
            ("model", BaseLanguageModel),
        )
        for form in FORMS
    },
    # One on a subclass of a composite base that is no pydantic model, about a leaf's type.
    **{
        f"raises-for-a-leaf-{form}": HookCase(RunnableLambda, form, _prompt, (ChatPromptTemplate,))
        for form in FORMS
    },
    # The two composite bases of ``ir_version`` 1.2, asked about an object no kind names.
    **{
        f"{word}-on-{name}-{place}-{form}": HookCase(base, form, build, (ForeignModel,), answer)
        for word, answer in (("raises", None), ("answers", True))
        for name, base in (("assign", RunnableAssign), ("each", RunnableEachBase))
        for form in FORMS
        for place, build in (
            ("root", lambda: ForeignModel()),
            ("step", lambda: _step(ForeignModel())),
        )
    },
}


def _is_live(case: HookCase, hooked: Any) -> bool:
    """Whether the hook, called by itself, records what it is asked: the control of a case in which
    extraction asked it nothing."""
    hook = hooked.__subclasshook__ if case.form == "subclasshook" else hooked.__subclasscheck__
    before = len(ASKED)
    with _armed():
        try:
            hook(case.about[0] if case.about else object)
        except AuthorReadError:
            pass
    return len(ASKED) > before


def run(name: str) -> dict[str, Any]:
    """Run one case in this process, and say what came of it."""
    case = CASES[name]
    hooked = FORMS[case.form](case.on)
    HELD.add(hooked)
    workflow = case.build()
    ARMED.about = case.about
    ARMED.error = AuthorReadError("a class hook") if case.answers is None else None
    ARMED.answer = case.answers

    out: dict[str, Any] = {"case": name, "outcome": "document"}
    try:
        with _armed():
            envelope = gebra.extract(workflow)
    except ExtractionError as refused:
        out |= {"outcome": "refused", "reason": refused.reason.value, "of": refused.object_type}
    except AuthorReadError as error:
        out |= {"outcome": "raised", "the_armed_instance": error is ARMED.error}
    else:
        out["nodes"] = [node.id for node in envelope.ir.nodes]
        out["constructs"] = [
            str(one.detail["construct"]) for one in envelope.warnings if "construct" in one.detail
        ]
        out["disclosed"] = [[one.code.value, one.node] for one in envelope.disclosures]
        out["version"] = envelope.graph_version()
    out["asked"] = [list(question) for question in ASKED]
    out["live"] = bool(ASKED) or _is_live(case, hooked)
    out["ran"] = list(sentinel_graph.TRIPPED)
    return out


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1]) if len(sys.argv) > 1 else sorted(CASES)))
