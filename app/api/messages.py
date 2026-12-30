"""Egasining erkin matnli xabari. Javobdagi takliflar `/actions` orqali tasdiqlanadi."""

import logging
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints

from app.agent.loop import handle_message
from app.api.actions import ActionOut, action_out
from app.api.security import TelegramId
from app.db.models import PendingAction
from app.llm.base import LLMError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/messages", tags=["messages"])


def _no_nul(value: str) -> str:
    # PostgreSQL matnida bu belgi bo'lmaydi: 500 o'rniga 422 qaytsin.
    if "\x00" in value:
        raise ValueError("matnda NUL belgisi bor")
    return value


class MessageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=1000),
        AfterValidator(_no_nul),
    ]


class MessageOut(BaseModel):
    # Model yozgan matn, bo'sh bo'lishi mumkin. Summalar faqat `reports` va `actions` da.
    text: str
    reports: list[str]
    actions: list[ActionOut]


@router.post("")
def send_message(request: Request, telegram_id: TelegramId, message: MessageIn) -> MessageOut:
    state = request.app.state
    try:
        reply = handle_message(
            state.session_factory, state.model, telegram_id=telegram_id, text=message.text
        )
    except LLMError as error:
        logger.warning("Model javob bermadi: %s", error)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Yordamchi hozir javob bera olmayapti, birozdan keyin qayta yozing",
        ) from error
    with state.session_factory() as session:
        actions = [
            action_out(session, session.get_one(PendingAction, action_id))
            for action_id in reply.action_ids
        ]
    return MessageOut(text=reply.text, reports=list(reply.reports), actions=actions)
