"""Taklif yaratish, tasdiqlash va rad etish.

Funksiyalar commit qilmaydi. Tasdiq natijasi (`failed` va `expired` ham) xato emas,
taklif holati sifatida qaytadi: chaqiruvchi uni commit qilishi kerak.
"""

from collections.abc import Collection, Sequence
from datetime import UTC, datetime, timedelta
from enum import StrEnum

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db.models import ActionStatus, ActionType, PendingAction, Product
from app.services.errors import (
    ActionNotFound,
    InsufficientStock,
    InvalidPrice,
    InvalidQuantity,
    PriceChanged,
    ProductNotFound,
    SamePrice,
)
from app.services.prices import change_price
from app.services.stock import record_restock, record_sale

ACTION_TTL = timedelta(minutes=15)
RECENT_AGE = timedelta(days=1)
MAX_RECENT = 5

# Xato yozilgan son (yoki modelning xatosi) taklifga ham aylanmasin.
MAX_QUANTITY = 100_000
MAX_PRICE = 1_000_000_000
# INTEGER chegarasi: undan katta id bazada xato beradi, aslida esa bunday qator yo'q.
MAX_ID = 2**31 - 1


class FailureReason(StrEnum):
    INSUFFICIENT_STOCK = "insufficient_stock"
    PRICE_CHANGED = "price_changed"


def propose_sale(
    session: Session, *, telegram_id: int, product_id: int, quantity: int
) -> PendingAction:
    """Narx bazadan olinadi. Qoldiq shu yerda ham, tasdiq paytida ham tekshiriladi."""
    _check_quantity(quantity)
    product = _get_product(session, product_id)
    if product.stock < quantity:
        raise InsufficientStock(requested=quantity, available=product.stock)
    return _propose(session, telegram_id, ActionType.SALE, product, quantity=quantity)


def propose_restock(
    session: Session, *, telegram_id: int, product_id: int, quantity: int
) -> PendingAction:
    _check_quantity(quantity)
    product = _get_product(session, product_id)
    return _propose(session, telegram_id, ActionType.RESTOCK, product, quantity=quantity)


def propose_price_change(
    session: Session, *, telegram_id: int, product_id: int, new_price: int
) -> PendingAction:
    if not 0 < new_price <= MAX_PRICE:
        raise InvalidPrice(new_price)
    product = _get_product(session, product_id)
    if product.price == new_price:
        raise SamePrice(new_price)
    return _propose(session, telegram_id, ActionType.PRICE_CHANGE, product, new_price=new_price)


def find_open_action(
    session: Session, *, telegram_id: int, type: ActionType, product: Product, **fields: int
) -> PendingAction | None:
    """Shu egasining hali tasdiqlanmagan, aynan shunday taklifi.

    Narxi eskirgan sotuv yoki narx taklifi hisobga olinmaydi: u tasdiqda baribir yozilmaydi.
    Kirim esa narxni tekshirmaydi, shuning uchun narx o'zgarsa ham kuchda.
    """
    if type != ActionType.RESTOCK:
        fields["unit_price"] = product.price
    return session.scalar(
        select(PendingAction)
        .filter_by(
            telegram_id=telegram_id,
            type=type,
            product_id=product.id,
            status=ActionStatus.PENDING,
            **fields,
        )
        .where(PendingAction.expires_at > datetime.now(UTC))
        .order_by(PendingAction.id)
        .limit(1)
    )


def other_open_actions(session: Session, action: PendingAction) -> Sequence[PendingAction]:
    """Shu mahsulotga shu turdagi boshqa ochiq takliflar.

    Egasi sonini tuzatganmi yoki ikkinchi sotuvni aytganmi, kod bilmaydi. Shuning uchun
    eskisi o'zi bekor qilinmaydi, karta egasini ogohlantiradi.
    """
    return session.scalars(
        select(PendingAction)
        .filter_by(
            telegram_id=action.telegram_id,
            type=action.type,
            product_id=action.product_id,
            status=ActionStatus.PENDING,
        )
        .where(PendingAction.id != action.id, PendingAction.expires_at > datetime.now(UTC))
        .order_by(PendingAction.id)
    ).all()


def recent_actions(
    session: Session, *, telegram_id: int, product_ids: Collection[int] | None = None
) -> Sequence[PendingAction]:
    """Egasining so'nggi takliflari, eskisidan yangisiga. `None`: hamma mahsulot bo'yicha."""
    now = datetime.now(UTC)
    # Tugmasi bosilmagan eski taklif kartada hali ochiq bo'lib ko'rinmasin.
    session.execute(
        update(PendingAction)
        .where(
            PendingAction.telegram_id == telegram_id,
            PendingAction.status == ActionStatus.PENDING,
            PendingAction.expires_at <= now,
        )
        .values(status=ActionStatus.EXPIRED)
    )
    query = select(PendingAction).where(
        PendingAction.telegram_id == telegram_id, PendingAction.created_at > now - RECENT_AGE
    )
    if product_ids is not None:
        query = query.where(PendingAction.product_id.in_(product_ids))
    newest = session.scalars(query.order_by(PendingAction.id.desc()).limit(MAX_RECENT)).all()
    return newest[::-1]


def action_states(
    session: Session, *, telegram_id: int, action_ids: Collection[int]
) -> dict[int, ActionStatus]:
    """Takliflarning hozirgi holati. Tugmasi bosilmagan eski taklif ham `expired` sanaladi."""
    now = datetime.now(UTC)
    rows = session.execute(
        select(PendingAction.id, PendingAction.status, PendingAction.expires_at).where(
            PendingAction.telegram_id == telegram_id, PendingAction.id.in_(action_ids)
        )
    )
    return {
        id: ActionStatus.EXPIRED
        if status == ActionStatus.PENDING and expires_at <= now
        else ActionStatus(status)
        for id, status, expires_at in rows
    }


def confirm_action(session: Session, *, telegram_id: int, action_id: int) -> PendingAction:
    """Taklifni bajaradi. Yakunlangan taklif o'zgarmaydi, shuning uchun qayta bosish zararsiz."""
    action = _lock_open_action(session, telegram_id, action_id)
    if action.status != ActionStatus.PENDING:
        return action
    try:
        _apply(session, action)
    except InsufficientStock:
        _fail(action, FailureReason.INSUFFICIENT_STOCK)
    except PriceChanged:
        _fail(action, FailureReason.PRICE_CHANGED)
    else:
        action.status = ActionStatus.CONFIRMED
    session.flush()
    return action


def reject_action(session: Session, *, telegram_id: int, action_id: int) -> PendingAction:
    action = _lock_open_action(session, telegram_id, action_id)
    if action.status == ActionStatus.PENDING:
        action.status = ActionStatus.REJECTED
        session.flush()
    return action


def _check_quantity(quantity: int) -> None:
    if not 0 < quantity <= MAX_QUANTITY:
        raise InvalidQuantity(quantity)


def _get_product(session: Session, product_id: int) -> Product:
    if abs(product_id) > MAX_ID:
        raise ProductNotFound(product_id)
    product = session.get(Product, product_id, populate_existing=True)
    if product is None:
        raise ProductNotFound(product_id)
    return product


def _propose(
    session: Session, telegram_id: int, type: ActionType, product: Product, **fields: int
) -> PendingAction:
    action = PendingAction(
        telegram_id=telegram_id,
        type=type,
        product_id=product.id,
        unit_price=product.price,
        status=ActionStatus.PENDING,
        expires_at=datetime.now(UTC) + ACTION_TTL,
        **fields,
    )
    session.add(action)
    session.flush()
    return action


def _lock_open_action(session: Session, telegram_id: int, action_id: int) -> PendingAction:
    """Taklifni qulflaydi, muddati o'tgan bo'lsa `expired` qiladi.

    Birovning taklifi "topilmadi" deb javob oladi: uning borligi ham oshkor bo'lmasin.
    """
    if abs(action_id) > MAX_ID:
        raise ActionNotFound(action_id)
    action = session.scalar(
        select(PendingAction)
        .where(PendingAction.id == action_id, PendingAction.telegram_id == telegram_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if action is None:
        raise ActionNotFound(action_id)
    # Soat qulf olingandan keyin o'qiladi: kutish paytida muddat o'tib ketishi mumkin.
    if action.status == ActionStatus.PENDING and action.expires_at <= datetime.now(UTC):
        action.status = ActionStatus.EXPIRED
        session.flush()
    return action


def _apply(session: Session, action: PendingAction) -> None:
    match action.type:
        case ActionType.SALE:
            record_sale(
                session,
                product_id=action.product_id,
                quantity=action.quantity,
                unit_price=action.unit_price,
                pending_action_id=action.id,
            )
        case ActionType.RESTOCK:
            record_restock(
                session,
                product_id=action.product_id,
                quantity=action.quantity,
                pending_action_id=action.id,
            )
        case ActionType.PRICE_CHANGE:
            change_price(
                session,
                product_id=action.product_id,
                old_price=action.unit_price,
                new_price=action.new_price,
            )
        case _:
            raise ValueError(f"noma'lum taklif turi: {action.type}")


def _fail(action: PendingAction, reason: FailureReason) -> None:
    action.status = ActionStatus.FAILED
    action.failure_reason = reason
