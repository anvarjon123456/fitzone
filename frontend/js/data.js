/* =====================================================================
   data.js — ma'lumotlar holati (DB — serverdan kelgan nusxa) va biznes-
   qoidalarning frontend nusxasi (interfeysda oldindan ko'rsatish uchun).
   Haqiqiy tekshiruv serverda: backend/app/rules.py
   ===================================================================== */
const KEY='fitzone_db_v3', SKEY='fitzone_session_v3';
let DB; const F={};

const ARRAYS=['users','plans','trainers','classes','subs','bookings','waitlist','sessions','notifications','reviews','checkins','weights','measures','workouts','wlogs','promos','gifts','equipment','tickets','leads','audit','payRequests'];

/* ---------- Sessiya ("Meni eslab qol") ----------
   Belgilansa — localStorage (7 kun), aks holda sessionStorage (brauzer yopilguncha) */
let SESSION=null;

/* ---------- Selektorlar ---------- */
const me=()=>SESSION?DB.users.find(x=>x.id===SESSION.uid)||null:null;
const role=()=>me()?.role;
const isAdmin=()=>role()==='admin';
const plan=id=>DB.plans.find(x=>x.id===id);
const trainer=id=>DB.trainers.find(x=>x.id===id);
const cls=id=>DB.classes.find(x=>x.id===id);
const user=id=>DB.users.find(x=>x.id===id);
const ex=id=>EXERCISES.find(x=>x.id===id);
const trainerUser=tid=>DB.users.find(u=>u.role==='trainer'&&u.trainerId===tid);
const admins=()=>DB.users.filter(u=>u.role==='admin');

/* ---------- Bildirishnomalar ----------
   Yuboruvchi o'zi uchun xabar avtomatik "o'qilgan" bo'ladi (12-xato tuzatildi) */
function notify(to,title,text,type='🔔',from){const f=from===undefined?(SESSION?.uid||null):from;DB.notifications.push({id:uid(),to,from:f,type,title,text,created:today(),readBy:f?[f]:[]})}
const myNotifs=u=>DB.notifications.filter(n=>n.to===null||n.to===u.id||(n.to==='admins'&&u.role==='admin')).sort((a,b)=>b.created.localeCompare(a.created));
const unreadCount=u=>myNotifs(u).filter(n=>!n.readBy.includes(u.id)).length;

/* ---------- A'zoliklar ---------- */
const liveSubs=id=>DB.subs.filter(s=>s.userId===id&&s.status!=='refunded');
const daysLeft=s=>daysBetween(today(),s.end);
function subOn(id,date){return liveSubs(id).filter(s=>!s.frozen&&s.start<=date&&s.end>=date).sort((a,b)=>b.end.localeCompare(a.end))[0]}
const activeSub=id=>subOn(id,today());
function subStatus(s){if(s.status==='refunded')return['Qaytarilgan','b-red'];if(s.frozen)return['Muzlatilgan','b-blue'];if(s.start>today())return['Kutilmoqda','b-gray'];const d=daysLeft(s);if(d<0)return['Tugagan','b-red'];if(d<=7)return['Tugayapti','b-orange'];return['Faol','b-green']}
/* 4-xato: yangi abonement mavjudlarining eng oxirgisidan keyin boshlanadi */
function nextStart(id){const E=liveSubs(id).map(x=>x.end);(DB.payRequests||[]).filter(r=>r.userId===id&&r.status==='pending'&&r.kind==='sub'&&r.start).forEach(r=>{const p=plan(r.planId);if(p)E.push(addDays(r.start,p.days-1))});
 let s=today();E.sort().forEach(e=>{if(e>=s)s=addDays(e,1)});return s}
const subDays=s=>daysBetween(s.start,s.end)+1;
/* 3-xato: tejash shu yo'nalishdagi oylik narxga nisbatan hisoblanadi */
function savingPct(p){if(p.days<60)return 0;const base=DB.plans.filter(x=>x.type==='Oylik'&&x.category===p.category&&x.active).sort((a,b)=>a.price-b.price)[0]||DB.plans.find(x=>x.id==='p2');if(!base)return 0;const v=Math.round((1-(p.price/p.days*30)/(base.price/base.days*30))*100);return v>=3?v:0}
/* 7-xato: muzlatish limiti */
const freezeLeft=s=>Math.max(0,(plan(s.planId)?.freezeMax||0)-(s.freezeUsed||0));
const canFreeze=s=>!s.frozen&&!s.familyOf&&s.status!=='refunded'&&['Faol','Tugayapti'].includes(subStatus(s)[0])&&freezeLeft(s)>0&&(s.freezeCount||0)<RULES.maxFreezes;
function unfreeze(s,auto){const used=Math.min(Math.max(0,daysBetween(s.frozenAt,today())),freezeLeft(s));s.end=addDays(s.end,used);s.freezeUsed=(s.freezeUsed||0)+used;s.frozen=false;s.frozenAt=null;
 DB.subs.filter(c=>c.familyOf===s.id).forEach(c=>c.end=s.end);
 if(auto)notify(s.userId,'Abonement avtomatik davom ettirildi',`Muzlatish limiti (${plan(s.planId)?.freezeMax} kun) tugadi. Abonement ${fmtD(s.end)} gacha amal qiladi.`,'❄️',null);return used}
/* 6-xato: zona va vaqt oralig'i qoidalari */
const hasZone=(s,z)=>!!s&&(plan(s.planId)?.zones||[]).includes(z);
function inWindow(p,time,dur=0){if(!p||!p.from||!p.to)return true;return toMin(time)>=toMin(p.from)&&toMin(time)+dur<=toMin(p.to)}

/* ---------- Guruh darslari: aniq sana bo'yicha (2-xato, A1) ---------- */
const occDate=(c,w)=>addDays(mondayOf(today()),7*w+c.day);
function nextOcc(c){let d=occDate(c,0);if(isPast(d,c.time))d=addDays(d,7);return d}
const bookedCount=(cid,date)=>DB.bookings.filter(b=>b.classId===cid&&b.date===date).length;
const myBooking=(uidv,cid,date)=>DB.bookings.find(b=>b.userId===uidv&&b.classId===cid&&b.date===date);
function penaltyUntil(uidv){const from=addDays(today(),-RULES.noShowWindow);const ns=DB.bookings.filter(b=>b.userId===uidv&&b.status==='kelmadi'&&b.date>=from).sort((a,b)=>b.date.localeCompare(a.date));
 if(ns.length<RULES.noShowLimit)return null;const until=addDays(ns[0].date,RULES.penaltyDays);return until>=today()?until:null}
function bookError(u,c,date){
 if(isPast(date,c.time))return'Bu dars allaqachon o‘tgan';
 if(daysBetween(today(),date)>RULES.bookAheadDays)return`Faqat ${RULES.bookAheadDays} kun oldindan band qilish mumkin`;
 if(myBooking(u.id,c.id,date))return'Siz allaqachon yozilgansiz';
 const pen=penaltyUntil(u.id);if(pen)return`Jarima: ${fmtD(pen)} gacha band qila olmaysiz (3 marta kelmagansiz)`;
 const s=subOn(u.id,date);if(!s)return`${fmtD(date)} sanasida amal qiladigan abonement yo‘q`;
 if(!hasZone(s,c.zone))return`“${plan(s.planId).name}” abonementi ${ZONES[c.zone].toLowerCase()} uchun amal qilmaydi`;
 if(!inWindow(plan(s.planId),c.time,c.dur))return`Abonementingiz faqat ${plan(s.planId).from}–${plan(s.planId).to} oralig‘ida amal qiladi`;
 if(memberBusy(u.id,date,toMin(c.time),c.dur,c.id))return'Bu vaqtda sizda boshqa mashg‘ulot bor';
 return null}
const minutesUntil=(date,time)=>Math.round((new Date(date+'T'+time+':00')-new Date())/6e4);
const canCancel=b=>{const c=cls(b.classId);return c&&b.status==='band'&&minutesUntil(b.date,c.time)>=RULES.cancelBeforeMin};

/* ---------- Bandlik va kesishish (9-xato) ---------- */
function trainerBusy(tid,date,start,dur,ignoreSes){
 if(DB.sessions.some(s=>s.id!==ignoreSes&&s.trainerId===tid&&s.date===date&&!['Bekor qilingan'].includes(s.status)&&overlap(start,start+dur,toMin(s.time),toMin(s.time)+60)))return true;
 return DB.classes.some(c=>c.trainerId===tid&&c.day===wdOf(date)&&overlap(start,start+dur,toMin(c.time),toMin(c.time)+c.dur))}
function memberBusy(uidv,date,start,dur,ignoreClass){
 if(DB.sessions.some(s=>s.userId===uidv&&s.date===date&&!['Bekor qilingan'].includes(s.status)&&overlap(start,start+dur,toMin(s.time),toMin(s.time)+60)))return true;
 return DB.bookings.some(b=>b.userId===uidv&&b.date===date&&b.classId!==ignoreClass&&(c=>c&&overlap(start,start+dur,toMin(c.time),toMin(c.time)+c.dur))(cls(b.classId)))}
function freeSlots(tid,date,uidv){return SLOTS.filter(s=>!(date===today()&&toMin(s)<=toMin(nowTime()))&&!trainerBusy(tid,date,toMin(s),60)&&!(uidv&&memberBusy(uidv,date,toMin(s),60)))}

/* ---------- Sharh huquqi (11-xato) ---------- */
function canReview(uidv,tid){return DB.sessions.some(s=>s.userId===uidv&&s.trainerId===tid&&s.status==='Yakunlangan')||DB.bookings.some(b=>b.userId===uidv&&b.status==='keldi'&&cls(b.classId)?.trainerId===tid)}
function avgRating(tid){const r=DB.reviews.filter(x=>!tid||x.trainerId===tid);return r.length?r.reduce((a,b)=>a+b.rating,0)/r.length:0}

/* ---------- Promokod (8-xato: har bir foydalanuvchi uchun limit) ---------- */
function promoCheck(code,uidv){code=(code||'').trim().toUpperCase();if(!code)return{p:null};const p=DB.promos.find(x=>x.code===code);
 if(!p||!p.active)return{err:'Promokod topilmadi'};if(p.until&&p.until<today())return{err:'Promokod muddati o‘tgan'};if(p.limit&&p.uses>=p.limit)return{err:'Promokod limiti tugagan'};
 const mine=DB.subs.filter(s=>s.userId===uidv&&s.promo===code).length;if(p.perUser&&mine>=p.perUser)return{err:`Bu promokodni allaqachon ishlatgansiz (${p.perUser} marta ruxsat)`};return{p}}

/* ---------- To'lovlar (abonement, sertifikat, qaytarish) ---------- */
function payments(){const R=[];
 DB.subs.forEach(s=>{if(s.familyOf)return;R.push({id:s.id,kind:'sub',type:'Abonement',date:s.created,userId:s.userId,desc:plan(s.planId)?.name||'—',method:s.pay,promo:s.promo,amount:s.paid??s.price,bonus:s.balanceUsed||0,receipt:s.receipt});
  if(s.status==='refunded'&&s.refund)R.push({id:s.id+'r',kind:'refund',type:'Qaytarish',date:s.refund.date,userId:s.userId,desc:(plan(s.planId)?.name||'')+' — '+(s.refund.reason||''),method:s.pay,promo:'',amount:-s.refund.amount,bonus:0,receipt:s.receipt})});
 DB.gifts.forEach(g=>{if(g.pay!=='Admin')R.push({id:g.id,kind:'gift',type:'Sertifikat',date:g.created,userId:g.buyerId,desc:'Sovg‘a sertifikati '+g.code,method:g.pay,promo:'',amount:g.amount,bonus:0,receipt:g.receipt})});
 return R.sort((a,b)=>b.date.localeCompare(a.date))}

/* ---------- Gamifikatsiya (ball faqat qabulxonadagi kirish uchun — 5-xato) ---------- */
function streak(id){const set=new Set(DB.checkins.filter(c=>c.userId===id).map(c=>c.date));let d=set.has(today())?today():addDays(today(),-1),n=0;while(set.has(d)){n++;d=addDays(d,-1)}return n}
const level=p=>({lv:Math.floor(Math.max(0,p)/150)+1,cur:Math.max(0,p)%150,need:150});
function achievements(id){const c=DB.checkins.filter(x=>x.userId===id).length;return[
 {ic:'👟',n:'Birinchi qadam',d:'Zalga birinchi marta keling',got:c>=1},
 {ic:'📅',n:'Muntazam',d:'10 marta tashrif',got:c>=10},
 {ic:'🦾',n:'Temir iroda',d:'30 marta tashrif',got:c>=30},
 {ic:'🔥',n:'Seriya ×3',d:'3 kun ketma-ket keling',got:streak(id)>=3},
 {ic:'🤝',n:'Jamoa o‘yinchisi',d:'3 ta guruh darsida qatnashing',got:DB.bookings.filter(b=>b.userId===id&&b.status==='keldi').length>=3},
 {ic:'📝',n:'Rejalashtiruvchi',d:'Rejaga 5 ta mashq qo‘shing',got:DB.workouts.filter(w=>w.userId===id).length>=5},
 {ic:'⚖️',n:'Statistik',d:'5 marta vazn o‘lchang',got:DB.weights.filter(w=>w.userId===id).length>=5},
 {ic:'📈',n:'Rekordchi',d:'Mashqda og‘irlikni oshiring',got:prRecords(id).some(r=>r.gain>0)},
 {ic:'⭐',n:'Fikr bildiruvchi',d:'Murabbiyga sharh qoldiring',got:DB.reviews.some(r=>r.userId===id)},
 {ic:'💎',n:'Sodiq mijoz',d:'3 ta abonement xarid qiling',got:DB.subs.filter(s=>s.userId===id&&!s.familyOf).length>=3},
 {ic:'🏅',n:'Murabbiy bilan',d:'Shaxsiy mashg‘ulotni yakunlang',got:DB.sessions.some(s=>s.userId===id&&s.status==='Yakunlangan')},
 {ic:'🤗',n:'Elchi',d:'Do‘stingizni taklif qiling',got:DB.users.some(u=>u.referredBy===id)}]}
/* mashqlar bo'yicha natijalar (A4) */
function exHistory(uidv,exId){return DB.wlogs.filter(w=>w.userId===uidv).sort((a,b)=>a.date.localeCompare(b.date)).map(w=>({date:w.date,it:(w.items||[]).find(i=>i.exId===exId)})).filter(x=>x.it&&x.it.weight>0)}
function prRecords(uidv){const ids=[...new Set(DB.wlogs.filter(w=>w.userId===uidv).flatMap(w=>(w.items||[]).map(i=>i.exId)))];
 return ids.map(id=>{const h=exHistory(uidv,id);if(!h.length)return null;const ws=h.map(x=>+x.it.weight);return{exId:id,first:ws[0],best:Math.max(...ws),last:ws[ws.length-1],gain:Math.max(...ws)-ws[0],n:h.length}}).filter(Boolean)}

/* ---------- Murabbiy maoshi (A6) ---------- */
function payroll(tid,ym){const t=trainer(tid);if(!t)return null;const[y,m]=ym.split('-').map(Number);const dim=new Date(y,m,0).getDate();let held=0;
 for(let d=1;d<=dim;d++){const ds=`${ym}-${String(d).padStart(2,'0')}`;if(ds>today())break;held+=DB.classes.filter(c=>c.trainerId===tid&&c.day===wdOf(ds)).length}
 const ses=DB.sessions.filter(s=>s.trainerId===tid&&s.status==='Yakunlangan'&&s.date.startsWith(ym));const sesRev=ses.length*(t.price||0);
 const bonus=Math.round(sesRev*(t.commission||0)/100);return{held,ses:ses.length,sesRev,base:t.salary||0,classPay:held*(t.perClass||0),bonus,total:(t.salary||0)+held*(t.perClass||0)+bonus}}

/* ---------- Kunlik texnik ishlar ---------- */
