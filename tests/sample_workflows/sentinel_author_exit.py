"""Armed targets for CLI-26: an exception the workflow's own code raises inside a read
extraction makes, seen through the CLI (CLI-SPEC §3.4; DEC-51 §3.10, §3.12, §4).

Each case is one attribute of this module, resolved by ``gebra verify``, ``gebra snapshot`` or
``gebra diff`` in a child process (``tests/cli/test_author_exit.py``). Two positions are armed,
the two the card names:

* **a read every release makes** — the ``func`` member of a chain step that is the fixture's own
  tool, read by extraction's contract walk (:data:`_FUNC_CHAIN`, step two);
* **the dispatch's check of the root's type** — a ``__subclasshook__`` on the fixture's own
  ``Pregel`` subclass, asked about ``RunnableSequence`` when the CLI's resolver (or
  ``gebra.extract()``) runs the dispatch's ``classify`` over :data:`_HOOK_CHAIN`.

**Armed after the workflow is built.** Both chains are built at import with nothing armed.
Reading a case attribute (a name in :data:`_CASES`) runs this module's ``__getattr__``, which
arms that one position with that one exception factory and hands back the built chain — so the
arming happens after building, before any extraction, once per child process (one process
resolves one case). A ``*_disarmed`` name hands back the same chain with nothing armed: the
control. The hooking class is created at arming and held by :data:`_STATE` for the process — a
class nothing holds can be collected at a moment the interpreter chooses (DEC-51 §5 row 14) —
and it is created only then, so that a process that merely imports this module (the
cross-check census imports every sample module) gains no ``Pregel`` subclass.

**The ledger is the evidence, not the exit code.** The armed read writes one line to stderr
before raising, naming the function that made it — the first frame outside the hook machinery
(``abc``'s ``__subclasscheck__``/``__instancecheck__``), as a path relative to the ``gebra``
package directory — and whether ``gebra.extract()`` was on the stack, whether the function that
made the read is the dispatch's ``classify``, and whether this module's import had finished.
Every body records itself and raises a ``BaseException``-derived sentinel if it is ever run; a
child that resolved a case prints a summary line at exit with the bodies run (none, on every case
but ``fired_body_control``, which runs one on purpose) and the armed reads made.
:class:`RecordingExit` records, from the moment the armed read creates it, every read made of it
through its own attribute access and of its class through its metaclass, and every call of its
own ``__str__``, ``__repr__``, ``__bool__`` and ``__len__``, each with the frame that made it —
what the CLI does with an author's exception once it has it. Which file holds the functions this
interpreter renders a traceback with is recorded at the same moment
(:func:`_record_rendering_files`), so a test takes the expected reader from the child.

Nothing is invoked: every lambda and tool body raises if run. The module holds no upper-case
``list`` (the census reads those as sentinel ledgers) and no ``build_*`` factory.
"""

from __future__ import annotations

import atexit
import sys
import traceback
from collections.abc import Callable
from pathlib import Path
from types import FrameType
from typing import Any, Final

import typer
from langchain_core.runnables import RunnableLambda, RunnableSequence
from langchain_core.tools import BaseTool

import gebra
from gebra.cli.common import OutputError, UsageFailure
from gebra.cli.resolve import Refusal

#: Every line this module writes starts so; the tests read nothing else of stderr's lines.
LEDGER_PREFIX: Final = "[sentinel_author_exit]"

#: The frames the hook's asking path passes through before the caller that asked.
_HOOK_MACHINERY: Final = frozenset({"__subclasshook__", "__subclasscheck__", "__instancecheck__"})

_GEBRA_DIR: Final = Path(gebra.__file__).resolve().parent
_DISPATCH: Final = _GEBRA_DIR / "extraction" / "dispatch.py"


class AuthorExit(typer.Exit):
    """The fixture's own ``typer.Exit`` — a marked subclass, so a code seen is known to be ours."""


class AuthorInterrupt(KeyboardInterrupt):
    """The fixture's own ``KeyboardInterrupt``, raised by an armed read."""


class AuthorBadParameter(typer.BadParameter):
    """The fixture's own member of typer's usage-error family (``BadParameter`` is public)."""


class AuthorRuntimeError(RuntimeError):
    """An ordinary exception of the fixture's own — the class every release reports as a crash."""


class RecordingStrError(RuntimeError):
    """An exception whose own ``__str__`` and ``__repr__`` record when the CLI renders them."""

    def __str__(self) -> str:
        _ledger("exception method ran: __str__")
        return "rendered by the exception's own __str__"

    def __repr__(self) -> str:
        _ledger("exception method ran: __repr__")
        return "RecordingStrError(rendered by its own __repr__)"


class _RecordingExitMeta(type):
    """Records each read of :class:`RecordingExit` itself made through this metaclass."""

    def __getattribute__(cls, name: str) -> Any:
        if _STATE.exception_recording:
            _ledger(f"exception class read: {name} by {_where(sys._getframe(1))}")
        return super().__getattribute__(name)


class RecordingExit(AuthorExit, metaclass=_RecordingExitMeta):
    """The fixture's own ``typer.Exit`` that records what is read of it and what of it runs.

    Recording starts when the armed read creates it (:func:`_recording_exit`), so building the
    class and the module records nothing.
    """

    def __getattribute__(self, name: str) -> Any:
        if _STATE.exception_recording:
            _ledger(f"exception read: {name} by {_where(sys._getframe(1))}")
        return super().__getattribute__(name)

    def __getattr__(self, name: str) -> Any:
        if _STATE.exception_recording:
            _ledger(f"exception __getattr__: {name} by {_where(sys._getframe(1))}")
        raise AttributeError(name)

    def __str__(self) -> str:
        _ledger(f"exception method ran: __str__ by {_where(sys._getframe(1))}")
        return "rendered by the exception's own __str__"

    def __repr__(self) -> str:
        _ledger(f"exception method ran: __repr__ by {_where(sys._getframe(1))}")
        return "RecordingExit(rendered by its own __repr__)"

    def __bool__(self) -> bool:
        _ledger(f"exception method ran: __bool__ by {_where(sys._getframe(1))}")
        return True

    def __len__(self) -> int:
        _ledger(f"exception method ran: __len__ by {_where(sys._getframe(1))}")
        return 1


def _record_rendering_files() -> None:
    """Record, a line each, the files holding two of the functions a traceback is rendered with.

    ``traceback.print_exc()`` renders through ``traceback.TracebackException``, and a package can
    put its own functions in the place of that class's: on Python 3.10 the ``exceptiongroup``
    backport does when it is imported, as importing langgraph does through anyio. So the
    interpreter is asked, and asked when the armed read creates the exception: extraction, and
    langgraph with it, is imported by then whatever the target module imports.
    """
    for name in ("__init__", "format_exception_only"):
        code = getattr(traceback.TracebackException, name).__code__
        _ledger(f"rendering function: {name} in {_shown(code.co_filename)}")


def _recording_exit() -> BaseException:
    _record_rendering_files()
    exception = RecordingExit(0)
    _STATE.exception_recording = True
    return exception


class BodySentinelError(BaseException):
    """Raised by every body here that is run — never, on any case.

    Not an :class:`Exception`, so no ``except Exception`` on the path can turn a run body into
    a warning; the record written before raising is what a test asserts on.
    """


class _State:
    """What this process armed, read and ran — one object, not an upper-case list."""

    def __init__(self) -> None:
        self.imported = False
        self.case: str | None = None
        self.position: str | None = None
        self.make: Callable[[], BaseException] | None = None
        self.held: list[type] = []
        self.reads: list[str] = []
        self.bodies: list[str] = []
        self.summary_registered = False
        self.exception_recording = False


_STATE: Final = _State()


def _ledger(text: str) -> None:
    sys.stderr.write(f"{LEDGER_PREFIX} {text}\n")
    sys.stderr.flush()


def _body(label: str) -> Callable[[Any], Any]:
    def run(value: Any) -> Any:
        _STATE.bodies.append(label)
        _ledger(f"BODY RAN: {label}")
        raise BodySentinelError(f"{label!r} was run — extraction reads, it never runs")

    run.__name__ = label
    return run


def _shown(filename: str) -> str:
    """A code object's file as this module prints it: its path relative to the ``gebra`` package
    directory, or after ``site-packages/`` for an installed package, or whole otherwise."""
    path = Path(filename).resolve()
    try:
        return path.relative_to(_GEBRA_DIR).as_posix()
    except ValueError:
        return path.as_posix().split("/site-packages/", 1)[-1]


def _where(frame: FrameType) -> str:
    """A frame as ``<path>:<function>``, the path as :func:`_shown` gives it."""
    return f"{_shown(frame.f_code.co_filename)}:{frame.f_code.co_name}"


def _on_stack(frame: FrameType | None, path: Path, name: str) -> bool:
    while frame is not None:
        code = frame.f_code
        if code.co_name == name and Path(code.co_filename).resolve() == path:
            return True
        frame = frame.f_back
    return False


def _armed_read(what: str, asking: FrameType) -> BaseException:
    """Record the armed read — by whom, inside what — and hand back the exception to raise."""
    assert _STATE.make is not None
    by = _where(asking)
    inside_extract = _on_stack(asking, _DISPATCH, "extract")
    by_classify = (
        asking.f_code.co_name == "classify"
        and Path(asking.f_code.co_filename).resolve() == _DISPATCH
    )
    record = (
        f"armed read: case={_STATE.case} position={_STATE.position} read={what} by={by} "
        f"extract={'yes' if inside_extract else 'no'} "
        f"classify={'yes' if by_classify else 'no'} "
        f"after-import={'yes' if _STATE.imported else 'no'}"
    )
    _STATE.reads.append(record)
    _ledger(record)
    return _STATE.make()


class _HostileToolBase:
    """Raises the armed exception when ``func`` is read — and only while ``func`` is armed."""

    def __getattribute__(self, attr: str) -> Any:
        if attr == "func" and _STATE.position == "func" and _STATE.make is not None:
            raise _armed_read("func", sys._getframe(1))
        return super().__getattribute__(attr)


class _HostileTool(_HostileToolBase, BaseTool):
    """The fixture's own tool: a chain step whose ``func`` member extraction's walk reads."""

    name: str = "author_tool"
    description: str = "a tool of the workflow's own; never run"

    def _run(self, *args: Any, **kwargs: Any) -> Any:
        return _body("author_tool._run")(args)


def _make_hooked_class() -> type:
    """The fixture's own ``Pregel`` subclass whose hook raises when asked about the root's type.

    Created at arming, in the child that resolves a hook case, and held by :data:`_STATE`.
    """
    from langgraph.pregel import Pregel

    def __subclasshook__(cls: type, asked: type) -> Any:
        if _STATE.position == "hook" and _STATE.make is not None and asked is RunnableSequence:
            frame = sys._getframe(1)
            while frame.f_back is not None and frame.f_code.co_name in _HOOK_MACHINERY:
                frame = frame.f_back
            raise _armed_read("hook", frame)
        return NotImplemented

    return type(
        "AuthorHookedPregel", (Pregel,), {"__subclasshook__": classmethod(__subclasshook__)}
    )


def _summary() -> None:
    _ledger(f"summary: case={_STATE.case} reads={len(_STATE.reads)} bodies={_STATE.bodies!r}")


def _extraction_error() -> BaseException:
    from gebra.extraction import ExtractionError, ExtractionErrorReason

    return ExtractionError(
        "raised by the workflow's own code",
        reason=ExtractionErrorReason.UNSUPPORTED_OBJECT,
        object_type="tests:AuthorObject",
    )


def _store_error() -> BaseException:
    """One of gebra's exception classes the CLI gives no typed report at these two calls."""
    from gebra.store import StoreError
    from gebra.store.store import StoreErrorReason

    return StoreError(
        "raised by the workflow's own code",
        reason=StoreErrorReason.META_UNREADABLE,
        path=Path("author-store"),
    )


#: The exception factories a case can arm, by name.
_FACTORIES: Final[dict[str, Callable[[], BaseException]]] = {
    "exit0": lambda: AuthorExit(0),
    "exit3": lambda: AuthorExit(3),
    "interrupt": AuthorInterrupt,
    "runtime": lambda: AuthorRuntimeError("raised by the workflow's own code"),
    "system_exit": lambda: SystemExit(0),
    "bad_parameter": lambda: AuthorBadParameter("raised by the workflow's own code"),
    "extraction_error": _extraction_error,
    "refusal": lambda: Refusal("input", "raised by the workflow's own code"),
    "usage_failure": lambda: UsageFailure("verify", ("raised by the workflow's own code",)),
    "output_error": lambda: OutputError("raised by the workflow's own code"),
    "recording_str": lambda: RecordingStrError("raised by the workflow's own code"),
    "recording_exit": _recording_exit,
    "store_error": _store_error,
}

#: Every case attribute: ``<position>_<factory>`` for both positions and every factory.
_CASES: Final[dict[str, tuple[str, str]]] = {
    f"{position}_{factory}": (position, factory)
    for position in ("func", "hook")
    for factory in _FACTORIES
}

#: Built at import, nothing armed: a lambda then the fixture's tool, and two lambdas.
_FUNC_CHAIN: Final = RunnableLambda(_body("first_step")) | _HostileTool()
_HOOK_CHAIN: Final = RunnableLambda(_body("hook_first")) | RunnableLambda(_body("hook_second"))
_CHAINS: Final = {"func": _FUNC_CHAIN, "hook": _HOOK_CHAIN}


def _register_summary(case: str) -> None:
    _STATE.case = case
    if not _STATE.summary_registered:
        _STATE.summary_registered = True
        atexit.register(_summary)


def __getattr__(name: str) -> Any:
    """Arm one case on its first read — after both chains were built — and hand back its chain."""
    if name in _CASES:
        position, factory = _CASES[name]
        if position == "hook" and not _STATE.held:
            _STATE.held.append(_make_hooked_class())
        _STATE.position = position
        _STATE.make = _FACTORIES[factory]
        _register_summary(name)
        return _CHAINS[position]
    if name.startswith("factory_") and name.removeprefix("factory_") in (
        *_CASES,
        "func_disarmed",
        "hook_disarmed",
    ):
        # For ``--call``: the CLI calls this once, which arms the case (or, for a disarmed name,
        # arms nothing) and returns its chain — and with ``--call`` the CLI's resolver makes no
        # ``classify`` of its own, so the check of the root's type is the one
        # ``gebra.extract()`` makes.
        case = name.removeprefix("factory_")

        def arm_and_return() -> object:
            return __getattr__(case)

        return arm_and_return
    if name in ("func_disarmed", "hook_disarmed"):
        _register_summary(name)
        return _CHAINS[name.split("_", 1)[0]]
    if name == "fired_body_control":
        # The child-side ledger's own control: a body is run here and its sentinel swallowed,
        # and the line written before the raise and the summary at exit still name it.
        _register_summary(name)
        try:
            _body("control_fired")(None)
        except BodySentinelError:
            pass
        return _CHAINS["func"]
    if name == "exit_at_attribute":
        _register_summary(name)
        raise AuthorExit(0)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def exit_under_call() -> object:
    """A factory ``--call`` calls: it raises the fixture's own ``Exit(0)`` instead of returning."""
    _register_summary("exit_under_call")
    raise AuthorExit(0)


_STATE.imported = True
