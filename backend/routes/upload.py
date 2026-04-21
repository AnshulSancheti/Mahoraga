import uuid
import os
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Header
from sqlalchemy.orm import Session

from database import get_db
from models import Job
from services.storage import storage
from config import settings
from workers.pipeline import process_video

router = APIRouter()
CHUNK_SIZE = 1024 * 1024

ALLOWED_TYPES = {
    "video/mp4", "video/quicktime", "video/x-msvideo",
    "video/x-matroska", "video/webm", "video/mpeg",
}


@router.post("/upload")
async def upload_video(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    x_app_key: str | None = Header(default=None, alias="X-App-Key"),
):
    if settings.require_auth and x_app_key != settings.app_api_key:
        raise HTTPException(status_code=401, detail="Invalid or missing app key")

    # Validate content type
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file.content_type}. Upload MP4, MOV, AVI, MKV, or WebM.",
        )

    contents = await _read_limited_upload(file)

    job_id = str(uuid.uuid4())
    ext = os.path.splitext(file.filename or "video.mp4")[1] or ".mp4"
    storage_key = f"uploads/{job_id}{ext}"

    job = Job(
        id=job_id,
        original_filename=file.filename,
        video_path=storage_key,
        status="queued",
        step_label="Queued",
    )

    try:
        # Save to storage
        await storage.save(storage_key, contents)

        # Create DB job
        db.add(job)
        db.commit()

        # Enqueue background task
        process_video.delay(job_id)
    except Exception as exc:
        job.status = "failed"
        job.step_label = "Failed"
        job.error = str(exc)
        try:
            if job not in db:
                db.add(job)
            db.commit()
        except Exception:
            pass
        try:
            storage.delete(storage_key)
        except Exception:
            pass
        raise HTTPException(status_code=503, detail=f"Failed to queue processing job: {exc}")

    return {"job_id": job_id}


async def _read_limited_upload(file: UploadFile) -> bytes:
    max_bytes = settings.max_file_size_mb * 1024 * 1024
    data = bytearray()

    while True:
        chunk = await file.read(CHUNK_SIZE)
        if not chunk:
            break
        data.extend(chunk)
        if len(data) > max_bytes:
            size_mb = len(data) / (1024 * 1024)
            raise HTTPException(
                status_code=413,
                detail=f"File too large ({size_mb:.0f} MB). Max is {settings.max_file_size_mb} MB.",
            )

    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    return bytes(data)
