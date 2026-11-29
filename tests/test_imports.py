import io
import zipfile

from tests.conftest import make_conversation


def _zip_bytes() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("conversations.json", "[]")
    return buf.getvalue()


def test_import_valid_file_is_explicitly_not_implemented_and_stores_nothing(client):
    res = client.post("/import/chatgpt", files={"file": ("conversations.json", b'[{"a": 1}]', "application/json")})
    assert res.status_code == 501
    body = res.json()
    assert body["status"] == "not_implemented" and body["imported"] == 0
    assert body["source"] == "chatgpt" and body["filename"] == "conversations.json" and body["bytesReceived"] == 10
    assert "not implemented" in body["message"]
    assert client.get("/overview").json()["stats"]["conversations"] == 0


def test_import_zip_accepted_for_validation(client):
    res = client.post("/import/claude", files={"file": ("export.zip", _zip_bytes(), "application/zip")})
    assert res.status_code == 501


def test_import_invalid_source(client):
    res = client.post("/import/bard", files={"file": ("x.json", b"[]", "application/json")})
    assert res.status_code == 422
    assert client.post("/import/manual", files={"file": ("x.json", b"[]", "application/json")}).status_code == 422


def test_import_missing_file_field(client):
    assert client.post("/import/gemini").status_code == 422


def test_import_rejects_bad_files(client):
    post = lambda name, data: client.post("/import/chatgpt", files={"file": (name, data, "application/octet-stream")})
    assert post("notes.txt", b"hello").status_code == 415
    assert post("empty.json", b"").status_code == 400
    assert post("fake.zip", b"not a zip").status_code == 400
    assert post("bad.json", b"hello world").status_code == 400
    assert post("big.json", b"[" + b" " * (1024 * 1024 + 10)).status_code == 413
