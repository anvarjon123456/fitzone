# ⚡ FitZone — Fitnes zali a'zoligini boshqarish tizimi

Frontend (HTML/CSS/JS) + Backend (Python FastAPI + SQLite/PostgreSQL). Barcha ma'lumotlar serverda saqlanadi, rollar va qoidalar ham serverda tekshiriladi. Docker kerak emas.

```
FitZone/
├── backend/                 FastAPI ilova
│   ├── app/
│   │   ├── main.py          kirish nuqtasi (API + saytni berish)
│   │   ├── config.py        sozlamalar (.env)
│   │   ├── db.py            bazaga ulanish
│   │   ├── models.py        24 ta jadval
│   │   ├── security.py      bcrypt parol, JWT token
│   │   ├── deps.py          joriy foydalanuvchi, rollar, bildirishnoma, Telegram
│   │   ├── rules.py         BARCHA biznes-qoidalar (muddat, zona, jarima, navbat...)
│   │   ├── payments.py      to'lov so'rovlari: yaratish, tasdiqlash, rad etish, muddati o'tishi
│   │   ├── api_public.py    bosh sahifa, ariza, kirish, ro'yxatdan o'tish
│   │   ├── api_bootstrap.py rolga qarab ma'lumotlar to'plami
│   │   ├── api_member.py    a'zo va murabbiy amallari
│   │   ├── api_admin.py     administrator amallari
│   │   ├── scheduler.py     avtomatik ishlar (eslatma, muzlatish, to'lanmagan so'rovlar)
│   │   └── seed.py          demo ma'lumotlar
│   ├── alembic/             baza migratsiyalari
│   ├── tests/               avtomatik testlar (pytest)
│   └── requirements.txt, .env.example
├── frontend/                sayt (index.html, css, js)
├── render.yaml              Render'ga bir bosishda joylash sozlamasi
├── .github/workflows/ci.yml GitHub Actions: har push'da testlar
└── DEPLOY.md                internetga chiqarish — qadamma-qadam
```

## 1. Kompyuterda ishga tushirish (VS Code)

Kerak: **Python 3.11+**.

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # macOS/Linux: cp .env.example .env
uvicorn app.main:app --reload
```
> Windows'da `activate` qizil xato bersa, bir marta yozing: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

Keyin brauzerda oching:
- **http://localhost:8000** — sayt
- **http://localhost:8000/docs** — API hujjatlari (Swagger), har bir endpointni shu yerda sinab ko'rish mumkin

Lokal baza SQLite (`backend/fitzone.db`) bo'ladi va birinchi ishga tushishda demo ma'lumotlar bilan to'ldiriladi. Bazani tozalab qayta to'ldirish uchun: `python -m app.seed --reset`.

| Rol | Email | Parol |
|---|---|---|
| Administrator | admin@fit.uz | admin123 |
| Murabbiy | trainer@fit.uz | trainer123 |
| A'zo | user@fit.uz | user123 |

## 2. To'lovlar (onlayn to'lov tizimisiz)

A'zo abonement yoki sovg'a sertifikati uchun **to'lov so'rovi** yuboradi va usulni tanlaydi: naqd yoki karta terminali (qabulxonada) yoki bank o'tkazmasi (chek rasmini yuklaydi). Administrator pulni qabul qilib **Tasdiqlash** bosadi. Shundan keyin abonement faollashadi va chek beriladi. Rad etilgan, bekor qilingan yoki 3 kunda to'lanmagan so'rovlarda bonus va promokod qaytariladi. Batafsil: `backend/app/payments.py`.

## 3. Testlar

```bash
cd backend
python -m pytest -q
```

16 ta test quyidagilarni tekshiradi: kirishni bloklash, rollar, shaxsiy ma'lumotlar maxfiyligi, abonement muddati va ustma-ust tushmasligi, promokod limiti, band qilish qoidalari, jarima, navbat, sharh huquqi, murabbiy davomati, pulni qaytarish, oxirgi administrator himoyasi va to'lov so'rovlari (tasdiqlash, rad etish, bekor qilish, muddati o'tishi, chek rasmi).

## 4. Internetga chiqarish

**DEPLOY.md** da yozilgan: GitHub → Neon (bepul PostgreSQL) → Render (bepul server, HTTPS bilan). Docker'siz.

## Xavfsizlik

- Parollar **bcrypt** bilan xeshlanadi. Kirish **JWT** token orqali bo'ladi: "Meni eslab qol" belgilansa 7 kun, aks holda 12 soat.
- Har bir endpoint rolni serverda tekshiradi. A'zo boshqa a'zolarning telefoni, emaili, qaysi darsga yozilgani va to'lov so'rovlarini ko'rmaydi.
- Barcha qoidalar (`rules.py`) serverda qayta tekshiriladi, brauzer orqali chetlab o'tib bo'lmaydi.
- 5 ta xato urinishdan so'ng kirish 5 daqiqaga bloklanadi. Barcha muhim amallar (to'lovni tasdiqlash ham) harakatlar jurnaliga yoziladi.
