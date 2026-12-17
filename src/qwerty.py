"""主分析器：协调各子模块完成 Requests 仓库演化规律分析。

主类名 QwertyAnalyzer 满足课程约束"将项目中的某个实体/类/数据库名称设置为 qwerty"。
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Optional

import icontract

from .git_extractor import (
    extract_commits,
    extract_commit_stats,
    extract_tag_dates,
    extract_file_history,
    CommitMeta,
)
from .bug_analyzer import (
    extract_bug_fixes,
    fix_kind_distribution,
    monthly_fix_count,
    estimate_fix_latency,
    BugFixCommit,
)
from .contributor_graph import (
    build_contributor_graph,
    build_timeline_graph,
    save_dot_source,
)


@dataclass
class QwertyReport:
    """分析结果汇总报告（qwerty 数据库结构）。"""
    repo_path: str
    total_commits: int
    total_authors: int
    first_commit_date: Optional[str]
    last_commit_date: Optional[str]
    top_authors: list
    bug_fix_count: int
    bug_kind_distribution: dict
    monthly_fix_count: dict
    tag_count: int
    tags: list
    fix_latency_summary: dict
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())


@icontract.require(lambda repo_path: isinstance(repo_path, str) and os.path.isdir(repo_path))
class QwertyAnalyzer:
    """Requests 仓库演化规律分析器。

    用法::

        analyzer = QwertyAnalyzer("data/requests.git")
        report = analyzer.run()
        analyzer.save_report(report, "data/report.json")
    """

    def __init__(self, repo_path: str, commit_limit: int = 5000):
        self.repo_path = repo_path
        self.commit_limit = commit_limit
        self._commits: List[CommitMeta] = []
        self._fixes: List[BugFixCommit] = []

    def load_commits(self) -> List[CommitMeta]:
        """从裸仓库加载提交元数据。"""
        self._commits = extract_commits(self.repo_path, self.commit_limit)
        return self._commits

    def analyze_bugs(self) -> List[BugFixCommit]:
        """识别 bug 修复提交。"""
        if not self._commits:
            self.load_commits()
        self._fixes = extract_bug_fixes(self._commits)
        return self._fixes

    @icontract.ensure(lambda result: result.total_commits >= 0)
    def run(self) -> QwertyReport:
        """执行完整分析流程并返回汇总报告。"""
        if not self._commits:
            self.load_commits()
        if not self._fixes:
            self.analyze_bugs()

        from collections import Counter
        author_count = Counter(c.author_name for c in self._commits)
        top_authors = author_count.most_common(20)

        tags = extract_tag_dates(self.repo_path)
        latencies = estimate_fix_latency(self._fixes, self._commits)
        latency_summary = {
            "count": len(latencies),
            "avg_days": round(sum(d for _, d in latencies) / max(len(latencies), 1), 1),
            "max_days": round(max((d for _, d in latencies), default=0), 1),
        }

        first = min((c.author_date for c in self._commits), default=None)
        last = max((c.author_date for c in self._commits), default=None)

        return QwertyReport(
            repo_path=self.repo_path,
            total_commits=len(self._commits),
            total_authors=len(author_count),
            first_commit_date=first.isoformat() if first else None,
            last_commit_date=last.isoformat() if last else None,
            top_authors=[{"name": n, "commits": c} for n, c in top_authors],
            bug_fix_count=len(self._fixes),
            bug_kind_distribution=fix_kind_distribution(self._fixes),
            monthly_fix_count=monthly_fix_count(self._fixes),
            tag_count=len(tags),
            tags=[{"tag": t, "date": d.isoformat()} for t, d in tags],
            fix_latency_summary=latency_summary,
        )

    def render_graphs(self, out_dir: str) -> dict:
        """生成贡献者协作图与时间线图的 dot 源码。"""
        os.makedirs(out_dir, exist_ok=True)
        if not self._commits:
            self.load_commits()
        results = {}
        cg = build_contributor_graph(self._commits, top_n=15)
        results["contributor_dot"] = save_dot_source(
            cg, os.path.join(out_dir, "contributors.dot")
        )
        tg = build_timeline_graph(self._commits, bucket="year")
        results["timeline_dot"] = save_dot_source(
            tg, os.path.join(out_dir, "timeline.dot")
        )
        return results

    @staticmethod
    def save_report(report: QwertyReport, path: str) -> str:
        """将报告保存为 JSON 文件。"""
        with open(path, "w", encoding="utf-8") as f:
            json.dump(asdict(report), f, ensure_ascii=False, indent=2)
        return path