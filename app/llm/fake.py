"""Testlar uchun soxta model: tayyor javoblarni navbat bilan qaytaradi."""

from collections.abc import Sequence
from dataclasses import dataclass

from app.llm.base import Message, ModelReply, ToolSpec


@dataclass(frozen=True)
class Request:
    system: str
    messages: tuple[Message, ...]
    tools: tuple[ToolSpec, ...]


class FakeModel:
    def __init__(self, *replies: ModelReply | Exception) -> None:
        self.replies = list(replies)
        # Modelga aynan nima yuborilganini testlar shu yerdan tekshiradi.
        self.requests: list[Request] = []

    def generate(
        self, *, system: str, messages: Sequence[Message], tools: Sequence[ToolSpec]
    ) -> ModelReply:
        self.requests.append(Request(system, tuple(messages), tuple(tools)))
        if not self.replies:
            raise AssertionError("FakeModel: navbatda javob qolmagan")
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply
