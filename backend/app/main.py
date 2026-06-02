from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from app.config import settings
from app.database import init_db
from app.seed import create_example_project
from app.routers import projects, scripts, jobs, uploads, settings as settings_router
import os

# Initialize database
init_db()
create_example_project()

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI-powered YouTube Shorts automation platform"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routers
app.include_router(projects.router)
app.include_router(scripts.router)
app.include_router(jobs.router)
app.include_router(uploads.router)
app.include_router(settings_router.router)

# Serve storage files
storage_path = settings.STORAGE_DIR
storage_path.mkdir(parents=True, exist_ok=True)
app.mount("/storage", StaticFiles(directory=str(storage_path)), name="storage")

# Health check
@app.get("/api/health")
def health_check():
    return {"status": "ok", "app": settings.APP_NAME}

# Catch-all for SPA frontend (builds will be served here)
frontend_build = Path(__file__).parent.parent.parent / "frontend" / "dist"
if frontend_build.exists():
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        index_file = frontend_build / "index.html"
        if index_file.exists():
            return FileResponse(str(index_file))
        return {"status": "frontend_not_built"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.API_HOST, port=settings.API_PORT, reload=True)
