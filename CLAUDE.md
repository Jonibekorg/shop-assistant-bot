# CLAUDE.md

Kichik do'kon uchun Telegram yordamchi. Egasi o'zbekcha yoki ruscha gap yozadi, LLM amal **taklif qiladi**, egasi tugma bilan tasdiqlaydi, bazaga oddiy kod yozadi.

Foydalanuvchiga o'zbekcha javob ber. Ish boshida `docs/PROGRESS.md` ni o'qi. To'liq topshiriq `docs/SPEC.md` da; farq bo'lsa, `PROGRESS.md` dagi qarorlar ustun.

## Buzilmaydigan qoidalar

1. LLM tool'lari `products`, `sales`, `stock_movements` ga yozmaydi. Taklif faqat `pending_actions` ga tushadi.
2. Faqat ruxsat etilgan Telegram ID'ga xizmat qilinadi. Buni API ham tekshiradi.
3. Tasdiq bitta tranzaksiyada bajariladi. Tugma ikki marta bosilsa ham amal bir marta yoziladi.
4. Qoldiq manfiy bo'lmaydi: kod va bazadagi cheklov ta'minlaydi. Tasdiq paytida qayta tekshiriladi.
5. Mahsulot noaniq bo'lsa, taxmin qilinmaydi, aniqlashtiruvchi savol beriladi.
6. Summa, hisobot va tasdiq kartasi matnini kod chiqaradi, LLM emas. Pul butun so'mda, vaqt zonasi `Asia/Tashkent`.
7. Kalitlar faqat `.env` da. Ularni chatda so'rama va `.env` ni o'qima.
8. Faqat o'ylab topilgan ma'lumot ishlatiladi.

## Buyruqlar (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m app.db.create
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.db.seed
.\.venv\Scripts\python.exe -m uvicorn app.api.main:create_app --factory
.\.venv\Scripts\python.exe -m bot
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m evals --save NOM
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format .
docker compose up --build
```

## Tuzilma

Hozir `app/agent/`, `app/api/`, `app/db/`, `app/llm/`, `app/services/`, `bot/`, `evals/`, `migrations/`, `tests/`, `docs/` va `.github/workflows/` (CI) bor.

- `app/api/`: FastAPI yo'llari
- `app/agent/`: tool'lar va tool calling sikli (LangChain'siz)
- `app/llm/`: Gemini va fake model
- `app/services/`: biznes qoidalari, LLM haqida bilmaydi
- `app/db/`: jadval modellari, ulanish, namuna mahsulotlar
- `bot/`: aiogram, faqat API bilan gaplashadi
- `migrations/`: Alembic
- `evals/`: haqiqiy modelni baholash (limit sarflaydi, test bazasini tozalaydi: `pytest` bilan birga yurgizma). `--holdout` savollariga prompt'ni moslama

## Ish tartibi

- Bitta chatda bitta bosqich. Kichik bo'laklarda yoz, har bo'lakdan keyin testlarni ishga tushir.
- Model nomi va API usulini rasmiy hujjatdan tekshir.
- Bosqich oxirida `docs/PROGRESS.md` ni yangila va qarorlar bo'yicha 3 ta savol ber.
- Commit'dan oldin so'ra. Bosqich o'z branch'ida commit qilinadi, keyin PR orqali `main` ga merge qilinadi; `main` ga to'g'ridan-to'g'ri yozilmaydi.
- Kundalik ishda mahalliy PostgreSQL, Docker faqat yetkazishni tekshirishda. Docker va mahalliy bot bir paytda ishlamasin. `docker compose config` ni `--quiet` siz yurgizma: kalitlarni chiqaradi.
