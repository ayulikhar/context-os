"""Validation of uploaded export files. Nothing is persisted here."""
from pathlib import Path

from fastapi import UploadFile

ALLOWED_EXTENSIONS = {".json", ".zip"}
_ZIP_MAGIC = (b"PK\x03\x04", b"PK\x05\x06")  # normal and empty archives
_CHUNK = 1024 * 1024


class UploadRejected(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


async def inspect_upload(file: UploadFile, *, max_bytes: int) -> int:
    """Validate extension, size and basic content signature. Returns the number of bytes received."""
    name = file.filename or ""
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise UploadRejected(415, f"Unsupported file type '{ext or name}'. Upload a .json or .zip export.")

    head = await file.read(4096)
    if not head:
        raise UploadRejected(400, "The uploaded file is empty.")
    if ext == ".zip" and not head.startswith(_ZIP_MAGIC):
        raise UploadRejected(400, "The file has a .zip extension but is not a valid zip archive.")
    if ext == ".json":
        first = head.lstrip(b"\xef\xbb\xbf").lstrip()[:1]
        if first not in (b"{", b"["):
            raise UploadRejected(400, "The file has a .json extension but does not start like JSON.")

    total = len(head)
    while chunk := await file.read(_CHUNK):
        total += len(chunk)
        if total > max_bytes:
            raise UploadRejected(413, f"The file exceeds the {max_bytes // (1024 * 1024)} MB upload limit.")
    if total > max_bytes:
        raise UploadRejected(413, f"The file exceeds the {max_bytes // (1024 * 1024)} MB upload limit.")
    return total
