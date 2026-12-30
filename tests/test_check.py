"""The guard catches the faults it is for."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "guard"))

from check import find_problems, main


def test_guard_catches_the_faults_it_is_for() -> None:
    """The guard itself works."""
    bad = (
        "async def f(resp, body):\n"
        "    await resp.json()\n"
        "    await resp.text()\n"
        "    body.decode()\n"
        "    json.loads(body)\n"
    )
    assert [line for line, _ in find_problems(bad)] == [2, 3, 4, 5]
    good = (
        "async def f(hass, resp):\n"
        "    raw = await resp.read()\n"
        "    await hass.async_add_executor_job(json.loads, raw)\n"
        "    await asyncio.to_thread(raw.decode, 'utf-8')\n"
        "def g(raw):\n"
        "    return json.loads(raw)\n"
    )
    assert find_problems(good) == []


def test_allow_comment() -> None:
    assert find_problems("async def f(b):\n    b.decode()  # loop-ok: short\n") == []


def test_exit_codes(tmp_path: Path) -> None:
    assert main(tmp_path) == 1  # nothing to check must not pass silently
    package = tmp_path / "custom_components" / "x"
    package.mkdir(parents=True)
    (package / "api.py").write_text("async def f(r):\n    await r.json()\n")
    assert main(tmp_path) == 1
    (package / "api.py").write_text("async def f(r):\n    await r.read()\n")
    assert main(tmp_path) == 0
