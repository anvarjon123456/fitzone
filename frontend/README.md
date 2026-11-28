# FitZone — frontend

Bu papkadagi sayt backend bilan ishlaydi: `js/api.js` server bilan aloqa qiladi, `js/actions.js` esa barcha amallarni API'ga yuboradi.
Alohida ochish shart emas: backend ishga tushganda sayt http://localhost:8000 manzilida ochiladi (asosiy README.md ga qarang).

API boshqa domenda bo'lsa, `index.html` da skriptlardan oldin quyidagini yozing:
```html
<script>window.FZ_API='https://api.fitzone.uz'</script>
```

Fayllar:
- `core.js`, `i18n.js` — yordamchilar va rus tili lug'ati
- `data.js` — qoidalarning frontend nusxasi (interfeysda oldindan ko'rsatish uchun; asosiy tekshiruv serverda)
- `ui.js` — komponentlar va router
- `pages-*.js` — sahifalar (faqat ko'rinish)
- `api.js`, `actions.js` — server bilan ishlash
- `app.js` — ishga tushirish
