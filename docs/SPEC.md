# Loyiha: kichik do'kon uchun Telegram yordamchi

Menga o'zbekcha javob ber. Bu faylda loyihaning to'liq topshirig'i bor. Hammasini birdan qurma: pastdagi bosqichlar bo'yicha yur, bu chatda faqat **0-bosqichni** bajar.

## 1. Maqsad

Bu loyiha API, SQL, tool calling, baholash va Docker'ni bitta ishlaydigan biznes tizimida birlashtiradi.

Do'kon egasi botga o'zbekcha yoki ruscha oddiy gap yozadi:

- "5 ta ko'k ko'ylak sotildi" → bot sotuvni **taklif qiladi**, egasi tugma bilan tasdiqlaydi, shundan keyingina bazaga yoziladi.
- "Сколько осталось белых футболок?" → bot qoldiqni bazadan o'qib javob beradi.
- "Bugun qancha savdo bo'ldi?" → bot hisobot beradi.

**Asosiy g'oya:** model bazaga hech qachon o'zi yozmaydi. U faqat amal taklif qiladi. Tekshirish, tasdiq va yozish oddiy kodda bo'ladi.

## 2. Ish muhiti

- Windows, PowerShell, 7.6 GB RAM, GPU yo'q. Python 3.12 va 3.10, Git, GitHub CLI va Docker o'rnatilgan. PostgreSQL 18 Windows xizmati sifatida ishlayapti, lekin `psql` PATH'da yo'q.
- Xotira kam: kundalik ishda mahalliy PostgreSQL'dan foydalan, Docker'ni faqat 6-bosqichda ishga tushir.

## 3. Texnologiyalar

| Qism | Tanlov |
|---|---|
| Bot | aiogram 3, polling |
| Backend | FastAPI, Pydantic |
| Baza | PostgreSQL, SQLAlchemy 2, Alembic |
| LLM | Gemini API'ning bepul modeli, tool calling bilan |
| Test | pytest, LLM o'rnida soxta (fake) model |
| Yetkazish | Docker Compose, GitHub Actions |

- Model nomi va API usulini xotiradan yozma, rasmiy hujjatdan tekshir. Oldingi tadqiqotda o'zbekcha uchun `Gemini 4 Hydrogen` tavsiya qilingan edi: UzLiB til testida 0.823, Groq'dagi gpt-oss-120b esa 0.549. Bu til testi, tool tanlash aniqligi emas.
- Bepul limitni AI Studio panelidan o'zim qarab aytaman, mendan so'ra.
- LLM kodini alohida modulda saqla, modelni almashtirish oson bo'lsin.
- LangChain ishlatma: tool calling siklini o'zimiz yozamiz, shunda uni tushuntirib bera olaman.

## 4. Arxitektura

```text
Telegram → bot (aiogram) → FastAPI → agent (LLM + tool'lar) → servislar → PostgreSQL
                               ↑
                tasdiq tugmasi: LLM ishtirokisiz
```

- **Bot** yupqa bo'lsin: xabarni API'ga yuboradi, javob va tugmalarni ko'rsatadi.
- **Servislar** biznes qoidalarini saqlaydi va LLM haqida hech narsa bilmaydi.

### Tool'lar

| Tool | Turi | Vazifasi |
|---|---|---|
| `find_product` | o'qish | mahsulot, narx va qoldiqni topish |
| `sales_report` | o'qish | davr bo'yicha savdo hisoboti |
| `propose_sale` | taklif | sotuvni taklif qilish |
| `propose_restock` | taklif | omborga kirimni taklif qilish |
| `propose_price_change` | taklif | narx o'zgarishini taklif qilish |

### Jadvallar

- `products`: nomi (uz, ru), o'lcham, rang, narx, qoldiq
- `sales`: mahsulot, soni, sotilgan paytdagi narx, vaqt
- `stock_movements`: qoldiqning har bir o'zgarishi va sababi
- `pending_actions`: taklif, holati (`pending`, `confirmed`, `rejected`, `expired`), muddati
- `request_log`: so'rov, tanlangan tool, argumentlar, davomiyligi, token soni, xato

## 5. Buzilmaydigan qoidalar

1. LLM'ga beriladigan tool'larning birortasi `products`, `sales` yoki `stock_movements` jadvaliga yozmaydi. Taklif faqat `pending_actions` ga tushadi.
2. Tasdiqni faqat ruxsat etilgan Telegram ID bera oladi. Boshqa foydalanuvchiga bot xizmat qilmaydi.
3. Tasdiq bitta tranzaksiyada bajariladi. Tugma ikki marta bosilsa ham amal bir marta yoziladi.
4. Qoldiq manfiy bo'lmaydi. Buni kod ham, bazadagi cheklov ham ta'minlaydi. Qoldiq tasdiq paytida qayta tekshiriladi.
5. Mahsulot noaniq bo'lsa (masalan, ikki xil ko'k ko'ylak), bot taxmin qilmaydi, qaysi birini nazarda tutganimni so'raydi.
6. Summa va hisobotlarni kod hisoblaydi, LLM emas. Pul so'mda, butun son sifatida saqlanadi. Vaqt zonasi `Asia/Tashkent`.
7. Kalitlar faqat `.env` da turadi, repoda `.env.example` bo'ladi. Kalitlarni chatda so'rama, faylga o'zim yozaman.
8. Faqat o'ylab topilgan ma'lumot ishlat: Gemini bepul tarifidagi so'rovlar Google mahsulotlarini yaxshilashga ishlatilishi mumkin.

## 6. Bosqichlar

Har bosqich alohida chatda bajariladi.

| # | Bosqich | Qachon tayyor |
|---|---|---|
| 0 | Reja, repo, `CLAUDE.md`, `docs/PROGRESS.md` | Rejani tasdiqladim, bo'sh loyiha testi o'tadi |
| 1 | Baza, migratsiya, 20-30 ta namuna mahsulot, servislar | Sotuv, kirim va qoldiq qoidalari testdan o'tadi |
| 2 | FastAPI va tasdiqlash mexanizmi (LLM'siz) | Ikki marta tasdiqlash, muddati o'tgan taklif va qoldiq yetmasligi testlangan |
| 3 | LLM va tool calling | Fake model bilan testlar o'tadi, haqiqiy model bilan 5 ta so'rov sinalgan |
| 4 | Telegram bot va tugmalar | Telefonimdan sotuvni taklif qilib, tasdiqlab ko'rdim |
| 5 | Baholash to'plami va xatolar tahlili | 40-50 ta so'rov natijasi o'lchangan |
| 6 | Docker Compose, CI, inglizcha README, 2 daqiqalik video | Toza nusxada `docker compose up` ishlaydi |

### 5-bosqich: baholash

- 40-50 ta so'rov, o'zbekcha va ruscha teng. Ichida imlo xatosi, lotin va kirill, noaniq mahsulot, yetarli bo'lmagan qoldiq va do'konga aloqasi yo'q so'rovlar bo'lsin.
- O'lchanadi: to'g'ri tool ulushi, to'g'ri argumentlar ulushi, kerak paytda aniqlashtiruvchi savol berishi. Natija har bir til bo'yicha alohida ko'rsatiladi.
- Savollarning bir qismini oxirigacha alohida saqla va prompt'ni ularga moslama.
- Javoblarni keshda saqla, API limiti behuda ketmasin.
- Raqamlarni o'lchamasdan yozma. Natija yomon chiqsa ham shundayligicha ko'rsat.

## 7. Hozircha qilmaymiz

Ovozli xabar, to'lov, web-panel, LangChain, MCP, bir nechta agent, bir nechta do'kon, bulutga joylash. Yangi g'oya chiqsa, `docs/PROGRESS.md` dagi "Keyinroq" ro'yxatiga yoz.

## 8. Qanday ishlaymiz

1. Har bosqich boshida nima qurishimizni va nega kerakligini qisqa tushuntir.
2. Kichik bo'laklarda yoz va har bo'lakdan keyin testlarni ishga tushir.
3. Bosqich oxirida muhim qarorlarni tushuntir va ular bo'yicha menga 3 ta savol ber. Javoblarimni tekshir.
4. `docs/PROGRESS.md` ni yangila: nima tayyor, qanday qarorlar qilindi va nega, test natijasi, ma'lum muammolar, keyingi qadam.
5. Commit'dan oldin mendan so'ra. Keyin yangi chat ochishimni eslat va unga yozadigan bitta gapni tayyorlab ber.

**Kontekstni tejash:** faqat kerakli fayllarni o'qi, uzun log va test natijalarining faqat muhim qismini chiqar. `CLAUDE.md` qisqa bo'lsin (60 qatorgacha): maqsad, 5-bo'limdagi qoidalar, buyruqlar, papkalar tuzilishi. Tafsilotlar `docs/` da tursin.

## 9. Hozir nima qilish kerak (0-bosqich)

1. Loyiha papkasi: `C:\Users\User\Documents\GitHub\shop-assistant-bot`. Bo'lmasa yarat, `git init` qil.
2. Bu faylni `docs/SPEC.md` sifatida nusxala.
3. Rejadagi xato yoki ortiqcha narsalarni ko'rsang, ayt. Rozi bo'lishga majbur emassan.
4. Papkalar tuzilishi va jadvallar sxemasini qisqa ko'rsat, **tasdig'imni kut**.
5. Tasdiqlaganimdan keyin `CLAUDE.md`, `docs/PROGRESS.md`, `.gitignore`, `.env.example`, `pyproject.toml` va bitta oddiy test yarat. 1-bosqichni boshlama.
6. Mendan nimalar kerakligini ro'yxat qil: BotFather'dan bot tokeni, Gemini kaliti, Telegram ID'im, PostgreSQL paroli. Qaysi biri qaysi bosqichda kerakligini ham yoz.
