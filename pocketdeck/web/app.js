'use strict';
const $ = (s) => document.querySelector(s),
  root = $('#root'),
  modal = $('#modal');
const hash = new URLSearchParams(location.hash.slice(1)),
  demo = location.protocol === 'file:';
const admin = demo || !!hash.get('admin') || sessionStorage.getItem('role') === 'admin';
let key =
  hash.get('admin') ||
  hash.get('join') ||
  (demo && 'preview') ||
  sessionStorage.getItem('deck') ||
  localStorage.getItem('trusted') ||
  '';
let joining = hash.has('join'),
  settings = hash.has('settings'),
  busy = false,
  state,
  drag,
  toastTimer;
if (!demo) history.replaceState(null, '', location.pathname);
let undo = [],
  lastView = '',
  offline = true;
const actions = ['prev', 'next', 'timer', 'reset', 'down', 'play', 'up'];
const icons = ['←', '→', '◷', '↺', '−', '▶', '+', '★', '◆', '●'];
const colors = ['#ff2a3d', '#ab85ff', '#44cdb0', '#ffb04a', '#65adff'];
let editing = false;
const strings = {
  syncError: [
    'Cannot sync. Check the shared layout file.',
    'Synchronizacja nieudana. Sprawdź wspólny plik układów.',
  ],
  view: ['View only', 'Podgląd'],
  control: ['Control', 'Sterowanie'],
  editRole: ['Edit layout', 'Edycja układu'],
  trust: ['Remember on this browser', 'Zapamiętaj w tej przeglądarce'],
  invite: ['Add device', 'Dodaj urządzenie'],
  spotifyConnect: ['Connect Spotify', 'Połącz Spotify'],
  spotifyDisconnect: ['Disconnect Spotify', 'Odłącz Spotify'],
  spotifyHint: [
    'Register this redirect in your Spotify app, enter its Client ID and approve in the browser.',
    'Dodaj ten adres powrotu w aplikacji Spotify, wpisz Client ID i zatwierdź dostęp w przeglądarce.',
  ],
  spotify_off: ['Disconnected', 'Rozłączono'],
  spotify_connected: ['Connected', 'Połączono'],
  spotify_connecting: ['Waiting for approval', 'Oczekiwanie na zgodę'],
  spotify_failed: [
    'Connection failed. Check the player and reconnect.',
    'Błąd połączenia. Sprawdź odtwarzacz i połącz ponownie.',
  ],
  autoTls: ['Set up HTTPS automatically', 'Skonfiguruj HTTPS automatycznie'],
  advancedTls: ['Advanced settings', 'Ustawienia zaawansowane'],
  autoHint: [
    'Create a local certificate or display its QR code again. This replaces manual HTTPS settings. Use a trusted Wi-Fi network.',
    'Utwórz lokalny certyfikat lub ponownie wyświetl jego kod QR. Ta opcja zastąpi ręczne ustawienia HTTPS. Użyj zaufanej sieci Wi-Fi.',
  ],
  noTlsAddress: ['Connect to a private network and restart without HTTPS flags.', 'Połącz się z siecią prywatną i uruchom aplikację ponownie bez parametrów HTTPS.'],
  scanTls: [
    'Scan within 5 minutes on the same Wi-Fi. Only trust the downloaded CA if its SHA-256 fingerprint matches. A trusted CA can certify other sites too.',
    'Zeskanuj w ciągu 5 minut w tej samej sieci Wi-Fi. Zaufaj pobranemu certyfikatowi CA tylko po porównaniu odcisku SHA-256. Zaufany urząd może też wystawiać certyfikaty dla innych stron.',
  ],
  phoneTls: [
    'iPhone: install the profile in Settings, then enable trust under General → About → Certificate Trust Settings. Android: in Security settings choose Install certificate → CA certificate.',
    'iPhone: zainstaluj profil w Ustawieniach i włącz zaufanie w Ogólne → To urządzenie → Ustawienia zaufania certyfikatów. Android: w ustawieniach zabezpieczeń wybierz Zainstaluj certyfikat → Certyfikat CA.',
  ],
  finishTls: ['Quit and reopen PocketDeck, then scan the pairing QR code.', 'Zamknij całkowicie PocketDeck i uruchom ponownie. Potem zeskanuj kod parowania.'],
  tlsSetup: ['HTTPS settings', 'Ustawienia HTTPS'],
  tlsHint: [
    'Enter local paths to a matching certificate and key. The certificate must be trusted by the phone and match the host.',
    'Wpisz lokalne ścieżki do certyfikatu i klucza. Certyfikat musi być zaufany na telefonie i pasować do adresu komputera.',
  ],
  invalidTls: [
    'Check the local certificate, key and host.',
    'Sprawdź lokalny certyfikat, klucz i adres komputera.',
  ],
  restartTls: [
    'Saved. Restart PocketDeck to use HTTPS.',
    'Zapisano. Uruchom PocketDeck ponownie, aby włączyć HTTPS.',
  ],
  hostName: ['DNS name (optional)', 'Nazwa DNS (opcjonalna)'],
  secure: [
    'Scan using the same Wi-Fi. HTTPS enabled.',
    'Zeskanuj w tej samej sieci Wi-Fi. HTTPS aktywny.',
  ],
  wake: ['Keep screen awake', 'Nie wygaszaj ekranu'],
  vibrate: ['Vibration', 'Wibracje'],
  remote: ['Remote', 'Pilot'],
  fullscreen: ['Full screen', 'Pełny ekran'],
  unavailable: ['Unavailable on this device', 'Niedostępne na tym urządzeniu'],
  prev: ['Previous', 'Wstecz'],
  next: ['Next', 'Dalej'],
  timer: ['Start / pause', 'Start / pauza'],
  reset: ['Reset', 'Wyzeruj'],
  down: ['Quieter', 'Ciszej'],
  play: ['Play / pause', 'Graj / pauza'],
  up: ['Louder', 'Głośniej'],
  show: ['Presentation', 'Prezentacja'],
  media: ['Media', 'Multimedia'],
  edit: ['Deck studio', 'Edytor panelu'],
  workspace: ['Workspace', 'Przestrzeń robocza'],
  actions: ['Controls', 'Kontrolki'],
  pair: ['Pair phone', 'Połącz telefon'],
  scan: [
    'Scan with your camera on the same trusted Wi-Fi. HTTP is unencrypted.',
    'Zeskanuj aparatem w tej samej zaufanej sieci Wi-Fi. HTTP nie jest szyfrowane.',
  ],
  wait: [
    'Compare this code with your computer. Approve only if both match.',
    'Porównaj kod z komputerem. Zatwierdź tylko identyczne kody.',
  ],
  approve: ['Approve', 'Zatwierdź'],
  reject: ['Reject', 'Odrzuć'],
  disconnect: ['Disconnect', 'Rozłącz'],
  paired: ['Phone paired', 'Telefon sparowany'],
  ready: ['Connected', 'Połączono'],
  lost: ['Offline', 'Brak połączenia'],
  idle: ['Waiting for phone', 'Czekam na telefon'],
  paused: ['Phone asleep', 'Telefon nieaktywny'],
  demo: ['Offline preview', 'Podgląd offline'],
  demoInfo: [
    'Open PocketDeck on your computer to pair a phone. Preview edits last until reload.',
    'Aby połączyć telefon, uruchom PocketDeck na komputerze. Zmiany w podglądzie znikają po odświeżeniu.',
  ],
  noip: [
    'No private IPv4 address. Connect to Wi-Fi and restart.',
    'Brak prywatnego adresu IPv4. Połącz się z Wi-Fi i uruchom ponownie.',
  ],
  revoked: ['Scan a fresh QR code on the computer.', 'Zeskanuj nowy kod QR na komputerze.'],
  blocked: [
    'Action failed. For slides, start Keynote on Mac or PowerPoint on Windows and keep the show in front.',
    'Akcja nieudana. Uruchom pokaz Keynote na Macu lub PowerPoint na Windowsie i pozostaw na pierwszym planie.',
  ],
  changed: ['Refresh the panel and try again.', 'Odśwież panel i spróbuj ponownie.'],
  duplicate: ['Duplicate', 'Duplikuj'],
  undo: ['Undo', 'Cofnij'],
  rename: ['Rename', 'Zmień nazwę'],
  remove: ['Delete', 'Usuń'],
  cancel: ['Cancel', 'Anuluj'],
  label: ['Label', 'Etykieta'],
  save: ['Save', 'Zapisz'],
  width: ['Width', 'Szerokość'],
  icon: ['Icon', 'Ikona'],
  color: ['Color', 'Kolor'],
  resetQ: ['Reset the timer?', 'Wyzerować stoper?'],
  deleteQ: ['Delete profile?', 'Usunąć profil?'],
  tip: [
    'Click a tile to edit. Drag to reorder.',
    'Kliknij kafelek, aby go edytować. Przeciągnij, aby zmienić kolejność.',
  ],
  add: ['Click or drag onto the deck.', 'Kliknij lub przeciągnij na panel.'],
  full: ['Deck full', 'Panel pełny'],
  settings: ['Settings', 'Ustawienia'],
  quit: ['Stop PocketDeck', 'Zatrzymaj PocketDeck'],
  done: ['Stopped. You can close this tab.', 'Zatrzymano. Możesz zamknąć kartę.'],
  hint: [
    'Slides: Keynote on macOS, PowerPoint on Windows. Playback: Music on Mac, media key on Windows. Stop the server here before closing the tab.',
    'Slajdy: Keynote na macOS, PowerPoint na Windowsie. Muzyka: aplikacja Muzyka na Macu, klawisz multimedialny na Windowsie. Zatrzymaj serwer tutaj przed zamknięciem karty.',
  ],
  active: ['This phone can control the current deck.', 'Ten telefon może sterować aktywnym panelem.'],
  left: ['Move left', 'Przenieś w lewo'],
  right: ['Move right', 'Przenieś w prawo'],
};
const t = (k) => strings[k][(state?.config?.lang || state?.lang) === 'pl' ? 1 : 0];
const esc = (v) =>
  String(v).replace(
    /[&<>"']/g,
    (x) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[x],
  );
const clone = (x) => JSON.parse(JSON.stringify(x));
const makeTile = (a) => ({
  action: a,
  label: '',
  icon: icons[actions.indexOf(a)],
  color: colors[0],
  width: ['up', 'down'].includes(a) ? 1 : 2,
});
const preview = {
  lang: 'en',
  selected: 0,
  profiles: [actions.slice(0, 4), actions.slice(4, 7)].map((list) => ({
    name: '',
    tiles: list.map(makeTile),
  })),
};
const profile = () => state.config.profiles[state.config.selected];
const nameOf = (p, i) => p.name || (i > 1 ? 'Panel ' + (i + 1) : t(i ? 'media' : 'show'));
function toast(msg) {
  $('#toast').textContent = msg;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => ($('#toast').textContent = ''), 4200);
}
function button(text, fn, cls = '') {
  const b = document.createElement('button');
  b.textContent = text;
  b.className = cls;
  b.onclick = fn;
  return b;
}
async function request(body) {
  if (demo)
    return { config: body.config || state?.config || preview, rev: (state?.rev || 0) + 1, seconds: 0 };
  const controller = new AbortController(),
    timeout = setTimeout(() => controller.abort(), 8500);
  try {
    const res = await fetch('/api', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Deck': key },
      body: JSON.stringify(body),
      signal: controller.signal,
    });
    if (!res.ok) throw res.status;
    return await res.json();
  } finally {
    clearTimeout(timeout);
  }
}
let stopped = false;
function status(text, ok = false) {
  $('#status').textContent = '● ' + text;
  $('#status').className = ok ? 'ok' : '';
}
let polling = null;
async function send(op = 'state', extra = {}) {
  if (op !== 'state' && polling) await polling;
  if (busy || stopped || ((op === 'tap' || op === 'select') && (offline || document.hidden)))
    return false;
  busy = true;
  try {
    const work = request({
      op,
      ...extra,
      ...(op === 'state' && state?.config ? { known: state.rev } : {}),
    });
    if (op === 'state') polling = work.catch(() => {});
    let next = await work;
    if (next.unchanged && state?.config) {
      next.config = state.config;
      next.macros = state.macros;
    }
    if (next.key) {
      key = next.key;
      joining = false;
      sessionStorage.setItem('deck', key);
      next.wait = true;
    }
    if (next.error) {
      if (op === "gamepad" && $("#padError")) $("#padError").textContent = t(next.error);
      toast(t(next.error));
      state.seq = next.seq;
      return false;
    }
    if (op === 'quit') {
      stopped = true;
      modal.close();
      root.textContent = t('done');
      $('#options').hidden = true;
      status(t('lost'));
      return true;
    }
    if (admin && !demo) {
      sessionStorage.setItem('deck', key);
      sessionStorage.setItem('role', 'admin');
    }
    if (!admin && next.remembered) localStorage.setItem('trusted', key);
    offline = false;
    state = next;
    render();
    if (!demo && !next.wait) connectLive();
    return true;
  } catch (e) {
    if (e === 403) {
      stopped = true;
      modal.close();
      root.innerHTML = '<section class="center">' + t('revoked') + '</section>';
      status(t('lost'));
      sessionStorage.removeItem('deck');
      if (localStorage.getItem('trusted') === key) localStorage.removeItem('trusted');
    } else if (e === 400 || e === 500) toast(t('changed'));
    else {
      offline = true;
      status(t('lost'));
      if (!state) root.textContent = t('lost');
    }
    return false;
  } finally {
    busy = false;
    polling = null;
  }
}
async function change(fn, remember = true) {
  if (!state?.config || offline) return;
  const config = clone(state.config),
    old = clone(config);
  fn(config, config.profiles[config.selected]);
  if (config.profiles.length > 16 || config.profiles.some((p) => p.tiles.length > 24))
    return toast(t('full'));
  if (busy && !polling) {
    toast(t('changed'));
    return;
  }
  if ((await send('save', { config, rev: state.rev })) && remember) {
    undo.push(old);
    if (undo.length > 30) undo.shift();
  }
}
function showDialog(html) {
  modal.innerHTML = html;
  modal.showModal();
}
function tlsSetup() {
  showDialog(`<h2>${t('tlsSetup')}</h2><p>${t('autoHint')}</p><p id="autoStatus"></p>`);
  const start = button(t('autoTls'), async () => {
    start.disabled = true;
    try {
      const result = await request({ op: 'autoTls' });
      if (!modal.open || !start.isConnected) return;
      if (result.error) {
        $('#autoStatus').textContent = t(result.error);
        return;
      }
      showDialog(`<h2>${t('tlsSetup')}</h2><p>${t('scanTls')}</p>
        <canvas id="caQR"></canvas><code style="overflow-wrap:anywhere">${esc(result.fingerprint)}</code>
        <p>${t('phoneTls')}</p><strong>${t('finishTls')}</strong>`);
      drawQR(result.link, $('#caQR'));
      modal.append(button('OK', () => modal.close(), 'primary'));
    } catch {
      if ($('#autoStatus')) $('#autoStatus').textContent = t('invalidTls');
    } finally {
      start.disabled = false;
    }
  }, 'primary');
  modal.append(start, button(t('advancedTls'), manualTls), button(t('cancel'), () => modal.close()));
}
function manualTls() {
  showDialog(
    `<h2>${t('tlsSetup')}</h2><p>${t('tlsHint')}</p><input id="cert" placeholder="~/.pocketdeck/cert.pem"><input id="keyPath" placeholder="~/.pocketdeck/key.pem"><input id="host" placeholder="${t('hostName')}"><p id="tlsStatus"></p>`,
  );
  modal.append(
    button(
      t('save'),
      async () => {
        const ok = await send('transport', {
          cert: $('#cert').value.trim(),
          key: $('#keyPath').value.trim(),
          host: $('#host').value.trim(),
        });
        if ($('#tlsStatus')) $('#tlsStatus').textContent = t(ok ? 'restartTls' : 'invalidTls');
      },
      'primary',
    ),
    button(t('cancel'), () => modal.close()),
  );
}
function spotifySettings() {
  showDialog(
    `<h2>Spotify</h2><p id="spotifyState">${t('spotify_' + state.spotifyStatus)}</p><p>${t('spotifyHint')}</p><code>http://127.0.0.1:8792/callback</code><input id="client" placeholder="Client ID" maxlength="32">`,
  );
  modal.append(
    button(
      t('spotifyConnect'),
      () => send('spotifyConnect', { client: $('#client').value.trim() }),
      'primary',
    ),
    button(t('spotifyDisconnect'), () => send('spotifyDisconnect')),
    button(t('cancel'), () => modal.close()),
  );
}
function options() {
  showDialog('<h2>' + t('settings') + '</h2><div class="row" id="langs"></div><p>' + t('hint') + '</p>');
  if (!demo) modal.append(button(t('tlsSetup'), tlsSetup, state.secure ? 'on' : ''));
  if (!demo) modal.append(button('Spotify', spotifySettings));
  for (const lang of ['en', 'pl'])
    $('#langs').append(
      button(
        lang.toUpperCase(),
        () => {
          modal.close();
          change((c) => (c.lang = lang));
        },
        state.config.lang === lang ? 'on' : '',
      ),
    );
  modal.append(button(t('cancel'), () => modal.close()));
  if (!demo)
    modal.append(
      button(
        t('login'),
        async () => {
          if (await send('login', { enabled: !state.login })) options();
        },
        state.login ? 'on' : '',
      ),
    );
  if (!demo) modal.append(button(t('quit'), () => send('quit'), 'primary'));
}
function edit(i) {
  const item = profile().tiles[i],
    rev = state.rev;
  showDialog(`<h2>${t(item.action)}</h2><label>${t('label')}</label><input id="label" maxlength="30" value="${esc(item.label)}" placeholder="${t(item.action)}">
 <div class="row"><label>${t('icon')} <select id="icon"></select></label><label>${t('width')} <select id="width"></select></label></div>
 <div id="colors" class="row" aria-label="${t('color')}"></div><div class="row" id="moves"></div>`);
  for (const [id, list] of [
    ['icon', icons],
    ['width', [1, 2, 3, 4, 5, 6, 7, 8]],
  ]) {
    for (const x of list) $('#' + id).add(new Option(x, x, false, x === item[id]));
  }
  const apply = details(item);
  let color = item.color;
  for (const c of colors) {
    const b = button(c === color ? '✓' : ' ', () => {
      color = c;
      $('#custom').value = c;
      for (const child of $('#colors').children) child.textContent = child === b ? '✓' : ' ';
    });
    b.style.background = c;
    b.style.color = '#111';
    b.title = c;
    $('#colors').append(b);
  }
  const commit = (fn) => {
    modal.close();
    if (rev === state.rev) change((c, p) => fn(p.tiles));
    else toast(t('changed'));
  };
  for (const d of [-1, 1])
    if (profile().tiles[i + d])
      $('#moves').append(
        button(t(d < 0 ? 'left' : 'right'), () => commit((a) => a.splice(i + d, 0, ...a.splice(i, 1)))),
      );
  modal.append(
    button(
      t('save'),
      () =>
        commit((a) => {
          Object.assign(a[i], {
            icon: $('#icon').value,
            width: +$('#width').value,
            label: $('#label').value,
            color,
          });
          apply(a[i]);
        }),
      'primary',
    ),
    button(t('remove'), () => commit((a) => a.splice(i, 1))),
    button(t('cancel'), () => modal.close()),
  );
}
function phone(op, index) {
  if (state.role === 'view') return toast(t('view'));
  if (localStorage.vibrate === '1') navigator.vibrate?.(18);
  if (offline || (busy && !polling) || document.hidden) return;
  send(op, { index, rev: state.rev, seq: state.seq + 1 });
}
function drawQR(url, canvas = $('#pair canvas')) {
  const q = new QRCode(url.length > 100 ? 9 : 6, 0);
  q.addData(url);
  q.make();
  const c = canvas,
    ctx = c.getContext('2d');
  c.width = c.height = (q.moduleCount + 8) * 6;
  ctx.fillStyle = 'white';
  ctx.fillRect(0, 0, c.width, c.height);
  ctx.fillStyle = '#09090b';
  q.modules.forEach((row, y) =>
    row.forEach((on, x) => {
      if (on) ctx.fillRect((x + 4) * 6, (y + 4) * 6, 6, 6);
    }),
  );
}
function pairing() {
  const box = $('#pair');
  box.innerHTML = '<h2>' + t(state.paired ? 'paired' : 'pair') + '</h2>';
  if (state.tlsError) {
    box.append(t('invalidTls'), button(t('tlsSetup'), tlsSetup));
    return;
  }
  if (demo || !state.url) {
    box.append(t(demo ? 'demoInfo' : 'noip'));
    return;
  }
  for (const d of state.devices || []) {
    const line = document.createElement('p');
    line.textContent =
      (d.online ? '● ' : '○ ') + d.id + ' · ' + t(d.role === 'edit' ? 'editRole' : d.role);
    if (state.secure && d.role !== 'view')
      line.append(
        button(
          t('pointer'),
          () => {
            if (d.pointer || confirm(t('allowPointer'))) send('pointer', { device: d.id });
          },
          d.pointer ? 'on' : '',
        ),
      );
    if (d.role !== 'view')
      line.append(button(t('gamepad'), () => padSetup(d), d.gamepad ? 'on' : ''));
    box.append(
      line,
      button(t('disconnect'), () => send('disconnect', { device: d.id })),
    );
  }
  if (state.code) {
    const code = state.code;
    box.insertAdjacentHTML(
      'beforeend',
      `<div class="clock">${code}</div><p>${t('wait')}</p>
   <select id="role"><option value="control">${t('control')}</option><option value="view">${t('view')}</option><option value="edit">${t('editRole')}</option></select>
   ${state.secure ? '<label><input type="checkbox" id="trust">' + t('trust') + '</label>' : ''}`,
    );
    box.append(
      button(
        t('approve'),
        () => send('approve', { code, role: $('#role').value, remember: !!$('#trust')?.checked }),
        'primary',
      ),
      button(t('reject'), () => send('reject')),
    );
  } else if (state.invite) {
    box.insertAdjacentHTML(
      'beforeend',
      '<canvas></canvas><p>' +
        t(state.secure ? 'secure' : 'scan') +
        '</p><code>' +
        esc(state.url) +
        ' · <span id="ttl"></span></code>',
    );
    drawQR(state.url + '/#join=' + state.invite);
  } else box.append(button(t('invite'), () => send('invite')));
}
let lock;
async function awake() {
  try {
    if (document.hidden || localStorage.wake !== '1') {
      await lock?.release();
      return;
    }
    if (!lock || lock.released) lock = await navigator.wakeLock.request('screen');
  } catch {
    toast(t('unavailable'));
  }
}
function phoneOptions() {
  showDialog('<h2>' + t('settings') + '</h2>');
  for (const id of ['wake', 'vibrate']) {
    const b = button(t(id), () => {
      localStorage[id] = localStorage[id] === '1' ? '0' : '1';
      b.classList.toggle('on', localStorage[id] === '1');
      if (id === 'wake') awake();
    });
    b.classList.toggle('on', localStorage[id] === '1');
    b.disabled = id === 'wake' ? !navigator.wakeLock : !navigator.vibrate;
    modal.append(b);
  }
  if (document.fullscreenEnabled)
    modal.append(
      button(t('fullscreen'), () => {
        modal.close();
        document.fullscreenElement
          ? document.exitFullscreen()
          : document.documentElement.requestFullscreen();
      }),
    );
  if (location.protocol === 'https:') modal.append(button(t('computers'), computers));
  if (state.gamepad) modal.append(button(t("gamepad"), openGamepad));
  if (state.pointer) modal.append(button(t('pointer'), remotePad));
  if (state.role === 'edit')
    modal.append(
      button(t(editing ? 'remote' : 'editRole'), () => {
        editing = !editing;
        lastView = '';
        modal.close();
        render();
      }),
    );
  modal.append(button(t('cancel'), () => modal.close()));
}
function render() {
  if (admin && $('#spotifyState')) $('#spotifyState').textContent = t('spotify_' + state.spotifyStatus);
  if (!admin) syncGamepad();
  const studio = admin || editing;
  if (!admin) {
    $('#options').hidden = !!state.wait;
    $('#options').onclick = phoneOptions;
  }
  document.documentElement.lang = state.config?.lang || state.lang || 'en';
  if (state.wait) {
    root.innerHTML =
      '<section class="center"><h2>PocketDeck</h2><div class="clock">' +
      state.code +
      '</div><p>' +
      t('wait') +
      '</p></section>';
    return;
  }
  const cfg = state.config;
  status(
    t(demo ? 'demo' : !admin || state.online ? 'ready' : state.paired ? 'paused' : 'idle'),
    !!state.online || !admin,
  );
  const view = [
    state.rev,
    state.invite,
    state.code,
    state.paired,
    JSON.stringify(state.devices),
    JSON.stringify(state.catalog),
    state.working,
    state.failed,
    state.pinned,
    state.pointer,
    JSON.stringify(state.gamepad),
  ].join('/');
  if (view !== lastView) {
    lastView = view;
    if (admin) {
      $('#options').hidden = false;
      $('#options').title = t('settings');
      $('#options').onclick = options;
    }
    root.innerHTML =
      (studio
        ? `<div class="hero"><div><div class="kicker">${t('workspace')} / ${String(cfg.selected + 1).padStart(2, '0')}</div><h1>${t('edit')}</h1></div><div id="tools" class="row"></div></div>`
        : '') +
      '<div class="tabs"></div><div class="' +
      (studio ? 'board' : '') +
      '">' +
      (studio
        ? `<aside><h2>${t('actions')}</h2><small>${t('add')}</small><div class="library"></div></aside>`
        : '') +
      '<section class="deck"><div class="clock" id="clock"></div><div id="count" hidden></div><div class="grid"></div>' +
      (studio ? '<small>' + t('tip') + '</small>' : '') +
      '</section>' +
      (admin ? '<aside id="pair"></aside>' : '') +
      '</div>';
    cfg.profiles.forEach((p, i) =>
      $('.tabs').append(
        button(
          nameOf(p, i),
          () => (studio ? change((c) => (c.selected = i)) : phone('select', i)),
          cfg.selected === i ? 'on' : '',
        ),
      ),
    );
    if (studio) {
      if (admin) pairing();
      tools();
      $('#tools').append(
        button('↶ ' + t('undo'), async () => {
          if (
            undo.length &&
            !busy &&
            (await send('save', { rev: state.rev, config: undo[undo.length - 1] }))
          )
            undo.pop();
        }),
        button(t('duplicate'), () =>
          change((c, p) => {
            const copy = clone(p);
            copy.name = nameOf(p, c.selected).slice(0, 26) + ' ' + (c.profiles.length + 1);
            c.selected = c.profiles.push(copy) - 1;
          }),
        ),
      );
      $('.tabs').append(
        button('✎', () => {
          const name = prompt(t('rename'), nameOf(profile(), cfg.selected));
          if (name) change((c, p) => (p.name = name.slice(0, 32)));
        }),
      );
      if (cfg.selected > 1)
        $('.tabs').append(
          button('×', () => {
            if (confirm(t('deleteQ')))
              change((c) => {
                c.profiles.splice(c.selected, 1);
                for (const p of c.profiles)
                  for (const tile of p.tiles)
                    if (tile.target >= c.selected)
                      tile.target = tile.target === c.selected ? 0 : tile.target - 1;
                c.selected = 0;
              });
          }),
        );
      const filter = document.createElement('input');
      filter.type = 'search';
      filter.placeholder = t('filter');
      filter.setAttribute('aria-label', t('filter'));
      filter.oninput = () => {
        for (const b of $('.library').children)
          b.hidden = !b.textContent
            .toLocaleLowerCase()
            .includes(filter.value.toLocaleLowerCase().trim());
      };
      $('.library').before(filter);
      for (const a of actions) {
        const b = button('', () => change((c, p) => p.tiles.push(makeTile(a))));
        b.innerHTML = '<b>' + makeTile(a).icon + '</b>' + t(a) + '<span>+</span>';
        b.draggable = true;
        b.ondragstart = (e) => {
          drag = { a };
          e.dataTransfer.setData('text/plain', a);
        };
        b.ondragend = () => (drag = null);
        $('.library').append(b);
      }
      $('.deck').ondragover = (e) => e.preventDefault();
      $('.deck').ondrop = (e) => {
        e.preventDefault();
        if (!drag) return;
        const target = e.target.closest('.tile'),
          i = target ? +target.dataset.index : profile().tiles.length;
        const source = drag;
        drag = null;
        change((c, p) => {
          const obj = source.a ? makeTile(source.a) : p.tiles.splice(source.i, 1)[0];
          p.tiles.splice(i, 0, obj);
        });
      };
    }
    profile().tiles.forEach((item, i) => {
      const b = button(
        '',
        () => {
          if (studio) edit(i);
          else if (item.action !== 'reset' || confirm(t('resetQ'))) phone('tap', i);
        },
        'tile',
      );
      b.innerHTML = '<strong>' + esc(item.icon) + '</strong>' + esc(item.label || t(item.action));
      b.style.setProperty('--c', item.color);
      b.style.gridColumn = 'span ' + item.width;
      b.dataset.index = i;
      if (studio) {
        b.draggable = true;
        b.ondragstart = (e) => {
          drag = { i };
          e.dataTransfer.setData('text/plain', String(i));
        };
        b.ondragend = () => (drag = null);
      }
      $('.grid').append(b);
    });
    arrange();
    if (state.working && state.role !== 'view')
      $('.deck').prepend(button(t('stopMacro'), () => send('cancel'), 'primary'));
    if (state.failed) toast(t('failed'));
    if (settings && admin) {
      settings = false;
      options();
    }
  }
  if (state.syncError) toast(t('syncError'));
  refreshWidgets();
  if ($('#ttl')) $('#ttl').textContent = state.ttl + ' s';
  $('#clock').textContent = [Math.floor(state.seconds / 60), state.seconds % 60]
    .map((n) => String(n).padStart(2, '0'))
    .join(':');
  $('#clock').classList.toggle('live', !!state.running);
}
if (!admin) {
  document.body.classList.add('phone');
  document.addEventListener('visibilitychange', awake);
  awake();
  if (location.protocol === 'https:' && 'serviceWorker' in navigator)
    navigator.serviceWorker.register('/sw.js').catch(() => toast(t('unavailable')));
}
async function poll() {
  if (stopped) return;
  if (!document.hidden && !busy && Date.now() - heartbeat > 1800) await send(joining ? 'join' : 'state');
  if (!demo) setTimeout(poll, document.hidden ? 2500 : 950);
}
document.addEventListener('visibilitychange', () => {
  if (!demo) {
    offline = true;
    if (!document.hidden && !busy) send(joining ? 'join' : 'state');
  }
});
