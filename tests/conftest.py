import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))


@pytest.fixture
def sample_commits() -> "pd.DataFrame":
    import pandas as pd

    return pd.DataFrame({
        "sha": [f"sha{i}" for i in range(6)],
        "author_name": ["alice", "alice", "alice", "bob", "bob", "carol"],
        "author_email": ["a@x"] * 6,
        "author_date": [
            "2010-01-01T00:00:00+00:00",
            "2010-06-01T00:00:00+00:00",
            "2011-01-01T00:00:00+00:00",
            "2010-02-01T00:00:00+00:00",
            "2011-03-01T00:00:00+00:00",
            "2011-04-01T00:00:00+00:00",
        ],
        "committer_date": [""] * 6,
        "message": [
            "fix a crash in routing",
            "add feature x",
            "fixes regression in template",
            "normal commit",
            "fix memory leak in session",
            "prefix utils refactor",
        ],
        "insertions": [10, 20, 5, 3, 8, 1],
        "deletions": [2, 0, 1, 1, 4, 0],
        "files": [1, 2, 1, 1, 2, 1],
        "is_merge": [False] * 6,
    })
