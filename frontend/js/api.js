/* =====================================================================
   api.js — server bilan aloqa (FastAPI backend).
   data.js dagi localStorage funksiyalari shu yerda server versiyasi bilan
   almashtiriladi: ma'lumotlar /api/bootstrap dan keladi (rolga qarab),
   o'zgartirishlar esa actions.js orqali API'ga yuboriladi.
   ===================================================================== */
const API_BASE=(window.FZ_API||'')+'/api';      // boshqa domendagi API uchun: window.FZ_API='https://api.fitzone.uz'
const TKEY='fitzone_token',PKEY='fitzone_prefs';
let TOKEN=null;

/* --- Faqat interfeys sozlamalari brauzerda qoladi (mavzu, rang, til) --- */
function emptyDB(){const o={v:3,loginFails:{},pointsMap:{}};ARRAYS.forEach(k=>o[k]=[]);return o}
function prefs(){try{return JSON.parse(localStorage.getItem(PKEY)||'{}')}catch(e){return{}}}
function load(){DB=Object.assign(emptyDB(),{theme:'dark',accent:'lime',lang:'uz'},prefs())}
function save(){try{localStorage.setItem(PKEY,JSON.stringify({theme:DB.theme,accent:DB.accent,lang:DB.lang}))}catch(e){}}
function log(){}            // harakatlar jurnali endi serverda yoziladi
function housekeeping(){}   // avtomatik ishlar serverda (scheduler.py)

/* --- Sessiya: JWT token. "Meni eslab qol" — localStorage, aks holda sessionStorage --- */
function readSession(){for(const st of[sessionStorage,localStorage]){try{const s=JSON.parse(st.getItem(TKEY)||'null');if(s&&s.exp>Date.now()){TOKEN=s.token;return s}if(s)st.removeItem(TKEY)}catch(e){}}return null}
function startSession(r){const s={uid:r.user.id,token:r.token,exp:r.exp,remember:r.remember};try{(r.remember?localStorage:sessionStorage).setItem(TKEY,JSON.stringify(s))}catch(e){}TOKEN=r.token;SESSION=s}
function endSession(){try{localStorage.removeItem(TKEY);sessionStorage.removeItem(TKEY)}catch(e){}TOKEN=null;SESSION=null}

/* --- So'rov yuborish --- */
async function api(method,path,body){
 let r;try{r=await fetch(API_BASE+path,{method,headers:{'Content-Type':'application/json',...(TOKEN?{Authorization:'Bearer '+TOKEN}:{})},body:body===undefined?undefined:JSON.stringify(body)})}
 catch(e){throw new Error('Serverga ulanib bo‘lmadi. Internet yoki server ishlayotganini tekshiring.')}
 let d=null;try{d=await r.json()}catch(e){}
 if(r.status===401&&TOKEN){endSession();setTimeout(()=>{location.hash='#/login';refresh().then(render)},0)}
 if(!r.ok){const m=d&&d.detail;throw new Error(Array.isArray(m)?m.map(x=>(x.loc||[]).slice(-1)[0]+': '+x.msg).join('; '):(m||'Server xatosi ('+r.status+')'))}
 return d}
/* Server ma'lumotlarini qayta yuklash (interfeys sozlamalari saqlanadi) */
async function refresh(){const p={theme:DB.theme,accent:DB.accent,lang:DB.lang};let d;
 try{d=TOKEN?await api('GET','/bootstrap'):await api('GET','/public')}catch(e){if(TOKEN){endSession();d=await api('GET','/public')}else throw e}
 DB=Object.assign(emptyDB(),d,p)}
/* Amalni bajarish -> ma'lumotlarni yangilash -> qayta chizish -> xabar */
let BUSY=false;
async function act(fn,ok,after){if(BUSY)return null;BUSY=true;document.body.classList.add('busy');
 try{const r=await fn();await refresh();render();if(ok)toast(typeof ok==='function'?ok(r):ok);if(after)after(r);return r}
 catch(e){toast(e.message,'err');return null}finally{BUSY=false;document.body.classList.remove('busy')}}
/* Modal oynadagi forma uchun: xato bo'lsa oyna ochiq qoladi, muvaffaqiyatda render() uni yopadi */
function modalAct(fn,ok,after){act(fn,ok,after);return false}

/* --- Server hisoblaydigan qiymatlar --- */
function points(id){return(DB.pointsMap&&DB.pointsMap[id])||0}
function landingStats(){const t=today();const ps=DB.publicStats||{};const occ=DB.classes.map(c=>({c,d:nextOcc(c)})).sort((a,b)=>(a.d+a.c.time).localeCompare(b.d+b.c.time))[0];
 return{members:ps.members||0,active:ps.active||0,classes:DB.classes.length,trainers:DB.trainers.length,rating:avgRating(),reviews:DB.reviews.length,todayIn:0,week:ps.week||0,occ}}
