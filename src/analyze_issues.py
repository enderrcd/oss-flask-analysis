"""Issue 规律分析：提交/关闭流量、响应时间、标签分布。

依赖 data/issues.csv（collect_issues.py 产出，需 GitHub Token）。

产出图表（charts/）：
- issues_flow_yearly.png     年度新增 / 关闭 issue 数（不含 PR）
- issues_response_time.png   关闭时长分布（对数箱线，按年）
- issues_labels_top.png      Top 10 标签使用频次
"""
import sys

import pandas as pd

from analysis_common import DATA, load_commits, save_fig, setup_chinese_font


def load_issues() -> pd.DataFrame:
    """读取 issues.csv 并补充日期维度列，数据缺失时退出。"""
    path = DATA / "issues.csv"
    if not path.exists():
        print(f"缺少 {path}，请先运行 collect_issues.py（需要 GITHUB_TOKEN）")
        sys.exit(1)
    df = pd.read_csv(path)
    df["created_dt"] = pd.to_datetime(df["created_at"], utc=True).dt.tz_localize(None)
    df["closed_dt"] = pd.to_datetime(df["closed_at"], utc=True).dt.tz_localize(None)
    df["year"] = df["created_dt"].dt.year
    df["response_days"] = (df["closed_dt"] - df["created_dt"]).dt.total_seconds() / 86400
    return df


def issue_flow_yearly(df: pd.DataFrame) -> pd.DataFrame:
    """逐年统计新增与关闭的纯 issue 数（剔除 PR）。"""
    issues = df[~df["is_pr"]]
    rows = []
    for year, grp in issues.groupby("year"):
        rows.append({
            "year": year,
            "opened": len(grp),
            "closed": int(grp["closed_dt"].notna().sum()),
        })
    return pd.DataFrame(rows)


def label_counts(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Top n 标签使用频次。"""
    counts: dict[str, int] = {}
    for labels in df["labels"].fillna(""):
        for label in labels.split("|"):
            if label:
                counts[label] = counts.get(label, 0) + 1
    return (
        pd.Series(counts)
        .sort_values(ascending=False)
        .head(n)
        .rename("count")
        .reset_index()
        .rename(columns={"index": "label"})
    )


def bug_issue_ratio_yearly(df: pd.DataFrame) -> pd.DataFrame:
    """逐年统计缺陷类 issue 占比（label 或标题含 bug 关键词）。"""
    mask = df["labels"].fillna("").str.contains("bug", case=False) | \
        df["title"].fillna("").str.contains(r"\bbug\b|\bfix\b|\bcrash\b",
                                            case=False, regex=True)
    rows = []
    for year, grp in df.groupby("year"):
        rows.append({
            "year": year,
            "total": len(grp),
            "bug_related": int(mask.loc[grp.index].sum()),
            "ratio": float(mask.loc[grp.index].mean()),
        })
    return pd.DataFrame(rows)


def plot_flow_yearly(flow: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 5))
    years = flow["year"].astype(str)
    width = 0.4
    x = range(len(flow))
    ax.bar([i - width / 2 for i in x], flow["opened"], width,
           color="#59a14f", label="新增")
    ax.bar([i + width / 2 for i in x], flow["closed"], width,
           color="#4e79a7", label="关闭")
    ax.set_xticks(list(x))
    ax.set_xticklabels(years)
    ax.set_title("Flask 年度 Issue 新增 / 关闭数量")
    ax.set_xlabel("年份")
    ax.set_ylabel("Issue 数")
    ax.legend()
    ax.tick_params(axis="x", rotation=45)
    save_fig(fig, "issues_flow_yearly.png")


def plot_response_time(df: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    closed = df[df["response_days"].notna() & (df["response_days"] >= 0)]
    closed = closed[closed["response_days"] <= closed["response_days"].quantile(0.98)]
    fig, ax = plt.subplots(figsize=(10, 5))
    yearly = [grp["response_days"] for _, grp in closed.groupby("year") if len(grp) > 20]
    labels = [str(grp["year"].iloc[0]) for _, grp in closed.groupby("year") if len(grp) > 20]
    ax.boxplot(yearly, tick_labels=labels, showfliers=False)
    ax.set_title("Flask Issue 关闭时长分布（按年，截断 98 分位）")
    ax.set_xlabel("年份")
    ax.set_ylabel("关闭时长（天）")
    ax.tick_params(axis="x", rotation=45)
    save_fig(fig, "issues_response_time.png")


def plot_labels_top(labels: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 5))
    ordered = labels.sort_values("count")
    ax.barh(ordered["label"], ordered["count"], color="#f28e2b")
    ax.set_title("Flask Top 10 Issue 标签使用频次")
    ax.set_xlabel("使用次数")
    save_fig(fig, "issues_labels_top.png")


def main() -> None:
    setup_chinese_font()
    df = load_issues()
    print(f"共 {len(df)} 条 issue/PR 记录")
    flow = issue_flow_yearly(df)
    print(flow.to_string(index=False))
    print(label_counts(df).to_string(index=False))
    bug_df = bug_issue_ratio_yearly(df)
    print(bug_df.to_string(index=False))
    plot_flow_yearly(flow)
    plot_response_time(df)
    plot_labels_top(label_counts(df))


if __name__ == "__main__":
    main()
