'use strict';
let socket,
  heartbeat = 0,
  retryAt = 0;
Object.assign(strings, {
  pointer: ['Touchpad & keyboard', 'Gładzik i klawiatura'],
  allowPointer: [
    'Allow this device to move, click and paste into any foreground window until disabled or restarted?',
    'Zezwolić urządzeniu na ruch kursora, klikanie i wklejanie w aktywnym oknie do wyłączenia lub restartu?',
  ],
  move: ['Drag to move · two fingers to scroll', 'Przesuń palcem · przewijaj dwoma'],
  pasteRemote: ['Paste into active app', 'Wklej do aktywnej aplikacji'],
  leftClick: ['Left click', 'Lewy przycisk'],
  rightClick: ['Right click', 'Prawy przycisk'],
  motion: ['Motion pointer', 'Wskaźnik ruchowy'],
});
function connectLive() {
  if (!state.pointer && $('#pad')) modal.close();
  if ((socket && socket.readyState < 2) || Date.now() < retryAt || document.hidden || stopped) return;
  socket = new WebSocket(
    (location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/live',
  );
  const ws = socket;
  ws.onopen = () => ws.send(key);
  ws.onmessage = () => {
    heartbeat = Date.now();
    if (!busy && !document.hidden && !stopped) send();
  };
  ws.onclose = () => {
    if (ws === socket) {
      heartbeat = 0;
      retryAt = Date.now() + 5000;
    }
  };
}
document.addEventListener('visibilitychange', () => {
  if (document.hidden) socket?.close();
});
function remotePad() {
  showDialog(
    `<h2>${t('pointer')}</h2><div id="pad">${t('move')}</div><div class="row" id="clicks"></div><input id="typing" maxlength="500" autocomplete="off" placeholder="${t('pasteRemote')}"><div class="row" id="typingTools"></div>`,
  );
  const emit = (kind, extra = {}) => {
    if (
      !state.pointer ||
      offline ||
      document.hidden ||
      socket?.readyState !== 1 ||
      socket.bufferedAmount > 4096
    )
      return;
    socket.send(JSON.stringify({ kind, ...extra }));
  };
  const pad = $('#pad');
  let last;
  pad.ontouchstart = (e) => (last = e.touches[0]);
  pad.ontouchmove = (e) => {
    e.preventDefault();
    const p = e.touches[0],
      x = Math.round(p.clientX - last.clientX),
      y = Math.round(p.clientY - last.clientY);
    if (e.touches.length > 1) {
      if (Math.abs(y) < 6) return;
      emit('scroll', { y: Math.sign(y) });
    } else emit('move', { x: 2 * x, y: 2 * y });
    last = p;
  };
  for (const k of ['left', 'right']) $('#clicks').append(button(t(k + 'Click'), () => emit(k)));
  $('#typingTools').append(
    button(t('pasteRemote'), () => {
      emit('text', { value: $('#typing').value });
      $('#typing').value = '';
    }),
    button('⌫', () => emit('backspace')),
    button('↵', () => emit('enter')),
  );
  let prev;
  const orient = (e) => {
    if (prev)
      emit('move', {
        x: Math.round((e.gamma - prev.gamma) * 5),
        y: Math.round((e.beta - prev.beta) * 5),
      });
    prev = e;
  };
  if (window.DeviceOrientationEvent)
    modal.append(
      button(t('motion'), async (e) => {
        const b = e.currentTarget;
        try {
          if (
            DeviceOrientationEvent.requestPermission &&
            (await DeviceOrientationEvent.requestPermission()) !== 'granted'
          )
            return;
          if (b.classList.toggle('on')) window.addEventListener('deviceorientation', orient);
          else window.removeEventListener('deviceorientation', orient);
        } catch {
          toast(t('unavailable'));
        }
      }),
    );
  modal.addEventListener('close', () => window.removeEventListener('deviceorientation', orient), {
    once: true,
  });
  modal.append(button(t('cancel'), () => modal.close()));
}
