"""采集 pallets/flask 全部 issues → data/issues.csv

需要 GITHUB_TOKEN 环境变量（匿名额度 60 请求/小时不够用）。
支持断点续爬：已采集的 number 跳过。
"""
import csv
import os
import socket
import sys
from pathlib import Path

from github import Github

# 校园网 DNS 返回的 api.github.com IP（20.205.243.168）被阻断，
# 改用官方 IP 段内可用地址直连（140.82.112.5 实测可用）。
_real_getaddrinfo = socket.getaddrinfo

# Windows 注册表里的系统代理（Vortex 加速器 127.0.0.1:7897）会给
# requests 返回坏证书，这里强制清空代理环境变量并全局直连。
os.environ.pop("HTTP_PROXY", None)
os.environ.pop("HTTPS_PROXY", None)
os.environ.pop("ALL_PROXY", None)
os.environ["NO_PROXY"] = "*"


def _forced_getaddrinfo(host, *args, **kwargs):
    if host == "api.github.com":
        host = "140.82.112.5"
    return _real_getaddrinfo(host, *args, **kwargs)


socket.getaddrinfo = _forced_getaddrinfo

ROOT = Path(__file__).resolve().parent.parent
OUT_CSV = ROOT / "data" / "issues.csv"

FIELDS = ["number", "state", "title", "user", "created_at",
          "closed_at", "is_pr", "labels", "comments", "body_len"]


def load_done() -> set:
    if not OUT_CSV.exists():
        return set()
    with OUT_CSV.open(encoding="utf-8", newline="") as f:
        return {int(row["number"]) for row in csv.DictReader(f)}


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("缺少 GITHUB_TOKEN 环境变量，匿名额度不足以抓取全部 issues")
        sys.exit(1)
    g = Github(token)
    repo = g.get_repo("pallets/flask")
    done = load_done()
    n_new = 0
    new_file = not OUT_CSV.exists()
    with OUT_CSV.open("a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        issues = repo.get_issues(state="all", sort="created", direction="asc")
        for issue in issues:
            if issue.number in done:
                continue
            writer.writerow({
                "number": issue.number,
                "state": issue.state,
                "title": issue.title.replace("\n", " ")[:300],
                "user": issue.user.login if issue.user else "",
                "created_at": issue.created_at.isoformat(),
                "closed_at": issue.closed_at.isoformat() if issue.closed_at else "",
                "is_pr": issue.pull_request is not None,
                "labels": "|".join(l.name for l in issue.labels),
                "comments": issue.comments,
                "body_len": len(issue.body) if issue.body else 0,
            })
            n_new += 1
            if n_new % 100 == 0:
                print(f"+{n_new} new issues", flush=True)
    print(f"done: {n_new} new issues, total {len(done) + n_new}")


if __name__ == "__main__":
    main()
