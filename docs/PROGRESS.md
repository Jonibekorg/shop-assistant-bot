# Loyiha holati

Joriy bosqich shu faylda ko'rsatiladi. 0, 1, 2 va 3-bosqichlar bajarilgan.

## Bosqichlar

| # | Bosqich | Holat |
|---|---|---|
| 0 | Reja, repo, skelet | tayyor |
| 1 | Baza, migratsiya, namuna mahsulotlar, servislar | tayyor |
| 2 | FastAPI va tasdiqlash (LLM'siz) | tayyor |
| 3 | LLM va tool calling | tayyor |
| 4 | Telegram bot | keyingi |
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

## 3-bosqich qarorlari (2026-12-30)

| Qaror | Nega |
|---|---|
| `propose_*` `product_id` emas, nom, rang va o'lcham oladi | Mahsulotni kod topadi. Bittadan ko'p mos kelsa, taklif yaratilmaydi |
| Egasi aytmagan o'lcham yoki rangni model qo'shsa, kod rad etadi (`app/agent/grounding.py`) | "Taxmin qilma" degan prompt kafolat emas. Faqat egasining o'z gaplari hisobga olinadi, bot sanagan variantlar emas. Xato bo'lsa, natija ortiqcha savol bo'ladi |
| Hisobot va karta matni modelga berilmaydi, javobda alohida maydonda | Model summani o'zgartirib yoki o'ylab topib yozolmaydi |
| Qoldiq yig'indisi (`total_stock`) tool ichida hisoblanadi | "Сколько белых футболок" savolida model qo'shib o'tirmasin |
| Modelni kutishda ochiq tranzaksiya yo'q, har tool alohida commit | Model bir necha o'n soniya javob bermasligi mumkin |
| Model taklifdan keyin ishlamay qolsa, karta baribir qaytadi | Commit bo'lgan taklif egasidan yashirin qolmasin |
| Tool xatosi istisno emas, modelga natija bo'lib qaytadi | Model argumentni tuzatadi yoki egasidan so'raydi |
| `request_log`: har tool'ga bitta qator, vaqt va token faqat model chaqiruvining birinchi qatorida | Ustun yig'indisi to'g'ri chiqadi, migratsiya kerak emas |
| Tarix: oxirgi 6 ta xabar, 1 soatdan eski emas; model xatosida xabar tarixga yozilmaydi | Kechagi savolga bugungi "M" javob bo'lib qolmasin |
| 429 da qayta urinilmaydi, bitta xabarda ko'pi bilan 6 ta model chaqiruvi | Bepul limit behuda ketmasin |
| Model `gemini-3.1-flash-lite` (egasi tasdiqlagan), oldingisi `gemini-4-hydrogen` | Hydrogen'ning bepul limiti kuniga 20 ta so'rov. Flash-Lite'da 500 (uchinchi tomon o'lchovi), 14 savollik solishtirishda javob bergan 25 tadan 24 tasi to'g'ri. 3.5 Flash-Lite 24/28, sonini o'zidan "1 ta" deb qo'shdi; Gemma 4 asosan 429 va 503 berdi |
| Timeout 15 soniya, timeout va uzilishda bir marta qayta urinish (adapterning o'zida) | Ba'zi so'rovlar osilib qoladi, qolganlari 1-3 soniya. SDK timeout'dan keyin qayta urinmaydi |
| Aynan shunday taklif hali ochiq bo'lsa, yangisi yaratilmaydi, eski karta qayta ko'rsatiladi | Ikkita bir xil kartani tasdiqlab, amalni ikki marta yozib bo'lmasin |
| Karta yoki hisobot chiqqan savol-javob modelga suhbat emas, prompt'dagi ro'yxat bo'lib beriladi | Suhbatda qolsa, model o'zining "tugmani bosing" javobiga taqlid qilib, tool chaqirmasdan shunday yozdi |
| Katalog kirillcha o'zbekchani lotinchaga o'girib ham qidiradi | Model "оқ" ni o'girmasdan yuborishi mumkin |

## API

Har so'rovda `X-API-Secret` va `X-Telegram-Id` sarlavhalari kerak (401 va 403).

- `POST /actions`: `{"type": "sale" | "restock", "product_id", "quantity"}` yoki `{"type": "price_change", "product_id", "new_price"}`.
- `POST /actions/{id}/confirm`, `POST /actions/{id}/reject`.
- `POST /messages`: `{"text"}` (1000 belgigacha). Javob: `text` (model matni, bo'sh bo'lishi mumkin), `reports` (tayyor matnlar), `actions` (takliflar). Model ishlamasa, 503.
- Taklif javobi: `id`, `type`, `status`, `failure_reason`, `expires_at`, `text` (karta matni).

## Jadvallar

- `products`: `name_uz`, `name_ru`, `size`, `color_uz`, `color_ru`, `price`, `stock`. Narx va qoldiq ≥ 0, variant takrorlanmaydi.
- `pending_actions`: `telegram_id`, `type`, `product_id`, `quantity`, `unit_price`, `new_price`, `status`, `failure_reason`, `created_at`, `expires_at`. Holatlar: `pending`, `confirmed`, `rejected`, `expired`, `failed`.
- `sales`: `product_id`, `quantity` > 0, `unit_price`, `sold_at`, `pending_action_id` (`UNIQUE`).
- `stock_movements`: `product_id`, `delta`, `reason` (`initial`, `sale`, `restock`), `pending_action_id` (`UNIQUE`), `created_at`.
- `chat_messages`: `telegram_id`, `role`, `content`, `created_at`.
- `request_log`: so'rov, tool, argumentlar, davomiylik, tokenlar, xato.

Pul `BIGINT` (so'm), vaqt `timestamptz`, hisobot kuni `Asia/Tashkent` bo'yicha.

## LLM (2026-12-29 da rasmiy hujjatdan tekshirildi)

- `gemini-3.1-flash-lite`: stable, bepul tarifda bor. `.env` dagi `GEMINI_MODEL` bilan almashadi.
- Usul: `google-genai`, `client.interactions.create(...)`. Tarixni o'zimiz yuritish uchun `store=False`.
- Hujjat: https://aistudio.google.com/docs/function-calling
- SDK 3.12 da haqiqiy so'rov bilan tekshirildi: `function_call` da `id`, `name`, `arguments`; javobi `function_result` va `call_id`. Model qadamlari (ichida `signature`) keyingi so'rovga o'zgarishsiz qaytariladi. Fikrlash tokenlari `total_output_tokens` ga kirmaydi.
- `thinking_level="low"`. Gemma bu sozlamani qabul qilmaydi (400).
- Bepul limit: taxminan 15 RPM va kuniga 500 ta so'rov (imisofts.com, 2026-12-26; Google raqamni ochiq yozmaydi). Bitta xabar odatda 2 ta so'rov, ya'ni kuniga 250 tacha xabar.

## Test natijasi

2026-12-30: `pytest` 170 ta test o'tdi (PostgreSQL 18, `shop_assistant_test`), `ruff check` va `ruff format --check` toza.

`FOR UPDATE` olib tashlansa, parallel sotuv testi yiqiladi. `populate_existing` olib tashlansa, eski qoldiq testi yiqiladi. Taklif qulfida ham ikkalasi shunday tekshirildi: parallel tasdiq testlari yiqiladi.

### Haqiqiy model (`gemini-3.1-flash-lite`, test bazasida, butun API orqali)

2026-12-30: sotuv, qoldiq, noaniq mahsulot va "M" javobi, hisobot, ruscha kirim bilan narx: hammasi to'g'ri tool va argument bilan o'tdi, odatda 2-3 soniyada. Kirillcha sotuv, takroriy so'rov va aniqlashtirilgan narx o'zgarishi ham o'tdi.

Sinovda topilib tuzatildi: takroriy karta, tool'siz "tugmani bosing" javobi, tarix izohining egasiga ko'rinishi, ruschaga o'zbekcha javob, uzilishda qayta urinilmasligi.

## Ma'lum muammolar

- Gemini bepul tarifida ayrim so'rovlar javobsiz qoladi. Bir marta qayta urinish yordam beradi, lekin ikkalasi ham osilsa, egasi 30 soniyadan keyin 503 oladi.
- Aynan bir xil gap ketma-ket yozilsa, model ba'zan tool chaqirmay "tugmani bosing" deydi. Tarixdagi izoh karta keyin tasdiqlanganini bilmaydi, shuning uchun haqiqiy ikkinchi sotuv ham shunday javob olishi mumkin. 4-bosqich boshida izohga taklifning hozirgi holati qo'shiladi.
- Egasi sonini tuzatsa ("1 ta" o'rniga "2 ta"), eski karta ham ochiq qoladi va ikkalasini tasdiqlash mumkin. 4-bosqichda hal qilinadi.
- Model "чёрных джинсов" ni "джинса" deb yuborib, mahsulotni topmadi. Bunday xatolar 5-bosqichda o'lchanadi.
- `psql` PATH'da yo'q: `C:\Program Files\PostgreSQL\18\bin\psql.exe`.
- `alembic check` `CHECK` cheklovidagi farqni sezmaydi: ular o'zgarsa, migratsiyani qo'lda yozish kerak.
- Qidiruv so'zning lug'atdagi shakliga tayanadi: "белых футболок" yoki imlo xatosi topilmaydi. 3-bosqichda model so'zni asosiy shaklga keltirishi kerak, natija 5-bosqichda o'lchanadi.
- Karta va hisobot matni faqat o'zbekcha: ruscha yozgan egasiga ham o'zbekcha chiqadi.
- Kod mahsulot nomini tekshirmaydi: egasi "shim" desa va model "jinsi shim" deb yuborsa, taxmin o'tib ketishi mumkin. Soni aytilmagani ham faqat prompt bilan ushlanadi. 5-bosqichda o'lchanadi.
- `text` ni model yozadi: "yozildi" deb yuborishi nazariy jihatdan mumkin, haqiqiy holat kartada.
- Testlar bitta bazani tozalab ishlatadi: ikkita `pytest` ni bir paytda ishga tushirmang.

## Keyingi qadam

4-bosqich: aiogram bot. Xabar `POST /messages` ga ketadi, `actions` tugmali karta bo'lib chiqadi, tugmalar `/confirm` va `/reject` ni chaqiradi.

Oldindan kerak: `.env` ga `BOT_TOKEN`. Bot API'ni kutish vaqti 3 daqiqa bo'lsin (qayta urinishlar bilan eng yomon holat 2 daqiqadan sal oshadi).

## Keyinroq

Ovozli xabar, to'lov, web-panel, MCP, bir nechta agent, bir nechta do'kon, bulutga joylash.
