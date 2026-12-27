"""贡献者结构分析：Top 贡献者、核心-外围结构、年度新增与留存。

产出图表（charts/）：
- contributors_top15.png       Top 15 贡献者提交数
- contributors_lorenz.png      累计提交占比曲线（核心-外围结构）
- contributors_flow.png        年度新增 / 留存贡献者
"""
import pandas as pd

from analysis_common import load_commits, save_fig, setup_chinese_font


def top_contributors(df: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    """按提交数取 Top n 贡献者。"""
    return (
        df.groupby("author_name")
        .size()
        .sort_values(ascending=False)
        .head(n)
        .rename("commits")
        .reset_index()
    )


def lorenz_points(df: pd.DataFrame) -> pd.DataFrame:
    """累计贡献占比曲线：x 为贡献者累计比例，y 为提交累计比例。"""
    counts = df.groupby("author_name").size().sort_values(ascending=False)
    total_authors = len(counts)
    total_commits = counts.sum()
    cum_authors = (pd.Series(range(1, total_authors + 1)) / total_authors)
    cum_commits = counts.cumsum() / total_commits
    return pd.DataFrame({"author_pct": cum_authors.values,
                         "commit_pct": cum_commits.values})


def core_share(lorenz: pd.DataFrame, author_pct: float = 0.10) -> float:
    """前 author_pct 比例的贡献者贡献的提交占比。"""
    idx = (lorenz["author_pct"] <= author_pct).sum() - 1
    return float(lorenz["commit_pct"].iloc[idx])


def yearly_contributor_flow(df: pd.DataFrame) -> pd.DataFrame:
    """逐年统计（按人数去重）：新增贡献者（当年首次提交）与留存贡献者。"""
    first_year = df.groupby("author_name")["year"].min().rename("first_year")
    merged = df[["author_name", "year"]].merge(first_year, on="author_name")
    rows = []
    for year, grp in merged.groupby("year"):
        by_author = grp.groupby("author_name")["first_year"].first()
        rows.append({
            "year": year,
            "new": int((by_author == year).sum()),
            "retained": int((by_author < year).sum()),
        })
    return pd.DataFrame(rows)


def plot_top15(top: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 6))
    ordered = top.sort_values("commits")
    ax.barh(ordered["author_name"], ordered["commits"], color="#4e79a7")
    ax.set_title("Flask Top 15 贡献者提交数")
    ax.set_xlabel("提交数")
    save_fig(fig, "contributors_top15.png")


def plot_lorenz(lorenz: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 7))
    ax.plot(lorenz["author_pct"], lorenz["commit_pct"],
            color="#e15759", linewidth=2, label="累计提交占比")
    ax.plot([0, 1], [0, 1], color="gray", linestyle="--",
            linewidth=1, label="完全均匀分布")
    share10 = core_share(lorenz, 0.10)
    ax.plot([0.10, 0.10], [0, share10], color="#4e79a7",
            linestyle=":", linewidth=1)
    ax.plot([0, 0.10], [share10, share10], color="#4e79a7",
            linestyle=":", linewidth=1)
    ax.scatter([0.10], [share10], color="#4e79a7", zorder=5)
    ax.annotate(f"前 10% 贡献者\n贡献 {share10:.0%} 提交",
                xy=(0.10, share10), xytext=(0.35, share10 - 0.15),
                arrowprops={"arrowstyle": "->", "color": "#4e79a7"})
    ax.set_title("Flask 核心-外围结构：累计贡献占比曲线")
    ax.set_xlabel("贡献者累计比例（按提交数降序）")
    ax.set_ylabel("提交累计比例")
    ax.legend(loc="upper left")
    save_fig(fig, "contributors_lorenz.png")


def plot_flow(flow: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 5))
    years = flow["year"].astype(str)
    ax.bar(years, flow["new"], color="#59a14f", label="新增贡献者")
    ax.bar(years, flow["retained"], bottom=flow["new"],
           color="#4e79a7", label="留存贡献者")
    ax.set_title("Flask 年度贡献者流动（新增 / 留存）")
    ax.set_xlabel("年份")
    ax.set_ylabel("贡献者数（人次）")
    ax.legend()
    ax.tick_params(axis="x", rotation=45)
    save_fig(fig, "contributors_flow.png")


def main() -> None:
    setup_chinese_font()
    df = load_commits()
    top = top_contributors(df)
    print(top.to_string(index=False))
    lorenz = lorenz_points(df)
    print(f"\n前 10% 贡献者贡献了 {core_share(lorenz):.1%} 的提交")
    print(f"前 20% 贡献者贡献了 {core_share(lorenz, 0.20):.1%} 的提交")
    plot_top15(top)
    plot_lorenz(lorenz)
    plot_flow(yearly_contributor_flow(df))


if __name__ == "__main__":
    main()
