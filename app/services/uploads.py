"""Validation of uploaded export files. Nothing is persisted here.

JSON is validated by streaming: the file is read in chunks and parsed one top-level element at
a time, so memory stays near the size of the largest single element instead of the whole file.
ZIP archives are opened with `zipfile` (central directory) and every entry is CRC-checked by
streaming it through `testzip()`, with limits on entry count and declared expanded size.

Only the standard library is used at runtime so the validators can be unit-tested without FastAPI.
"""
from __future__ import annotations

import asyncio
import codecs
import json
import os
import re
import zipfile
import zlib
from pathlib import Path
from typing import TYPE_CHECKING, BinaryIO

if TYPE_CHECKING:  # annotation only
    from fastapi import UploadFile

ALLOWED_EXTENSIONS = {".json", ".zip"}
JSON_CHUNK_BYTES = 1024 * 1024
MAX_ZIP_ENTRIES = 10_000
MAX_ZIP_UNCOMPRESSED_BYTES = 2 * 1024**3  # declared total; zipfile caps decompression at the declared size
_LOOKAHEAD = 32  # characters that must follow a parsed value before it is trusted (see _read_value)

_ZIP_ERRORS = (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError, RuntimeError)


class UploadRejected(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


async def inspect_upload(file: UploadFile, *, max_bytes: int) -> int:
    """Validate extension, size and content. Returns the size in bytes. Raises UploadRejected."""
    name = file.filename or ""
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise UploadRejected(415, f"Unsupported file type '{ext or name}'. Upload a .json or .zip export.")
    # Parsing is CPU-bound; run it in a worker thread so the event loop keeps serving requests.
    return await asyncio.to_thread(inspect_stream, file.file, ext, max_bytes)


def inspect_stream(f: BinaryIO, ext: str, max_bytes: int, *, json_chunk: int = JSON_CHUNK_BYTES) -> int:
    f.seek(0, os.SEEK_END)
    size = f.tell()
    f.seek(0)
    if size == 0:
        raise UploadRejected(400, "The uploaded file is empty.")
    if size > max_bytes:
        raise UploadRejected(413, f"The file exceeds the {max_bytes // (1024 * 1024)} MB upload limit.")
    if ext == ".json":
        validate_json(f, chunk=json_chunk)
    elif ext == ".zip":
        validate_zip(f)
    else:  # defensive: callers filter by ALLOWED_EXTENSIONS first
        raise UploadRejected(415, f"Unsupported file type '{ext}'.")
    return size


# ---------------------------------------------------------------- ZIP
def validate_zip(f: BinaryIO) -> None:
    """Reject archives that are corrupt, truncated, encrypted, empty or implausibly large."""
    bad_entry: str | None = None
    try:
        with zipfile.ZipFile(f) as zf:  # parses and checks the end-of-central-directory record + directory
            infos = zf.infolist()
            if not infos:
                raise UploadRejected(400, "The zip archive contains no files.")
            if len(infos) > MAX_ZIP_ENTRIES:
                raise UploadRejected(400, f"The zip archive has more than {MAX_ZIP_ENTRIES} entries.")
            if sum(i.file_size for i in infos) > MAX_ZIP_UNCOMPRESSED_BYTES:
                raise UploadRejected(400, "The zip archive expands to more than the allowed size.")
            if any(i.flag_bits & 0x1 for i in infos):
                raise UploadRejected(400, "The zip archive is password-protected; upload an unencrypted export.")
            bad_entry = zf.testzip()  # streams every entry and verifies its header and CRC-32
    except UploadRejected:
        raise
    except _ZIP_ERRORS as e:
        raise UploadRejected(400, "The file is not a valid zip archive (it is corrupted or truncated).") from e
    if bad_entry is not None:
        raise UploadRejected(400, f"The zip archive is corrupted: entry '{bad_entry}' failed its integrity check.")


# ---------------------------------------------------------------- JSON
class _Malformed(Exception):
    pass


def _reject_constant(name: str):
    raise ValueError(f"{name} is not valid JSON")


def _skip_int(_digits: str) -> int:
    # Values are discarded, so never convert integers: this avoids Python's 4300-digit int limit
    # (valid JSON may contain arbitrarily long integers) and wasted memory.
    return 0


# Python accepts NaN/Infinity by default; they are not JSON, so reject them.
_DECODER = json.JSONDecoder(parse_constant=_reject_constant, parse_int=_skip_int)
_WS = re.compile(r"[ \t\n\r]*")


def validate_json(f: BinaryIO, *, chunk: int = JSON_CHUNK_BYTES) -> None:
    """Raise UploadRejected(400) unless the stream is one well-formed UTF-8 JSON array or object."""
    try:
        _JsonStream(f, chunk).validate_document()
    except _Malformed as e:
        raise UploadRejected(400, f"The file is not valid JSON: {e}.") from None
    except UnicodeDecodeError:
        raise UploadRejected(400, "The file is not valid UTF-8 text.") from None
    except RecursionError:
        raise UploadRejected(400, "The JSON document is nested too deeply.") from None


class _JsonStream:
    """Incremental JSON validator built on `JSONDecoder.raw_decode`.

    The text buffer is compacted on every refill, so it holds roughly one top-level element plus
    one chunk. Only the top-level array/object structure is walked by hand; each element or member
    value is parsed (and immediately discarded) by the stdlib decoder.
    """

    def __init__(self, f: BinaryIO, chunk: int):
        self._f = f
        self._chunk = max(1, chunk)
        self._decoder = codecs.getincrementaldecoder("utf-8-sig")()  # tolerates a leading BOM
        self.buf = ""
        self.pos = 0
        self.base = 0  # characters already discarded; used for error positions
        self.eof = False

    def _fill(self, want: int = 0) -> None:
        if self.eof:
            return
        raw = self._f.read(max(self._chunk, want))
        text = self._decoder.decode(raw, final=not raw)
        if not raw:
            self.eof = True
        if self.pos:
            self.base += self.pos
            self.buf = self.buf[self.pos:]
            self.pos = 0
        self.buf += text

    def _skip_ws(self) -> bool:
        """Advance to the next non-whitespace character. False means end of input."""
        while True:
            self.pos = _WS.match(self.buf, self.pos).end()
            if self.pos < len(self.buf):
                return True
            if self.eof:
                return False
            self._fill()

    def peek(self) -> str | None:
        return self.buf[self.pos] if self._skip_ws() else None

    def _read_value(self):
        grow = 0
        while True:
            if not self._skip_ws():
                raise _Malformed("unexpected end of file")
            try:
                value, end = _DECODER.raw_decode(self.buf, self.pos)
            except json.JSONDecodeError as e:
                # Near the end of the buffer (or inside a string running past it) the failure may just
                # mean "need more data". Anywhere else it is a genuine syntax error: stop immediately
                # instead of reading the rest of the file.
                maybe_truncated = e.msg.startswith("Unterminated string") or len(self.buf) - e.pos <= _LOOKAHEAD
                if self.eof or not maybe_truncated:
                    raise _Malformed(f"{e.msg} at character {self.base + e.pos}") from None
            except ValueError as e:  # NaN / Infinity / -Infinity
                raise _Malformed(str(e)) from None
            else:
                # A number such as "12" or "1." may continue in the next chunk, so only trust a value
                # once enough text follows it (or the input has ended).
                if self.eof or len(self.buf) - end >= _LOOKAHEAD:
                    self.pos = end
                    return value
            grow = max(self._chunk, grow * 2)  # geometric growth keeps total re-parsing linear
            self._fill(grow)

    def validate_document(self) -> None:
        first = self.peek()
        if first is None:
            raise _Malformed("the file contains no JSON value")
        if first == "[":
            self.pos += 1
            self._array()
        elif first == "{":
            self.pos += 1
            self._object()
        else:
            raise _Malformed("the top-level value must be an array or an object")
        if self.peek() is not None:
            raise _Malformed("unexpected data after the end of the JSON document")

    def _array(self) -> None:
        if self.peek() == "]":
            self.pos += 1
            return
        while True:
            self._read_value()
            c = self.peek()
            if c == ",":
                self.pos += 1
            elif c == "]":
                self.pos += 1
                return
            else:
                raise _Malformed("expected ',' or ']' after an array element" if c else "unexpected end of file")

    def _object(self) -> None:
        if self.peek() == "}":
            self.pos += 1
            return
        while True:
            if self.peek() != '"':
                raise _Malformed("expected a string key in an object" if self.peek() else "unexpected end of file")
            self._read_value()  # the key
            if self.peek() != ":":
                raise _Malformed("expected ':' after an object key" if self.peek() else "unexpected end of file")
            self.pos += 1
            self._read_value()  # the member value
            c = self.peek()
            if c == ",":
                self.pos += 1
            elif c == "}":
                self.pos += 1
                return
            else:
                raise _Malformed("expected ',' or '}' after an object member" if c else "unexpected end of file")
