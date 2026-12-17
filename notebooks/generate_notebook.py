"""生成 Jupyter notebook 分析报告。

用 nbformat 构造可执行的 .ipynb，避免手写大段 JSON。
运行: python generate_notebook.py
"""
from __future__ import annotations

import os

import nbformat as nbf


def cell_code(src: str) -> dict:
    return nbf.v4.new_code_cell(src)


def cell_md(src: str) -> dict:
    return nbf.v4.new_markdown_cell(src)


def build() -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook()
    cells = [
        cell_md("# Requests 仓库演化规律分析\n\n开源软件基础课程大作业分析报告（Jupyter Notebook）。"),
        cell_code(
            "import os, sys, json\n"
            "from collections import Counter\n"
            "import pandas as pd\n"
            "import matplotlib.pyplot as plt\n"
            "import matplotlib.dates as mdates\n"
            "sys.path.insert(0, os.path.abspath('..'))\n"
            "from src.qwerty import QwertyAnalyzer\n"
            "from src.git_extractor import extract_commits, extract_tag_dates\n"
            "from src.bug_analyzer import extract_bug_fixes, monthly_fix_count\n"
            "from src.contributor_graph import build_contributor_graph, build_timeline_graph, save_dot_source\n"
            "from src.structure_viz import visualize_report_dict\n"
            "%matplotlib inline"
        ),
        cell_md("## 1. 数据加载"),
        cell_code(
            "REPO = '../data/requests.git'\n"
            "analyzer = QwertyAnalyzer(REPO, commit_limit=5000)\n"
            "commits = analyzer.load_commits()\n"
            "print(f'提交总数: {len(commits)}')"
        ),
        cell_md("## 2. 提交时间分布"),
        cell_code(
            "dates = [c.author_date for c in commits]\n"
            "df = pd.DataFrame({'date': dates})\n"
            "df['year'] = df['date'].dt.year\n"
            "yearly = df.groupby('year').size()\n"
            "fig, ax = plt.subplots(figsize=(10,4))\n"
            "yearly.plot(kind='bar', ax=ax, color='steelblue')\n"
            "ax.set_title('Requests 年度提交量')\n"
            "ax.set_ylabel('提交数')\n"
            "plt.tight_layout()\n"
            "plt.savefig('../reports/yearly_commits.png', dpi=120)\n"
            "plt.show()"
        ),
        cell_md("## 3. 贡献者排行"),
        cell_code(
            "authors = Counter(c.author_name for c in commits)\n"
            "top = authors.most_common(15)\n"
            "names, counts = zip(*top)\n"
            "fig, ax = plt.subplots(figsize=(10,5))\n"
            "ax.barh(names[::-1], counts[::-1], color='darkorange')\n"
            "ax.set_title('Top 15 贡献者提交数')\n"
            "plt.tight_layout()\n"
            "plt.savefig('../reports/top_authors.png', dpi=120)\n"
            "plt.show()"
        ),
        cell_md("## 4. Bug 修复规律"),
        cell_code(
            "fixes = analyzer.analyze_bugs()\n"
            "print(f'Bug 修复提交: {len(fixes)}')\n"
            "monthly = monthly_fix_count(fixes)\n"
            "m_df = pd.DataFrame({'month': list(monthly.keys()), 'count': list(monthly.values())})\n"
            "m_df['month'] = pd.to_datetime(m_df['month'])\n"
            "fig, ax = plt.subplots(figsize=(12,4))\n"
            "ax.plot(m_df['month'], m_df['count'], marker='o', linestyle='-')\n"
            "ax.set_title('Bug 修复提交月度趋势')\n"
            "ax.set_ylabel('修复数')\n"
            "plt.tight_layout()\n"
            "plt.savefig('../reports/monthly_fixes.png', dpi=120)\n"
            "plt.show()"
        ),
        cell_md("## 5. 贡献者协作图（graphviz）"),
        cell_code(
            "cg = build_contributor_graph(commits, top_n=15)\n"
            "save_dot_source(cg, '../reports/contributors.dot')\n"
            "print(cg.source[:500])"
        ),
        cell_md("## 6. 版本演化（标签时间线）"),
        cell_code(
            "tags = extract_tag_dates(REPO)\n"
            "print(f'标签总数: {len(tags)}')\n"
            "for t, d in tags[:10]:\n"
            "    print(t, d)"
        ),
        cell_md("## 7. 数据结构可视化（lolviz）"),
        cell_code(
            "report = analyzer.run()\n"
            "import dataclasses\n"
            "viz = visualize_report_dict(dataclasses.asdict(report))\n"
            "print('lolviz 可视化对象:', type(viz))"
        ),
        cell_md("## 8. 汇总报告"),
        cell_code(
            "QwertyAnalyzer.save_report(report, '../data/report.json')\n"
            "print(json.dumps(dataclasses.asdict(report), ensure_ascii=False, indent=2)[:1500])"
        ),
    ]
    nb.cells = cells
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    return nb


def main():
    here = os.path.dirname(__file__)
    nb = build()
    out = os.path.join(here, "analysis.ipynb")
    with open(out, "w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"notebook 已生成: {out}")


if __name__ == "__main__":
    main()