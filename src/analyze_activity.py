"""提交活跃度分析：年度/月度提交数与代码行变更趋势。

产出图表（charts/）：
- activity_yearly_commits.png   年度提交数量柱状图
- activity_yearly_lines.png     年度增删行数镜像条形图
- activity_monthly_trend.png    月度提交数趋势（12 个月滚动均值）
"""
import pandas as pd

from analysis_common import load_commits, save_fig, setup_chinese_font


def yearly_stats(df: pd.DataFrame) -> pd.DataFrame:
    """按年聚合提交数、增删行数、涉及文件数与活跃贡献者数。"""
    return (
        df.groupby("year")
        .agg(
            commits=("sha", "count"),
            insertions=("insertions", "sum"),
            deletions=("deletions", "sum"),
            files=("files", "sum"),
            authors=("author_name", "nunique"),
        )
        .reset_index()
    )


def monthly_series(df: pd.DataFrame) -> pd.Series:
    """月度提交数序列（PeriodIndex -> datetime），绘图用。"""
    s = df.groupby("month").size()
    s.index = s.index.to_timestamp()
    return s


def plot_yearly_commits(yearly: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(yearly["year"].astype(str), yearly["commits"], color="#4e79a7")
    ax.set_title("Flask 年度提交数量（2010-2026）")
    ax.set_xlabel("年份")
    ax.set_ylabel("提交数")
    ax.bar_label(bars, fontsize=8)
    ax.tick_params(axis="x", rotation=45)
    save_fig(fig, "activity_yearly_commits.png")


def plot_yearly_lines(yearly: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 5))
    years = yearly["year"].astype(str)
    ax.bar(years, yearly["insertions"], color="#59a14f", label="新增行")
    ax.bar(years, -yearly["deletions"], color="#e15759", label="删除行")
    ax.axhline(0, color="black", linewidth=0.6)
    ax.set_title("Flask 年度代码行变更（新增 / 删除）")
    ax.set_xlabel("年份")
    ax.set_ylabel("行数（删除为负）")
    ax.legend()
    ax.tick_params(axis="x", rotation=45)
    save_fig(fig, "activity_yearly_lines.png")


def plot_monthly_trend(monthly: pd.Series) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(monthly.index, monthly.values, color="#c9d6e4",
            linewidth=0.8, label="月度提交数")
    ax.plot(monthly.index, monthly.rolling(12).mean(),
            color="#4e79a7", linewidth=2, label="12 个月滚动均值")
    ax.set_title("Flask 月度提交活跃度（2010-2026）")
    ax.set_xlabel("时间")
    ax.set_ylabel("提交数")
    ax.legend()
    save_fig(fig, "activity_monthly_trend.png")


def main() -> None:
    setup_chinese_font()
    df = load_commits()
    yearly = yearly_stats(df)
    print(yearly.to_string(index=False))
    plot_yearly_commits(yearly)
    plot_yearly_lines(yearly)
    plot_monthly_trend(monthly_series(df))


if __name__ == "__main__":
    main()
