"""复现脚本：werkzeug.http.parse_cookie 对非 UTF-8 latin-1 字节崩溃。

发现过程：hypothesis 模糊测试（fuzz_werkzeug.py）在 52 个样例内命中两个
distinct 失败。根因在 werkzeug/http.py:1312：

    cookie = cookie.encode("latin1").decode()

该行意图把 WSGI 层按 latin-1 解码的 Cookie 字符串还原为 UTF-8，但：
1. 原始字节不是合法 UTF-8（如 0x80）→ UnicodeDecodeError
2. 输入含 U+0100 以上字符 → latin-1 编码失败 → UnicodeEncodeError

现实影响：直接调用 parse_cookie(environ) / parse_cookie(header_str)
的公开 API 用户（区别于 Flask Request.cookies 走的 sansio 实现），
可被恶意客户端发送的 Cookie 原始字节触发 500 崩溃。

运行：python src/repro_parse_cookie_bug.py
"""
from werkzeug.http import parse_cookie


def main() -> None:
    cases = [
        ("\x80", "原始字节 0x80（非 UTF-8 起始字节）"),
        ("\xff", "原始字节 0xff"),
        ("ok=\x80; theme=dark", "合法 cookie 后跟坏字节"),
        ("Ā", "U+0100（超出 latin-1 范围）"),
    ]
    for value, desc in cases:
        try:
            result = parse_cookie(value)
            print(f"OK   {desc!r:40} -> {result}")
        except Exception as exc:
            print(f"CRASH {desc!r:40} -> {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
