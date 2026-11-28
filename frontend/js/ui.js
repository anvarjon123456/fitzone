/* =====================================================================
   ui.js — interfeys komponentlari: toast, modal (fokus tuzog'i bilan),
   saralanadigan/sahifalanadigan jadval, grafiklar, QR-kod, mavzu va til,
   a11y yordamchilari, Ctrl+K paneli, router va asosiy layout
   ===================================================================== */

/* ---------- Kichik HTML yordamchilari ---------- */
const val=id=>{const el=document.getElementById(id);return el?(el.type==='checkbox'?el.checked:String(el.value).trim()):''};
const empty=t=>`<div class="empty"><span aria-hidden="true">🗂️</span><p>${t}</p></div>`;
const head=(t,s,a='')=>`<div class="page-head"><div><h1>${t}</h1><p class="muted">${s}</p></div><div class="row gap">${a}</div></div>`;
const tile=(ic,v,l,sub='')=>`<div class="card tile"><div class="ic" aria-hidden="true">${ic}</div><div><b ${typeof v==='number'?`data-count="${v}"`:''}>${typeof v==='number'?0:v}</b><span class="muted small">${l}</span>${sub?`<div class="xsm muted">${sub}</div>`:''}</div></div>`;
const ava=(n,s=36)=>`<div class="avatar" aria-hidden="true" style="width:${s}px;height:${s}px;font-size:${Math.round(s/2.8)}px">${esc(initials(n))}</div>`;
const stars=n=>`<span class="stars" role="img" aria-label="${(+n||0).toFixed(1)} / 5">${'★'.repeat(Math.round(n))}${'☆'.repeat(5-Math.round(n))}</span>`;
const badge=s=>{const[t,c]=subStatus(s);return`<span class="badge ${c}">${t}</span>`};
const sesBadge=s=>`<span class="badge ${{'Tasdiqlangan':'b-green','Kutilmoqda':'b-orange','Bekor qilingan':'b-red','Yakunlangan':'b-gray'}[s]||'b-gray'}">${s}</span>`;
const bkBadge=s=>`<span class="badge ${{band:'b-blue',keldi:'b-green',kelmadi:'b-red'}[s]}">${{band:'Band',keldi:'Keldi',kelmadi:'Kelmadi'}[s]}</span>`;
const main=h=>{$('#main').innerHTML=`<div class="page">${h}</div>`};

/* ---------- Toast ---------- */
function toast(msg,type='ok'){const d=document.createElement('div');d.className='toast '+type;d.setAttribute('role',type==='err'?'alert':'status');d.textContent=trText(msg);$('#toasts').appendChild(d);setTimeout(()=>d.classList.add('out'),2900);setTimeout(()=>d.remove(),3300)}

/* ---------- Modal: role=dialog, fokus tuzog'i, fokusni qaytarish ---------- */
let mSave=null,mAfter=null,mPrevFocus=null;
function openModal(title,body,onSave,okText='Saqlash',wide=false){
 if($('#modal').classList.contains('hidden'))mPrevFocus=document.activeElement;
 $('#mTitle').textContent=title;$('#mBox').style.maxWidth=wide?'760px':'560px';
 $('#mBody').innerHTML=`<form id="mForm" novalidate>${body}<div class="m-actions"><button type="button" class="btn ghost" onclick="closeModal()">${onSave?'Bekor qilish':'Yopish'}</button>${onSave?`<button class="btn" type="submit">${okText}</button>`:''}</div></form>`;
 mSave=onSave;$('#modal').classList.remove('hidden');
 $('#mForm').onsubmit=e=>{e.preventDefault();if(!mSave)return;const data=Object.fromEntries(new FormData(e.target));if(mSave(data,e.target)!==false)closeModal()};
 a11yFix($('#mBody'));trNode($('#modal'));
 const f=$('#mForm input:not([type=hidden]):not([type=date]),#mForm select,#mForm textarea')||$('#mBox .icon-btn');setTimeout(()=>f&&f.focus(),40)}
function closeModal(){const was=!$('#modal').classList.contains('hidden');$('#modal').classList.add('hidden');mSave=null;
 if(was&&mPrevFocus&&document.contains(mPrevFocus))try{mPrevFocus.focus()}catch(e){}
 if(typeof stopScan==='function')stopScan();
 if(mAfter){const f=mAfter;mAfter=null;f()}}
function confirmBox(text,fn,ok='Ha, o‘chirish'){openModal('Tasdiqlang',`<p>${text}</p>`,()=>{fn()},ok)}
document.addEventListener('keydown',e=>{
 if(e.key==='Tab'&&!$('#modal').classList.contains('hidden')){const f=[...$('#mBox').querySelectorAll('button,input,select,textarea,a[href],[tabindex="0"]')].filter(x=>!x.disabled&&x.offsetParent!==null);if(!f.length)return;
  if(e.shiftKey&&document.activeElement===f[0]){e.preventDefault();f[f.length-1].focus()}else if(!e.shiftKey&&document.activeElement===f[f.length-1]){e.preventDefault();f[0].focus()}}
 if(e.key==='Escape'&&!$('#modal').classList.contains('hidden'))closeModal();
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();palette()}
 // role="button" bo'lgan div/span'lar klaviaturadan ishlaydi
 if((e.key==='Enter'||e.key===' ')&&e.target.matches&&e.target.matches('[role=button]:not(button)')){e.preventDefault();e.target.click()}});

/* ---------- Filtrlar va tablar ---------- */
function bindFilters(ids,fn){ids.forEach(id=>{const el=document.getElementById(id);if(!el)return;if(F[id]!==undefined){if(el.type==='checkbox')el.checked=F[id];else el.value=F[id]}
 const h=()=>{F[id]=el.type==='checkbox'?el.checked:el.value;Object.values(TB).forEach(t=>t.p=0);fn()};el.addEventListener('input',h);el.addEventListener('change',h)})}
function resetFilters(ids){ids.forEach(i=>delete F[i]);render()}
function setTab(k,v){F[k]=v;render()}
const tabs=(k,list,def)=>{const cur=F[k]??def;return`<div class="tabs" role="tablist">${list.map(([v,t])=>`<button role="tab" aria-selected="${cur===v}" class="${cur===v?'on':''}" onclick="setTab('${k}','${v}')">${t}</button>`).join('')}</div>`};

/* ---------- Jadval: ustun bo'yicha saralash va sahifalash (B10) ----------
   cols: [{h:'Sarlavha', r:row=>html, sv:row=>saralash qiymati (ixtiyoriy)}] */
const TB={};
function table(key,cols,rows,opt={}){
 const st=TB[key]=TB[key]||{s:opt.sort??null,d:opt.dir??1,p:0};st.redraw=opt.redraw||render;const per=opt.per||10;
 let R=[...rows];if(st.s!=null&&cols[st.s]?.sv){const c=cols[st.s];R.sort((a,b)=>{const x=c.sv(a),y=c.sv(b);return(typeof x==='number'&&typeof y==='number'?x-y:String(x).localeCompare(String(y)))*st.d})}
 if(!R.length)return empty(opt.empty||'Ma’lumot topilmadi');
 const pages=Math.ceil(R.length/per);st.p=clamp(st.p,0,pages-1);const P=R.slice(st.p*per,(st.p+1)*per);
 const pg=[];for(let i=0;i<pages;i++)if(i===0||i===pages-1||Math.abs(i-st.p)<=1)pg.push(i);else if(pg[pg.length-1]!=='…')pg.push('…');
 return`<div class="table-wrap"><table><thead><tr>${cols.map((c,i)=>c.sv?`<th class="sortable" tabindex="0" role="button" ${st.s===i?`aria-sort="${st.d>0?'ascending':'descending'}"`:''} onclick="tbSort('${key}',${i})">${c.h}<span class="si" aria-hidden="true">${st.s===i?(st.d>0?'▲':'▼'):'↕'}</span></th>`:`<th>${c.h}</th>`).join('')}</tr></thead>
 <tbody>${P.map(r=>`<tr>${cols.map(c=>`<td>${c.r(r)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
 ${pages>1?`<div class="pager"><span class="muted small">${st.p*per+1}–${Math.min(R.length,(st.p+1)*per)} / ${R.length}</span><div class="pg"><button aria-label="Oldingi sahifa" ${st.p===0?'disabled':''} onclick="tbPage('${key}',${st.p-1})">‹</button>${pg.map(i=>i==='…'?'<span class="muted">…</span>':`<button class="${i===st.p?'on':''}" ${i===st.p?'aria-current="page"':''} onclick="tbPage('${key}',${i})">${i+1}</button>`).join('')}<button aria-label="Keyingi sahifa" ${st.p===pages-1?'disabled':''} onclick="tbPage('${key}',${st.p+1})">›</button></div></div>`:''}`}
function tbSort(k,i){const s=TB[k];if(s.s===i)s.d*=-1;else{s.s=i;s.d=1}s.p=0;s.redraw()}
function tbPage(k,p){TB[k].p=p;TB[k].redraw()}

/* ---------- Fayl yuklab olish ---------- */
function download(name,text,type){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type}));a.download=name;document.body.appendChild(a);a.click();a.remove()}
function csv(name,rows){download(name,'﻿'+rows.map(r=>r.map(v=>`"${String(v??'').replace(/"/g,'""')}"`).join(';')).join('\n'),'text/csv;charset=utf-8');toast('CSV fayl yuklab olindi')}
function printHtml(html){$('#printZone').innerHTML=html;window.print()}

/* ---------- Grafiklar ---------- */
function bars(data,label){const mx=Math.max(1,...data.map(d=>d.value));return`<div class="bars" role="img" aria-label="${esc(label||'Ustunli grafik')}: ${data.map(d=>d.label+' '+(d.text??d.value)).join(', ')}">${data.map(d=>`<div class="bar-col"><div class="bar-area"><div class="bar-val">${d.text??d.value}</div><div class="bar" style="height:${d.value/mx*82}%"></div></div><div class="bar-lbl">${esc(d.label)}</div></div>`).join('')}</div>`}
function hbars(data){const mx=Math.max(1,...data.map(d=>d.max??d.value));return data.map(d=>`<div class="hb"><div class="hb-top"><span>${esc(d.label)}</span><b>${d.text??d.value}</b></div><div class="hb-track"><div class="hb-fill" style="width:${clamp(d.value/(d.max??mx)*100,0,100)}%"></div></div></div>`).join('')||empty('Ma’lumot yo‘q')}
function donut(data){const tot=data.reduce((a,d)=>a+d.value,0)||1;const cols=['var(--acc)','var(--a2)','var(--blue)','var(--violet)','var(--green)','var(--orange)'];let acc=0;const R=60,C=2*Math.PI*R;
 return`<div class="donut"><svg viewBox="0 0 160 160" width="150" height="150" role="img" aria-label="${data.map(d=>d.label+' '+Math.round(d.value/tot*100)+'%').join(', ')}"><circle cx="80" cy="80" r="${R}" fill="none" stroke="var(--card2)" stroke-width="22"/>${data.map((d,i)=>{const len=d.value/tot*C;const s=`<circle cx="80" cy="80" r="${R}" fill="none" stroke="${cols[i%6]}" stroke-width="22" stroke-dasharray="${len} ${C-len}" stroke-dashoffset="${-acc}" transform="rotate(-90 80 80)"/>`;acc+=len;return s}).join('')}<text x="80" y="78" text-anchor="middle" fill="var(--text)" font-size="20" font-weight="800">${short(tot)}</text><text x="80" y="96" text-anchor="middle" fill="var(--muted)" font-size="11">jami</text></svg>
 <div class="legend">${data.map((d,i)=>`<div><i style="background:${cols[i%6]}"></i>${esc(d.label)} — <b>${Math.round(d.value/tot*100)}%</b></div>`).join('')}</div></div>`}
function lineChart(pts,unit=''){if(pts.length<2)return empty('Grafik uchun kamida 2 ta o‘lchov kerak');const W=600,Hh=210,P=32;const vs=pts.map(p=>p.value);const mn=Math.min(...vs)-1,mx=Math.max(...vs)+1;const x=i=>P+i*(W-2*P)/(pts.length-1),y=v=>Hh-P-(v-mn)/(mx-mn)*(Hh-2*P-10);const d=pts.map((p,i)=>`${i?'L':'M'}${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join(' ');const gid='lg'+uid();
 return`<svg viewBox="0 0 ${W} ${Hh}" class="line-chart" role="img" aria-label="${pts.map(p=>p.label+': '+p.value+unit).join(', ')}"><defs><linearGradient id="${gid}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" style="stop-color:rgb(var(--acc-rgb));stop-opacity:.3"/><stop offset="1" style="stop-color:rgb(var(--acc-rgb));stop-opacity:0"/></linearGradient></defs><path d="${d} L${x(pts.length-1)},${Hh-P} L${x(0)},${Hh-P} Z" fill="url(#${gid})"/><path d="${d}" class="ln"/>${pts.map((p,i)=>`<circle cx="${x(i)}" cy="${y(p.value)}" r="5" class="dot"/><text x="${x(i)}" y="${y(p.value)-12}" text-anchor="middle" class="t">${p.value}</text><text x="${x(i)}" y="${Hh-8}" text-anchor="middle" class="t2">${p.label}</text>`).join('')}</svg>`}
function starPicker(name,v=5){return`<div class="stars-pick" role="radiogroup" aria-label="Baho">${[1,2,3,4,5].map(i=>`<span role="radio" tabindex="0" aria-checked="${i===v}" aria-label="${i} yulduz" data-v="${i}" class="${i<=v?'on':''}">★</span>`).join('')}<input type="hidden" name="${name}" value="${v}"></div>`}
document.addEventListener('click',e=>{const s=e.target.closest('.stars-pick span');if(!s)return;const box=s.parentElement,v=+s.dataset.v;box.querySelector('input').value=v;box.querySelectorAll('span').forEach(x=>{x.classList.toggle('on',+x.dataset.v<=v);x.setAttribute('aria-checked',+x.dataset.v===v)})});

/* ---------- Haqiqiy QR-kod (16-xato) — qrcode-generator kutubxonasi ---------- */
function qrSvg(text,cls='qr'){try{const q=qrcode(0,'M');q.addData(text);q.make();const n=q.getModuleCount();let p='';
 for(let r=0;r<n;r++)for(let c=0;c<n;c++)if(q.isDark(r,c))p+=`M${c},${r}h1v1h-1z`;
 return`<svg viewBox="-2 -2 ${n+4} ${n+4}" class="${cls}" role="img" aria-label="QR-kod: ${esc(text)}" shape-rendering="crispEdges"><rect x="-2" y="-2" width="${n+4}" height="${n+4}" fill="#fff" rx="1.5"/><path d="${p}" fill="#0b0f17"/></svg>`}
 catch(e){return`<div class="${cls}" style="display:grid;place-items:center;background:#fff;color:#000;font-weight:800">${esc(text)}</div>`}}

/* ---------- Animatsiyali hisoblagichlar ---------- */
function animateCounters(){const reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
 $$('[data-count]').forEach(el=>{const t=+el.dataset.count;if(reduce||!window.requestAnimationFrame||!t){el.textContent=num(t);return}const st=performance.now();const step=n=>{const p=Math.min(1,(n-st)/800);el.textContent=num(t*(1-Math.pow(1-p,3)));if(p<1)requestAnimationFrame(step)};requestAnimationFrame(step)})}

/* ---------- Mavzu, rang va til ---------- */
function applyTheme(){const r=document.documentElement;r.dataset.theme=DB.theme||'dark';r.lang=DB.lang==='ru'?'ru':'uz';const a=ACCENTS[DB.accent]||ACCENTS.lime,light=DB.theme==='light';
 r.style.setProperty('--acc',light?a.dk:a.c);r.style.setProperty('--acc-rgb',a.rgb);r.style.setProperty('--ink',light?'#fff':a.ink);
 const m=document.querySelector('meta[name=theme-color]');if(m)m.content=light?'#f3f5f9':'#0a0e15'}
function toggleTheme(){DB.theme=DB.theme==='light'?'dark':'light';save();applyTheme()}
function setAccent(k){DB.accent=k;save();applyTheme();$$('.swatch').forEach(s=>{s.classList.toggle('on',s.dataset.k===k);s.setAttribute('aria-pressed',s.dataset.k===k)})}
function setLang(l){DB.lang=l;save();render()}
const langSwitch=()=>`<div class="lang" role="group" aria-label="Til / Язык"><button class="${DB.lang!=='ru'?'on':''}" aria-pressed="${DB.lang!=='ru'}" onclick="setLang('uz')">UZ</button><button class="${DB.lang==='ru'?'on':''}" aria-pressed="${DB.lang==='ru'}" onclick="setLang('ru')">RU</button></div>`;

/* ---------- Tarjima mexanizmi (B8): render'dan keyin matn tugunlari tarjima qilinadi ---------- */
function trText(s){if(DB?.lang!=='ru'||!s)return s;const t=s.trim();if(!t)return s;if(RU[t])return s.replace(t,RU[t]);
 const m=t.match(/^([^\p{L}\d]*)(.*?)([\s:.…!?”"»]*)$/u);if(m&&m[2]){if(RU[m[2]])return s.replace(t,m[1]+RU[m[2]]+m[3]);const k2=m[2]+m[3].replace(/[\s”"»]/g,'');if(RU[k2])return s.replace(t,m[1]+RU[k2]+m[3].replace(/^[.!?…]+/,''))}
 for(const[re,rep]of RX){if(re.test(t))return s.replace(t,t.replace(re,rep))}
 const w=t.replace(WORDS_RE,(m,pre,word)=>pre+WORDS[word]);return w!==t?s.replace(t,w):s}
function trNode(root){if(DB?.lang!=='ru'||!root)return;if(root.nodeType===3){const v=trText(root.nodeValue);if(v!==root.nodeValue)root.nodeValue=v;return}if(root.nodeType!==1)return;
 const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{acceptNode:n=>n.parentElement&&!['SCRIPT','STYLE','TEXTAREA'].includes(n.parentElement.tagName)?1:2});let n;
 while((n=w.nextNode())){const v=trText(n.nodeValue);if(v!==n.nodeValue)n.nodeValue=v}
 [root,...root.querySelectorAll('[placeholder],[title],[aria-label]')].forEach(el=>{for(const a of['placeholder','title','aria-label']){const v=el.getAttribute&&el.getAttribute(a);if(v){const t=trText(v);if(t!==v)el.setAttribute(a,t)}}})}
const trObserver=window.MutationObserver?new MutationObserver(ms=>{if(DB?.lang!=='ru')return;ms.forEach(m=>m.addedNodes.forEach(trNode))}):null;

/* ---------- A11y: label'larni maydonlarga bog'lash (17-xato, B14) ---------- */
function a11yFix(root=document){root.querySelectorAll('label:not([for])').forEach(l=>{if(l.querySelector('input,select,textarea'))return;let n=l.nextElementSibling;
 if(n&&!n.matches('input,select,textarea'))n=n.querySelector&&n.querySelector('input,select,textarea');if(n&&n.matches('input,select,textarea')){if(!n.id)n.id='f'+uid();l.htmlFor=n.id}})}

/* ===================== NAVIGATSIYA VA ROLLAR ===================== */
const NAV={
 member:[['Asosiy',[['dashboard','🏠','Shaxsiy kabinet'],['card','💳','A’zolik kartam'],['notifications','🔔','Bildirishnomalar']]],
  ['Mashg‘ulotlar',[['schedule','📅','Dars jadvali'],['trainers','💪','Murabbiylar'],['workouts','🏋️','Mashq rejam'],['progress','📈','Progress va sog‘liq'],['achievements','🏆','Yutuqlar va reyting']]],
  ['Xizmatlar',[['plans','🎫','Abonementlar'],['wallet','👛','Hamyon va sovg‘alar'],['payments','🧾','To‘lovlarim'],['reviews','⭐','Sharhlar'],['support','💬','Yordam markazi']]],
  ['Hisob',[['profile','⚙️','Profil va sozlamalar']]]],
 trainer:[['Asosiy',[['dashboard','🏠','Murabbiy kabineti'],['notifications','🔔','Bildirishnomalar']]],
  ['Ish',[['schedule','📅','Dars jadvali'],['sessions','🗓','Shaxsiy mashg‘ulotlar'],['reviews','⭐','Sharhlar']]],['Hisob',[['profile','⚙️','Profil va sozlamalar']]]],
 admin:[['Boshqaruv',[['dashboard','🏠','Boshqaruv paneli'],['reception','📲','Qabulxona (check-in)'],['notifications','🔔','Bildirishnomalar']]],
  ['A’zolar',[['users','👥','Foydalanuvchilar'],['subs','🗂️','A’zoliklar'],['payments','🧾','To‘lovlar'],['support','💬','Murojaatlar']]],
  ['Zal',[['plans','🎫','Abonementlar'],['schedule','📅','Dars jadvali'],['trainers','💪','Murabbiylar'],['payroll','💼','Murabbiylar maoshi'],['equipment','🔧','Jihozlar'],['promos','🏷️','Promokod va sertifikatlar']]],
  ['Tahlil',[['stats','📊','Statistika va hisobot'],['reviews','⭐','Sharhlar'],['audit','📜','Harakatlar jurnali'],['profile','⚙️','Sozlamalar']]]]
};
const navFlat=u=>(NAV[u.role]||NAV.member).flatMap(g=>g[1]);
const V={};
function go(r){if(location.hash==='#/'+r)render();else location.hash='#/'+r}
function render(){
 housekeeping();applyTheme();mAfter=null;closeModal();
 const u=me();let route=location.hash.replace('#/','').split('?')[0];
 if(u&&u.blocked){endSession();toast('Hisobingiz bloklangan','err')}
 if(!me()){if(route==='login'||route==='register')renderAuth(route);else renderLanding();after();return}
 const items=navFlat(u);if(!route||['home','login','register'].includes(route))route='dashboard';
 let cur=items.find(i=>i[0]===route);
 if(!cur){toast('Sizda bu sahifaga ruxsat yo‘q (rol: '+ROLES[u.role]+')','err');cur=items[0];history.replaceState(null,'','#/dashboard')}
 const un=unreadCount(u);
 $('#app').innerHTML=`<a class="skip" href="#main">Asosiy kontentga o‘tish</a><div class="layout">
 <aside class="side" id="side" aria-label="Asosiy menyu">
  <div class="brand"><span class="logo" aria-hidden="true">⚡</span>FitZone</div>
  <div class="me-box">${ava(u.name,40)}<div style="min-width:0"><b style="display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(u.name)}</b><span class="badge ${u.role==='admin'?'b-acc':u.role==='trainer'?'b-violet':'b-blue'}">${ROLES[u.role]}</span></div></div>
  <nav aria-label="Bo‘limlar">${NAV[u.role].map(([g,list])=>`<div class="nav-h" aria-hidden="true">${g}</div>${list.map(([r,i,t])=>`<a href="#/${r}" class="${r===cur[0]?'active':''}" ${r===cur[0]?'aria-current="page"':''}><span aria-hidden="true">${i}</span>${t}${r==='notifications'&&un?`<em class="cnt" aria-label="${un} ta o‘qilmagan">${un}</em>`:''}${r==='payments'&&(u.role==='admin'?pendingAll():myPending(u.id)).length?`<em class="cnt" aria-label="To‘lov kutilmoqda">${(u.role==='admin'?pendingAll():myPending(u.id)).length}</em>`:''}</a>`).join('')}`).join('')}</nav>
  <button class="btn ghost full" onclick="logout()">🚪 Chiqish</button>
 </aside>
 <div class="overlay" id="ov" onclick="toggleSide(false)"></div>
 <section class="main">
  <header class="top"><button class="icon-btn burger" aria-label="Menyuni ochish" onclick="toggleSide(true)">☰</button>
   <button class="icon-btn search-btn" aria-label="Qidirish" onclick="palette()">🔍 <span>Qidirish yoki o‘tish…</span><kbd>Ctrl K</kbd></button>
   <div class="top-r"><span class="muted small" id="clock" aria-live="off"></span><button class="btn ghost sm install ${window.deferredPrompt?'show':''}" id="installBtn" onclick="installApp()">📲 O‘rnatish</button>${langSwitch()}<button class="icon-btn" aria-label="Yorug‘ yoki qorong‘i mavzu" title="Yorug‘ / qorong‘i" onclick="toggleTheme()">🌓</button><button class="icon-btn" aria-label="Bildirishnomalar${un?': '+un+' ta yangi':''}" title="Bildirishnomalar" onclick="go('notifications')">🔔${un?`<i aria-hidden="true">${un}</i>`:''}</button><button class="icon-btn" aria-label="Profil" title="Profil" onclick="go('profile')" style="padding:0 4px">${ava(u.name,32)}</button></div></header>
  <main id="main" tabindex="-1"></main>
 </section></div>`;
 tickClock();V[cur[0]]();after();window.scrollTo&&window.scrollTo(0,0);
 if(u.mustChange)setTimeout(forcePwChange,300)}
function after(){animateCounters();a11yFix();trNode($('#app'))}
function tickClock(){const c=$('#clock');if(!c)return;const d=new Date();c.textContent=trText(`${DAYS[dow()]}, ${d.getDate()} ${MONTHS[d.getMonth()]}`)+' · '+nowTime()}
setInterval(tickClock,30000);
function toggleSide(o){$('#side').classList.toggle('open',o);$('#ov').classList.toggle('show',o)}

/* ---------- Ctrl+K buyruqlar paneli ---------- */
let palIdx=0;
function palette(){const u=me();if(!u)return;openModal('Tezkor qidiruv',`<input id="pq" aria-label="Qidiruv" placeholder="Sahifa, a’zo yoki abonement nomi…" autocomplete="off"><div id="pl" role="listbox" class="sm-mt" style="max-height:360px;overflow:auto"></div><p class="xsm muted sm-mt">↑ ↓ — tanlash · Enter — o‘tish · Esc — yopish</p>`,null);
 const draw=()=>{const q=val('pq').toLowerCase();let it=navFlat(u).map(([r,i,t])=>({ic:i,t:trText(t),s:trText('Sahifa'),go:()=>go(r)}));
  if(u.role==='admin')it=it.concat(DB.users.map(x=>({ic:'👤',t:x.name,s:x.code+' · '+trText(ROLES[x.role]),go:()=>{F.uq=x.email;go('users')}})));
  it=it.concat(DB.plans.filter(p=>p.active||u.role==='admin').map(p=>({ic:'🎫',t:p.name,s:money(p.price),go:()=>{F.fq=p.name;go('plans')}})));
  if(u.role==='member')it=it.concat(EXERCISES.map(e=>({ic:e.icon,t:e.name,s:'Mashq · '+e.muscle,go:()=>{F.wtab='lib';F.eq=e.name;go('workouts')}})));
  const L=it.filter(x=>!q||(x.t+' '+x.s).toLowerCase().includes(q)).slice(0,12);palIdx=clamp(palIdx,0,Math.max(0,L.length-1));palette.L=L;
  $('#pl').innerHTML=L.map((x,i)=>`<div class="pal-item ${i===palIdx?'sel':''}" role="option" aria-selected="${i===palIdx}" data-i="${i}"><span aria-hidden="true">${x.ic}</span><span style="flex:1">${esc(x.t)}</span><span class="xsm muted">${esc(x.s)}</span></div>`).join('')||`<p class="muted">${trText('Hech narsa topilmadi')}</p>`};
 $('#pq').addEventListener('input',()=>{palIdx=0;draw()});
 $('#pq').addEventListener('keydown',e=>{const n=palette.L.length||1;if(e.key==='ArrowDown'){palIdx=(palIdx+1)%n;draw();e.preventDefault()}if(e.key==='ArrowUp'){palIdx=(palIdx-1+n)%n;draw();e.preventDefault()}if(e.key==='Enter'){e.preventDefault();pick(palIdx)}});
 const pick=i=>{const x=palette.L[i];if(!x)return;closeModal();x.go()};
 $('#pl').addEventListener('click',e=>{const it=e.target.closest('.pal-item');if(it)pick(+it.dataset.i)});palIdx=0;draw()}

/* ---------- Majburiy parol almashtirish (admin tiklagan paroldan keyin) ---------- */
