"""主入口：执行完整分析流程并输出报告与图。"""
from __future__ import annotations

import argparse
import os
import sys

from src.qwerty import QwertyAnalyzer
from src.structure_viz import visualize_report_dict, save_lolviz_svg


def main():
    parser = argparse.ArgumentParser(description="Requests 仓库演化规律分析")
    parser.add_argument(
        "--repo",
        default=os.path.join(os.path.dirname(__file__), "data", "requests.git"),
        help="裸仓库路径",
    )
    parser.add_argument("--out", default="data", help="输出目录")
    parser.add_argument("--limit", type=int, default=5000, help="提交数上限")
    args = parser.parse_args()

    if not os.path.isdir(args.repo):
        print(f"错误：仓库路径不存在 {args.repo}", file=sys.stderr)
        print("请先运行: git clone --bare https://github.com/psf/requests.git data/requests.git")
        sys.exit(1)

    os.makedirs(args.out, exist_ok=True)

    print(f"[1/4] 加载提交元数据（上限 {args.limit}）...")
    analyzer = QwertyAnalyzer(args.repo, commit_limit=args.limit)
    commits = analyzer.load_commits()
    print(f"      共 {len(commits)} 条提交")

    print("[2/4] 识别 bug 修复提交...")
    fixes = analyzer.analyze_bugs()
    print(f"      共 {len(fixes)} 条 bug 修复提交")

    print("[3/4] 生成汇总报告...")
    report = analyzer.run()
    report_path = QwertyAnalyzer.save_report(
        report, os.path.join(args.out, "report.json")
    )
    print(f"      报告已保存: {report_path}")

    print("[4/4] 生成可视化图...")
    graphs = analyzer.render_graphs(args.out)
    for k, v in graphs.items():
        print(f"      {k}: {v}")

    try:
        import dataclasses
        report_dict = dataclasses.asdict(report)
        viz = visualize_report_dict(report_dict)
        if viz is not None:
            save_lolviz_svg(report_dict, os.path.join(args.out, "report_structure"))
            print("      lolviz 数据结构图已生成")
    except Exception as e:
        print(f"      lolviz 可视化跳过: {e}")

    print("\n=== 分析摘要 ===")
    print(f"提交总数: {report.total_commits}")
    print(f"贡献者数: {report.total_authors}")
    print(f"时间跨度: {report.first_commit_date} ~ {report.last_commit_date}")
    print(f"Bug 修复提交: {report.bug_fix_count}")
    print(f"修复类别分布: {report.bug_kind_distribution}")
    print(f"标签/版本数: {report.tag_count}")
    print(f"修复时延均值: {report.fix_latency_summary['avg_days']} 天")


if __name__ == "__main__":
    main()