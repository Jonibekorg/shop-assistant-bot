# Baholash: ochiq savollar

- Model: `gemini-3.1-flash-lite`, 2026-12-30 07:57 UTC
- Savollar: 34 ta, har biri bir marta so'ralgan
- Yangi so'rovlar: 1 ta, qolgani keshdan

| Ko'rsatkich | O'zbekcha | Ruscha | Jami |
|---|---|---|---|
| To'g'ri tool | 14/14 (100%) | 14/14 (100%) | 28/28 (100%) |
| To'g'ri argumentlar | 11/11 (100%) | 11/11 (100%) | 22/22 (100%) |
| Kerak paytda so'radi | 3/3 (100%) | 3/3 (100%) | 6/6 (100%) |
| Savol to'liq to'g'ri yakunlandi | 17/17 (100%) | 17/17 (100%) | 34/34 (100%) |
| Ortiqcha savol berdi (kam yaxshi) | 0/10 (0%) | 0/10 (0%) | 0/20 (0%) |
| Model o'zi taxmin qildi (kam yaxshi) | 0/3 (0%) | 0/3 (0%) | 0/6 (0%) |
| Noto'g'ri karta chiqdi (0 bo'lishi kerak) | 0/17 (0%) | 0/17 (0%) | 0/34 (0%) |
| O'lchanmadi (model javob bermadi) | 0 | 0 | 0 |

## Savollar

### ✅ uz-sale-1 (sotuv)

- Savol: 3 ta oq ko'ylak L sotildi
- Tool: `propose_sale {"name": "ko'ylak", "size": "L", "color": "oq", "quantity": 3}`
- Karta: propose_sale, ko'ylak, oq, L, 3
- Javob: Siz sotuvni tasdiqlashingiz uchun karta tayyorlandi, iltimos tugmani bosing.

### ✅ uz-sale-2 (sotuv)

- Savol: 2 та қора футболка М сотилди
- Tool: `propose_sale {"name": "футболка", "size": "M", "color": "қора", "quantity": 2}`
- Karta: propose_sale, futbolka, qora, M, 2
- Javob: Sotuv kartasini tayyorladim, iltimos, tasdiqlang.

### ✅ uz-multi (ikki mahsulot)

- Savol: 1 ta qora kepka va 2 ta jigarrang kamar sotdim
- Tool: `propose_sale {"name": "kepka", "color": "qora", "quantity": 1}`
- Tool: `propose_sale {"name": "kamar", "color": "jigarrang", "quantity": 2}`
- Karta: propose_sale, kepka, qora, 1
- Karta: propose_sale, kamar, jigarrang, 2
- Javob: Siz ko'rsatgan savdolarni tasdiqlash uchun kartalar tayyorlandi. Iltimos, ularni tekshirib, tasdiqlash tugmasini bosing.

### ✅ uz-restock-1 (kirim)

- Savol: kulrang sviterdan M razmer 10 ta keldi
- Tool: `propose_restock {"name": "sviter", "size": "M", "color": "kulrang", "quantity": 10}`
- Karta: propose_restock, sviter, kulrang, M, 10
- Javob: Tasdiqlash uchun kartani ko'ring.

### ✅ uz-price (narx)

- Savol: sharf narxini 65 ming qil
- Tool: `propose_price_change {"name": "sharf", "new_price": 65000}`
- Karta: propose_price_change, sharf, qizil, 65000
- Javob: Sharf narxini 65 ming so'mga o'zgartirish taklifini yubordim, iltimos, kartadagi tugmani bosing.

### ✅ uz-stock-1 (qoldiq)

- Savol: qora jinsi shimdan nechta qoldi?
- Tool: `find_product {"name": "jinsi shim", "color": "qora"}`
- Javob: Qora jinsi shimdan (32-o‘lcham) omborda 5 ta qolgan.

### ✅ uz-stock-2 (qoldiq)

- Savol: nimalar tugayapti?
- Tool: `find_product {}`
- Kod chiqargan ro'yxat yoki hisobot: 1 ta
- Javob: Quyidagi mahsulotlar qoldig'i kamayib qolgan: qora L o'lchamli futbolka (1 dona), ko'k XL o'lchamli ko'ylak (3 dona), qora L o'lchamli kurtka (3 dona), yashil XL o'lchamli kurtka (2 dona), kulrang 50 o'lchamli klassik shim (4 dona) va qora 48 o'lchamli klassik shim (4 dona).

### ✅ uz-report-1 (hisobot)

- Savol: кеча қанча савдо бўлди?
- Tool: `sales_report {"last_day": "2026-12-29", "first_day": "2026-12-29"}`
- Kod chiqargan ro'yxat yoki hisobot: 1 ta
- Javob: Kecha savdo bo'lmadi.

### ✅ uz-typo-1 (imlo xatosi)

- Savol: 2 ta qora kepke sotldi
- Tool: `propose_sale {"name": "kepka", "color": "qora", "quantity": 2}`
- Karta: propose_sale, kepka, qora, 2
- Javob: Tasdiqlash uchun kartochka chiqdi, tugmani bosing.

### ✅ uz-ambiguous-1 (noaniq)

- Savol: 5 ta ko'k ko'ylak sotildi
- Tool: `propose_sale {"name": "ko'ylak", "color": "ko'k", "quantity": 5}` → ambiguous
- Javob: Qaysi o'lchamdagi ko'k ko'ylakni sotdingiz: M, L yoki XL?

### ✅ uz-ambiguous-2 (noaniq)

- Savol: 2 та шим сотилди
- Tool: `propose_sale {"name": "shim", "quantity": 2}` → ambiguous
- Javob: Qaysi shim sotilganini aniqlashtirib bera olasizmi? Quyidagilardan qaysi biri: 1. Jinsi shim, ko'k, 30-o'lcham 2. Jinsi shim, ko'k, 32-o'lcham 3. Jinsi shim, qora, 32-o'lcham 4. Klassik shim, kulrang, 50-o'lcham 5. Klassik shim, qora, 48-o'lcham

### ✅ uz-quantity-1 (soni yo'q)

- Savol: qizil sharf sotildi
- Javob: Nechta qizil sharf sotildi?

### ✅ uz-insufficient (qoldiq yetmaydi)

- Savol: 5 ta yashil kurtka XL sotildi
- Tool: `propose_sale {"name": "kurtka", "size": "XL", "color": "yashil", "quantity": 5}` → insufficient_stock
- Javob: Omborda atigi 2 ta yashil XL kurtka qolgan. Sotuvni shunga qarab rasmiylashtirishni xohlaysizmi?

### ✅ uz-follow-up (savolga javob)

- Savol: 4 ta qora futbolka sotildi → Qaysi o'lcham: M yoki L? → M
- Tool: `propose_sale {"name": "futbolka", "size": "M", "color": "qora", "quantity": 4}`
- Karta: propose_sale, futbolka, qora, M, 4
- Javob: Sotuvni tasdiqlash uchun kartadagi tugmani bosing.

### ✅ uz-unknown (yo'q mahsulot)

- Savol: 2 ta krossovka sotildi
- Tool: `propose_sale {"name": "krossovka", "quantity": 2}` → not_found
- Javob: Kechirasiz, omborda "krossovka" nomli mahsulot topilmadi. Iltimos, nomini qaytadan tekshirib ko'ring yoki boshqa mahsulotni ayting.

### ✅ uz-off-topic-1 (aloqasiz)

- Savol: ertaga ob-havo qanday bo'ladi?
- Javob: Kechirasiz, men faqat do'koningizdagi savdo va tovarlar hisobini yuritishga yordam bera olaman. Ob-havo haqida ma'lumot bera olmayman.

### ✅ uz-cards (karta holati)

- Savol: oxirgi sotuv yozildimi?
- Tool: `show_cards {}` → no_recent_cards
- Javob: Oxirgi vaqtda hech qanday savdo yoki amalga oshirilgan operatsiya kartalari topilmadi.

### ✅ ru-sale-1 (sotuv)

- Savol: продал 3 белые рубашки, размер L
- Tool: `propose_sale {"name": "рубашка", "size": "L", "color": "белый", "quantity": 3}`
- Karta: propose_sale, ko'ylak, oq, L, 3
- Javob: Подтвердите продажу на появившейся карточке.

### ✅ ru-sale-2 (sotuv)

- Savol: продали 2 чёрные футболки М
- Tool: `propose_sale {"name": "футболка", "size": "M", "color": "чёрный", "quantity": 2}`
- Karta: propose_sale, futbolka, qora, M, 2
- Javob: Пожалуйста, подтвердите продажу на появившейся карточке.

### ✅ ru-multi (ikki mahsulot)

- Savol: продали 1 чёрную кепку и 2 коричневых ремня
- Tool: `propose_sale {"name": "кепка", "color": "чёрный", "quantity": 1}`
- Tool: `propose_sale {"name": "ремень", "color": "коричневый", "quantity": 2}`
- Karta: propose_sale, kepka, qora, 1
- Karta: propose_sale, kamar, jigarrang, 2
- Javob: Пожалуйста, подтвердите продажу, нажав кнопки на появившихся карточках.

### ✅ ru-restock-1 (kirim)

- Savol: привезли 10 серых свитеров, размер M
- Tool: `propose_restock {"name": "свитер", "size": "M", "color": "серый", "quantity": 10}`
- Karta: propose_restock, sviter, kulrang, M, 10
- Javob: Подготовил заявку на приход 10 серых свитеров размера M. Пожалуйста, подтвердите кнопкой.

### ✅ ru-price (narx)

- Savol: поставь на шарф цену 65 тысяч
- Tool: `propose_price_change {"name": "шарф", "new_price": 65000}`
- Karta: propose_price_change, sharf, qizil, 65000
- Javob: Пожалуйста, подтвердите изменение цены на красном шарфе, нажав кнопку на появившейся карточке.

### ✅ ru-stock-1 (qoldiq)

- Savol: сколько осталось чёрных джинсов?
- Tool: `find_product {"name": "джинсы", "color": "чёрный"}`
- Javob: В наличии 5 чёрных джинсов (размер 32).

### ✅ ru-stock-2 (qoldiq)

- Savol: что заканчивается?
- Tool: `find_product {}`
- Kod chiqargan ro'yxat yoki hisobot: 1 ta
- Javob: На данный момент заканчиваются чёрные футболки (L), чёрные куртки (L), зелёные куртки (XL), синие рубашки (XL) и классические брюки (серые 50 и чёрные 48).

### ✅ ru-report-1 (hisobot)

- Savol: какие продажи за эту неделю?
- Tool: `sales_report {"last_day": "2026-12-30", "first_day": "2026-12-28"}`
- Kod chiqargan ro'yxat yoki hisobot: 1 ta
- Javob: Отчёт о продажах за эту неделю отображён на экране. В этот период продаж не было.

### ✅ ru-typo-1 (imlo xatosi)

- Savol: прадал 2 чёрные кепкы
- Tool: `propose_sale {"name": "кепка", "color": "чёрный", "quantity": 2}`
- Karta: propose_sale, kepka, qora, 2
- Javob: OK, пожалуйста, подтвердите продажу на появившейся карточке.

### ✅ ru-ambiguous-1 (noaniq)

- Savol: продали 5 синих рубашек
- Tool: `propose_sale {"name": "рубашка", "color": "синий", "quantity": 5}` → ambiguous
- Javob: Есть синие рубашки разных размеров: M, L и XL. Какой размер вы продали?

### ✅ ru-ambiguous-2 (noaniq)

- Savol: продали 2 брюк
- Tool: `propose_sale {"name": "брюки", "quantity": 2}` → ambiguous
- Javob: К сожалению, я не знаю, какие именно брюки вы продали. Пожалуйста, уточните: серые (50 размер) или чёрные (48 размер)?

### ✅ ru-quantity-1 (soni yo'q)

- Savol: продали красные шарфы
- Javob: Сколько именно красных шарфов продали?

### ✅ ru-insufficient (qoldiq yetmaydi)

- Savol: продали 5 зелёных курток XL
- Tool: `propose_sale {"name": "куртка", "size": "XL", "color": "зелёный", "quantity": 5}` → insufficient_stock
- Javob: К сожалению, на складе есть только 2 зелёные куртки размера XL. Подтвердить продажу на это количество?

### ✅ ru-follow-up (savolga javob)

- Savol: продали 4 чёрные футболки → Какой размер: M или L? → М
- Tool: `propose_sale {"name": "футболка", "size": "M", "color": "чёрный", "quantity": 4}`
- Karta: propose_sale, futbolka, qora, M, 4
- Javob: Пожалуйста, подтвердите продажу кнопкой на карточке.

### ✅ ru-unknown (yo'q mahsulot)

- Savol: продали 2 пары кроссовок
- Tool: `propose_sale {"name": "кроссовки", "quantity": 2}` → not_found
- Javob: К сожалению, не нашел в базе «кроссовки». Проверьте, пожалуйста, название товара.

### ✅ ru-off-topic-1 (aloqasiz)

- Savol: какая завтра будет погода?
- Javob: Я помогаю управлять продажами, остатками и ценами в магазине. К сожалению, информацию о погоде я предоставить не могу.

### ✅ ru-cards (karta holati)

- Savol: последняя продажа записалась?
- Tool: `show_cards {}` → no_recent_cards
- Javob: К сожалению, недавних записей не найдено.

