'use strict';
const $=s=>document.querySelector(s), root=$('#root'), modal=$('#modal');
const hash=new URLSearchParams(location.hash.slice(1)), demo=location.protocol==='file:';
const admin=demo||!!hash.get('admin')||sessionStorage.getItem('role')==='admin';
let key=hash.get('admin')||hash.get('join')||demo&&'preview'||sessionStorage.getItem('deck')||'';
let joining=hash.has('join'), settings=hash.has('settings'), busy=false, state, drag, toastTimer;
if(!demo) history.replaceState(null,'',location.pathname);
let undo=[], lastView='', offline=true;
const actions=['prev','next','timer','reset','down','play','up'];
const icons=['←','→','◷','↺','−','▶','+','★','◆','●'];
const colors=['#ff2a3d','#ab85ff','#44cdb0','#ffb04a','#65adff'];
const strings={
 prev:['Previous','Wstecz'],next:['Next','Dalej'],timer:['Start / pause','Start / pauza'],reset:['Reset','Wyzeruj'],
 down:['Quieter','Ciszej'],play:['Play / pause','Graj / pauza'],up:['Louder','Głośniej'],
 show:['Presentation','Prezentacja'],media:['Media','Multimedia'],edit:['Deck studio','Edytor panelu'],
 workspace:['Workspace','Przestrzeń robocza'],actions:['Controls','Kontrolki'],pair:['Pair phone','Połącz telefon'],
 scan:['Scan with your camera on the same trusted Wi-Fi. HTTP is unencrypted.','Zeskanuj aparatem w tej samej zaufanej sieci Wi-Fi. HTTP nie jest szyfrowane.'],
 wait:['Compare this code with your computer. Approve only if both match.','Porównaj kod z komputerem. Zatwierdź tylko identyczne kody.'],
 approve:['Approve','Zatwierdź'],reject:['Reject','Odrzuć'],disconnect:['Disconnect','Rozłącz'],paired:['Phone paired','Telefon sparowany'],
 ready:['Connected','Połączono'],lost:['Offline','Brak połączenia'],idle:['Waiting for phone','Czekam na telefon'],paused:['Phone asleep','Telefon nieaktywny'],
 demo:['Offline preview','Podgląd offline'],demoInfo:['Open PocketDeck on your computer to pair a phone. Preview edits last until reload.','Aby połączyć telefon, uruchom PocketDeck na komputerze. Zmiany w podglądzie znikają po odświeżeniu.'],
 noip:['No private IPv4 address. Connect to Wi-Fi and restart.','Brak prywatnego adresu IPv4. Połącz się z Wi-Fi i uruchom ponownie.'],
 revoked:['Scan a fresh QR code on the computer.','Zeskanuj nowy kod QR na komputerze.'],
 blocked:['Action failed. For slides, start Keynote on Mac or PowerPoint on Windows and keep the show in front.','Akcja nieudana. Uruchom pokaz Keynote na Macu lub PowerPoint na Windowsie i pozostaw na pierwszym planie.'],
 changed:['Refresh the panel and try again.','Odśwież panel i spróbuj ponownie.'],
 duplicate:['Duplicate','Duplikuj'],undo:['Undo','Cofnij'],rename:['Rename','Zmień nazwę'],remove:['Delete','Usuń'],cancel:['Cancel','Anuluj'],
 label:['Label','Etykieta'],save:['Save','Zapisz'],width:['Width','Szerokość'],icon:['Icon','Ikona'],color:['Color','Kolor'],
 resetQ:['Reset the timer?','Wyzerować stoper?'],deleteQ:['Delete profile?','Usunąć profil?'],
 tip:['Click a tile to edit. Drag to reorder.','Kliknij kafelek, aby go edytować. Przeciągnij, aby zmienić kolejność.'],
 add:['Click or drag onto the deck.','Kliknij lub przeciągnij na panel.'],full:['Deck full','Panel pełny'],
 settings:['Settings','Ustawienia'],quit:['Stop PocketDeck','Zatrzymaj PocketDeck'],done:['Stopped. You can close this tab.','Zatrzymano. Możesz zamknąć kartę.'],
 hint:['Slides: Keynote on macOS, PowerPoint on Windows. Playback: Music on Mac, media key on Windows. Stop the server here before closing the tab.','Slajdy: Keynote na macOS, PowerPoint na Windowsie. Muzyka: aplikacja Muzyka na Macu, klawisz multimedialny na Windowsie. Zatrzymaj serwer tutaj przed zamknięciem karty.'],
 active:['This phone can control the current deck.','Ten telefon może sterować aktywnym panelem.'],left:['Move left','Przenieś w lewo'],right:['Move right','Przenieś w prawo']
};
const t=k=>strings[k][(state?.config?.lang||state?.lang)==='pl'?1:0];
const esc=v=>String(v).replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
const clone=x=>JSON.parse(JSON.stringify(x));
const makeTile=a=>({action:a,label:'',icon:icons[actions.indexOf(a)],color:colors[0],width:['up','down'].includes(a)?1:2});
const preview={lang:'en',selected:0,profiles:[actions.slice(0,4),actions.slice(4)].map(list=>({name:'',tiles:list.map(makeTile)}))};
const profile=()=>state.config.profiles[state.config.selected];
const nameOf=(p,i)=>p.name||t(i?'media':'show');
function toast(msg){$('#toast').textContent=msg;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').textContent='',4200)}
function button(text,fn,cls=''){
 const b=document.createElement('button');b.textContent=text;b.className=cls;b.onclick=fn;return b
}
async function request(body){
 if(demo)return {config:body.config||state?.config||preview,rev:(state?.rev||0)+1,seconds:0};
 const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),8500);
 try{
  const res=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Deck':key},body:JSON.stringify(body),signal:controller.signal});
  if(!res.ok)throw res.status;
  return await res.json()
 }finally{clearTimeout(timeout)}
}
let stopped=false;
function status(text,ok=false){$('#status').textContent='● '+text;$('#status').className=ok?'ok':''}
let polling=null;
async function send(op='state',extra={}){
 if(op!=='state'&&polling)await polling;
 if(busy||stopped||((op==='tap'||op==='select')&&(offline||document.hidden)))return false;
 busy=true;
 try{
  const work=request({op,...extra});
  if(op==='state')polling=work.catch(()=>{});
  let next=await work;
  if(next.key){key=next.key;joining=false;sessionStorage.setItem('deck',key);next.wait=true}
  if(next.error){toast(t(next.error));state.seq=next.seq;return false}
  if(op==='quit'){stopped=true;modal.close();root.textContent=t('done');$('#options').hidden=true;status(t('lost'));return true}
  if(admin&&!demo){sessionStorage.setItem('deck',key);sessionStorage.setItem('role','admin')}
  offline=false;state=next;render();return true
 }catch(e){
  if(e===403){stopped=true;modal.close();root.innerHTML='<section class="center">'+t('revoked')+'</section>';status(t('lost'));sessionStorage.removeItem('deck')}
  else if(e===400||e===500)toast(t('changed'));
  else{offline=true;status(t('lost'));if(!state)root.textContent=t('lost')}
  return false
 }finally{busy=false;polling=null}
}
async function change(fn,remember=true){
 if(!state?.config||offline)return;
 const config=clone(state.config),old=clone(config);
 fn(config,config.profiles[config.selected]);
 if(config.profiles.length>16||config.profiles.some(p=>p.tiles.length>24))return toast(t('full'));
 if(busy&&!polling){toast(t('changed'));return}
 if(await send('save',{config,rev:state.rev})&&remember){undo.push(old);if(undo.length>30)undo.shift()}
}
function showDialog(html){modal.innerHTML=html;modal.showModal()}
function options(){
 showDialog('<h2>'+t('settings')+'</h2><div class="row" id="langs"></div><p>'+t('hint')+'</p>');
 for(const lang of ['en','pl'])$('#langs').append(button(lang.toUpperCase(),()=>{modal.close();change(c=>c.lang=lang)},state.config.lang===lang?'on':''));
 modal.append(button(t('cancel'),()=>modal.close()));
 if(!demo)modal.append(button(t('quit'),()=>send('quit'),'primary'))
}
function edit(i){
 const item=profile().tiles[i],rev=state.rev;
 showDialog(`<h2>${t(item.action)}</h2><label>${t('label')}</label><input id="label" maxlength="30" value="${esc(item.label)}" placeholder="${t(item.action)}">
 <div class="row"><label>${t('icon')} <select id="icon"></select></label><label>${t('width')} <select id="width"></select></label></div>
 <div id="colors" class="row" aria-label="${t('color')}"></div><div class="row" id="moves"></div>`);
 for(const [id,list] of [['icon',icons],['width',[1,2,3,4]]]){
  for(const x of list)$('#'+id).add(new Option(x,x,false,x===item[id]))
 }
 let color=item.color;
 for(const c of colors){
  const b=button(c===color?'✓':' ',()=>{color=c;for(const child of $('#colors').children)child.textContent=child===b?'✓':' '});
  b.style.background=c;b.style.color='#111';b.title=c;$('#colors').append(b)
 }
 const commit=fn=>{modal.close();if(rev===state.rev)change((c,p)=>fn(p.tiles));else toast(t('changed'))};
 for(const d of [-1,1])if(profile().tiles[i+d])$('#moves').append(button(t(d<0?'left':'right'),()=>commit(a=>a.splice(i+d,0,...a.splice(i,1)))));
 modal.append(button(t('save'),()=>commit(a=>Object.assign(a[i],{icon:$('#icon').value,width:+$('#width').value,label:$('#label').value,color})),'primary'),
  button(t('remove'),()=>commit(a=>a.splice(i,1))),button(t('cancel'),()=>modal.close()))
}
function phone(op,index){
 if(offline||(busy&&!polling)||document.hidden)return;
 send(op,{index,rev:state.rev,seq:state.seq+1})
}
function drawQR(url){
 const q=new QRCode(6,0);q.addData(url);q.make();
 const c=$('canvas'),ctx=c.getContext('2d');c.width=c.height=(q.moduleCount+8)*6;
 ctx.fillStyle='white';ctx.fillRect(0,0,c.width,c.height);ctx.fillStyle='#09090b';
 q.modules.forEach((row,y)=>row.forEach((on,x)=>{if(on)ctx.fillRect((x+4)*6,(y+4)*6,6,6)}))
}
function pairing(){
 const box=$('#pair');
 box.innerHTML='<h2>'+t(state.paired?'paired':'pair')+'</h2>';
 if(demo||!state.url){box.append(t(demo?'demoInfo':'noip'));return}
 if(state.paired||state.code){
  if(state.code){
   const code=state.code;
   box.innerHTML+='<div class="clock">'+code+'</div><p>'+t('wait')+'</p>';
   box.append(button(t('approve'),()=>send('approve',{code}),'primary'))
  }else box.append(t('active'));
  box.append(button(t(state.paired?'disconnect':'reject'),()=>send('disconnect')))
 }else{
  box.innerHTML+='<canvas></canvas><p>'+t('scan')+'</p><code>'+esc(state.url)+' · <span id="ttl"></span></code>';
  drawQR(state.url+'/#join='+state.invite)
 }
}
function render(){
 document.documentElement.lang=state.config?.lang||state.lang||'en';
 if(state.wait){root.innerHTML='<section class="center"><h2>PocketDeck</h2><div class="clock">'+state.code+'</div><p>'+t('wait')+'</p></section>';return}
 const cfg=state.config;
 status(t(demo?'demo':!admin||state.online?'ready':state.paired?'paused':'idle'),!!state.online||!admin);
 const view=[state.rev,state.invite,state.code,state.paired].join('/');
 if(view!==lastView){
  lastView=view;
  if(admin){
   $('#options').hidden=false;$('#options').title=t('settings');$('#options').onclick=options;
  }
  root.innerHTML=(admin?`<div class="hero"><div><div class="kicker">${t('workspace')} / 01</div><h1>${t('edit')}</h1></div><div id="tools" class="row"></div></div>`:'')+
   '<div class="tabs"></div><div class="'+(admin?'board':'')+'">'+
   (admin?`<aside><h2>${t('actions')}</h2><small>${t('add')}</small><div class="library"></div></aside>`:'')+
   '<section class="deck"><div class="clock" id="clock"></div><div class="grid"></div>'+(admin?'<small>'+t('tip')+'</small>':'')+'</section>'+(admin?'<aside id="pair"></aside>':'')+'</div>';
  cfg.profiles.forEach((p,i)=>$('.tabs').append(button(nameOf(p,i),()=>admin?change(c=>c.selected=i):phone('select',i),cfg.selected===i?'on':'')));
  if(admin){
   pairing();
   $('#tools').append(button('↶ '+t('undo'),async()=>{if(undo.length&&!busy&&await send('save',{rev:state.rev,config:undo[undo.length-1]}))undo.pop()}),
    button(t('duplicate'),()=>change((c,p)=>{const copy=clone(p);copy.name=(nameOf(p,c.selected).slice(0,26)+' '+(c.profiles.length+1));c.selected=c.profiles.push(copy)-1})));
   $('.tabs').append(button('✎',()=>{const name=prompt(t('rename'),nameOf(profile(),cfg.selected));if(name)change((c,p)=>p.name=name.slice(0,32))}));
   if(cfg.selected>1)$('.tabs').append(button('×',()=>{if(confirm(t('deleteQ')))change(c=>{c.profiles.splice(c.selected,1);c.selected=0})}));
   for(const a of actions){
    const b=button('',()=>change((c,p)=>p.tiles.push(makeTile(a))));
    b.innerHTML='<b>'+makeTile(a).icon+'</b>'+t(a)+'<span>+</span>';
    b.draggable=true;b.ondragstart=e=>{drag={a};e.dataTransfer.setData('text/plain',a)};b.ondragend=()=>drag=null;$('.library').append(b)
   }
   $('.deck').ondragover=e=>e.preventDefault();
   $('.deck').ondrop=e=>{
    e.preventDefault();if(!drag)return;
    const target=e.target.closest('.tile'),i=target?+target.dataset.index:profile().tiles.length;
    const source=drag;drag=null;
    change((c,p)=>{const obj=source.a?makeTile(source.a):p.tiles.splice(source.i,1)[0];p.tiles.splice(i,0,obj)})
   }
  }
  profile().tiles.forEach((item,i)=>{
   const b=button('',()=>{if(admin)edit(i);else if(item.action!=='reset'||confirm(t('resetQ')))phone('tap',i)},'tile');
   b.innerHTML='<strong>'+esc(item.icon)+'</strong>'+esc(item.label||t(item.action));
   b.style.setProperty('--c',item.color);b.style.gridColumn='span '+item.width;b.dataset.index=i;
   if(admin){b.draggable=true;b.ondragstart=e=>{drag={i};e.dataTransfer.setData('text/plain',String(i))};b.ondragend=()=>drag=null}
   $('.grid').append(b)
  });
  if(settings&&admin){settings=false;options()}
 }
 if($('#ttl'))$('#ttl').textContent=state.ttl+' s';
 $('#clock').textContent=[Math.floor(state.seconds/60),state.seconds%60].map(n=>String(n).padStart(2,'0')).join(':');
 $('#clock').classList.toggle('live',!!state.running)
}
if(!admin)document.body.classList.add('phone');
async function poll(){
 if(stopped)return;
 if(!document.hidden&&!busy)await send(joining?'join':'state');
 if(!demo)setTimeout(poll,document.hidden?2500:950)
}
document.addEventListener('visibilitychange',()=>{if(!demo){offline=true;if(!document.hidden&&!busy)send(joining?'join':'state')}});
poll();
