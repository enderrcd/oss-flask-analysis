"""版本发布节奏分析：从本地 git 仓库提取 tag 时间线。

产出图表（charts/）：
- releases_timeline.png   版本发布时间线（按 minor 版本阶梯）
- releases_interval.png   相邻版本间隔天数分布
"""
import re
import subprocess
from pathlib import Path

import pandas as pd

from analysis_common import DATA, save_fig, setup_chinese_font

REPO_PATH = DATA / "flask-repo"
TAG_RE = re.compile(r"^(\d+)\.(\d+)(?:\.(\d+))?$")


def fetch_tags(repo_path: Path = REPO_PATH) -> pd.DataFrame:
    """通过 git for-each-ref 提取 tag 名与创建日期，解析版本号。"""
    proc = subprocess.run(
        ["git", "for-each-ref", "refs/tags",
         "--format=%(refname:short)\x1f%(creatordate:iso-strict)"],
        cwd=repo_path, capture_output=True, check=True)
    rows = []
    for line in proc.stdout.decode("utf-8", errors="replace").splitlines():
        name, _, date = line.partition("\x1f")
        m = TAG_RE.match(name)
        if not m:
            continue
        rows.append({
            "tag": name,
            "major": int(m.group(1)),
            "minor": int(m.group(2)),
            "patch": int(m.group(3) or 0),
            "date": date,
        })
    df = pd.DataFrame(rows)
    df["dt"] = pd.to_datetime(df["date"], utc=True).dt.tz_localize(None)
    return df.sort_values("dt").reset_index(drop=True)


def release_stats(tags: pd.DataFrame) -> pd.DataFrame:
    """相邻版本间隔天数、每年发布数、发布版本号。"""
    tags = tags.copy()
    tags["interval_days"] = tags["dt"].diff().dt.total_seconds() / 86400
    yearly = (
        tags.groupby(tags["dt"].dt.year)
        .agg(releases=("tag", "count"))
        .reset_index()
        .rename(columns={"dt": "year"})
    )
    return tags, yearly


def plot_timeline(tags: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(tags["dt"], tags["minor"] + tags["patch"] / 100,
            marker="o", markersize=4, linewidth=1, color="#4e79a7")
    ax.set_title("Flask 版本发布时间线（2010-2026）")
    ax.set_xlabel("发布时间")
    ax.set_ylabel("minor.patch 版本号")
    save_fig(fig, "releases_timeline.png")


def plot_interval(tags: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    intervals = tags["interval_days"].dropna()
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.hist(intervals, bins=30, color="#76b7b2", edgecolor="white")
    ax.axvline(intervals.median(), color="#e15759", linestyle="--",
               label=f"中位数 {intervals.median():.0f} 天")
    ax.set_title("Flask 相邻版本发布间隔分布")
    ax.set_xlabel("间隔（天）")
    ax.set_ylabel("版本对数量")
    ax.legend()
    save_fig(fig, "releases_interval.png")


def main() -> None:
    setup_chinese_font()
    tags, yearly = release_stats(fetch_tags())
    print(f"共 {len(tags)} 个版本 tag")
    print(yearly.to_string(index=False))
    print(f"\n平均发布间隔: {tags['interval_days'].mean():.1f} 天, "
          f"中位数: {tags['interval_days'].median():.1f} 天")
    plot_timeline(tags)
    plot_interval(tags)


if __name__ == "__main__":
    main()
