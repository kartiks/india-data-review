"""Command-line options of `python -m people_pipeline`, with fetch, build and checks replaced by stubs."""

import pytest

from people_pipeline import __main__ as cli


@pytest.fixture
def calls(monkeypatch):
    calls = []
    monkeypatch.setattr(cli.fetch, "main", lambda **kw: calls.append(("fetch", kw)))
    monkeypatch.setattr(cli.build, "main", lambda: calls.append(("build",)) or {})
    monkeypatch.setattr(cli.checks, "main", lambda ds: calls.append(("checks",)) or 0)
    return calls


@pytest.mark.parametrize("args, fetched", [([], None), (["--fetch"], {"force": False}), (["--refresh"], {"force": True})])
def test_known_options(calls, args, fetched):
    assert cli.main(args) == 0
    assert calls == ([("fetch", fetched)] if fetched else []) + [("build",), ("checks",)]


@pytest.mark.parametrize("args", [["--refrsh"], ["--refresh-api"]])  # nothing here is refreshed weekly
def test_unknown_option_builds_nothing(calls, args):
    with pytest.raises(SystemExit) as e:
        cli.main(args)
    assert e.value.code == 2 and calls == []
