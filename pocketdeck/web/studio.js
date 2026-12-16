'use strict';
let previewMode = 'portrait';
const widgets = [
  'cpu',
  'ram',
  'disk',
  'upload',
  'download',
  'temp',
  'battery',
  'clock',
  'downloadly',
  'appLoad',
];

actions.push('countdown', 'focus', 'breakTime', 'folder', ...widgets, 'macro', 'track', 'level', 'mic');
icons.push('▤', '◫', '◈', '◉', '↑', '↓', '♨', 'ϟ', '◷', '⇣', '◔', '▶', '♫', '◖', '◉');
Object.assign(strings, {
  downloadly: ['Downloadly', 'Downloadly'],
  appLoad: ['Top CPU app', 'Największe użycie CPU'],
  theme: ['Theme', 'Motyw'],
  computers: ['Computers', 'Komputery'],
  saveComputer: ['Save HTTPS address', 'Zapisz adres HTTPS'],
  filter: ['Find a control', 'Znajdź kontrolkę'],
  phonePreview: ['Phone preview', 'Podgląd telefonu'],
  level: ['Volume', 'Głośność'],
  mic: ['Microphone', 'Mikrofon'],
  muted: ['Muted', 'Wyciszony'],
  unmuted: ['On', 'Włączony'],
  track: ['Now playing', 'Teraz gra'],
  login: ['Open at login', 'Uruchamiaj przy logowaniu'],
  pin: ['Pin profile', 'Przypnij profil'],
  auto: ['Follow active app', 'Śledź aktywną aplikację'],
  apps: ['App names, separated by commas', 'Nazwy aplikacji oddzielone przecinkami'],
  countdown: ['Countdown', 'Minutnik'],
  focus: ['Pomodoro · 25', 'Pomodoro · 25'],
  breakTime: ['Break · 5', 'Przerwa · 5'],
  folder: ['Open panel', 'Otwórz panel'],
  cpu: ['CPU', 'CPU'],
  ram: ['RAM', 'RAM'],
  disk: ['Free disk', 'Wolne miejsce'],
  upload: ['Upload', 'Wysyłanie'],
  download: ['Download', 'Pobieranie'],
  temp: ['Temperature', 'Temperatura'],
  battery: ['Battery', 'Bateria'],
  clock: ['Clock', 'Zegar'],
  layout: ['Layout', 'Układ'],
  portrait: ['Portrait', 'Pion'],
  landscape: ['Landscape', 'Poziom'],
  background: ['Background', 'Tło'],
  gradient: ['Gradient', 'Gradient'],
  minutes: ['Minutes', 'Minuty'],
  templates: ['Templates', 'Szablony'],
  monitor: ['System', 'System'],
  study: ['Study', 'Nauka'],
  importFile: ['Import JSON', 'Importuj JSON'],
  exportFile: ['Export JSON', 'Eksportuj JSON'],
  replace: ['Replace all profiles?', 'Zastąpić wszystkie profile?'],
  invalid: ['Invalid or oversized file', 'Nieprawidłowy lub zbyt duży plik'],
  image: ['PNG / SVG icon', 'Ikona PNG / SVG'],
  clear: ['Clear image', 'Usuń obraz'],
  finished: ['Time is up', 'Czas minął'],
  resetQ: ['Reset stopwatch and countdown?', 'Wyzerować stoper i minutnik?'],
});
function layout() {
  const p = profile(),
    rev = state.rev;
  showDialog('<h2>' + t('layout') + '</h2>');
  for (const key of ['portrait', 'landscape']) {
    const [x, y] = p[key] || [4, 3];
    modal.insertAdjacentHTML(
      'beforeend',
      `<label>${t(key)}</label><div class="row"><input type="number" min="1" max="8" id="${key}X" value="${x}"> × <input type="number" min="1" max="8" id="${key}Y" value="${y}"></div>`,
    );
    const row = document.createElement('div');
    row.className = 'row';
    for (const n of [2, 3, 4])
      row.append(
        button(n + '×' + (n + 1), () => {
          $('#' + key + 'X').value = n;
          $('#' + key + 'Y').value = n + 1;
        }),
      );
    modal.append(row);
  }
  modal.insertAdjacentHTML(
    'beforeend',
    `<label>${t('background')} <input type="color" id="bg" value="${p.background || '#101012'}"></label>`,
  );
  if (admin)
    modal.insertAdjacentHTML(
      'beforeend',
      `<label>${t('apps')}</label><input id="apps" maxlength="256" placeholder="Keynote, POWERPNT" value="${esc(p.apps || '')}">`,
    );
  const themes = document.createElement('div');
  themes.className = 'row';
  for (const [bg, accent] of [
    ['#101012', '#ff2a3d'],
    ['#151326', '#ab85ff'],
    ['#081f20', '#44cdb0'],
    ['#231612', '#ffb04a'],
  ]) {
    const b = button('◆', () => {
      $('#bg').value = bg;
      themes.dataset.accent = accent;
    });
    b.style.background = bg;
    b.style.color = accent;
    b.title = t('theme');
    themes.append(b);
  }
  modal.append(themes);
  const grid = (k) => [+$('#' + k + 'X').value, +$('#' + k + 'Y').value];
  modal.append(
    button(
      t('save'),
      () => {
        if (!modal.querySelectorAll('input:invalid').length && rev === state.rev) {
          modal.close();
          change((c, p) => {
            if (themes.dataset.accent)
              for (const tile of p.tiles) {
                tile.color = themes.dataset.accent;
                delete tile.endColor;
              }
            Object.assign(p, {
              portrait: grid('portrait'),
              landscape: grid('landscape'),
              background: $('#bg').value,
              apps: $('#apps')?.value ?? p.apps ?? '',
            });
          });
        } else toast(t('changed'));
      },
      'primary',
    ),
    button(t('cancel'), () => modal.close()),
  );
}
function computers() {
  showDialog('<h2>' + t('computers') + '</h2>');
  const list = JSON.parse(localStorage.getItem('computers') || '[]');
  const store = (items) => localStorage.setItem('computers', JSON.stringify(items));
  for (const host of list) {
    const row = document.createElement('div');
    row.className = 'row';
    row.append(
      button(host, () => location.assign('https://' + host + '/')),
      button('×', () => {
        store(list.filter((x) => x !== host));
        computers();
      }),
    );
    modal.append(row);
  }
  const field = document.createElement('input');
  field.placeholder = 'https://computer.local:8791';
  modal.append(
    field,
    button(t('saveComputer'), () => {
      try {
        const url = new URL(field.value);
        if (
          url.protocol !== 'https:' ||
          url.pathname !== '/' ||
          url.hash ||
          url.search ||
          url.username ||
          url.password
        )
          throw Error();
        store([...new Set([...list, url.host])]);
        computers();
      } catch {
        field.setCustomValidity(t('changed'));
        field.reportValidity();
        field.oninput = () => field.setCustomValidity('');
      }
    }),
    button(t('cancel'), () => modal.close()),
  );
}
function tools() {
  if (admin && !demo)
    $('#tools').append(
      button(t('macros'), macroList),
      button(
        t(state.pinned ? 'auto' : 'pin'),
        () => send('pin', { enabled: !state.pinned }),
        state.pinned ? '' : 'on',
      ),
    );
  $('#tools').append(
    button(t('layout'), layout),
    button(t('templates'), () => {
      showDialog('<h2>' + t('templates') + '</h2>');
      const sets = {
        show: actions.slice(0, 4),
        media: actions.slice(4, 7),
        monitor: widgets.filter((name) => name !== 'appLoad'),
        study: ['focus', 'breakTime', 'countdown', 'reset', 'clock', 'play'],
      };
      for (const [name, list] of Object.entries(sets))
        modal.append(
          button(t(name), () => {
            modal.close();
            change(
              (c) => (c.selected = c.profiles.push({ name: t(name), tiles: list.map(makeTile) }) - 1),
            );
          }),
        );
      modal.append(button(t('cancel'), () => modal.close()));
    }),
    button(t('exportFile'), () => {
      const a = document.createElement('a');
      a.download = 'PocketDeck.json';
      a.href = URL.createObjectURL(
        new Blob([JSON.stringify(state.config, null, 2)], { type: 'application/json' }),
      );
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    }),
    button(t('importFile'), () => {
      const f = document.createElement('input');
      f.type = 'file';
      f.accept = '.json';
      f.onchange = async () => {
        try {
          if (!f.files.length) return;
          const cfg = JSON.parse(await f.files[0].text());
          if (!Array.isArray(cfg.profiles) || demo || f.files[0].size > 2097000) throw Error();
          if (confirm(t('replace')) && (await send('save', { config: cfg, rev: state.rev }))) undo = [];
        } catch {
          toast(t('invalid'));
        }
      };
      f.click();
    }),
  );
}
function details(item) {
  modal.insertAdjacentHTML(
    'beforeend',
    `<input id="symbol" maxlength="12" value="${esc(item.icon)}" aria-label="${t('icon')}">
 <div class="row"><label>${t('color')} <input type="color" id="custom" value="${item.color}"></label>
 <label><input id="shade" type="checkbox" ${item.endColor ? 'checked' : ''}>${t('gradient')} <input id="end" type="color" value="${item.endColor || '#17171b'}"></label></div>
 <label>${t('image')}</label><input type="file" id="image" accept="image/png,image/svg+xml">
 ${item.image ? '<label><input id="clear" type="checkbox">' + t('clear') + '</label>' : ''}`,
  );
  $('#icon').onchange = () => ($('#symbol').value = $('#icon').value);
  let image = item.image || '';
  $('#image').onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const url = URL.createObjectURL(file);
    try {
      if (file.size > 1048576) throw Error();
      const img = new Image();
      img.src = url;
      await img.decode();
      const canvas = document.createElement('canvas');
      canvas.width = canvas.height = 64;
      canvas.getContext('2d').drawImage(img, 0, 0, 64, 64);
      image = canvas.toDataURL();
    } catch {
      toast(t('invalid'));
    } finally {
      URL.revokeObjectURL(url);
    }
  };
  if (item.action === 'countdown')
    modal.insertAdjacentHTML(
      'beforeend',
      `<label>${t('minutes')} <input id="minutes" type="number" min="1" max="180" value="${item.minutes || 5}"></label>`,
    );
  if (item.action === 'folder') {
    modal.insertAdjacentHTML('beforeend', '<select id="target"></select>');
    state.config.profiles.forEach((p, i) =>
      $('#target').add(new Option(nameOf(p, i), i, false, i === (item.target || 0))),
    );
  }
  if (item.action === 'macro') {
    modal.insertAdjacentHTML('beforeend', '<select id="macroId"></select>');
    for (const [id, m] of Object.entries(state.catalog || {}))
      $('#macroId').add(new Option(m.name, id, false, id === item.macro));
  }
  return (tile) => {
    if ($('#macroId')) tile.macro = $('#macroId').value;
    tile.icon = $('#symbol').value;
    tile.color = $('#custom').value;
    if ($('#shade').checked) tile.endColor = $('#end').value;
    else delete tile.endColor;
    if ($('#clear')?.checked || !image) delete tile.image;
    else tile.image = image;
    if ($('#minutes')) tile.minutes = +$('#minutes').value;
    if ($('#target')) tile.target = +$('#target').value;
  };
}
let previousTime = 0;
function refreshWidgets() {
  for (const el of document.querySelectorAll('.mic strong'))
    el.textContent = state.audio?.muted == null ? '—' : t(state.audio.muted ? 'muted' : 'unmuted');
  for (const el of document.querySelectorAll('.volume input'))
    if (document.activeElement !== el && state.audio?.volume != null) el.value = state.audio.volume;
  for (const el of document.querySelectorAll('.track')) {
    const m = state.track || {};
    el.querySelector('span').textContent = m.title ? [m.artist, m.title].join(' · ') : 'Spotify';
    const progress = el.querySelector('progress');
    progress.max = m.duration || 1;
    progress.value = m.position || 0;
    const img = el.querySelector('img');
    img.hidden = !m.image;
    if (m.image && img.src !== m.image) img.src = m.image;
  }
  const timer = state.countdown;
  if (!timer) return;
  if (previousTime && timer.mode && !timer.left) toast(t('finished'));
  previousTime = timer.left;
  const area = $('#count');
  area.hidden = !timer.mode;
  area.textContent = timer.mode
    ? t(timer.mode) +
      ' · ' +
      Math.floor(timer.left / 60) +
      ':' +
      String(timer.left % 60).padStart(2, '0')
    : '';
  for (const el of document.querySelectorAll('[data-metric]')) {
    el.textContent =
      el.dataset.metric === 'clock'
        ? new Date().toLocaleTimeString()
        : state.metrics[el.dataset.metric] || '—';
  }
}
function arrange() {
  const p = profile(),
    grid = $('.grid'),
    mode = admin
      ? previewMode
      : matchMedia('(orientation:landscape)').matches
        ? 'landscape'
        : 'portrait';
  if (admin) {
    const bar = document.createElement('div');
    bar.className = 'preview-bar';
    const title = document.createElement('small');
    title.textContent = t('phonePreview');
    bar.append(title);
    for (const orientation of ['portrait', 'landscape']) {
      const b = button(
        t(orientation),
        () => {
          previewMode = orientation;
          lastView = '';
          render();
        },
        orientation === mode ? 'on' : '',
      );
      b.setAttribute('aria-pressed', String(orientation === mode));
      bar.append(b);
    }
    $('.deck').prepend(bar);
    $('.deck').classList.add(mode);
  }
  const [cols, rows] = p[mode] || [4, 3];
  grid.style.gridTemplateColumns = 'repeat(' + cols + ',minmax(0,1fr))';
  if (p[mode]) grid.style.setProperty('--height', 'clamp(62px,calc(62dvh / ' + rows + '),180px)');
  if (p.background) $('.deck').style.background = p.background;
  for (const [i, tile] of p.tiles.entries()) {
    const b = grid.children[i];
    b.style.gridColumn = 'span ' + Math.min(cols, tile.width);
    if (tile.action === 'mic') b.classList.add('mic');
    if (tile.action === 'level' && !admin && !editing) {
      const wrap = document.createElement('label'),
        slider = document.createElement('input');
      wrap.className = 'tile volume';
      wrap.style.cssText = b.style.cssText;
      wrap.textContent = tile.label || t('level');
      slider.type = 'range';
      slider.disabled = state.role === 'view';
      slider.onchange = () =>
        send('tap', { index: i, rev: state.rev, seq: state.seq + 1, value: +slider.value });
      wrap.append(slider);
      b.replaceWith(wrap);
      continue;
    }
    if (tile.action === 'track') {
      b.classList.add('track');
      b.innerHTML = '<img hidden alt="" width="44"><span></span><progress></progress>';
      continue;
    }
    if (tile.action === 'macro') bindMacro(b, tile, i);
    if (tile.endColor)
      b.style.background = 'linear-gradient(135deg,' + tile.color + '66,' + tile.endColor + ')';
    if (tile.image) {
      const img = new Image(40, 40);
      img.src = tile.image;
      b.firstChild.replaceChildren(img);
    }
    if (widgets.includes(tile.action)) {
      const el = document.createElement('span');
      el.dataset.metric = tile.action;
      b.prepend(el);
    }
  }
  if (!admin && !editing) {
    let x, y;
    grid.ontouchstart = (e) => {
      if (e.target.tagName === 'INPUT') {
        x = NaN;
        return;
      }
      x = e.touches[0].clientX;
      y = e.touches[0].clientY;
    };
    grid.ontouchend = (e) => {
      const dx = e.changedTouches[0].clientX - x,
        dy = e.changedTouches[0].clientY - y,
        n = state.config.profiles.length;
      if (Math.abs(dx) > 75 && Math.abs(dx) > 2 * Math.abs(dy))
        phone('select', (state.config.selected + (dx < 0 ? 1 : -1) + n) % n);
    };
  }
}
matchMedia('(orientation:landscape)').addEventListener('change', () => {
  if (state?.config) {
    lastView = '';
    render();
  }
});
poll();
