"""Entry point for the AdFusion API server."""

from __future__ import annotations

import uvicorn

from backend.config.settings import settings


def main() -> None:
    """Run the AdFusion FastAPI application with uvicorn."""
    uvicorn.run(
        "backend.api.app:create_app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        factory=True,
        reload=True,
        log_level=settings.LOG_LEVEL.lower(),
    )


if __name__ == "__main__":
    main()
