"""Docker uchun holat tekshiruvi. Kalitsiz ochiq, shuning uchun hech qanday ma'lumot bermaydi."""

from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

router = APIRouter(tags=["health"])


@router.get("/health")
def health(request: Request) -> dict[str, str]:
    """Baza javob bersa 200. Gemini tekshirilmaydi: har tekshiruv limit sarflardi."""
    try:
        with request.app.state.session_factory() as session:
            session.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Baza javob bermadi") from error
    return {"status": "ok"}
