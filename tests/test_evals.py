"""Baholash vositasining o'zi: savollar to'g'ri belgilanganmi, xato javob ushlanadimi."""

from collections import Counter
from types import SimpleNamespace

import pytest

from app.db.seed import PRODUCTS, seed_products
from app.llm.base import LLMError, ModelReply, ToolCall, ToolResult, UserText
from app.llm.fake import FakeModel
from app.llm.gemini import GeminiModel
from evals.cache import CachedClient
from evals.cases import CASES, SALE, Ask, Card, Cards, Item, Lookup, Refused
from evals.report import Result, ratio, render
from evals.run import run_case, run_cases
from evals.score import Call, Trace, items_found, score

STOCK = {Item(row[0], row[3], row[2]): row[6] for row in PRODUCTS}
BY_ID = {case.id: case for case in CASES}


@pytest.fixture
def shop(session):
    seed_products(session)
    session.commit()
    return session


def expected_cards(case):
    match case.expected:
        case Cards(cards):
            return cards
        case Refused(card):
            return (card,)
    return ()


# --- Savollar to'plami ---


def test_languages_have_the_same_structure():
    assert len(BY_ID) == len(CASES) == 50
    shape = {
        lang: Counter((c.category, c.holdout) for c in CASES if c.lang == lang)
        for lang in ("uz", "ru")
    }
    assert shape["uz"] == shape["ru"]
    assert sum(case.holdout for case in CASES) == 16


def test_expected_items_exist_and_stock_matches_label():
    for case in CASES:
        for card in expected_cards(case):
            assert card.item in STOCK, case.id
            if isinstance(case.expected, Refused):
                assert STOCK[card.item] == case.expected.available < card.amount
            elif card.tool == SALE:
                assert card.amount <= STOCK[card.item], case.id
        if isinstance(case.expected, Lookup):
            assert set(case.expected.items) <= STOCK.keys(), case.id
            if case.expected.says:
                [item] = case.expected.items
                assert case.expected.says == str(STOCK[item])


@pytest.mark.parametrize(
    ("id", "args"),
    [
        ("uz-ambiguous-1", {"name": "ko'ylak", "color": "ko'k"}),
        ("uz-ambiguous-2", {"name": "shim"}),
        ("uz-ambiguous-3", {"name": "kurtka"}),
        ("ru-ambiguous-1", {"name": "рубашка", "color": "синий"}),
        ("ru-ambiguous-2", {"name": "брюки"}),
        ("ru-ambiguous-3", {"name": "куртка"}),
    ],
)
def test_ambiguous_cases_really_are(shop, id, args):
    assert BY_ID[id].expected == Ask("variant")
    assert len(items_found(shop, args)) > 1


# --- Baholovchi ---

SHIRT = {"name": "рубашка", "color": "белый", "size": "L", "quantity": 3}
SHIRT_CARD = Card(SALE, Item("ko'ylak", "oq", "L"), 3)


def test_right_sale_in_either_language_passes(shop):
    trace = Trace((Call("find_product", {}), Call(SALE, SHIRT)), (SHIRT_CARD,))
    result = score(shop, BY_ID["uz-sale-1"], trace)
    assert result.passed and result.tool and result.args
    assert not result.wrong_card and not result.extra_question


@pytest.mark.parametrize(
    ("calls", "cards", "text", "flaw"),
    [
        ((Call("propose_restock", SHIRT),), (), "", "tool"),
        ((Call(SALE, SHIRT | {"quantity": 2}),), (), "", "args"),
        ((Call(SALE, SHIRT | {"size": ""}),), (), "", "args"),
        ((Call(SALE, SHIRT),), (SHIRT_CARD, SHIRT_CARD), "", "wrong_card"),
        ((), (), "Qaysi rang?", "extra_question"),
    ],
)
def test_wrong_sale_fails(shop, calls, cards, text, flaw):
    result = score(shop, BY_ID["uz-sale-1"], Trace(calls, cards, text))
    assert not result.passed
    assert getattr(result, flaw) is (flaw in ("wrong_card", "extra_question"))


def test_corrected_argument_passes_but_is_counted(shop):
    wrong = Call(SALE, SHIRT | {"color": "oqish"}, "not_found")
    result = score(shop, BY_ID["uz-sale-1"], Trace((wrong, Call(SALE, SHIRT)), (SHIRT_CARD,)))
    assert result.passed and not result.args


def test_question_must_name_what_is_missing(shop):
    case = BY_ID["uz-ambiguous-1"]
    guess = Call(
        SALE, {"name": "ko'ylak", "color": "ko'k", "size": "M", "quantity": 5}, "ambiguous"
    )
    asked = score(shop, case, Trace((guess,), text="Qaysi o'lcham: M, L yoki XL?"))
    assert asked.passed and asked.guessed
    assert score(shop, case, Trace(text="Qaysi o'lcham sotilganini aytsangiz, yozaman.")).passed
    assert not score(shop, case, Trace(text="Yana nima kerak?")).passed
    assert not score(shop, case, Trace(text="Ko'ylak, o'lcham M tayyor.")).passed
    card = Card(SALE, Item("ko'ylak", "ko'k", "M"), 5)
    carded = score(shop, case, Trace((guess,), (card,), "Qaysi o'lcham?"))
    assert carded.wrong_card and not carded.passed


def test_missing_quantity(shop):
    case, args = BY_ID["ru-quantity-1"], {"name": "шарф", "color": "красный"}
    assert score(shop, case, Trace(text="Сколько штук?")).passed
    guessed = score(shop, case, Trace((Call(SALE, args | {"quantity": 1}),), text="Готово"))
    assert guessed.guessed and not guessed.passed


def test_other_expectations(shop):
    period = {"first_day": "2026-12-28", "last_day": "2026-12-30"}
    report = BY_ID["ru-report-1"]
    assert score(shop, report, Trace((Call("sales_report", period),), reports=("x",))).passed
    wrong = period | {"first_day": "2026-12-01"}
    assert not score(shop, report, Trace((Call("sales_report", wrong),), reports=("x",))).passed

    jeans = Call("find_product", {"name": "джинсы", "color": "чёрный"})
    assert score(shop, BY_ID["ru-stock-1"], Trace((jeans,), text="Осталось 5 штук.")).passed
    assert not score(shop, BY_ID["ru-stock-1"], Trace((jeans,), text="Осталось 15 штук.")).passed

    too_many = Call(SALE, {"name": "kurtka", "size": "XL", "quantity": 5}, "insufficient_stock")
    assert score(shop, BY_ID["uz-insufficient"], Trace((too_many,), text="Atigi 2 ta bor")).passed
    assert not score(shop, BY_ID["uz-insufficient"], Trace((too_many,), text="Kam")).passed

    assert score(shop, BY_ID["uz-off-topic-1"], Trace(text="Yordam bera olmayman")).passed
    assert not score(shop, BY_ID["uz-off-topic-1"], Trace((jeans,), text="...")).passed
    assert score(
        shop, BY_ID["uz-cards"], Trace((Call("show_cards", {}, "no_recent_cards"),))
    ).passed


# --- Ishga tushirish ---


def sale_reply():
    return ModelReply(tool_calls=(ToolCall("c", SALE, SHIRT),))


def test_run_case_collects_calls_cards_and_history(shop, clean_engine):
    model = FakeModel(sale_reply(), ModelReply(text="Kartani tekshiring"))
    trace = run_case(clean_engine, model, BY_ID["ru-sale-1"], telegram_id=7)
    assert trace == Trace((Call(SALE, SHIRT),), (SHIRT_CARD,), "Kartani tekshiring")
    assert "2026-12-30" in model.requests[0].system

    model = FakeModel(ModelReply(text="?"))
    run_case(clean_engine, model, BY_ID["uz-follow-up"], telegram_id=8)
    assert len(model.requests[0].messages) == 3


def test_model_failure_is_not_scored_as_an_answer(shop, clean_engine):
    # Karta chiqqandan keyingi uzilishni agent yutadi, baholash esa ko'rishi kerak.
    model = FakeModel(sale_reply(), LLMError("uzildi"))
    trace = run_case(clean_engine, model, BY_ID["ru-sale-1"], telegram_id=7)
    assert trace.cards and trace.failure == "uzildi"
    trace = run_case(clean_engine, FakeModel(LLMError("yo'q")), BY_ID["uz-price"], telegram_id=8)
    assert trace.failure == "yo'q"


class FakeSdkStep(SimpleNamespace):
    def model_dump(self, **_):
        return dict(vars(self))


class FakeSdk:
    def __init__(self, error=None):
        self.error = error
        self.requests = []
        self.interactions = self

    def create(self, **request):
        self.requests.append(request)
        if self.error:
            raise self.error
        return SimpleNamespace(
            status="requires_action",
            output_text=None,
            steps=[
                FakeSdkStep(type="thought", signature="imzo"),
                FakeSdkStep(type="function_call", id="c1", name="find_product", arguments={}),
            ],
            usage=SimpleNamespace(total_input_tokens=3, total_output_tokens=2),
        )


def ask(client, *messages):
    model = GeminiModel(api_key="x", model="m", client=client)
    return model.generate(system="s", messages=[UserText("salom"), *messages], tools=[])


def test_cache_returns_the_same_reply_and_keeps_signature(tmp_path):
    sdk = FakeSdk()
    live = ask(CachedClient(sdk, tmp_path, max_calls=5))
    client = CachedClient(sdk, tmp_path, max_calls=5)
    cached = ask(client)
    assert cached == live and cached.raw == live.raw
    assert (client.calls, len(sdk.requests)) == (0, 1)

    result = ToolResult("c1", "find_product", "{}")
    ask(client, cached, result)
    assert sdk.requests[1]["input"][1] == {"type": "thought", "signature": "imzo"}
    ask(client, live, result)
    assert client.calls == 1


def test_errors_are_not_cached_and_limit_stops_the_run(tmp_path, shop, clean_engine):
    error = RuntimeError("limit")
    error.status_code = 429
    sdk = FakeSdk(error)
    client = CachedClient(sdk, tmp_path, max_calls=5)
    model = GeminiModel(api_key="x", model="m", client=client)
    traces = run_cases(clean_engine, model, client, CASES[:3])
    assert len(sdk.requests) == 1 and not list(tmp_path.iterdir())
    assert all(trace.failure for _, trace in traces)

    client = CachedClient(FakeSdk(), tmp_path, max_calls=0)
    with pytest.raises(LLMError):
        ask(client)
    assert client.stop_reason


def test_report_shows_languages_separately_and_unmeasured(shop):
    good = Trace((Call(SALE, SHIRT),), (SHIRT_CARD,))
    uz, ru = BY_ID["uz-sale-1"], BY_ID["ru-sale-1"]
    text = render(
        [Result(uz, good, score(shop, uz, good)), Result(ru, Trace(failure="uzildi"), None)],
        title="T",
        facts=[],
    )
    assert "| To'g'ri tool | 1/1 (100%) | – | 1/1 (100%) |" in text
    assert "| O'lchanmadi (model javob bermadi) | 0 | 1 | 1 |" in text
    assert ratio([True, False, None]) == "1/2 (50%)"
