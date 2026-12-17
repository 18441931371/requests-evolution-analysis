"""QwertyAnalyzer 与 git 抽取器的单元测试。

覆盖课上工具：coverage（用 `coverage run -m pytest` 度量）。
"""
from __future__ import annotations

import os
import sys
from datetime import datetime

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.git_extractor import CommitMeta, _parse_log_line, extract_commits
from src.bug_analyzer import classify_fix, extract_bug_fixes, fix_kind_distribution
from src.qwerty import QwertyAnalyzer, QwertyReport


REPO_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "requests.git"
)


def test_parse_log_line_basic():
    line = "abc123\x1fAuthor\x1fa@b.com\x1f2020-01-01T10:00:00+00:00\x1ffix bug\x1fbody"
    meta = _parse_log_line(line)
    assert meta is not None
    assert meta.sha == "abc123"
    assert meta.author_name == "Author"
    assert meta.subject == "fix bug"


def test_parse_log_line_empty():
    assert _parse_log_line("") is None
    assert _parse_log_line("   ") is None


def test_classify_fix():
    assert classify_fix("Fix connection error") == "fix"
    assert classify_fix("Close #123") == "close"
    assert classify_fix("Resolve issue #45") == "resolve"
    assert classify_fix("update docs") is None
    assert classify_fix("bug in parser") == "bug-mention"


def test_extract_bug_fixes_from_fake_commits():
    fake = [
        CommitMeta("a", "x", "x@y", datetime(2020, 1, 1), "Fix crash #1", ""),
        CommitMeta("b", "y", "y@y", datetime(2020, 2, 1), "add feature", ""),
        CommitMeta("c", "z", "z@y", datetime(2020, 3, 1), "Close #2", ""),
    ]
    fixes = extract_bug_fixes(fake)
    assert len(fixes) == 2
    assert fixes[0].fix_kind == "fix"
    assert fixes[0].issue_refs == (1,)
    assert fixes[1].fix_kind == "close"


def test_fix_kind_distribution():
    from src.bug_analyzer import BugFixCommit
    fixes = [
        BugFixCommit("a", "Fix x", datetime(2020, 1, 1), (), "fix"),
        BugFixCommit("b", "Fix y", datetime(2020, 1, 2), (), "fix"),
        BugFixCommit("c", "Close z", datetime(2020, 1, 3), (), "close"),
    ]
    dist = fix_kind_distribution(fixes)
    assert dist == {"fix": 2, "close": 1}


@pytest.mark.skipif(not os.path.isdir(REPO_PATH), reason="裸仓库未克隆")
def test_real_repo_load_commits():
    commits = extract_commits(REPO_PATH, limit=100)
    assert len(commits) > 0
    assert all(c.sha for c in commits)


@pytest.mark.skipif(not os.path.isdir(REPO_PATH), reason="裸仓库未克隆")
def test_real_repo_full_analysis():
    analyzer = QwertyAnalyzer(REPO_PATH, commit_limit=1000)
    report = analyzer.run()
    assert report.total_commits > 0
    assert report.total_authors > 0
    assert report.first_commit_date is not None
    assert isinstance(report.bug_kind_distribution, dict)


@pytest.mark.skipif(not os.path.isdir(REPO_PATH), reason="裸仓库未克隆")
def test_real_repo_render_graphs(tmp_path):
    analyzer = QwertyAnalyzer(REPO_PATH, commit_limit=500)
    analyzer.load_commits()
    graphs = analyzer.render_graphs(str(tmp_path))
    assert os.path.exists(graphs["contributor_dot"])
    assert os.path.exists(graphs["timeline_dot"])