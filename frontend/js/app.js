/* =====================================================================
   app.js — ilovani ishga tushirish: ma'lumotlarni yuklash, sessiyani
   tiklash, router, tarjima kuzatuvchisi va PWA (o'rnatish, offline)
   ===================================================================== */
V.dashboard=()=>({admin:adminDash,trainer:trainerDash,member:memberDash})[role()]();

/* PWA: brauzer o'rnatishni taklif qilganda tugmani ko'rsatamiz */
window.deferredPrompt=null;
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();window.deferredPrompt=e;$$('.install').forEach(b=>b.classList.add('show'))});
window.addEventListener('appinstalled',()=>{window.deferredPrompt=null;$$('.install').forEach(b=>b.classList.remove('show'));toast('Ilova o‘rnatildi 🎉')});
async function installApp(){const p=window.deferredPrompt;if(!p)return toast('O‘rnatish uchun brauzer menyusidan “Ilovani o‘rnatish” / “Bosh ekranga qo‘shish”ni tanlang');p.prompt();await p.userChoice.catch(()=>{});window.deferredPrompt=null}
/* Service worker faqat http(s) orqali ochilganda ishlaydi (file:// da emas) */
if('serviceWorker'in navigator&&/^https?:$/.test(location.protocol)&&!window.FZ_SINGLE_FILE){window.addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(()=>{}))}

/* Ishga tushirish: sozlamalar -> sessiya -> serverdan ma'lumot -> chizish */
(async function boot(){
 load();applyTheme();SESSION=readSession();
 if(trObserver)trObserver.observe(document.body,{childList:true,subtree:true});
 try{await refresh()}catch(e){$('#app').innerHTML=`<div class="auth-form" style="min-height:100vh"><div class="card auth-card"><h1 style="font-size:22px">⚡ FitZone</h1><p class="sm-mt">${esc(e.message)}</p><button class="btn mt" onclick="location.reload()">Qayta urinish</button></div></div>`;return}
 window.addEventListener('hashchange',render);render();
 /* Har daqiqada yangilash (yangi xabarlar, joylar soni) — foydalanuvchi yozayotgan bo'lsa kutadi */
 setInterval(async()=>{if(document.hidden||BUSY||!$('#modal').classList.contains('hidden')||document.activeElement?.matches('input,textarea,select'))return;
  try{const before=unreadCount(me()||{id:''});await refresh();if(me()&&unreadCount(me())!==before)render()}catch(e){}},60000);
})();
