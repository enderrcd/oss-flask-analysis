"""Bug 修复规律分析：从提交信息识别缺陷修复提交及其演化。

分类依据 commit message 关键词（词边界匹配避免误伤）：
- bug 修复: fix/fixes/fixed/bug
- 崩溃类: crash/segfault/exception
- 回归类: regression/regress
- 资源类: leak
- 安全类: cve/security/vulnerab

产出图表（charts/）：
- bugs_ratio_yearly.png    缺陷修复提交占比年度演化
- bugs_category_yearly.png 各缺陷类别提交数年度堆叠
"""
import re

import pandas as pd

from analysis_common import load_commits, save_fig, setup_chinese_font

CATEGORIES = {
    "崩溃类": re.compile(r"\b(?:crash|segfault|segmentation)\b", re.IGNORECASE),
    "回归类": re.compile(r"\bregress(?:ion|ed|es)?\b", re.IGNORECASE),
    "资源类": re.compile(r"\b(?:leak|memory leak)\b", re.IGNORECASE),
    "安全类": re.compile(r"\b(?:cve|vulnerab\w*|security)\b", re.IGNORECASE),
    "普通缺陷": re.compile(r"\b(?:fix(?:es|ed|ing)?|bug(?:s)?)\b", re.IGNORECASE),
}


def classify_bug_commits(df: pd.DataFrame) -> pd.DataFrame:
    """为每条提交标记是否缺陷修复提交及所属类别。

    类别互斥：按 CATEGORIES 顺序（具体类别优先）首个命中为准，普通缺陷兜底。
    """
    out = df[["sha", "year", "message"]].copy()
    for name in CATEGORIES:
        out[name] = False
    for name, pattern in CATEGORIES.items():
        hit = out["message"].str.contains(pattern, na=False)
        unassigned = ~out["is_bugfix"] if "is_bugfix" in out else \
            pd.Series(True, index=out.index)
        out.loc[hit & unassigned, name] = True
        out["is_bugfix"] = out[[c for c in CATEGORIES]].any(axis=1)
    return out


def bugfix_ratio_yearly(classified: pd.DataFrame) -> pd.DataFrame:
    """逐年统计缺陷修复提交数、占比与平均修复提交改动行数。"""
    rows = []
    for year, grp in classified.groupby("year"):
        rows.append({
            "year": year,
            "total": len(grp),
            "bugfix": int(grp["is_bugfix"].sum()),
            "ratio": float(grp["is_bugfix"].mean()),
        })
    return pd.DataFrame(rows)


def category_yearly(classified: pd.DataFrame) -> pd.DataFrame:
    """逐年统计各缺陷类别提交数。"""
    rows = []
    for year, grp in classified.groupby("year"):
        row = {"year": year}
        for name in CATEGORIES:
            row[name] = int(grp[name].sum())
        rows.append(row)
    return pd.DataFrame(rows)


def plot_ratio_yearly(ratio_df: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(ratio_df["year"], ratio_df["ratio"] * 100,
            marker="o", color="#e15759", linewidth=2)
    ax.set_title("Flask 缺陷修复提交占比年度演化")
    ax.set_xlabel("年份")
    ax.set_ylabel("缺陷修复提交占比（%）")
    ax.set_ylim(bottom=0)
    save_fig(fig, "bugs_ratio_yearly.png")


def plot_category_yearly(cat_df: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 5))
    bottom = pd.Series(0.0, index=cat_df.index)
    colors = ["#e15759", "#f28e2b", "#76b7b2", "#edc948", "#4e79a7"]
    for name, color in zip(CATEGORIES, colors):
        ax.bar(cat_df["year"], cat_df[name], bottom=bottom,
               color=color, label=name, width=0.8)
        bottom += cat_df[name]
    ax.set_title("Flask 各类缺陷提交年度分布")
    ax.set_xlabel("年份")
    ax.set_ylabel("提交数")
    ax.legend()
    save_fig(fig, "bugs_category_yearly.png")


def main() -> None:
    setup_chinese_font()
    df = load_commits()
    classified = classify_bug_commits(df)
    ratio_df = bugfix_ratio_yearly(classified)
    print(ratio_df.to_string(index=False))
    total_ratio = classified["is_bugfix"].mean()
    print(f"\n全期缺陷修复提交占比: {total_ratio:.1%}")
    plot_ratio_yearly(ratio_df)
    plot_category_yearly(category_yearly(classified))


if __name__ == "__main__":
    main()
