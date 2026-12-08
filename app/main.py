from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routers import auth, posts, pages

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent

app = FastAPI(title="BiteBuddy")

app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
app.mount("/media", StaticFiles(directory=PROJECT_ROOT / "media"), name="media")

app.include_router(auth.router)
app.include_router(posts.router)
app.include_router(pages.router)

@app.get("/health")
async def health():
    return {"status": "ok"}