import pandas as pd

from analyze_issues import (
    bug_issue_ratio_yearly,
    issue_flow_yearly,
    label_counts,
)


def _make_issues():
    return pd.DataFrame({
        "number": [1, 2, 3, 4],
        "state": ["closed", "closed", "open", "closed"],
        "title": ["routing bug on /user", "docs update", "crash in dev server", "PR: add cli"],
        "user": ["a", "b", "c", "d"],
        "created_at": [
            "2010-01-01T00:00:00+00:00",
            "2010-06-01T00:00:00+00:00",
            "2011-01-01T00:00:00+00:00",
            "2011-02-01T00:00:00+00:00",
        ],
        "closed_at": [
            "2010-01-10T00:00:00+00:00",
            "2010-06-05T00:00:00+00:00",
            "",
            "2011-02-10T00:00:00+00:00",
        ],
        "is_pr": [False, False, False, True],
        "labels": ["bug", "docs", "bug|type:bug", ""],
        "comments": [3, 0, 5, 1],
        "body_len": [100, 50, 200, 80],
    })


def _prepared(df):
    df = df.copy()
    df["created_dt"] = pd.to_datetime(df["created_at"], utc=True).dt.tz_localize(None)
    df["closed_dt"] = pd.to_datetime(df["closed_at"], utc=True).dt.tz_localize(None)
    df["year"] = df["created_dt"].dt.year
    df["response_days"] = (df["closed_dt"] - df["created_dt"]).dt.total_seconds() / 86400
    return df


def test_issue_flow_yearly_excludes_prs():
    df = _prepared(_make_issues())

    flow = issue_flow_yearly(df)

    assert list(flow["year"]) == [2010, 2011]
    assert list(flow["opened"]) == [2, 1]  # PR 记录被剔除
    assert list(flow["closed"]) == [2, 0]


def test_label_counts_aggregates_pipe_separated_labels():
    df = _prepared(_make_issues())

    labels = label_counts(df, n=5)

    assert labels.iloc[0]["label"] == "bug"
    assert labels.iloc[0]["count"] == 2
    assert set(labels["label"]) >= {"bug", "docs", "type:bug"}


def test_bug_issue_ratio_yearly_counts_bug_related():
    df = _prepared(_make_issues())

    ratio = bug_issue_ratio_yearly(df)

    row_2010 = ratio[ratio["year"] == 2010].iloc[0]
    assert row_2010["total"] == 2
    assert row_2010["bug_related"] == 1  # 标题含 bug 关键词
    assert abs(row_2010["ratio"] - 0.5) < 1e-9
