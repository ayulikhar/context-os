from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.api.deps import WriteAccess, app_settings
from app.api.schemas import ImportNotImplementedOut
from app.config import Settings
from app.domain import PlatformSource
from app.services.uploads import UploadRejected, inspect_upload

router = APIRouter(tags=["import"])


@router.post(
    "/import/{source}",
    status_code=501,
    response_model=ImportNotImplementedOut,
    responses={400: {"description": "Empty or malformed file"}, 413: {"description": "File too large"},
               415: {"description": "Unsupported file type"}},
)
async def import_source(
    source: PlatformSource, p: WriteAccess, file: UploadFile = File(...), settings: Settings = Depends(app_settings)
):
    """PLACEHOLDER (Phase 1). Validates the source and the uploaded `file` (extension, size,
    content signature) and then answers **501 Not Implemented**. No conversation is created and the
    upload is not stored. ChatGPT, Claude and Gemini importers arrive in Phase 2."""
    try:
        received = await inspect_upload(file, max_bytes=settings.max_upload_bytes)
    except UploadRejected as e:
        raise HTTPException(e.status_code, e.detail) from e

    body = ImportNotImplementedOut(
        message=f"The {source} file was received and passed validation, but {source} import processing is not "
                "implemented yet. Nothing was imported or stored.",
        source=source,
        filename=file.filename or "",
        bytes_received=received,
    )
    return JSONResponse(body.model_dump(by_alias=True), status_code=501)
