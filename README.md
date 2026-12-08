# FinTrack

Telegram Mini App: kirim, chiqim, qarz, oylik hisobot, toifa limitlari va takroriy chiqimlarni boshqaradi. Server rejimida ma’lumotlar Telegram foydalanuvchi ID’si bo‘yicha Supabase’da saqlanadi.

## Kerakli sozlamalar

1. Supabase loyihasida `db/schema.sql` faylini SQL Editor’da bajaring. Yangilanishlarni o‘rnatayotganda ham qayta bajaring: migratsiyalar mavjud jadvallarga ustun va jadvallarni xavfsiz qo‘shadi.
2. Linux serverda Docker Compose, ochiq 80/443 portlari va domen uchun DNS A yozuvi bo‘lishi kerak.
3. `.env.example` faylidan `.env` yarating. Domen, Telegram BotFather tokeni, Supabase URL va `service_role` kalitini kiriting. `JOB_SECRET` uchun uzun tasodifiy qiymat yarating, masalan `openssl rand -hex 32`.
4. `.env` serverda qolishi va GitHub’ga kiritilmasligi kerak.
5. Ilovani ishga tushiring:

   ```sh
   docker compose up -d --build
   ```

6. GitHub repository Settings → Secrets and variables → Actions’da `BOT_TOKEN`, `JOB_SECRET` secretlarini va `APP_URL` variable’ini kiriting. `APP_URL` — `https://` bilan boshlanadigan ilova domeni.
7. GitHub Actions’dan **Telegram doimiy ulanishi** workflow’ini qo‘lda ishga tushiring. U API’ni tekshiradi, webhook, bot menyusi va buyruqlarini ulaydi.
8. Botga `/start` yuborib Mini App’ni oching. Serverdagi saqlashni tekshirish uchun kirim kiriting, ilovani yopib qayta oching.

## Funksiyalar

- Kirim/chiqim yozuvlari, toifalar, tarixdan tahrirlash va o‘chirish.
- Qarzni qayd qilish, qisman yoki to‘liq qaytarish va to‘lovlarni kirim/chiqim tarixiga yozish.
- Oy hisobotlari va toifa bo‘yicha oylik limitlar.
- Haftalik yoki oylik takroriy chiqimlar. GitHub Actions kundalik vazifasi belgilangan kunda chiqimni bazaga kiritadi.
- Muddatli qarzlar uchun Toshkent vaqti bilan kunlik eslatmalar.
- Telegram’da `/balans`, `/qarzlar`, `/kirim`, `/chiqim`, `/menga`, `/qarzman` buyruqlari.

## Kundalik vazifa

`.github/workflows/daily-job.yml` har kuni UTC 03:00’da (Toshkent 08:00) ishga tushadi. Qo‘lda tekshirish uchun GitHub Actions’dan **FinTrack kundalik eslatma va takroriy xarajatlar** workflow’ini ishga tushiring. Workflow `APP_URL` variable’i va `JOB_SECRET` secreti bilan himoyalangan `/api/jobs/daily` endpointiga murojaat qiladi.

## Holatni tekshirish

```sh
docker compose ps
docker compose logs --tail=80 app https
```

`GET /health` server ishlayotganini bildiradi. Telegram webhook’ni qayta ulash uchun **Telegram doimiy ulanishi** workflow’ini ishga tushiring.
