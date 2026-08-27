from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.api.sync_routes import router as sync_router
from app.api.export_routes import router as export_router


app = FastAPI(
    title="Aviation Maintenance Intelligence Agent",
    description="AI-powered document intelligence system for aircraft maintenance",
    version="1.0.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(router)
app.include_router(sync_router)
app.include_router(export_router)