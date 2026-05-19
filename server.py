"""
DoramaAI — FastAPI server wrapping the Telegram bot for Fly.io deploy.
Health check endpoint + bot running in background thread.
"""
import threading
from contextlib import asynccontextmanager
from fastapi import FastAPI

def _run_bot():
    """Runs the Telegram bot in a separate thread."""
    from main import main
    main()

@asynccontextmanager
async def lifespan(app: FastAPI):
    t = threading.Thread(target=_run_bot, daemon=True)
    t.start()
    yield

app = FastAPI(title="DoramaAI Bot", lifespan=lifespan)

@app.get("/")
def health():
    return {"status": "ok", "bot": "DoramaAI running"}

@app.get("/health")
def health_check():
    return {"status": "ok"}
