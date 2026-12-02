# Hisob-kitob • Telegram Mini App
## Ishga tushirish
1. @BotFather orqali alohida bot yarating (/newbot). Tokenni saqlang.
2. Supabase loyihasida SQL Editor → New query orqali db/schema.sql ni bir marta bajaring. Project URL va server uchun service_role kalitini oling.
3. Docker Compose o‘rnatilgan Linux serverga papkani ko‘chiring. Domen yoki subdomenning DNS A yozuvini server IP manziliga yo‘naltiring. 80 va 443 portlari ochiq va bo‘sh bo‘lsin.
4. Papkada quyidagini bajaring.

       cp .env.example .env

   .env ichiga APP_DOMAIN (faqat domen nomi), BOT_TOKEN, SUPABASE_URL va SUPABASE_SERVICE_KEY qiymatlarini yozing. Bu fayl serverda qoladi.
5. Quyidagi buyruq web ilova, bot va HTTPS xizmatini ishga tushiradi.

       docker compose up -d --build

6. Telegramda botga /start yuboring. “Ilovani ochish” yoki “Hisob-kitob” menyusini bosing. Ekranda “Telegram hisobiga ulangan” yozuvi chiqadi. Sinov kirimini qo‘shing, /balans orqali natijani tekshiring. Brauzerda mustaqil ochilgan nusxa yozuvlarni o‘sha qurilmada saqlaydi.
7. Holatni ko‘rish uchun docker compose ps, xatoni tekshirish uchun docker compose logs --tail=40 bot web https buyrug‘ini ishlating.

## Soat 08:00 dagi qarz eslatmalari
ZIP ichidagi .github papkasi bilan birga loyihani GitHub repozitoriysining ildiziga yuklang. Actions yoqilgan bo‘lishi kerak. Settings → Secrets and variables → Actions orqali BOT_TOKEN, SUPABASE_URL va SUPABASE_SERVICE_KEY kiriting. Kunlik eslatma → Run workflow orqali sinang. Telegramda avval /start yuborilgan bo‘lishi va muddatli ochiq qarz bo‘lishi kerak. Jadval Toshkent vaqti bo‘yicha ishlaydi.

## Kundalik foydalanish
Bosh sahifada + Kirim yoki − Chiqim tugmasi orqali yozuv kiriting. Qarz uchun pastdagi + tugmasini bosing, qarz yo‘nalishi, ism, summa va qaytarish sanasini kiriting. Oldim/Berdim bosilganda ochiq qarz yopiladi va pul harakati tarixga tushadi. Oy hisoboti sanaga qarab kirim, chiqim va ularning farqini hisoblaydi. Tarixni turi bo‘yicha filtrlash mumkin.
