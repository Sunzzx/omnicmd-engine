"""Tests for omnicmd-engine."""

from __future__ import annotations

import pytest

from omnicmd_engine.engine import CommandAction, OmniCmdEngine


def test_exact_and_prefix_search():
    eng = OmniCmdEngine()
    eng.register(CommandAction("open-file", "Open File", "editor"))
    eng.register(CommandAction("open-folder", "Open Folder", "editor"))
    eng.register(CommandAction("git-push", "Git Push", "git", keys="cmd+shift+p"))
    exact = eng.search("Open File")
    assert exact[0]["id"] == "open-file"
    assert exact[0]["score"] == 100.0
    pref = eng.search("open")
    assert {r["id"] for r in pref} >= {"open-file", "open-folder"}


def test_category_filter_and_limit():
    eng = OmniCmdEngine()
    eng.register(CommandAction("a", "Alpha", "x"))
    eng.register(CommandAction("b", "Beta", "y"))
    assert eng.search("", category="y")[0]["id"] == "b"
    assert len(eng.search("", limit=1)) == 1
    assert eng.categories() == ["x", "y"]


def test_keyword_search():
    eng = OmniCmdEngine()
    eng.register(CommandAction("fmt", "Format Document", "editor", keywords=["prettier", "lint"]))
    hits = eng.search("prettier")
    assert hits and hits[0]["id"] == "fmt"
    assert len(eng.search("")) == 1


def test_execute_and_unregister():
    calls = []
    eng = OmniCmdEngine()
    eng.register(CommandAction("run", "Run", "build", handler=lambda: calls.append(1) or "ok"))
    assert eng.execute("run") == "ok"
    assert calls == [1]
    with pytest.raises(KeyError):
        eng.execute("missing")
    assert eng.unregister("run") is True
    assert eng.get("run") is None


def test_command_search_and_ranking_compat():
    engine = OmniCmdEngine()
    engine.register(CommandAction("file.open", "Open File", "Navigation", keys="Ctrl+P"))
    engine.register(CommandAction("git.commit", "Git: Commit Changes", "Version Control", keys="Ctrl+K C"))
    res = engine.search("open")
    assert len(res) == 1
    assert res[0]["id"] == "file.open"
