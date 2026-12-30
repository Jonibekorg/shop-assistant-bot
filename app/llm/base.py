"""Model uchun umumiy interfeys: Gemini'ni almashtirish uchun shu protokolni yozish kifoya."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol


class LLMError(Exception):
    """Model javob bermadi. Matnda so'rov mazmuni va kalit bo'lmaydi: u logga yoziladi."""


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class UserText:
    text: str


@dataclass(frozen=True)
class AssistantText:
    """Oldingi suhbatdan olingan javob matni."""

    text: str


@dataclass(frozen=True)
class ModelReply:
    text: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    input_tokens: int = 0
    output_tokens: int = 0
    # Provayderning asl javobi. Keyingi qadamda o'zgarishsiz qaytariladi: ichida
    # fikrlash imzolari bor, umumiy turga o'girilsa, ular yo'qoladi.
    raw: Any = field(default=None, repr=False)


@dataclass(frozen=True)
class ToolResult:
    call_id: str
    name: str
    content: str
    is_error: bool = False


Message = UserText | AssistantText | ModelReply | ToolResult


class ChatModel(Protocol):
    def generate(
        self, *, system: str, messages: Sequence[Message], tools: Sequence[ToolSpec]
    ) -> ModelReply: ...
