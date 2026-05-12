from fastapi import FastAPI

from app.routers.health import router as health_router
from app.routers.screenshots import router as screenshots_router
from app.routers.webhooks import router as webhooks_router
from app.utils.logger import configure_logging


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(title="TradingView Screenshot AI Execution Bot", version="0.1.0")
    app.include_router(health_router)
    app.include_router(screenshots_router)
    app.include_router(webhooks_router)
    return app


app = create_app()

