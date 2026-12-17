"""Bug 报告规律分析。

从提交信息中识别 bug 修复提交，并用 beautifulsoup4 解析 GitHub issue 页面
（离线快照或在线抓取）统计 bug 类型分布、修复时延等规律。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Optional

import icontract

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None


FIX_PATTERNS = [
    re.compile(r"\bfix(?:es|ed)?\b", re.IGNORECASE),
    re.compile(r"\bbug\b", re.IGNORECASE),
    re.compile(r"#\d+", re.IGNORECASE),
    re.compile(r"\bclose[ds]?\b", re.IGNORECASE),
    re.compile(r"\bresolve[ds]?\b", re.IGNORECASE),
]

ISSUE_REF_PATTERN = re.compile(r"#(\d+)")


@dataclass(frozen=True)
class BugFixCommit:
    """被判定为 bug 修复的提交。"""
    sha: str
    subject: str
    author_date: datetime
    issue_refs: tuple
    fix_kind: str


@icontract.require(lambda subject: isinstance(subject, str))
def classify_fix(subject: str) -> Optional[str]:
    """根据提交主题判定是否为 bug 修复及其类别。

    :return: 类别字符串（fix / close / resolve / bug-mention），非修复返回 None
    """
    low = subject.lower()
    if re.search(r"\bclose[ds]?\b", low):
        return "close"
    if re.search(r"\bresolve[ds]?\b", low):
        return "resolve"
    if re.search(r"\bfix(?:es|ed)?\b", low):
        return "fix"
    if "bug" in low:
        return "bug-mention"
    return None


@icontract.ensure(lambda result: isinstance(result, list))
def extract_bug_fixes(commits: list) -> List[BugFixCommit]:
    """从提交列表中抽取 bug 修复提交。"""
    fixes = []
    for c in commits:
        kind = classify_fix(c.subject)
        if kind is None:
            continue
        refs = tuple(int(x) for x in ISSUE_REF_PATTERN.findall(c.subject))
        fixes.append(
            BugFixCommit(
                sha=c.sha,
                subject=c.subject,
                author_date=c.author_date,
                issue_refs=refs,
                fix_kind=kind,
            )
        )
    return fixes


def fix_kind_distribution(fixes: List[BugFixCommit]) -> dict:
    """统计各修复类别的频次。"""
    dist = {}
    for f in fixes:
        dist[f.fix_kind] = dist.get(f.fix_kind, 0) + 1
    return dist


def monthly_fix_count(fixes: List[BugFixCommit]) -> dict:
    """按月聚合 bug 修复数量，用于时间序列分析。"""
    monthly = {}
    for f in fixes:
        key = f.author_date.strftime("%Y-%m")
        monthly[key] = monthly.get(key, 0) + 1
    return dict(sorted(monthly.items()))


def parse_github_issue_html(html: str) -> list:
    """用 beautifulsoup4 解析 GitHub issues 列表 HTML，抽取标题与标签。

    :param html: issues 页面 HTML 文本
    :return: [{"title": ..., "labels": [...], "state": ...}, ...]
    """
    if BeautifulSoup is None:
        return []
    soup = BeautifulSoup(html, "html.parser")
    issues = []
    for item in soup.select("[id^='issue_']"):
        title_el = item.select_one(".markdown-title")
        title = title_el.get_text(strip=True) if title_el else ""
        labels = [lab.get_text(strip=True) for lab in item.select(".IssueLabel")]
        state = "open" if "open" in item.get("class", []) else "closed"
        issues.append({"title": title, "labels": labels, "state": state})
    return issues


def estimate_fix_latency(fixes: List[BugFixCommit], all_commits: list) -> List[tuple]:
    """粗略估计修复时延：以同一 issue 号最早出现到 fix 提交的时间差。

    返回 [(issue_number, latency_days), ...]
    """
    issue_first_seen = {}
    for c in all_commits:
        for num in ISSUE_REF_PATTERN.findall(c.subject):
            n = int(num)
            if n not in issue_first_seen:
                issue_first_seen[n] = c.author_date
    latencies = []
    for f in fixes:
        for n in f.issue_refs:
            if n in issue_first_seen and issue_first_seen[n] < f.author_date:
                delta = (f.author_date - issue_first_seen[n]).total_seconds() / 86400.0
                latencies.append((n, round(delta, 1)))
    return latencies