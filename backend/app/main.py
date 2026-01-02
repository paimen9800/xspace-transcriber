from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.config import settings
from app.api.routes import jobs, health, preview
from app.api import admin, upload
import os

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, prefix=settings.API_V1_STR, tags=["health"])
app.include_router(jobs.router, prefix=settings.API_V1_STR, tags=["jobs"])
app.include_router(admin.router, prefix=settings.API_V1_STR, tags=["admin"])
app.include_router(upload.router, prefix=settings.API_V1_STR, tags=["upload"])
app.include_router(preview.router, prefix=settings.API_V1_STR, tags=["preview"])

# Serve static files (audio and transcript files)
if os.path.exists(settings.FILE_STORAGE_PATH):
    app.mount("/files", StaticFiles(directory=settings.FILE_STORAGE_PATH), name="files")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Audio Transcriber API",
        "version": "2.0.0",
        "docs": f"{settings.API_V1_STR}/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
