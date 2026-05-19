"""FastAPI wrapper for DoramaAI Telegram Bot — enables Fly.io deploy."""
import threading
from contextlib import asynccontextmanager
from fastapi import FastAPI

def _run_bot():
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
    return {"status": "ok", "bot": "DoramaAI running 24/7"}

@app.get("/health")
def health_check():
    return {"status": "ok"}
