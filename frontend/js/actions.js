/* =====================================================================
   actions.js — foydalanuvchi amallari (server orqali).
   Sahifa fayllari (pages-*.js) faqat ko'rinishni chizadi, ma'lumotni
   o'zgartiradigan har bir amal shu yerda API'ga yuboriladi. Barcha
   qoidalar serverda qayta tekshiriladi (backend/app/rules.py).
   ===================================================================== */
const fdata=f=>Object.fromEntries(new FormData(f));

/* ===================== KIRISH / RO'YXATDAN O'TISH ===================== */
async function doLogin(e){e.preventDefault();const f=fdata(e.target);if(!f.email||!f.pass)return authErr('Email va parolni kiriting');
 try{const r=await api('POST','/auth/login',{email:f.email.trim(),password:f.pass,remember:!!f.remember});startSession(r);await refresh();toast(`Xush kelibsiz, ${r.user.name}!`);go('dashboard')}catch(x){authErr(x.message)}}
async function doRegister(e){e.preventDefault();const f=fdata(e.target);
 if((f.pass||'').length<6)return authErr('Parol kamida 6 belgidan iborat bo‘lsin');if(f.pass!==f.pass2)return authErr('Parollar mos emas');if(!f.agree)return authErr('Qoidalarga rozilik bildiring');
 try{const r=await api('POST','/auth/register',{name:(f.name||'').trim(),email:(f.email||'').trim(),phone:(f.phone||'').trim(),password:f.pass,ref:(f.ref||'').trim()});startSession(r);await refresh();toast('Muvaffaqiyatli ro‘yxatdan o‘tdingiz!');go('dashboard')}catch(x){authErr(x.message)}}
async function logout(){try{await api('POST','/auth/logout')}catch(e){}endSession();location.hash='#/home';await refresh();render();toast('Tizimdan chiqdingiz')}
async function sendLead(e){e.preventDefault();const d=fdata(e.target);try{await api('POST','/leads',{name:(d.name||'').trim(),phone:(d.phone||'').trim(),msg:d.msg||''});e.target.reset();toast('Rahmat! Tez orada bog‘lanamiz 📞')}catch(x){toast(x.message,'err')}}
function forcePwChange(){const u=me();if(!u||!u.mustChange||!$('#modal').classList.contains('hidden'))return;
 openModal('Yangi parol o‘rnating',`<div class="alert warn">Parolingiz administrator tomonidan tiklangan. Xavfsizlik uchun yangi parol o‘rnating.</div><label>Yangi parol</label><input type="password" name="n1" autocomplete="new-password"><label>Takrorlang</label><input type="password" name="n2" autocomplete="new-password">`,
 d=>{if(d.n1!==d.n2){toast('Parollar mos emas','err');return false}return modalAct(()=>api('POST','/auth/change-password',{new:d.n1}),'Parol o‘rnatildi 🔐')})}
async function changePass(e){e.preventDefault();const d=fdata(e.target);if(d.n1!==d.n2)return toast('Parollar mos emas','err');
 const r=await act(()=>api('POST','/auth/change-password',{old:d.old,new:d.n1}),'Parol o‘zgartirildi 🔐');if(r)e.target.reset()}
function saveProfile(e){e.preventDefault();const d=fdata(e.target);act(()=>api('PATCH','/me',{name:d.name.trim(),email:d.email.trim(),phone:d.phone.trim(),telegramChatId:d.tg!==undefined?d.tg.trim():undefined}),'Profil yangilandi')}

/* ===================== ABONEMENTLAR ===================== */
function toggleFreeze(id){const s=DB.subs.find(x=>x.id===id);if(!s)return;
 if(s.frozen)act(()=>api('POST',`/subs/${id}/unfreeze`),r=>`Abonement davom ettirildi (+${r.used} kun)`);
 else act(()=>api('POST',`/subs/${id}/freeze`),`Muzlatildi. Limit: ${freezeLeft(s)} kun — so‘ng avtomatik davom etadi`)}
let PROMO={code:'',pct:0,err:''},promoTimer=null;
function buyCalc(base){const code=val('promo').toUpperCase();clearTimeout(promoTimer);
 const draw=()=>{const u=me(),pct=PROMO.code===code?PROMO.pct:0,price=Math.round(base*(100-pct)/100),bal=$('#useBal')?.checked?Math.min(u.balance||0,price):0;
  $('#pmsg').innerHTML=code?(PROMO.code!==code?`<span class="muted">${trText('Tekshirilmoqda…')}</span>`:PROMO.err?`<span style="color:var(--red)">${esc(trText(PROMO.err))}</span>`:`<span style="color:var(--green)">✓ ${pct}% ${trText('chegirma qo‘llandi')}</span>`):'';
  $('#bsum').innerHTML=`<span>Narx</span><b>${money(base)}</b>${pct?`<span>Promokod (−${pct}%)</span><b>−${money(base-price)}</b>`:''}${bal?`<span>Bonus hamyon</span><b>−${money(bal)}</b>`:''}<span><b>To‘lanadi</b></span><b style="font-size:20px" class="acc">${money(price-bal)}</b>`;trNode($('#bsum'))};
 if(code&&PROMO.code!==code)promoTimer=setTimeout(async()=>{try{const r=await api('POST','/promos/check',{code});PROMO={code,pct:r.percent,err:''}}catch(e){PROMO={code,pct:0,err:e.message}}if($('#bsum'))draw()},350);
 draw()}
function familyModal(sid){const s=DB.subs.find(x=>x.id===sid),p=plan(s.planId);const kids=DB.subs.filter(c=>c.familyOf===sid&&c.status!=='refunded');
 openModal('Oila a’zolari — '+p.name,`<p class="muted small">Bitta to‘lov bilan yana ${p.family} kishi foydalanishi mumkin. Oila a’zosi FitZone’da ro‘yxatdan o‘tgan bo‘lishi kerak.</p>
 ${kids.map(k=>`<div class="li"><div class="row gap nowrap">${ava(user(k.userId)?.name)}<div><b>${esc(user(k.userId)?.name||'—')}</b><div class="xsm muted">${esc(user(k.userId)?.email||'')}</div></div></div><button type="button" class="btn xs danger" onclick="removeFamily('${k.id}','${sid}')">Olib tashlash</button></div>`).join('')||'<p class="muted small sm-mt">Hali hech kim qo‘shilmagan.</p>'}
 ${kids.length<p.family?`<label>Oila a’zosining email manzili</label><input name="email" type="email" placeholder="email@misol.uz">`:'<div class="alert info sm-mt">Barcha o‘rinlar band.</div>'}`,
 kids.length<p.family?d=>modalAct(()=>api('POST',`/subs/${sid}/family`,{email:(d.email||'').trim()}),'Qo‘shildi',()=>familyModal(sid)):null,'Qo‘shish')}
function removeFamily(kid,sid){act(()=>api('DELETE',`/subs/${sid}/family/${kid}`),'Olib tashlandi',()=>familyModal(sid))}
function cancelRequest(sid){const s=DB.subs.find(x=>x.id===sid),p=plan(s.planId);openModal('Abonementni bekor qilish',`<p class="small">“${esc(p.name)}” (${fmtD(s.start)} – ${fmtD(s.end)}). So‘rov administratorga yuboriladi; qaytariladigan summa ishlatilmagan kunlar bo‘yicha hisoblanadi.</p><label>Sabab</label><textarea name="text" rows="3" placeholder="Masalan: boshqa shaharga ko‘chyapman"></textarea>`,
 d=>modalAct(()=>api('POST',`/subs/${sid}/cancel-request`,{text:(d.text||'').trim()}),'So‘rov yuborildi. Javob “Yordam markazi”da bo‘ladi.'),'Yuborish')}
function planForm(id){const p=id?plan(id):{name:'',category:'',type:'Oylik',days:30,price:'',features:'',zones:['gym'],from:'',to:'',freezeMax:7,pt:0,family:0,active:true};const cats=[...new Set(DB.plans.map(x=>x.category))];
 openModal(id?'Abonementni tahrirlash':'Yangi abonement',`<label>Nomi</label><input name="name" value="${esc(p.name)}">
 <div class="f2"><div><label>Yo‘nalish</label><input name="category" list="cats" value="${esc(p.category)}"><datalist id="cats">${cats.map(c=>`<option>${esc(c)}</option>`).join('')}</datalist></div>
 <div><label>Turi</label><select name="type">${TYPES.map(t=>`<option ${t===p.type?'selected':''}>${t}</option>`).join('')}</select></div>
 <div><label>Muddati (kun)</label><input name="days" type="number" min="1" max="730" value="${p.days}"></div><div><label>Narxi (so‘m)</label><input name="price" type="number" min="0" value="${p.price}"></div>
 <div><label>Kirish vaqti (dan)</label><input type="time" name="from" value="${p.from||''}"></div><div><label>Kirish vaqti (gacha)</label><input type="time" name="to" value="${p.to||''}"></div>
 <div><label>Muzlatish limiti (kun)</label><input type="number" name="freezeMax" min="0" max="120" value="${p.freezeMax}"></div><div><label>Shaxsiy seanslar paketi</label><input type="number" name="pt" min="0" max="100" value="${p.pt}"></div>
 <div><label>Oila a’zolari (qo‘shimcha)</label><input type="number" name="family" min="0" max="5" value="${p.family}"></div></div>
 <fieldset style="border:0;margin-top:12px"><legend class="small muted" style="font-weight:700">Ruxsat etilgan zonalar</legend><div class="row gap2 sm-mt">${Object.entries(ZONES).map(([k,v])=>`<label class="chk"><input type="checkbox" name="z_${k}" ${p.zones.includes(k)?'checked':''}> ${v}</label>`).join('')}</div></fieldset>
 <label>Imkoniyatlar (vergul bilan)</label><textarea name="features" rows="3">${esc(p.features)}</textarea><label class="chk mt"><input type="checkbox" name="active" ${p.active?'checked':''}> Faol (a’zolarga ko‘rinadi)</label>`,
 d=>{const body={name:d.name,category:d.category,type:d.type,days:+d.days,price:+d.price,features:d.features||'',zones:Object.keys(ZONES).filter(k=>d['z_'+k]),from:d.from||'',to:d.to||'',freezeMax:+d.freezeMax||0,pt:+d.pt||0,family:+d.family||0,active:!!d.active};
  return modalAct(()=>api(id?'PUT':'POST',id?`/plans/${id}`:'/plans',body),id?'Abonement yangilandi':'Abonement yaratildi')},'Saqlash',true)}
function togglePlan(id){act(()=>api('POST',`/plans/${id}/toggle`),r=>r.active?'Faollashtirildi':'Nofaol qilindi')}
function delPlan(id){confirmBox(`“${esc(plan(id).name)}” abonementini o‘chirasizmi?`,()=>{act(()=>api('DELETE',`/plans/${id}`),'O‘chirildi')})}

/* ===================== DARSLAR ===================== */
function bookClass(cid,d){act(()=>api('POST','/bookings',{classId:cid,date:d}),'Joy band qilindi ✅')}
function cancelBooking(bid){act(()=>api('DELETE',`/bookings/${bid}`),'Band qilish bekor qilindi')}
function joinWait(cid,d){act(()=>api('POST','/waitlist',{classId:cid,date:d}),'Navbatga yozildingiz — joy bo‘shasa avtomatik band qilinadi')}
function leaveWait(cid,d){act(()=>api('DELETE',`/waitlist?classId=${encodeURIComponent(cid)}&date=${d}`),'Navbatdan chiqdingiz')}
function markAtt(bid,st){const b=DB.bookings.find(x=>x.id===bid);if(!b)return;act(()=>api('POST',`/bookings/${bid}/attendance`,{status:st}),null,()=>participants(b.classId,b.date))}
function markAll(cid,d){act(()=>api('POST',`/classes/${cid}/attendance-all`,{date:d}),'Hammasi “keldi” deb belgilandi',()=>participants(cid,d))}
function classForm(id){const c=id?cls(id):{title:'',trainerId:DB.trainers[0]?.id,day:0,time:'18:00',dur:60,cap:12,room:'',zone:'group'};
 openModal(id?'Darsni tahrirlash':'Yangi dars',`<label>Dars nomi</label><input name="title" value="${esc(c.title)}">
 <div class="f2"><div><label>Murabbiy</label><select name="trainerId">${DB.trainers.map(t=>`<option value="${t.id}" ${t.id===c.trainerId?'selected':''}>${esc(t.name)}</option>`).join('')}</select></div>
 <div><label>Kun</label><select name="day">${DAYS.map((d,i)=>`<option value="${i}" ${i===c.day?'selected':''}>${d}</option>`).join('')}</select></div>
 <div><label>Vaqt</label><input type="time" name="time" value="${c.time}"></div><div><label>Davomiyligi (daq)</label><input type="number" name="dur" min="15" max="180" value="${c.dur}"></div>
 <div><label>Sig‘im (kishi)</label><input type="number" name="cap" min="1" max="100" value="${c.cap}"></div><div><label>Xona</label><input name="room" value="${esc(c.room)}"></div>
 <div><label>Zona (qaysi abonement kiradi)</label><select name="zone">${Object.entries(ZONES).map(([k,v])=>`<option value="${k}" ${k===c.zone?'selected':''}>${v}</option>`).join('')}</select></div></div>`,
 d=>modalAct(()=>api(id?'PUT':'POST',id?`/classes/${id}`:'/classes',{title:d.title,trainerId:d.trainerId,day:+d.day,time:d.time,dur:+d.dur,cap:+d.cap,room:d.room,zone:d.zone}),'Saqlandi'))}
function delClass(id){const c=cls(id);confirmBox(`“${esc(c.title)}” darsini o‘chirasizmi? Kelgusi yozilishlar bekor qilinadi (o‘tgan davomat saqlanadi).`,()=>{act(()=>api('DELETE',`/classes/${id}`),'O‘chirildi')})}

/* ===================== MURABBIYLAR VA SEANSLAR ===================== */
function bookTrainer(tid){const t=trainer(tid),u=me();const s=activeSub(u.id);if(!s)return toast('Avval abonement xarid qiling','err');
 openModal(`${t.name} bilan mashg‘ulot`,`<div class="f2"><div><label>Sana</label><input type="date" name="date" id="bd" min="${today()}" max="${addDays(today(),RULES.bookAheadDays)}" value="${addDays(today(),1)}" onchange="fillSlots('${tid}')"></div>
 <div><label>Bo‘sh vaqtlar (60 daq)</label><select name="time" id="bt"></select></div></div>
 ${s.ptLeft?`<label class="chk mt"><input type="checkbox" name="pkg" checked> Abonement paketidan foydalanish (qolgan: ${s.ptLeft})</label>`:`<div class="alert info sm-mt">💵 Seans narxi: <b>${money(t.price||0)}</b> — zalda to‘lanadi</div>`}
 <label>Maqsad / izoh</label><input name="note" placeholder="Masalan: oyoq mashqlari" maxlength="120"><p class="note sm-mt">Murabbiyning guruh darslari va boshqa seanslari bilan kesishadigan vaqtlar ko‘rsatilmaydi.</p>`,
 d=>{if(!d.time){toast('Sana va vaqtni tanlang','err');return false}return modalAct(()=>api('POST','/sessions',{trainerId:tid,date:d.date,time:d.time,note:d.note||'',pkg:!!d.pkg}),'So‘rov yuborildi')},'Band qilish');fillSlots(tid)}
async function fillSlots(tid){const d=val('bd');const sel=$('#bt');if(!sel)return;sel.innerHTML=`<option value="">…</option>`;
 try{const r=await api('GET',`/trainers/${tid}/slots?date=${d}`);sel.innerHTML=r.slots.length?r.slots.map(s=>`<option>${s}</option>`).join(''):`<option value="">${trText('Bo‘sh vaqt yo‘q')}</option>`}catch(e){sel.innerHTML=`<option value="">${esc(e.message)}</option>`}}
function setSession(id,st){act(()=>api('POST',`/sessions/${id}/status`,{status:st}),'Holat yangilandi')}
function trainerForm(id){const t=id?trainer(id):{name:'',spec:'',exp:1,emoji:'💪',bio:'',price:100000,salary:2500000,perClass:45000,commission:35};const acc=id?trainerUser(id):null;
 openModal(id?'Murabbiyni tahrirlash':'Yangi murabbiy',`<label>Ism familiya</label><input name="name" value="${esc(t.name)}"><div class="f2"><div><label>Mutaxassislik</label><input name="spec" value="${esc(t.spec)}"></div><div><label>Tajriba (yil)</label><input type="number" min="0" max="60" name="exp" value="${t.exp}"></div>
 <div><label>Belgi</label><select name="emoji">${['💪','🏋️','🧘','🔥','🏊','🥊','🚴','🤸'].map(e=>`<option ${e===t.emoji?'selected':''}>${e}</option>`).join('')}</select></div><div><label>Seans narxi (so‘m)</label><input type="number" min="0" name="price" value="${t.price||0}"></div>
 <div><label>Oylik maosh (so‘m)</label><input type="number" min="0" name="salary" value="${t.salary||0}"></div><div><label>Har bir dars uchun (so‘m)</label><input type="number" min="0" name="perClass" value="${t.perClass||0}"></div>
 <div><label>Seanslardan ulush (%)</label><input type="number" min="0" max="100" name="commission" value="${t.commission||0}"></div></div><label>Qisqacha ma’lumot</label><textarea name="bio" rows="3">${esc(t.bio||'')}</textarea>
 <fieldset class="acc-box"><legend>🔐 Tizimga kirish hisobi</legend>
 <p class="xsm muted">${acc?'Murabbiy shu email va parol bilan kiradi. Parolni o‘zgartirmaslik uchun parol maydonini bo‘sh qoldiring.':id?'Bu murabbiyning hisobi yo‘q. Email va parol kiritsangiz, hisob yaratiladi.':'Murabbiy ro‘yxatdan o‘tmaydi — shu email va parol bilan darhol tizimga kiradi.'}</p>
 <div class="f2"><div><label>Email (login)</label><input type="email" name="email" autocomplete="off" value="${esc(acc?.email||'')}" placeholder="murabbiy@fit.uz"></div><div><label>Telefon</label><input type="tel" name="phone" value="${esc(acc?.phone||'')}" placeholder="+998 90 123 45 67"></div></div>
 <label>${acc?'Yangi parol':'Parol'}</label><div class="row gap nowrap"><input name="password" id="trPw" autocomplete="new-password" minlength="6" placeholder="${acc?'O‘zgartirmaslik uchun bo‘sh qoldiring':'Kamida 6 belgi'}" style="flex:1"><button type="button" class="btn ghost sm" onclick="$('#trPw').value=genPass()">🎲 Yaratish</button></div>
 <label class="chk sm-mt"><input type="checkbox" name="mustChange"> Birinchi kirishda parolni almashtirishni talab qilish</label></fieldset>`,
 d=>{const email=(d.email||'').trim(),pw=d.password||'';
  if(!id&&(!email||!pw)){toast('Murabbiy tizimga kirishi uchun email va parol kiriting','err');return false}
  if(pw&&pw.length<6){toast('Parol kamida 6 belgidan iborat bo‘lsin','err');return false}
  if(!acc&&email&&!pw){toast('Yangi hisob uchun parol kiriting','err');return false}
  return modalAct(()=>api(id?'PUT':'POST',id?`/trainers/${id}`:'/trainers',{name:d.name,spec:d.spec,exp:+d.exp||0,emoji:d.emoji,bio:d.bio||'',price:+d.price||0,salary:+d.salary||0,perClass:+d.perClass||0,commission:+d.commission||0,
   email,phone:(d.phone||'').trim(),password:pw,mustChange:!!d.mustChange}),'Saqlandi',r=>{if(pw&&r.account)setTimeout(()=>showCreds(r.name,r.account.email,pw),150)})},'Saqlash',true)}
function genPass(){const a='abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789';let s='';const r=crypto.getRandomValues(new Uint32Array(10));r.forEach(x=>s+=a[x%a.length]);return s}
let LAST_CREDS='';
function showCreds(name,email,pw){LAST_CREDS=`FitZone: ${location.origin}\nEmail: ${email}\nParol: ${pw}`;openModal('Murabbiy hisobi tayyor',`<p class="small">${esc(name)} quyidagi ma’lumotlar bilan tizimga kiradi. Ularni murabbiyga bering:</p>
 <div class="kv mt"><span>Sayt</span><b>${esc(location.origin)}</b><span>Email</span><b>${esc(email)}</b><span>Parol</span><b style="font-family:monospace">${esc(pw)}</b></div>
 <button type="button" class="btn sm mt" onclick="copyText(LAST_CREDS)">📋 Nusxa olish</button>
 <p class="note sm-mt">Parol xavfsizlik uchun bazada shifrlangan holda saqlanadi — bu oynani yopgach uni qayta ko‘rib bo‘lmaydi.</p>`,null)}
function delTrainer(id){confirmBox('Murabbiyni o‘chirasizmi?',()=>{act(()=>api('DELETE',`/trainers/${id}`),'O‘chirildi')})}

/* ===================== XABARLAR, SHARHLAR, MUROJAATLAR ===================== */
function readNotif(id){const n=DB.notifications.find(x=>x.id===id),u=me();if(n&&!n.readBy.includes(u.id))act(()=>api('POST',`/notifications/${id}/read`))}
function readAll(){act(()=>api('POST','/notifications/read-all'),'Barchasi o‘qildi')}
function sendNotif(e){e.preventDefault();const d=fdata(e.target);act(()=>api('POST','/notifications',{to:d.to,type:d.type,title:(d.title||'').trim(),text:(d.text||'').trim()}),r=>`Xabar yuborildi 📨 (${r.count==null?'hammaga':r.count+' kishi'})`)}
function delNotif(id){act(()=>api('DELETE',`/notifications/${id}`),'O‘chirildi')}
function submitReview(e){e.preventDefault();const d=fdata(e.target);act(()=>api('POST','/reviews',{trainerId:d.trainerId,rating:+d.rating||5,text:(d.text||'').trim()}),r=>r.updated?'Sharhingiz yangilandi':'Rahmat! Sharhingiz qo‘shildi ⭐')}
function replyReview(id){const r=DB.reviews.find(x=>x.id===id);openModal('Sharhga javob',`<p class="muted small">“${esc(r.text)}”</p><label>Javobingiz</label><textarea name="reply" rows="3" maxlength="300">${esc(r.reply||'')}</textarea>`,d=>modalAct(()=>api('POST',`/reviews/${id}/reply`,{reply:d.reply||''}),'Javob saqlandi'))}
function delReview(id){confirmBox('Sharhni o‘chirasizmi?',()=>{act(()=>api('DELETE',`/reviews/${id}`),'O‘chirildi')})}
function newTicket(){openModal('Yangi murojaat',`<label>Mavzu</label><select name="subject"><option>Abonement va to‘lov</option><option>Dars jadvali</option><option>Murabbiy</option><option>Jihozlar</option><option>Taklif</option><option>Boshqa</option></select><label>Xabar</label><textarea name="text" rows="4" maxlength="1000" placeholder="Muammoni batafsil yozing..."></textarea>`,
 d=>modalAct(()=>api('POST','/tickets',{subject:d.subject,text:(d.text||'').trim()}),'Murojaat yuborildi'),'Yuborish')}
function openTicket(id){const t=DB.tickets.find(x=>x.id===id),u=me();const sub=t.subId&&DB.subs.find(s=>s.id===t.subId);
 openModal(t.subject,`${sub&&isAdmin()?`<div class="alert info">↩️ ${esc(plan(sub.planId)?.name)} · ${fmtD(sub.start)}–${fmtD(sub.end)} · ${badge(sub)} ${sub.status!=='refunded'?`<button type="button" class="btn xs" onclick="refundSub('${sub.id}','${t.id}')">Pulni qaytarish</button>`:''}</div>`:''}
 <div class="chat" role="log">${t.messages.map(m=>`<div class="msg ${m.from===u.id?'me':'them'}"><div class="xsm muted"><b>${esc(user(m.from)?.name||'Administrator')}</b> · ${fmtD(m.at)}</div>${esc(m.text)}</div>`).join('')}</div>
 ${t.status!=='Yopilgan'?`<label>Javob yozish</label><textarea name="text" rows="2" maxlength="1000"></textarea>${isAdmin()?'<label class="chk sm-mt"><input type="checkbox" name="close"> Javobdan so‘ng murojaatni yopish</label>':''}`:'<p class="muted small sm-mt">Bu murojaat yopilgan.</p>'}`,
 t.status==='Yopilgan'?null:d=>modalAct(()=>api('POST',`/tickets/${id}/messages`,{text:(d.text||'').trim(),close:!!d.close}),'Yuborildi'),'Yuborish',true)}
function delLead(id){act(()=>api('DELETE',`/leads/${id}`),'Ariza yopildi')}

/* ===================== SOG'LIQ VA MASHQLAR ===================== */
function addWork(exId){const e=ex(exId);openModal('Rejaga qo‘shish: '+e.name,`<div class="f2"><div><label>Kun</label><select name="day">${DAYS.map((d,i)=>`<option value="${i}" ${i===dow()?'selected':''}>${d}</option>`).join('')}</select></div><div><label>Setlar</label><input type="number" name="sets" min="1" max="20" value="${e.sets}"></div><div><label>Takrorlar</label><input name="reps" value="${e.reps}"></div><div><label>Og‘irlik (kg, ixtiyoriy)</label><input type="number" name="weight" min="0" max="500" step="0.5" value="0"></div></div>`,
 d=>modalAct(()=>api('POST','/workouts',{exId,day:+d.day,sets:+d.sets,reps:d.reps||e.reps,weight:+d.weight||0}),`${DAYS[+d.day]} kuniga qo‘shildi 💪`))}
function delWork(id){act(()=>api('DELETE',`/health-data/workouts/${id}`))}
function logWorkout(){const u=me();const W=DB.workouts.filter(w=>w.userId===u.id&&w.day===dow());if(!W.length)return toast('Bugun uchun reja yo‘q','err');
 openModal('Bugungi natijalar',`<p class="muted small">Haqiqatda bajargan og‘irlik va takrorlarni yozing — natijalar tarixida grafik chiziladi.</p>${W.map((w,i)=>{const e=ex(w.exId);return`<div class="card" style="box-shadow:none;padding:12px;margin-top:10px"><b class="small">${e.icon} ${esc(e.name)}</b><div class="f2"><div><label>Og‘irlik (kg)</label><input type="number" name="w${i}" min="0" max="500" step="0.5" value="${w.weight||0}"></div><div><label>Set × takror</label><input name="r${i}" value="${w.sets}×${esc(w.reps)}"></div></div></div>`}).join('')}`,
 d=>modalAct(()=>api('POST','/wlogs',{items:W.map((w,i)=>({exId:w.exId,sets:w.sets,reps:String(d['r'+i]||'').split('×')[1]||w.reps,weight:Math.max(0,+d['w'+i]||0)}))}),'Ajoyib! Natijalar saqlandi 🔥 +8 ball'),'Saqlash',true)}
function setGoal(){const g=+val('goal');act(()=>api('PATCH','/me',{goal:g}),'Maqsad saqlandi 🎯')}
function addWeight(){act(()=>api('POST','/weights',{date:val('wd'),weight:+val('wv')}),'Saqlandi')}
function delWeight(id){act(()=>api('DELETE',`/health-data/weights/${id}`))}
function addMeasure(){const L=DB.measures.filter(x=>x.userId===me().id).sort((a,b)=>b.date.localeCompare(a.date))[0]||{};
 openModal('Tana o‘lchamlari',`<label>Sana</label><input type="date" name="date" value="${today()}" max="${today()}"><div class="f2">${[['waist','Bel (sm)'],['chest','Ko‘krak (sm)'],['hips','Son (sm)'],['arm','Bilak (sm)'],['fat','Yog‘ foizi (%)']].map(([k,l])=>`<div><label>${l}</label><input type="number" step="0.1" min="0" max="250" name="${k}" value="${L[k]??''}"></div>`).join('')}</div>`,
 d=>{const b={date:d.date};['waist','chest','hips','arm','fat'].forEach(k=>{if(d[k]!=='')b[k]=+d[k]});return modalAct(()=>api('POST','/measures',b),'O‘lchov saqlandi 📏')})}
function delMeasure(id){act(()=>api('DELETE',`/health-data/measures/${id}`))}

/* ===================== HAMYON ===================== */
function redeemGift(e){e.preventDefault();const code=(new FormData(e.target).get('code')||'').trim();act(()=>api('POST','/gifts/redeem',{code}),r=>`+${money(r.amount)} hamyoningizga qo‘shildi 🎉`)}

/* ===================== ADMINISTRATOR ===================== */
function remind(sid){act(()=>api('POST',`/subs/${sid}/remind`),'Eslatma yuborildi')}
function checkIn(uidv){act(()=>api('POST','/checkins',{userId:uidv}),r=>`✅ ${r.name} — kirish qayd etildi`,r=>{if(r.classes.length)setTimeout(()=>toast('📅 Bugun: '+r.classes.join(', ')),600)})}
function subForm(id){const s=id?DB.subs.find(x=>x.id===id):null;const members=DB.users.filter(u=>u.role==='member');const p0=DB.plans.find(p=>p.active)||DB.plans[0];
 const st=s?s.start:today();const o=s||{userId:'',planId:p0?.id,start:st,end:addDays(st,(p0?.days||30)-1),paid:p0?.price||0,pay:'Naqd (qabulxonada)'};
 openModal(id?'A’zolikni tahrirlash':'Yangi a’zolik',`<label>A’zo</label><select name="userId" id="xu" onchange="autoStart()">${members.map(u=>`<option value="${u.id}" ${u.id===o.userId?'selected':''}>${esc(u.name)} — ${u.code}</option>`).join('')}</select>
 <label>Abonement</label><select name="planId" id="xp" onchange="autoEnd(true)">${DB.plans.map(p=>`<option value="${p.id}" ${p.id===o.planId?'selected':''}>${esc(p.name)} (${p.days} kun)</option>`).join('')}</select>
 <div class="f2"><div><label>Boshlanish</label><input type="date" name="start" id="xs" value="${o.start}" onchange="autoEnd(false)"></div><div><label>Tugash</label><input type="date" name="end" id="xe" value="${o.end}"></div>
 <div><label>To‘langan summa (so‘m)</label><input type="number" name="paid" id="xpr" min="0" value="${o.paid??o.price}"></div><div><label>To‘lov usuli</label><select name="pay">${PAYS.map(x=>`<option ${x===o.pay?'selected':''}>${x}</option>`).join('')}</select></div></div><p class="note sm-mt" id="xov"></p>`,
 d=>modalAct(()=>api(id?'PUT':'POST',id?`/subs/${id}`:'/subs',{userId:d.userId,planId:d.planId,start:d.start,end:d.end,paid:+d.paid||0,pay:d.pay}),id?'Yangilandi':'A’zolik qo‘shildi'));if(!id)autoStart()}
function refundSub(sid,ticketId){const s=DB.subs.find(x=>x.id===sid),p=plan(s.planId);const paid=s.paid??s.price;const total=subDays(s);const from=s.start>today()?s.start:today();const rem=Math.max(0,daysBetween(from,s.end)+1);const sug=Math.round(paid*rem/total/1000)*1000;
 openModal('Pulni qaytarish',`<div class="kv"><span>A’zo</span><b>${esc(user(s.userId)?.name)}</b><span>Abonement</span><b>${esc(p?.name)}</b><span>To‘langan</span><b>${money(paid)}</b>${s.balanceUsed?`<span>Bonusdan</span><b>${money(s.balanceUsed)} (hamyonga qaytadi)</b>`:''}<span>Ishlatilmagan kunlar</span><b>${rem} / ${total}</b></div>
 <label>Qaytariladigan summa (so‘m)</label><input type="number" name="amount" min="0" max="${paid}" value="${sug}"><p class="note sm-mt">Taklif: ishlatilmagan kunlarga mutanosib — ${money(sug)}.</p><label>Sabab</label><input name="reason" placeholder="Masalan: mijoz iltimosiga ko‘ra">`,
 d=>modalAct(()=>api('POST',`/subs/${sid}/refund`,{amount:+d.amount||0,reason:d.reason||'',ticketId:ticketId||null}),'Pul qaytarildi va abonement bekor qilindi'),'Qaytarish')}
function delSub(id){confirmBox('Bu a’zolik yozuvini butunlay o‘chirasizmi? (To‘lov tarixidan ham o‘chadi. Odatda “Pulni qaytarish” to‘g‘riroq.)',()=>{act(()=>api('DELETE',`/subs/${id}`),'O‘chirildi')})}
function promoForm(id){const p=id?DB.promos.find(x=>x.id===id):{code:'',percent:10,limit:0,perUser:1,until:'',active:true};
 openModal(id?'Promokodni tahrirlash':'Yangi promokod',`<label>Kod</label><input name="code" value="${esc(p.code)}" placeholder="MASALAN: BAHOR30" style="text-transform:uppercase"><div class="f2"><div><label>Chegirma (%)</label><input type="number" name="percent" min="1" max="90" value="${p.percent}"></div><div><label>Umumiy limit (0 = cheksiz)</label><input type="number" name="limit" min="0" value="${p.limit}"></div><div><label>Bir kishiga necha marta (0 = cheksiz)</label><input type="number" name="perUser" min="0" value="${p.perUser??1}"></div><div><label>Amal qilish muddati</label><input type="date" name="until" value="${p.until||''}"></div></div><label class="chk mt"><input type="checkbox" name="active" ${p.active?'checked':''}> Faol</label>`,
 d=>modalAct(()=>api(id?'PUT':'POST',id?`/promos/${id}`:'/promos',{code:(d.code||'').trim().toUpperCase(),percent:+d.percent,limit:+d.limit||0,perUser:+d.perUser||0,until:d.until||'',active:!!d.active}),'Saqlandi'))}
function togglePromo(id){act(()=>api('POST',`/promos/${id}/toggle`))}
function delPromo(id){confirmBox('Promokodni o‘chirasizmi?',()=>{act(()=>api('DELETE',`/promos/${id}`),'O‘chirildi')})}
function adminGift(){openModal('Sertifikat yaratish',`<label>Summa (so‘m)</label><input type="number" name="amount" min="10000" step="10000" value="100000"><p class="note sm-mt">Bepul (aksiya yoki kompensatsiya) sertifikati. Tushumga qo‘shilmaydi.</p>`,
 d=>modalAct(()=>api('POST','/gifts',{amount:+d.amount}),g=>'Yaratildi: '+g.code),'Yaratish')}
function delGift(id){confirmBox('Ishlatilmagan sertifikatni o‘chirasizmi?',()=>{act(()=>api('DELETE',`/gifts/${id}`),'O‘chirildi')})}
function setEq(id,s){act(()=>api('POST',`/equipment/${id}/status`,{status:s}),'Holat yangilandi')}
function serviceEq(id){act(()=>api('POST',`/equipment/${id}/service`),'Texnik xizmat qayd etildi 🔧')}
function eqForm(id){const e=id?DB.equipment.find(x=>x.id===id):{name:'',category:'Kuch',qty:1,status:'Ishlaydi',service:today()};
 openModal(id?'Jihozni tahrirlash':'Yangi jihoz',`<label>Nomi</label><input name="name" value="${esc(e.name)}"><div class="f2"><div><label>Toifa</label><input name="category" list="ecats" value="${esc(e.category)}"><datalist id="ecats">${[...new Set(DB.equipment.map(x=>x.category))].map(c=>`<option>${esc(c)}</option>`).join('')}</datalist></div><div><label>Soni</label><input type="number" min="1" name="qty" value="${e.qty}"></div>
 <div><label>Holat</label><select name="status">${Object.keys(EQS).map(s=>`<option ${s===e.status?'selected':''}>${s}</option>`).join('')}</select></div><div><label>Oxirgi xizmat</label><input type="date" name="service" max="${today()}" value="${e.service}"></div></div>`,
 d=>modalAct(()=>api(id?'PUT':'POST',id?`/equipment/${id}`:'/equipment',{name:d.name,category:d.category,qty:+d.qty,status:d.status,service:d.service}),'Saqlandi'))}
function delEq(id){confirmBox('Jihozni o‘chirasizmi?',()=>{act(()=>api('DELETE',`/equipment/${id}`),'O‘chirildi')})}
function setRole(id,r){const u=user(id);
 if(r==='trainer'){mAfter=render;openModal('Murabbiy profilini biriktirish',`<p class="muted small">${esc(u.name)} qaysi murabbiy profiliga biriktirilsin?</p><label>Murabbiy</label><select name="tid">${DB.trainers.map(t=>`<option value="${t.id}" ${trainerUser(t.id)?'disabled':''}>${esc(t.name)}${trainerUser(t.id)?' (band)':''}</option>`).join('')}</select>`,
  d=>modalAct(()=>api('POST',`/users/${id}/role`,{role:'trainer',trainerId:d.tid}),'Rol o‘zgartirildi'),'Biriktirish');return}
 act(()=>api('POST',`/users/${id}/role`,{role:r}),'Rol o‘zgartirildi').then(x=>{if(!x)render()})}
function toggleBlock(id){act(()=>api('POST',`/users/${id}/block`),r=>r.blocked?'Foydalanuvchi bloklandi':'Blok olib tashlandi')}
function resetPass(id){const u=user(id);act(()=>api('POST',`/users/${id}/reset-password`),null,r=>openModal('Parol tiklandi',`<p>${esc(u.name)} uchun vaqtinchalik parol:</p><b class="acc mt" style="display:block;font-size:26px;letter-spacing:3px">${esc(r.password)}</b><p class="muted small sm-mt">Foydalanuvchi birinchi kirishda yangi parol o‘rnatishi shart bo‘ladi. Parolni xavfsiz yo‘l bilan yetkazing.</p>`,null))}
function delUser(id){confirmBox(`“${esc(user(id).name)}” va unga tegishli barcha ma’lumotlarni o‘chirasizmi?`,()=>{act(()=>api('DELETE',`/users/${id}`),'O‘chirildi')})}
function userForm(){openModal('Yangi foydalanuvchi',`<label>Ism familiya</label><input name="name"><div class="f2"><div><label>Email</label><input name="email" type="email"></div><div><label>Telefon</label><input name="phone" placeholder="+998 90 123 45 67"></div>
 <div><label>Rol</label><select name="role" onchange="$('#tsel').style.display=this.value==='trainer'?'block':'none'">${Object.entries(ROLES).map(([k,v])=>`<option value="${k}" ${k==='member'?'selected':''}>${v}</option>`).join('')}</select></div><div><label>Vaqtinchalik parol</label><input name="pass" value="${Math.random().toString(36).slice(2,10)}"></div></div>
 <div id="tsel" style="display:none"><label>Murabbiy profili</label><select name="tid">${DB.trainers.filter(t=>!trainerUser(t.id)).map(t=>`<option value="${t.id}">${esc(t.name)}</option>`).join('')||'<option value="">Bo‘sh profil yo‘q</option>'}</select></div><p class="note sm-mt">Foydalanuvchi birinchi kirishda parolni almashtiradi.</p>`,
 d=>modalAct(()=>api('POST','/users',{name:(d.name||'').trim(),email:(d.email||'').trim(),phone:(d.phone||'').trim(),role:d.role,password:d.pass,trainerId:d.role==='trainer'?d.tid:null}),'Foydalanuvchi qo‘shildi'))}
async function exportBackup(){try{const d=await api('GET','/admin/backup');download(`fitzone_zaxira_${today()}.json`,JSON.stringify(d,null,1),'application/json');toast('Zaxira yuklab olindi 💾')}catch(e){toast(e.message,'err')}}
function importBackup(inp){inp.value='';toast('Server rejimida bazani tiklash serverda bajariladi: DEPLOY.md → “Zaxira va tiklash” (pg_restore).','err')}
function resetDemo(){confirmBox('Server bazasi boshlang‘ich demo holatiga qaytariladi. Davom etasizmi?',async()=>{try{await api('POST','/admin/reset-demo');endSession();location.hash='#/login';await refresh();render();toast('Demo ma’lumotlar tiklandi')}catch(e){toast(e.message,'err')}},'Ha, tiklash')}
