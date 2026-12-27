"""Werkzeug 纯解析函数的 hypothesis 模糊测试。

对每个目标函数声明不变量，hypothesis 生成边界输入（Unicode、超长串、
控制字符等）并自动收缩失败用例。任何未预期异常或断言失败都会被捕获
并输出最小复现输入，用于向 pallets/werkzeug 报告真实缺陷。

运行：python src/fuzz_werkzeug.py [--examples N]
"""
import argparse
import traceback
from dataclasses import dataclass, field

import hypothesis
from hypothesis import Verbosity, given, settings, strategies as st


@dataclass
class Target:
    name: str
    fn: object
    examples: int = 500


@dataclass
class RunResult:
    name: str
    passed: int
    failed: bool
    error: str = ""
    shrinking: list = field(default_factory=list)


def run_target(target: Target) -> RunResult:
    """执行单个 fuzz 目标，捕获失败并返回结果。"""
    stats = {"passed": 0, "failed": None}

    def wrapper():
        @given(st.data())
        @settings(
            max_examples=target.examples,
            deadline=None,
            verbosity=Verbosity.normal,
            database=None,
        )
        def _inner(data):
            stats["passed"] += 1
            target.fn(data)

        try:
            _inner()
        except Exception as exc:  # hypothesis 报告失败后从这里冒出
            stats["failed"] = exc

    wrapper()
    result = RunResult(name=target.name, passed=stats["passed"],
                       failed=stats["failed"] is not None)
    if stats["failed"] is not None:
        result.error = str(stats["failed"])[:500]
    return result


def make_targets() -> list[Target]:
    """构建全部 fuzz 目标。

    parse_cookie 已发现真实缺陷（见 repro_parse_cookie_bug.py），
    不再纳入避免重复报告同一失败。
    """

    def iri_to_uri_ascii_output(data):
        from werkzeug.urls import iri_to_uri

        s = data.draw(st.text(max_size=1000))
        out = iri_to_uri(s)
        assert isinstance(out, str)
        assert out.isascii()  # IRI→URI 的核心契约：产出纯 ASCII

    def parse_options_header_stable(data):
        from werkzeug.http import parse_options_header

        s = data.draw(st.text())
        value, options = parse_options_header(s)
        assert isinstance(value, str)
        assert isinstance(options, dict)

    def parse_list_header_stable(data):
        from werkzeug.http import parse_list_header

        s = data.draw(st.text())
        result = parse_list_header(s)
        assert isinstance(result, list)
        assert all(isinstance(item, str) for item in result)

    def parse_dict_header_stable(data):
        from werkzeug.http import parse_dict_header

        s = data.draw(st.text(max_size=2000))
        result = parse_dict_header(s)
        assert isinstance(result, dict)

    def urlsplit_stable(data):
        from werkzeug.urls import urlsplit

        s = data.draw(st.text(max_size=2000))
        parsed = urlsplit(s)
        assert isinstance(parsed.scheme, str)
        assert isinstance(parsed.netloc, str)
        # 解析出的 scheme 必须是输入的前缀（标准库会小写化 scheme）
        if parsed.scheme:
            assert s.lower().startswith(parsed.scheme)

    def routing_match_no_unexpected_exception(data):
        from werkzeug.exceptions import HTTPException
        from werkzeug.routing import Map, Rule

        path = data.draw(st.text(max_size=500))
        rules = Map([
            Rule("/", endpoint="index"),
            Rule("/user/<int:uid>", endpoint="user"),
            Rule("/post/<path:slug>", endpoint="post"),
        ])
        adapter = rules.bind("example.com")
        try:
            adapter.match(path)
        except HTTPException:
            pass  # 404/405 是合法路由结果
        except (SystemExit, KeyboardInterrupt):
            raise

    def quote_unquote_roundtrip(data):
        from werkzeug.urls import quote, unquote

        s = data.draw(st.text(max_size=1000))
        quoted = quote(s)
        assert isinstance(quoted, str)
        assert quoted.isascii()
        assert unquote(quoted) == s

    def parse_accept_header_stable(data):
        from werkzeug.http import parse_accept_header

        s = data.draw(st.text(max_size=2000))
        result = parse_accept_header(s)
        assert all(isinstance(item, tuple) and len(item) == 2
                   and isinstance(item[0], str)
                   and isinstance(item[1], (int, float))  # q=1 简写时为 int
                   for item in result)

    def parse_cache_control_stable(data):
        from werkzeug.http import parse_cache_control_header

        s = data.draw(st.text(max_size=2000))
        result = parse_cache_control_header(s)
        assert isinstance(result, dict)

    def parse_range_header_stable(data):
        from werkzeug.http import parse_range_header

        s = data.draw(st.text(max_size=2000))
        result = parse_range_header(s)
        assert isinstance(result, tuple) or result is None

    def parse_etags_stable(data):
        from werkzeug.http import parse_etags

        s = data.draw(st.text(max_size=2000))
        result = parse_etags(s)
        assert all(isinstance(item, str) for item in result)

    def parse_set_header_stable(data):
        from werkzeug.datastructures import HeaderSet
        from werkzeug.http import parse_set_header

        s = data.draw(st.text(max_size=2000))
        result = parse_set_header(s)
        assert isinstance(result, HeaderSet)
        assert all(isinstance(item, str) for item in result)

    def dump_cookie_stable(data):
        from werkzeug.http import dump_cookie

        key = data.draw(st.text(max_size=100))
        value = data.draw(st.text(max_size=200))
        result = dump_cookie(key, value)
        assert isinstance(result, str)
        # 非 ASCII 值按 UTF-8 编码后 latin-1 表示，是 werkzeug 设计行为
        assert result.encode("latin1")  # 必须可 latin-1 编码（WSGI 要求）

    def parse_content_range_stable(data):
        from werkzeug.http import parse_content_range_header

        s = data.draw(st.text(max_size=2000))
        result = parse_content_range_header(s)
        assert result is None or hasattr(result, "units")

    return [
        Target("iri_to_uri", iri_to_uri_ascii_output, 3000),
        Target("parse_options_header", parse_options_header_stable, 3000),
        Target("parse_list_header", parse_list_header_stable, 3000),
        Target("parse_dict_header", parse_dict_header_stable, 3000),
        Target("urlsplit", urlsplit_stable, 3000),
        Target("routing_match", routing_match_no_unexpected_exception, 3000),
        Target("quote/unquote", quote_unquote_roundtrip, 3000),
        Target("parse_accept_header", parse_accept_header_stable, 3000),
        Target("parse_cache_control", parse_cache_control_stable, 3000),
        Target("parse_range_header", parse_range_header_stable, 3000),
        Target("parse_etags", parse_etags_stable, 3000),
        Target("parse_set_header", parse_set_header_stable, 3000),
        Target("dump_cookie", dump_cookie_stable, 3000),
        Target("parse_content_range", parse_content_range_stable, 3000),
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--examples", type=int, default=0,
                        help="覆盖每个目标的默认样例数")
    args = parser.parse_args()

    targets = make_targets()
    if args.examples:
        for t in targets:
            t.examples = args.examples

    for i, target in enumerate(targets, 1):
        print(f"[{i}/{len(targets)}] fuzz {target.name} "
              f"({target.examples} examples)...", flush=True)
        try:
            result = run_target(target)
        except Exception:
            result = RunResult(name=target.name, passed=0, failed=True,
                               error=traceback.format_exc()[:500])
        if result.failed:
            print(f"  FAILED after {result.passed} examples:")
            print(f"  {result.error}")
        else:
            print(f"  OK ({result.passed} examples, no failures)")


if __name__ == "__main__":
    main()
