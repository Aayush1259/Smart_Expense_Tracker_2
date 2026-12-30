// The tour. It opens the real app inside a phone and presses its real buttons, one short step at a time.
import { categoryChances } from './logic.js';

const $ = (selector) => document.querySelector(selector);
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;

// A step: [what it says, what it does, where, what it types]. Steps without words are done before you look.
const LAKE = [['', 'tap', '[data-to=groups]'], ['', 'tap', '#screen .row[data-act=open]']];
const CHAPTERS = [
  { name: 'Invite your friends', before: LAKE, steps: [
    ['Tap Invite in the group.', 'tap', '[data-act=invite]'],
    ['Leo scans the code with his camera. The group opens on his phone, with no account.', 'friend'],
    ['He says which person he is.', 'tap', '#p2', '', 'friend'],
    ['Now he sees the same trip and what he owes.', 'tap', 'form .main', '', 'friend']] },
  { name: 'Scan the bill', before: LAKE, steps: [
    ['Tap Add an expense.', 'tap', '[data-act=share]'],
    ['Scan a receipt. Here it is a sample one.', 'tap', '[data-act=sample-receipt]'],
    ['The app reads the shop, date and total on the phone. The photo is never uploaded.', 'until', '.message pre'],
    ['Check the numbers. You can change anything before saving.', 'look', '#amount']] },
  { name: 'Choose how to split it', before: [...LAKE, ['', 'tap', '[data-act=share]'], ['', 'type', 'what', 'Green Table Cafe'], ['', 'type', 'amount', '50']], steps: [
    ['Equal is ready. Tap Percent instead.', 'tap', '#how-percent'],
    ['You ate more, so you take 40%. It says 15% is too much.', 'type', 'v0', '40'],
    ['The others take 20% each. Every amount changes while you type.', 'type3', 'v1,v2,v3', '20'],
    ['It adds up to $50.00, so save it.', 'tap', 'form .main']] },
  { name: 'See who owes what', before: LAKE, steps: [
    ['Eleven small debts become three payments.', 'look', '.card'],
    ['Not sure why? Tap Why these amounts.', 'tap', '[data-act=why]'],
    ['Every line shows what you paid, your share and the running total.', 'look', 'tbody tr:last-child']] },
  { name: 'Pay with a QR code', before: LAKE, steps: [
    ['You owe Mia $12.74. Tap Pay.', 'tap', '[data-act=pay]'],
    ['Type her Venmo name once.', 'type', 'handle', 'mia-sample'],
    ['The code opens Venmo with the amount filled in. PayPal and UPI work too.', 'tap', '[data-act=save-pay]'],
    ['After you pay, mark it as paid.', 'tap', 'form .main']] },
  { name: 'Let it catch mistakes', before: [['', 'tap', '[data-to=add]']], steps: [
    ['Type lunch. A trained model picks the category Food.', 'type', 'what', 'lunch'],
    ['You meant $18.00 but typed 1800.', 'type', 'amount', '1800'],
    ['The app stops, because this is far above your usual food expense.', 'tap', 'form .main'],
    ['Fix it. The box can also add for you: 12.50 plus 5.50.', 'type', 'amount', '12.50+5.50'],
    ['Save. It becomes $18.00.', 'tap', 'form .main']] },
  { name: 'See where the money goes', before: [], steps: [
    ['Open Insights. The line compares this month with last month.', 'tap', '[data-to=insights]'],
    ['See the biggest category.', 'look', '.barrow'],
    ['Tap Food to see every expense behind it.', 'tap', '.barrow[data-name=Food]']] },
];

let turn = 0; // goes up when a new chapter starts, so the old one stops
const wait = (ms) => new Promise((done) => setTimeout(done, calm ? Math.min(ms, 60) : ms));
const page = (who) => $(`#${who} iframe`).contentDocument;
$('#yours .clock').textContent = $('#friend .clock').textContent = new Date().toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }).replace(/ .M/, '');

async function open(who, hash = '') {
  const frame = $(`#${who} iframe`), loaded = new Promise((done) => frame.addEventListener('load', done, { once: true }));
  frame.src = `./?demo=${turn}${who}${hash}`;
  await loaded;
  while (!page(who).querySelector('#tabs button')) await wait(30);
}

function show(who, element) {
  const screen = page(who).querySelector('#screen'), at = element.getBoundingClientRect(), box = screen.getBoundingClientRect();
  if (screen.contains(element) && (at.top < box.top + 10 || at.bottom > box.bottom - 10)) screen.scrollTop += at.top - box.top - box.height / 3;
}
async function point(who, element, press) {
  show(who, element);
  const finger = $(`#${who} .finger`), frame = $(`#${who} iframe`), at = element.getBoundingClientRect();
  finger.hidden = false;
  finger.style.translate = `${frame.offsetLeft + at.left + Math.min(at.width / 2, 150)}px ${frame.offsetTop + at.top + Math.min(at.height / 2, 60)}px`;
  await wait(650);
  if (!press) return;
  finger.classList.add('press');
  await wait(180);
  finger.classList.remove('press');
}

async function act([says, kind, target, value, who = 'yours'], mine) {
  if (kind === 'friend') {
    const link = await new Promise((done) => {
      const inside = $('#yours iframe').contentWindow;
      inside.addEventListener('invite-link', (event) => done(event.detail), { once: true });
      inside.dispatchEvent(new Event('ask-link'));
    });
    $('#friend').hidden = false;
    return open('friend', new URL(link).hash);
  }
  if (kind === 'until') {
    for (let i = 0; i < 300 && !page(who).querySelector(target); i++) { await new Promise((done) => setTimeout(done, 100)); if (mine !== turn) return; }
    return;
  }
  for (const one of kind === 'type3' ? target.split(',') : [target]) {
    const typing = kind.startsWith('type'), element = page(who).querySelector(typing ? `#${one}` : one);
    if (!element) return;
    if (says) await point(who, element, kind !== 'look');
    if (mine !== turn) return;
    if (kind === 'tap') element.click();
    if (typing) {
      element.value = '';
      for (const letter of value) {
        element.value += letter;
        element.dispatchEvent(new Event('input', { bubbles: true }));
        if (says) await wait(90);
        if (mine !== turn) return;
      }
    }
  }
}

function list(open) {
  $('#chapters').innerHTML = CHAPTERS.map((c, i) => `<li class="${i === open ? 'open' : ''}"><button type="button" class="name" data-n="${i}" aria-expanded="${i === open}"><i>${i + 1}</i>${c.name}</button>${i === open ? `<div class="inside"><ul class="steps" aria-live="polite">${c.steps.map(([says]) => `<li>${says}</li>`).join('')}</ul><div class="go">${CHAPTERS[i + 1] ? `<button type="button" class="next" data-n="${i + 1}">Next: ${CHAPTERS[i + 1].name}</button>` : ''}<button type="button" data-n="${i}">Play again</button></div></div>` : ''}</li>`).join('');
}
async function play(i) {
  const mine = ++turn, chapter = CHAPTERS[i];
  list(i);
  $('#friend').hidden = true;
  document.querySelectorAll('.finger').forEach((f) => { f.hidden = true; });
  await open('yours');
  for (const step of chapter.before) { if (mine !== turn) return; await act(step, mine); }
  const lines = document.querySelectorAll('.steps li');
  for (const [n, step] of chapter.steps.entries()) {
    if (mine !== turn) return;
    lines.forEach((l, k) => { l.className = k < n ? 'done' : k === n ? 'now' : ''; });
    $('#now').textContent = step[0];
    await wait(900); // time to read the line first
    if (mine !== turn) return;
    await act(step, mine);
    await wait(1500);
  }
  if (mine === turn) { lines.forEach((l) => { l.className = 'done'; }); document.querySelectorAll('.finger').forEach((f) => { f.hidden = true; }); if (CHAPTERS[i + 1]) $('#now').textContent = `Next: ${CHAPTERS[i + 1].name}`; }
}
$('#chapters').addEventListener('click', (event) => {
  const button = event.target.closest('button');
  if (button) play(Number(button.dataset.n));
});
// "Show me" plays the step of the tour that solves this problem.
$('.problems').addEventListener('click', (event) => {
  const button = event.target.closest('button');
  if (!button) return;
  play(Number(button.dataset.play));
  $('.open .name').focus({ preventScroll: true });
  $(innerWidth > 860 ? 'main' : '.stage').scrollIntoView({ behavior: calm ? 'auto' : 'smooth' });
});
// The same category model as the app, to try with any text.
let model;
$('.try').addEventListener('submit', (event) => event.preventDefault());
$('#store').addEventListener('input', async () => {
  try {
    model ??= fetch('model.json').then((answer) => { if (!answer.ok) throw new Error(answer.status); return answer.json(); });
    const loaded = await model, text = $('#store').value.trim(), [best] = categoryChances(loaded, text), sure = Math.round(best.chance * 100);
    $('#guess').textContent = !text ? 'It runs in this page, so nothing you type is sent.'
      : best.chance >= loaded.minConfidence ? `${best.name}, ${sure}% sure. The app would fill this in.`
        : `Not sure. The best guess is ${best.name} at ${sure}%, so the app would leave it for you to choose.`;
  } catch {
    model = undefined; // so the next letter tries again
    $('#guess').textContent = 'The model could not load. Check your internet and type again.';
  }
});
if (calm) list(0);
else play(0);
