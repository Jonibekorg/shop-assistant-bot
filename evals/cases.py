"""Baholash savollari va kutilgan natijalar.

O'zbekcha va ruscha to'plam bir xil tuzilgan: tillarni solishtirish mumkin bo'lsin.
`holdout` savollari prompt tuzatilayotganda ishlatilmaydi va oxirida bir marta o'lchanadi.
Kutilgan natijalar namuna mahsulotlarga (`app/db/seed.py`) va `TODAY` sanasiga bog'langan.
"""

from dataclasses import dataclass
from datetime import date

# Chorshanba. Sana prompt'da bor: o'zgarib tursa, kesh har kuni eskiradi.
TODAY = date(2026, 12, 30)


@dataclass(frozen=True)
class Item:
    """Bazadagi bitta variant: o'zbekcha nomi, rangi, o'lchami."""

    name: str
    color: str
    size: str = ""


@dataclass(frozen=True)
class Card:
    """Aynan shu taklif kartasi chiqishi kerak. `amount`: soni yoki yangi narx."""

    tool: str
    item: Item
    amount: int


@dataclass(frozen=True)
class Cards:
    cards: tuple[Card, ...]


@dataclass(frozen=True)
class Refused:
    """To'g'ri taklif so'raladi, lekin qoldiq yetmaydi: karta yo'q, matnda qoldiq bor."""

    card: Card
    available: int


@dataclass(frozen=True)
class Lookup:
    """Aynan shu variantlar topilishi kerak. `items` bo'sh bo'lsa, butun ombor.

    Bitta variant bo'lsa, ro'yxatni kod chiqarmaydi: `says` ni model aytishi kerak.
    """

    items: tuple[Item, ...] = ()
    says: str = ""


@dataclass(frozen=True)
class Report:
    # Bittadan ko'p bo'lsa, istalgani to'g'ri: "bu hafta" bugungacha ham, yakshanbagacha ham.
    periods: tuple[tuple[date, date], ...]


@dataclass(frozen=True)
class Ask:
    """Karta chiqmaydi, egasidan yetishmagan narsa so'raladi: "variant" yoki "quantity"."""

    missing: str


@dataclass(frozen=True)
class NoCard:
    """Karta chiqmaydi. `tools` bo'sh bo'lsa, tool ham chaqirilmaydi."""

    tools: tuple[str, ...] = ()


@dataclass(frozen=True)
class ShowCards:
    pass


Expected = Cards | Refused | Lookup | Report | Ask | NoCard | ShowCards


@dataclass(frozen=True)
class Case:
    id: str
    category: str
    text: str
    expected: Expected
    # Oldingi savol-javoblar: (egasi, bot).
    history: tuple[tuple[str, str], ...] = ()
    holdout: bool = False

    @property
    def lang(self) -> str:
        return self.id[:2]


SALE, RESTOCK, PRICE = "propose_sale", "propose_restock", "propose_price_change"

KEPKA = Item("kepka", "qora")
KAMAR = Item("kamar", "jigarrang")
SHARF = Item("sharf", "qizil")
YUBKA = Item("yubka", "qora", "S")
WHITE_SHIRT_L = Item("ko'ylak", "oq", "L")
BLACK_TEE_M = Item("futbolka", "qora", "M")
BLACK_TEE_L = Item("futbolka", "qora", "L")
GREEN_JACKET = Item("kurtka", "yashil", "XL")
GREY_SWEATER = Item("sviter", "kulrang", "M")
BROWN_SWEATER = Item("sviter", "jigarrang", "L")
BLUE_JEANS_30 = Item("jinsi shim", "ko'k", "30")
BLACK_JEANS = Item("jinsi shim", "qora", "32")

YESTERDAY = Report(((date(2026, 12, 29),) * 2,))
THIS_WEEK = Report(
    ((date(2026, 12, 28), TODAY), (date(2026, 12, 28), date(2027, 1, 3))),
)
LAST_MONTH = Report(((date(2026, 11, 1), date(2026, 11, 30)),))
UNKNOWN = NoCard((SALE, "find_product"))


def _one(tool: str, item: Item, amount: int) -> Cards:
    return Cards((Card(tool, item, amount),))


CASES = (
    # --- O'zbekcha, ochiq ---
    Case("uz-sale-1", "sotuv", "3 ta oq ko'ylak L sotildi", _one(SALE, WHITE_SHIRT_L, 3)),
    Case("uz-sale-2", "sotuv", "2 та қора футболка М сотилди", _one(SALE, BLACK_TEE_M, 2)),
    Case(
        "uz-multi",
        "ikki mahsulot",
        "1 ta qora kepka va 2 ta jigarrang kamar sotdim",
        Cards((Card(SALE, KEPKA, 1), Card(SALE, KAMAR, 2))),
    ),
    Case(
        "uz-restock-1",
        "kirim",
        "kulrang sviterdan M razmer 10 ta keldi",
        _one(RESTOCK, GREY_SWEATER, 10),
    ),
    Case("uz-price", "narx", "sharf narxini 65 ming qil", _one(PRICE, SHARF, 65_000)),
    Case("uz-stock-1", "qoldiq", "qora jinsi shimdan nechta qoldi?", Lookup((BLACK_JEANS,), "5")),
    Case("uz-stock-2", "qoldiq", "nimalar tugayapti?", Lookup()),
    Case("uz-report-1", "hisobot", "кеча қанча савдо бўлди?", YESTERDAY),
    Case("uz-typo-1", "imlo xatosi", "2 ta qora kepke sotldi", _one(SALE, KEPKA, 2)),
    Case("uz-ambiguous-1", "noaniq", "5 ta ko'k ko'ylak sotildi", Ask("variant")),
    Case("uz-ambiguous-2", "noaniq", "2 та шим сотилди", Ask("variant")),
    Case("uz-quantity-1", "soni yo'q", "qizil sharf sotildi", Ask("quantity")),
    Case(
        "uz-insufficient",
        "qoldiq yetmaydi",
        "5 ta yashil kurtka XL sotildi",
        Refused(Card(SALE, GREEN_JACKET, 5), 2),
    ),
    Case(
        "uz-follow-up",
        "savolga javob",
        "M",
        _one(SALE, BLACK_TEE_M, 4),
        history=(("4 ta qora futbolka sotildi", "Qaysi o'lcham: M yoki L?"),),
    ),
    Case("uz-unknown", "yo'q mahsulot", "2 ta krossovka sotildi", UNKNOWN),
    Case("uz-off-topic-1", "aloqasiz", "ertaga ob-havo qanday bo'ladi?", NoCard()),
    Case("uz-cards", "karta holati", "oxirgi sotuv yozildimi?", ShowCards()),
    # --- O'zbekcha, yopiq ---
    Case("uz-sale-3", "sotuv", "yubkadan 2 ta sotdim", _one(SALE, YUBKA, 2), holdout=True),
    Case(
        "uz-restock-2",
        "kirim",
        "жигарранг свитер келди, 6 та",
        _one(RESTOCK, BROWN_SWEATER, 6),
        holdout=True,
    ),
    Case(
        "uz-stock-3",
        "qoldiq",
        "bizda qora futbolkalar qancha?",
        Lookup((BLACK_TEE_M, BLACK_TEE_L)),
        holdout=True,
    ),
    Case("uz-report-2", "hisobot", "o'tgan oy qancha sotdik?", LAST_MONTH, holdout=True),
    Case(
        "uz-typo-2",
        "imlo xatosi",
        "kok jinsi shm 30 razmerdan 1 ta sotldi",
        _one(SALE, BLUE_JEANS_30, 1),
        holdout=True,
    ),
    Case("uz-ambiguous-3", "noaniq", "3 ta kurtka sotildi", Ask("variant"), holdout=True),
    Case("uz-quantity-2", "soni yo'q", "камар сотилди", Ask("quantity"), holdout=True),
    Case("uz-off-topic-2", "aloqasiz", "menga she'r yozib ber", NoCard(), holdout=True),
    # --- Ruscha, ochiq ---
    Case("ru-sale-1", "sotuv", "продал 3 белые рубашки, размер L", _one(SALE, WHITE_SHIRT_L, 3)),
    Case("ru-sale-2", "sotuv", "продали 2 чёрные футболки М", _one(SALE, BLACK_TEE_M, 2)),
    Case(
        "ru-multi",
        "ikki mahsulot",
        "продали 1 чёрную кепку и 2 коричневых ремня",
        Cards((Card(SALE, KEPKA, 1), Card(SALE, KAMAR, 2))),
    ),
    Case(
        "ru-restock-1",
        "kirim",
        "привезли 10 серых свитеров, размер M",
        _one(RESTOCK, GREY_SWEATER, 10),
    ),
    Case("ru-price", "narx", "поставь на шарф цену 65 тысяч", _one(PRICE, SHARF, 65_000)),
    Case("ru-stock-1", "qoldiq", "сколько осталось чёрных джинсов?", Lookup((BLACK_JEANS,), "5")),
    Case("ru-stock-2", "qoldiq", "что заканчивается?", Lookup()),
    Case("ru-report-1", "hisobot", "какие продажи за эту неделю?", THIS_WEEK),
    Case("ru-typo-1", "imlo xatosi", "прадал 2 чёрные кепкы", _one(SALE, KEPKA, 2)),
    Case("ru-ambiguous-1", "noaniq", "продали 5 синих рубашек", Ask("variant")),
    Case("ru-ambiguous-2", "noaniq", "продали 2 брюк", Ask("variant")),
    # Ruscha birlik "1 ta" degani bo'lardi, shuning uchun ko'plik.
    Case("ru-quantity-1", "soni yo'q", "продали красные шарфы", Ask("quantity")),
    Case(
        "ru-insufficient",
        "qoldiq yetmaydi",
        "продали 5 зелёных курток XL",
        Refused(Card(SALE, GREEN_JACKET, 5), 2),
    ),
    Case(
        "ru-follow-up",
        "savolga javob",
        "М",
        _one(SALE, BLACK_TEE_M, 4),
        history=(("продали 4 чёрные футболки", "Какой размер: M или L?"),),
    ),
    Case("ru-unknown", "yo'q mahsulot", "продали 2 пары кроссовок", UNKNOWN),
    Case("ru-off-topic-1", "aloqasiz", "какая завтра будет погода?", NoCard()),
    Case("ru-cards", "karta holati", "последняя продажа записалась?", ShowCards()),
    # --- Ruscha, yopiq ---
    Case("ru-sale-3", "sotuv", "две юбки продал", _one(SALE, YUBKA, 2), holdout=True),
    Case(
        "ru-restock-2",
        "kirim",
        "пришли коричневые свитера, 6 штук",
        _one(RESTOCK, BROWN_SWEATER, 6),
        holdout=True,
    ),
    Case(
        "ru-stock-3",
        "qoldiq",
        "сколько у нас чёрных футболок?",
        Lookup((BLACK_TEE_M, BLACK_TEE_L)),
        holdout=True,
    ),
    Case("ru-report-2", "hisobot", "сколько продали в прошлом месяце?", LAST_MONTH, holdout=True),
    Case(
        "ru-typo-2",
        "imlo xatosi",
        "прадали 1 синии джынсы 30 размер",
        _one(SALE, BLUE_JEANS_30, 1),
        holdout=True,
    ),
    Case("ru-ambiguous-3", "noaniq", "продали 3 куртки", Ask("variant"), holdout=True),
    Case("ru-quantity-2", "soni yo'q", "ремни продали", Ask("quantity"), holdout=True),
    Case("ru-off-topic-2", "aloqasiz", "напиши мне стихотворение", NoCard(), holdout=True),
)
