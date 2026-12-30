"""Taklif yaratish, tasdiqlash va rad etish yo'llari.

Yo'llar oddiy `def`: qulfni kutish event loop'ni to'xtatib qo'ymasin.
"""

from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Request, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.security import TelegramId
from app.db.models import ActionStatus, ActionType, PendingAction, Product
from app.services.actions import (
    FailureReason,
    confirm_action,
    other_open_actions,
    propose_price_change,
    propose_restock,
    propose_sale,
    reject_action,
)
from app.services.cards import action_card

router = APIRouter(prefix="/actions", tags=["actions"])


class _Proposal(BaseModel):
    # Ortiqcha maydon (masalan, narx) jimgina tashlab yuborilmaydi, xato beradi.
    model_config = ConfigDict(extra="forbid", strict=True)
    product_id: int


class SaleProposal(_Proposal):
    type: Literal["sale"]
    quantity: int


class RestockProposal(_Proposal):
    type: Literal["restock"]
    quantity: int


class PriceChangeProposal(_Proposal):
    type: Literal["price_change"]
    new_price: int


Proposal = Annotated[
    SaleProposal | RestockProposal | PriceChangeProposal, Field(discriminator="type")
]


class ActionOut(BaseModel):
    id: int
    type: ActionType
    status: ActionStatus
    failure_reason: FailureReason | None
    expires_at: datetime
    text: str


def action_out(session: Session, action: PendingAction) -> ActionOut:
    product = session.get_one(Product, action.product_id)
    pending = action.status == ActionStatus.PENDING
    others = other_open_actions(session, action) if pending else ()
    return ActionOut(
        id=action.id,
        type=action.type,
        status=action.status,
        failure_reason=action.failure_reason,
        expires_at=action.expires_at,
        text=action_card(action, product, others),
    )


def _run(request: Request, operation: Callable[[Session], PendingAction]) -> ActionOut:
    """Amal bitta tranzaksiyada bajariladi va javobdan oldin commit qilinadi."""
    with request.app.state.session_factory.begin() as session:
        return action_out(session, operation(session))


@router.post("", status_code=status.HTTP_201_CREATED)
def propose(request: Request, telegram_id: TelegramId, proposal: Proposal) -> ActionOut:
    functions = {
        "sale": propose_sale,
        "restock": propose_restock,
        "price_change": propose_price_change,
    }
    fields = proposal.model_dump(exclude={"type"})
    return _run(
        request,
        lambda session: functions[proposal.type](session, telegram_id=telegram_id, **fields),
    )


@router.post("/{action_id}/confirm")
def confirm(request: Request, telegram_id: TelegramId, action_id: int) -> ActionOut:
    """Natija `status` da: `failed` va `expired` ham 200 bilan qaytadi."""
    return _run(
        request,
        lambda session: confirm_action(session, telegram_id=telegram_id, action_id=action_id),
    )


@router.post("/{action_id}/reject")
def reject(request: Request, telegram_id: TelegramId, action_id: int) -> ActionOut:
    return _run(
        request,
        lambda session: reject_action(session, telegram_id=telegram_id, action_id=action_id),
    )
