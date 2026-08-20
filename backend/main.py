import argparse
import logging
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .behrt_model import load_behrt_model
from .config import settings
from .predict import router as predict_router, MAX_SEQUENCE_LENGTH
from .patients import router as patients_router
from .shap_explainer import SHAPExplainer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    description=settings.API_DESCRIPTION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(predict_router, prefix="/api")
app.include_router(patients_router, prefix="/api")


@app.on_event("startup")
async def startup_event():
    logger.info("Starting BEHRT FastAPI backend...")
    device = "cpu"
    logger.info("Loading BEHRT model...")
    model = load_behrt_model(device=device)
    app.state.behrt_model = model
    app.state.shap_explainer = None  # Lazy load on first prediction
    artifacts_path = Path(settings.MODELS_DIR).parent / "artifacts"
    artifacts_path.mkdir(parents=True, exist_ok=True)
    logger.info("Backend startup complete. Model loaded. SHAP explainer will initialize on first prediction.")


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "api": settings.API_TITLE,
        "version": settings.API_VERSION,
        "documentation": "/docs",
    }


@app.get("/")
async def root():
    return {
        "message": "BEHRT explainability backend is running",
        "version": settings.API_VERSION,
        "health": "/health",
        "predict": "/api/predict",
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Start the BEHRT FastAPI backend.")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind the server to.")
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "5000")), help="Port to bind the server to.")
    parser.add_argument("--reload", action="store_true", help="Enable Uvicorn reload for development.")
    return parser.parse_args()


if __name__ == "__main__":
    import uvicorn

    args = parse_args()
    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        reload=args.reload,
    )
