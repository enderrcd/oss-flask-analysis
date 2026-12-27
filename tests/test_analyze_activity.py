import pandas as pd

from analyze_activity import monthly_series, yearly_stats


def test_yearly_stats_aggregates_counts_and_sums(sample_commits):
    df = sample_commits
    df["author_dt"] = pd.to_datetime(df["author_date"], utc=True).dt.tz_localize(None)
    df["year"] = df["author_dt"].dt.year
    df["month"] = df["author_dt"].dt.to_period("M")

    result = yearly_stats(df)

    assert list(result["year"]) == [2010, 2011]
    assert list(result["commits"]) == [3, 3]
    assert list(result["insertions"]) == [33, 14]
    assert list(result["deletions"]) == [3, 5]
    assert list(result["authors"]) == [2, 3]


def test_monthly_series_has_datetime_index(sample_commits):
    df = sample_commits
    df["author_dt"] = pd.to_datetime(df["author_date"], utc=True).dt.tz_localize(None)
    df["month"] = df["author_dt"].dt.to_period("M")

    series = monthly_series(df)

    assert isinstance(series.index, pd.DatetimeIndex)
    assert series.sum() == len(df)
