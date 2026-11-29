"""Unit tests for app.services.uploads. Standard library only: no FastAPI, database or fixtures."""
import asyncio
import io
import json
import zipfile

from app.services import uploads
from app.services.uploads import UploadRejected, inspect_stream, inspect_upload, validate_json, validate_zip

VALID_JSON = [
    b"[]",
    b"{}",
    b'[1, 2.5e3, -0, true, null, "x"]',
    b'{"a": [1, {"b": "c"}], "d": {}}',
    b' \n[ {"t":"h\\u00e9llo \\ud83d\\ude00"} ,\n 2 ]\n',
    "[{\"emoji\": \"😀é\"}]".encode(),
    b"\xef\xbb\xbf[1]",  # UTF-8 BOM
    b"[12345678901234567890, 1.5, 1e10, 123456789012345678901234567890123456789012345]",
    b'{"k": "' + b"x" * 300 + b'", "n": [1.25, 2.5]}',
]

INVALID_JSON = [
    b"", b"   ", b"hello", b"123", b'"just a string"', b"null",
    b"[", b"{", b"[1,", b"[1,]", b'{"a":1,}', b'{"a" 1}', b"{1:2}", b"{'a':1}", b"[1 2]",
    b"[1] x", b"[1]]", b"[1][2]", b"[NaN]", b"[Infinity]", b"[-Infinity]", b'["unterminated',
    b"[tru]", b'{"a": }', b"[1.]", b'["bad \\q escape"]', b'["raw\ttab"]', b"\xff\xfe[1]",
    b'[1, 2, {"a": [3, 4}]', b'{"a": 1} extra',
]

CHUNKS = (1, 2, 3, 5, 7, 64, 1 << 20)


def _rejects_json(data: bytes, chunk: int) -> UploadRejected:
    try:
        validate_json(io.BytesIO(data), chunk=chunk)
    except UploadRejected as e:
        return e
    raise AssertionError(f"accepted invalid JSON {data[:40]!r} with chunk={chunk}")


def test_valid_json_accepted_at_every_chunk_size():
    for data in VALID_JSON:
        for chunk in CHUNKS:
            validate_json(io.BytesIO(data), chunk=chunk)


def test_malformed_json_rejected_with_400_at_every_chunk_size():
    for data in INVALID_JSON:
        for chunk in CHUNKS:
            err = _rejects_json(data, chunk)
            assert err.status_code == 400, (data, chunk)
            assert "JSON" in err.detail or "UTF-8" in err.detail, err.detail


def test_deeply_nested_json_rejected():
    err = _rejects_json(b"[" + b"[" * 200_000, 1 << 20)
    assert err.status_code == 400


def test_error_message_reports_position():
    err = _rejects_json(b'{"a": 1, "b": oops}', 1 << 20)
    assert "character" in err.detail


def test_large_valid_json_parses_and_buffer_stays_small():
    doc = json.dumps([{"id": i, "text": "hello world " * 5, "n": i * 1.5} for i in range(30_000)]).encode()
    assert len(doc) > 2_000_000
    peak = 0

    class Tracking(uploads._JsonStream):
        def _fill(self, want=0):
            nonlocal peak
            super()._fill(want)
            peak = max(peak, len(self.buf))

    Tracking(io.BytesIO(doc), 4096).validate_document()
    assert peak < 64 * 1024, f"buffer grew to {peak} characters for a {len(doc)}-byte file"


def test_single_long_string_and_long_number_spanning_chunks():
    validate_json(io.BytesIO(b'["' + b"a" * 300_000 + b'"]'), chunk=4096)
    validate_json(io.BytesIO(b"[" + b"9" * 5000 + b", 1]"), chunk=64)


def test_truncated_valid_document_is_rejected():
    doc = json.dumps([{"a": "b" * 50, "n": 123456}] * 50).encode()
    for cut in (1, 10, len(doc) // 2, len(doc) - 1):
        for chunk in (7, 1 << 20):
            assert _rejects_json(doc[:cut], chunk).status_code == 400


# ---------------------------------------------------------------- zip
def _zip(compression=zipfile.ZIP_DEFLATED, files=None) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression) as z:
        for name, data in (files if files is not None else {"conversations.json": b'[{"a": 1}]'}).items():
            z.writestr(name, data)
    return buf.getvalue()


def _rejects_zip(data: bytes) -> UploadRejected:
    try:
        validate_zip(io.BytesIO(data))
    except UploadRejected as e:
        return e
    raise AssertionError("accepted an invalid zip")


def test_valid_zip_accepted():
    validate_zip(io.BytesIO(_zip()))
    validate_zip(io.BytesIO(_zip(zipfile.ZIP_STORED, {"a.json": b"[]", "b.json": b"{}"})))


def test_empty_archive_rejected():
    err = _rejects_zip(_zip(files={}))
    assert err.status_code == 400 and "no files" in err.detail


def test_garbage_and_truncated_zips_rejected():
    good = _zip()
    cases = {
        "garbage with zip signature": b"PK\x03\x04" + b"\x00" * 200,
        "plain text": b"not a zip at all",
        "truncated tail": good[:-10],
        "first half only": good[: len(good) // 2],
    }
    for label, data in cases.items():
        err = _rejects_zip(data)
        assert err.status_code == 400, label
        assert "zip" in err.detail.lower(), label


def test_crc_corruption_inside_entry_rejected():
    payload = b"hello world " * 20
    data = bytearray(_zip(zipfile.ZIP_STORED, {"conversations.json": payload}))
    at = bytes(data).index(b"hello world") + 3
    data[at] ^= 0xFF
    err = _rejects_zip(bytes(data))
    assert err.status_code == 400 and "conversations.json" in err.detail


def test_corrupted_local_header_rejected_even_though_directory_is_intact():
    data = bytearray(_zip())
    data[0:4] = b"XXXX"  # the central directory at the end is untouched
    assert _rejects_zip(bytes(data)).status_code == 400


def test_deflate_stream_corruption_rejected():
    payload = bytes(range(256)) * 400
    data = bytearray(_zip(files={"conversations.json": payload}))
    for i in range(60, 120):
        data[i] ^= 0xFF
    assert _rejects_zip(bytes(data)).status_code == 400


def test_zip_limits_are_enforced():
    data = _zip(zipfile.ZIP_STORED, {"a": b"1", "b": b"2", "c": b"3"})
    old_entries, old_bytes = uploads.MAX_ZIP_ENTRIES, uploads.MAX_ZIP_UNCOMPRESSED_BYTES
    try:
        uploads.MAX_ZIP_ENTRIES = 2
        assert "entries" in _rejects_zip(data).detail
        uploads.MAX_ZIP_ENTRIES = old_entries
        uploads.MAX_ZIP_UNCOMPRESSED_BYTES = 2
        assert "expands" in _rejects_zip(data).detail
    finally:
        uploads.MAX_ZIP_ENTRIES, uploads.MAX_ZIP_UNCOMPRESSED_BYTES = old_entries, old_bytes


# ---------------------------------------------------------------- size, extension, async wrapper
def test_inspect_stream_size_and_routing():
    assert inspect_stream(io.BytesIO(b"[1]"), ".json", 100) == 3
    assert inspect_stream(io.BytesIO(_zip()), ".zip", 10_000) > 0
    for data, limit, status in ((b"", 100, 400), (b"[" + b" " * 50, 10, 413)):
        try:
            inspect_stream(io.BytesIO(data), ".json", limit)
        except UploadRejected as e:
            assert e.status_code == status
        else:
            raise AssertionError("expected rejection")


def test_size_limit_is_checked_before_parsing():
    try:
        inspect_stream(io.BytesIO(b"not json at all, but too big"), ".json", 5)
    except UploadRejected as e:
        assert e.status_code == 413
    else:
        raise AssertionError("expected 413")


class _FakeUpload:
    def __init__(self, filename, data):
        self.filename = filename
        self.file = io.BytesIO(data)


def test_inspect_upload_async_wrapper():
    assert asyncio.run(inspect_upload(_FakeUpload("c.JSON", b"[1]"), max_bytes=100)) == 3
    for name, data, status in (("notes.txt", b"x", 415), ("bad.json", b"[1,", 400), ("bad.zip", b"junk", 400)):
        try:
            asyncio.run(inspect_upload(_FakeUpload(name, data), max_bytes=100))
        except UploadRejected as e:
            assert e.status_code == status, (name, e.detail)
        else:
            raise AssertionError(f"{name} should be rejected")
