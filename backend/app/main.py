import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.runs import router as runs_router
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(title="Agentic Delivery Harness", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(runs_router)


@app.on_event("startup")
def startup():
    settings.workspace_root.mkdir(parents=True, exist_ok=True)
    logger.info("Workspace root: %s", settings.workspace_root)
