# Loyiha holati

Joriy bosqich shu faylda ko'rsatiladi. `SPEC.md` ning 9-bo'limi (0-bosqich) bajarilgan.

## Bosqichlar

| # | Bosqich | Holat |
|---|---|---|
| 0 | Reja, repo, skelet | tayyor |
| 1 | Baza, migratsiya, namuna mahsulotlar, servislar | keyingi |
| 2 | FastAPI va tasdiqlash (LLM'siz) | kutilmoqda |
| 3 | LLM va tool calling | kutilmoqda |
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

## Jadvallar

- `products`: `name_uz`, `name_ru`, `size`, `color_uz`, `color_ru`, `price`, `stock`. Narx va qoldiq ≥ 0, variant takrorlanmaydi.
- `pending_actions`: `telegram_id`, `type`, `product_id`, `quantity`, `unit_price`, `new_price`, `status`, `failure_reason`, `expires_at`. Holatlar: `pending`, `confirmed`, `rejected`, `expired`, `failed`.
- `sales`: `product_id`, `quantity` > 0, `unit_price`, `sold_at`, `pending_action_id` (`UNIQUE`).
- `stock_movements`: `product_id`, `delta`, `reason` (`initial`, `sale`, `restock`), `pending_action_id`.
- `chat_messages`: `telegram_id`, `role`, `content`, `created_at`.
- `request_log`: so'rov, tool, argumentlar, davomiylik, tokenlar, xato.

Pul `BIGINT` (so'm), vaqt `timestamptz`, hisobot kuni `Asia/Tashkent` bo'yicha.

## LLM (2026-12-29 da rasmiy hujjatdan tekshirildi)

- `gemini-4-hydrogen`: stable, bepul tarifda bor, function calling'ni qo'llaydi.
- Usul: `google-genai`, `client.interactions.create(...)`. Tarixni o'zimiz yuritish uchun `store=False`.
- Hujjat: https://aistudio.google.com/docs/function-calling
- Bepul limitlar hali noma'lum, 3-bosqichda egasi AI Studio'dan aytadi.

## Test natijasi

2026-12-29: `pytest` 1 ta test o'tdi, `ruff check` va `ruff format --check` toza.

## Ma'lum muammolar

- `psql` PATH'da yo'q: `C:\Program Files\PostgreSQL\18\bin\psql.exe`.

## Keyingi qadam

1-bosqich. Oldindan kerak: `.env.example` dan `.env` nusxalab, unga PostgreSQL parolini yozish.

## Keyinroq

Ovozli xabar, to'lov, web-panel, MCP, bir nechta agent, bir nechta do'kon, bulutga joylash.
