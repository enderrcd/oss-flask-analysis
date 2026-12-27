import pandas as pd

from analyze_releases import fetch_tags, release_stats


def _make_tags():
    return pd.DataFrame({
        "tag": ["0.1", "0.2", "1.0", "1.1.1", "not-a-tag"],
        "major": [0, 0, 1, 1, 0],
        "minor": [1, 2, 0, 1, 0],
        "patch": [0, 0, 0, 1, 0],
        "date": [
            "2010-04-01T00:00:00+00:00",
            "2010-05-01T00:00:00+00:00",
            "2011-01-01T00:00:00+00:00",
            "2011-02-01T00:00:00+00:00",
            "2011-03-01T00:00:00+00:00",
        ],
    })


def test_release_stats_computes_intervals():
    tags = _make_tags()
    tags["dt"] = pd.to_datetime(tags["date"], utc=True).dt.tz_localize(None)

    with_interval, yearly = release_stats(tags)

    assert with_interval["interval_days"].iloc[1] == 30.0
    assert with_interval["interval_days"].iloc[0] != with_interval["interval_days"].iloc[0]  # NaN
    assert list(yearly["releases"]) == [2, 3]


def test_fetch_tags_returns_parsed_real_tags():
    tags = fetch_tags()

    assert len(tags) >= 50
    assert tags["dt"].is_monotonic_increasing
    assert (tags["major"] >= 0).all()
    # Flask 首版 0.1，主版本含 1、2、3
    assert set(tags["major"]) <= {0, 1, 2, 3}
