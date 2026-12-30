# Loyiha holati

Joriy bosqich shu faylda ko'rsatiladi. 0, 1 va 2-bosqichlar bajarilgan.

## Bosqichlar

| # | Bosqich | Holat |
|---|---|---|
| 0 | Reja, repo, skelet | tayyor |
| 1 | Baza, migratsiya, namuna mahsulotlar, servislar | tayyor |
| 2 | FastAPI va tasdiqlash (LLM'siz) | tayyor |
| 3 | LLM va tool calling | keyingi |
| 4 | Telegram bot | kutilmoqda |
| 5 | Baholash | kutilmoqda |
| 6 | Docker, CI, README, video | kutilmoqda |

## Qarorlar (2026-12-29, egasi tasdiqlagan)

| Qaror | Nega |
|---|---|
| `chat_messages` jadvali, modelga oxirgi bir nechta xabar beriladi | "Qaysi o'lcham?" savoliga "M" javobini oldingi gapga bog'lash uchun |
| `color_uz` va `color_ru` alohida | "ko'k" va "синий" bitta mahsulotni topishi kerak |
| Narx taklifda saqlanadi; tasdiqqacha o'zgarsa, sotuv yozilmaydi | Egasi ko'rgan summa yoziladigan summaga teng bo'lsin |
| `failed` holati va `failure_reason` | Tasdiq paytida qoldiq yetmasligi yoki narx o'zgarishi rad etishdan farq qiladi |
| Taklif qatori `FOR UPDATE` bilan qulflanadi, `sales.pending_action_id` `UNIQUE` | Ikki marta bosish ikkita sotuv yozmasin |
| Tasdiqda mahsulot qatori ham `FOR UPDATE` bilan qulflanadi: avval taklif, keyin mahsulot | Bir mahsulotga ikki xil taklif bir paytda tasdiqlansa, ikkalasi ham eski qoldiqni o'qimasin |
| Tasdiq kartasini kod bazadan chiqaradi | LLM matni yoziladigan ma'lumotdan farq qilishi mumkin |
| Bot va API orasida `API_SECRET`, ID'ni API ham tekshiradi | API'ga botni chetlab murojaat qilib bo'lmasin |
| Testlar alohida PostgreSQL bazasida | SQLite qulflarni PostgreSQL kabi tekshira olmaydi |
| Bir gapda bir nechta mahsulot bo'lsa, har biriga alohida taklif | Har birini alohida tasdiqlash yoki rad etish mumkin |

## 1-bosqich qarorlari (2026-12-30)

| Qaror | Nega |
|---|---|
| Servislar commit qilmaydi, tranzaksiyani chaqiruvchi boshqaradi | 2-bosqichda taklif holati va sotuv birga yoziladi yoki birga bekor bo'ladi |
| `stock_movements.pending_action_id` ham `UNIQUE` | Kirimda `sales` qatori yo'q, ikki marta yozilishdan uni shu cheklov saqlaydi |
| Harakat ishorasi va sababi, taklif turi va maydonlari bazada `CHECK` bilan bog'langan | Servisni chetlab ham noto'g'ri qator yozib bo'lmasin |
| Narx taklifdagiga tengligi `record_sale` ichida, qulf ostida tekshiriladi | Tekshiruv bilan yozish orasida narx o'zgarib qolmasin |
| O'lchami yo'q mahsulotda `size` bo'sh matn, `NULL` emas | `NULL` bo'lsa, `UNIQUE` takrorni ushlamaydi |
| `find_products` mos kelganlarning hammasini qaytaradi, o'lcham aniq mos kelishi shart | Tanlash egasining ishi; "L" so'rovi "XL" ni topmasin |

## 2-bosqich qarorlari (2026-12-30)

| Qaror | Nega |
|---|---|
| Tasdiq natijasi (`failed`, `expired` ham) xato emas, 200 va `status` bilan qaytadi | Xato tranzaksiyani bekor qilsa, yangi holat ham yo'qolardi. Ikki marta bosish bir xil javob oladi |
| Yakunlangan taklif o'zgarmaydi; bu tekshiruv muddatdan oldin turadi | Tasdiqlangan taklif keyin "muddati o'tgan" bo'lib ko'rinmasin |
| Narx taklifida ham `unit_price` (eski narx) saqlanadi, tasdiqda solishtiriladi | Egasi "eski → yangi" ni tasdiqlagan. Bu yerda `UNIQUE` himoyasi yo'q, takrorni taklif holati to'xtatadi |
| Taklifni faqat uni yaratgan ID tasdiqlaydi, boshqasiga 404 | Ruxsat etilgan ID'lar bir nechta bo'lishi mumkin |
| Taklif muddati 15 daqiqa, `expired` tugma bosilganda yoziladi | Fon vazifasi kerak emas. Bosilmagan eski taklif bazada `pending` bo'lib qoladi |
| Soni 100 000 tagacha, narx 1 mlrd so'mgacha, narx 0 bo'lmaydi | Chegara servisda: 3-bosqich tool'lari ham shundan o'tadi |
| Commit yo'l ichida, javobdan oldin | Yozilmagan amalga "yozildi" deb javob ketmasin |
| `API_SECRET` 32 belgidan qisqa yoki ID ro'yxati bo'sh bo'lsa, API ishga tushmaydi | Bo'sh kalit bo'sh sarlavhaga teng bo'lib qolardi |

## API

Har so'rovda `X-API-Secret` va `X-Telegram-Id` sarlavhalari kerak (401 va 403).

- `POST /actions`: `{"type": "sale" | "restock", "product_id", "quantity"}` yoki `{"type": "price_change", "product_id", "new_price"}`.
- `POST /actions/{id}/confirm`, `POST /actions/{id}/reject`.
- Javob: `id`, `type`, `status`, `failure_reason`, `expires_at`, `text` (karta matni).

## Jadvallar

- `products`: `name_uz`, `name_ru`, `size`, `color_uz`, `color_ru`, `price`, `stock`. Narx va qoldiq ≥ 0, variant takrorlanmaydi.
- `pending_actions`: `telegram_id`, `type`, `product_id`, `quantity`, `unit_price`, `new_price`, `status`, `failure_reason`, `created_at`, `expires_at`. Holatlar: `pending`, `confirmed`, `rejected`, `expired`, `failed`.
- `sales`: `product_id`, `quantity` > 0, `unit_price`, `sold_at`, `pending_action_id` (`UNIQUE`).
- `stock_movements`: `product_id`, `delta`, `reason` (`initial`, `sale`, `restock`), `pending_action_id` (`UNIQUE`), `created_at`.
- `chat_messages`: `telegram_id`, `role`, `content`, `created_at`.
- `request_log`: so'rov, tool, argumentlar, davomiylik, tokenlar, xato.

Pul `BIGINT` (so'm), vaqt `timestamptz`, hisobot kuni `Asia/Tashkent` bo'yicha.

## LLM (2026-12-29 da rasmiy hujjatdan tekshirildi)

- `gemini-4-hydrogen`: stable, bepul tarifda bor, function calling'ni qo'llaydi.
- Usul: `google-genai`, `client.interactions.create(...)`. Tarixni o'zimiz yuritish uchun `store=False`.
- Hujjat: https://aistudio.google.com/docs/function-calling
- Bepul limitlar hali noma'lum, 3-bosqichda egasi AI Studio'dan aytadi.

## Test natijasi

2026-12-30: `pytest` 100 ta test o'tdi (PostgreSQL 18, `shop_assistant_test`), `ruff check` va `ruff format --check` toza.

`FOR UPDATE` olib tashlansa, parallel sotuv testi yiqiladi. `populate_existing` olib tashlansa, eski qoldiq testi yiqiladi. Taklif qulfida ham ikkalasi shunday tekshirildi: parallel tasdiq testlari yiqiladi.

## Ma'lum muammolar

- `psql` PATH'da yo'q: `C:\Program Files\PostgreSQL\18\bin\psql.exe`.
- `alembic check` `CHECK` cheklovidagi farqni sezmaydi: ular o'zgarsa, migratsiyani qo'lda yozish kerak.
- Qidiruv so'zning lug'atdagi shakliga tayanadi: "белых футболок" yoki imlo xatosi topilmaydi. 3-bosqichda model so'zni asosiy shaklga keltirishi kerak, natija 5-bosqichda o'lchanadi.
- Karta matni faqat o'zbekcha: ruscha yozgan egasiga ham o'zbekcha karta chiqadi.
- Testlar bitta bazani tozalab ishlatadi: ikkita `pytest` ni bir paytda ishga tushirmang.

## Keyingi qadam

3-bosqich: Gemini, tool'lar va tool calling sikli, fake model bilan testlar, haqiqiy model bilan 5 ta so'rov.

Oldindan kerak: `.env` ga `GEMINI_API_KEY` yozish va AI Studio'dagi bepul limitlarni aytish. API'ni ishga tushirish uchun `API_SECRET` (kamida 32 belgi) va `ALLOWED_TELEGRAM_IDS` ham kerak.

## Keyinroq

Ovozli xabar, to'lov, web-panel, MCP, bir nechta agent, bir nechta do'kon, bulutga joylash.
