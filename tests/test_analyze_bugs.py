import pandas as pd

from analyze_bugs import bugfix_ratio_yearly, category_yearly, classify_bug_commits


def _prepared(df):
    df = df.copy()
    df["author_dt"] = pd.to_datetime(df["author_date"], utc=True).dt.tz_localize(None)
    df["year"] = df["author_dt"].dt.year
    return df


def test_classify_marks_fix_related_commits(sample_commits):
    df = _prepared(sample_commits)

    result = classify_bug_commits(df)

    # "fix a crash in routing" → 崩溃类（优先于普通缺陷）
    assert result.loc[0, "is_bugfix"]
    assert result.loc[0, "崩溃类"]
    # "fixes regression in template" → 回归类
    assert result.loc[2, "回归类"]
    assert result.loc[2, "is_bugfix"]
    # "add feature x" → 非缺陷
    assert not result.loc[1, "is_bugfix"]
    # "prefix utils refactor" → 词边界避免误伤
    assert not result.loc[5, "is_bugfix"]
    assert not result.loc[5, "普通缺陷"]


def test_classify_matches_leak_and_security(sample_commits):
    df = _prepared(sample_commits)

    result = classify_bug_commits(df)

    assert result.loc[4, "资源类"]
    assert result.loc[4, "is_bugfix"]


def test_bugfix_ratio_yearly_computes_ratio(sample_commits):
    df = _prepared(sample_commits)

    ratio = bugfix_ratio_yearly(classify_bug_commits(df))

    row_2010 = ratio[ratio["year"] == 2010].iloc[0]
    assert row_2010["total"] == 3
    assert row_2010["bugfix"] == 1
    assert abs(row_2010["ratio"] - 1 / 3) < 1e-9


def test_category_yearly_sums_each_category(sample_commits):
    df = _prepared(sample_commits)

    cat = category_yearly(classify_bug_commits(df))

    total_2010 = cat[cat["year"] == 2010].iloc[0]
    assert total_2010["崩溃类"] == 1
    assert total_2010["普通缺陷"] == 0
    total_2011 = cat[cat["year"] == 2011].iloc[0]
    assert total_2011["回归类"] == 1
    assert total_2011["资源类"] == 1
