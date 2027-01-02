'use strict';
const $=id=>document.getElementById(id);
const names={overview:'Genel bakış',notes:'Notlar',search:'Notlarda ara',title:'Başlık',reminder:'Hatırlatıcı ekle',save:'Notu kaydet',details:'Ayrıntı',clear:'Temizle'};
const targetEls=[...document.querySelectorAll('.web-target')];
let appliedTrial=0;
let api=null,state=null,lastToken=null,acknowledged=null,busy=false,geometryKey='',userBusy=false,errorToken=null,activePage='home',preferenceEpoch=0,preferenceSaving=false,nativePageBusy=false,lastDesktopError=null,wasDesktop=false;
let roundIntroDone=null;
let cameraEpoch=0,cameraRequest=null,renderedModel=null,preview=null;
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
const pageLabels={home:'Ana sayfa',settings:'Ayarlar',help:'Yardım'};
function show(section){
  for(const id of ['preparation','ready','results','measurement','demo','keyboard']){
    $(id).classList.toggle('hidden',id!==section);
  }
}
function page(name){
  activePage=name;
  if(name==='settings')refreshMicrophones();
  for(const key of Object.keys(pageLabels))$(key+'Page').classList.toggle('hidden',key!==name);
  for(const el of document.querySelectorAll('[data-page]')){
    const selected=el.dataset.page===name;
    el.classList.toggle('on',selected);
    if(selected)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current');
  }
  $('pageLabel').textContent=pageLabels[name];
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
  $('qualityToggle').setAttribute('aria-checked',String(p.calibration_check===true));
  $('motionToggle').setAttribute('aria-checked',String(p.reduced_motion));
  $('suggestToggle').setAttribute('aria-checked',String(p.word_suggestions!==false));
  for(const el of document.querySelectorAll('[data-magnet]'))el.setAttribute('aria-pressed',String(el.dataset.magnet===(p.magnet_strength||'medium')));
  $('faceHoldToggle').setAttribute('aria-checked',String(p.face_hold!==false));
  $('eyeAssistToggle').setAttribute('aria-checked',String(state?.head_calibrated?state.control_mode==='hybrid':p.eye_assist===true));
  $('browserToggle').setAttribute('aria-checked',String(p.browser_fields!==false));
  document.documentElement.dataset.kbSize=p.keyboard_size||'medium';
  for(const el of document.querySelectorAll('[data-desktop-kb-size]'))el.setAttribute('aria-pressed',String(el.dataset.desktopKbSize===(p.desktop_keyboard_size||'small')));
  for(const el of document.querySelectorAll('[data-kb-position]'))el.setAttribute('aria-pressed',String(el.dataset.kbPosition===(p.keyboard_position||'auto')));
  for(const el of document.querySelectorAll('[data-gesture]')){el.value=p[el.dataset.gesture]||gestureDefaults[el.dataset.gesture];el.disabled=!gestureOn(p,el.dataset.gesture);}
  for(const el of document.querySelectorAll('[data-gesture-enabled]'))el.setAttribute('aria-checked',String(gestureOn(p,el.dataset.gestureEnabled)));
  for(const el of document.querySelectorAll('[data-sensitivity]'))el.setAttribute('aria-pressed',String(el.dataset.sensitivity===(p.wink_sensitivity||'medium')));
  for(const el of document.querySelectorAll('[data-time]')){const v=p[el.dataset.time]??gestureTimes[el.dataset.time][2];el.querySelector('output').textContent=(v/1000).toFixed(2).replace('.',',')+' sn';const [lo,hi]=gestureTimes[el.dataset.time],g=timeGesture(el.dataset.time),off=g!==null&&!gestureOn(p,g);el.querySelector('[data-dir="-1"]').disabled=off||v<=lo;el.querySelector('[data-dir="1"]').disabled=off||v>=hi;el.closest('.time-row').classList.toggle('gesture-off',off);}
}
const movementCues={
  wink_right:'Sağ gözünü kısa süre kapatıp aç. Sol gözün açık kalsın.',
  wink_left:'Sol gözünü kısa süre kapatıp aç. Sağ gözün açık kalsın.',
  smile:'Gülümse ve kısa süre tut.',
  mouth_open:'Ağzını aç ve kısa süre açık tut.',
  brows:'İki kaşını birlikte kaldır ve kısa süre tut.',
  pucker:'Islık çalar gibi dudaklarını büz ve kısa süre tut.',
};
let movementKey='';
function renderMovement(s){
  const step=s.movement,report=s.assessment,dialog=$('movementDialog');
  const key=JSON.stringify([s.camera,s.active_profile,step,report,s.movement_undo]);
  if(key===movementKey)return;
  movementKey=key;
  $('movementStart').disabled=['loading','stopping'].includes(s.camera);
  $('movementStart').textContent=s.camera==='ready'?'Testi başlat':'Kamerayı aç';
  if(step){
    $('movementStep').textContent=step.done?'Sonuçlar':step.name?'Hareket '+step.step+' / '+step.total:'Başlangıç';
    $('movementRepeat').textContent=step.name?'Deneme '+step.repeat+' / 3':'';
    [...$('movementTrack').children].forEach((bar,i)=>{
      bar.classList.toggle('current',i===step.step-1);
      bar.classList.toggle('past',step.done||i<step.step-1);
    });
    $('movementTitle').textContent=step.done?'Test tamamlandı':step.label;
    const cue=step.done?(step.reliable.length?'Üç denemede de algılanan hareketler: '+step.reliable.join(', ')+'.'
        :'Üç kez tutarlı algılanan hareket yok. Sonuçları inceleyip tekrar deneyebilirsin.')
      :step.warning||(!step.ready?'Hazırlan. Yüzünü rahat bırak.'
      :!step.name?'Dört saniye boyunca rahatça karşıya bak. Doğal şekilde göz kırpabilirsin.'
      :step.detected?'Algılandı. Şimdi yüzünü rahat bırak.'
      :movementCues[step.name]);
    if($('movementCue').textContent!==cue)$('movementCue').textContent=cue;
    $('movementMeter').hidden=!!step.done;
    $('movementMeter').value=step.progress||0;
    $('movementFeedback').textContent=step.done?(step.changes?step.changes+' ayar önerisi hazır. Kaydettikten sonra inceleyebilirsin.':'Önerilen ayar değişikliği yok.')
      :step.feedback||(step.name?'Her denemede hareketi bir kez yap.':'Önce yüzünün dinlenme hâlini ölçüyoruz.');
    $('movementSkip').hidden=!step.name;
    $('movementFinish').hidden=!step.done;
    if(!dialog.open){
      $('movementError').textContent='';
      dialog.showModal();
    }
    return;
  }
  if(dialog.open)dialog.close();
  $('movementResults').hidden=!report;
  if(!report)return;
  const rows=Object.entries(report.rows).map(([name,row])=>{
    const line=document.createElement('tr'),title=document.createElement('th');
    title.scope='row';
    const control=[...document.querySelectorAll('[data-gesture]')].find(el=>el.dataset.gesture===name);
    title.textContent=control.closest('.time-row').querySelector('h3').textContent;
    const duration=row.duration_ms===null?'—':row.duration_ms+' ms';
    line.append(title);
    const hits=row.skipped?'Atlandı':row.valid<3?'Yetersiz veri':row.hits+' / 3';
    for(const value of [hits,duration,row.false])line.insertCell().textContent=value;
    return line;
  });
  $('movementRows').replaceChildren(...rows);
  const reasons=report.reasons.length||s.movement_undo?report.reasons:['Bu sonuçlarla uygulanacak yeni bir öneri yok.'];
  $('movementReasons').replaceChildren(...reasons.map(reason=>{
    const item=document.createElement('li');
    item.textContent=reason;
    return item;
  }));
  $('movementApply').hidden=!Object.keys(report.patch).length;
  $('movementUndo').hidden=!s.movement_undo;
}
async function movementAction(action,extra={}){
  if(userBusy||!state)return;
  const r=await act('movement_'+action,{profile_id:state.active_profile,...extra});
  if(!r?.ok){
    $($('movementDialog').open?'movementError':'movementStatus').textContent=r?.message||'İşlem tamamlanamadı.';
    return;
  }
  $('movementStatus').textContent=({apply:'Öneriler uygulandı.',undo:'Önceki ayarlar geri yüklendi.'})[action]||'';
}
$('movementStart').onclick=()=>state.camera==='ready'?movementAction('start'):changeCamera(true);
$('movementSkip').onclick=()=>movementAction('skip',{name:state.movement.name});
$('movementFinish').onclick=()=>movementAction('finish');
$('movementCancel').onclick=()=>movementAction('cancel');
$('movementDialog').oncancel=e=>{e.preventDefault();movementAction('cancel');};
$('movementApply').onclick=()=>movementAction('apply',{id:state.assessment.id});
$('movementUndo').onclick=()=>movementAction('undo',{id:state.movement_undo});
let micNames=null,micRequest=0,micKey='';
async function refreshMicrophones(){
  if(!api)return;
  const request=++micRequest;
  $('micStatus').textContent='Mikrofonlar aranıyor…';
  try{
    const names=await api.list_microphones();
    if(request!==micRequest)return;
    micNames=names;
    micKey='';
  }catch{
    $('micStatus').textContent='Mikrofonlar listelenemedi.';
  }
}
function renderMicrophones(selected){
  if(!micNames)return;
  const key=JSON.stringify([selected,micNames]);
  if(key===micKey)return;
  micKey=key;
  const devices=new Set(micNames);
  if(selected)devices.add(selected);
  const options=[new Option('Otomatik','')];
  for(const name of devices){
    const option=new Option(name,name);
    option.disabled=micNames.filter(n=>n===name).length!==1;
    options.push(option);
  }
  $('microphone').replaceChildren(...options);
  $('microphone').value=selected;
  $('micStatus').textContent=selected&&micNames.filter(n=>n===selected).length!==1
    ?'Seçili mikrofon bulunamadı veya aynı adlı cihazlar var.'
    :micNames.length?'':'Mikrofon bulunamadı.';
}
$('refreshMics').onclick=refreshMicrophones;
$('microphone').onchange=async e=>{
  await saveAppearance({microphone:e.target.value});
  micKey='';
};
let profileKey='';
function renderProfiles(s){
  const key=JSON.stringify([s.active_profile,s.profiles]);
  if(profileKey!==key){
    profileKey=key;
    $('movementStatus').textContent='';
    $('profileList').replaceChildren(...s.profiles.map(p=>new Option(p.name,p.id)));
    $('profileList').value=s.active_profile;
    $('activeProfile').textContent='Profil · '+$('profileList').selectedOptions[0].text;
    $('profileName').value='';
    $('profileDelete').disabled=s.profiles.length===1;
    $('profileForm').hidden=true;
  }
  $('profileModeRow').hidden=s.model_name!=='head';
  const selected=s.target_mode||(s.can_demo?s.control_mode:s.preferences.preferred_mode);
  if(!preferenceSaving&&$('profileMode').value!==selected)$('profileMode').value=selected;
}
function editProfile(action){
  const form=$('profileForm'),input=$('profileName'),deleting=action==='profile_delete';
  const name=$('profileList').selectedOptions[0].text;
  form.dataset.action=action;
  form.hidden=false;
  $('profileStatus').textContent='';
  $('profilePrompt').textContent=deleting?name+' profili, ayarları ve kişisel sözlüğü silinsin mi?':'Profil adı';
  input.hidden=input.disabled=deleting;
  input.value=action==='profile_rename'?name:'';
  $('profileSubmit').textContent=deleting?'Evet, sil':'Kaydet';
  if(deleting)$('profileCancel').focus();else input.select();
}
async function changeProfile(action,payload){
  if(userBusy||preferenceSaving||!state)return;
  preferenceSaving=true;preferenceEpoch++;
  try{
    const r=await act(action,{...payload,profile_id:state.active_profile});
    if(r?.ok){
      $('profileForm').hidden=true;
      geometryKey='';
      render(await api.snapshot(false));
      $('profileStatus').textContent=r.message||'Etkin profil · '+$('profileList').selectedOptions[0].text;
    }else $('profileStatus').textContent=r?.message||'Profil kaydedilemedi.';
  }finally{preferenceEpoch++;preferenceSaving=false;}
}
$('profileNew').onclick=()=>editProfile('profile_create');
$('profileRename').onclick=()=>editProfile('profile_rename');
$('profileDelete').onclick=()=>editProfile('profile_delete');
$('profileCancel').onclick=()=>$('profileForm').hidden=true;
$('profileForm').onsubmit=e=>{
  e.preventDefault();
  changeProfile(e.currentTarget.dataset.action,{name:$('profileName').value,id:state.active_profile});
};
$('profileList').onchange=e=>{
  const id=e.target.value;
  e.target.value=state.active_profile;
  changeProfile('profile_switch',{id});
};
$('profileMode').onchange=e=>saveAppearance({preferred_mode:e.target.value});
async function saveAppearance(p){
  if(userBusy)return;
  preferenceSaving=true;preferenceEpoch++;
  try{
    const r=await act('preferences',{...p,profile_id:state.active_profile});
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
function renderModel(name){
  if(renderedModel===name)return;
  renderedModel=name;
  const head=name==='head';
  document.title='Eye Tracker · '+({mgaze:'MGaze',unigaze:'UniGaze',mpiifacegaze:'MPIIFaceGaze ResNet-18',head:'Kafa imleci'}[name]);
  document.querySelector('#stepCalibration p').textContent=head
    ?'Beliren noktayı burnunla göster. Nokta değişene kadar başını sabit tut.'
    :'Beliren noktanın merkezine bak. Nokta değişene kadar bakışını orada tut.';
  $('desktopStepCopy').textContent=head
    ?'Başını hareket ettirerek imleci yönlendir. Komutlar ekranın sağ kenarında.'
    :'Bakışınla imleci yönlendir. Komutlar ekranın sağ kenarında.';
  $('readyCopy').textContent=head
    ?'İmleci baş hareketlerinle yönlendirebilirsin. Masaüstünde komutlar ekranın sağ kenarında.'
    :'İmleci bakışınla yönlendirebilirsin. Masaüstünde komutlar ekranın sağ kenarında.';
  $('trialCopy').textContent=head
    ?'Denemede imleci hedefin üzerinde tut. Çizgi dolunca seçim yapılır.'
    :'Denemede hedefe bakışını sabitle. Çizgi dolunca seçim yapılır.';
  $('helpCalibration').textContent=head
    ?'Her noktayı burnunla göster ve nokta değişene kadar başını sabit tut.'
    :'Her noktanın merkezine bak ve nokta değişene kadar bakışını orada tut.';
  $('helpPointer').textContent=head
    ?'Burnunu ekranda ulaşmak istediğin yere doğru çevir. İmleç kayarsa rahat oturuşuna dönüp ekranın ortasına yönel ve R tuşunu basılı tut.'
    :'Ekranda ulaşmak istediğin yere bak. Yüzünü kameraya dönük tut ve bakışını hedefe sabitle.';
  $('helpScroll').textContent=head
    ?'Kaydırırken başını aşağı eğ veya yukarı kaldır. Bitirmek için ağzını yeniden aç ya da gözlerini kapalı tut.'
    :'Kaydırmak için sağ kenardaki menüden yönü seç.';
}
const roundIntro=s=>s.phase==='calibration'&&s.index===0&&roundIntroDone!==s.token;
function renderEyeAssist(s){
  $('eyeAssistRow').hidden=s.model_name!=='head';
  const on=s.model_name==='head'&&(s.calibration_kind
    ?s.calibration_kind!=='head'
    :s.control_mode!=='head'||(!s.can_demo&&s.preferences.preferred_mode!=='head'));
  const eyeOnly=(s.target_mode||(s.can_demo?s.control_mode:s.preferences.preferred_mode))==='eye';
  const text=!on?''
    :s.camera!=='ready'?'Göz modeli kamerayla birlikte başlar.'
    :s.eye_status==='error'&&eyeOnly?'Göz modeli çalışmadı. Ayarlardan baş kontrolünü seçebilirsin.'
    :s.eye_status==='error'?'Göz modeli çalışmadı, imleç yalnız başınla hareket eder. '+(s.eye_error||'')
    :s.eye_status!=='ready'?'Göz modeli hazırlanıyor… İlk açılış bir dakika sürebilir.'
    :s.eye_calibrated?'Göz kontrolü hazır.'
    :'Göz modeli hazır. Kullanmak için kalibrasyonu yenile.';
  if(on&&s.camera==='ready'&&['off','loading'].includes(s.eye_status))$('calibrate').disabled=true;
  if($('eyeAssistStatus').textContent!==text)$('eyeAssistStatus').textContent=text;
  const badge=on&&s.camera==='ready'?text:'';
  if($('eyeBadge').textContent!==badge)$('eyeBadge').textContent=badge;
  $('eyeBadge').hidden=!badge;
  if(s.model_name==='head'){
    $('desktopStepCopy').textContent=eyeOnly?'İmleci bakışınla yönlendir. Komutlar ekranın sağ kenarında.'
      :'Başını hareket ettirerek imleci yönlendir. Komutlar ekranın sağ kenarında.';
    const step=s.calibration_kind==='eye'||(!s.calibration_kind&&eyeOnly)?'Başını sabit tut ve noktayı yalnız gözlerinle izle.'
      :on?'Önce noktayı burnunla göster ve ona bak. Sonraki turda başını sabit tut, yalnız gözlerinle bak.'
      :'Beliren noktayı burnunla göster. Nokta değişene kadar başını sabit tut.';
    const copy=document.querySelector('#stepCalibration p');
    if(copy.textContent!==step)copy.textContent=step;
    const ready=s.control_mode==='eye'?'Göz kontrolü hazır. İmleci bakışlarınla yönlendirebilirsin.'
      :!on?'İmleci baş hareketlerinle yönlendirebilirsin. Masaüstünde komutlar ekranın sağ kenarında.'
      :s.eye_calibrated?'Hedefe bak, imleç yaklaşsın. Sonra başını az oynatarak tam yerine getir. Masaüstünde komutlar ekranın sağ kenarında.'
      :'Göz turu tamamlanmadı. İmleç yalnız baş hareketlerinle çalışır. Göz kontrolü için kalibrasyonu yenile.';
    if($('readyCopy').textContent!==ready)$('readyCopy').textContent=ready;
  }
}
function renderCamera(s){
  const camera=cameraRequest||s.camera;
  const ready=camera==='ready';
  const delayed=ready&&s.signal_status==='processing_delayed';
  const pending=camera==='loading'||camera==='stopping';
  const badge=$('cameraBadge');
  const cameraStatus=$('cameraStatus');
  const status={
    off:'Kamera kapalı',
    loading:'Kamera hazırlanıyor',
    ready:'Kamera açık',
    stopping:'Kamera kapanıyor',
    error:'Kamera açılamadı'
  }[camera];
  if(cameraStatus.textContent!==status)cameraStatus.textContent=status;
  cameraStatus.classList.toggle('failed',camera==='error');
  cameraStatus.classList.toggle('tracking',ready);
  cameraStatus.classList.toggle('loading',pending);
  const faceStatus=ready
    ?(delayed?'Yüz algılandı · İşlem gecikiyor':s.tracking?'Yüz algılandı':'Yüz aranıyor')
    :'Yüz takibi kapalı';
  if(badge.textContent!==faceStatus)badge.textContent=faceStatus;
  badge.classList.toggle('tracking',ready&&s.tracking);
  const button=$('cameraStart');
  button.disabled=pending;
  button.textContent={ready:'Kamerayı kapat',loading:'Kamera açılıyor…',stopping:'Kamera kapanıyor…'}[camera]||'Kamerayı aç';
  button.className=ready||camera==='stopping'?'quiet':'primary';
  $('calibrate').hidden=camera==='loading';
  $('calibrate').disabled=!ready||(!s.tracking&&!delayed);
  $('cancelCamera').hidden=camera!=='loading';
  $('cancelCamera').disabled=!!cameraRequest;
  $('calibrate').className=ready&&!s.can_demo?'primary':'quiet';
  for(const id of ['desktopHome','desktopReady','desktopResult']){
    $(id).hidden=!s.desktop_available;
    $(id).disabled=!ready||!s.can_demo;
    $(id).textContent=s.desktop_active?'Masaüstü kontrolünü bitir':'Masaüstünü kontrol et';
  }
  $('desktopHome').className=ready&&s.can_demo?'primary':'quiet';
  $('settingsDesktopActions').hidden=!(ready&&s.can_demo&&s.desktop_active&&s.desktop_available);
  $('stepCamera').className=ready?'done':'current';
  $('stepCalibration').className=ready?(s.can_demo?'done':'current'):'';
  $('stepDesktop').className=ready&&s.can_demo?'current':'';
  if(ready&&s.preview){
    if(!preview){
      preview=document.createElement('img');
      preview.alt='Canlı kamera önizlemesi';
      $('cameraFrame').prepend(preview);
    }
    if(preview.src!==s.preview)preview.src=s.preview;
    $('cameraPlaceholder').classList.add('hidden');
  }else{
    preview?.remove();
    preview=null;
    $('cameraPlaceholder').classList.remove('hidden');
  }
  $('cameraFormat').textContent=ready&&s.preview&&s.capture_size
    ?s.capture_size.join(' × ')+(Number.isFinite(s.capture_fps)?' · '+Math.round(s.capture_fps)+' FPS':'')
    :'';
  renderFaceTracking(ready&&s.tracking&&s.preview?s.face_preview:null,s.capture_size);
}
function renderFaceTracking(points,size){
  const overlay=$('faceTracking');
  const visible=Boolean(points?.length&&size);
  overlay.classList.toggle('hidden',!visible);
  if(!visible){
    if(overlay.childElementCount)overlay.replaceChildren();
    return;
  }
  const [width,height]=size;
  overlay.setAttribute('viewBox',`0 0 ${width} ${height}`);
  const radius=Math.min(width,height)*.0045;
  while(overlay.childElementCount>points.length)overlay.lastElementChild.remove();
  points.forEach(([x,y],index)=>{
    let dot=overlay.children[index];
    if(!dot){
      dot=document.createElementNS('http://www.w3.org/2000/svg','circle');
      dot.setAttribute('vector-effect','non-scaling-stroke');
      overlay.append(dot);
    }
    dot.setAttribute('cx',x*width);
    dot.setAttribute('cy',y*height);
    dot.setAttribute('r',radius);
  });
}
function renderQuality(s){
  const panel=$('qualityResults');
  const results=Object.entries(s.quality||{});
  panel.replaceChildren();
  panel.hidden=!results.length;
  $('recalibrateReady').hidden=s.model_name==='head'&&Boolean(s.quality?.[s.control_mode]);
  for(const [method,result] of results){
    const name=method==='head'?'Baş':'Göz';
    const row=document.createElement('div');
    row.className='setting-row';
    const copy=document.createElement('div');
    const title=document.createElement('h3');
    const error=result.mean_px===null?'Hata hesaplanamadı':result.mean_px.toLocaleString('tr-TR',{maximumFractionDigits:1})+' px ortalama hata';
    title.textContent=name+' · '+(result.skipped?'Kontrol atlandı':error+' · '+result.n+' geçerli ölçüm');
    copy.append(title);
    if(!result.skipped&&(!result.sufficient||result.mean_px>20)){
      const note=document.createElement('p');
      note.textContent=!result.sufficient
        ?'Ölçüm yetersiz. Her noktada en az 5 ölçüm gerekiyor.'
        :'Hata 20 px geliştirme hedefini aşıyor. Bu hedef henüz doğrulanmadı.';
      copy.append(note);
    }
    row.append(copy);
    if(s.model_name==='head'){
      const retry=document.createElement('button');
      retry.className='quiet';
      retry.textContent=name+' kalibrasyonunu yenile';
      retry.disabled=method!==s.control_mode;
      retry.onclick=()=>act('retry_quality',{method});
      row.append(retry);
    }
    panel.append(row);
  }
}
function render(s){
  state=s;
  renderModel(s.model_name);
  const phase=s.phase;
  const measurement=['calibration','calibration_retry','check','fitting'].includes(phase);
  if(lastToken!==s.token){
    lastToken=s.token;acknowledged=null;
    show(measurement?'measurement':['ready','demo','results','keyboard'].includes(phase)?phase:'preparation');
    if(phase==='results')results(s);
    if(phase==='ready')renderQuality(s);
    if(phase==='error')page('home');
  }
  if(wasDesktop&&!s.desktop_active)geometryKey='';
  wasDesktop=s.desktop_active;
  if(s.desktop_error&&s.desktop_error!==lastDesktopError)notice(s.desktop_error);
  lastDesktopError=s.desktop_error;
  if(phase==='error'&&errorToken!==s.token){errorToken=s.token;notice(s.message);}
  renderProfiles(s);
  renderMicrophones(s.preferences.microphone);
  renderMovement(s);
  appearance(s.preferences);
  renderCamera(s);
  renderEyeAssist(s);
  if(measurement){
    $('checkInstruction').hidden=phase!=='check';
    $('checkInstruction').textContent=s.check_method==='head'
      ?'Baş kontrolü · Noktayı burnunla göster ve sabit tut.'
      :'Göz kontrolü · Başını sabit tut ve noktaya bak.';
    $('cancelMeasure').textContent=phase==='check'?'Kontrolü atla · Esc':'Kalibrasyonu bitir · Esc';
    $('calibrationRetry').classList.toggle('hidden',phase!=='calibration_retry');
    $('retryMessage').textContent=s.message||'';
    $('fitting').classList.toggle('hidden',phase!=='fitting');
    const intro=roundIntro(s);
    const headRound=s.model_name==='head'&&s.calibration_stage==='head';
    $('headRound').classList.toggle('hidden',!intro||!headRound);
    $('eyeRound').classList.toggle('hidden',!intro||headRound);
    $('fixation').classList.toggle('hidden',!s.point||intro);
    if(s.point){
      $('fixation').style.left=s.point[0]*100+'%';$('fixation').style.top=s.point[1]*100+'%';
      $('fixation').classList.toggle('label-above',s.point[1]>=.8);
      $('measureLabel').style.left=(12+Math.max(110,Math.min(innerWidth-110,s.point[0]*innerWidth))-s.point[0]*innerWidth)+'px';
    }
    const m=s.measurement;
    if(m){$('measureLabel').textContent=(m.phase==='calibration'?(s.calibration_stage==='eye'?'Göz turu':'Kalibrasyon'):'Kontrol')+' '+m.index+'/'+m.total+' · '+(m.sample_based?m.samples+'/'+m.required_samples+' örnek':m.remaining_s.toFixed(1)+' sn');$('measureProgress').style.width=m.remaining_fraction*100+'%';}
  }
  if(s.trials.length<appliedTrial)appliedTrial=0;
  while(appliedTrial<s.trials.length){const trial=s.trials[appliedTrial++];if(trial.selected)activateControl(trial.selected);}
  if(phase==='demo'){
    const head=s.model_name==='head'&&s.control_mode!=='eye';
    $('instruction').textContent=s.paused?'Mola veriyoruz.':s.instruction||'“'+names[s.expected]+'” öğesini seç.';
    $('trialInfo').textContent=s.paused?'Hazır olduğunda Devam et düğmesine bas.':`Adım ${s.index+1} / ${s.total_trials} · `+(head?'İmleci burnunla istenen öğeye getir ve tut. Kayarsa R tuşunu basılı tut.':'İstenen öğeye bakışını sabitle.');
    $('pause').textContent=s.paused?'Devam et':'Duraklat';$('targets').classList.toggle('paused',s.paused);
    $('trackingLabel').textContent=s.paused?'Duraklatıldı':s.tracking?(head?'Yüz izleniyor':'Bakış izleniyor'):s.signal_status==='processing_delayed'?'İşlem gecikiyor. Seçim bekletiliyor.':'Yüz aranıyor.';
    for(const el of targetEls){const on=el.dataset.control===s.dwell_target&&!s.paused;el.classList.toggle('focused',on);fillFor(el).style.width=(on?s.dwell_progress*100:0)+'%';}
    const ring=s.gaze_ring;$('gazeRing').classList.toggle('hidden',!ring);
    if(ring){const el=$('gazeRing');el.style.width=el.style.height=ring.radius_px*2+'px';el.style.transform=`translate(${ring.point[0]*innerWidth-ring.radius_px}px,${ring.point[1]*innerHeight-ring.radius_px}px)`;el.classList.toggle('pulling',!!ring.target);}
    const t=s.trials.at(-1);$('lastTrial').textContent=t?`Önceki: ${t.outcome==='correct'?'doğru':t.outcome==='incorrect'?'yanlış':'süre doldu'}`:'';
  }
  if(phase==='keyboard'&&s.keyboard)renderKeyboard(s);
  if(acknowledged!==s.token&&roundIntro(s)){
    // Read the instruction first; the point appears and is measured afterwards.
    const token=s.token;acknowledged=token;
    setTimeout(()=>{if(acknowledged===token){roundIntroDone=token;acknowledged=null;}},4000);
  }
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
  if(name==='calibration'&&['eye','full'].includes(state.calibration_kind)&&['off','loading'].includes(state.eye_status)){
    show('preparation');
    page('home');
    return;
  }
  nativePageBusy=true;
  try{
    show('preparation');
    page(name==='calibration'?'home':name);
    if(name==='calibration'){
      await command('focus',{active:true});
      await command('calibrate',{geometry:geometry(),variant:calibrationVariant(),request_epoch:state.control_epoch});
    }
    await command('native_page_ready',{page:name});
  }finally{nativePageBusy=false;}
}
async function poll(){
 if(!api||busy)return;busy=true;
 const epoch=preferenceEpoch,cameraVersion=cameraEpoch;
 try{const g=geometry(),key=JSON.stringify(g);if(geometryKey!==key){geometryKey=key;await command('geometry',{geometry:g});}
   const previewVisible=!document.hidden&&!$('preparation').classList.contains('hidden')&&activePage==='home';
   const s=await api.snapshot(previewVisible);
   if(epoch===preferenceEpoch&&!preferenceSaving&&cameraVersion===cameraEpoch&&!cameraRequest){
     render(s);
     await applyNativePage(s.native_page);
   }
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
async function changeCamera(turnOn){
  if(!state||userBusy||cameraRequest||state.camera==='stopping')return;
  cameraRequest=turnOn?'loading':'stopping';
  cameraEpoch++;
  renderCamera(state);
  try{
    const r=await act(turnOn?'camera':'stop_camera');
    if(r?.ok)state.camera=r.camera||cameraRequest;
  }finally{
    cameraRequest=null;
    cameraEpoch++;
    renderCamera(state);
  }
}
$('cameraStart').onclick=()=>{
  if(state&&state.camera!=='loading')return changeCamera(state.camera!=='ready');
};
$('cancelCamera').onclick=()=>{
  if(state?.camera==='loading')return changeCamera(false);
};
const calibrationVariant=()=>state?.model_name==='mgaze'?'standard':'quick';
const calibrate=()=>act('calibrate',{geometry:geometry(),variant:calibrationVariant()});
for(const id of ['calibrate','recalibrateReady','recalibrateResult'])$(id).onclick=calibrate;
for(const id of ['desktopHome','desktopReady','desktopResult'])$(id).onclick=()=>act(state?.desktop_active?'desktop_stop':'desktop_start');
$('returnDesktop').onclick=()=>act('desktop_start');
for(const id of ['startDemo','again'])$(id).onclick=()=>act('demo');
for(const id of ['homeDemo','homeReady','homeResult'])$(id).onclick=()=>navigate('home');
for(const el of document.querySelectorAll('[data-page]'))el.onclick=()=>navigate(el.dataset.page);
for(const el of document.querySelectorAll('[data-theme-choice]'))el.onclick=()=>saveAppearance({theme:el.dataset.themeChoice});
$('qualityToggle').onclick=()=>saveAppearance({calibration_check:!state.preferences.calibration_check});
$('motionToggle').onclick=()=>saveAppearance({reduced_motion:!state?.preferences?.reduced_motion});
for(const el of document.querySelectorAll('[data-magnet]'))el.onclick=()=>saveAppearance({magnet_strength:el.dataset.magnet});
$('faceHoldToggle').onclick=()=>saveAppearance({face_hold:state?.preferences?.face_hold===false});
$('eyeAssistToggle').onclick=()=>saveAppearance({eye_assist:$('eyeAssistToggle').getAttribute('aria-checked')!=='true'});
$('browserToggle').onclick=()=>saveAppearance({browser_fields:state?.preferences?.browser_fields===false});
for(const el of document.querySelectorAll('[data-desktop-kb-size]'))el.onclick=()=>saveAppearance({desktop_keyboard_size:el.dataset.desktopKbSize});
for(const el of document.querySelectorAll('[data-kb-position]'))el.onclick=()=>saveAppearance({keyboard_position:el.dataset.kbPosition});
for(const el of document.querySelectorAll('[data-gesture]'))el.onchange=()=>saveAppearance({[el.dataset.gesture]:el.value});
for(const el of document.querySelectorAll('[data-gesture-enabled]'))el.onclick=()=>{const g=el.dataset.gestureEnabled;saveAppearance({[g+'_enabled']:!gestureOn(state?.preferences,g)});};
for(const el of document.querySelectorAll('[data-sensitivity]'))el.onclick=()=>saveAppearance({wink_sensitivity:el.dataset.sensitivity});
for(const el of document.querySelectorAll('[data-time]'))for(const b of el.querySelectorAll('button'))b.onclick=()=>{const key=el.dataset.time,[lo,hi,def]=gestureTimes[key],v=state?.preferences?.[key]??def;saveAppearance({[key]:Math.min(hi,Math.max(lo,v+50*Number(b.dataset.dir)))});};
$('gestureDefaults').onclick=()=>saveAppearance({wink_sensitivity:'medium',...Object.fromEntries(Object.entries(gestureTimes).map(([k,v])=>[k,v[2]]))});
$('suggestToggle').onclick=()=>saveAppearance({word_suggestions:state?.preferences?.word_suggestions===false});
$('pause').onclick=()=>act(state?.paused?'resume':'pause');
$('kbPause').onclick=()=>act(state?.paused?'resume':'pause');
$('homeKeyboard').onclick=()=>navigate('home');
$('retryCalibration').onclick=()=>act('retry_calibration');
function cancelMeasurement(){
  return state?.phase==='check'?act('skip_check',{token:state.token}):act('pause');
}
$('cancelMeasure').onclick=cancelMeasurement;
$('dismissError').onclick=()=>notice();
window.addEventListener('blur',()=>command('focus',{active:false}));
window.addEventListener('focus',()=>command('focus',{active:true}));
document.addEventListener('visibilitychange',()=>command('focus',{active:!document.hidden&&document.hasFocus()}));
document.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();if(!e.repeat){if(state?.movement)movementAction('cancel');else if(state?.desktop_active)act('desktop_stop');else if(!$('profileForm').hidden)$('profileForm').hidden=true;else cancelMeasurement();}}});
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
