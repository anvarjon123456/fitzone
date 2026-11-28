/* =====================================================================
   pages-public.js — bosh sahifa (landing), kirish va ro'yxatdan o'tish
   ===================================================================== */
const scrollToId=id=>document.getElementById(id)?.scrollIntoView({behavior:'smooth'});

/* 14-xato: bosh sahifadagi barcha raqamlar haqiqiy ma'lumotlardan hisoblanadi */
/* ---------- Bosh sahifa (landing) — v3.1 ----------
   Asosiy g'oya: birinchi ekranda zalning bugungi JONLI jadvali (haqiqiy ma'lumot).
   Bo'limlar ekran enining oxirigacha cho'ziladi (full-bleed), matn 1360px ichida. */
const HOURS=[[0,4,'06:00','23:00'],[5,6,'08:00','22:00']];          // Du–Ju, Sha–Ya
function gymOpen(){const w=dow(),h=HOURS.find(x=>w>=x[0]&&w<=x[1]);const n=toMin(nowTime());return{open:n>=toMin(h[2])&&n<toMin(h[3]),from:h[2],to:h[3]}}
function upcomingBoard(n=6){const R=[];for(let i=0;i<7&&R.length<n;i++){const d=addDays(today(),i);DB.classes.filter(c=>c.day===wdOf(d)&&!isPast(d,c.time)).sort((a,b)=>a.time.localeCompare(b.time)).forEach(c=>{if(R.length<n)R.push({c,d})})}return R}
const dayWord=d=>d===today()?'Bugun':d===addDays(today(),1)?'Ertaga':DAYS[wdOf(d)];
function renderLanding(){
 const P=['p2','p3','p4'].map(plan).filter(p=>p&&p.active);const R=[...DB.reviews].sort((a,b)=>b.rating-a.rating||b.created.localeCompare(a.created)).slice(0,3);const S=landingStats();
 const G=gymOpen(),B=upcomingBoard(6);const zoneCls={gym:'z-gym',group:'z-group',pool:'z-pool'};
 const nextFor=tid=>{const o=DB.classes.filter(c=>c.trainerId===tid).map(c=>({c,d:nextOcc(c)})).sort((a,b)=>(a.d+a.c.time).localeCompare(b.d+b.c.time))[0];return o?`${dayWord(o.d)}, ${o.c.time} — ${o.c.title}`:'—'};
 const marquee=[...new Set(DB.classes.map(c=>c.title))];
 $('#app').innerHTML=`<a class="skip" href="#lp-main">Asosiy kontentga o‘tish</a>
 <header class="lx-nav"><div class="lx-wrap lx-navin">
  <a href="#/home" class="brand" aria-label="FitZone — bosh sahifa"><span class="logo" aria-hidden="true">⚡</span>FitZone</a>
  <nav class="lx-links" aria-label="Bo‘limlar"><button onclick="scrollToId('schedule')">Jadval</button><button onclick="scrollToId('features')">Imkoniyatlar</button><button onclick="scrollToId('pricing')">Narxlar</button><button onclick="scrollToId('coaches')">Murabbiylar</button><button onclick="scrollToId('faq')">Savollar</button><button onclick="scrollToId('contact')">Aloqa</button></nav>
  <div class="row gap nowrap">${langSwitch()}<button class="icon-btn" aria-label="Yorug‘ yoki qorong‘i mavzu" onclick="toggleTheme()">🌓</button><button class="btn ghost lx-hide-s" onclick="go('login')">Kirish</button><button class="btn" onclick="go('register')">A’zo bo‘lish</button></div>
 </div></header>
 <main id="lp-main">
 <!-- HERO: full-bleed, jonli jadval -->
 <section class="lx-hero"><div class="lx-bigword" aria-hidden="true">FITZONE</div>
  <div class="lx-wrap lx-herogrid">
   <div class="lx-herotext">
    <p class="lx-open ${G.open?'on':''}"><i aria-hidden="true"></i>${G.open?`Hozir ochiq — ${G.to} gacha`:`Hozir yopiq — ertaga ${HOURS.find(x=>((dow()+1)%7)>=x[0]&&((dow()+1)%7)<=x[1])[2]} da ochiladi`}</p>
    <h1 class="lx-h1">Mashg‘ulot jadvalda,<br>abonement telefoningizda.</h1>
    <p class="lx-lead">Chilonzordagi FitZone zali: guruh darslarini sana bo‘yicha band qiling, murabbiy bilan vaqt kelishing va zalga QR-kod bilan kiring.</p>
    <div class="row gap2"><button class="btn lg" onclick="go('register')">Ro‘yxatdan o‘tish</button><button class="btn ghost lg lx-ghost" onclick="scrollToId('schedule')">Haftalik jadval</button></div>
    <dl class="lx-facts"><div><dt>${S.classes}</dt><dd>dars haftasiga</dd></div><div><dt>${S.trainers}</dt><dd>murabbiy</dd></div><div><dt>${S.rating?S.rating.toFixed(1):'—'}</dt><dd>${S.reviews} ta sharh bahosi</dd></div><div><dt>${S.week}</dt><dd>tashrif oxirgi 7 kunda</dd></div></dl>
   </div>
   <aside class="lx-board" aria-label="Yaqin darslar">
    <div class="lx-board-h"><b>Yaqin darslar</b><span class="lx-live"><i aria-hidden="true"></i>jonli</span></div>
    <ol class="lx-rows">${B.map(({c,d})=>{const n=bookedCount(c.id,d),left=c.cap-n,t=trainer(c.trainerId);return`<li class="lx-row ${zoneCls[c.zone]}"><div class="lx-time"><b>${c.time}</b><span>${dayWord(d)}</span></div><div class="lx-what"><b>${esc(c.title)}</b><span>${esc(t?.name||'')} · ${esc(c.room)}</span></div><div class="lx-seats ${left<=0?'full':left<=3?'few':''}"><b>${left<=0?'To‘lgan':left}</b><span>${left<=0?'navbat bor':'joy qoldi'}</span></div></li>`}).join('')||`<li class="lx-row"><div class="lx-what"><b>Yaqin kunlarda dars yo‘q</b></div></li>`}</ol>
    <button class="lx-board-f" onclick="go('register')">Joy band qilish uchun kiring</button>
   </aside>
  </div>
 </section>
 <!-- Yuguruvchi tasma -->
 <div class="lx-marquee" aria-hidden="true"><div class="lx-track">${[0,1].map(()=>`<span>${marquee.map(m=>`${esc(m)}<i>✦</i>`).join('')}</span>`).join('')}</div></div>

 <!-- Haftalik jadval -->
 <section class="lx-sec" id="schedule"><div class="lx-wrap">
  <div class="lx-head"><h2 class="lx-h2">Haftalik jadval</h2><p class="muted">Har bir dars aniq sanaga band qilinadi. Joy to‘lsa — navbatga yozilasiz va joy bo‘shashi bilan xabar olasiz.</p></div>
  <div class="lx-week">${DAYS.map((dn,i)=>{const L=DB.classes.filter(c=>c.day===i).sort((a,b)=>a.time.localeCompare(b.time));return`<div class="lx-day ${i===dow()?'today':''}"><h3>${dn}${i===dow()?' <span class="badge b-acc">bugun</span>':''}</h3>${L.map(c=>`<div class="lx-slot ${zoneCls[c.zone]}"><b>${c.time}</b><span>${esc(c.title)}</span></div>`).join('')||'<p class="muted small">Dam olish</p>'}</div>`}).join('')}</div>
  <div class="lx-legend"><span class="z-group"><i></i>Guruh darslari</span><span class="z-gym"><i></i>Trenajyor zali</span><span class="z-pool"><i></i>Basseyn</span></div>
 </div></section>

 <!-- Imkoniyatlar: bento -->
 <section class="lx-sec lx-alt" id="features"><div class="lx-wrap">
  <div class="lx-head"><h2 class="lx-h2">Zaldan tashqarida ham yoningizda</h2><p class="muted">Shaxsiy kabinetda hamma narsa bir joyda: karta, jadval, progress va to‘lovlar.</p></div>
  <div class="lx-bento">
   <article class="lx-tile lx-phone-tile"><div><h3>QR-kod bilan kirish</h3><p class="muted">Karta telefoningizda. Qabulxonada kodni ko‘rsatasiz — kirish qayd etiladi, ball yoziladi.</p></div>
    <div class="lx-phone" aria-hidden="true"><div class="lx-notch"></div><div class="lx-screen"><div class="mcard lx-mini"><div class="row between"><b>⚡ FitZone</b><span class="badge b-acc">PREMIUM</span></div><div class="row between" style="align-items:flex-end"><div><div class="code" style="font-size:15px">FZ-0000</div><b style="font-size:13px">Sizning ismingiz</b></div><div style="width:58px">${qrSvg('FZ-0000')}</div></div></div>
     <div class="lx-mrow"><span>Keyingi dars</span><b>${B[0]?`${esc(B[0].c.title)}, ${B[0].c.time}`:'—'}</b></div><div class="lx-mrow"><span>Abonement</span><b>62 kun qoldi</b></div><div class="lx-mrow"><span>Seriya</span><b>🔥 4 kun</b></div></div></div></article>
   <article class="lx-tile"><span class="lx-ic" aria-hidden="true">📅</span><h3>Sana bo‘yicha band qilish</h3><p class="muted">Darsdan 1 soat oldingacha bepul bekor qilasiz.</p></article>
   <article class="lx-tile"><span class="lx-ic" aria-hidden="true">❄️</span><h3>Muzlatish</h3><p class="muted">Safar yoki kasallikda abonementni 60 kungacha to‘xtatib turing.</p></article>
   <article class="lx-tile lx-wide"><span class="lx-ic" aria-hidden="true">📈</span><div><h3>Progressni ko‘rasiz</h3><p class="muted">Vazn, tana o‘lchamlari va har bir mashqdagi og‘irlik rekordlari grafikda.</p></div><svg class="lx-spark" viewBox="0 0 220 70" aria-hidden="true"><polyline points="0,58 30,52 60,54 90,40 120,36 150,26 180,20 220,8" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg></article>
   <article class="lx-tile lx-wide"><span class="lx-ic" aria-hidden="true">👨‍👩‍👧</span><div><h3>Oilaviy abonement</h3><p class="muted">Bitta to‘lov — uch kishi. Oila a’zolarini kabinetdan email orqali qo‘shasiz.</p></div></article>
   <article class="lx-tile lx-wide"><span class="lx-ic" aria-hidden="true">🏆</span><div><h3>Ball va nishonlar</h3><p class="muted">Har bir tashrif, dars va rekord ball beradi — a’zolar reytingida o‘rningiz ko‘tariladi.</p></div><div class="lx-badges" aria-hidden="true">👟📅🦾🔥🏅</div></article>
  </div>
 </div></section>

 <!-- 3 qadam (haqiqiy ketma-ketlik) -->
 <section class="lx-sec"><div class="lx-wrap">
  <div class="lx-head"><h2 class="lx-h2">Boshlash uchun uch qadam</h2></div>
  <ol class="lx-steps"><li><b>1</b><h3>Ro‘yxatdan o‘ting</h3><p class="muted">Ism, telefon va parol — bir daqiqa. Do‘stingiz kodi bo‘lsa, ${money(RULES.referBonusNew)} bonus olasiz.</p></li><li><b>2</b><h3>Abonement tanlang</h3><p class="muted">Qabulxonada naqd yoki karta bilan, yoxud bank orqali to‘lang. YANGI20 kodi birinchi xaridga 20% chegirma beradi.</p></li><li><b>3</b><h3>QR bilan keling</h3><p class="muted">Darsni band qiling va qabulxonada kartangizni ko‘rsating.</p></li></ol>
 </div></section>

 <!-- Narxlar -->
 <section class="lx-sec lx-alt" id="pricing"><div class="lx-wrap">
  <div class="lx-head"><h2 class="lx-h2">Narxlar</h2><p class="muted">Yashirin to‘lov yo‘q. Talabalar, oilalar va basseyn uchun alohida abonementlar ham bor.</p></div>
  <div class="lx-prices">${P.map((p,i)=>`<article class="lx-price ${i===1?'lx-feat':''}">${i===1?'<span class="lx-flag">Ko‘pchilik tanlaydi</span>':''}<h3>${esc(p.name)}</h3><p class="muted small">${p.zones.map(z=>ZONES[z]).join(', ')}</p><div class="lx-amount">${num(p.price)}<small> so‘m / ${p.days} kun</small></div>${savingPct(p)?`<p class="lx-save">Oylik hisobda ${savingPct(p)}% tejaysiz</p>`:''}<ul>${p.features.split(',').map(f=>`<li>${esc(f.trim())}</li>`).join('')}</ul><button class="btn ${i===1?'':'ghost'} full" onclick="go('register')">Shu abonementni olish</button></article>`).join('')}</div>
  <p class="lx-more">Yana ${Math.max(0,DB.plans.filter(p=>p.active).length-P.length)} ta abonement turi kabinetda: kunlik, yillik VIP, talabalar, basseyn va oilaviy.</p>
 </div></section>

 <!-- Murabbiylar -->
 <section class="lx-sec" id="coaches"><div class="lx-wrap">
  <div class="lx-head"><h2 class="lx-h2">Murabbiylar</h2><p class="muted">Shaxsiy mashg‘ulotni kabinetdan band qilasiz — bo‘sh vaqtlari avtomatik ko‘rsatiladi.</p></div>
  <div class="lx-coaches">${DB.trainers.map(t=>`<article class="lx-coach"><div class="lx-portrait" aria-hidden="true">${t.emoji}</div><div class="lx-coach-b"><h3>${esc(t.name)}</h3><p class="muted small">${esc(t.spec)}, ${t.exp} yil tajriba</p><div class="row between sm-mt">${stars(avgRating(t.id))}<b class="small">${money(t.price||0)}</b></div><p class="lx-next">Keyingi darsi: ${esc(nextFor(t.id))}</p></div></article>`).join('')}</div>
 </div></section>

 ${R.length?`<section class="lx-sec lx-alt"><div class="lx-wrap"><div class="lx-head"><h2 class="lx-h2">A’zolar nima deydi</h2><p class="muted">Sharhni faqat murabbiy bilan shug‘ullangan a’zo yozishi mumkin.</p></div>
  <div class="lx-quotes">${R.map((r,i)=>`<figure class="lx-quote ${i===0?'big':''}"><div>${stars(r.rating)}</div><blockquote>“${esc(r.text)}”</blockquote><figcaption class="row gap">${ava(user(r.userId)?.name||'A',38)}<div><b>${esc(user(r.userId)?.name||'A’zo')}</b><div class="xsm muted">${esc(trainer(r.trainerId)?.name||'')} bilan shug‘ullanadi</div></div></figcaption></figure>`).join('')}</div></div></section>`:''}

 <!-- Savollar -->
 <section class="lx-sec" id="faq"><div class="lx-wrap lx-faq">
  <div><h2 class="lx-h2">Ko‘p beriladigan savollar</h2><p class="muted sm-mt">Javob topilmasa — pastdagi formadan yozing yoki qo‘ng‘iroq qiling.</p><button class="btn ghost mt" onclick="scrollToId('contact')">Savol yuborish</button></div>
  <div>${[['Abonementni muzlatsa bo‘ladimi?','Ha, abonement turiga qarab 7–60 kungacha, ko‘pi bilan 2 marta. Muzlatilgan kunlar abonement oxiriga qo‘shiladi.'],['Darsga joy qolmasa nima bo‘ladi?','Navbatga yozilasiz. Kimdir bekor qilsa, joy avtomatik sizga beriladi va xabar keladi.'],['Darsga kelolmasam-chi?','Dars boshlanishidan kamida 1 soat oldin bekor qiling. 30 kun ichida 3 marta kelmaslik — 7 kunlik band qilish cheklovi.'],['Zalga qanday kiraman?','Raqamli a’zolik kartangizdagi QR-kodni qabulxonada skanerlatasiz.'],['Qanday to‘layman?','Kabinetda abonementni tanlab, to‘lov so‘rovini yuborasiz. Keyin qabulxonada naqd yoki karta bilan to‘laysiz yoki bank orqali o‘tkazasiz — administrator tasdiqlashi bilan abonement faollashadi.'],['Oilaviy abonement qanday ishlaydi?','Bitta to‘lov bilan o‘zingiz va yana 2 oila a’zosi foydalanadi — ularni kabinetdan qo‘shasiz.'],['Talabalar uchun chegirma bormi?','Ha, “Talabalar uchun” abonementi (08:00–16:00) va TALABA15 promokodi mavjud.']].map(([q,a])=>`<details><summary>${q}</summary><p>${a}</p></details>`).join('')}</div>
 </div></section>

 <!-- Aloqa -->
 <section class="lx-sec lx-alt" id="contact"><div class="lx-wrap lx-contact">
  <div class="lx-mapcard"><div class="lx-map" aria-hidden="true"><span class="lx-pin">⚡</span></div><div class="lx-mapinfo"><h3>Toshkent sh., Chilonzor, 9-kvartal</h3><p class="lx-open ${G.open?'on':''}"><i aria-hidden="true"></i>${G.open?'Hozir ochiq':'Hozir yopiq'}</p>
   <div class="kv mt"><span>Dushanba–Juma</span><b>06:00 – 23:00</b><span>Shanba–Yakshanba</span><b>08:00 – 22:00</b><span>Telefon</span><b><a href="tel:+998712000000">+998 71 200 00 00</a></b><span>Telegram</span><b>@fitzone_uz</b></div></div></div>
  <div class="card"><h2 style="font-size:22px">Qo‘ng‘iroq buyurtma qiling</h2><p class="muted sm-mt">Menejer abonement tanlashda yordam beradi.</p>
   <form onsubmit="sendLead(event)"><div class="f2"><div><label>Ismingiz</label><input name="name" required autocomplete="name"></div><div><label>Telefon</label><input name="phone" placeholder="+998 __ ___ __ __" required autocomplete="tel" inputmode="tel"></div></div><label>Savolingiz (ixtiyoriy)</label><textarea name="msg" rows="3"></textarea><button class="btn sm-mt">Qo‘ng‘iroq kutaman</button></form></div>
 </div></section>

 <section class="lx-cta"><div class="lx-wrap lx-ctain"><div><h2 class="lx-h2">Birinchi mashg‘ulot shu haftada bo‘lsin</h2><p>YANGI20 promokodi bilan birinchi abonementga 20% chegirma.</p></div><button class="btn lg" onclick="go('register')">Ro‘yxatdan o‘tish</button></div></section>
 </main>
 <footer class="lx-foot"><div class="lx-wrap lx-footgrid">
  <div><div class="brand"><span class="logo" aria-hidden="true">⚡</span>FitZone</div><p class="muted small sm-mt">Fitnes zali a’zoligini boshqarish tizimi.</p></div>
  <div><h3>Zal</h3><button onclick="scrollToId('schedule')">Jadval</button><button onclick="scrollToId('pricing')">Narxlar</button><button onclick="scrollToId('coaches')">Murabbiylar</button></div>
  <div><h3>A’zolar uchun</h3><button onclick="go('login')">Kirish</button><button onclick="go('register')">Ro‘yxatdan o‘tish</button><button onclick="scrollToId('faq')">Savollar</button></div>
  <div><h3>Aloqa</h3><p class="small">+998 71 200 00 00</p><p class="small">@fitzone_uz</p><p class="small muted">Chilonzor, 9-kvartal</p></div>
 </div><div class="lx-wrap lx-copy"><span class="muted small">© ${new Date().getFullYear()} FitZone</span>${langSwitch()}</div></footer>`}

const phoneOk=p=>/^\+?998[\s-]?\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}$/.test((p||'').trim());

/* ---------- Kirish va ro'yxatdan o'tish ---------- */
function renderAuth(mode){
 $('#app').innerHTML=`<div class="auth">
 <div class="auth-hero"><a href="#/home" class="brand"><span class="logo" aria-hidden="true">⚡</span>FitZone</a>
  <h1>Fitnes zalingizni <span>aqlli</span> boshqaring</h1>
  <p class="muted">A’zoliklar, mashg‘ulotlar, murabbiylar va to‘lovlar — barchasi bitta tizimda.</p>
  <div class="feat"><div>🎫 Abonement boshqaruvi</div><div>📅 Onlayn band qilish</div><div>💳 QR-karta</div><div>📊 Statistika</div><div>🏆 Yutuqlar</div><div>📈 Progress va BMI</div></div>
  <div class="row gap"><a href="#/home" class="muted small">← Bosh sahifaga qaytish</a>${langSwitch()}</div></div>
 <main class="auth-form"><div class="card auth-card">
 ${mode==='login'?`
  <h1 style="font-size:24px">Xush kelibsiz 👋</h1><p class="muted small">Hisobingiz yo‘qmi? <a href="#/register" class="acc" style="font-weight:800">Ro‘yxatdan o‘ting</a></p>
  <form onsubmit="doLogin(event)" novalidate>
   <label>Email</label><input name="email" id="le" type="email" placeholder="email@misol.uz" autocomplete="username">
   <label>Parol</label><div class="row gap nowrap"><input name="pass" id="lp" type="password" placeholder="••••••" autocomplete="current-password"><button type="button" class="icon-btn" aria-label="Parolni ko‘rsatish" onclick="const i=$('#lp');i.type=i.type==='password'?'text':'password'">👁</button></div>
   <label class="chk sm-mt"><input type="checkbox" name="remember" checked> Meni eslab qol (${RULES.sessionDays} kun)</label>
   <div class="err-msg" id="aerr" role="alert"></div><button class="btn full sm-mt lg">Kirish</button></form>
  <p class="muted small mt">Demo hisoblar (bosing — avtomatik to‘ladi):</p>
  <div class="grid" style="grid-template-columns:1fr 1fr 1fr;gap:8px;margin-top:8px"><button class="btn ghost sm" onclick="demo('admin@fit.uz','admin123')">🛡️ Admin</button><button class="btn ghost sm" onclick="demo('trainer@fit.uz','trainer123')">💪 Murabbiy</button><button class="btn ghost sm" onclick="demo('user@fit.uz','user123')">🏃 A’zo</button></div>`
 :`
  <h1 style="font-size:24px">Ro‘yxatdan o‘tish</h1><p class="muted small">Hisobingiz bormi? <a href="#/login" class="acc" style="font-weight:800">Kirish</a></p>
  <form onsubmit="doRegister(event)" novalidate>
   <label>Ism va familiya</label><input name="name" placeholder="Masalan: Ali Valiyev" autocomplete="name">
   <div class="f2"><div><label>Email</label><input name="email" type="email" placeholder="email@misol.uz" autocomplete="email"></div><div><label>Telefon</label><input name="phone" placeholder="+998 90 123 45 67" autocomplete="tel" inputmode="tel"></div></div>
   <label>Parol</label><input name="pass" id="rp" type="password" placeholder="kamida 6 belgi" autocomplete="new-password" oninput="pwStrength(this.value)"><div class="strength" aria-hidden="true"><div id="pws"></div></div><div class="xsm muted" id="pwt" aria-live="polite"></div>
   <label>Parolni takrorlang</label><input name="pass2" type="password" autocomplete="new-password">
   <label>Taklif kodi (ixtiyoriy)</label><input name="ref" placeholder="Masalan: REF1002" style="text-transform:uppercase">
   <label class="chk mt"><input type="checkbox" name="agree"> Foydalanish qoidalariga roziman</label>
   <div class="err-msg" id="aerr" role="alert"></div><button class="btn full sm-mt lg">Ro‘yxatdan o‘tish</button></form>`}
 </div></main></div>`}
function pwStrength(p){let s=0;if(p.length>=6)s++;if(p.length>=10)s++;if(/[A-Z]/.test(p)&&/[a-z]/.test(p))s++;if(/\d/.test(p))s++;if(/[^A-Za-z0-9]/.test(p))s++;
 const L=[['Juda zaif','var(--red)'],['Zaif','var(--red)'],['O‘rtacha','var(--orange)'],['Yaxshi','var(--blue)'],['Kuchli','var(--green)'],['Juda kuchli','var(--green)']][s];$('#pws').style.cssText=`width:${s/5*100}%;background:${L[1]}`;$('#pwt').textContent=p?trText('Parol kuchi: '+L[0]):''}
const authErr=m=>{$('#aerr').textContent=trText(m)};
function demo(e,p){$('#le').value=e;$('#lp').value=p}
/* 15-xato (qisman): tuzli SHA-256, 5 ta xato urinishdan so'ng 5 daqiqa bloklash */
function nextCode(){let n=1001;while(DB.users.some(u=>u.code==='FZ-'+n))n++;return'FZ-'+n}
