"""使用 subprocess 调用 git 命令从裸仓库抽取提交元数据。

覆盖课上工具：subprocess、git（git log / git cat-file）。
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

import icontract


@dataclass(frozen=True)
class CommitMeta:
    """单条提交的元数据。"""
    sha: str
    author_name: str
    author_email: str
    author_date: datetime
    subject: str
    body: str
    files_changed: int = 0
    insertions: int = 0
    deletions: int = 0


@icontract.require(lambda repo_path: isinstance(repo_path, str) and len(repo_path) > 0)
@icontract.ensure(lambda result: isinstance(result, str))
def run_git(repo_path: str, args: list, timeout: int = 60) -> str:
    """在指定裸仓库路径上执行 git 子命令并返回 stdout。

    :param repo_path: 裸仓库目录路径
    :param args: git 子命令参数列表（不含 git 本身）
    :param timeout: 子进程超时秒数
    :return: stdout 文本
    """
    cmd = ["git", "--git-dir", repo_path] + args
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"git 命令失败: {' '.join(cmd)}\nstderr: {proc.stderr[:500]}"
        )
    return proc.stdout


def _parse_log_line(line: str) -> Optional[CommitMeta]:
    """解析 `git log --format` 自定义分隔输出的一行。"""
    if not line.strip():
        return None
    parts = line.split("\x1f")
    if len(parts) < 6:
        return None
    sha, name, email, date_str, subject, body = parts[:6]
    try:
        author_date = datetime.fromisoformat(date_str).replace(tzinfo=None)
    except ValueError:
        author_date = datetime.now()
    return CommitMeta(
        sha=sha,
        author_name=name,
        author_email=email,
        author_date=author_date,
        subject=subject,
        body=body,
    )


@icontract.require(lambda limit: limit > 0)
@icontract.ensure(lambda result, limit: len(result) <= limit)
def extract_commits(repo_path: str, limit: int = 5000) -> List[CommitMeta]:
    """抽取全部提交元数据。

    使用 `git log` 自定义字段分隔符（\\x1f 行内分隔，\\x1e 记录分隔），
    一次性拿到 sha/作者/日期/主题/正文，再逐条补统计信息。
    """
    sep = "\x1f"
    rec = "\x1e"
    fmt = sep.join(["%H", "%an", "%ae", "%aI", "%s", "%b"])
    out = run_git(
        repo_path,
        ["log", f"--format={fmt}%n", "--no-color", f"-{limit}"],
        timeout=120,
    )
    commits: List[CommitMeta] = []
    for line in out.splitlines():
        meta = _parse_log_line(line)
        if meta is not None:
            commits.append(meta)
    return commits


def extract_commit_stats(repo_path: str, sha: str) -> tuple:
    """用 git cat-file / git show 取单次提交的改动行数。

    返回 (files_changed, insertions, deletions)。
    """
    try:
        out = run_git(
            repo_path,
            ["show", "--numstat", "--format=", sha],
            timeout=30,
        )
    except RuntimeError:
        return (0, 0, 0)
    files_changed = insertions = deletions = 0
    for ln in out.splitlines():
        if not ln.strip():
            continue
        parts = ln.split("\t")
        if len(parts) >= 3:
            files_changed += 1
            try:
                insertions += int(parts[0]) if parts[0] != "-" else 0
                deletions += int(parts[1]) if parts[1] != "-" else 0
            except ValueError:
                pass
    return (files_changed, insertions, deletions)


def extract_tag_dates(repo_path: str) -> List[tuple]:
    """抽取所有标签及其打标签日期，用于版本演化分析。"""
    out = run_git(
        repo_path,
        ["for-each-ref", "--format=%(refname:short)\x1f%(creatordate:iso-strict)", "refs/tags"],
        timeout=30,
    )
    result = []
    for ln in out.splitlines():
        if "\x1f" not in ln:
            continue
        tag, date_str = ln.split("\x1f", 1)
        try:
            dt = datetime.fromisoformat(date_str).replace(tzinfo=None)
        except ValueError:
            continue
        result.append((tag, dt))
    return result


def extract_file_history(repo_path: str, path: str, limit: int = 200) -> List[CommitMeta]:
    """抽取指定文件的提交历史，用于热点文件演化分析。"""
    sep = "\x1f"
    fmt = sep.join(["%H", "%an", "%ae", "%aI", "%s", "%b"])
    try:
        out = run_git(
            repo_path,
            ["log", f"--format={fmt}%n", f"-{limit}", "--", path],
            timeout=60,
        )
    except RuntimeError:
        return []
    commits = []
    for ln in out.splitlines():
        meta = _parse_log_line(ln)
        if meta is not None:
            commits.append(meta)
    return commits