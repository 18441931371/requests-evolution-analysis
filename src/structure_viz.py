"""用 lolviz 可视化分析器内部数据结构，辅助理解分析流程。

覆盖课上工具：lolviz。
"""
from __future__ import annotations

from typing import Optional

try:
    from lolviz import lolviz
except ImportError:
    lolviz = None


def visualize_commit_structure(commit) -> Optional[object]:
    """用 lolviz 可视化单条 CommitMeta 数据类实例。"""
    if lolviz is None:
        return None
    return lolviz(commit)


def visualize_report_dict(report_dict: dict) -> Optional[object]:
    """用 lolviz 可视化报告字典的嵌套结构。"""
    if lolviz is None:
        return None
    return lolviz(report_dict)


def save_lolviz_svg(obj, path: str) -> Optional[str]:
    """将 lolviz 生成的 graphviz 对象保存为 svg（需 dot 可执行）。"""
    if lolviz is None:
        return None
    g = lolviz(obj)
    try:
        return g.render(filename=path, format="svg", cleanup=False)
    except Exception:
        with open(path + ".dot", "w", encoding="utf-8") as f:
            f.write(g.source)
        return path + ".dot"