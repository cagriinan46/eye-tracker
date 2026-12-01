'use strict';
const $=id=>document.getElementById(id);
const names={overview:'Genel bakış',notes:'Notlar',search:'Notlarda ara',title:'Başlık',reminder:'Hatırlatıcı ekle',save:'Notu kaydet',details:'Ayrıntı',clear:'Temizle'};
const targetEls=[...document.querySelectorAll('.web-target')];
let appliedTrial=0;
let api=null,state=null,lastToken=null,acknowledged=null,busy=false,geometryKey='',userBusy=false,errorToken=null,activePage='home',preferenceEpoch=0,preferenceSaving=false,nativePageBusy=false,lastDesktopError=null,wasDesktop=false;
function notice(message=''){ $('error').textContent=message; $('notice').classList.toggle('hidden',!message); }
async function act(action,payload={}){
  if(userBusy)return;
  if(!api){notice('Uygulama henüz hazır değil. Birkaç saniye bekle.');return;}
  userBusy=true;
  try{const r=await command(action,payload);if(r?.ok)notice();return r;}
  finally{userBusy=false;}
}
function geometry(){return [innerWidth,innerHeight,screenX,screenY,devicePixelRatio];}
async function command(action,payload={}){
  if(!api)return null;
  try{const r=await api.command(action,payload);if(!r.ok)notice(r.message);return r;}
  catch(e){notice('Uygulama bağlantısı kesildi. Pencereyi yeniden aç.');}
}
function regions(){return Object.fromEntries(targetEls.map(el=>{const r=el.getBoundingClientRect();return [el.dataset.control,[r.x/innerWidth,r.y/innerHeight,r.width/innerWidth,r.height/innerHeight]];}));}
const pageLabels={home:'Ana sayfa',calibration:'Kalibrasyon',practice:'Bakışla seçim',settings:'Ayarlar',help:'Yardım'};
function show(section){
  for(const id of ['preparation','ready','results','measurement','demo','keyboard']){
    $(id).classList.toggle('hidden',id!==section);
  }
}
function page(name){
  activePage=name;
  for(const key of Object.keys(pageLabels))$(key+'Page').classList.toggle('hidden',key!==name);
  for(const el of document.querySelectorAll('[data-page]')){
    const selected=el.dataset.page===name;
    el.classList.toggle('on',selected);
    if(selected)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current');
  }
  $('pageLabel').textContent=pageLabels[name];
  for(const id of ['setupArea','setupActions'])$(id).classList.toggle('hidden',!['home','calibration'].includes(name));
  document.querySelector('.main').scrollTop=0;
}
async function navigate(name){
  if(state?.desktop_active&&name==='settings'){show('preparation');page(name);return;}
  if(state&&!['preparation','error'].includes(state.phase)){
    const r=await act('home');if(!r?.ok)return;
  }
  show('preparation');page(name);
}
function appearance(p){
  if(!p)return;
  document.documentElement.dataset.theme=p.theme;
  document.documentElement.dataset.reducedMotion=String(p.reduced_motion);
  for(const el of document.querySelectorAll('[data-theme-choice]'))el.setAttribute('aria-pressed',String(el.dataset.themeChoice===p.theme));
  $('motionToggle').setAttribute('aria-checked',String(p.reduced_motion));
  $('suggestToggle').setAttribute('aria-checked',String(p.word_suggestions!==false));
  $('checkToggle').setAttribute('aria-checked',String(p.calibration_check===true));
  for(const el of document.querySelectorAll('[data-magnet]'))el.setAttribute('aria-pressed',String(el.dataset.magnet===(p.magnet_strength||'medium')));
  $('faceHoldToggle').setAttribute('aria-checked',String(p.face_hold!==false));
  $('browserToggle').setAttribute('aria-checked',String(p.browser_fields!==false));
  document.documentElement.dataset.kbSize=p.keyboard_size||'medium';
  for(const el of document.querySelectorAll('[data-kb-size]'))el.setAttribute('aria-pressed',String(el.dataset.kbSize===(p.keyboard_size||'medium')));
  for(const el of document.querySelectorAll('[data-desktop-kb-size]'))el.setAttribute('aria-pressed',String(el.dataset.desktopKbSize===(p.desktop_keyboard_size||'small')));
  for(const el of document.querySelectorAll('[data-kb-position]'))el.setAttribute('aria-pressed',String(el.dataset.kbPosition===(p.keyboard_position||'auto')));
  for(const el of document.querySelectorAll('[data-gesture]')){el.value=p[el.dataset.gesture]||gestureDefaults[el.dataset.gesture];el.disabled=!gestureOn(p,el.dataset.gesture);}
  for(const el of document.querySelectorAll('[data-gesture-enabled]'))el.setAttribute('aria-checked',String(gestureOn(p,el.dataset.gestureEnabled)));
  for(const el of document.querySelectorAll('[data-scroll-stop-select]'))el.value=p.scroll_stop||'long_blink';
  for(const el of document.querySelectorAll('[data-sensitivity]'))el.setAttribute('aria-pressed',String(el.dataset.sensitivity===(p.wink_sensitivity||'medium')));
  for(const el of document.querySelectorAll('[data-time]')){const v=p[el.dataset.time]??gestureTimes[el.dataset.time][2];el.querySelector('output').textContent=(v/1000).toFixed(2).replace('.',',')+' sn';const [lo,hi]=gestureTimes[el.dataset.time],g=timeGesture(el.dataset.time),off=g!==null&&!gestureOn(p,g);el.querySelector('[data-dir="-1"]').disabled=off||v<=lo;el.querySelector('[data-dir="1"]').disabled=off||v>=hi;el.closest('.time-row').classList.toggle('gesture-off',off);}
}
async function saveAppearance(p){
  if(userBusy)return;
  preferenceSaving=true;preferenceEpoch++;
  try{
    const r=await act('preferences',p);
    if(r?.ok){
      state.preferences={...state.preferences,...p};
      appearance(state.preferences);
      $('settingsStatus').textContent='Tercihin kaydedildi.';
    }else $('settingsStatus').textContent='Tercih kaydedilemedi. Önceki görünüm korundu.';
  }finally{preferenceEpoch++;preferenceSaving=false;}
}
function results(s){const count=k=>s.trials.filter(t=>t.outcome===k).length;
  $('correct').textContent=count('correct')+' / '+s.total_trials;
  $('wrong').textContent=count('incorrect');$('timeout').textContent=count('timeout');
  $('duration').textContent=(s.trials.reduce((n,t)=>n+t.elapsed_s,0)/Math.max(1,s.trials.length)).toFixed(1)+' sn';
  $('trialRows').replaceChildren(...s.trials.map((t,i)=>{const row=document.createElement('tr');for(const value of [i+1,names[t.expected],names[t.selected]||'—',({correct:'Doğru',incorrect:'Yanlış',timeout:'Süre doldu'})[t.outcome],t.elapsed_s.toFixed(1)+' sn']){const c=document.createElement('td');c.textContent=value;row.append(c);}return row;}));
  $('recordPath').textContent=s.record_path?'Seçimlerin bu cihazda saklandı.':'Bu oturum kaydedilemedi.';
}
function render(s){
  state=s;document.title='Eye Tracker · '+({mgaze:'MGaze',unigaze:'UniGaze',mpiifacegaze:'MPIIFaceGaze ResNet-18',head:'Kafa imleci'}[s.model_name]);if(s.model_name==='head'){const step=document.querySelector('#stepCalibration p');if(step)step.textContent='Beliren noktayı burnunla göster; gözle değil. Süre dolana kadar kafanı orada tut. Sonra imleci kaydırmak için R tuşunu basılı tutarak ortalayabilirsin.';}const phase=s.phase;const measurement=['calibration','calibration_retry','check','fitting'].includes(phase);
  if(lastToken!==s.token){
    lastToken=s.token;acknowledged=null;
    show(measurement?'measurement':['ready','demo','results','keyboard'].includes(phase)?phase:'preparation');
    if(phase==='results')results(s);
    if(phase==='error'){page('calibration');}
    if(['ready','results'].includes(phase))activePage='practice';
  }
  if(wasDesktop&&!s.desktop_active)geometryKey='';
  wasDesktop=s.desktop_active;
  if(s.desktop_error&&s.desktop_error!==lastDesktopError)notice(s.desktop_error);
  lastDesktopError=s.desktop_error;
  for(const id of ['desktopHome','desktopReady','desktopPractice','desktopResult']){
    $(id).hidden=!s.desktop_available;
    $(id).disabled=s.camera!=='ready'||!s.can_demo;
    $(id).textContent=s.desktop_active?'Masaüstü kontrolünü bitir':'Masaüstünü kontrol et';
  }
  if(phase==='error'&&errorToken!==s.token){errorToken=s.token;notice(s.message);}
  $('cameraBadge').textContent=({off:'Kamera kapalı',loading:'Kamera hazırlanıyor',ready:s.tracking?'Gözlerin görünüyor':s.signal_status==='processing_delayed'?'Gözler algılandı · İşlem gecikiyor':'Geçerli bakış verisi bekleniyor',stopping:'Kamera kapanıyor',error:'Kamera açılamadı'})[s.camera];
  appearance(s.preferences);
  $('cameraBadge').classList.toggle('failed',s.camera==='error');
  $('cameraBadge').classList.toggle('tracking',s.camera==='ready'&&s.tracking);
  $('cameraStart').disabled=s.camera==='stopping';
  $('cameraBadge').classList.toggle('loading',['loading','stopping'].includes(s.camera));
  $('practiceStart').disabled=!s.can_demo||s.camera!=='ready';
  $('practiceStatus').textContent=s.can_demo&&s.camera==='ready'?'Göz ayarın hazır. İstediğinde başlayabilirsin.':'Önce kamerayı açıp kalibrasyonu tamamla.';
  $('cameraStart').textContent=s.camera==='loading'?'Vazgeç':s.camera==='stopping'?'Kapatılıyor…':s.camera==='ready'?'Kamerayı kapat':'Kamerayı aç';
  $('calibrate').disabled=s.camera!=='ready'||(!s.tracking&&s.signal_status!=='processing_delayed');
  $('quickCalibrate').hidden=s.model_name==='mgaze';
  $('quickCalibrate').disabled=$('calibrate').disabled;
  $('cameraStart').className=s.camera==='ready'?'quiet':'primary';
  $('calibrate').className=s.camera==='ready'?'primary':'quiet';
  $('stepCamera').className=s.camera==='ready'?'done':'current';
  $('stepCalibration').className=s.can_demo?'done':s.camera==='ready'?'current':'';
  $('stepPractice').className=s.can_demo?'current':'';
  $('cameraFormat').textContent=s.preview&&s.capture_size
    ? s.capture_size.join(' × ')+(Number.isFinite(s.capture_fps)?' · '+Math.round(s.capture_fps)+' FPS':'')
    : 'Kamera';
  if(s.preview){if($('preview').src!==s.preview)$('preview').src=s.preview;$('preview').classList.remove('hidden');$('cameraPlaceholder').classList.add('hidden');}
  else{$('preview').classList.add('hidden');$('cameraPlaceholder').classList.remove('hidden');}
  $('eyeLabel').textContent=s.eye_preview&&(s.eye_age_ms>500||s.eye_detected===false)?'Göz takibi · Son ölçüm':'Göz takibi';
  if(s.eye_preview){
    if($('eyePreview').src!==s.eye_preview)$('eyePreview').src=s.eye_preview;
    $('eyePreview').classList.remove('hidden');$('eyePlaceholder').classList.add('hidden');
  }else{$('eyePreview').classList.add('hidden');$('eyePlaceholder').classList.remove('hidden');$('eyePlaceholder').textContent=s.camera==='ready'?'Gözler aranıyor…':'Kamera açıldığında görünür.';}
  if(measurement){
    $('calibrationRetry').classList.toggle('hidden',phase!=='calibration_retry');
    $('retryMessage').textContent=s.message||'';
    $('fitting').classList.toggle('hidden',phase!=='fitting');
    $('fixation').classList.toggle('hidden',!s.point);
    if(s.point){
      $('fixation').style.left=s.point[0]*100+'%';$('fixation').style.top=s.point[1]*100+'%';
      $('fixation').classList.toggle('label-above',s.point[1]>=.8);
      $('measureLabel').style.left=(12+Math.max(110,Math.min(innerWidth-110,s.point[0]*innerWidth))-s.point[0]*innerWidth)+'px';
    }
    const m=s.measurement;
    if(m){$('measureLabel').textContent=(m.phase==='calibration'?'Kalibrasyon':'Kontrol')+' '+m.index+'/'+m.total+' · '+(m.sample_based?m.samples+'/'+m.required_samples+' örnek':m.remaining_s.toFixed(1)+' sn');$('measureProgress').style.width=m.remaining_fraction*100+'%';}
  }
  if(s.trials.length<appliedTrial)appliedTrial=0;
  while(appliedTrial<s.trials.length){const trial=s.trials[appliedTrial++];if(trial.selected)activateControl(trial.selected);}
  if(phase==='ready')$('checkError').textContent=s.checks.length?Math.round(s.checks.reduce((v,r)=>v+r.mean_px,0)/s.checks.length)+' px':'kontrol atlandı';
  if(phase==='demo'){
    $('instruction').textContent=s.paused?'Mola veriyoruz.':s.instruction||'“'+names[s.expected]+'” öğesini seç.';
    $('trialInfo').textContent=s.paused?'Hazır olduğunda Devam et düğmesine bas.':`Adım ${s.index+1} / ${s.total_trials} · `+(s.model_name==='head'?'İmleci burnunla istenen öğeye getir ve tut. Kayarsa R tuşunu basılı tut.':'İstenen öğeye bakışını sabitle.');
    $('pause').textContent=s.paused?'Devam et':'Duraklat';$('targets').classList.toggle('paused',s.paused);
    $('trackingLabel').textContent=s.paused?'Duraklatıldı':s.tracking?'Bakışın izleniyor':s.signal_status==='processing_delayed'?'İşlem gecikiyor. Bakışla seçim bekletiliyor.':'Geçerli bakış verisi bekleniyor.';
    for(const el of targetEls){const on=el.dataset.control===s.dwell_target&&!s.paused;el.classList.toggle('focused',on);fillFor(el).style.width=(on?s.dwell_progress*100:0)+'%';}
    const ring=s.gaze_ring;$('gazeRing').classList.toggle('hidden',!ring);
    if(ring){const el=$('gazeRing');el.style.width=el.style.height=ring.radius_px*2+'px';el.style.transform=`translate(${ring.point[0]*innerWidth-ring.radius_px}px,${ring.point[1]*innerHeight-ring.radius_px}px)`;el.classList.toggle('pulling',!!ring.target);}
    const t=s.trials.at(-1);$('lastTrial').textContent=t?`Önceki: ${t.outcome==='correct'?'doğru':t.outcome==='incorrect'?'yanlış':'süre doldu'}`:'';
  }
  if(phase==='keyboard'&&s.keyboard)renderKeyboard(s);
  if(acknowledged!==s.token&&['calibration','check','demo','keyboard'].includes(phase)&&!s.paused){
    const token=s.token;acknowledged=token;
    requestAnimationFrame(()=>requestAnimationFrame(async()=>{
      if(lastToken!==token)return;
      if(phase==='demo'){const r=await command('regions',{regions:regions()});if(!r?.ok){await command('pause');return;}}
      if(phase==='keyboard'){const key=kbLayoutKey(state);const r=await command('regions',{regions:kbRegions()});if(!r?.ok){await command('pause');return;}kbSent=key;}
      await command('ack',{token});
    }));
  }
}
async function applyNativePage(name){
  if(!name||nativePageBusy)return;
  if(name==='calibration'&&!document.hasFocus())return;
  nativePageBusy=true;
  try{
    show('preparation');
    page(name);
    if(name==='calibration'){
      await command('focus',{active:true});
      await command('calibrate',{geometry:geometry(),variant:state?.calibration_variant||'standard'});
    }
    await command('native_page_ready',{page:name});
  }finally{nativePageBusy=false;}
}
async function poll(){
 if(!api||busy)return;busy=true;
 const epoch=preferenceEpoch;
 try{const g=geometry(),key=JSON.stringify(g);if(geometryKey!==key){geometryKey=key;await command('geometry',{geometry:g});}
   const previewVisible=!document.hidden&&!$('preparation').classList.contains('hidden')&&!$('setupArea').classList.contains('hidden');
   const s=await api.snapshot(previewVisible);if(epoch===preferenceEpoch&&!preferenceSaving){render(s);await applyNativePage(s.native_page);}
 }catch(e){notice('Uygulama bağlantısı kesildi. Pencereyi yeniden aç.');for(const el of targetEls)fillFor(el).style.width='0%';}
 finally{busy=false;setTimeout(poll,16);}
}
// Gaze keyboard: keys are built once; labels, suggestions and text come from the snapshot.
const kbLayout=[
  [['sug0',6],['sug1',6],['sug2',6],['sug3',6]],
  Array.from({length:12},(_,c)=>['r0c'+c,2]),
  Array.from({length:11},(_,c)=>['r1c'+c,2,c?0:2]),
  [...Array.from({length:9},(_,c)=>['r2c'+c,2,c?0:3]),['backspace',4]],
  [['page',3],['shift',2],['dictation',3],['space',7],['period',2],['delete_word',3],['enter',4]],
];
const kbNames={backspace:'Sil',page:'Sayfa değiştir',shift:'Büyük harf',space:'Boşluk',period:'Nokta',delete_word:'Kelimeyi sil',enter:'Yeni satır',dictation:'Türkçe dikte'};
const kbEls={};let kbSent=null,kbSending=false,kbDictationError=null;
// Issue #160: per-user gesture times [min, max, default] in ms (preferences.GESTURE_TIMES).
const gestureTimes={wink_right_min_ms:[100,800,250],wink_left_min_ms:[200,1000,550],wink_max_ms:[500,2000,1000],long_blink_ms:[500,3000,1000],smile_hold_ms:[200,1500,400],mouth_open_hold_ms:[200,2000,500],pucker_hold_ms:[300,2000,800],brows_hold_ms:[200,1500,400]};
const gestureDefaults={wink_right:'right',wink_left:'left',smile:'left',mouth_open:'scroll',pucker:'recentre',brows:'double'};
const gestureEnabledDefaults={pucker:false};
const gestureOn=(p,g)=>p?.[g+'_enabled']??gestureEnabledDefaults[g]??true;
// The detection time that belongs to one gesture, e.g. pucker_hold_ms -> pucker.
const timeGesture=key=>{const g=key.replace(/_(min|hold)_ms$/,'');return g in gestureDefaults?g:null;};
for(const row of kbLayout)for(const [id,span,start] of row){
  const el=document.createElement('button');el.className='kb-key'+(id.startsWith('sug')?' kb-sug':/^r\d/.test(id)?'':' kb-ctl');
  el.dataset.key=id;el.style.gridColumn=(start?start+' / ':'')+'span '+span;
  const label=document.createElement('span');label.className='kb-label';
  const fill=document.createElement('span');fill.className='fill';
  el.append(label,fill);el.onclick=()=>command('key',{key:id});
  if(kbNames[id])el.setAttribute('aria-label',kbNames[id]);
  $('kbKeys').append(el);kbEls[id]=el;
}
function kbLayoutKey(s){return s.keyboard.suggestions_on+'|'+(s.preferences?.keyboard_size||'')+'|'+innerWidth+'x'+innerHeight;}
function kbRegions(){return Object.fromEntries(Object.entries(kbEls).filter(([,el])=>!el.classList.contains('gone')).map(([id,el])=>{const r=el.getBoundingClientRect();return [id,[r.x/innerWidth,r.y/innerHeight,r.width/innerWidth,r.height/innerHeight]];}));}
function renderKeyboard(s){
  const k=s.keyboard,label=(id,text)=>{const el=kbEls[id].firstChild;if(el.textContent!==text)el.textContent=text;};
  $('kbTarget').textContent=k.target;
  if($('kbText').textContent!==k.text){$('kbText').textContent=k.text;$('kbText').scrollTop=$('kbText').scrollHeight;}
  $('kbKeys').classList.toggle('nosug',!k.suggestions_on);
  k.rows.forEach((row,r)=>row.forEach((c,i)=>label('r'+r+'c'+i,c)));
  k.suggestions.forEach((word,i)=>{const el=kbEls['sug'+i];label('sug'+i,word);el.classList.toggle('gone',!k.suggestions_on);el.classList.toggle('empty',!word);el.disabled=!word;});
  label('backspace','⌫');label('page',k.page==='letters'?'?123':'ABC');label('shift','⇧');label('space','boşluk');label('period','.');label('delete_word','kelime sil');label('enter','↵ enter');label('dictation',({listening:'dinleniyor…',processing:'yazılıyor…'})[k.dictation]||'dikte');kbEls.dictation.classList.toggle('on',!!k.dictation);if(k.dictation_error&&k.dictation_error!==kbDictationError)notice('Dikte: '+k.dictation_error);kbDictationError=k.dictation_error;
  kbEls.shift.classList.toggle('on',k.shift&&k.page==='letters');
  for(const [id,el] of Object.entries(kbEls)){const on=id===s.dwell_target&&!s.paused;el.classList.toggle('focused',on);el.lastChild.style.width=(on?s.dwell_progress*100:0)+'%';}
  const st=k.stats,parts=[st.characters+' karakter'];
  if(st.words_per_minute)parts.push(st.words_per_minute.toFixed(1)+' kelime/dk');
  if(st.target_completed_s!=null)parts.push('Cümle tamamlandı: '+st.target_completed_s.toFixed(0)+' sn');
  $('kbStats').textContent=parts.join(' · ');
  $('kbPause').textContent=s.paused?'Devam et':'Duraklat';$('kbKeys').classList.toggle('paused',s.paused);
  $('kbTracking').textContent=!s.can_demo||s.camera!=='ready'?'Göz ayarı yok. Tuşlara tıklayarak deneyebilirsin.':s.paused?'Duraklatıldı':s.tracking?'Bakışın izleniyor':s.signal_status==='processing_delayed'?'İşlem gecikiyor. Bakışla seçim bekletiliyor.':'Geçerli bakış verisi bekleniyor.';
  const ring=s.gaze_ring,el=$('kbRing');el.classList.toggle('hidden',!ring);
  if(ring){el.style.width=el.style.height=ring.radius_px*2+'px';el.style.transform=`translate(${ring.point[0]*innerWidth-ring.radius_px}px,${ring.point[1]*innerHeight-ring.radius_px}px)`;el.classList.toggle('pulling',!!ring.target);}
  // Showing or hiding the suggestion row, or resizing, changes which keys gaze may select.
  const key=kbLayoutKey(s);
  if(acknowledged===s.token&&kbSent!==null&&kbSent!==key&&!kbSending){
    kbSending=true;
    requestAnimationFrame(()=>requestAnimationFrame(async()=>{try{if(state?.phase==='keyboard'){const now=kbLayoutKey(state);const r=await command('regions',{regions:kbRegions()});if(r?.ok)kbSent=now;}}finally{kbSending=false;}}));
  }
}
function fillFor(el){return el.querySelector('.fill')||el.parentElement.querySelector('.fill');}
function activateControl(id){
  const el=document.querySelector('[data-control="'+id+'"]');
  if(id==='title'||id==='search'){el.focus({preventScroll:true});$('webFeedback').textContent='Alan seçildi. İstersen klavyeyle yazabilirsin.';}
  if(id==='overview'||id==='notes'){
    for(const tab of document.querySelectorAll('.web-tab'))tab.classList.toggle('selected',tab===el);
    $('webSectionTitle').textContent=id==='overview'?'Bugünün notları':'Tüm notlar';
  }
  if(id==='reminder')el.setAttribute('aria-checked',String(el.getAttribute('aria-checked')!=='true'));
  if(id==='details'){const open=el.getAttribute('aria-expanded')!=='true';el.setAttribute('aria-expanded',String(open));$('webDetail').classList.toggle('expanded',open);}
  if(id==='clear'){$('webTitle').value='';$('webFeedback').textContent='Başlık temizlendi.';}
  if(id==='save'){const title=$('webTitle').value.trim();$('webNoteTitle').textContent=title||'Yeni not';$('webFeedback').textContent='Not bu deneme alanına eklendi.';}
}
for(const el of targetEls)el.addEventListener('click',async e=>{
  e.preventDefault();
  if(state?.phase==='demo'&&!state.paused){await act('pause');notice('Fareyle deneme: bakış ölçümü duraklatıldı. Devam et ile sürdürebilirsin.');}
  activateControl(el.dataset.control);
});
$('webSearch').addEventListener('input',()=>{
  const match=$('webNoteTitle').textContent.toLocaleLowerCase('tr').includes($('webSearch').value.toLocaleLowerCase('tr'));
  $('webCount').textContent=match?'1 not':'Eşleşme yok';
});
$('cameraStart').onclick=()=>act(['ready','loading'].includes(state?.camera)?'stop_camera':'camera');
const calibrate=variant=>act('calibrate',{geometry:geometry(),variant});
$('calibrate').onclick=()=>calibrate('standard');
$('quickCalibrate').onclick=()=>calibrate('quick');
for(const id of ['recalibrateReady','recalibrateResult'])$(id).onclick=()=>calibrate(state?.calibration_variant||'standard');
for(const id of ['desktopHome','desktopReady','desktopPractice','desktopResult'])$(id).onclick=()=>act(state?.desktop_active?'desktop_stop':'desktop_start');
for(const id of ['startDemo','again','practiceStart'])$(id).onclick=()=>act('demo');
for(const id of ['homeDemo','homeReady','homeResult'])$(id).onclick=()=>navigate('home');
for(const el of document.querySelectorAll('[data-page]'))el.onclick=()=>navigate(el.dataset.page);
$('practiceSetup').onclick=()=>navigate('calibration');
for(const el of document.querySelectorAll('[data-theme-choice]'))el.onclick=()=>saveAppearance({theme:el.dataset.themeChoice});
$('motionToggle').onclick=()=>saveAppearance({reduced_motion:!state?.preferences?.reduced_motion});
$('checkToggle').onclick=()=>saveAppearance({calibration_check:!state?.preferences?.calibration_check});
for(const el of document.querySelectorAll('[data-magnet]'))el.onclick=()=>saveAppearance({magnet_strength:el.dataset.magnet});
$('faceHoldToggle').onclick=()=>saveAppearance({face_hold:state?.preferences?.face_hold===false});
$('browserToggle').onclick=()=>saveAppearance({browser_fields:state?.preferences?.browser_fields===false});
for(const el of document.querySelectorAll('[data-kb-size]'))el.onclick=()=>saveAppearance({keyboard_size:el.dataset.kbSize});
for(const el of document.querySelectorAll('[data-desktop-kb-size]'))el.onclick=()=>saveAppearance({desktop_keyboard_size:el.dataset.desktopKbSize});
for(const el of document.querySelectorAll('[data-kb-position]'))el.onclick=()=>saveAppearance({keyboard_position:el.dataset.kbPosition});
for(const el of document.querySelectorAll('[data-gesture]'))el.onchange=()=>saveAppearance({[el.dataset.gesture]:el.value});
for(const el of document.querySelectorAll('[data-gesture-enabled]'))el.onclick=()=>{const g=el.dataset.gestureEnabled;saveAppearance({[g+'_enabled']:!gestureOn(state?.preferences,g)});};
for(const el of document.querySelectorAll('[data-scroll-stop-select]'))el.onchange=()=>saveAppearance({scroll_stop:el.value});
for(const el of document.querySelectorAll('[data-sensitivity]'))el.onclick=()=>saveAppearance({wink_sensitivity:el.dataset.sensitivity});
for(const el of document.querySelectorAll('[data-time]'))for(const b of el.querySelectorAll('button'))b.onclick=()=>{const key=el.dataset.time,[lo,hi,def]=gestureTimes[key],v=state?.preferences?.[key]??def;saveAppearance({[key]:Math.min(hi,Math.max(lo,v+50*Number(b.dataset.dir)))});};
$('gestureDefaults').onclick=()=>saveAppearance({wink_sensitivity:'medium',...Object.fromEntries(Object.entries(gestureTimes).map(([k,v])=>[k,v[2]]))});
$('suggestToggle').onclick=()=>saveAppearance({word_suggestions:state?.preferences?.word_suggestions===false});
$('pause').onclick=()=>act(state?.paused?'resume':'pause');
$('kbPause').onclick=()=>act(state?.paused?'resume':'pause');
$('navKeyboard').onclick=()=>act('keyboard');
$('homeKeyboard').onclick=()=>navigate('home');
$('retryCalibration').onclick=()=>act('retry_calibration');
$('cancelMeasure').onclick=()=>act('pause');
$('dismissError').onclick=()=>notice();
window.addEventListener('blur',()=>command('focus',{active:false}));
window.addEventListener('focus',()=>command('focus',{active:true}));
document.addEventListener('visibilitychange',()=>command('focus',{active:!document.hidden&&document.hasFocus()}));
document.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();act(state?.desktop_active?'desktop_stop':'pause');}});
function connect(){
  if(api||!window.pywebview?.api)return;
  api=window.pywebview.api;
  notice();
  command('focus',{active:document.hasFocus()});
  poll();
}
window.addEventListener('pywebviewready',connect);
show('preparation');
page('home');
appearance({theme:'lavender',reduced_motion:false});
connect();
setTimeout(()=>{if(!api)notice('Uygulama başlatılamadı. Pencereyi kapatıp yeniden aç.');},10000);
