import pandas as pd

from analyze_contributors import (
    core_share,
    lorenz_points,
    top_contributors,
    yearly_contributor_flow,
)


def _prepared(df):
    df = df.copy()
    df["author_dt"] = pd.to_datetime(df["author_date"], utc=True).dt.tz_localize(None)
    df["year"] = df["author_dt"].dt.year
    return df


def test_top_contributors_returns_descending_order(sample_commits):
    df = _prepared(sample_commits)

    top = top_contributors(df, n=3)

    assert list(top["author_name"]) == ["alice", "bob", "carol"]
    assert list(top["commits"]) == [3, 2, 1]


def test_lorenz_curve_starts_at_lowest_and_ends_at_one(sample_commits):
    df = _prepared(sample_commits)

    lorenz = lorenz_points(df)

    assert lorenz["author_pct"].iloc[0] == 1 / 3
    assert lorenz["commit_pct"].iloc[-1] == 1.0
    assert lorenz["commit_pct"].is_monotonic_increasing


def test_core_share_measures_top_contributors_share(sample_commits):
    df = _prepared(sample_commits)

    lorenz = lorenz_points(df)
    share = core_share(lorenz, author_pct=1 / 3)

    # alice 独占 3/6 = 50%
    assert abs(share - 0.5) < 1e-9


def test_yearly_flow_counts_new_and_retained(sample_commits):
    df = _prepared(sample_commits)

    flow = yearly_contributor_flow(df)

    row_2010 = flow[flow["year"] == 2010].iloc[0]
    row_2011 = flow[flow["year"] == 2011].iloc[0]
    assert row_2010["new"] == 2  # alice, bob 首次出现
    assert row_2010["retained"] == 0
    assert row_2011["new"] == 1  # carol
    assert row_2011["retained"] == 2  # alice, bob 再次提交
