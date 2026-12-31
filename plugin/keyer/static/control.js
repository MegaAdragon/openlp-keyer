// SPDX-FileCopyrightText: 2026 Dominik Zipperle
// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';

const $ = (id) => document.getElementById(id);
const AREAS = {
  corner: {align: 'left', valign: 'top', left: 1.3, right: 0.2, top: 2.2, bottom: 2.2},
  lower: {valign: 'bottom', left: 8, right: 8, top: 60, bottom: 6},
  upper: {valign: 'top', left: 8, right: 8, top: 6, bottom: 60},
  full: {valign: 'middle', left: 8, right: 8, top: 8, bottom: 8}
};
const OPPOSITE = {left: 'right', right: 'left', top: 'bottom', bottom: 'top'};
const LARGEST_SUM = 90;  // two opposite edges must leave 10 percent for the text

document.documentElement.lang = LANGUAGE;
document.querySelectorAll('[data-text]').forEach((element) => { element.textContent = TEXT[element.dataset.text]; });
document.querySelectorAll('[data-title]').forEach((element) => { element.title = TEXT[element.dataset.title]; });

let look = null;
let live = null;
let token = sessionStorage.getItem('openlp-token') || '';
let waiting = {};      // changes that are not sent yet
let sending = false;
let offline = false;
let infoLoaded = false;

/* ---------- Sending ---------- */

function problem(text) {
  $('status').textContent = text;
  $('status').hidden = !text;
}

// Asks until the login works. Returns false if the operator closes the dialog with Escape.
async function askLogin() {
  const dialog = $('login');
  $('login-error').hidden = true;
  for (;;) {
    dialog.returnValue = '';
    dialog.showModal();
    await new Promise((resolve) => dialog.addEventListener('close', resolve, {once: true}));
    const password = $('password').value;
    $('password').value = '';
    if (dialog.returnValue !== 'login') return false;
    const response = await fetch('/api/v2/core/login', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({username: $('user').value, password}),
      signal: AbortSignal.timeout(5000)
    });
    if (response.ok) {
      token = (await response.json()).token;
      sessionStorage.setItem('openlp-token', token);
      return true;
    }
    $('login-error').hidden = false;
  }
}

// Returns null if the operator does not log in.
async function post(path, body) {
  const response = await fetch('/keyer/api/' + path, {
    method: 'POST',
    headers: {'Content-Type': 'application/json', Authorization: token},
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(5000)
  });
  if (response.status === 401) return await askLogin() ? post(path, body) : null;
  const answer = await response.json();
  if (!response.ok) throw new Error(answer.error);
  return answer;
}

// A slider fires many times a second. While one request is on its way, collect the changes and send them together.
async function change(changes) {
  Object.assign(waiting, changes);
  Object.assign(look, changes);
  show();
  if (sending) return;
  sending = true;
  try {
    while (Object.keys(waiting).length) {
      const batch = waiting;
      waiting = {};
      if (!await post('look', batch)) waiting = {};  // the next poll brings back the old look
    }
    problem('');
  } catch (error) {
    waiting = {};
    problem(TEXT.failed.replace('{error}', error.message));
  }
  sending = false;
}

/* ---------- Showing ---------- */

function show() {
  document.querySelectorAll('[data-look]').forEach((input) => {
    const value = look[input.dataset.look];
    if (input.type === 'checkbox') input.checked = value;
    else if (input.value !== String(value)) input.value = value;
    const output = input.parentElement.querySelector('output');
    if (output) output.textContent = value.toLocaleString(LANGUAGE) + (input.dataset.unit || ' %');
  });
  // Keep a font that this computer does not have, instead of showing an empty choice.
  if ($('font').selectedIndex < 0) {
    $('font').add(new Option(look.font, look.font));
    $('font').value = look.font;
  }
  document.querySelectorAll('[data-area]').forEach((button) => {
    const area = AREAS[button.dataset.area];
    button.classList.toggle('active', Object.keys(area).every((name) => area[name] === look[name]));
  });
  document.querySelectorAll('[data-background]').forEach((button) => {
    button.classList.toggle('active', button.dataset.background === look.background);
  });
  $('visible').textContent = look.visible ? TEXT.text_on : TEXT.text_hidden;
  $('visible').classList.toggle('active', !look.visible);
  for (const side of Object.keys(OPPOSITE)) $('frame').style[side] = look[side] + '%';

  let note = TEXT.note_live;
  if (!look.visible) note = TEXT.note_hidden;
  else if (look.follow_blank && live.blank) note = TEXT.note_blank;
  else if (!live.text.trim()) note = TEXT.note_sample;
  $('note').textContent = note;

  const clashes = [['color', TEXT.text], look.outline && ['outline_color', TEXT.outline], look.box && ['box_color', TEXT.clash_box]]
    .filter((pair) => pair && near(look[pair[0]], look.background)).map((pair) => pair[1]);
  $('clash').hidden = !clashes.length;
  $('clash').textContent = TEXT.clash.replace('{parts}', clashes.join(', '));
}

function near(one, other) {
  const parts = (color) => [1, 3, 5].map((start) => parseInt(color.slice(start, start + 2), 16));
  const [a, b] = [parts(one), parts(other)];
  return Math.hypot(...a.map((value, index) => value - b[index])) < 120;
}

KeyerLink.watch(
  (state) => {
    live = state.live;
    // Do not let an older answer move a slider back while newer changes are on their way.
    if (!look || !sending) look = state.look;
    show();
  },
  (online) => {
    if (!online) problem(TEXT.offline);
    else if (offline) problem('');
    offline = !online;
    if (online && !infoLoaded) loadInfo();
  }
);

/* ---------- Controls ---------- */

document.querySelectorAll('[data-look]').forEach((input) => {
  input.oninput = () => {
    if (!look) return;
    const name = input.dataset.look;
    const value = input.type === 'checkbox' ? input.checked : input.type === 'range' ? Number(input.value) : input.value;
    const changes = {[name]: value};
    // Push the opposite edge away when the two would meet.
    const other = OPPOSITE[name];
    if (other && value + look[other] > LARGEST_SUM) changes[other] = LARGEST_SUM - value;
    change(changes);
  };
});
document.querySelectorAll('[data-area]').forEach((button) => {
  button.onclick = () => look && change(AREAS[button.dataset.area]);
});
document.querySelectorAll('[data-background]').forEach((button) => {
  button.onclick = () => look && change({background: button.dataset.background});
});
$('visible').onclick = () => look && change({visible: !look.visible});
$('reset').onclick = async () => {
  if (!look || !confirm(TEXT.reset_question)) return;
  try {
    const answer = await post('reset', {});
    if (answer) look = answer.look;
    show();
  } catch (error) {
    problem(TEXT.failed.replace('{error}', error.message));
  }
};

// The preview is a real 1920 x 1080 page, made smaller, so it breaks lines exactly like the output.
new ResizeObserver(([entry]) => {
  document.querySelector('#preview iframe').style.transform = `scale(${entry.contentRect.width / 1920})`;
}).observe($('preview'));

async function loadInfo() {
  infoLoaded = true;
  try {
    const info = await (await fetch('/keyer/api/info')).json();
    $('font').length = 1;  // keep only the standard font
    for (const name of info.fonts) $('font').add(new Option(name, name));
    if (look) show();
    // "localhost" only works on this computer, so show the address that other devices can use.
    const local = ['localhost', '127.0.0.1'].includes(location.hostname);
    const origin = local && info.address ? `http://${info.address}:${location.port}` : location.origin;
    $('address').textContent = $('address').href = `${origin}/keyer/output`;
  } catch (error) {
    infoLoaded = false;  // try again with the next poll
  }
}
