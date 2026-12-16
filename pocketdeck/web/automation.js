'use strict';

const kinds = {
  clipzy: ['Clipzy · history', 'Clipzy · historia'],
  clipzyPin: ['Clipzy · pinned text №', 'Clipzy · przypięty tekst nr'],
  fastqr: ['FastQR · clipboard QR', 'FastQR · QR ze schowka'],
  translateit: ['TranslateIT · selection', 'TranslateIT · zaznaczenie'],
  usefulbar: ['UsefulBar · launcher', 'UsefulBar · pasek'],
  sweepit: ['SweepIT · preview folder', 'SweepIT · analiza folderu'],
  downloadPause: ['Downloadly · pause', 'Downloadly · pauza'],
  downloadResume: ['Downloadly · resume', 'Downloadly · wznów'],
  posterStyle: ['SeeTheMusic · style', 'SeeTheMusic · styl'],
  hub: ['SmileyyHub · module ID', 'SmileyyHub · ID modułu'],
  obsScene: ['OBS · scene', 'OBS · scena'],
  obsRecord: ['OBS · record', 'OBS · nagrywanie'],
  obsSource: ['OBS · scene|source', 'OBS · scena|źródło'],
  obsMic: ['OBS · microphone', 'OBS · mikrofon'],
  home: ['Home Assistant · entity', 'Home Assistant · encja'],
  hue: ['Hue · HA light', 'Hue · światło HA'],
  spotifyPlay: ['Spotify · play', 'Spotify · odtwórz'],
  spotifyPause: ['Spotify · pause', 'Spotify · pauza'],
  noteOpen: ['Open Obsidian note', 'Otwórz notatkę Obsidian'],
  wait: ['Delay (s)', 'Opóźnienie (s)'],
  shortcut: ['Shortcut · ctrl+s', 'Skrót · ctrl+s'],
  app: ['Application', 'Aplikacja'],
  path: ['File / folder', 'Plik / folder'],
  url: ['Website', 'Strona WWW'],
  paste: ['Paste text', 'Wklej tekst'],
  screenshot: ['Screenshot', 'Zrzut ekranu'],
  leftDesk: ['Previous desktop', 'Poprzedni pulpit'],
  rightDesk: ['Next desktop', 'Następny pulpit'],
  spotify: ['Spotify playlist URL', 'Adres playlisty Spotify'],
  obsidian: ['New Obsidian note', 'Nowa notatka Obsidian'],
  discordMute: ['Discord · mute', 'Discord · wycisz'],
  discordDeaf: ['Discord · deafen', 'Discord · ogłusz'],
  volume: ['Volume %', 'Głośność %'],
  brightness: ['Brightness %', 'Jasność %'],
  microphone: ['Toggle mic', 'Przełącz mikrofon'],
  lock: ['Lock computer', 'Zablokuj komputer'],
  sleep: ['Sleep computer', 'Uśpij komputer'],
  profile: ['Panel №', 'Panel nr'],
  play: strings.play,
  up: strings.up,
  down: strings.down,
  timer: strings.timer,
  focus: strings.focus,
};
Object.assign(strings, kinds, {
  macro: ['Macro', 'Makro'],
  macros: ['Desktop actions', 'Akcje komputera'],
  tap: ['Tap', 'Kliknięcie'],
  hold: ['Hold', 'Przytrzymanie'],
  off: ['Second tap', 'Drugi klik'],
  stopMacro: ['Stop macro', 'Przerwij makro'],
  confirmMacro: ['Allow sleep or lock?', 'Zezwolić na uśpienie lub blokadę?'],
  tlsRequired: ['Configure HTTPS on your computer first.', 'Najpierw skonfiguruj HTTPS na komputerze.'],
  failed: [
    'Macro failed. Check the app, permissions and settings.',
    'Makro nie powiodło się. Sprawdź aplikację, uprawnienia i ustawienia.',
  ],
  newMacro: ['New macro', 'Nowe makro'],
  step: ['Add step', 'Dodaj krok'],
  macroDelete: ['Delete macro?', 'Usunąć makro?'],
  localOnly: [
    'Only this computer stores these steps. Paste replaces the clipboard.',
    'Kroki są zapisane tylko na tym komputerze. Wklejanie zastępuje zawartość schowka.',
  ],
});
function macroList() {
  showDialog('<h2>' + t('macros') + '</h2><p>' + t('localOnly') + '</p>');
  if (!state.secure) modal.insertAdjacentHTML('beforeend', '<small>' + t('tlsRequired') + '</small>');
  for (const [key, item] of Object.entries(state.macros || {}))
    modal.append(button(item.name, () => macroForm(key)));
  modal.append(
    button(t('newMacro'), () => macroForm(crypto.randomUUID().replaceAll('-', '')), 'primary'),
    button(t('cancel'), () => modal.close()),
  );
}
function macroForm(key) {
  const data = clone(state.macros || {}),
    rev = state.rev;
  const entry = (data[key] ??= { name: '', tap: [], off: [], hold: [] });
  showDialog(
    `<h2>${t('macro')}</h2><input maxlength="40" id="macroName" placeholder="${t('label')}" value="${esc(entry.name)}">`,
  );
  for (const mode of ['tap', 'off', 'hold']) {
    const steps = entry[mode],
      list = document.createElement('div');
    modal.insertAdjacentHTML('beforeend', '<b>' + t(mode) + '</b>');
    modal.append(list);
    function draw() {
      list.replaceChildren();
      steps.forEach((step, i) => {
        const row = document.createElement('div'),
          select = document.createElement('select'),
          input = document.createElement('input');
        row.className = 'step';
        for (const k of Object.keys(kinds)) select.add(new Option(t(k), k, false, k === step[0]));
        select.onchange = () => {
          step[0] = select.value;
          step[1] =
            { clipzyPin: '1', posterStyle: 'next', brightness: '50', wait: '1' }[select.value] || '';
          draw();
        };
        input.value = step[1];
        input.maxLength = 2048;
        input.placeholder =
          { clipzyPin: '1', posterStyle: 'next, auto, neon, papier, noc', sweepit: '~/Downloads' }[
            step[0]
          ] || '';
        input.oninput = () => (step[1] = input.value);
        input.hidden = ![
          'clipzyPin',
          'sweepit',
          'posterStyle',
          'hub',
          'obsScene',
          'obsSource',
          'obsMic',
          'home',
          'hue',
          'noteOpen',
          'wait',
          'shortcut',
          'app',
          'path',
          'url',
          'paste',
          'spotify',
          'obsidian',
          'volume',
          'brightness',
          'profile',
        ].includes(step[0]);
        row.append(
          select,
          button('↑', () => {
            if (i) {
              steps.splice(i - 1, 0, ...steps.splice(i, 1));
              draw();
            }
          }),
          button('×', () => {
            steps.splice(i, 1);
            draw();
          }),
          input,
        );
        list.append(row);
      });
    }
    draw();
    modal.append(
      button('+ ' + t('step'), () => {
        if (steps.length < 24) {
          steps.push(['wait', '1']);
          draw();
        }
      }),
    );
  }
  async function save() {
    if (await send('macros', { rev, data })) modal.close();
  }
  modal.append(
    button(
      t('save'),
      () => {
        entry.name = $('#macroName').value.trim();
        if (entry.name) save();
      },
      'primary',
    ),
    button(t('remove'), () => {
      if (confirm(t('macroDelete'))) {
        delete data[key];
        save();
      }
    }),
    button(t('cancel'), () => modal.close()),
  );
}
function bindMacro(b, tile, i) {
  const info = state.catalog?.[tile.macro];
  b.classList.toggle('on', !!info?.active);
  if (!tile.label) b.lastChild.textContent = info?.name || t('macro');
  if (admin || editing) return;
  let start = 0;
  b.disabled = !info || state.role === 'view';
  b.oncontextmenu = (e) => e.preventDefault();
  b.onpointerdown = () => (start = performance.now());
  b.onclick = () => {
    const hold = start > 0 && performance.now() - start >= 550;
    if (!info.confirm || confirm(t('confirmMacro')))
      send('tap', { index: i, rev: state.rev, seq: state.seq + 1, hold, confirmed: info.confirm });
  };
}
