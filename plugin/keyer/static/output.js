'use strict';

const $ = (id) => document.getElementById(id);
// The control page opens this page with ?preview, which shows sample text while nothing is live.
const preview = new URLSearchParams(location.search).has('preview');
const SAMPLE = 'This is sample text\nto set up size and position';
const SAMPLE_FOOTER = 'Song title\nAuthor and copyright';

let state = null;
let drawn = '';

// The footer is HTML. Take only its text. A parsed document runs no scripts and loads nothing.
function footerText(html) {
  const parsed = new DOMParser().parseFromString(html.replace(/<br\s*\/?>/gi, '\n'), 'text/html');
  return parsed.body.textContent.split('\n').map((line) => line.trim()).filter(Boolean).join('\n');
}

function content() {
  const {look, live} = state;
  let {text, footer, first} = live;
  text = text.trim();
  footer = footerText(footer);
  if (preview && !text) [text, footer, first] = [SAMPLE, SAMPLE_FOOTER, true];
  const hidden = !look.visible || (look.follow_blank && live.blank) || !text;
  if (look.footer === 'off' || (look.footer === 'first' && !first)) footer = '';
  return {text, footer, hidden};
}

function draw() {
  if (!state) return;
  const {look} = state;
  const {text, footer, hidden} = content();
  // The poll repeats the same state every second. Leave the picture alone then.
  const key = JSON.stringify([look, text, footer, hidden, innerWidth, innerHeight]);
  if (key === drawn) return;
  drawn = key;

  document.documentElement.style.background = look.background;
  const area = $('area');
  for (const side of ['left', 'right', 'top', 'bottom']) area.style[side] = look[side] + '%';
  area.style.justifyContent = {top: 'flex-start', middle: 'center', bottom: 'flex-end'}[look.valign];
  area.style.alignItems = {left: 'flex-start', center: 'center', right: 'flex-end'}[look.align];

  const block = $('block');
  block.hidden = hidden;
  $('text').textContent = text;
  $('footer').textContent = footer;
  block.style.textAlign = look.align;
  block.style.fontFamily = (look.font ? `"${look.font}", ` : '') + '-apple-system, "Helvetica Neue", Arial, sans-serif';
  block.style.fontWeight = look.bold ? 700 : 400;
  block.style.lineHeight = look.line_height / 100;
  block.style.color = look.color;
  block.style.background = look.box ? look.box_color : 'none';
  if (!hidden) fit(look);
}

// Uses the chosen size, or the largest smaller one at which the text still fits its area. Text is never cut off.
function fit(look) {
  const area = $('area');
  const block = $('block');
  const unit = innerHeight / 1080;
  const apply = (scale) => {
    const size = look.size * unit * scale;
    const outline = look.outline * unit * scale;
    // The stroke is centered on the edge of a letter and its inner half is covered, so it needs twice the width.
    const stroke = (width) => width ? `${2 * width}px ${look.outline_color}` : '';
    $('text').style.fontSize = size + 'px';
    $('text').style.webkitTextStroke = stroke(outline);
    // The title gets a thinner outline, in proportion to its size.
    $('footer').style.fontSize = look.footer_size * unit * scale + 'px';
    $('footer').style.webkitTextStroke = stroke(outline * Math.min(1, look.footer_size / look.size));
    block.style.padding = look.box ? `${size * .2}px ${size * .5}px` : outline + 'px';
  };
  const fits = () => block.offsetHeight <= area.clientHeight && block.scrollWidth <= area.clientWidth;
  apply(1);
  if (fits()) return;
  let low = .02;
  let high = 1;
  for (let step = 0; step < 12; step++) {
    const middle = (low + high) / 2;
    apply(middle);
    if (fits()) low = middle;
    else high = middle;
  }
  apply(low);
}

/* ---------- Start ---------- */

// Never show a warning here, because it would go on air. If OpenLP is gone for a while, remove the old text.
let offlineSince = null;
KeyerLink.watch(
  (next) => { state = next; draw(); },
  (online) => {
    if (online) {
      offlineSince = null;
      return;
    }
    offlineSince = offlineSince || Date.now();
    if (Date.now() - offlineSince > 8000) {
      $('block').hidden = true;
      drawn = '';
    }
  }
);
addEventListener('resize', draw);
// Fonts can arrive after the first drawing and change the width of the text.
document.fonts.addEventListener('loadingdone', () => { drawn = ''; draw(); });
if (navigator.wakeLock) navigator.wakeLock.request('screen').catch(() => {});
