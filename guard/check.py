"""No response decoding or parsing directly inside an async function.

Shared by all PilcQ integrations through the action in this folder.

Usage: check.py [repository root]. It reads the source code, so a call is caught
even when no test runs it. It does not follow calls into ordinary functions:
keep the runtime parser guard in each repository's conftest.py for those. A call
that is really harmless can be allowed with a comment on the same line:
``# loop-ok: <reason>``.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

# Method or function names that decode or parse when called.
FORBIDDEN_NAMES = {
    "decode",
    "fromstring",
    "json_loads",
    "json_loads_array",
    "json_loads_object",
    "BeautifulSoup",
    "PdfReader",
}
# Same, but only for these exact calls, to leave unrelated methods alone.
FORBIDDEN_DOTTED = {
    "json.load",
    "json.loads",
    "orjson.loads",
    "ET.parse",
    "csv.reader",
    "csv.DictReader",
    "feedparser.parse",
    "yaml.safe_load",
}
# Methods of an aiohttp response, which decode in the event loop when awaited.
FORBIDDEN_AWAITED = {"json", "text"}


def _dotted(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_dotted(node.value)}.{node.attr}"
    return ""


class _Finder(ast.NodeVisitor):
    def __init__(self) -> None:
        self.in_async = False
        self.found: list[tuple[int, str]] = []

    def _enter(self, node: ast.AST, is_async: bool) -> None:
        outer, self.in_async = self.in_async, is_async
        self.generic_visit(node)
        self.in_async = outer

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._enter(node, True)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._enter(node, False)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self._enter(node, False)

    def visit_Await(self, node: ast.Await) -> None:
        call = node.value
        if (
            self.in_async
            and isinstance(call, ast.Call)
            and isinstance(call.func, ast.Attribute)
            and call.func.attr in FORBIDDEN_AWAITED
        ):
            self.found.append((call.lineno, f"await ….{call.func.attr}()"))
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        if self.in_async:
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else _dotted(func)
            if name in FORBIDDEN_NAMES or _dotted(func) in FORBIDDEN_DOTTED:
                self.found.append((node.lineno, f"{_dotted(func) or name}()"))
        self.generic_visit(node)


def find_problems(source: str) -> list[tuple[int, str]]:
    """Return (line, call) for every forbidden call in an async function."""
    finder = _Finder()
    finder.visit(ast.parse(source))
    lines = source.splitlines()
    return [(n, what) for n, what in finder.found if "# loop-ok:" not in lines[n - 1]]


def main(root: Path) -> int:
    """Check custom_components under root. Return the exit code."""
    files = sorted((root / "custom_components").rglob("*.py"))
    if not files:
        print(f"::error::no source files under {root / 'custom_components'}")
        return 1
    failed = 0
    for path in files:
        for line, what in find_problems(path.read_text(encoding="utf-8")):
            name = path.relative_to(root).as_posix()
            print(f"::error file={name},line={line}::{what} runs in the event loop")
            failed = 1
    if not failed:
        print(f"Event loop guard: {len(files)} files OK")
    return failed


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else ".")))
