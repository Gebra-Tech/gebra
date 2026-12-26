"""The stock binding-wrapper enumeration — INTROSPECTION-SPEC §7.4 (a) as amended by DEC-21.

Normative authority: INTROSPECTION-SPEC **§7.4 (a)** (ratified — DEC-15, amended — DEC-21,
2026-08-04), which locates a ``config_digest`` carrier "through any chain of ``RunnableBinding``
wrappers — including the enumerated STOCK langchain-core ``RunnableBinding`` subclasses admitted
by exact type (``_ChatModelBinding`` at the pinned substrate; enumeration per A1-D21; non-stock
subclasses stay declined per the DEC-20 stockness discipline)". The enumeration itself is the
research note's addendum **A1-D21**, verified at langchain-core 1.5.2.

**Why an enumeration rather than an ``issubclass`` check.** Every gate on the extraction path
matches composition classes by *exact type*, and that is a never-invokes posture rather than a
lookup strategy (DEC-20 / PD-025, and :data:`gebra.extraction.lcel.FRAGMENT_CLASSES` says so at
length): a ``RunnableBinding`` subclass can answer ``bound`` or ``kwargs`` with a property of its
own, and reading it would run that code inside ``gebra.extract()`` (§1 rule 3 admits no such
call). Widening the gate to *every* subclass would give that up. Widening it to a **named set of
substrate classes** does not: the same line DEC-19 draws for the drawing hazard and
:mod:`gebra.extraction.lcel`'s deps gate draw for theirs — LangChain's own attribute access on
LangChain's own objects is library work — applied to composition members.

**What the admission buys, said plainly.** ``BaseChatModel.bind()`` has answered with
``_ChatModelBinding`` since langchain-core 1.4.0, so before this admission
``prompt | model.bind(tools=…)`` was declined at the composition gate: the model got no node of
its own and therefore **no ``config_digest``** — the ``bind(tools=…)`` fingerprint gap DEC-21
closes. Two consequences, both ruled and neither incidental:

* a tool-bound model now carries a ``config_digest`` whose ``"bound"`` member reflects the tool
  overlay, so a tool-set edit moves ``graph_version`` the way a prompt edit does;
* the node set for such a workflow gains the model's node, which **moves ``graph_version``**.
  DEC-21 rules that movement deliberate and pre-release ("no consumers"), and it also closes an
  EX-17 finding: below core 1.4.0 ``bind()`` returns the stock class, which the gate already
  admitted, so the same authored workflow extracted to a *different node set* on different cells
  of the frozen VERSION-COMPAT §3 matrix. After this admission both ends agree.

**Version portability, and what happens when the substrate moves.** The table below is resolved
against the *installed* substrate: a name that is absent — as ``_ChatModelBinding`` is on every
langchain-core below 1.4.0 — contributes nothing, and the gate then behaves exactly as it did
before DEC-21 for the classes that do not exist there. A name that is present but is not a
``RunnableBinding`` subclass is likewise ignored: the fallback is always the conservative
direction (decline, warn, under-report), never an unchecked read. Drift is not left to that
silence, though — ``tests/extraction/test_stock.py`` re-derives the enumeration from the
installed substrate and fails if it disagrees with this table, which is A1-D21's own re-enumerate
instruction made executable.

**Never-invokes.** Resolving the table reads a module attribute and asks ``issubclass`` about two
*substrate* classes; the predicate below compares class objects with ``is`` and asks nothing of
them at all — no ``hash``, no ``==``, no ``repr``, so a caller-supplied metaclass never runs
(the reason :func:`gebra.extraction.digests.coerce` and
:func:`gebra.extraction.lcel.kind_of` spell their dispatches the same way). Importing this module
loads no module of the substrate that importing :mod:`gebra.extraction.digests` does not.

**The two ``ir_version`` 1.2 admissions** (DEC-40 §3.5; INTROSPECTION-SPEC §2 row 3, §5 rule 3)
live here beside the binding enumeration, because each is the same kind of thing — a named set of
substrate classes a gate compares against by identity, never ``isinstance``:

* :func:`is_leaf` — the seven categories the ``leaf`` token names at the root: three exact types
  and four base classes, the base found by identity among the unbound MRO of the object's type
  (``type.__dict__['__mro__'].__get__(type(obj))``), so nothing of the object itself is read and
  an object whose ``__class__`` claims a base its type does not have is not admitted;
* :func:`is_assign_mapper` — the one ``RunnableAssign`` mapper class the ``assign`` frame reads:
  ``RunnableParallel`` itself or its stock parametrization ``RunnableParallel[dict[str, Any]]``,
  the second taken by evaluating the subscription while the mapper under inspection is held.
"""

from __future__ import annotations

import importlib
from typing import Any, Final

from langchain_core.language_models import BaseLanguageModel
from langchain_core.output_parsers import BaseOutputParser
from langchain_core.prompts import BasePromptTemplate
from langchain_core.runnables import RunnableParallel
from langchain_core.runnables.base import RunnableBinding, RunnableGenerator
from langchain_core.runnables.passthrough import RunnablePassthrough, RunnablePick
from langchain_core.tools import BaseTool

__all__ = [
    "ADMITTED_BINDING_CLASSES",
    "LEAF_BASE_CLASSES",
    "LEAF_EXACT_CLASSES",
    "STOCK_BINDING_NAMES",
    "STOCK_BINDING_SUBCLASSES",
    "is_assign_mapper",
    "is_binding",
    "is_leaf",
]

#: A1-D21's enumeration, as ``(module, qualname)`` pairs — the spelling the addendum uses
#: (``langchain_core.language_models.chat_models:_ChatModelBinding``) and the one a re-enumeration
#: against a new substrate version compares against.
#:
#: **By name, not by walking ``__subclasses__()``.** A1-D21 gives the walk as the *drift probe*,
#: and a probe is not a gate: ``RunnableBinding.__subclasses__()`` also reports the pydantic
#: generic parametrizations (``RunnableBinding[LanguageModelInput, AIMessage]``, created on demand
#: by ``__class_getitem__`` and cached per process), so a gate built on it would admit classes
#: whose very existence depends on what else the process happened to import. Node ids and digests
#: are downstream of this gate; §7.4 (e) makes them a function of the source objects' values and
#: classes and of nothing else.
STOCK_BINDING_NAMES: Final[tuple[tuple[str, str], ...]] = (
    ("langchain_core.language_models.chat_models", "_ChatModelBinding"),
)


def _resolve(names: tuple[tuple[str, str], ...]) -> tuple[type, ...]:
    """The classes ``names`` denotes on the installed substrate, in table order.

    A name absent from this substrate is skipped rather than raising: the enumeration is pinned
    to langchain-core 1.5.2 (A1-D21) and the tested matrix reaches back to 1.1, where
    ``_ChatModelBinding`` does not exist and ``bind()`` answers with the stock class the gate
    already admits. An object that is present but is not a ``RunnableBinding`` subclass is
    skipped too — the conservative direction, since admitting it is what would read an unknown
    class's composition members.
    """
    resolved: list[type] = []
    for module_name, attribute in names:
        try:
            module = importlib.import_module(module_name)
        except ImportError:  # pragma: no cover - every tested cell ships the module
            continue
        candidate = getattr(module, attribute, None)
        if isinstance(candidate, type) and issubclass(candidate, RunnableBinding):
            resolved.append(candidate)
    return tuple(resolved)


#: :data:`STOCK_BINDING_NAMES` resolved against the installed substrate — empty on a
#: langchain-core that has none of them.
STOCK_BINDING_SUBCLASSES: Final[tuple[type, ...]] = _resolve(STOCK_BINDING_NAMES)

#: Every class §7.4 (a) admits as a binding wrapper: the stock ``RunnableBinding`` itself and the
#: enumerated stock subclasses. Matched by identity — see :func:`is_binding`.
ADMITTED_BINDING_CLASSES: Final[tuple[type, ...]] = (RunnableBinding, *STOCK_BINDING_SUBCLASSES)


def is_binding(holder: type) -> bool:
    """Whether ``holder`` **is** one of the §7.4 (a) admitted binding classes.

    Identity only, never ``==`` and never a ``dict`` lookup: both would run a caller-supplied
    metaclass's ``__eq__``/``__hash__`` on the way to a miss, which is foreign code inside
    ``gebra.extract()`` (§1 rule 3). ``holder`` is a *class* — callers pass ``type(obj)`` — so a
    subclass of an admitted class answers ``False``, which is the whole point of the gate.
    """
    return any(holder is admitted for admitted in ADMITTED_BINDING_CLASSES)


# ── the ``leaf`` and ``assign`` admissions (ir_version 1.2 — DEC-40 §3.5) ──────────────────

#: The three leaf categories admitted by **exact type** (DEC-40 §3.5; INTROSPECTION-SPEC §2 row
#: 3): a bare ``RunnablePassthrough``, ``RunnablePick`` or ``RunnableGenerator``. A subclass of
#: one is not admitted — a passthrough's ``func`` or a generator's function is an opaque body, and
#: a subclass could compose something of its own that this build does not read.
LEAF_EXACT_CLASSES: Final[tuple[type, ...]] = (
    RunnablePassthrough,
    RunnablePick,
    RunnableGenerator,
)

#: The four leaf categories admitted by **class membership** (DEC-40 §3.5): a prompt template, an
#: output parser, a language model or a tool — an instance of a class with one of these on its
#: MRO. ``BaseOutputParser`` is the admitted parser root as ruled; its
#: ``BaseGenerationOutputParser`` siblings outside it (``BaseLLMOutputParser`` subclasses that are
#: no ``BaseOutputParser``) stay refused at the root, a recorded exclusion (DEC-40 §3.11).
LEAF_BASE_CLASSES: Final[tuple[type, ...]] = (
    BasePromptTemplate,
    BaseOutputParser,
    BaseLanguageModel,
    BaseTool,
)

#: ``type``'s own ``__mro__`` descriptor. Read through it, a class's MRO is the tuple the
#: interpreter keeps for it — no metaclass ``__getattribute__``, no ``mro()`` override and nothing
#: of an instance is consulted (the read §3 takes of a manager class; INTROSPECTION-SPEC §2 row 3).
_MRO: Final = type.__dict__["__mro__"]


def is_leaf(holder: type) -> bool:
    """Whether ``holder`` names a ``leaf`` at the root — one of the seven admitted categories.

    ``holder`` is a *class* — callers pass ``type(obj)``, the built-in one-argument ``type``,
    never ``obj.__class__`` — and the answer is read without touching the object: an exact-type
    test against :data:`LEAF_EXACT_CLASSES`, then each class of ``holder``'s unbound MRO compared
    by identity against :data:`LEAF_BASE_CLASSES`. Never ``isinstance``, which on a miss reads the
    object's ``__class__`` through its own attribute access (and, under pydantic 2.11.x, its
    ``__pydantic_decorators__``), and never ``issubclass``, which runs a metaclass's
    ``__subclasscheck__``: so the admission is one rule under every admitted pydantic, and an
    object whose ``__class__`` claims a leaf base its type does not have is not admitted
    (DEC-40 §3.5).
    """
    if any(holder is admitted for admitted in LEAF_EXACT_CLASSES):
        return True
    mro: tuple[type, ...] = _MRO.__get__(holder)
    return any(klass is base for klass in mro for base in LEAF_BASE_CLASSES)


def is_assign_mapper(mapper: object) -> bool:
    """Whether a ``RunnableAssign``'s ``mapper`` is one whose branches the ``assign`` frame reads.

    By class identity only (DEC-40 §3.5; INTROSPECTION-SPEC §5 rule 3): ``type(mapper) is
    RunnableParallel``, or ``type(mapper) is RunnableParallel[dict[str, Any]]`` — the one
    parametrization both ``RunnablePassthrough.assign()`` and ``Runnable.assign()`` build. That
    parametrization is not one class object for the process: pydantic keeps it in a weak cache, so
    it lives while a mapper holds it and a later ``assign()`` may build a new one. The subscription
    is therefore evaluated **here, inside a function, while the mapper under inspection is held** —
    the held mapper keeps its own class alive, so the cache that made the class hands it back — and
    never remembered: no module-level reference, no ``id()``, no weak reference (a module-scope
    subscription could also have pydantic write the name into langchain-core's namespace).

    **Which cache that is depends on pydantic.** At 2.13.4, 2.14.3 and 2.14.4 there is one for the
    process. On the 2.11 and 2.12 lines it is a context variable's, so each thread — and each
    context that has not inherited one — builds a parametrization of its own: a stock mapper built
    in one and handed to extraction in another is of a class this subscription does not give, and
    is declined there and warned, its branches unread. (Two threads that build the parametrization
    at the same moment can leave two classes on any line; the one the cache did not keep is
    declined too.) The miss under-reports, and says so in the warning; no mapper is read that the
    class does not admit.

    Never by reading ``__pydantic_generic_metadata__`` or any other class attribute, which a
    subclass can reassign after creation; a subclass of either class is not admitted. Nothing of
    ``mapper`` is read beyond the built-in ``type(mapper)``.

    The subscription is pydantic's own ``__class_getitem__`` over two stock objects. On a cache hit
    it returns the cached class; on a miss — a mapper of another class while no live mapper holds
    the parametrization in this cache — pydantic builds it through its own machinery and the
    stock classes' hooks, and hands the names of the frame that evaluated the subscription to
    ``RunnableParallel.model_rebuild``. That frame is :func:`_stock_parametrization`'s, which holds
    none: nothing of the mapper is reached on the way (DEC-51 §5 row 22; the tests arrange the miss
    in an interpreter of its own).
    """
    holder = type(mapper)
    if holder is RunnableParallel:
        return True
    return holder is _stock_parametrization()


def _stock_parametrization() -> type:
    """``RunnableParallel[dict[str, Any]]``, evaluated here and now — see :func:`is_assign_mapper`.

    A function of no argument, so the frame the subscription is evaluated in holds no object under
    extraction; and called each time, never cached, so the class compared is the one the cache holds
    while the caller's mapper keeps it alive.
    """
    parametrization: type = RunnableParallel[dict[str, Any]]
    return parametrization
