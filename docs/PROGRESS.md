# Loyiha holati

Joriy bosqich shu faylda ko'rsatiladi. 0-5-bosqichlar bajarilgan.

## Bosqichlar

| # | Bosqich | Holat |
|---|---|---|
| 0 | Reja, repo, skelet | tayyor |
| 1 | Baza, migratsiya, namuna mahsulotlar, servislar | tayyor |
| 2 | FastAPI va tasdiqlash (LLM'siz) | tayyor |
| 3 | LLM va tool calling | tayyor |
| 4 | Telegram bot | tayyor |
| 5 | Baholash | tayyor |
| 6 | Docker, CI, README, video | kod tayyor, video yozilmagan |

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

## 4-bosqich qarorlari (2026-12-30)

| Qaror | Nega |
|---|---|
| Soni tuzatilsa, eski karta o'zi bekor qilinmaydi, yangi kartada ogohlantirish chiqadi | "2 ta" tuzatishmi yoki ikkinchi sotuvmi, kod bilmaydi. O'zi bekor qilsa, haqiqiy sotuv yo'qolishi mumkin |
| Tarix izohida taklif `#id` bilan saqlanadi, holati tarix o'qilganda bazadan olinadi | Tasdiqlangan karta "hali ochiq" ko'rinsa, model keyingi sotuvda tool chaqirmasdi |
| Bot faqat shaxsiy chatda ishlaydi, begonaga javob bermaydi (ID logga yoziladi) | Guruhda narx va savdoni boshqalar ham ko'rardi |
| Bitta egasining xabarlari navbat bilan ishlanadi, tugmalar navbatni kutmaydi | aiogram xabarlarni parallel ishlaydi: "M" oldingi gapdan oldin tarixga tushib qolardi |
| Tugmaga API javob bermasa, "natija noma'lum" deyiladi va tugmalar qoladi | Amal yozilib, faqat javob yo'qolgan bo'lishi mumkin. Qayta bosish zararsiz |
| Natija kartaning o'rniga, bo'lmasa yangi xabarga, u ham bo'lmasa ogohlantirish oynasiga chiqadi | Telegram xatosi yozilgan amalni yashirmasin |
| Matn formatlanmaydi (`parse_mode` yo'q) | Model yozgan `<` yoki `*` belgisi xabarni buzmasin |
| Bot sozlamalari alohida (`bot/config.py`), API kutish vaqti 180 soniya, tugmada 15 soniya | Botga baza paroli va Gemini kaliti kerak emas |
| Bittadan ko'p variant topilsa, qoldiq va narx ro'yxatini kod chiqaradi | Telefonda model ikki marta "ro'yxat quyida" dedi (butun ombor va ko'ylaklar), ro'yxat esa chiqmagan edi |
| Yangi `show_cards` tool'i (faqat o'qiydi): so'nggi 1 kundagi 5 tagacha karta haqiqiy holati bilan qayta chiqadi | Haqiqiy modelda yozilgan sotuv haqida "yozilmadi, yangi karta yarataman" degan javob chiqdi. Bunga ishongan egasi sotuvni ikki marta yozardi. SPEC'dagi 5 ta tool'ga qo'shimcha |
| Karta chiqqan javobning matni keyingi so'rovda modelga berilmaydi (savoldan tashqari) | Model "kartaga qarang" degan o'z javobiga taqlid qilib, tool chaqirmasdi |
| Test: soxta Telegram (`aiogram.test`) → haqiqiy bot → haqiqiy API → test bazasi | Butun yo'l tekshiriladi. `aiogram.test` hali barqaror emas, shuning uchun versiya `<3.35` |

## 5-bosqich qarorlari (2026-12-30)

| Qaror | Nega |
|---|---|
| Baholash botning o'z yo'lidan yuradi: `handle_message`, test bazasi, haqiqiy model | Alohida sikl yozilsa, boshqa narsa o'lchangan bo'lardi |
| Tool va argument model chaqiruvidan, karta bazadan olinadi | Himoya kodi modelning taxminini to'xtatsa, bu taxmin baribir ko'rinsin |
| Argument matni emas, u topgan mahsulotlar solishtiriladi | "рубашка" ham, "ko'ylak" ham to'g'ri |
| Model javob bermasa, savol "o'lchanmadi" bo'ladi | Timeout modelning noto'g'ri tanlovi emas, lekin yashirilmaydi ham |
| Kesh SDK mijozi o'rnida, kaliti butun so'rov; repoga kirmaydi | Prompt yoki tool o'zgarsa, eski javob ishlatilmaydi |
| Baholashda sana doim 2026-12-30 (`today` parametri) | Prompt'da sana bor: kesh va "kecha" ning javobi har kuni eskirardi |
| O'zbekcha va ruscha to'plam bir xil tuzilgan, 16 ta savol yopiq | Tillar solishtiriladi; prompt yopiq savollarga moslanmagan |
| Mahsulot topilmasa, kod o'xshash nomlarni modelga aytadi, o'zi tanlamaydi | Imlo xatosida yordam beradi, tanlov baribir karta orqali egasida qoladi |

## 6-bosqich qarorlari (2026-12-30)

| Qaror | Nega |
|---|---|
| Bitta image, uch vazifa: migratsiya, API, bot; doim shu koddan yig'iladi (`pull_policy: build`) | Kod va kutubxonalar bir xil. Aks holda Docker shu nomni Docker Hub'dan qidirib, xato chiqarardi |
| Migratsiya va namuna mahsulotlar alohida, bir marta ishlaydigan servisda; API uning muvaffaqiyatini kutadi | Migratsiya yiqilsa, API eski sxemada ishga tushmaydi |
| Har servisga faqat o'z sozlamalari beriladi, `env_file` ishlatilmaydi | Botga baza paroli va Gemini kaliti kerak emas (4-bosqich qarori) |
| Baza va API porti tashqariga ochilmaydi | API bilan faqat bot gaplashadi; 5432 mahalliy PostgreSQL'da band |
| `.dockerignore` hammasini chetlab, faqat keraklisini kiritadi | `.env` image ichiga tushib qolmasin |
| `GET /health` kalitsiz ochiq, faqat bazani tekshiradi | Docker API tayyorligini bilsin. Ma'lumot bermaydi, Gemini'ni chaqirmaydi |
| Docker bazasi alohida, `POSTGRES_PASSWORD` majburiy | Mahalliy bazaga tegmaydi; parol repoda turmaydi |
| Docker'da parol URL ichida emas, `PGPASSWORD` da | Birinchi haqiqiy sinovda paroldagi `%XX` URL'da boshqa belgiga aylanib, migratsiya bazaga kira olmadi |
| CI ikki ish: testlar (PostgreSQL 18) va toza nusxada `docker compose up --wait api` | Bot kirmaydi: unga haqiqiy token kerak. Sirlar CI'ga berilmaydi |

## API

`/health` dan tashqari har so'rovda `X-API-Secret` va `X-Telegram-Id` sarlavhalari kerak (401 va 403).

- `GET /health`: kalitsiz, baza ishlasa 200, bo'lmasa 503.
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

2026-12-30: `pytest` 237 ta test o'tdi (PostgreSQL 18; Windows'da va Linux konteynerida), `ruff check` va `ruff format --check` toza.

`FOR UPDATE` olib tashlansa, parallel sotuv testi yiqiladi. `populate_existing` olib tashlansa, eski qoldiq testi yiqiladi. Taklif qulfida ham ikkalasi shunday tekshirildi: parallel tasdiq testlari yiqiladi.

### Docker (2026-12-30, toza nusxa, soxta kalitlar)

- Image yo'q holatda, fayllar CRLF bo'lganda ham bitta `docker compose up --wait api` yetdi: baza, migratsiya, 24 ta mahsulot va API ko'tarildi. Image 363 MB.
- Taklif qoldiqqa tegmadi, ikki marta tasdiq bitta sotuv yozdi, noto'g'ri kalitga 401, begonaga 403.
- `down` va qayta `up` dan keyin sotuv va qoldiq saqlandi, mahsulotlar takrorlanmadi.
- Haqiqiy token bilan butun tizim Docker'da ishga tushdi, egasi telefonda sinab, ishlaganini tasdiqladi.
- Haqiqiy model bilan konteyner ichidan bitta xabar yuborildi: "1 ta sharf sotildi" to'g'ri karta chiqardi. 2 ta model chaqiruvi; birinchisi 19 soniya oldi, ya'ni 15 soniyalik timeout'dan keyin qayta uringan bo'lishi mumkin (jami ko'pi bilan 3 ta so'rov).

### Haqiqiy model (`gemini-3.1-flash-lite`, test bazasida, butun API orqali)

2026-12-30: sotuv, qoldiq, noaniq mahsulot va "M" javobi, hisobot, ruscha kirim bilan narx: hammasi to'g'ri tool va argument bilan o'tdi, odatda 2-3 soniyada. Kirillcha sotuv, takroriy so'rov va aniqlashtirilgan narx o'zgarishi ham o'tdi.

4-bosqichda qayta tekshirildi: bir xil gap uch marta yozilib, har safar tasdiqlansa, uchalasida ham yangi karta chiqdi. "yo'q, 2 ta" yangi kartani ogohlantirish bilan chiqardi.

Botdagi navbat, ruxsat filtrlari va takroriy bosish himoyasi olib tashlansa, testlar yiqiladi.

Telefonda sinaldi (haqiqiy bot, asosiy baza): sotuv va tasdiq, rad etish, o'lchamni aniqlashtirish, sonini tuzatish, ruscha qoldiq savoli va hisobot ishladi. "Qoldiq", "ko'ylaklarda nechta qoldi" (ro'yxatsiz) va "eskisi rad etildimi" to'liq javob olmadi. Hammasi tuzatildi, haqiqiy modelda test bazasida o'tdi, keyin telefonda ham qayta sinaldi.

Sinovda topilib tuzatildi: takroriy karta, tool'siz "tugmani bosing" javobi, tarix izohining egasiga ko'rinishi, ruschaga o'zbekcha javob, uzilishda qayta urinilmasligi.

### Baholash (2026-12-30, `gemini-3.1-flash-lite`, har savol bir marta)

| To'plam | O'zbekcha | Ruscha | Jami |
|---|---|---|---|
| Ochiq, boshlang'ich | 16/17 | 16/17 | 32/34 (94%) |
| Ochiq, tuzatishdan keyin | 17/17 | 17/17 | 34/34 (100%) |
| Yopiq, bir marta | 8/8 | 8/8 | 16/16 (100%) |

Yopiq to'plamda tool 12/12, argumentlar 10/10, kerakli savol 4/4, noto'g'ri karta 0/16. To'liq natija va javoblar: `evals/results/`.

Bu sonlar nimani o'lchamaydi:
- "To'g'ri" degani tool, argument, savol va karta to'g'ri degani. Javob matnining sifati va tili baholanmagan: ruscha javob berilgan "камар сотилди" ham, tugayotgan mahsulotlarni noaniq aytgan "nimalar tugayapti?" ham ✅ olgan.
- Yopiq to'plam 14 toifadan 8 tasini qamraydi. Narx, ikki mahsulot, qoldiq yetmasligi, savolga javob, yo'q mahsulot va karta holati faqat ochiq savollarda bor. Demak, "оформляю" qoidasi o'zi yozilgan savolda tekshirilgan, xolos.

Boshlang'ich xatolar:
- "2 ta qora kepke sotldi": model nomni tuzatmadi, mahsulot topilmadi. Tuzatish: o'xshash nomlar. Qayta o'lchashda model nomni o'zi tuzatdi, ya'ni bu yordam haqiqiy modelda hali ishga tushmagan, faqat testda tekshirilgan.
- "продали 5 зелёных курток XL": model tool chaqirmasdan "оформляю продажу" dedi. Tuzatish: prompt qoidasi.

Bu 100% ni ehtiyot bo'lib o'qish kerak: to'plam kichik (yopiqda bitta savol tilga 12,5 foiz) va savollar bir marta so'ralgan. Tuzatish sababmi yoki model shu safar boshqacha javob berdimi, bitta o'lchov ajrata olmaydi. Savollarni egasi emas, Claude yozgan.

## Ma'lum muammolar

- Kirillcha o'zbekchaga ruscha javob chiqishi mumkin: "камар сотилди" ga "Сколько ремней было продано?" dedi. Yopiq savol bo'lgani uchun tuzatilmadi. Baholovchi javob tilini tekshirmaydi, bu qo'lda o'qib topildi.
- Model tool chaqirmasdan "rasmiylashtiryapman" deyishi mumkin: buni faqat prompt ushlaydi, kod emas.
- Boshlang'ich o'lchovda 34 tadan 3 ta savol timeout tufayli javobsiz qoldi, ikkinchi o'lchovda ham qayta so'rash kerak bo'ldi. Qayta so'ralganda hammasi o'tdi. Ochiq natija fayllaridagi "yangi so'rovlar" soni shu oxirgi urinishniki, to'liq o'lchovniki emas (u 60-70 ta).

- Gemini bepul tarifida ayrim so'rovlar javobsiz qoladi. Bir marta qayta urinish yordam beradi, lekin ikkalasi ham osilsa, egasi 30 soniyadan keyin 503 oladi.
- Egasi sonini tuzatsa, ikkala karta ham ochiq qoladi. Yangisida ogohlantirish bor, lekin ikkalasini tasdiqlash mumkin.
- O'lchamli mahsulotda "yo'q, 2 ta" deb tuzatilsa, bot o'lchamni qayta so'rashi mumkin: karta chiqqach, oldingi gap yopilgan sanaladi. Haqiqiy modelda faqat bir variantli sharf bilan sinalgan.
- "Nimalar tugayapti?" savolida ro'yxat to'g'ri chiqadi, lekin model matnda qoldig'i 0 bo'lgan qizil futbolkani aytmadi.
- Bot o'chirilsa, shu paytda javobi kutilayotgan xabar yo'qoladi: uni qayta yozish kerak. Yaratilgan taklif bazada qoladi.
- Model avval "чёрных джинсов" ni "джинса" deb yuborgan edi. 5-bosqichda ikkala o'lchovda ham to'g'ri topdi.
- `psql` PATH'da yo'q: `C:\Program Files\PostgreSQL\18\bin\psql.exe`.
- `alembic check` `CHECK` cheklovidagi farqni sezmaydi: ular o'zgarsa, migratsiyani qo'lda yozish kerak.
- Qidiruv so'zning lug'atdagi shakliga tayanadi: "белых футболок" yoki imlo xatosi topilmaydi. So'zni model asosiy shaklga keltiradi, bo'lmasa kod o'xshash nomlarni aytadi.
- Karta va hisobot matni faqat o'zbekcha: ruscha yozgan egasiga ham o'zbekcha chiqadi.
- Kod mahsulot nomini tekshirmaydi: egasi "shim" desa va model "jinsi shim" deb yuborsa, taxmin o'tib ketishi mumkin. Soni aytilmagani ham faqat prompt bilan ushlanadi. Baholashda bunday taxmin chiqmadi: noaniq va sonsiz 10 ta savolning hammasida so'radi.
- `text` ni model yozadi: "yozildi" deb yuborishi nazariy jihatdan mumkin, haqiqiy holat kartada.
- Testlar bitta bazani tozalab ishlatadi: ikkita `pytest` ni bir paytda ishga tushirmang.

## Keyingi qadam

6-bosqichni yopish uchun:

1. PR'da CI yashil bo'lib, `main` ga merge qilinishi.
2. Videoni yozish: `docs/VIDEO.md`.

## Keyinroq

Ovozli xabar, to'lov, web-panel, MCP, bir nechta agent, bir nechta do'kon, bulutga joylash.
