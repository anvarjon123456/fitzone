/* =====================================================================
   TO'LOV SO'ROVLARI — onlayn to'lov tizimisiz ishlash.
   A'zo so'rov yuboradi → qabulxonada (naqd / karta terminali) yoki bank o'tkazmasi orqali to'laydi →
   administrator "Tasdiqlash" bosgach abonement (yoki sertifikat) faollashadi.
   ===================================================================== */
const PR_ST={pending:['To‘lov kutilmoqda','b-orange'],approved:['Tasdiqlangan','b-green'],rejected:['Rad etilgan','b-red'],cancelled:['Bekor qilingan','b-gray'],expired:['Muddati o‘tgan','b-gray']};
const PR_HINT={'Naqd (qabulxonada)':'Qabulxonaga kelib naqd to‘laysiz — administrator shu zahoti tasdiqlaydi.',
 'Karta terminali (qabulxonada)':'Qabulxonadagi terminalda Uzcard / Humo / Visa karta bilan to‘laysiz.',
 'Bank o‘tkazmasi':'Quyidagi rekvizitlarga o‘tkazing va chek (skrinshot) rasmini yuklang — administrator tekshirib tasdiqlaydi.'};
let PROOF=null;
const prBadge=r=>`<span class="badge ${PR_ST[r.status][1]}">${PR_ST[r.status][0]}</span>`;
const prTitle=r=>r.kind==='gift'?'Sovg‘a sertifikati':(plan(r.planId)?.name||'Abonement');
const myPending=uid=>DB.payRequests.filter(r=>r.userId===uid&&r.status==='pending');
const pendingAll=()=>DB.payRequests.filter(r=>r.status==='pending').sort((a,b)=>a.created.localeCompare(b.created));
const fmtDT=s=>s?fmtD(s)+' '+String(s).slice(11,16):'—';

/* Forma qismi: to'lov usuli + ko'rsatma + (bank uchun) chek rasmi */
function payFields(){PROOF=null;const info=DB.payInfo||{};
 return`<label>To‘lov usuli</label><select name="pay" id="paySel" onchange="payHint()">${PAYS.map(x=>`<option>${x}</option>`).join('')}</select>
 <div class="alert info sm-mt" id="payHint" role="status"></div>
 <div id="bankBox" class="hidden"><div class="gift sm-mt" style="text-align:left"><div class="xsm muted">Bank rekvizitlari</div><div class="small" style="font-weight:700;line-height:1.6">${esc(info.bank||'')}</div><button type="button" class="btn xs ghost sm-mt" onclick="copyText(DB.payInfo.bank)">📋 Nusxa olish</button></div>
  <label>To‘lov cheki rasmi (ixtiyoriy, keyin ham yuklash mumkin)</label><input type="file" accept="image/*" onchange="readProof(this)"><div class="xsm muted" id="proofMsg"></div></div>
 <label>Izoh (ixtiyoriy)</label><input name="note" maxlength="300" placeholder="Masalan: ertaga soat 18:00 da kelib to‘layman">`}
function payHint(){const m=val('paySel');$('#payHint').textContent=trText(PR_HINT[m]||'');$('#bankBox').classList.toggle('hidden',m!=='Bank o‘tkazmasi')}
/* Rasmni 1200px gacha kichraytirib JPEG ga o'giradi (server limiti ~1.4 MB) */
function readProof(inp,cb){const f=inp.files&&inp.files[0];if(!f)return;const msg=$('#proofMsg');
 if(!/^image\//.test(f.type)){toast('Faqat rasm fayli','err');inp.value='';return}
 const img=new Image(),url=URL.createObjectURL(f);img.onload=()=>{const k=Math.min(1,1200/Math.max(img.width,img.height));const c=document.createElement('canvas');c.width=Math.round(img.width*k);c.height=Math.round(img.height*k);
  c.getContext('2d').drawImage(img,0,0,c.width,c.height);URL.revokeObjectURL(url);PROOF=c.toDataURL('image/jpeg',.8);
  if(PROOF.length>2e6){PROOF=null;toast('Rasm juda katta','err');return}if(msg)msg.textContent='✓ '+trText('Rasm tayyor')+' ('+Math.round(PROOF.length*.75/1024)+' KB)';if(cb)cb(PROOF)};
 img.onerror=()=>toast('Rasmni o‘qib bo‘lmadi','err');img.src=url}

/* ---------- A'zo: abonement va sertifikat uchun so'rov ---------- */
function buyPlan(pid){const p=plan(pid),u=me();const start=nextStart(u.id);const bal=u.balance||0;PROMO={code:'',pct:0,err:''};
 if(myPending(u.id).length>=3){toast('Sizda 3 ta to‘lanmagan so‘rov bor. Avval ularni to‘lang yoki bekor qiling.','err');go('payments');return}
 openModal('Abonement xaridi',`<div class="card hero-card" style="box-shadow:none"><div class="row between"><h3>${esc(p.name)}</h3><span class="badge b-gray">${p.days} kun</span></div><div class="row gap sm-mt">${p.zones.map(z=>`<span class="badge b-blue">${ZONES[z]}</span>`).join('')}${p.from?`<span class="badge b-orange">🕐 ${p.from}–${p.to}</span>`:''}</div></div>
 ${start>today()?`<div class="alert info sm-mt">Sizda amaldagi abonement yoki to‘lovi kutilayotgan so‘rov bor — yangisi ${fmtD(start)} dan boshlanadi (ustma-ust tushmaydi).</div>`:''}
 <label>Boshlanish sanasi</label><input type="date" name="start" value="${start}" min="${start}">
 ${payFields()}
 <label>Promokod</label><input name="promo" id="promo" placeholder="Masalan: FIT10" style="text-transform:uppercase" oninput="buyCalc(${p.price})"><div class="small" id="pmsg" aria-live="polite"></div>
 ${bal?`<label class="chk mt"><input type="checkbox" name="useBal" id="useBal" checked onchange="buyCalc(${p.price})"> Bonus hamyondan foydalanish (${money(bal)})</label>`:''}
 <div class="kv mt" id="bsum" aria-live="polite"></div>
 <p class="note sm-mt">Abonement to‘lov tasdiqlangach faollashadi. So‘rov ${DB.payInfo?.dueDays||3} kun ichida to‘lanmasa, avtomatik bekor qilinadi.</p>`,
 d=>modalAct(()=>api('POST','/subs/buy',{planId:pid,start:d.start,pay:d.pay,promo:(d.promo||'').trim(),useBalance:!!d.useBal,note:(d.note||'').trim(),proof:PROOF}),
  r=>r.status==='approved'?'Abonement bonus hisobidan faollashtirildi! 🎉':'So‘rov yuborildi 🧾',
  r=>setTimeout(()=>r.status==='approved'?receipt(r.resultId):payReqInfo(r.id),150)),'So‘rov yuborish');buyCalc(p.price);payHint()}
function buyGift(e){e.preventDefault();const d=fdata(e.target);
 openModal('Sovg‘a sertifikati',`<div class="kv"><span>Summa</span><b class="acc" style="font-size:20px">${money(+d.amount)}</b></div>${payFields()}<p class="note sm-mt">Sertifikat kodi to‘lov tasdiqlangach beriladi.</p>`,
  f=>modalAct(()=>api('POST','/gifts/buy',{amount:+d.amount,pay:f.pay,note:(f.note||'').trim(),proof:PROOF}),'So‘rov yuborildi 🧾',r=>setTimeout(()=>payReqInfo(r.id),150)),'So‘rov yuborish');payHint()}

/* To'lov ko'rsatmasi: summa, muddat, usul, qabulxona uchun QR */
function payReqInfo(id){const r=DB.payRequests.find(x=>x.id===id);if(!r)return;const u=user(r.userId),admin=isAdmin(),bank=r.method==='Bank o‘tkazmasi';
 const row=(a,b)=>`<div class="li"><span>${a}</span><b>${b}</b></div>`;
 openModal(r.status==='pending'?'To‘lov ko‘rsatmasi':'To‘lov so‘rovi',`
 ${r.status==='pending'?`<div class="alert warn" role="status">⏳ ${admin?'To‘lov qabul qilingach “Tasdiqlash” bosing.':`${fmtD(r.due)} gacha to‘lang — aks holda so‘rov bekor qilinadi.`}</div>`:''}
 <div class="row between mt"><div>${prBadge(r)}</div><span class="xsm muted">${fmtDT(r.created)}</span></div>
 ${row('Mijoz',esc(u?.name||'—')+(u?.code?' ('+u.code+')':''))}${row('Xizmat',esc(prTitle(r)))}${r.start&&r.kind==='sub'?row('Boshlanishi',fmtD(r.start)):''}
 ${r.promo?row('Promokod',r.promo):''}${r.balanceUsed?row('Bonus hamyondan','−'+money(r.balanceUsed)):''}${row('To‘lov usuli',esc(r.method))}
 <div class="li"><span><b>To‘lanadi</b></span><b class="acc" style="font-size:22px">${money(r.amount)}</b></div>
 ${r.note?`<p class="small mt">💬 ${esc(r.note)}</p>`:''}${r.reason?`<div class="alert ${r.status==='rejected'?'err':'info'} sm-mt">${esc(r.reason)}</div>`:''}
 ${r.status==='approved'?row('Chek №',r.receipt):''}
 ${r.status==='pending'&&!admin?(bank?`<div class="gift mt" style="text-align:left"><div class="xsm muted">Bank rekvizitlari · to‘lov maqsadida yozing: <b>${esc(u?.code||'')}</b></div><div class="small" style="font-weight:700;line-height:1.6">${esc(DB.payInfo?.bank||'')}</div></div>`
  :`<div style="text-align:center" class="mt"><div style="display:inline-block">${qrSvg('FZPAY:'+r.id,'qr')}</div><p class="xsm muted">Qabulxonada ushbu QR-kodni yoki A’zolik kartangizni ko‘rsating</p></div>`):''}
 <div class="row gap mt">${r.hasProof?`<button type="button" class="btn sm ghost" onclick="showProof('${r.id}')">📎 Chekni ko‘rish</button>`:''}
 ${r.status==='pending'&&!admin?`${bank?`<label class="btn sm ghost" style="cursor:pointer">📎 ${r.hasProof?'Chekni almashtirish':'Chek yuklash'}<input type="file" accept="image/*" style="display:none" onchange="uploadProof('${r.id}',this)"></label>`:''}<button type="button" class="btn sm danger" onclick="cancelPayReq('${r.id}')">Bekor qilish</button>`:''}
 ${r.status==='pending'&&admin?`<button type="button" class="btn sm" onclick="approvePayReq('${r.id}')">✓ Tasdiqlash</button><button type="button" class="btn sm danger" onclick="rejectPayReq('${r.id}')">Rad etish</button>`:''}
 ${r.status==='approved'&&r.resultId?`<button type="button" class="btn sm ghost" onclick="receipt('${r.resultId}')">🧾 Chek</button>`:''}</div>`,null)}
function uploadProof(id,inp){readProof(inp,p=>act(()=>api('POST',`/pay-requests/${id}/proof`,{proof:p}),'Chek yuklandi — administrator tekshiradi',()=>payReqInfo(id)))}
async function showProof(id){try{const r=await api('GET',`/pay-requests/${id}/proof`);if(!r.proof)return toast('Chek topilmadi','err');
 openModal('To‘lov cheki',`<img src="${r.proof}" alt="To‘lov cheki" style="width:100%;border-radius:14px;display:block">`,null,'',true)}catch(e){toast(e.message,'err')}}
function cancelPayReq(id){confirmBox('To‘lov so‘rovini bekor qilasizmi? Band qilingan bonus va promokod qaytariladi.',()=>{act(()=>api('DELETE',`/pay-requests/${id}`),'So‘rov bekor qilindi')},'Ha, bekor qilish')}

/* ---------- Administrator: tasdiqlash / rad etish ---------- */
function approvePayReq(id){const r=DB.payRequests.find(x=>x.id===id);if(!r)return;const u=user(r.userId);
 openModal('To‘lovni tasdiqlash',`<div class="kv"><span>Mijoz</span><b>${esc(u?.name||'—')}</b><span>Xizmat</span><b>${esc(prTitle(r))}</b><span>Summa</span><b class="acc" style="font-size:20px">${money(r.amount)}</b></div>
 <label>Haqiqatda qanday to‘landi?</label><select name="method">${PAYS.map(x=>`<option ${x===r.method?'selected':''}>${x}</option>`).join('')}</select>
 <p class="note sm-mt">Pulni qabul qilganingizga (yoki hisobga tushganiga) ishonch hosil qiling. Tasdiqlangach ${r.kind==='gift'?'sertifikat kodi':'abonement'} darhol faollashadi va chek raqami beriladi.</p>`,
 d=>modalAct(()=>api('POST',`/pay-requests/${id}/approve`,{method:d.method}),'To‘lov tasdiqlandi ✅',x=>setTimeout(()=>receipt(x.result.id),150)),'✓ Tasdiqlash')}
function rejectPayReq(id){openModal('So‘rovni rad etish',`<label>Sabab (a’zoga yuboriladi)</label><input name="reason" required minlength="3" placeholder="Masalan: to‘lov hisobga tushmadi">`,
 d=>{if((d.reason||'').trim().length<3){toast('Sababni yozing','err');return false}return modalAct(()=>api('POST',`/pay-requests/${id}/reject`,{reason:d.reason.trim()}),'So‘rov rad etildi')},'Rad etish')}

/* ---------- "To'lovlar" sahifasidagi bo'lim ---------- */
function payReqSection(){const admin=isAdmin(),u=me();
 const L=admin?pendingAll():DB.payRequests.filter(r=>r.userId===u.id&&(r.status==='pending'||(r.decidedAt||'')>=addDays(today(),-14))).sort((a,b)=>b.created.localeCompare(a.created));
 const hist=admin?DB.payRequests.filter(r=>r.status!=='pending').sort((a,b)=>(b.decidedAt||'').localeCompare(a.decidedAt||'')).slice(0,30):[];
 if(!admin&&!L.length)return'';
 const item=r=>{const x=user(r.userId);return`<div class="li prq"><div class="row gap nowrap">${admin?ava(x?.name||'?',36):'<span aria-hidden="true" style="font-size:22px">🧾</span>'}<div><b>${admin?esc(x?.name||'—')+' · ':''}${esc(prTitle(r))}</b>
  <div class="xsm muted">${esc(r.method)} · ${fmtDT(r.created)}${r.status==='pending'?' · '+trText('muddat')+' '+fmtD(r.due):''}${r.hasProof?' · 📎':''}</div></div></div>
  <div class="row gap nowrap prq-a"><b style="white-space:nowrap">${money(r.amount)}</b>${admin?'':prBadge(r)}<button class="btn xs ghost" onclick="payReqInfo('${r.id}')">Ko‘rish</button>${admin&&r.status==='pending'?`<button class="btn xs" onclick="approvePayReq('${r.id}')">✓ Tasdiqlash</button>`:''}</div></div>`};
 return`<div class="card mb" id="payReqs"><div class="card-h"><h2 style="font-size:16px">${admin?'⏳ Tasdiqlash kutayotgan to‘lovlar':'🧾 To‘lov so‘rovlarim'}</h2><span class="badge ${L.some(r=>r.status==='pending')?'b-orange':'b-gray'}">${admin?L.length:myPending(u.id).length}</span></div>
 ${L.length?L.map(item).join(''):empty('Tasdiqlash kutayotgan to‘lov yo‘q')}
 ${admin&&hist.length?`<details class="mt"><summary class="small muted" style="cursor:pointer">Ko‘rib chiqilgan so‘rovlar (${hist.length})</summary>${hist.map(r=>`<div class="li prq"><div><b>${esc(user(r.userId)?.name||'—')} · ${esc(prTitle(r))}</b><div class="xsm muted">${esc(r.method)} · ${fmtDT(r.decidedAt)}${r.reason?' · '+esc(r.reason):''}</div></div><div class="row gap nowrap prq-a"><b style="white-space:nowrap">${money(r.amount)}</b>${prBadge(r)}<button class="btn xs ghost" onclick="payReqInfo('${r.id}')">Ko‘rish</button></div></div>`).join('')}</details>`:''}</div>`}

/* A'zo kabinetidagi eslatma */
function payReqBanner(){const u=me();if(!u||u.role!=='member')return'';const L=myPending(u.id);if(!L.length)return'';
 const sum=L.reduce((a,r)=>a+r.amount,0);
 return`<div class="alert warn mb" role="status">🧾 ${L.length} ta to‘lov so‘rovingiz tasdiqlanishini kutmoqda (${money(sum)}). Abonement to‘lov tasdiqlangach faollashadi. <button class="btn xs ghost" onclick="${L.length===1?`payReqInfo('${L[0].id}')`:`go('payments')`}">Ko‘rsatma</button></div>`}

/* Qabulxona: a'zoning to'lanmagan so'rovlari */
function receptionPay(uid){return myPending(uid).map(r=>`<div class="row gap nowrap sm-mt"><span class="badge b-orange">🧾 ${esc(prTitle(r))} · ${money(r.amount)}</span><button class="btn xs" onclick="approvePayReq('${r.id}')">To‘lovni qabul qilish</button></div>`).join('')}

/* Qabulxona skaneri: "FZPAY:<id>" QR-kodi — to'lovni qabul qilish oynasi ochiladi */
const _scanFound=scanFound;
scanFound=function(code){const c=(code||'').trim();
 if(/^FZPAY:/i.test(c)){stopScan();closeModal();const id=c.slice(6).toLowerCase();
  if(DB.payRequests.some(r=>r.id===id&&r.status==='pending'))approvePayReq(id);else toast('To‘lov so‘rovi topilmadi yoki allaqachon ko‘rib chiqilgan','err');return}
 _scanFound(code)};
