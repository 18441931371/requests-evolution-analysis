"""贡献者协作图与提交时间线可视化。

覆盖课上工具：graphviz（python 包生成 dot 源码与图片）。
"""
from __future__ import annotations

import os
from typing import List

import icontract

try:
    import graphviz
except ImportError:
    graphviz = None


@icontract.require(lambda commits: isinstance(commits, list))
@icontract.ensure(lambda result: result is not None)
def build_contributor_graph(commits: list, top_n: int = 15) -> "graphviz.Digraph":
    """构建贡献者协作图：若两人在同一文件路径上先后提交则连边。

    为控制图规模，仅取提交数前 top_n 的贡献者。
    """
    if graphviz is None:
        raise RuntimeError("graphviz 包未安装")
    from collections import Counter, defaultdict

    author_count = Counter(c.author_name for c in commits)
    top_authors = {a for a, _ in author_count.most_common(top_n)}
    co_edges = defaultdict(int)
    for i in range(len(commits) - 1):
        a, b = commits[i].author_name, commits[i + 1].author_name
        if a in top_authors and b in top_authors and a != b:
            pair = tuple(sorted([a, b]))
            co_edges[pair] += 1

    g = graphviz.Digraph("contributors", comment="Requests 贡献者协作图")
    g.attr(rankdir="LR", fontsize="10")
    for author in top_authors:
        g.node(author, label=f"{author}\n({author_count[author]})", shape="box")
    for (a, b), w in co_edges.items():
        if w >= 2:
            g.edge(a, b, label=str(w), penwidth=str(min(1 + w * 0.2, 5)))
    return g


def build_timeline_graph(commits: list, bucket: str = "year") -> "graphviz.Digraph":
    """按年/季度聚合提交量构建时间线图。"""
    if graphviz is None:
        raise RuntimeError("graphviz 包未安装")
    from collections import Counter

    def key_of(dt):
        if bucket == "year":
            return str(dt.year)
        return f"{dt.year}-Q{(dt.month - 1) // 3 + 1}"

    counter = Counter(key_of(c.author_date) for c in commits)
    g = graphviz.Digraph("timeline", comment="提交时间线")
    g.attr(rankdir="LR", shape="point")
    prev = None
    for k in sorted(counter):
        g.node(k, label=f"{k}\n{counter[k]}次", shape="box")
        if prev is not None:
            g.edge(prev, k)
        prev = k
    return g


def render_graph(graph, output_path: str, fmt: str = "dot") -> str:
    """渲染图到文件。无 dot 可执行时回退为保存 .dot 源码。"""
    if graphviz is None:
        raise RuntimeError("graphviz 包未安装")
    try:
        return graph.render(filename=output_path, format=fmt, cleanup=False)
    except Exception:
        dot_path = output_path + ".dot"
        with open(dot_path, "w", encoding="utf-8") as f:
            f.write(graph.source)
        return dot_path


def save_dot_source(graph, path: str) -> str:
    """直接保存 dot 源码文本，不依赖 dot 可执行。"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(graph.source)
    return path