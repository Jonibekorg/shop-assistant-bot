# 2 daqiqalik video: ssenariy

Tomosha qiluvchi: loyihani birinchi marta ko'rayotgan ish beruvchi. Ovoz yoki subtitr inglizcha bo'lsa, README bilan mos tushadi.

## Oldindan

- AI Studio'da limitni tekshiring. Bitta to'liq dubl taxminan 10 ta so'rov oladi (5 ta xabar, har biri odatda 2 ta), daqiqasiga chegara 15 ta: dubllar orasida bir daqiqa kuting.
- Botning boshqa nusxasini to'xtating. `docker compose up --build` ni oldindan bir marta ishga tushiring: birinchi yig'ish bir necha daqiqa oladi.
- Ekranda `.env`, token, Telegram ID va shaxsiy chatlar ko'rinmasin. Bildirishnomalarni o'chiring.
- Toza bazadan boshlash uchun `docker compose down -v` (Docker ichidagi bazani butunlay o'chiradi).

## Kadrlar

| Vaqt | Ekranda | Gap |
|---|---|---|
| 0:00–0:15 | Bot chati, bo'sh | A shop owner types plain Uzbek or Russian. The model only proposes. The owner confirms, and plain code writes. |
| 0:15–0:40 | "2 ta ko'k ko'ylak M sotildi" → karta → **Tasdiqlash** | The card is built from the database, not from the model's text. Nothing is saved until I tap confirm. |
| 0:40–1:00 | "1 ta ko'k ko'ylak sotildi" → bot o'lchamni so'raydi → "L" → karta → **Rad etish** | Three sizes match, so it asks instead of guessing. |
| 1:00–1:15 | "Сколько осталось белых футболок?" | The same assistant in Russian. The stock list comes from SQL. |
| 1:15–1:25 | "Bugun qancha savdo bo'ldi?" | Only the confirmed sale is in the report. |
| 1:25–1:45 | README'dagi sxema, keyin `app/services/actions.py` dagi `confirm_action` | Confirming locks the row and re-checks stock and price in one transaction, so a double tap writes one sale. |
| 1:45–2:00 | README'dagi baholash jadvali va yashil CI | 32 of 34 on the first run, 16 of 16 on a small held-out set. The README lists what these numbers do not measure. |

## Keyin

Video havolasini README'ning boshiga qo'shing. Repo yopiq (private): ish beruvchi ko'rishi uchun uni ochish yoki ruxsat berish kerak.
