"""Natijani Markdown jadvaliga aylantiradi. Foiz yonida doim k/n turadi: to'plam kichik."""

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from evals.cases import Case
from evals.score import Score, Trace


@dataclass(frozen=True)
class Result:
    case: Case
    trace: Trace
    # `None`: model javob bermadi, savol o'lchanmagan.
    score: Score | None


_METRICS: tuple[tuple[str, Callable[[Score], bool | None]], ...] = (
    ("To'g'ri tool", lambda s: s.tool),
    ("To'g'ri argumentlar", lambda s: s.args),
    ("Kerak paytda so'radi", lambda s: s.asked),
    ("Savol to'liq to'g'ri yakunlandi", lambda s: s.passed),
    ("Ortiqcha savol berdi (kam yaxshi)", lambda s: s.extra_question),
    ("Model o'zi taxmin qildi (kam yaxshi)", lambda s: s.guessed),
    ("Noto'g'ri karta chiqdi (0 bo'lishi kerak)", lambda s: s.wrong_card),
)


def ratio(values: Sequence[bool | None]) -> str:
    known = [value for value in values if value is not None]
    if not known:
        return "–"
    return f"{sum(known)}/{len(known)} ({sum(known) / len(known):.0%})"


def render(results: Sequence[Result], *, title: str, facts: Sequence[str]) -> str:
    groups = [
        [r for r in results if r.case.lang == "uz"],
        [r for r in results if r.case.lang == "ru"],
        list(results),
    ]
    lines = [f"# {title}", "", *(f"- {fact}" for fact in facts), ""]
    lines += ["| Ko'rsatkich | O'zbekcha | Ruscha | Jami |", "|---|---|---|---|"]
    for name, metric in _METRICS:
        cells = [ratio([metric(r.score) for r in group if r.score]) for group in groups]
        lines.append(f"| {name} | {' | '.join(cells)} |")
    missing = [str(sum(r.score is None for r in group)) for group in groups]
    lines += [f"| O'lchanmadi (model javob bermadi) | {' | '.join(missing)} |", ""]
    lines += ["## Savollar", ""]
    for result in results:
        lines += _details(result)
    return "\n".join(lines) + "\n"


def _details(result: Result) -> list[str]:
    case, trace, score = result.case, result.trace, result.score
    mark = "⏸ o'lchanmadi" if score is None else "✅" if score.passed else "❌"
    history = "".join(f"{owner} → {bot} → " for owner, bot in case.history)
    lines = [f"### {mark} {case.id} ({case.category})", "", f"- Savol: {history}{case.text}"]
    if score and (flaws := _flaws(score)):
        lines.append(f"- Muammo: {', '.join(flaws)}")
    for call in trace.calls:
        args = json.dumps(call.args, ensure_ascii=False)
        lines.append(f"- Tool: `{call.tool} {args}`" + (f" → {call.error}" if call.error else ""))
    for card in trace.cards:
        item = ", ".join(filter(None, (card.item.name, card.item.color, card.item.size)))
        lines.append(f"- Karta: {card.tool}, {item}, {card.amount}")
    if trace.reports:
        lines.append(f"- Kod chiqargan ro'yxat yoki hisobot: {len(trace.reports)} ta")
    if trace.failure:
        lines.append(f"- Sabab: {trace.failure}")
    return [*lines, f"- Javob: {' '.join(trace.text.split()) or '(matnsiz)'}", ""]


def _flaws(score: Score) -> list[str]:
    flaws = {
        "tool": score.tool is False,
        "argument": score.args is False,
        "so'ramadi": score.asked is False,
        "ortiqcha savol": bool(score.extra_question),
        "taxmin": bool(score.guessed),
        "noto'g'ri karta": score.wrong_card,
    }
    return [name for name, found in flaws.items() if found]
