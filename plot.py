"""生成分析图表到 reports/ 目录（不依赖 jupyter 执行）。"""
import os
import sys
import traceback
from collections import Counter

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

for font in ["Microsoft YaHei", "SimHei", "SimSun"]:
    try:
        matplotlib.font_manager.findfont(font, fallback_to_default=False)
        plt.rcParams["font.sans-serif"] = [font]
        plt.rcParams["axes.unicode_minus"] = False
        break
    except Exception:
        continue

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.git_extractor import extract_commits, extract_tag_dates
from src.bug_analyzer import extract_bug_fixes, monthly_fix_count


def main():
    repo = os.path.join(os.path.dirname(__file__), "data", "requests.git")
    out = os.path.join(os.path.dirname(__file__), "reports")
    os.makedirs(out, exist_ok=True)

    commits = extract_commits(repo, 5000)
    fixes = extract_bug_fixes(commits)

    dates = [c.author_date for c in commits]
    df = pd.DataFrame({"date": dates})
    df["year"] = df["date"].dt.year
    yearly = df.groupby("year").size()
    fig, ax = plt.subplots(figsize=(10, 4))
    yearly.plot(kind="bar", ax=ax, color="steelblue")
    ax.set_title("Requests 年度提交量")
    ax.set_ylabel("提交数")
    plt.tight_layout()
    plt.savefig(os.path.join(out, "yearly_commits.png"), dpi=120)
    plt.close()

    authors = Counter(c.author_name for c in commits)
    names, counts = zip(*authors.most_common(15))
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.barh(names[::-1], counts[::-1], color="darkorange")
    ax.set_title("Top 15 贡献者提交数")
    plt.tight_layout()
    plt.savefig(os.path.join(out, "top_authors.png"), dpi=120)
    plt.close()

    monthly = monthly_fix_count(fixes)
    m = pd.DataFrame({"month": list(monthly.keys()), "count": list(monthly.values())})
    m["month"] = pd.to_datetime(m["month"])
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(m["month"], m["count"], marker="o", linestyle="-")
    ax.set_title("Bug 修复提交月度趋势")
    ax.set_ylabel("修复数")
    plt.tight_layout()
    plt.savefig(os.path.join(out, "monthly_fixes.png"), dpi=120)
    plt.close()

    dist = Counter(f.fix_kind for f in fixes)
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.pie(dist.values(), labels=dist.keys(), autopct="%1.1f%%")
    ax.set_title("Bug 修复类别分布")
    plt.tight_layout()
    plt.savefig(os.path.join(out, "fix_kind_pie.png"), dpi=120)
    plt.close()

    tags = extract_tag_dates(repo)
    td = pd.DataFrame(tags, columns=["tag", "date"]).sort_values("date")
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(td["date"], range(len(td)), marker=".")
    ax.set_title("Requests 版本发布时间线")
    ax.set_ylabel("累计版本数")
    plt.tight_layout()
    plt.savefig(os.path.join(out, "version_timeline.png"), dpi=120)
    plt.close()

    print("图表已生成:", os.listdir(out))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise