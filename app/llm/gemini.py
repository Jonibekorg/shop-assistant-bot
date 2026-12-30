"""Gemini, Interactions API. Tarixni o'zimiz yuritamiz, Google'da saqlanmaydi (store=False)."""

from collections.abc import Sequence
from typing import Any

from google import genai
from google.genai import types

from app.llm.base import (
    AssistantText,
    LLMError,
    Message,
    ModelReply,
    ToolCall,
    ToolResult,
    ToolSpec,
    UserText,
)

# Javob odatda 1-3 soniyada keladi, ba'zi so'rovlar esa osilib qoladi: uzoq kutgandan
# ko'ra qayta yuborish tezroq. SDK timeout'dan keyin o'zi qayta urinmaydi.
TIMEOUT_MS = 15_000
ATTEMPTS = 2
RETRY_ERRORS = {"APITimeoutError", "APIConnectionError"}
# 429 bu yerda yo'q: limit bir necha soniyada ochilmaydi, qayta urinish uni yana sarflaydi.
RETRY_STATUS_CODES = [500, 502, 503, 504]


class GeminiModel:
    def __init__(self, *, api_key: str, model: str, client: Any = None) -> None:
        self._model = model
        self._client = client or genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=TIMEOUT_MS,
                retry_options=types.HttpRetryOptions(
                    attempts=2, max_delay=4, http_status_codes=RETRY_STATUS_CODES
                ),
            ),
        )

    def generate(
        self, *, system: str, messages: Sequence[Message], tools: Sequence[ToolSpec]
    ) -> ModelReply:
        steps = [step for message in messages for step in _to_steps(message)]
        request = {
            "model": self._model,
            "input": steps,
            "system_instruction": system,
            "tools": [_to_tool(tool) for tool in tools],
            "generation_config": {"thinking_level": "low"},
            "store": False,
        }
        return _to_reply(self._create(request))

    def _create(self, request: dict[str, Any]) -> Any:
        for attempt in range(1, ATTEMPTS + 1):
            try:
                return self._client.interactions.create(**request)
            # SDK bu API'ning xato sinflarini ochiq moduldan bermaydi: hammasi ushlanadi,
            # javobsiz qolgan so'rov esa nomidan taniladi.
            except Exception as error:
                name = type(error).__name__
                if name in RETRY_ERRORS and attempt < ATTEMPTS:
                    continue
                status = getattr(error, "status_code", None)
                raise LLMError(f"{name} (status={status})") from error
        raise AssertionError("bu yerga yetib kelinmaydi")


def _to_tool(tool: ToolSpec) -> dict[str, Any]:
    return {
        "type": "function",
        "name": tool.name,
        "description": tool.description,
        "parameters": tool.parameters,
    }


def _to_steps(message: Message) -> list[Any]:
    match message:
        case UserText(text):
            return [{"type": "user_input", "content": [{"type": "text", "text": text}]}]
        case AssistantText(text):
            return [{"type": "model_output", "content": [{"type": "text", "text": text}]}]
        case ToolResult():
            return [
                {
                    "type": "function_result",
                    "call_id": message.call_id,
                    "name": message.name,
                    "result": message.content,
                    "is_error": message.is_error,
                }
            ]
        case ModelReply():
            return list(message.raw)


def _to_reply(interaction: Any) -> ModelReply:
    steps = interaction.steps or []
    calls = tuple(
        ToolCall(id=step.id, name=step.name, arguments=step.arguments)
        for step in steps
        if step.type == "function_call"
    )
    text = (interaction.output_text or "").strip()
    # Tool ham, matn ham yo'q va holat "completed" emas: javob uzilgan yoki rad etilgan.
    if not calls and not text and interaction.status != "completed":
        raise LLMError(f"bo'sh javob (status={interaction.status})")
    usage = interaction.usage
    return ModelReply(
        text=text,
        tool_calls=calls,
        input_tokens=(usage.total_input_tokens or 0) if usage else 0,
        # Fikrlash tokenlari alohida sanaladi, lekin ular ham chiqish tokeni.
        output_tokens=(usage.total_output_tokens or 0) + (usage.total_thought_tokens or 0)
        if usage
        else 0,
        raw=steps,
    )
