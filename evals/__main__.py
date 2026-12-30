"""Baholashni ishga tushirish: python -m evals

Test bazasini tozalaydi: `pytest` bilan bir paytda ishga tushirmang.
"""

import argparse
import sys

from google import genai
from sqlalchemy.orm import Session

from app.config import ROOT, get_settings, require_test_database
from app.llm.gemini import GeminiModel, http_options
from evals.cache import CachedClient
from evals.cases import CASES
from evals.report import Result, render
from evals.run import now_text, prepare_database, run_cases
from evals.score import score

EVALS = ROOT / "evals"


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m evals", description=__doc__)
    parser.add_argument("--holdout", action="store_true", help="yopiq savollar, faqat oxirida")
    parser.add_argument("--only", nargs="+", metavar="ID", help="faqat shu ochiq savollar")
    parser.add_argument("--save", metavar="NOM", help="natijani evals/results/NOM.md ga yozish")
    parser.add_argument("--max-calls", type=int, default=120, help="yangi so'rovlar chegarasi")
    args = parser.parse_args()

    cases = [case for case in CASES if case.holdout == args.holdout]
    if args.only:
        if unknown := set(args.only) - {case.id for case in cases}:
            parser.error(f"bunday savol yo'q: {', '.join(sorted(unknown))}")
        cases = [case for case in cases if case.id in args.only]

    settings = get_settings()
    api_key = settings.gemini_api_key.get_secret_value()
    client = CachedClient(
        genai.Client(api_key=api_key, http_options=http_options()),
        EVALS / "cache",
        args.max_calls,
    )
    model = GeminiModel(api_key=api_key, model=settings.gemini_model, client=client)
    engine = prepare_database(require_test_database(settings))
    traces = run_cases(engine, model, client, cases)
    with Session(engine) as session:
        results = [
            Result(case, trace, None if trace.failure else score(session, case, trace))
            for case, trace in traces
        ]
    engine.dispose()

    kind = "yopiq" if args.holdout else "ochiq"
    text = render(
        results,
        title=f"Baholash: {kind} savollar",
        facts=[
            f"Model: `{settings.gemini_model}`, {now_text()}",
            f"Savollar: {len(cases)} ta, har biri bir marta so'ralgan",
            f"Yangi so'rovlar: {client.calls} ta, qolgani keshdan",
        ],
    )
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    if args.save:
        path = EVALS / "results" / f"{args.save}.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
