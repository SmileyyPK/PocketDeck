'use strict';
Object.assign(strings, {
  gamepad: ['Gamepad', 'Pad'],
  padLayout: ['Button layout', 'Układ przycisków'],
  padOutput: ['Send input to', 'Wyjście'],
  padDriver: ['Windows · Xbox 360 / DualShock 4 (ViGEmBus)', 'Windows · Xbox 360 / DualShock 4 (ViGEmBus)'],
  padHid: ['macOS · Generic HID (requires permission)', 'macOS · Pad HID (wymaga uprawnienia)'],
  padDsu: ['Emulator · DSU', 'Emulator · DSU'],
  padKeys: ['Keyboard · active window', 'Klawiatura · aktywne okno'],
  padKeyMap: ['Left stick → WASD · Right stick / D-pad → arrows · Face → Space, K, J, I · Bumpers → Q, E · Triggers → Z, X · Select / Start → Tab, Enter · L3 / R3 → Shift, F. This sends keys to the active window.', 'Lewy drążek → WASD · Prawy / krzyżak → strzałki · Akcje → Spacja, K, J, I · Barki → Q, E · Spusty → Z, X · Select / Start → Tab, Enter · L3 / R3 → Shift, F. Klawisze trafiają do aktywnego okna.'],
  padDsuHint: ['In a compatible emulator, add a DSU controller at 127.0.0.1:26760. This mode does not create a system device.', 'W zgodnym emulatorze dodaj pad DSU pod adresem 127.0.0.1:26760. Ten tryb nie tworzy urządzenia systemowego.'],
  padHidHint: ['Both layouts use a generic HID controller. macOS may require an Apple-approved build.', 'Oba układy używają ogólnego kontrolera HID. macOS może wymagać wersji z uprawnieniem od Apple.'],
  padWinHint: ['Requires a separately installed ViGEmBus driver. Start the game after enabling the controller.', 'Wymaga osobno zainstalowanego sterownika ViGEmBus. Uruchom grę po włączeniu pada.'],
  padHidError: ['macOS did not allow virtual HID. Try DSU or keyboard.', 'macOS nie zezwolił na wirtualny HID. Wybierz DSU lub klawiaturę.'],
  padDriverError: ['Cannot connect to ViGEmBus. Check the driver or choose DSU or keyboard.', 'Brak połączenia z ViGEmBus. Sprawdź sterownik lub wybierz DSU albo klawiaturę.'],
  padKeysError: ['Keyboard unavailable. Check Accessibility permissions.', 'Klawiatura niedostępna. Sprawdź uprawnienia dostępności.'],
  padPortError: ['DSU port 26760 is unavailable.', 'Port DSU 26760 jest niedostępny.'],
  padEnable: ['Enable for this phone', 'Włącz dla tego telefonu'],
  padDisable: ['Disable gamepad', 'Wyłącz pad'],
  padOnly: ['One phone at a time, until disabled or restarted.', 'Jeden telefon naraz, do wyłączenia lub restartu.'],
  padSecure: ['Set up HTTPS on the laptop, then reconnect the phone.', 'Skonfiguruj HTTPS na laptopie i połącz telefon ponownie.'],
  padExit: ['Close', 'Zamknij'],
  padLive: ['Connected', 'Połączono'],
  padLost: ['Reconnecting…', 'Ponowne łączenie…'],
});
function padSetup(device) {
  showDialog('<h2>'+t('gamepad')+'</h2>');
  if (!state.secure) {
    modal.append(t('padSecure'),button(t('tlsSetup'),tlsSetup),button(t('cancel'),()=>modal.close()));
    return;
  }
  modal.insertAdjacentHTML('beforeend',`<label>${t('padLayout')}<select id="padLayout"><option value="xbox">Xbox</option><option value="ps">PlayStation</option></select></label>
    <label>${t('padOutput')}<select id="padOutput"><option value="native">${t(state.windows?'padDriver':'padHid')}</option><option value="dsu">${t('padDsu')}</option><option value="keys">${t('padKeys')}</option></select></label>
    <small id="padHint"></small><small>${t('padOnly')}</small><div role="alert" id="padError"></div>`);
  const layout=$('#padLayout'), mode=$('#padOutput');
  layout.value=device.gamepad?.layout || 'xbox';
  mode.value=device.gamepad?.mode || (state.windows?'native':'dsu');
  mode.onchange=()=>{
    $('#padError').textContent='';
    $('#padHint').textContent=t(mode.value==='keys'?'padKeyMap':mode.value==='dsu'?'padDsuHint':state.windows?'padWinHint':'padHidHint');
  };
  mode.onchange();
  const assign=async value=>{
    if(await send('gamepad',{device:device.id,layout:layout.value,mode:value})) modal.close();
  };
  modal.append(button(t('padEnable'),()=>assign(mode.value),'on'));
  if(device.gamepad)modal.append(button(t('padDisable'),()=>assign('off')));
  modal.append(button(t('cancel'),()=>modal.close()));
}
function syncGamepad(){
  const panel=$('#controller');
  if(panel && modal.open && panel.dataset.config!==JSON.stringify(state.gamepad)) modal.close();
  let launch=$('#launchPad');
  if(!state.gamepad || state.wait){launch?.remove();return;}
  if(!launch){
    launch=button(t('gamepad'),openGamepad,'on');
    launch.id='launchPad';
    $('#options').before(launch);
  }
  launch.textContent=t('gamepad');
}
function openGamepad(){
  const cfg=state.gamepad;
  if(!cfg)return;
  const ps=cfg.layout==='ps';
  const labels=ps?['×','○','□','△','L1','R1','Share','Options','L3','R3']:['A','B','X','Y','LB','RB','View','Menu','LS','RS'];
  labels.push('▲','▶','▼','◀',ps?'L2':'LT',ps?'R2':'RT');
  const key=i=>`<button data-pad-key="${i}">${labels[i]}</button>`;
  const diamond=(a,b,c,d)=>`<div class="diamond">${[a,b,c,d].map(key).join('')}</div>`;
  const stick=i=>`<div class="stick" data-stick="${i}"><i></i></div>`;
  showDialog(`<div id="controller" class="${cfg.layout}">
    <div class="padBar"><strong>${ps?'PlayStation':'Xbox'} · ${cfg.mode==='keys'?t('padKeys'):cfg.mode==='dsu'?'DSU':t('gamepad')}</strong><small id="padLink"></small><button id="padExit">${t('padExit')}</button></div>
    <div class="padShoulders">${key(14)}${key(4)}<span></span>${key(5)}${key(15)}</div>
    <div class="padControls">${ps?diamond(10,11,12,13):stick(0)}<div class="padMenu">${key(6)}${key(7)}</div>${diamond(3,1,0,2)}
    ${ps?stick(0):diamond(10,11,12,13)}<div class="padMenu">${key(8)}${key(9)}</div>${stick(1)}</div></div>`);
  const panel=$('#controller'),active=new Map();
  panel.dataset.config=JSON.stringify(cfg);
  $('#padExit').onclick=()=>modal.close();
  const ready=()=>socket?.readyState===1 && !offline && !document.hidden;
  function report(){
    const frame=[0,0,0,0,0,0,0];
    for(const entry of active.values()){
      const {el,x,y}=entry;
      if(el.dataset.stick!==undefined){
        const index=1+2*Number(el.dataset.stick);
        frame[index]=x;frame[index+1]=y;
      }else{
        const i=Number(el.dataset.padKey);
        if(i<14)frame[0]|=1<<i;
        else frame[i-9]=255;
      }
    }
    if(socket?.readyState===1 && socket.bufferedAmount<4096 && (ready()||!active.size))
      socket.send(JSON.stringify({kind:'gamepad',frame}));
  }
  function move(e){
    const entry=active.get(e.pointerId);
    if(!entry || entry.el.dataset.stick===undefined)return;
    const rect=entry.el.getBoundingClientRect(),r=rect.width*.36;
    const x=(e.clientX-rect.left-rect.width/2)/r,y=(e.clientY-rect.top-rect.height/2)/r;
    const length=Math.hypot(x,y),scale=length<.1?0:1/Math.max(1,length);
    entry.x=Math.round(x*scale*100);entry.y=Math.round(y*scale*100);
    entry.el.firstChild.style.transform=`translate(${entry.x*.36}%,${entry.y*.36}%)`;
  }
  function release(id){
    const entry=active.get(id);
    if(!entry)return;
    entry.el.classList.remove('held');
    if(entry.el.firstElementChild)entry.el.firstElementChild.style.transform='';
    active.delete(id);
  }
  panel.oncontextmenu=e=>e.preventDefault();
  panel.onpointerdown=e=>{
    const el=e.target.closest('[data-pad-key],[data-stick]');
    if(!el||!ready()||[...active.values()].some(a=>a.el===el))return;
    e.preventDefault();
    el.setPointerCapture(e.pointerId);
    active.set(e.pointerId,{el,x:0,y:0});
    el.classList.add('held');
    move(e);report();
  };
  panel.onpointermove=move;
  panel.onlostpointercapture=panel.onpointerup=panel.onpointercancel=e=>{
    if(active.has(e.pointerId)){release(e.pointerId);report();}
  };
  function reset(){
    for(const id of active.keys())release(id);
    report();
  }
  let last=0;
  const timer=setInterval(()=>{
    if(!ready()&&active.size)reset();
    const link=panel.querySelector('#padLink');
    link.textContent=t(ready()?'padLive':'padLost');
    if(active.size && Date.now()-last>=15){report();last=Date.now();}
  },16);
  window.addEventListener('blur',reset);
  window.addEventListener('pagehide',reset);
  modal.addEventListener('close',()=>{
    clearInterval(timer);reset();
    window.removeEventListener('blur',reset);
    window.removeEventListener('pagehide',reset);
    panel.remove();
  },{once:true});
}
