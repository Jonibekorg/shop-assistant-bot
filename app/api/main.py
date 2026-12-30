"""API ilovasi. Ishga tushirish: `python -m uvicorn app.api.main:create_app --factory`."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, sessionmaker

from app.api import actions, health, messages
from app.api.security import check_settings
from app.config import Settings, get_settings
from app.db.session import get_session_factory
from app.llm.base import ChatModel
from app.llm.gemini import GeminiModel
from app.services.errors import (
    ActionNotFound,
    InvalidPrice,
    InvalidQuantity,
    ProductNotFound,
    ShopError,
)

_STATUS_CODES: dict[type[ShopError], int] = {
    ProductNotFound: status.HTTP_404_NOT_FOUND,
    ActionNotFound: status.HTTP_404_NOT_FOUND,
    InvalidQuantity: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidPrice: status.HTTP_422_UNPROCESSABLE_CONTENT,
}


def _shop_error(request: Request, error: ShopError) -> JSONResponse:
    code = _STATUS_CODES.get(type(error), status.HTTP_409_CONFLICT)
    return JSONResponse({"detail": str(error)}, status_code=code)


def _create_model(settings: Settings) -> ChatModel:
    api_key = settings.gemini_api_key.get_secret_value()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY bo'sh (.env)")
    return GeminiModel(api_key=api_key, model=settings.gemini_model)


def create_app(
    settings: Settings | None = None,
    session_factory: sessionmaker[Session] | None = None,
    model: ChatModel | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    check_settings(settings)

    app = FastAPI(title="shop-assistant-bot")
    app.state.settings = settings
    app.state.session_factory = session_factory or get_session_factory()
    app.state.model = model or _create_model(settings)
    app.add_exception_handler(ShopError, _shop_error)
    app.include_router(actions.router)
    app.include_router(messages.router)
    app.include_router(health.router)
    return app
