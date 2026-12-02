"""FastAPI application entrypoint, lifespan scheduler, API routers, and static SPA serving."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.alerts import router as alerts_router
from app.api.ingest import router as ingest_router
from app.api.listings import router as listings_router
from app.api.shortlist import router as shortlist_router
from app.db import init_db
from app.scheduler import periodic_sync_loop, sync_sources


def create_app(
    db_path: str | Path | None = None,
    enable_scheduler: bool = True,
) -> FastAPI:
    """Create and configure the FastAPI application instance."""

    @asynccontextmanager
    async def lifespan(app_instance: FastAPI):
        stop_event = asyncio.Event()
        bg_task: asyncio.Task[None] | None = None

        conn = init_db(db_path)
        try:
            if enable_scheduler:
                await sync_sources(conn)
                bg_task = asyncio.create_task(
                    periodic_sync_loop(db_path, stop_event, interval_seconds=300)
                )
        finally:
            conn.close()

        try:
            yield
        finally:
            stop_event.set()
            if bg_task is not None:
                if not bg_task.done():
                    bg_task.cancel()
                await asyncio.gather(bg_task, return_exceptions=True)

    app_instance = FastAPI(
        title="Kadubeesanahalli 2BHK Flat-Hunting Notifier (No-Broker)",
        version="0.1.0",
        lifespan=lifespan,
    )
    app_instance.state.db_path = db_path

    @app_instance.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app_instance.include_router(listings_router, prefix="/api")
    app_instance.include_router(ingest_router, prefix="/api")
    app_instance.include_router(alerts_router, prefix="/api")
    app_instance.include_router(shortlist_router, prefix="/api")

    dist_dir = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    index_html = dist_dir / "index.html"
    if index_html.is_file():
        assets_dir = dist_dir / "assets"
        if assets_dir.is_dir():
            app_instance.mount(
                "/assets",
                StaticFiles(directory=str(assets_dir)),
                name="frontend-assets",
            )

        @app_instance.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str):
            if full_path == "api" or full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="Not found")
            candidate = (dist_dir / full_path).resolve()
            if (
                full_path
                and candidate.is_file()
                and str(candidate).startswith(str(dist_dir.resolve()))
            ):
                return FileResponse(candidate)
            return FileResponse(index_html)

    return app_instance


app = create_app()
