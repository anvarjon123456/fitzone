/* FitZone service worker — ilova qobig'ini keshlaydi, internetsiz ham ochiladi */
const CACHE='fitzone-v3.3.0';
const SHELL=['./','./index.html','./manifest.webmanifest','./css/style.css','./icons/icon.svg','./icons/icon-192.png','./icons/icon-512.png',
 './js/vendor/qrcode.min.js','./js/core.js','./js/i18n.js','./js/data.js','./js/ui.js','./js/pages-public.js','./js/pages-member.js','./js/pages-common.js','./js/pages-admin.js','./js/api.js','./js/actions.js','./js/payreq.js','./js/app.js'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);
 if(u.pathname.startsWith('/api/')||u.pathname.startsWith('/docs'))return; // API — har doim serverdan (keshlanmaydi)
 if(u.origin===location.origin){ // o'z fayllarimiz: avval keshdan, fonda yangilash
  e.respondWith(caches.match(r).then(hit=>{const net=fetch(r).then(res=>{if(res.ok)caches.open(CACHE).then(c=>c.put(r,res.clone()));return res}).catch(()=>hit||caches.match('./index.html'));return hit||net}));
 }else if(/fonts\.(googleapis|gstatic)\.com|cdn\.jsdelivr\.net/.test(u.host)){ // shriftlar va CDN: keshlab qo'yamiz
  e.respondWith(caches.match(r).then(hit=>hit||fetch(r).then(res=>{const cp=res.clone();caches.open(CACHE).then(c=>c.put(r,cp));return res}).catch(()=>hit)));
 }});
