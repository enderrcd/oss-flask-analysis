Title: `parse_cookie()` raises uncaught UnicodeDecodeError / UnicodeEncodeError on invalid cookie input

## Environment

- Python 3.12 on Windows 11
- Werkzeug 3.1.9 (also reproducible on current master, commit 0f43c6e)

## Description

`parse_cookie()` raises uncaught exceptions on certain inputs instead of handling them gracefully:

```python
from werkzeug.http import parse_cookie

parse_cookie("\x80")   # UnicodeDecodeError: 'utf-8' codec can't decode byte 0x80 in position 0: invalid start byte
parse_cookie("\xff")   # UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0: invalid start byte
parse_cookie("ok=\x80; theme=dark")  # same crash
parse_cookie("Ā")      # UnicodeEncodeError: 'latin-1' codec can't encode character 'Ā' in position 0: ordinal not in range(256)
```

Found via property-based fuzzing (hypothesis) targeting HTTP header parsing functions.

## Root cause

`src/werkzeug/http.py`, in `parse_cookie()`:

```python
if cookie:
    # Browsers will double-encode Unicode as UTF-8 then Latin-1.
    cookie = cookie.encode("latin1").decode()
```

The intent is to undo the UTF-8 → latin-1 double encoding that browsers apply to Cookie values, but there are two unguarded failure modes:

1. If the original bytes are not valid UTF-8 (e.g. `0x80`–`0xff`), `decode()` raises `UnicodeDecodeError`. This is exactly the input shape produced when a client sends raw non-UTF-8 bytes in the `Cookie` header: PEP 3333 requires WSGI servers to decode header bytes as latin-1, so `"\x80"` in a header reaches application code as `"\x80"` the str.
2. If the input contains characters above U+00FF, `encode("latin1")` raises `UnicodeEncodeError`.

## Impact

`parse_cookie()` is a public API. Any application calling it (directly with a string, or with a WSGI `environ` dict as historically documented) crashes with a 500 when a client sends a malformed `Cookie` header such as `Cookie: \x80`. A malicious client can trigger this at will, making it a denial-of-service vector. Applications going through Flask's `Request` object are not affected because Flask uses the sansio cookie implementation without this transcode.

## Suggested fix

Guard the transcode, e.g.:

```python
if cookie:
    cookie = cookie.encode("latin1").decode(errors="replace")
```

or fall back to the original string when the round-trip fails.
