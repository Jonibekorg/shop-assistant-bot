"""API mijozi. Xatolar `ApiError` bo'lib chiqadi, egasiga matnni handler tuzadi."""

from typing import Literal, Self

import httpx2
from pydantic import BaseModel, ValidationError

# Model sekin javob berib, qayta uringanda ham API birinchi bo'lib tugatsin.
MESSAGE_TIMEOUT = 180
ACTION_TIMEOUT = 15
CONNECT_TIMEOUT = 5

Press = Literal["confirm", "reject"]


class ApiError(Exception):
    """API kutilgan javobni bermadi.

    `status` bo'sh bo'lsa, javob umuman kelmagan: so'rov bajarilgan bo'lishi ham mumkin.
    """

    def __init__(self, reason: str, status: int | None = None) -> None:
        super().__init__(f"{reason} (status={status})")
        self.status = status


class Action(BaseModel):
    id: int
    status: str
    text: str


class Reply(BaseModel):
    text: str
    reports: list[str]
    actions: list[Action]


class ShopApi:
    def __init__(
        self, base_url: str, secret: str, transport: httpx2.AsyncBaseTransport | None = None
    ) -> None:
        self._client = httpx2.AsyncClient(
            base_url=base_url,
            headers={"X-API-Secret": secret},
            transport=transport,
            # Tizimdagi proxy orqali kalit tashqariga chiqib ketmasin.
            trust_env=False,
        )

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self._client.aclose()

    async def send_message(self, telegram_id: int, text: str) -> Reply:
        return await self._post("/messages", telegram_id, MESSAGE_TIMEOUT, Reply, {"text": text})

    async def decide(self, telegram_id: int, action_id: int, press: Press) -> Action:
        return await self._post(
            f"/actions/{action_id}/{press}", telegram_id, ACTION_TIMEOUT, Action
        )

    async def _post[T: BaseModel](
        self,
        path: str,
        telegram_id: int,
        timeout: float,
        result: type[T],
        body: dict[str, str] | None = None,
    ) -> T:
        try:
            response = await self._client.post(
                path,
                json=body,
                headers={"X-Telegram-Id": str(telegram_id)},
                timeout=httpx2.Timeout(timeout, connect=CONNECT_TIMEOUT),
            )
        except httpx2.HTTPError as error:
            raise ApiError(type(error).__name__) from error
        if not response.is_success:
            raise ApiError("API xato qaytardi", response.status_code)
        try:
            return result.model_validate_json(response.content)
        except ValidationError as error:
            # Matnga javob mazmuni tushmasin: u logga yoziladi.
            raise ApiError("API javobi tushunarsiz") from error
