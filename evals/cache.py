"""Gemini javoblari keshi: bir xil so'rov ikkinchi marta yuborilmaydi.

SDK mijozi o'rniga qo'yiladi, shuning uchun kalitga so'rovning hammasi kiradi: model, prompt,
tool'lar, suhbat va sozlamalar. Ulardan biri o'zgarsa, javob qaytadan so'raladi.
Xato keshlanmaydi.
"""

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any


class Step(dict):
    """Model qadami: keyingi so'rovga JSON bo'lib qaytadi, adapter esa maydonlarini o'qiydi."""

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError:
            raise AttributeError(name) from None


class CallLimit(Exception):
    """Bir ishga tushirishda ruxsat etilgan yangi so'rovlar tugadi."""


class CachedClient:
    def __init__(self, client: Any, directory: Path, max_calls: int) -> None:
        self._client = client
        self._directory = directory
        self._max_calls = max_calls
        self.calls = 0
        self.stop_reason: str | None = None
        self.interactions = self

    def create(self, **request: Any) -> SimpleNamespace:
        body = json.dumps(request, ensure_ascii=False, sort_keys=True)
        path = self._directory / f"{hashlib.sha256(body.encode()).hexdigest()[:32]}.json"
        if path.exists():
            return _restore(json.loads(path.read_text(encoding="utf-8")))
        if self.calls >= self._max_calls:
            self.stop_reason = f"yangi so'rovlar chegarasi: {self._max_calls}"
            raise CallLimit(self.stop_reason)
        self.calls += 1
        try:
            data = _to_json(self._client.interactions.create(**request))
        except Exception as error:
            if getattr(error, "status_code", None) == 429:
                self.stop_reason = "API limiti tugadi (429)"
            raise
        # To'liq kelmagan javob qayta so'ralsin.
        if data["status"] in ("completed", "requires_action"):
            self._directory.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        return _restore(data)


def _to_json(interaction: Any) -> dict[str, Any]:
    usage = interaction.usage
    return {
        "status": str(interaction.status),
        "output_text": interaction.output_text,
        "steps": [
            step.model_dump(mode="json", by_alias=True, exclude_none=True)
            for step in interaction.steps or []
        ],
        "usage": {
            name: getattr(usage, name, None)
            for name in ("total_input_tokens", "total_output_tokens", "total_thought_tokens")
        },
    }


def _restore(data: dict[str, Any]) -> SimpleNamespace:
    # Yangi javob ham shu yo'ldan o'tadi: keyingi qadamning kaliti ikkala holda bir xil.
    return SimpleNamespace(
        status=data["status"],
        output_text=data["output_text"],
        steps=[Step(step) for step in data["steps"]],
        usage=SimpleNamespace(**data["usage"]),
    )
