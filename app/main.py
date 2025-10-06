from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from .db import Base, engine, run_sqlite_automigrations
from .routers import users, meals, reports, recommendations
from .routers import meallogs, assistant


def create_app() -> FastAPI:
    app = FastAPI(title="Diet Recommendation API", version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Create/upgrade tables
    Base.metadata.create_all(bind=engine)
    run_sqlite_automigrations()

    # Routers
    app.include_router(users.router, prefix="/api/users", tags=["users"])
    app.include_router(meals.router, prefix="/api/meals", tags=["meals"])
    app.include_router(reports.router, prefix="/api/reports", tags=["reports"])
    app.include_router(recommendations.router, prefix="/api/recommendations", tags=["recommendations"])
    app.include_router(meallogs.router, prefix="/api/meallogs", tags=["meallogs"])
    app.include_router(assistant.router, prefix="/api/assistant", tags=["assistant"])

    # Static files and index
    static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
    app.mount("/static", StaticFiles(directory=os.path.abspath(static_dir)), name="static")

    @app.get("/")
    def index():
        index_path = os.path.abspath(os.path.join(static_dir, "index.html"))
        if os.path.exists(index_path):
            return FileResponse(index_path)
        return {"message": "Diet Recommendation API is running"}

    return app


app = create_app()

