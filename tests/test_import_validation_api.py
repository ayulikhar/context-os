"""HTTP-level checks of POST /import/{source}. Detailed validator cases live in test_upload_validation_unit.py."""
import io
import zipfile


def _post(client, name, data, source="chatgpt"):
    return client.post(f"/import/{source}", files={"file": (name, data, "application/octet-stream")})


def _zip(compression=zipfile.ZIP_STORED, payload=b"hello world " * 20):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression) as z:
        z.writestr("conversations.json", payload)
    return buf.getvalue()


def test_malformed_json_is_400_and_explains(client):
    for data in (b'{"a": 1,}', b"[1, 2", b'[{"a": }]', b"[NaN]", b"{'a': 1}", b'["x"] trailing', b"123"):
        res = _post(client, "conversations.json", data)
        assert res.status_code == 400, data
        assert "not valid JSON" in res.json()["detail"], res.json()


def test_non_utf8_json_is_400(client):
    res = _post(client, "conversations.json", b"\xff\xfe[1]")
    assert res.status_code == 400 and "UTF-8" in res.json()["detail"]


def test_well_formed_json_still_reaches_the_501_placeholder(client):
    for data in (b"[]", b'{"conversations": [{"id": 1}]}', b"\xef\xbb\xbf[1]"):
        assert _post(client, "conversations.json", data).status_code == 501


def test_corrupted_zip_is_400(client):
    good = _zip()
    crc_broken = bytearray(good)
    crc_broken[bytes(good).index(b"hello world") + 2] ^= 0xFF
    bad_header = bytearray(good)
    bad_header[0:4] = b"XXXX"
    for label, data in {
        "crc mismatch": bytes(crc_broken),
        "truncated": good[:-12],
        "bad local header": bytes(bad_header),
        "signature only": b"PK\x03\x04" + b"\x00" * 64,
    }.items():
        res = _post(client, "export.zip", data, "claude")
        assert res.status_code == 400, label
        assert "zip" in res.json()["detail"].lower(), label


def test_valid_zip_reaches_the_501_placeholder(client):
    assert _post(client, "export.zip", _zip(zipfile.ZIP_DEFLATED), "gemini").status_code == 501


def test_rejected_uploads_store_nothing(client):
    _post(client, "bad.json", b"[1,")
    _post(client, "bad.zip", b"PK\x03\x04junk")
    assert client.get("/overview").json()["stats"]["conversations"] == 0
