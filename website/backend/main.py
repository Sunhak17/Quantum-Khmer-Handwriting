from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import config
import inference
from schemas import HealthResponse, Limits, ModelInfo, PredictRequest, PredictResponse, QubitOption


@asynccontextmanager
async def lifespan(_app):
    if config.WARMUP_MODELS:
        inference.warm_up()
    yield


app = FastAPI(title="Khmer Handwriting Recognition", lifespan=lifespan)


class BodySizeLimitMiddleware:
    """Rejects request bodies over max_bytes with 413 before they are parsed. Checks
    Content-Length up front and also counts streamed (chunked) bodies as they arrive."""

    def __init__(self, app, max_bytes, detail="Request too large."):
        self.app = app
        self.max_bytes = max_bytes
        self.detail = detail

    def _too_large(self):
        return JSONResponse({"detail": self.detail}, status_code=413)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        headers = dict(scope.get("headers") or [])
        content_length = headers.get(b"content-length")
        if content_length is not None:
            try:
                declared = int(content_length)
            except ValueError:
                return await JSONResponse({"detail": "Invalid Content-Length."}, status_code=400)(
                    scope, receive, send
                )
            if declared > self.max_bytes:
                return await self._too_large()(scope, receive, send)

        received = 0
        response_started = False
        rejected = False

        async def counting_receive():
            nonlocal received, rejected
            message = await receive()
            if message["type"] == "http.request" and not rejected:
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    # Answer 413 ourselves, then tell the app the client went away so it stops
                    # reading. (Raising here would be caught by FastAPI and turned into a 400.)
                    rejected = True
                    if not response_started:
                        await self._too_large()(scope, receive, send)
                    return {"type": "http.disconnect"}
            return message

        async def guarded_send(message):
            nonlocal response_started
            if rejected:
                return  # the 413 has already been sent; drop the app's own reply
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        await self.app(scope, counting_receive, guarded_send)


# add_middleware wraps outward: CORS is added last so it is outermost and even a 413 from the
# size limit carries CORS headers (otherwise a frontend on another origin can't read the error).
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


@app.get("/api/health", response_model=HealthResponse)
def health():
    return {"status": "ok"}


@app.get("/api/qubit-options", response_model=list[QubitOption])
def qubit_options():
    return inference.available_qubit_options()


@app.get("/api/limits", response_model=Limits)
def limits():
    # The frontend checks uploads against this, so the limit is set in one place (config.py).
    return {"max_image_bytes": config.MAX_IMAGE_BYTES}


@app.get("/api/model-info", response_model=ModelInfo)
def model_info():
    return inference.model_info()


@app.post("/api/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    try:
        return inference.predict_drawing(req.image, req.n_qubits)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


FRONTEND_DIST = config.ROOT / "website" / "frontend" / "dist"

if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}")
    def serve_frontend(full_path: str):
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
