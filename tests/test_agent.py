"""Sikl soxta model bilan: modelga nima yuborilgani va bazada nima qolgani tekshiriladi."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.orm import sessionmaker

from app.agent import loop
from app.agent.loop import handle_message
from app.agent.tools import TOOL_SPECS
from app.db.models import (
    ChatMessage,
    PendingAction,
    Product,
    RequestLog,
    Sale,
    StockMovement,
)
from app.db.seed import seed_products
from app.llm.base import AssistantText, LLMError, ModelReply, ToolCall, ToolResult, UserText
from app.llm.fake import FakeModel
from app.services.actions import confirm_action, reject_action
from app.services.reports import shop_today

OWNER = 101
SHIRT = {"name": "ko'ylak", "color": "ko'k"}


def calls(*pairs, **fields):
    return ModelReply(
        tool_calls=tuple(ToolCall(f"c{i}", name, args) for i, (name, args) in enumerate(pairs)),
        **fields,
    )


@pytest.fixture
def shop(session):
    seed_products(session)
    session.commit()


@pytest.fixture
def ask(clean_engine, shop):
    def ask(text, *replies, telegram_id=OWNER):
        model = FakeModel(*replies)
        reply = handle_message(
            sessionmaker(clean_engine), model, telegram_id=telegram_id, text=text
        )
        return reply, model

    return ask


def results(model, request=-1):
    return [
        (json.loads(m.content), m.is_error)
        for m in model.requests[request].messages
        if isinstance(m, ToolResult)
    ]


def pending(session):
    session.expire_all()
    return session.scalars(select(PendingAction).order_by(PendingAction.id)).all()


def snapshot(session):
    session.expire_all()
    return (
        session.execute(
            select(Product.id, Product.price, Product.stock).order_by(Product.id)
        ).all(),
        session.scalar(select(func.count()).select_from(Sale)),
        session.scalar(select(func.count()).select_from(StockMovement)),
    )


def test_no_tool_changes_products_sales_or_movements(ask, session):
    before = snapshot(session)
    today = shop_today().isoformat()
    full = SHIRT | {"size": "M"}
    reply, model = ask(
        "ko'k ko'ylak M: 2 ta sotildi, 5 ta keldi, narxi 170 ming, hisobot ber",
        calls(
            ("find_product", SHIRT),
            ("sales_report", {"first_day": today, "last_day": today}),
            ("propose_sale", full | {"quantity": 2}),
            ("propose_restock", full | {"quantity": 5}),
            ("propose_price_change", full | {"new_price": 170_000}),
            ("show_cards", {}),
        ),
        ModelReply(text="Tayyor"),
    )
    assert {spec.name for spec in TOOL_SPECS} == {
        c.name for c in model.requests[1].messages[1].tool_calls
    }
    assert not any(is_error for _, is_error in results(model))
    assert [(a.type, a.quantity, a.new_price, a.telegram_id) for a in pending(session)] == [
        ("sale", 2, None, OWNER),
        ("restock", 5, None, OWNER),
        ("price_change", None, 170_000, OWNER),
    ]
    assert len(reply.action_ids) == 3
    assert snapshot(session) == before


def test_question_then_short_answer(ask, session):
    """Noaniq mahsulotda taklif yaratilmaydi, "M" javobi tarix orqali tushuniladi."""
    reply, model = ask(
        "5 ta ko'k ko'ylak sotildi",
        calls(("propose_sale", SHIRT | {"quantity": 5})),
        ModelReply(text="Qaysi o'lcham: L, M yoki XL?"),
    )
    [(content, is_error)] = results(model)
    assert is_error and content["error"] == "ambiguous"
    assert [v["size"] for v in content["variants"]] == ["M", "L", "XL"]
    assert reply.action_ids == () and pending(session) == []

    reply, model = ask(
        "M",
        calls(("propose_sale", SHIRT | {"size": "M", "quantity": 5})),
        ModelReply(text="Kartani tekshiring"),
    )
    assert model.requests[0].messages == (
        UserText("5 ta ko'k ko'ylak sotildi"),
        AssistantText("Qaysi o'lcham: L, M yoki XL?"),
        UserText("M"),
    )
    assert [a.quantity for a in pending(session)] == [5]


def test_size_guessed_by_the_model_is_refused(ask, session):
    _, model = ask(
        "5 ta ko'k ko'ylak sotildi",
        calls(("propose_sale", SHIRT | {"size": "M", "quantity": 5})),
        ModelReply(text="Qaysi o'lcham?"),
    )
    assert results(model)[0][0]["error"] == "ambiguous"
    assert pending(session) == []


def test_history_note_copied_by_the_model_is_hidden(ask):
    reply, _ = ask(
        "1 ta kepka sotildi",
        calls(("propose_sale", {"name": "kepka", "quantity": 1})),
        ModelReply(text="Kartani tekshiring\n(ilova: ko'rsatildi: sotuv, 1 dona: kepka)"),
    )
    assert reply.text == "Kartani tekshiring"


def test_two_products_and_repeated_call(ask, session):
    kepka = ("propose_sale", {"name": "kepka", "quantity": 1})
    reply, model = ask(
        "1 ta kepka va 2 ta sharf sotildi",
        calls(kepka, ("propose_sale", {"name": "шарф", "quantity": 2})),
        calls(kepka),
        ModelReply(text=""),
    )
    assert [a.quantity for a in pending(session)] == [1, 2]
    assert len(reply.action_ids) == 2
    assert results(model)[2][0]["status"] == "already_waiting"


def test_same_open_proposal_is_shown_again_not_duplicated(ask, session):
    """Ikkita bir xil kartani tasdiqlab, sotuvni ikki marta yozib bo'lmasin."""
    sale = calls(("propose_sale", {"name": "kepka", "quantity": 1}))
    done = ModelReply(text="ok")
    [first] = ask("1 ta kepka sotildi", sale, done)[0].action_ids
    assert ask("1 ta kepka sotildi", sale, done)[0].action_ids == (first,)
    assert len(pending(session)) == 1

    # Boshqa son, boshqa egasi va yakunlangan taklif bunga kirmaydi.
    other = calls(("propose_sale", {"name": "kepka", "quantity": 2}))
    assert ask("2 ta kepka sotildi", other, done)[0].action_ids != (first,)
    assert ask("1 ta kepka", sale, done, telegram_id=OWNER + 1)[0].action_ids != (first,)
    confirm_action(session, telegram_id=OWNER, action_id=first)
    session.commit()
    [second] = ask("yana 1 ta kepka sotildi", sale, done)[0].action_ids
    assert second != first

    session.get(PendingAction, second).expires_at = datetime.now(UTC) - timedelta(seconds=1)
    session.commit()
    assert ask("1 ta kepka sotildi", sale, done)[0].action_ids != (second,)


@pytest.mark.parametrize(
    ("name", "arguments", "error"),
    [
        ("delete_product", {"id": 1}, "unknown_tool"),
        ("propose_sale", {"name": "kepka"}, "invalid_arguments"),
        ("propose_sale", {"name": "", "quantity": 1}, "invalid_arguments"),
        ("propose_sale", {"name": "kepka", "quantity": "3"}, "invalid_arguments"),
        ("propose_sale", {"name": "kepka", "quantity": 1, "price": 1}, "invalid_arguments"),
        ("propose_sale", {"name": "kepka", "quantity": 0}, "InvalidQuantity"),
        ("propose_sale", {"name": "kepka", "quantity": 99}, "insufficient_stock"),
        ("propose_sale", {"name": "paypoq", "quantity": 1}, "not_found"),
        ("propose_price_change", {"name": "kepka", "new_price": 55_000}, "same_price"),
        ("propose_price_change", {"name": "kepka", "new_price": 0}, "InvalidPrice"),
        (
            "sales_report",
            {"first_day": "2026-12-30", "last_day": "2026-12-01"},
            "invalid_arguments",
        ),
        (
            "sales_report",
            {"first_day": "9999-12-31", "last_day": "9999-12-31"},
            "invalid_arguments",
        ),
        ("sales_report", {"first_day": "kecha", "last_day": "bugun"}, "invalid_arguments"),
    ],
)
def test_errors_go_back_to_the_model(ask, session, name, arguments, error):
    reply, model = ask("kepka", calls((name, arguments)), ModelReply(text="Bo'lmadi"))
    [(content, is_error)] = results(model)
    assert is_error and content["error"] == error
    assert reply.text == "Bo'lmadi"
    assert pending(session) == []
    assert session.scalars(select(RequestLog.error).order_by(RequestLog.id)).all() == [error, None]


def test_find_product_sums_stock_in_code(ask):
    _, model = ask(
        "Сколько осталось белых футболок?",
        calls(("find_product", {"name": "футболка", "color": "белый"})),
        ModelReply(text="60"),
    )
    [(content, _)] = results(model)
    assert (content["matches"], content["total_stock"]) == (3, 60)


def test_whole_stock_is_listed_by_code(ask, session):
    """Model "ro'yxat yuqorida" deydi, ro'yxatni esa egasiga kod ko'rsatishi kerak."""
    reply, model = ask(
        "Qoldiq",
        calls(("find_product", {}), ("find_product", {"name": " "})),
        ModelReply(text="Mana ombor qoldig'i."),
    )
    [report] = reply.reports
    products = session.scalars(select(Product)).all()
    shirts = [p for p in products if (p.name_uz, p.color_uz) == ("ko'ylak", "ko'k")]
    sizes = ", ".join(f"{p.size} – {p.stock}" for p in sorted(shirts, key=lambda p: p.id))
    assert len({p.price for p in shirts}) > 1  # narxi boshqa o'lcham alohida qatorda
    assert all(f"{p.size} – {p.stock}" in report for p in shirts), sizes
    assert all(p.name_uz in report for p in products)
    assert report.endswith(f"Jami: {sum(p.stock for p in products)} dona")
    assert "instruction" in results(model)[0][0]

    # Bitta variant topilsa, model javobining o'zi yetadi.
    reply, _ = ask("sharf qancha", calls(("find_product", {"name": "sharf"})), DONE)
    assert reply.reports == ()


def test_variants_of_one_product_are_listed_by_code(ask):
    find = calls(("find_product", {"name": "ko'ylak"}))
    for text in ("ko'ylaklarda nechta qoldiq qoldi", "Ro'yxat yo'qku, tashla"):
        reply, _ = ask(text, find, ModelReply(text="Ro'yxat quyida:"))
        [report] = reply.reports
        assert "• ko'ylak, oq: M – 10, L – 6 dona, " in report
        assert "sharf" not in report


def test_stock_list_does_not_close_the_owners_request(ask, session):
    """Ro'yxat sotuv haqidagi gapdan keyin chiqsa ham, "M" javobi unga bog'lanadi."""
    ask(
        "5 ta ko'k ko'ylak sotildi",
        calls(("find_product", SHIRT)),
        ModelReply(text="O'lchamini yozing."),
    )
    ask("M", sale(5, **SHIRT_M), DONE)
    assert [a.quantity for a in pending(session)] == [5]


def test_cards_are_shown_with_their_real_state(ask, session):
    """Model tasdiqlangan sotuvni "yozilmadi" degan: holatni egasiga kod ko'rsatadi."""
    [first] = ask("1 ta sharf sotildi", sale(1, name="sharf"), DONE)[0].action_ids
    [second] = ask("yo'q, 2 ta", sale(2, name="sharf"), DONE)[0].action_ids
    [other] = ask("1 ta kepka sotildi", sale(1, name="kepka"), DONE)[0].action_ids
    ask("1 ta kepka sotildi", sale(1, name="kepka"), DONE, telegram_id=OWNER + 1)
    confirm_action(session, telegram_id=OWNER, action_id=second)
    # Tugmasi bosilmay muddati o'tgan karta ochiq bo'lib ko'rinmasin.
    session.get(PendingAction, first).expires_at = datetime.now(UTC)
    session.commit()

    look = ModelReply(text="Kartalarga qarang")
    reply, model = ask("yozildimi?", calls(("show_cards", {})), look)
    assert reply.action_ids == (first, second, other)
    assert [a.status for a in pending(session)][:3] == ["expired", "confirmed", "pending"]
    assert "confirmed" not in json.dumps(results(model))

    reply, _ = ask("sharf-chi?", calls(("show_cards", {"name": "sharf"})), look)
    assert reply.action_ids == (first, second)
    _, model = ask("kamar-chi?", calls(("show_cards", {"name": "kamar"})), look)
    assert results(model)[0][0]["error"] == "no_recent_cards"


def test_missing_variant_lists_what_exists(ask):
    _, model = ask(
        "yashil sviter bormi",
        calls(("find_product", {"name": "sviter", "color": "yashil"})),
        ModelReply(text="Yo'q"),
    )
    assert len(results(model)[0][0]["other_variants"]) == 2


def test_report_numbers_are_shown_to_owner_not_to_model(ask, session):
    reply, _ = ask(
        "2 ta kepka sotildi",
        calls(("propose_sale", {"name": "kepka", "quantity": 2})),
        ModelReply(text="ok"),
    )
    confirm_action(session, telegram_id=OWNER, action_id=reply.action_ids[0])
    session.commit()

    today = shop_today().isoformat()
    reply, model = ask(
        "bugun qancha savdo?",
        calls(("sales_report", {"first_day": today, "last_day": today})),
        ModelReply(text="Hisobot yuqorida"),
    )
    [report] = reply.reports
    assert "Jami: 2 dona, 110 000 so'm" in report
    assert results(model) == [({"status": "shown_to_owner", "has_sales": True}, False)]


def test_step_limit(ask, session):
    looping = [calls(("find_product", {"name": "kepka"})) for _ in range(loop.MAX_STEPS)]
    reply, model = ask("kepka", *looping)
    assert reply.text == loop.UNFINISHED
    assert len(model.requests) == loop.MAX_STEPS


def test_model_failure_before_any_result(ask, session):
    with pytest.raises(LLMError):
        ask("salom", LLMError("RateLimitError (status=429)"))
    assert session.scalars(select(RequestLog.error)).all() == ["RateLimitError (status=429)"]
    assert session.scalar(select(func.count()).select_from(ChatMessage)) == 0


def test_model_failure_after_proposal_keeps_the_card(ask):
    reply, _ = ask(
        "1 ta kepka sotildi",
        calls(("propose_sale", {"name": "kepka", "quantity": 1})),
        LLMError("APITimeoutError (status=None)"),
    )
    assert reply.text == loop.PARTIAL
    assert len(reply.action_ids) == 1


def test_log_counts_tokens_once_per_model_call(ask, session):
    ask(
        "kepka va sharf",
        calls(
            ("find_product", {"name": "kepka"}),
            ("find_product", {"name": "sharf"}),
            input_tokens=100,
            output_tokens=10,
        ),
        ModelReply(text="ok", input_tokens=150, output_tokens=5),
    )
    rows = session.scalars(select(RequestLog).order_by(RequestLog.id)).all()
    assert [(r.tool_name, r.input_tokens, r.output_tokens) for r in rows] == [
        ("find_product", 100, 10),
        ("find_product", None, None),
        (None, 150, 5),
    ]
    assert rows[1].arguments == {"name": "sharf"}


def test_history_is_private_recent_and_limited(ask, session):
    for number in range(5):
        ask(f"savol {number}", ModelReply(text=f"javob {number}"))
    _, model = ask("birovniki", ModelReply(text="ok"), telegram_id=OWNER + 1)
    assert model.requests[0].messages == (UserText("birovniki"),)

    _, model = ask("yangi", ModelReply(text="ok"))
    texts = [m.text for m in model.requests[0].messages]
    assert texts == ["savol 2", "javob 2", "savol 3", "javob 3", "savol 4", "javob 4", "yangi"]

    session.execute(update(ChatMessage).values(created_at=datetime.now(UTC) - timedelta(hours=2)))
    session.commit()
    _, model = ask("ertasiga", ModelReply(text="ok"))
    assert model.requests[0].messages == (UserText("ertasiga"),)


def test_proposal_is_remembered_as_unconfirmed(ask):
    ask(
        "1 ta kepka sotildi",
        calls(("propose_sale", {"name": "kepka", "quantity": 1})),
        ModelReply(text=""),
    )
    _, model = ask("ha", ModelReply(text="Tugmani bosing"))
    # Suhbatda emas, prompt'da: model o'z javobiga taqlid qilmasin.
    [request] = model.requests
    assert request.messages == (UserText("ha"),)
    owner, answer = request.system.splitlines()[-2:]
    assert "1 ta kepka sotildi" in owner
    assert "hali tasdiqlanmagan: sotuv, 1 dona: kepka, qora" in answer


@pytest.mark.parametrize(
    ("press", "state"),
    [
        (confirm_action, "tasdiqlangan va yozilgan"),
        (reject_action, "rad etilgan"),
        (None, "muddati o'tgan, yozilmagan"),
    ],
)
def test_note_shows_the_current_state_of_the_card(ask, session, press, state):
    [action_id] = ask("1 ta kepka sotildi", sale(1, name="kepka"), DONE)[0].action_ids
    if press:
        press(session, telegram_id=OWNER, action_id=action_id)
    else:
        # Tugma bosilmagan: bazada hali `pending`, lekin muddati o'tgan.
        session.get(PendingAction, action_id).expires_at = datetime.now(UTC)
    session.commit()

    _, model = ask("1 ta kepka sotildi", sale(1, name="kepka"), DONE)
    note = model.requests[0].system.splitlines()[-1]
    assert f"ko'rsatildi: {state}: sotuv, 1 dona: kepka, qora" in note
    assert "#" not in note
    assert len(pending(session)) == 2


def test_answer_about_a_shown_card_is_not_repeated_to_the_model(ask):
    ask("1 ta kepka sotildi", sale(1, name="kepka"), DONE)
    _, model = ask("yozildimi?", ModelReply(text="Qarang"))
    assert DONE.text not in model.requests[0].system
    assert "sotuv, 1 dona: kepka" in model.requests[0].system


def test_note_with_a_card_and_a_report(ask):
    today = shop_today().isoformat()
    ask(
        "1 ta kepka sotildi, hisobot ber",
        calls(
            ("sales_report", {"first_day": today, "last_day": today}),
            ("propose_sale", {"name": "kepka", "quantity": 1}),
        ),
        DONE,
    )
    _, model = ask("salom", ModelReply(text="Salom"))
    note = model.requests[0].system.splitlines()[-1]
    assert f"ko'rsatildi: savdo hisoboti {today}" in note
    assert "; hali tasdiqlanmagan: sotuv, 1 dona: kepka, qora" in note


def test_owner_text_that_looks_like_a_note_is_not_touched(ask):
    text = "(ilova: ko'rsatildi: #77 sotuv)"
    ask(text, ModelReply(text="Tushunmadim"))
    _, model = ask("salom", ModelReply(text="Salom"))
    assert model.requests[0].messages[0] == UserText(text)


def test_answered_question_leaves_the_conversation(ask):
    ask("ko'k ko'ylak sotildi, 5 ta", ModelReply(text="Qaysi o'lcham?"))
    ask(
        "M",
        calls(("propose_sale", SHIRT | {"size": "M", "quantity": 5})),
        ModelReply(text="Tugmani bosing"),
    )
    _, model = ask("ha", ModelReply(text="Kartadagi tugmani bosing"))
    assert model.requests[0].messages == (UserText("ha"),)
    assert "Qaysi o'lcham?" in model.requests[0].system


def sale(quantity, **fields):
    return calls(("propose_sale", {**fields, "quantity": quantity}))


DONE = ModelReply(text="Tugmani bosing")
SHIRT_M = SHIRT | {"size": "M"}


def test_sizes_listed_by_the_bot_are_not_the_owners_choice(ask, session):
    ask("5 ta ko'k ko'ylak sotildi", ModelReply(text="Qaysi o'lcham: M, L yoki XL?"))
    _, model = ask("ha", sale(5, **SHIRT_M), ModelReply(text="Qaysi biri?"))
    assert results(model)[0][0]["error"] == "ambiguous"
    assert pending(session) == []


def test_size_from_a_finished_request_does_not_leak(ask, session):
    ask("2 ta oq futbolka M sotildi", sale(2, name="futbolka", color="oq", size="M"), DONE)
    _, model = ask("3 ta ko'k ko'ylak sotildi", sale(3, **SHIRT_M), ModelReply(text="Qaysi?"))
    assert results(model)[0][0]["error"] == "ambiguous"
    assert len(pending(session)) == 1


def test_question_asked_together_with_a_card_can_be_answered(ask, session):
    ask(
        "2 ta kepka va 1 ta oq futbolka sotildi",
        calls(
            ("propose_sale", {"name": "kepka", "quantity": 2}),
            ("propose_sale", {"name": "futbolka", "color": "oq", "quantity": 1}),
        ),
        ModelReply(text="Futbolka qaysi o'lcham?"),
    )
    reply, _ = ask("M", sale(1, name="futbolka", color="oq", size="M"), DONE)
    assert len(reply.action_ids) == 1
    assert [a.quantity for a in pending(session)] == [2, 1]


def test_details_given_over_several_messages(ask, session):
    ask("ko'k ko'ylak sotildi", ModelReply(text="Nechta?"))
    ask("5 ta", ModelReply(text="Qaysi o'lcham?"))
    ask("M", sale(5, **SHIRT_M), DONE)
    assert [a.quantity for a in pending(session)] == [5]


def test_open_restock_is_not_duplicated_after_price_change(ask, session):
    restock = calls(("propose_restock", {"name": "sharf", "quantity": 10}))
    price = calls(("propose_price_change", {"name": "sharf", "new_price": 65_000}))
    [first] = ask("10 ta sharf keldi", restock, DONE)[0].action_ids
    [change] = ask("sharf narxi 65 ming", price, DONE)[0].action_ids
    confirm_action(session, telegram_id=OWNER, action_id=change)
    session.commit()
    assert ask("10 ta sharf keldi", restock, DONE)[0].action_ids == (first,)


def test_card_shown_again_also_leaves_the_conversation(ask):
    for _ in range(2):
        ask("1 ta kepka sotildi", sale(1, name="kepka"), ModelReply(text=""))
    _, model = ask("salom", ModelReply(text="Salom"))
    assert model.requests[0].messages == (UserText("salom"),)


def test_misspelled_name_returns_hint_but_no_card(ask, session):
    """Kod o'xshash nomni faqat aytadi, taklifni model yangi chaqiruv bilan yaratadi."""
    reply, model = ask(
        "2 ta qora kepke sotldi",
        calls(("propose_sale", {"name": "kepke", "color": "qora", "quantity": 2})),
        ModelReply(text="Kepkami?"),
    )
    [(content, is_error)] = results(model)
    assert is_error and content["error"] == "not_found"
    assert "kepka" in content["similar_names"]
    assert reply.action_ids == () and pending(session) == []
