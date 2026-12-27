"""采集 Flask 仓库全部提交历史 → data/commits.csv

使用原生 git log --numstat 单次导出全部提交，避免逐提交调用
git show 的性能开销与多进程并发写 .git/config 的锁冲突。
"""
import csv
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO_PATH = ROOT / "data" / "flask-repo"
OUT_CSV = ROOT / "data" / "commits.csv"

FIELDS = ["sha", "author_name", "author_email", "author_date",
          "committer_date", "message", "insertions", "deletions",
          "files", "is_merge"]

SEP = "\x1f"
FORMAT = "@@%H{sep}%p{sep}%an{sep}%ae{sep}%aI{sep}%cI{sep}%s".format(sep=SEP)
COMMIT_RE = re.compile(
    r"^@@([0-9a-f]{40})" + SEP + r"([0-9a-f ]*)" + SEP + r"(.*)" + SEP +
    r"(.*)" + SEP + r"(.*)" + SEP + r"(.*)" + SEP + r"(.*)$")
NUMSTAT_RE = re.compile(r"^(\d+|-)\t(\d+|-)\t.+$")


def parse_commits(text):
    rows = []
    cur = None
    for line in text.splitlines():
        if line.startswith("@@"):
            if cur is not None:
                rows.append(cur)
            m = COMMIT_RE.match(line)
            if m:
                sha, parents, author, email, adate, cdate, msg = m.groups()
                cur = {
                    "sha": sha, "author_name": author, "author_email": email,
                    "author_date": adate, "committer_date": cdate,
                    "message": msg, "insertions": 0, "deletions": 0,
                    "files": 0, "is_merge": len(parents.split()) > 1,
                }
        elif cur is not None:
            m = NUMSTAT_RE.match(line)
            if m:
                add, dele = m.group(1), m.group(2)
                cur["insertions"] += int(add) if add != "-" else 0
                cur["deletions"] += int(dele) if dele != "-" else 0
                cur["files"] += 1
    if cur is not None:
        rows.append(cur)
    return rows


def main():
    proc = subprocess.run(
        ["git", "log", "--reverse", "--date=iso-strict",
         f"--format={FORMAT}", "--numstat"],
        cwd=REPO_PATH, capture_output=True)
    text = proc.stdout.decode("utf-8", errors="replace")
    rows = parse_commits(text)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"total commits: {len(rows)}")


if __name__ == "__main__":
    main()
