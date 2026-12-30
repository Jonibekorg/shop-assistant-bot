"""API ilovasi. Ishga tushirish: `python -m uvicorn app.api.main:create_app --factory`."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, sessionmaker

from app.api.actions import router
from app.api.security import check_settings
from app.config import Settings, get_settings
from app.db.session import get_session_factory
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


def create_app(
    settings: Settings | None = None, session_factory: sessionmaker[Session] | None = None
) -> FastAPI:
    settings = settings or get_settings()
    check_settings(settings)

    app = FastAPI(title="shop-assistant-bot")
    app.state.settings = settings
    app.state.session_factory = session_factory or get_session_factory()
    app.add_exception_handler(ShopError, _shop_error)
    app.include_router(router)
    return app
