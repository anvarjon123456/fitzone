/* =====================================================================
   core.js — umumiy yordamchi funksiyalar va konstantalar
   (sana bilan ishlash, formatlash, SHA-256 xeshlash, mashqlar ro'yxati)
   ===================================================================== */
'use strict';
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const uid=()=>Math.random().toString(36).slice(2,10);

/* ---------- Sana va vaqt (mahalliy vaqt zonasi bo'yicha) ---------- */
const iso=d=>new Date(d.getTime()-d.getTimezoneOffset()*6e4).toISOString().slice(0,10);
const today=()=>iso(new Date());
const nowTime=()=>{const d=new Date();return String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0')};
const addDays=(s,n)=>{const d=new Date(s+'T00:00:00');d.setDate(d.getDate()+n);return iso(d)};
const daysBetween=(a,b)=>Math.round((new Date(b+'T00:00:00')-new Date(a+'T00:00:00'))/864e5);
const wdOf=s=>(new Date(s+'T00:00:00').getDay()+6)%7;          // 0 = Dushanba
const dow=()=>wdOf(today());
const mondayOf=s=>addDays(s,-wdOf(s));
const toMin=t=>{const[h,m]=String(t||'0:0').split(':').map(Number);return h*60+(m||0)};
const fromMin=m=>String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0');
const overlap=(a1,a2,b1,b2)=>a1<b2&&b1<a2;                      // [a1,a2) va [b1,b2) kesishadimi
const isPast=(date,time)=>date<today()||(date===today()&&toMin(time)<=toMin(nowTime()));
const fmtD=d=>d?String(d).slice(0,10).split('-').reverse().join('.'):'—';
const num=n=>Math.round(n||0).toString().replace(/\B(?=(\d{3})+(?!\d))/g,' ');
const money=n=>num(n)+' so‘m';
const short=n=>n>=1e6?(n/1e6).toFixed(1)+'M':n>=1e3?Math.round(n/1e3)+'K':String(Math.round(n));
const initials=n=>String(n||'?').split(' ').map(x=>x[0]).slice(0,2).join('').toUpperCase();
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));

/* ---------- SHA-256 (sof JavaScript, sinxron) ----------
   Parollar "tuz" (salt) bilan xeshlanadi. Eslatma: to'liq xavfsizlik
   faqat server (backend) tomonida ta'minlanadi. */
function sha256(ascii){
 const rr=(v,a)=>(v>>>a)|(v<<(32-a));const mp=Math.pow,maxWord=mp(2,32);let result='',words=[];
 const str=unescape(encodeURIComponent(ascii));const bitLen=str.length*8;
 const hash=sha256.h=sha256.h||[],k=sha256.k=sha256.k||[];let pl=k.length;const isC={};
 for(let c=2;pl<64;c++){if(!isC[c]){for(let i=0;i<313;i+=c)isC[i]=c;hash[pl]=(mp(c,.5)*maxWord)|0;k[pl++]=(mp(c,1/3)*maxWord)|0}}
 let s=str+'\x80';while(s.length%64-56)s+='\x00';
 for(let i=0;i<s.length;i++){const j=s.charCodeAt(i);words[i>>2]|=j<<((3-i)%4)*8}
 words[words.length]=((bitLen/maxWord)|0);words[words.length]=bitLen;
 let H=hash.slice(0,8);
 for(let j=0;j<words.length;){const w=words.slice(j,j+=16),old=H;H=H.slice(0,8);
  for(let i=0;i<64;i++){const w15=w[i-15],w2=w[i-2],a=H[0],e=H[4];
   const t1=H[7]+(rr(e,6)^rr(e,11)^rr(e,25))+((e&H[5])^((~e)&H[6]))+k[i]+(w[i]=(i<16)?w[i]:(w[i-16]+(rr(w15,7)^rr(w15,18)^(w15>>>3))+w[i-7]+(rr(w2,17)^rr(w2,19)^(w2>>>10)))|0);
   const t2=(rr(a,2)^rr(a,13)^rr(a,22))+((a&H[1])^(a&H[2])^(H[1]&H[2]));H=[(t1+t2)|0].concat(H);H[4]=(H[4]+t1)|0;H.length=8}
  for(let i=0;i<8;i++)H[i]=(H[i]+old[i])|0}
 for(let i=0;i<8;i++)for(let j=3;j+1;j--){const b=(H[i]>>(j*8))&255;result+=((b<16)?0:'')+b.toString(16)}
 return result}
const newSalt=()=>uid()+uid();
const hashPw=(pw,salt)=>sha256(salt+':'+pw);

/* ---------- Konstantalar ---------- */
const DAYS=['Dushanba','Seshanba','Chorshanba','Payshanba','Juma','Shanba','Yakshanba'];
const MONTHS=['Yan','Fev','Mar','Apr','May','Iyn','Iyl','Avg','Sen','Okt','Noy','Dek'];
const MONTHS_FULL=['Yanvar','Fevral','Mart','Aprel','May','Iyun','Iyul','Avgust','Sentabr','Oktabr','Noyabr','Dekabr'];
const TYPES=['Kunlik','Oylik','Choraklik','Yillik'];
const SLOTS=['07:00','08:00','09:00','10:00','11:00','12:00','14:00','15:00','16:00','17:00','18:00','19:00','20:00','21:00'];
const PAYS=['Naqd (qabulxonada)','Karta terminali (qabulxonada)','Bank o‘tkazmasi'];
const ROLES={admin:'Administrator',trainer:'Murabbiy',member:'A’zo'};
const ZONES={gym:'Trenajyor zali',group:'Guruh darslari',pool:'Basseyn'};
const RULES={noShowLimit:3,noShowWindow:30,penaltyDays:7,cancelBeforeMin:60,bookAheadDays:14,maxFreezes:2,referBonusNew:20000,referBonusOld:30000,loginMaxFails:5,lockMin:5,sessionDays:7};
const QUOTES=['Bugungi og‘riq — ertangi kuch.','Natija harakat qilganlarga keladi.','Har bir mashg‘ulot — o‘zingizga sarmoya.','Tanangiz hamma narsaga qodir — ongingizni ishontiring.','Kichik qadamlar — katta o‘zgarishlar.','Bahona emas, natija tanlang!','Eng yaxshi loyiha — sog‘lom tanangiz.','Charchaganingizda emas, tugatganingizda to‘xtang.'];
const ACCENTS={lime:{c:'#c6ff3d',rgb:'198,255,61',ink:'#0b1000',dk:'#4d7c0f',n:'Laym'},orange:{c:'#ff7a3d',rgb:'255,122,61',ink:'#1a0800',dk:'#c2410c',n:'Olov'},cyan:{c:'#22d3ee',rgb:'34,211,238',ink:'#03222b',dk:'#0e7490',n:'Okean'},violet:{c:'#a78bfa',rgb:'167,139,250',ink:'#140a2e',dk:'#6d28d9',n:'Binafsha'},pink:{c:'#f472b6',rgb:'244,114,182',ink:'#2a0517',dk:'#be185d',n:'Pushti'}};
const EXERCISES=[
 {id:'e1',name:'Shtanga bilan o‘tirib-turish (Squat)',muscle:'Oyoq',level:'O‘rta',equip:'Shtanga',sets:4,reps:'8–10',icon:'🦵',desc:'Oyoqlar yelka kengligida, orqa tekis, son polga parallel bo‘lguncha cho‘kiladi.'},
 {id:'e2',name:'Leg press',muscle:'Oyoq',level:'Boshlang‘ich',equip:'Trenajyor',sets:3,reps:'12',icon:'🦵',desc:'Platformani tizzalarni to‘liq qotirmasdan itaring.'},
 {id:'e3',name:'Rumin tortishi',muscle:'Oyoq',level:'O‘rta',equip:'Shtanga',sets:3,reps:'10',icon:'🦵',desc:'Son orqa mushaklari uchun. Orqani bukmasdan oldinga egiling.'},
 {id:'e4',name:'Shtanga jim (Bench press)',muscle:'Ko‘krak',level:'O‘rta',equip:'Shtanga',sets:4,reps:'8–10',icon:'🏋️',desc:'Skameykada yotib, shtangani ko‘krakka tushirib, yuqoriga itaring.'},
 {id:'e5',name:'Gantel bilan qiya jim',muscle:'Ko‘krak',level:'O‘rta',equip:'Gantel',sets:3,reps:'10–12',icon:'🏋️',desc:'Skameyka 30° burchakda. Ko‘krakning yuqori qismi uchun.'},
 {id:'e6',name:'Otjimaniya',muscle:'Ko‘krak',level:'Boshlang‘ich',equip:'Jihozsiz',sets:3,reps:'15',icon:'🤸',desc:'Tana to‘g‘ri chiziqda, ko‘krak polga yaqinlashguncha tushiring.'},
 {id:'e7',name:'Turnikda tortilish',muscle:'Orqa',level:'O‘rta',equip:'Turnik',sets:4,reps:'6–10',icon:'🧗',desc:'Iyak turnikdan oshguncha tortiling, sekin tushing.'},
 {id:'e8',name:'Yuqori blok tortishi',muscle:'Orqa',level:'Boshlang‘ich',equip:'Trenajyor',sets:3,reps:'12',icon:'🧗',desc:'Dastakni ko‘krakning yuqori qismiga torting.'},
 {id:'e9',name:'Shtanga bilan egilib tortish',muscle:'Orqa',level:'Yuqori',equip:'Shtanga',sets:4,reps:'8',icon:'🧗',desc:'Egilgan holda shtangani qoringa torting.'},
 {id:'e10',name:'O‘tirib gantel ko‘tarish',muscle:'Yelka',level:'O‘rta',equip:'Gantel',sets:3,reps:'10',icon:'💪',desc:'Gantellarni bosh ustiga ko‘taring.'},
 {id:'e11',name:'Yonga gantel ko‘tarish',muscle:'Yelka',level:'Boshlang‘ich',equip:'Gantel',sets:3,reps:'15',icon:'💪',desc:'Qo‘llarni yelka balandligigacha yon tomonga ko‘taring.'},
 {id:'e12',name:'Biseps uchun bukish',muscle:'Qo‘l',level:'Boshlang‘ich',equip:'Gantel',sets:3,reps:'12',icon:'💪',desc:'Tirsaklar tanaga yopishgan holda gantelni ko‘taring.'},
 {id:'e13',name:'Triseps uchun brus',muscle:'Qo‘l',level:'O‘rta',equip:'Brus',sets:3,reps:'10',icon:'💪',desc:'Brusda tirsaklarni 90° gacha bukib tushing.'},
 {id:'e14',name:'Planka',muscle:'Press',level:'Boshlang‘ich',equip:'Jihozsiz',sets:3,reps:'60 son',icon:'🧘',desc:'Tana to‘g‘ri, qorin mushaklari tarang holatda turing.'},
 {id:'e15',name:'Osilib oyoq ko‘tarish',muscle:'Press',level:'Yuqori',equip:'Turnik',sets:3,reps:'12',icon:'🧘',desc:'Turnikda osilib, oyoqlarni to‘g‘ri burchakkacha ko‘taring.'},
 {id:'e16',name:'Yugurish yo‘lakchasi',muscle:'Kardio',level:'Boshlang‘ich',equip:'Trenajyor',sets:1,reps:'20 daq',icon:'🏃',desc:'O‘rtacha tezlikda, yurak urishi 120–150 oralig‘ida.'},
 {id:'e17',name:'Velotrenajyor intervallari',muscle:'Kardio',level:'O‘rta',equip:'Trenajyor',sets:8,reps:'30/30 son',icon:'🚴',desc:'30 soniya tez, 30 soniya sekin.'},
 {id:'e18',name:'Burpi',muscle:'Kardio',level:'Yuqori',equip:'Jihozsiz',sets:4,reps:'12',icon:'🔥',desc:'O‘tirish, planka, otjimaniya va sakrash ketma-ket.'}
];
