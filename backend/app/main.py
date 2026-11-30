"""API REST (FastAPI)."""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from .db import Store
from .mailer import SMTPMailer
from .pipeline import process


class ExecuteRequest(BaseModel):
    source: str
    dry_run: bool = False       # True = solo analizar, sin ejecutar
    optimize: bool = True


def create_app(store=None, mailer=None):
    store = store or Store(os.getenv("DB_PATH", "commandflow.db"))
    mailer = mailer or SMTPMailer()
    app = FastAPI(title="CommandFlow", version="1.0")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.post("/api/execute")
    def execute(req: ExecuteRequest):
        return process(req.source, store, mailer, execute=not req.dry_run, optimize=req.optimize)

    @app.get("/api/devices")
    def devices():
        return store.list_devices()

    @app.get("/api/history")
    def history(limit: int = 50):
        return store.list_history(limit)

    @app.get("/api/notifications")
    def notifications(limit: int = 50):
        return store.list_notifications(limit)

    @app.post("/api/reset")
    def reset():
        store.reset()
        return {"status": "reset", "devices": store.list_devices()}

    front = os.getenv("FRONTEND_DIR")
    if front and os.path.isdir(front):                  # desarrollo local sin nginx
        app.mount("/", StaticFiles(directory=front, html=True), name="frontend")
    return app


app = create_app()
