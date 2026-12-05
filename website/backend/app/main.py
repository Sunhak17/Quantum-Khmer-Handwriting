from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core import config
from app.core.middleware import BodySizeLimitMiddleware
from app.routers import predict
from app.services import inference

@asynccontextmanager
async def lifespan(_app):
    if config.WARMUP_MODELS:
        inference.warm_up()
    yield

app = FastAPI(title="Khmer Handwriting Recognition", lifespan=lifespan)

app.add_middleware(
    BodySizeLimitMiddleware,
    max_bytes=config.MAX_BODY_BYTES,
    detail=f"Image is too large (max {config.format_bytes(config.MAX_IMAGE_BYTES)}).",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(predict.router)

FRONTEND_DIST = config.ROOT / "website" / "frontend" / "dist"

if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}")
    def serve_frontend(full_path: str):
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
