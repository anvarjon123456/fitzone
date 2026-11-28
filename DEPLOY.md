# 🚀 FitZone'ni internetga chiqarish — Docker'siz, qadamma-qadam

Asosiy yo'l: **GitHub → Neon (bepul PostgreSQL) → Render (bepul server)**. Docker, Nginx va VPS sozlash kerak emas. Natijada sayt `https://fitzone-xxxx.onrender.com` kabi manzilda ochiladi va HTTPS avtomatik ishlaydi.

> ⚖️ O'zbekiston qonunchiligiga ko'ra fuqarolarning shaxsiy ma'lumotlari (ism, telefon) O'zbekiston hududidagi serverlarda saqlanishi talab qilinadi. O'quv loyihasi uchun xorijiy bepul server bo'laveradi. Haqiqiy mijozlar bilan ishlasangiz, mahalliy server tanlang (pastdagi **C** bo'limi).

---

## A. GitHub'ga yuklash

1. **github.com** da ro'yxatdan o'ting → **New repository** → nomi `fitzone`. Turi **Private** yoki **Public** bo'lishi mumkin. README qo'shmang.
2. Kompyuterga **Git** o'rnating: git-scm.com → Download → hamma joyda "Next".
3. VS Code'da loyiha papkasini oching. Terminalda (serverni Ctrl+C bilan to'xtatib) loyihaning **ildiz papkasida** yozing:
   ```
   git init
   git add .
   git commit -m "FitZone birinchi versiya"
   git branch -M main
   git remote add origin https://github.com/SIZNING_LOGIN/fitzone.git
   git push -u origin main
   ```
   Birinchi `push` da brauzer ochilib, GitHub'ga kirishni so'raydi.
4. `.gitignore` sababli `.env` (maxfiy kalitlar), `fitzone.db` (lokal baza) va `.venv` GitHub'ga **yuklanmaydi**. Shunday bo'lishi kerak.

Keyinchalik kodni o'zgartirsangiz:
```
git add .
git commit -m "nima o'zgardi"
git push
```
Render buni o'zi ko'radi va saytni 2–3 daqiqada yangilaydi.

---

## B. Neon + Render (bepul)

### 1. Neon — ma'lumotlar bazasi
1. **neon.tech** → GitHub orqali kiring → **Create project**. Nomi `fitzone`, region **Europe (Frankfurt)**.
2. **Connection string** ni nusxalang. U `postgresql://...neon.tech/neondb?sslmode=require` ko'rinishida bo'ladi.
   Uni o'zgartirish shart emas: backend bu manzilni o'zi kerakli formatga keltiradi.

### 2. Render — server
**1-usul (oson, `render.yaml` orqali):**
1. **render.com** → GitHub orqali kiring → **New → Blueprint** → `fitzone` repozitoriyasini tanlang.
2. Render `render.yaml` faylini o'qiydi va faqat **DATABASE_URL** ni so'raydi. Neon'dan olgan manzilni qo'ying → **Apply**.
3. 3–5 daqiqadan so'ng **Logs** da `Application startup complete` chiqadi. Yuqoridagi `https://fitzone-xxxx.onrender.com` havolasini oching.

**2-usul (qo'lda):** **New → Web Service** → repozitoriya, keyin:
| Maydon | Qiymat |
|---|---|
| Root Directory | `backend` |
| Runtime | Python |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `python -m alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Instance type | Free |

**Environment** bo'limiga qo'shing:
| Kalit | Qiymat |
|---|---|
| `DATABASE_URL` | Neon manzili |
| `SECRET_KEY` | uzun tasodifiy satr (`python -c "import secrets;print(secrets.token_urlsafe(48))"`) |
| `PYTHON_VERSION` | `3.12.10` |
| `FRONTEND_DIR` | `../frontend` |
| `TZ` | `Asia/Tashkent` |
| `SEED_DEMO` | `true` (himoyadan keyin `false`) |

### 3. Ishga tushgandan keyin
- `admin@fit.uz / admin123` bilan kiring va **Profil** sahifasida **darhol parolni o'zgartiring**. Demo hisoblar parollari hammaga ma'lum.
- Tekshiring: `https://...onrender.com/api/health` → `{"ok": true}`, `https://...onrender.com/docs` → API hujjatlari.
- Bank o'tkazmasi rekvizitlarini o'zgartirish uchun Render → **Environment** ga `BANK_DETAILS=...` qo'shing.

### 4. Bepul tarifni bilish kerak
Bepul tariflarning shartlari vaqti-vaqti bilan o'zgaradi, quyidagilar yozilgan paytdagi holat:
- Render'ning bepul serveri ~15 daqiqa ishlatilmasa **uxlab qoladi**. Keyingi ochilish 30–60 soniya kutadi. Himoyadan 2–3 daqiqa oldin saytni bir marta ochib qo'ying.
- Server uxlab yotganda avtomatik ishlar (muddati o'tgan to'lov so'rovlarini bekor qilish, eslatmalar) ham to'xtaydi. Server uyg'onishi bilan ular 10 soniya ichida bajariladi.
- Render'da fayl saqlanmaydi, shuning uchun ma'lumotlar **Neon** bazasida turadi. Ular qayta ishga tushirishda yo'qolmaydi.
- Zaxira: admin hisobida **Profil va sozlamalar → Ma’lumotlar zaxirasi** (JSON yuklab olish). Neon ham o'z zaxira nuqtalarini saqlaydi.

### 5. O'z domeningiz (ixtiyoriy)
Domen sotib oling (masalan, `fitzone.uz`). Render → **Settings → Custom Domains** → domenni kiriting. Render ko'rsatgan DNS yozuvlarini domen provayderingiz panelida qo'shing. SSL sertifikatini Render bepul va avtomatik beradi.

---

## C. O'z serveringiz (VPS), Docker'siz (ixtiyoriy, keyinroq)

Haqiqiy mijozlar uchun mahalliy VPS (Ubuntu 22.04/24.04) olib, quyidagini bajarasiz:
```bash
sudo apt update && sudo apt install -y python3-venv python3-pip postgresql nginx certbot python3-certbot-nginx git
sudo -u postgres psql -c "create user fitzone with password 'KUCHLI_PAROL';" -c "create database fitzone owner fitzone;"
git clone https://github.com/SIZNING_LOGIN/fitzone.git ~/fitzone && cd ~/fitzone/backend
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
cp .env.example .env    # DATABASE_URL=postgresql://fitzone:KUCHLI_PAROL@localhost/fitzone, SECRET_KEY=..., SEED_DEMO=false
python -m alembic upgrade head
```
`/etc/systemd/system/fitzone.service`:
```ini
[Unit]
Description=FitZone
After=network.target postgresql.service
[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/fitzone/backend
ExecStart=/home/ubuntu/fitzone/backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --proxy-headers
Restart=always
[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl enable --now fitzone
```
Nginx (`/etc/nginx/sites-available/fitzone`, keyin `ln -s` bilan `sites-enabled` ga ulang):
```nginx
server {
    server_name fitzone.uz www.fitzone.uz;
    client_max_body_size 5m;
    location / { proxy_pass http://127.0.0.1:8000; proxy_set_header Host $host; proxy_set_header X-Forwarded-Proto $scheme; proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for; }
}
```
```bash
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d fitzone.uz -d www.fitzone.uz     # bepul HTTPS
```
Yangilash: `cd ~/fitzone && git pull && cd backend && . .venv/bin/activate && pip install -r requirements.txt && python -m alembic upgrade head && sudo systemctl restart fitzone`
Zaxira (har kecha, `crontab -e`): `0 3 * * * pg_dump -Fc postgresql://fitzone:PAROL@localhost/fitzone > ~/backup_$(date +\%F).dump`

---

## Telegram bildirishnomalari (ixtiyoriy)
1. Telegram'da **@BotFather** → `/newbot` → bot tokenini oling.
2. Administratorlar guruhini yarating, botni guruhga qo'shing va guruh ID'sini bilib oling (masalan, @userinfobot orqali).
3. Render → Environment ga (yoki lokal `.env` ga) yozing: `TELEGRAM_BOT_TOKEN=...`, `TELEGRAM_ADMIN_CHAT_ID=...`. Shunda yangi to'lov so'rovlari haqida xabar Telegram'ga ham keladi.
4. A'zolar o'z chat ID'sini **Profil** sahifasiga yozsa, shaxsiy xabarlarni (masalan, "To'lov tasdiqlandi") Telegram'da oladi.

## To'lovlar qanday ishlaydi
Onlayn to'lov tizimi (Click/Payme) ulanmagan, shartnoma ham kerak emas. Buning o'rniga **to'lov so'rovi** ishlatiladi:
1. A'zo abonementni tanlaydi va to'lov usulini belgilaydi: naqd yoki karta terminali (qabulxonada) yoki bank o'tkazmasi.
2. So'rov "To'lov kutilmoqda" holatida yaratiladi. Abonement hali faol emas, bonus va promokod band qilinadi.
3. Administrator **To'lovlar** sahifasida yoki **Qabulxonada** pulni qabul qilib **Tasdiqlash** bosadi. Abonement faollashadi va chek raqami beriladi.
4. Rad etilsa, a'zo bekor qilsa yoki `PAY_DUE_DAYS` (3) kun ichida to'lanmasa, bonus hamyonga qaytadi va promokod bo'shaydi.
