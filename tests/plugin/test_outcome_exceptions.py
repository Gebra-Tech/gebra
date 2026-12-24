"""CLI-26, the pytest plugin's side: pytest's own outcome exceptions raised inside a read
extraction makes — measured and pinned as found (PD-128 §16; the card's landing record routes
them to the project owner, since no frozen text says what the plugin gives here).

The plugin hands a marked function's workflow to ``gebra.extract()`` and turns only a typed
``ExtractionError`` into its own refusal (``gebra.pytest_plugin.resolve_ir``); anything else
leaves the item's call, where pytest gives its own outcome exceptions their meaning. So an
author's object that raises ``pytest.skip.Exception`` when extraction reads its ``func`` skips
every property item of that target, ``pytest.xfail.Exception`` marks each one xfailed — both
with the session exiting ``0`` — and ``pytest.exit.Exception`` ends the whole session at the
first item with the return code it carries, so the items after it never run. An ordinary
exception fails each item (the control), and the same file disarmed passes them all.

The inner sessions run as ``tests/plugin/`` runs them — in process, through ``pytester`` — but
``pytest.exit`` runs in a subprocess session (``runpytest_subprocess``), so that it ends the
inner session alone. Every inner body records itself to a ledger file and raises if run; the
armed read records the function that made it, relative to the ``gebra`` package directory.
"""

from __future__ import annotations

import importlib
from pathlib import Path

import pytest

pytest_plugins = ["pytester"]

# Loaded here, before any inner session: ``pytester`` restores ``sys.modules`` after an
# in-process run, so a substrate module the first inner session imported would be imported
# again by the next, its classes new objects the extractor loaded earlier does not recognise
# (``tests/plugin/test_plugin.py`` gets the same effect from its top-level substrate imports).
for _name in ("gebra.extraction", "langchain_core.runnables", "langchain_core.tools"):
    importlib.import_module(_name)

#: The inner test file: a marked function returning a chain whose second step is a tool of the
#: file's own, its ``func`` read armed after the chain is built; and one plain test after it.
_INNER = '''
import sys
from pathlib import Path

import gebra
import pytest
from langchain_core.runnables import RunnableLambda
from langchain_core.tools import BaseTool

LEDGER = Path(__file__).with_name("ledger.txt")
GEBRA_DIR = Path(gebra.__file__).resolve().parent


def note(text):
    with LEDGER.open("a", encoding="utf-8") as handle:
        handle.write(text + "\\n")


class BodyRan(BaseException):
    """Raised by a body if it is ever run — never."""


class Switch:
    on = False


SWITCH = Switch()


def body(value):
    note("BODY RAN")
    raise BodyRan("a body ran")


def raise_it():
    {raise_statement}


def where(code):
    path = Path(code.co_filename).resolve()
    shown = path.relative_to(GEBRA_DIR).as_posix() if path.is_relative_to(GEBRA_DIR) else str(path)
    return f"{{shown}}:{{code.co_name}}"


class Hostile:
    def __getattribute__(self, attr):
        if attr == "func" and SWITCH.on:
            note("armed read: func by " + where(sys._getframe(1).f_code))
            raise_it()
        return super().__getattribute__(attr)


class AuthorTool(Hostile, BaseTool):
    name: str = "author_tool"
    description: str = "a tool of the workflow's own; never run"

    def _run(self, *args, **kwargs):
        return body(args)


CHAIN = RunnableLambda(body) | AuthorTool()
SWITCH.on = {armed}


@pytest.mark.gebra(name="target")
def test_target():
    return CHAIN


def test_after():
    note("test_after ran")
'''

READ: str = "armed read: func by extraction/contracts.py:_inward"
TEXT: str = "raised by the workflow's own code"


def _inner(raise_statement: str, *, armed: bool = True) -> str:
    return _INNER.format(raise_statement=raise_statement, armed=armed)


def _ledger(pytester: pytest.Pytester) -> list[str]:
    path = Path(pytester.path) / "ledger.txt"
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


def test_pytest_skip_raised_in_a_read_skips_every_item_and_the_session_exits_0(
    pytester: pytest.Pytester,
) -> None:
    pytester.makepyfile(test_inner=_inner(f"raise pytest.skip.Exception({TEXT!r})"))
    result = pytester.runpytest("-rA")
    result.assert_outcomes(passed=1, skipped=5)
    assert result.ret == 0
    result.stdout.fnmatch_lines([f"SKIPPED [[]5[]] test_inner.py:*: {TEXT}"])
    assert _ledger(pytester) == [READ] * 5 + ["test_after ran"]


def test_pytest_xfail_raised_in_a_read_xfails_every_item_and_the_session_exits_0(
    pytester: pytest.Pytester,
) -> None:
    pytester.makepyfile(test_inner=_inner(f"raise pytest.xfail.Exception({TEXT!r})"))
    result = pytester.runpytest("-rA")
    result.assert_outcomes(passed=1, xfailed=5)
    assert result.ret == 0
    assert _ledger(pytester) == [READ] * 5 + ["test_after ran"]


@pytest.mark.parametrize("returncode", [0, 3])
def test_pytest_exit_raised_in_a_read_ends_the_session_with_its_own_code(
    pytester: pytest.Pytester, returncode: int
) -> None:
    pytester.makepyfile(
        test_inner=_inner(f"raise pytest.exit.Exception({TEXT!r}, returncode={returncode})")
    )
    result = pytester.runpytest_subprocess("-rA")
    assert result.ret == returncode
    result.stdout.fnmatch_lines([f"*_pytest.outcomes.Exit: {TEXT}*"])
    # The session ended at the first item: no other item and no later test ran.
    assert _ledger(pytester) == [READ]


def test_an_ordinary_exception_raised_in_a_read_fails_every_item(
    pytester: pytest.Pytester,
) -> None:
    """The control for the three above: the plugin reports an ordinary exception as failures."""
    pytester.makepyfile(test_inner=_inner(f"raise RuntimeError({TEXT!r})"))
    result = pytester.runpytest("-rA")
    result.assert_outcomes(passed=1, failed=5)
    assert result.ret == 1
    assert _ledger(pytester) == [READ] * 5 + ["test_after ran"]


def test_the_same_file_disarmed_passes_every_item(pytester: pytest.Pytester) -> None:
    pytester.makepyfile(test_inner=_inner("raise AssertionError('never reached')", armed=False))
    result = pytester.runpytest("-rA")
    result.assert_outcomes(passed=6)
    assert result.ret == 0
    assert _ledger(pytester) == ["test_after ran"]


def test_the_inner_ledger_records_a_body_that_runs(pytester: pytest.Pytester) -> None:
    """The ledger file's own control, for every ledger above that holds no ``BODY RAN``: the
    disarmed file's marked function runs a body and swallows its sentinel before returning."""
    source = _inner("raise AssertionError('never reached')", armed=False)
    plain = "def test_target():\n    return CHAIN\n"
    assert source.count(plain) == 1
    source = source.replace(
        plain,
        "def test_target():\n    try:\n        body(None)\n    except BodyRan:\n        pass\n"
        "    return CHAIN\n",
    )
    pytester.makepyfile(test_inner=source)
    result = pytester.runpytest("-rA")
    result.assert_outcomes(passed=6)
    ledger = _ledger(pytester)
    assert "BODY RAN" in ledger
    assert ledger[-1] == "test_after ran"
