# 基于提交历史的 Flask 开源仓库演化分析

《开源软件基础》课程大作业：以 pallets/flask 仓库 2010 年 4 月至 2026 年 10 月的 5566 条提交记录、5659 条 Issue 记录与 60 个版本发布数据为对象，从提交活跃度、贡献者结构、缺陷修复规律、发布节奏与 Issue 流量五个维度分析开源项目的演化特征；并使用 hypothesis 对 Flask 依赖库 Werkzeug 的 14 个解析函数开展模糊测试，发现 `parse_cookie` 崩溃缺陷并上报 [pallets/werkzeug#3355](https://github.com/pallets/werkzeug/issues/3355)。

## 团队成员与分工

| 成员 | 学号 | GitHub | 角色 | 负责内容 |
|---|---|---|---|---|
| 任诚达 | 20242081170 | [enderrcd](https://github.com/enderrcd) | 组长 | 数据采集与五维演化分析（8 个源码文件、13 张图表、2 份数据集） |
| 刘铭哲 | 20242081432 | [sounyosan](https://github.com/sounyosan) | 组员 | Werkzeug 模糊测试与缺陷复现、单元测试、课程报告 |

详细模块划分与提交记录见 [docs/分工说明.md](docs/分工说明.md)。

## 项目结构

```
├── data/
│   ├── commits.csv        # 5566 条提交记录（git log --numstat 导出）
│   └── issues.csv         # 5659 条 Issue 记录（GitHub REST API 断点续爬）
├── src/
│   ├── collect_commits.py # 提交历史采集
│   ├── collect_issues.py  # Issue 采集
│   ├── analysis_common.py # 公共数据加载与绘图配置
│   ├── analyze_activity.py      # 提交活跃度分析
│   ├── analyze_contributors.py  # 贡献者结构分析
│   ├── analyze_bugs.py          # 缺陷修复规律分析
│   ├── analyze_releases.py      # 版本发布节奏分析
│   ├── analyze_issues.py        # Issue 规律分析
│   ├── fuzz_werkzeug.py         # Werkzeug 模糊测试（14 个目标）
│   └── repro_parse_cookie_bug.py # parse_cookie 缺陷最小复现
├── tests/                 # 15 个 pytest 单元测试
├── charts/                # 13 张分析图表
├── docs/
│   ├── report.md          # 课程报告（Markdown 源文件）
│   ├── report.pdf         # 课程报告（PDF，12 页）
│   ├── 分工说明.md        # 团队分工说明
│   └── werkzeug_issue_draft.md # 缺陷上报草稿
└── requirements.txt
```

## 运行方式

```bash
pip install -r requirements.txt
```

| 任务 | 命令 |
|---|---|
| 运行单元测试 | `pytest` |
| 复现 parse_cookie 缺陷 | `python src/repro_parse_cookie_bug.py` |
| 运行模糊测试 | `python src/fuzz_werkzeug.py --examples 3000`（另需 `pip install hypothesis`） |
| 运行全部分析并出图 | 依次执行 5 个 `python src/analyze_*.py`，读取 `data/*.csv`，图表输出到 `charts/` |
| 重新采集数据（需网络） | `python src/collect_commits.py`、`python src/collect_issues.py`（需本地克隆 flask 仓库到 `data/flask-repo/`，已被 .gitignore 忽略） |
| 重新生成报告 PDF | 进入 `docs/` 目录后执行 `pandoc report.md -o report.pdf --pdf-engine=xelatex -V CJKmainfont="Microsoft YaHei" -V fontsize=11pt -V geometry:margin=2.5cm` |
