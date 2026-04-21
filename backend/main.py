from contextlib import asynccontextmanager
import mimetypes
import redis
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from sqlalchemy import text

from database import engine, init_db
from config import settings
from routes import upload, jobs
from services.storage import storage


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validate_runtime()
    init_db()
    if (settings.storage_type or "local").lower() == "local":
        os.makedirs(f"{settings.local_storage_path}/uploads", exist_ok=True)
        os.makedirs(f"{settings.local_storage_path}/shorts", exist_ok=True)
        os.makedirs(f"{settings.local_storage_path}/tmp", exist_ok=True)
    yield


app = FastAPI(title="Video Pipeline API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list(),
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, prefix="/api")
app.include_router(jobs.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/health/live")
def health_live():
    return {"ok": True}


@app.get("/api/health/ready")
def health_ready():
    checks = {}

    try:
        settings.validate_runtime()
        checks["config"] = "ok"
    except Exception as exc:
        checks["config"] = str(exc)

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as exc:
        checks["database"] = str(exc)

    try:
        client = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=2)
        client.ping()
        checks["redis"] = "ok"
    except Exception as exc:
        checks["redis"] = str(exc)

    if all(value == "ok" for value in checks.values()):
        return {"ok": True, "checks": checks}

    raise HTTPException(status_code=503, detail={"ok": False, "checks": checks})


storage_type = (settings.storage_type or "local").lower()

# Serve local shorts/files in dev.
if storage_type == "local":
    app.mount(
        "/storage",
        StaticFiles(directory=settings.local_storage_path),
        name="storage",
    )


if storage_type == "db":
    @app.get("/storage/{key:path}")
    def serve_database_storage(key: str):
        if not key.startswith("shorts/"):
            raise HTTPException(status_code=404, detail="File not found")
        try:
            data = storage.read(key)
        except FileNotFoundError:
            raise HTTPException(status_code=404, detail="File not found")

        media_type = mimetypes.guess_type(key)[0] or "application/octet-stream"
        return Response(content=data, media_type=media_type)
