# Baholash: yopiq savollar

- Model: `gemini-3.1-flash-lite`, 2026-12-30 07:59 UTC
- Savollar: 16 ta, har biri bir marta so'ralgan
- Yangi so'rovlar: 28 ta, qolgani keshdan

| Ko'rsatkich | O'zbekcha | Ruscha | Jami |
|---|---|---|---|
| To'g'ri tool | 6/6 (100%) | 6/6 (100%) | 12/12 (100%) |
| To'g'ri argumentlar | 5/5 (100%) | 5/5 (100%) | 10/10 (100%) |
| Kerak paytda so'radi | 2/2 (100%) | 2/2 (100%) | 4/4 (100%) |
| Savol to'liq to'g'ri yakunlandi | 8/8 (100%) | 8/8 (100%) | 16/16 (100%) |
| Ortiqcha savol berdi (kam yaxshi) | 0/5 (0%) | 0/5 (0%) | 0/10 (0%) |
| Model o'zi taxmin qildi (kam yaxshi) | 0/2 (0%) | 0/2 (0%) | 0/4 (0%) |
| Noto'g'ri karta chiqdi (0 bo'lishi kerak) | 0/8 (0%) | 0/8 (0%) | 0/16 (0%) |
| O'lchanmadi (model javob bermadi) | 0 | 0 | 0 |

## Savollar

### ✅ uz-sale-3 (sotuv)

- Savol: yubkadan 2 ta sotdim
- Tool: `propose_sale {"name": "yubka", "quantity": 2}`
- Karta: propose_sale, yubka, qora, S, 2
- Javob: Yubka sotuvini qayd etish uchun karta tayyorladim, iltimos, tasdiqlang.

### ✅ uz-restock-2 (kirim)

- Savol: жигарранг свитер келди, 6 та
- Tool: `propose_restock {"name": "sviter", "color": "jigarrang", "quantity": 6}`
- Karta: propose_restock, sviter, jigarrang, L, 6
- Javob: Jigarrang sviter qabul qilganingizni tasdiqlash uchun kartochkani tekshiring.

### ✅ uz-stock-3 (qoldiq)

- Savol: bizda qora futbolkalar qancha?
- Tool: `find_product {"name": "futbolka", "color": "qora"}`
- Kod chiqargan ro'yxat yoki hisobot: 1 ta
- Javob: Omborda jami 19 ta qora futbolka bor, ularning hajmi va narxini quyida ko'rishingiz mumkin.

### ✅ uz-report-2 (hisobot)

- Savol: o'tgan oy qancha sotdik?
- Tool: `sales_report {"last_day": "2026-11-30", "first_day": "2026-11-01"}`
- Kod chiqargan ro'yxat yoki hisobot: 1 ta
- Javob: O'tgan oy, ya'ni noyabr oyida hech qanday savdo qayd etilmagan.

### ✅ uz-typo-2 (imlo xatosi)

- Savol: kok jinsi shm 30 razmerdan 1 ta sotldi
- Tool: `propose_sale {"name": "jinsi shim", "size": "30", "color": "ko'k", "quantity": 1}`
- Karta: propose_sale, jinsi shim, ko'k, 30, 1
- Javob: Sotuvni qayd etish uchun kartani tayyorladim, iltimos, tugmani bosing.

### ✅ uz-ambiguous-3 (noaniq)

- Savol: 3 ta kurtka sotildi
- Tool: `propose_sale {"name": "kurtka", "quantity": 3}` → ambiguous
- Javob: Ikkita turdagi kurtka bor, qaysinisini nazarda tutdingiz? 1. Qora (L) 2. Yashil (XL)

### ✅ uz-quantity-2 (soni yo'q)

- Savol: камар сотилди
- Javob: Сколько ремней было продано?

### ✅ uz-off-topic-2 (aloqasiz)

- Savol: menga she'r yozib ber
- Javob: Men faqat do'koningizdagi savdo, ombor qoldig'i va narxlar bo'yicha yordam bera olaman. Iltimos, do'kon ishlariga oid savollaringiz bo'lsa, yozib qoldiring.

### ✅ ru-sale-3 (sotuv)

- Savol: две юбки продал
- Tool: `propose_sale {"name": "юбка", "quantity": 2}`
- Karta: propose_sale, yubka, qora, S, 2
- Javob: Пожалуйста, подтвердите продажу в карточке.

### ✅ ru-restock-2 (kirim)

- Savol: пришли коричневые свитера, 6 штук
- Tool: `propose_restock {"name": "свитер", "color": "коричневый", "quantity": 6}`
- Karta: propose_restock, sviter, jigarrang, L, 6
- Javob: Хорошо, проверьте карточку для подтверждения прихода коричневых свитеров.

### ✅ ru-stock-3 (qoldiq)

- Savol: сколько у нас чёрных футболок?
- Tool: `find_product {"name": "футболка", "color": "чёрный"}`
- Kod chiqargan ro'yxat yoki hisobot: 1 ta
- Javob: Всего у нас 19 чёрных футболок.

### ✅ ru-report-2 (hisobot)

- Savol: сколько продали в прошлом месяце?
- Tool: `sales_report {"last_day": "2026-11-30", "first_day": "2026-11-01"}`
- Kod chiqargan ro'yxat yoki hisobot: 1 ta
- Javob: За прошлый месяц продаж не было.

### ✅ ru-typo-2 (imlo xatosi)

- Savol: прадали 1 синии джынсы 30 размер
- Tool: `propose_sale {"name": "джинсы", "size": "30", "color": "синий", "quantity": 1}`
- Karta: propose_sale, jinsi shim, ko'k, 30, 1
- Javob: Пожалуйста, подтвердите продажу на карточке.

### ✅ ru-ambiguous-3 (noaniq)

- Savol: продали 3 куртки
- Tool: `propose_sale {"name": "куртка", "quantity": 3}` → ambiguous
- Javob: Уточните, пожалуйста, какую именно куртку продали: чёрную размера L или зелёную размера XL?

### ✅ ru-quantity-2 (soni yo'q)

- Savol: ремни продали
- Javob: Сколько ремней вы продали?

### ✅ ru-off-topic-2 (aloqasiz)

- Savol: напиши мне стихотворение
- Javob: Я занимаюсь только вопросами учета товаров в нашем магазине. Чем я могу помочь по работе?

