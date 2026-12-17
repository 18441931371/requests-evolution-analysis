# Requests 仓库演化规律分析

开源软件基础课程大作业。对知名开源 Python 库 [Requests](https://github.com/psf/requests) 的 git 提交历史与 bug 修复规律进行统计分析与可视化。

## 课上工具覆盖

| 工具 | 用途 | 使用位置 |
|------|------|----------|
| `subprocess` | 调用 git 子命令抽取提交元数据 | `src/git_extractor.py` |
| `git` (git log / cat-file / for-each-ref) | 提交历史、标签、文件历史 | `src/git_extractor.py` |
| `beautifulsoup4` | 解析 GitHub issues HTML | `src/bug_analyzer.py` |
| `graphviz` | 贡献者协作图、提交时间线 | `src/contributor_graph.py` |
| `lolviz` | 数据结构可视化 | `src/structure_viz.py` |
| `icontract` | 关键函数前后置契约 | `src/git_extractor.py` / `qwerty.py` |
| `coverage` | 单元测试覆盖率度量 | `tests/` |
| `jupyter` | 分析报告 notebook | `notebooks/analysis.ipynb` |
| `pandas` / `matplotlib` | 数据聚合与图表 | notebook |

## 项目结构

```
oss_homework/
├── src/
│   ├── qwerty.py            # 主分析器 QwertyAnalyzer（满足 qwerty 命名约束）
│   ├── git_extractor.py     # git 提交元数据抽取
│   ├── bug_analyzer.py      # bug 修复规律分析
│   ├── contributor_graph.py # 贡献者协作图
│   └── structure_viz.py     # lolviz 数据结构可视化
├── tests/test_qwerty.py     # 单元测试
├── notebooks/analysis.ipynb # Jupyter 分析报告
├── data/requests.git/       # 裸仓库（git clone --bare）
├── reports/                 # 输出图表与 dot 源码
├── run_analysis.py          # 命令行入口
└── 大作业报告.md            # 文档
```

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 克隆裸仓库（仅历史，不含工作区）
git clone --bare https://github.com/psf/requests.git data/requests.git

# 3. 运行分析
python run_analysis.py

# 4. 生成并打开 notebook
python notebooks/generate_notebook.py
jupyter notebook notebooks/analysis.ipynb

# 5. 测试与覆盖率
coverage run -m pytest tests/
coverage report -m
```

## qwerty 约束

主分析器类名 `QwertyAnalyzer`、报告数据类 `QwertyReport` 满足课程约束"将项目中的某个实体/类/数据库名称设置为 qwerty"。