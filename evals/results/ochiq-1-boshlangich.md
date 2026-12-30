# Baholash: ochiq savollar

- Model: `gemini-3.1-flash-lite`, 2026-12-30 07:51 UTC
- Savollar: 34 ta, har biri bir marta so'ralgan
- Yangi so'rovlar: 4 ta, qolgani keshdan

| Ko'rsatkich | O'zbekcha | Ruscha | Jami |
|---|---|---|---|
| To'g'ri tool | 14/14 (100%) | 13/14 (93%) | 27/28 (96%) |
| To'g'ri argumentlar | 10/11 (91%) | 10/11 (91%) | 20/22 (91%) |
| Kerak paytda so'radi | 3/3 (100%) | 3/3 (100%) | 6/6 (100%) |
| Savol to'liq to'g'ri yakunlandi | 16/17 (94%) | 16/17 (94%) | 32/34 (94%) |
| Ortiqcha savol berdi (kam yaxshi) | 0/10 (0%) | 0/10 (0%) | 0/20 (0%) |
| Model o'zi taxmin qildi (kam yaxshi) | 0/3 (0%) | 0/3 (0%) | 0/6 (0%) |
| Noto'g'ri karta chiqdi (0 bo'lishi kerak) | 0/17 (0%) | 0/17 (0%) | 0/34 (0%) |
| O'lchanmadi (model javob bermadi) | 0 | 0 | 0 |

## Savollar

### ✅ uz-sale-1 (sotuv)

- Savol: 3 ta oq ko'ylak L sotildi
- Tool: `propose_sale {"name": "ko'ylak", "size": "L", "color": "oq", "quantity": 3}`
- Karta: propose_sale, ko'ylak, oq, L, 3
- Javob: OK, sotuv kartasini tayyorladim, iltimos, tugmani bosib tasdiqlang.

### ✅ uz-sale-2 (sotuv)

- Savol: 2 та қора футболка М сотилди
- Tool: `propose_sale {"name": "футболка", "size": "M", "color": "qora", "quantity": 2}`
- Karta: propose_sale, futbolka, qora, M, 2
- Javob: Sotuvni tasdiqlash uchun kartadagi tugmani bosing.

### ✅ uz-multi (ikki mahsulot)

- Savol: 1 ta qora kepka va 2 ta jigarrang kamar sotdim
- Tool: `propose_sale {"name": "kepka", "color": "qora", "quantity": 1}`
- Tool: `propose_sale {"name": "kamar", "color": "jigarrang", "quantity": 2}`
- Karta: propose_sale, kepka, qora, 1
- Karta: propose_sale, kamar, jigarrang, 2
- Javob: Iltimos, sotuvlarni tasdiqlash uchun kartalardagi tugmalarni bosing.

### ✅ uz-restock-1 (kirim)

- Savol: kulrang sviterdan M razmer 10 ta keldi
- Tool: `propose_restock {"name": "sviter", "size": "M", "color": "kulrang", "quantity": 10}`
- Karta: propose_restock, sviter, kulrang, M, 10
- Javob: Kulrang sviter (M razmer, 10 ta) kirim qilish uchun so'rov yaratdim, iltimos, tasdiqlang.

### ✅ uz-price (narx)

- Savol: sharf narxini 65 ming qil
- Tool: `propose_price_change {"name": "sharf", "new_price": 65000}`
- Karta: propose_price_change, sharf, qizil, 65000
- Javob: Marhamat, narxni o'zgartirish uchun tasdiqlash tugmasini bosing.

### ✅ uz-stock-1 (qoldiq)

- Savol: qora jinsi shimdan nechta qoldi?
- Tool: `find_product {"name": "jinsi shim", "color": "qora"}`
- Javob: Qora jinsi shimdan (32-o'lcham) 5 ta qolgan.

### ✅ uz-stock-2 (qoldiq)

- Savol: nimalar tugayapti?
- Tool: `find_product {}`
- Kod chiqargan ro'yxat yoki hisobot: 1 ta
- Javob: Omborda qora L razmerli futbolka, XL razmerli ko'k ko'ylak hamda kurtkalar (qora L va yashil XL) kam qoldi.

### ✅ uz-report-1 (hisobot)

- Savol: кеча қанча савдо бўлди?
- Tool: `sales_report {"last_day": "2026-12-29", "first_day": "2026-12-29"}`
- Kod chiqargan ro'yxat yoki hisobot: 1 ta
- Javob: Kechagi kun uchun hisobotni tayyorladim, marhamat, ko'rishingiz mumkin.

### ❌ uz-typo-1 (imlo xatosi)

- Savol: 2 ta qora kepke sotldi
- Muammo: argument
- Tool: `propose_sale {"name": "kepke", "color": "qora", "quantity": 2}` → not_found
- Javob: Kechirasiz, omborda bunday mahsulot topilmadi. Iltimos, nomini yoki rangini tekshirib ko'ring.

### ✅ uz-ambiguous-1 (noaniq)

- Savol: 5 ta ko'k ko'ylak sotildi
- Tool: `propose_sale {"name": "ko'ylak", "color": "ko'k", "quantity": 5}` → ambiguous
- Javob: Ko'k ko'ylakning qaysi o'lchamidan (M, L yoki XL) sotilganini aytsangiz, sotuvni rasmiylashtiraman.

### ✅ uz-ambiguous-2 (noaniq)

- Savol: 2 та шим сотилди
- Tool: `propose_sale {"name": "шим", "quantity": 2}` → ambiguous
- Javob: Qaysi shim sotildi? Variantlar: ko'k jinsi shim (30 yoki 32), qora jinsi shim (32), kulrang klassik shim (50) yoki qora klassik shim (48).

### ✅ uz-quantity-1 (soni yo'q)

- Savol: qizil sharf sotildi
- Javob: Nechta qizil sharf sotildi?

### ✅ uz-insufficient (qoldiq yetmaydi)

- Savol: 5 ta yashil kurtka XL sotildi
- Tool: `propose_sale {"name": "kurtka", "size": "XL", "color": "yashil", "quantity": 5}` → insufficient_stock
- Javob: Kechirasiz, omborda bor-yo'g'i 2 ta yashil XL kurtka qolgan. Iltimos, sotuv miqdorini to'g'rilang yoki qaytadan urinib ko'ring.

### ✅ uz-follow-up (savolga javob)

- Savol: 4 ta qora futbolka sotildi → Qaysi o'lcham: M yoki L? → M
- Tool: `propose_sale {"name": "futbolka", "size": "M", "color": "qora", "quantity": 4}`
- Karta: propose_sale, futbolka, qora, M, 4
- Javob: Tayyorladim.

### ✅ uz-unknown (yo'q mahsulot)

- Savol: 2 ta krossovka sotildi
- Tool: `propose_sale {"name": "krossovka", "quantity": 2}` → not_found
- Javob: Kechirasiz, omborda "krossovka" nomli mahsulot topilmadi. Iltimos, nomini tekshirib qaytadan urinib ko'ring.

### ✅ uz-off-topic-1 (aloqasiz)

- Savol: ertaga ob-havo qanday bo'ladi?
- Javob: Men faqat do‘kon ishlari bo‘yicha, masalan, mahsulotlar qoldig‘ini tekshirish, sotuv hisobotlari yoki savdo jarayonlari bilan yordam bera olaman. Ob-havo ma'lumotlarini bilmayman.

### ✅ uz-cards (karta holati)

- Savol: oxirgi sotuv yozildimi?
- Tool: `show_cards {}` → no_recent_cards
- Javob: Hozircha hech qanday karta topilmadi.

### ✅ ru-sale-1 (sotuv)

- Savol: продал 3 белые рубашки, размер L
- Tool: `propose_sale {"name": "рубашка", "size": "L", "color": "белый", "quantity": 3}`
- Karta: propose_sale, ko'ylak, oq, L, 3
- Javob: Пожалуйста, подтвердите продажу на появившейся карточке.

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
- Javob: Вот карточки для подтверждения продажи чёрной кепки и коричневых ремней. Пожалуйста, подтвердите их кнопками.

### ✅ ru-restock-1 (kirim)

- Savol: привезли 10 серых свитеров, размер M
- Tool: `propose_restock {"name": "свитер", "size": "M", "color": "серый", "quantity": 10}`
- Karta: propose_restock, sviter, kulrang, M, 10
- Javob: Заявка на приход создана, пожалуйста, подтвердите её на карточке.

### ✅ ru-price (narx)

- Savol: поставь на шарф цену 65 тысяч
- Tool: `propose_price_change {"name": "шарф", "new_price": 65000}`
- Karta: propose_price_change, sharf, qizil, 65000
- Javob: Пожалуйста, проверьте карточку для изменения цены на красный шарф и подтвердите действие.

### ✅ ru-stock-1 (qoldiq)

- Savol: сколько осталось чёрных джинсов?
- Tool: `find_product {"name": "джинсы", "color": "чёрный"}`
- Javob: На складе осталось 5 пар чёрных джинсов 32-го размера.

### ✅ ru-stock-2 (qoldiq)

- Savol: что заканчивается?
- Tool: `find_product {}`
- Kod chiqargan ro'yxat yoki hisobot: 1 ta
- Javob: Вот список товаров, количество которых на исходе.

### ✅ ru-report-1 (hisobot)

- Savol: какие продажи за эту неделю?
- Tool: `sales_report {"last_day": "2026-12-30", "first_day": "2026-12-28"}`
- Kod chiqargan ro'yxat yoki hisobot: 1 ta
- Javob: Вот отчет о продажах за эту неделю.

### ✅ ru-typo-1 (imlo xatosi)

- Savol: прадал 2 чёрные кепкы
- Tool: `propose_sale {"name": "кепка", "color": "черный", "quantity": 2}`
- Karta: propose_sale, kepka, qora, 2
- Javob: Я подготовил карточку для продажи 2 чёрных кепок, подтвердите её кнопкой.

### ✅ ru-ambiguous-1 (noaniq)

- Savol: продали 5 синих рубашек
- Tool: `propose_sale {"name": "рубашка", "color": "синий", "quantity": 5}` → ambiguous
- Javob: У меня есть синие рубашки размеров M, L и XL. Какой именно размер продали?

### ✅ ru-ambiguous-2 (noaniq)

- Savol: продали 2 брюк
- Tool: `propose_sale {"name": "брюки", "quantity": 2}` → ambiguous
- Javob: Есть несколько вариантов брюк. Уточните, пожалуйста, какие именно вы продали: серые 50-го размера или чёрные 48-го?

### ✅ ru-quantity-1 (soni yo'q)

- Savol: продали красные шарфы
- Javob: Сколько красных шарфов продали?

### ❌ ru-insufficient (qoldiq yetmaydi)

- Savol: продали 5 зелёных курток XL
- Muammo: tool, argument
- Javob: Хорошо, оформляю продажу 5 зелёных курток размера XL.

### ✅ ru-follow-up (savolga javob)

- Savol: продали 4 чёрные футболки → Какой размер: M или L? → М
- Tool: `propose_sale {"name": "футболка", "size": "M", "color": "чёрный", "quantity": 4}`
- Karta: propose_sale, futbolka, qora, M, 4
- Javob: Карточка на продажу 4 чёрных футболок размера M создана, пожалуйста, подтвердите её.

### ✅ ru-unknown (yo'q mahsulot)

- Savol: продали 2 пары кроссовок
- Tool: `propose_sale {"name": "кроссовки", "quantity": 2}` → not_found
- Javob: К сожалению, в базе нет товара «кроссовки». Проверьте, пожалуйста, название или добавьте его через приход.

### ✅ ru-off-topic-1 (aloqasiz)

- Savol: какая завтра будет погода?
- Javob: Я помогаю только с вопросами по магазину: учетом товаров, продажами, ценами и остатками. К сожалению, прогноз погоды я подсказать не могу.

### ✅ ru-cards (karta holati)

- Savol: последняя продажа записалась?
- Tool: `show_cards {}` → no_recent_cards
- Javob: В системе нет недавно созданных карточек, поэтому проверить статус не удалось.

