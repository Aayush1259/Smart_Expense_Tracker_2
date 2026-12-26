import { balances, categoryChances, CURRENCIES, forecast, isUnusuallyHigh, money, plain, readAmount, settleUp, split, toCents, usualAmount } from './logic.js';
import { CATEGORIES, checkState, emptyState, forget, load, newId, save, validPay } from './store.js';
import { iso, sampleState } from './sample.js';
import { bars, monthChart } from './charts.js';
import { icon, tile } from './icons.js';
import { calculate } from './logic.js';
import { paceChart, readPace } from './charts.js';
import { APPS, appsFor, cleanName } from './pay.js';
import { qrSvg } from './qr.js';
import { changes, merge, pack, unpack } from './invite.js';
import { readReceipt, sampleReceipt, textFromFile } from './receipt.js';
import { download, readBankFile, toCsv } from './files.js';

const $ = (selector) => document.querySelector(selector);
const esc = (text) => String(text).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const demo = new URLSearchParams(location.search).has('demo'); // the simulator never saves
const METHODS = { equal: 'Equal', exact: 'Amounts', percent: 'Percent', shares: 'Shares' };
const HELP = { equal: 'Untick anyone who was not part of it.', exact: 'Type what each person owes.', percent: 'Must add up to 100.', shares: '2 shares pays double.' };
// Another website must not show the app inside its own page and trick a person into pressing a button.
if (window !== window.top && !demo) {
  try { void window.top.location.href; } catch {
    document.body.textContent = 'Open this app in its own tab.';
    throw new Error('The app is inside another website.');
  }
}
const INSTALLED = matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
const IPHONE = /iPhone|iPad/.test(navigator.userAgent) || (/Mac/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
let installer = null; // the browser's own install question, when it has one
const now = new Date(), today = iso(now), month = today.slice(0, 7);
const monthStart = (back) => new Date(now.getFullYear(), now.getMonth() - back, 1);
const monthKey = (back) => iso(monthStart(back)).slice(0, 7);
const monthName = (back, style = 'short') => monthStart(back).toLocaleDateString('en-US', { month: style });
const shortDate = (text) => new Date(`${text}T12:00`).toLocaleDateString('en-US', { month: 'short', day: 'numeric', ...(text.slice(0, 4) !== today.slice(0, 4) && { year: 'numeric' }) });

let model, state, before = null;
const ui = { screen: 'home', group: null, form: null, message: '', back: 0, query: '', category: '', when: '' };

// ---- Reading the data ----
const live = (list) => list.filter((x) => !x.deleted);
const group = () => state.groups.find((g) => g.id === ui.group);
const inUse = (g, id) => live(g.expenses).some((e) => e.paidBy === id || e.shares[id]) || live(g.payments).some((p) => p.from === id || p.to === id);
const peopleOf = (g) => g.people.filter((p) => !p.deleted || inUse(g, p.id));
const nameOf = (g, id) => (id === g.me ? 'You' : g.people.find((p) => p.id === id).name);
const groupBalances = (g) => balances(g.people.map((p) => p.id), live(g.expenses), live(g.payments).map((p) => [p.from, p.to, p.cents]));
/** Your own expenses, plus your share of every group expense in the same currency. */
const spending = () => [...state.expenses, ...state.groups.filter((g) => g.currency === state.currency).flatMap((g) => live(g.expenses).filter((e) => e.shares[g.me]).map((e) => ({ ...e, cents: e.shares[g.me], group: g })))]
  .sort((a, b) => b.date.localeCompare(a.date));
const total = (list) => list.reduce((sum, e) => sum + e.cents, 0);
const inMonth = (back) => spending().filter((e) => e.date.startsWith(monthKey(back)));
const cash = (cents) => money(cents, state.currency);
const guess = (text) => (model && text.trim() ? categoryChances(model, text)[0] : null);

function nextBill(bill) {
  const next = bill.paidMonth === month ? -1 : 0, start = monthStart(next);
  const last = new Date(start.getFullYear(), start.getMonth() + 1, 0).getDate(); // the 31st becomes the 28th in February
  return iso(new Date(start.getFullYear(), start.getMonth(), Math.min(bill.day, last)));
}
const daysTo = (date) => Math.round((Date.parse(date) - Date.parse(today)) / 864e5);
const dueText = (n) => (n < 0 ? `${-n} days late` : n === 0 ? 'today' : n === 1 ? 'tomorrow' : `in ${n} days`);

// ---- Pieces of a screen ----
const options = (list, chosen) => list.map(([value, text]) => `<option value="${esc(value)}"${value === chosen ? ' selected' : ''}>${esc(text)}</option>`).join('');
const top = (small, big, after = '', back) => `<div class="top">${back ? `<button class="back" data-act="go" data-to="${back[0]}">${icon('back')}${esc(back[1])}</button>` : ''}${ui.screen === 'home' ? `<button class="gear" data-act="go" data-to="settings" aria-label="Settings">${icon('settings')}</button>` : ''}<p>${small}</p><h1>${big}</h1>${after && `<p>${after}</p>`}</div>`;
const card = (html) => `<div class="card">${html}</div>`;
const COLORS = 6;
const avatar = (g, id) => `<span class="face c${g.people.findIndex((p) => p.id === id) % COLORS}" aria-hidden="true">${esc([...(id === g.me ? 'You' : nameOf(g, id))][0].toUpperCase())}</span>`;
const field = (id, label, value = '', extra = '') => `<label for="${id}">${label}</label><input id="${id}" autocomplete="off" value="${esc(value)}" ${extra}>`;
const owed = (cents, g) => cents > 0 ? `<span class="good">you are owed ${money(cents, g.currency)}</span>` : cents < 0 ? `<span class="bad">you owe ${money(-cents, g.currency)}</span>` : '<span>settled up</span>';
const row = (e) => `<button class="row" data-act="edit" data-id="${e.id}" data-group="${e.group?.id || ''}">${tile(e.category)}<span>${esc(e.text)}<small>${esc(e.category)}, ${shortDate(e.date)}${e.group ? `, ${esc(e.group.name)}` : ''}</small></span><span>${cash(e.cents)}</span></button>`;
const groupRow = (g, e) => {
  const inside = `${tile(e.category)}<span>${esc(e.text)}<small>${esc(nameOf(g, e.paidBy))} paid, ${shortDate(e.date)}</small></span><span>${money(e.cents, g.currency)}<small>your share ${money(e.shares[g.me] || 0, g.currency)}</small></span>`;
  return `<button class="row" data-act="edit" data-id="${e.id}" data-group="${g.id}">${inside}</button>`;
};

// ---- The add and edit form ----
const usualSplit = (g) => (g?.last && peopleOf(g).every((p) => p.id in g.last.values) ? g.last : null);
function newForm(where = '') {
  const g = state.groups.find((x) => x.id === where), last = usualSplit(g);
  return { id: null, what: '', amount: '', date: today, category: '', where, paid: g?.me, how: last?.how || 'equal', values: last ? typedValues(last.how, last.values) : {} };
}
const typedValues = (how, values) => Object.fromEntries(Object.entries(values).map(([p, n]) => [p, how === 'exact' || how === 'percent' ? String(n / 100) : String(n)]));
const formGroup = () => state.groups.find((g) => g.id === ui.form.where);

/** What everyone owes with the numbers typed so far. */
function splitNow(f = ui.form) {
  const g = state.groups.find((x) => x.id === f.where), cents = readAmount(f.amount), values = {};
  for (const p of peopleOf(g)) {
    const typed = (f.values[p.id] ?? (f.how === 'equal' || f.how === 'shares' ? '1' : '0')).trim() || '0';
    if (f.how === 'exact' || f.how === 'percent') values[p.id] = toCents(typed);
    else if (/^\d{1,4}$/.test(typed)) values[p.id] = Number(typed);
    else throw new Error('Shares must be whole numbers.');
  }
  const used = Object.values(values).reduce((a, b) => a + b, 0);
  const left = f.how === 'exact' ? cents - used : f.how === 'percent' ? 10000 - used : 0;
  return { cents, values, left, shares: left ? null : split(cents, f.how, values) };
}
/** Going to another way of splitting keeps the same result, so there is less to type. */
function changeHow(how) {
  const f = ui.form;
  let shares = null;
  try { ({ shares } = splitNow()); } catch { /* nothing to keep yet */ }
  f.how = how;
  const g = formGroup(), ids = peopleOf(g).map((p) => p.id);
  if (how === 'exact') f.values = shares ? typedValues('exact', shares) : {};
  else if (how === 'percent') f.values = typedValues('percent', split(10000, 'shares', shares && Object.values(shares).some(Boolean) ? shares : Object.fromEntries(ids.map((p) => [p, 1]))));
  else f.values = shares ? Object.fromEntries(ids.map((p) => [p, shares[p] ? '1' : '0'])) : {};
}
const PAD = ['7', '8', '9', '÷', '4', '5', '6', '×', '1', '2', '3', '−', '0', '.', '%', '+', '(', ')', '⌫'];

function splitFields(f, g) {
  return `<label for="paid">Paid by</label><select id="paid">${options(peopleOf(g).map((p) => [p.id, nameOf(g, p.id)]), f.paid || g.me)}</select>
    <p class="label" id="how">How to split</p><div class="seg" role="group" aria-labelledby="how">${Object.entries(METHODS).map(([id, name]) => `<button type="button" id="how-${id}" data-act="how" data-how="${id}" aria-pressed="${f.how === id}">${name}</button>`).join('')}</div>
    <p class="hint">${HELP[f.how]}</p>
    ${peopleOf(g).map((p, i) => `<label class="person" for="v${i}">${avatar(g, p.id)}<span>${esc(nameOf(g, p.id))}<small data-cents="${p.id}"></small></span>${f.how === 'equal'
      ? `<input type="checkbox" id="v${i}" data-person="${p.id}"${f.values[p.id] === '0' ? '' : ' checked'}>`
      : `<input id="v${i}" inputmode="${f.how === 'shares' ? 'numeric' : 'decimal'}" autocomplete="off" maxlength="10" data-person="${p.id}" value="${esc(f.values[p.id] ?? (f.how === 'shares' ? '1' : '0'))}">`}</label>`).join('')}
    <p class="left" id="left" role="status"></p>`;
}

const SCREENS = {
  home() {
    const sums = {}, list = spending();
    for (const g of state.groups) sums[g.currency] = (sums[g.currency] || 0) + groupBalances(g)[g.me];
    const owes = Object.entries(sums).filter(([, n]) => n).map(([c, n]) => (n > 0 ? `are owed ${money(n, c)}` : `owe ${money(-n, c)}`)), others = Object.keys(sums).filter((c) => c !== state.currency);
    const bills = state.bills.map((b) => ({ ...b, days: daysTo(nextBill(b)) })).filter((b) => b.days <= 10).sort((a, b) => a.days - b.days);
    return `${top(`Spent in ${monthName(0, 'long')}`, cash(total(inMonth(0))), state.groups.length ? `${owes.length ? `You ${owes.join(' and ')} in your groups` : 'You are settled up with everyone'}${others.length ? `. The total above leaves out groups in ${others.join(' and ')}` : ''}` : '')}
      ${bills.length ? `<h2>Coming up</h2>${card(bills.map((b) => `<div class="row">${tile(b.category)}<span>${esc(b.name)}<small>${dueText(b.days)}, ${cash(b.cents)}</small></span><button class="small" data-act="bill" data-id="${b.id}">Mark as paid</button></div>`).join(''))}` : ''}
      <h2>Latest expenses</h2>${card(list.slice(0, 7).map(row).join('') || '<p>Nothing yet. Add your first expense, or make a group to share costs.</p>')}
      ${list.length > 7 ? '<button class="plain" data-act="find">Search all expenses</button>' : ''}
      ${list.length ? '' : '<button class="main" data-act="go" data-to="add">Add an expense</button>'}`;
  },
  add() {
    ui.form ??= newForm();
    const f = ui.form, g = formGroup();
    return `${top(f.id ? 'Change anything, then save' : g ? `Shared with ${esc(g.name)}` : 'Only yours', f.id ? 'Edit expense' : 'Add an expense')}
      <form data-form="add">
      ${f.scan ? `<div class="message"${f.scan.sure === false ? ' data-check' : ''}>${f.scan.html}</div>` : ''}
      ${f.id ? '' : `<div class="scan"><label class="small file" for="photo">${icon('camera')}Scan a receipt</label><input type="file" id="photo" accept="image/*,application/pdf">${state.sample ? '<button class="plain" type="button" data-act="sample-receipt">Use a sample receipt</button>' : ''}</div>`}
      ${field('what', 'What was it for?', f.what, 'maxlength="60"')}
      <label for="amount">Amount${state.currency === (g?.currency || state.currency) ? '' : ` in ${g.currency}`}</label>
      <div class="with"><input id="amount" inputmode="decimal" autocomplete="off" maxlength="60" value="${esc(f.amount)}"><button type="button" class="small" id="calc" data-act="calc" aria-expanded="${Boolean(f.pad)}" aria-label="Calculator">${icon('calc')}</button></div>
      <p class="hint" id="sum" role="status"></p>
      ${f.pad ? `<div class="pad">${PAD.map((k) => `<button type="button" data-act="key" data-key="${k}"${k === '⌫' ? ' aria-label="Delete"' : ''}>${k}</button>`).join('')}<button type="button" class="use" data-act="use">Use result</button></div>` : ''}
      <div class="pair"><div>${field('date', 'Date', f.date, 'type="date" required')}</div>
      <div><label for="where">Who shares it</label><select id="where">${options([['', 'Only me'], ...state.groups.map((x) => [x.id, x.name])], f.where)}</select></div></div>
      ${g ? splitFields(f, g) : ''}
      <label for="category">Category</label><select id="category">${options([['', 'Suggest one for me'], ...CATEGORIES.map((c) => [c, c])], f.category)}</select>
      <p class="hint" id="guess" role="status"></p>
      ${ui.message}<button class="main">${f.id ? 'Save changes' : 'Save expense'}</button></form>
      ${f.id ? '<button class="plain bad" data-act="delete">Delete this expense</button>' : f.what || f.amount ? '<button class="plain" data-act="clear">Clear the form</button>' : ''}
      `;
  },
  groups() {
    return `${top('Shared with other people', 'Groups')}${card(state.groups.map((g) =>
      `<button class="row" data-act="open" data-id="${g.id}"><span class="faces">${peopleOf(g).slice(0, 3).map((p) => avatar(g, p.id)).join('')}</span><span>${esc(g.name)}<small>${peopleOf(g).map((p) => esc(nameOf(g, p.id))).join(', ')}</small></span>${owed(groupBalances(g)[g.me], g)}</button>`).join('') || '<p>No groups yet. Make one for a trip, a home or a dinner.</p>')}
      ${ui.message}
      <h2>Got an invite?</h2><form data-form="paste">${field('link', 'Paste the link here', '', 'inputmode="url" autocapitalize="none"')}<button class="main">Open the invite</button></form>
      <h2>New group</h2><form data-form="group">${field('gname', 'Name', '', 'maxlength="40" placeholder="Lake trip"')}${field('gpeople', 'Other people, with a comma between names', '', 'maxlength="300" placeholder="Mia, Leo"')}
      <p class="hint">They don’t need an account.</p>
      <label for="gcurrency">Currency</label><select id="gcurrency">${options(CURRENCIES.map((c) => [c, c]), state.currency)}</select><button class="main">Make group</button></form>`;
  },
  group() {
    const g = group(), b = groupBalances(g), pay = settleUp(b).sort((x, y) => y.includes(g.me) - x.includes(g.me)), list = live(g.expenses).sort((x, y) => y.date.localeCompare(x.date));
    return `${top('', esc(g.name), b[g.me] > 0 ? `You are owed ${money(b[g.me], g.currency)}` : b[g.me] < 0 ? `You owe ${money(-b[g.me], g.currency)}` : 'You are settled up', ['groups', 'All groups'])}
      ${ui.message}<div class="actions"><button class="main" data-act="share">Add an expense</button>
      <button class="small" data-act="invite">${icon('invite')}Invite</button>
      </div>
      <h2>To settle up</h2><div class="card">${pay.map(([from, to, cents]) => `<div class="row">${avatar(g, from)}<span>${esc(nameOf(g, from))} ${from === g.me ? 'pay' : 'pays'} ${to === g.me ? 'you' : esc(nameOf(g, to))}<small>${money(cents, g.currency)}</small></span>
        <button class="small" data-act="pay" data-from="${from}" data-to="${to}" data-cents="${cents}">${from === g.me ? 'Pay' : to === g.me ? 'Get paid' : 'Settle'}</button></div>`).join('') || '<p>Everyone is settled up.</p>'}
      ${list.length ? `<button class="plain" data-act="why" data-id="${g.me}">Why these amounts?</button>` : ''}
      </div><h2>Shared expenses</h2>${card(list.map((e) => groupRow(g, e)).join('') || '<p>Nothing yet.</p>')}
      ${list.length ? `<h2>Who paid what</h2>${card(bars(peopleOf(g).map((p) => ({ id: p.id, name: esc(nameOf(g, p.id)), cents: total(list.filter((e) => e.paidBy === p.id)), small: `share ${money(list.reduce((s, e) => s + (e.shares[p.id] || 0), 0), g.currency)}` })).sort((x, y) => y.cents - x.cents), g.currency, 'why'))}` : ''}
      ${live(g.payments).length ? `<h2>Payments</h2>${card(live(g.payments).map((p) => `<div class="row">${avatar(g, p.from)}<span>${esc(nameOf(g, p.from))} paid ${p.to === g.me ? 'you' : esc(nameOf(g, p.to))}<small>${shortDate(p.date)}, ${money(p.cents, g.currency)}</small></span><button class="small" data-act="unpay" data-id="${p.id}">Remove</button></div>`).join(''))}` : ''}
      <h2>People</h2><div class="card">${peopleOf(g).map((p) => `<div class="row">${avatar(g, p.id)}<span>${esc(nameOf(g, p.id))}</span>${inUse(g, p.id) || p.id === g.me ? '' : `<button class="small" data-act="leave" data-id="${p.id}">Remove</button>`}</div>`).join('')}
      <form data-form="person"><div class="with">${`<input id="pname" autocomplete="off" maxlength="40" placeholder="Name" aria-label="Name of a new person">`}<button class="small">Add person</button></div></form></div>
      <button class="plain bad" data-act="drop">Delete this group</button>`;
  },
  why() {
    const g = group(), who = ui.who;
    let sum = 0;
    const steps = [
      ...live(g.expenses).filter((e) => e.paidBy === who || e.shares[who]).map((e) => ({ date: e.date, text: e.text, about: `${e.paidBy === who ? `paid ${money(e.cents, g.currency)}, ` : ''}share ${money(e.shares[who] || 0, g.currency)}`, cents: (e.paidBy === who ? e.cents : 0) - (e.shares[who] || 0) })),
      ...live(g.payments).filter((p) => p.from === who || p.to === who).map((p) => ({ date: p.date, text: 'Payment', about: `${nameOf(g, p.from)} paid ${nameOf(g, p.to)}`, cents: p.from === who ? p.cents : -p.cents })),
    ].sort((a, b) => a.date.localeCompare(b.date));
    const rows = steps.map((s) => { sum += s.cents; return `<tr><td>${esc(s.text)}<small>${shortDate(s.date)}, ${esc(s.about)}</small></td><td>${s.cents < 0 ? '' : '+'}${money(s.cents, g.currency)}</td><td>${money(sum, g.currency)}</td></tr>`; }).join('');
    return `${top('How this amount was made', money(Math.abs(sum), g.currency), `${esc(nameOf(g, who))} ${who === g.me ? (sum < 0 ? 'owe' : 'are owed') : sum < 0 ? 'owes' : 'is owed'} this`, ['group', g.name])}
      <label for="who">Show</label><select id="who">${options(peopleOf(g).map((p) => [p.id, nameOf(g, p.id)]), who)}</select>
      ${card(`<table><thead><tr><th>What</th><th>Change</th><th>Total</th></tr></thead><tbody>${rows}</tbody></table>`)}
      <p class="hint">Then the app joins debts together, so fewer payments are needed. You may pay someone who did not pay for your meal, but the total you pay stays the same.</p>`;
  },
  pay() {
    const g = group(), p = ui.pay, to = g.people.find((x) => x.id === p.to), kinds = appsFor(g.currency);
    const names = p.to === g.me ? { ...to.pay, ...state.pay } : to.pay, ready = kinds.filter((k) => names[k]);
    p.kind = kinds.includes(p.kind) ? p.kind : ready[0] || kinds[0];
    let cents = 0;
    try { cents = readAmount(p.amount); } catch { /* the amount is not finished */ }
    const app = APPS[p.kind], handle = names[p.kind], link = handle && cents ? app.link(handle, cents, g.currency, g.name, to.name) : '';
    const label = `${esc(nameOf(g, p.from))} ${p.from === g.me ? 'pay' : 'pays'} ${p.to === g.me ? 'you' : esc(to.name)}`;
    return `${top(label, cents ? money(cents, g.currency) : '…', `of ${money(p.owed, g.currency)}`, ['group', g.name])}
      <form data-form="pay">${field('part', 'Amount. Change it to pay only a part.', p.amount, 'inputmode="decimal" maxlength="12"')}
      ${kinds.length > 1 ? `<p class="label">Pay with</p><div class="seg">${kinds.map((k) => `<button type="button" id="k-${k}" data-act="kind" data-kind="${k}" aria-pressed="${k === p.kind}">${APPS[k].name}</button>`).join('')}</div>` : ''}
      ${handle ? `<div class="pay">${qrSvg(state.sample ? `Sample only. This would open ${app.name} to pay ${money(cents, g.currency)}.` : link, `QR code to pay with ${app.name}`)}
        <p>${state.sample ? 'This is a sample code, so nobody can be paid by mistake.' : `Scan it to open ${app.name}. <b>Check the name and amount there before you pay.</b>`}</p>
        ${state.sample || p.to === g.me ? '' : `<a class="small" href="${esc(link)}" target="_blank" rel="noopener">Open ${app.name} on this phone</a>`}<p class="hint">${esc(app.label)}: ${esc(handle)} <button type="button" class="plain" data-act="forget-pay">Change</button></p></div>`
        : `${field('handle', `${p.to === g.me ? 'Your' : `${esc(to.name)}’s`} ${app.label}`, '', `maxlength="60" autocapitalize="none" placeholder="${p.kind === 'upi' ? 'name@bank' : 'without the @'}"`)}<button class="small" type="button" data-act="save-pay">Show the QR code</button>`}
      ${ui.message}<button class="main">Mark as paid</button><p class="hint">This app can’t see your bank, so only mark it after the money has moved.</p></form>
      ${p.from === g.me ? '' : `<button class="plain" data-act="remind">Send a reminder</button>`}`;
  },
  invite() {
    const g = group();
    const code = ui.link && qrSvg(ui.link, 'QR code with the invite');
    return `${top('Invite people', esc(g.name), '', ['group', g.name])}
      ${ui.link ? (code ? `<div class="pay">${code}<p>Scan it with a phone camera, or send the link.</p></div>` : '<p>This group is too big for a QR code. Send the link instead.</p>') : '<p>Making the link…</p>'}
      <button class="main" data-act="send">Share the link</button>
      <label class="person" for="withpay"><span>Include payment names<small>Needed if they want to pay by QR</small></span><input type="checkbox" id="withpay"${ui.withPay ? ' checked' : ''}></label>
      ${ui.message}
      <h2>How it works</h2><ul><li>The link holds a copy of the group. Nobody needs an account.</li><li>Later changes don’t send themselves. Share the link again, and the app joins both copies.</li><li>Anyone with the link can read the group, so send it only to its members.</li></ul>`;
  },
  incoming() {
    const theirs = ui.incoming, mine = state.groups.find((g) => g.id === theirs.id);
    if (mine && !state.sample) {
      const c = changes(mine, theirs), any = c.added + c.changed + c.deleted + c.joined + c.pay.length;
      return `${top('An invite for a group you have', esc(mine.name))}<p>${any ? `It adds ${c.added}, changes ${c.changed} and deletes ${c.deleted} expenses or payments. Your own are kept. If both of you changed the same one, the newer change wins.${c.joined ? ` New people: ${c.joined}.` : ''}` : 'Your copy already has everything in it.'}</p>${c.pay.length ? `<div class="message bad">This changes how ${c.pay.map(esc).join(' and ')} ${c.pay.length > 1 ? 'get' : 'gets'} paid. Ask them before you send money.</div>` : ''}
        <button class="main" data-act="merge">${any ? 'Join both copies' : 'Open the group'}</button><button class="plain" data-act="go" data-to="home">Cancel</button>`;
    }
    return `${top('You are invited to', esc(theirs.name), `${live(theirs.expenses).length} expenses, ${theirs.people.length} people`)}<form data-form="join"><fieldset><legend>Which person are you?</legend>
      ${theirs.people.filter((p) => !p.deleted).map((p, i) => `<label class="person" for="p${i}"><span>${esc(p.name)}</span><input type="radio" name="who" id="p${i}" value="${p.id}"></label>`).join('')}
      <label class="person" for="pnew"><span>I am not in this list</span><input type="radio" name="who" id="pnew" value="new"></label></fieldset>${field('myname', 'Your name, if you are not in the list', '', 'maxlength="40"')}
      ${ui.message}<button class="main">Join the group</button></form><button class="plain" data-act="go" data-to="home">Not now</button>`;
  },
  find() {
    return `${top('All expenses', 'Search', '', ['home', 'Home'])}${field('query', 'Search', ui.query, 'type="search" placeholder="Lunch"')}
      <div class="pair"><div><label for="fcategory">Category</label><select id="fcategory">${options([['', 'All'], ...CATEGORIES.map((c) => [c, c])], ui.category)}</select></div>
      <div><label for="fwhen">Month</label><select id="fwhen">${options([['', 'All'], ...[...new Set(spending().map((e) => e.date.slice(0, 7)))].map((m) => [m, new Date(`${m}-15T12:00`).toLocaleDateString('en-US', { month: 'long', year: 'numeric' })])], ui.when)}</select></div></div><div id="found">${found()}</div>`;
  },
  budget() {
    const spent = (c) => total(inMonth(0).filter((e) => e.category === c));
    return `${top(monthName(0, 'long'), 'Budgets')}${card(Object.entries(state.budgets).map(([c, budget]) => {
      const s = spent(c), left = budget - s;
      return `<div class="budget"><div>${tile(c)}<span>${c}<small>${cash(s)} of ${cash(budget)}</small></span><span class="${left < 0 ? 'bad' : ''}">${left < 0 ? `${cash(-left)} over` : `${cash(left)} left`}</span></div><div class="bar${left < 0 ? ' over' : ''}"><i style="width:${Math.min(100, (s / budget) * 100)}%"></i></div><button class="plain" data-act="unbudget" data-name="${c}" aria-label="Remove the ${c} budget">Remove</button></div>`;
    }).join('') || '<p>Set a limit for a category and the app shows what is left.</p>')}
      ${ui.message}<h2>Set a budget</h2><form data-form="budget"><div class="pair"><div><label for="bcat">Category</label><select id="bcat">${options(CATEGORIES.map((c) => [c, c]), 'Food')}</select></div><div>${field('bamount', 'Each month', '', 'inputmode="decimal" maxlength="12"')}</div></div><button class="main">Save budget</button></form>
      <h2>Bills that repeat</h2>${card(state.bills.map((b) => `<div class="row">${tile(b.category)}<span>${esc(b.name)}<small>${cash(b.cents)}, next on ${shortDate(nextBill(b))}</small></span><button class="small" data-act="unbill" data-id="${b.id}">Remove</button></div>`).join('') || '<p>Add rent, phone or a subscription.</p>')}
      <form data-form="bill">${field('billname', 'Name', '', 'maxlength="40"')}<div class="pair"><div>${field('billamount', 'Amount', '', 'inputmode="decimal" maxlength="12"')}</div><div>${field('billday', 'Day of the month', '', 'inputmode="numeric" maxlength="2"')}</div></div>
      <label for="billcat">Category</label><select id="billcat">${options(CATEGORIES.map((c) => [c, c]), 'Utilities')}</select><button class="main">Add bill</button></form>`;
  },
  insights() {
    const all = spending();
    if (!all.length) return `${top('Insights', 'Nothing to show yet')}<p>Add a few expenses and the charts appear here.</p>`;
    const first = all.at(-1).date.slice(0, 7), backs = [8, 7, 6, 5, 4, 3, 2, 1].filter((b) => monthKey(b) >= first), past = backs.map((b) => total(inMonth(b))), f = forecast(past);
    const months = [...backs, 0].map((b) => ({ back: b, name: monthName(b, 'long'), short: monthName(b), cents: total(inMonth(b)) }));
    if (f) months.push({ back: 0, name: monthName(0, 'long'), short: 'forecast', cents: Math.round(f.amount), forecast: true });
    const chosen = inMonth(ui.back), parts = CATEGORIES.map((c) => ({ name: c, cents: total(chosen.filter((e) => e.category === c)) })).filter((c) => c.cents).sort((a, b) => b.cents - a.cents), sum = total(chosen);
    const running = (back, days) => { const list = inMonth(back); return Array.from({ length: days }, (_, i) => total(list.filter((e) => Number(e.date.slice(8)) <= i + 1))); };
    const pace = running(0, now.getDate()), old = running(1, new Date(now.getFullYear(), now.getMonth(), 0).getDate()), gap = pace.at(-1) - (old[Math.min(pace.length, old.length) - 1] || 0);
    return `${top(`Spent in ${monthName(ui.back, 'long')}`, cash(sum), ui.back ? '' : f && sum > f.amount ? `Already more than the ${cash(Math.round(f.amount))} forecast for the whole month` : f ? `Forecast for the whole month: ${cash(Math.round(f.amount))}, usually off by ${cash(Math.round(Math.min(f.trendError, f.lastError)))}` : `The forecast starts after 6 finished months. You have ${past.length}.`)}
      ${old.at(-1) ? `<div class="card"><h3>${gap > 0 ? `${cash(gap)} more` : `${cash(-gap)} less`} than by this day last month</h3>${paceChart(pace, old, state.currency, [monthName(0, 'long'), monthName(1, 'long')])}</div>` : ''}
      <div class="card"><h3>Month by month</h3>${monthChart(months, ui.back, state.currency)}</div>
      ${parts.length ? `<div class="card"><h3>${parts[0].name} was the biggest part of ${monthName(ui.back, 'long')}: ${Math.round((parts[0].cents / sum) * 100)}%</h3>${bars(parts, state.currency, 'behind')}</div>` : '<p>Nothing in this month.</p>'}
      <details><summary>See the numbers in a table</summary><table><thead><tr><th>Month</th><th>Spent</th></tr></thead><tbody>${months.map((m) => `<tr><td>${m.name}${m.forecast ? ', forecast' : ''}</td><td>${cash(m.cents)}</td></tr>`).join('')}</tbody></table></details>`;
  },
  settings() {
    return `${top('Saved only on this device', 'Settings', '', ['home', 'Home'])}${ui.message}
      ${INSTALLED || demo ? '' : `<h2>Put it on your phone</h2><p>It opens from its own icon, in full screen, and works without internet.</p>${installer ? '<button class="main" data-act="install">Install the app</button>' : IPHONE ? '<ol><li>Open this page in Safari and tap Share.</li><li>Tap Add to Home Screen, then Add.</li></ol><p class="hint">On an iPhone the installed app starts empty. If you already added expenses here, save a backup below and open it in the installed app.</p>' : '<p class="hint">Open the menu of your browser and choose Install app or Add to Home screen.</p>'}`}
      <label for="currency">Your currency</label><select id="currency">${options(CURRENCIES.map((c) => [c, c]), state.currency)}</select><p class="hint">This changes the sign only. It does not convert amounts.</p>
      <h2>How friends pay you</h2><form data-form="mypay">${Object.entries(APPS).map(([k, a]) => field(`my-${k}`, a.label, state.pay[k] || '', 'maxlength="60" autocapitalize="none"')).join('')}<button class="main">Save payment names</button></form>
      <h2>Bring in a bank file</h2><p>A CSV file from your bank, or from the desktop app. The app suggests a category for each line and never adds a line twice.</p>
      <div class="scan"><label class="small file" for="bank">Choose a file</label><input type="file" id="bank" accept=".csv,text/csv">${state.sample ? '<button class="plain" type="button" data-act="sample-bank">Use a sample file</button>' : ''}</div>
      <h2>Keep a copy</h2><p>A browser can clear its data. Save a backup sometimes, and use it to move to another phone.</p>
      <div class="actions"><button class="small" data-act="backup">Save a backup</button><label class="small file" for="restore">Open a backup</label><input type="file" id="restore" accept=".json,application/json"><button class="small" data-act="csv">Export for Excel</button></div>
      ${state.sample ? '' : '<h2>Start again</h2><button class="small" data-act="wipe">Delete everything</button>'}
      <p class="hint"><a href="https://github.com/Aayush1259/Smart_Expense_Tracker_2" target="_blank" rel="noopener">See the code</a></p>`;
  },
};

function found() {
  const words = ui.query.toLowerCase().trim(), list = spending().filter((e) => (!words || `${e.text} ${e.category} ${e.group?.name || ''}`.toLowerCase().includes(words)) && (!ui.category || e.category === ui.category) && e.date.startsWith(ui.when));
  return `<h2>${list.length} found, ${cash(total(list))}</h2>${list.length ? card(list.slice(0, 200).map(row).join('')) : ''}`;
}

// ---- Drawing and saving ----
const TABS = [['home', 'Home'], ['groups', 'Groups'], ['add', 'Add'], ['budget', 'Budget'], ['insights', 'Insights']];
const TOUR = demo ? '' : ' <a href="simulator.html">Watch a tour</a>';
const PARENT = { group: 'groups', why: 'groups', pay: 'groups', invite: 'groups', find: 'home', settings: 'home' };

function draw(keepScroll) {
  const screen = $('#screen'), scroll = screen.scrollTop, focused = document.activeElement?.id;
  $('#banner').innerHTML = state.sample && !demo ? `<span>Sample data. Try anything.${TOUR}</span><button class="small" data-act="own">Start my own</button>` : '';
  screen.innerHTML = SCREENS[ui.screen]();
  screen.scrollTop = keepScroll ? scroll : 0;
  if (keepScroll && focused) document.getElementById(focused)?.focus({ preventScroll: true });
  const current = PARENT[ui.screen] || ui.screen;
  $('#tabs').innerHTML = TABS.map(([id, text]) => `<button type="button" data-act="go" data-to="${id}"${id === current ? ' aria-current="page"' : ''}>${icon(id)}<span>${text}</span></button>`).join('');
  if (ui.screen === 'add') update();
}
function go(screen) {
  Object.assign(ui, { screen, message: '' });
  if (screen === 'insights') ui.back = 0;
  draw();
}
const say = (html, bad) => { ui.message = `<div class="message${bad ? ' bad' : ''}" role="status">${html}</div>`; draw(true); $('#screen .message:last-of-type')?.scrollIntoView({ block: 'nearest' }); };
let toastTimer;
function toast(text, undo) {
  $('#toast').innerHTML = `<span>${esc(text)}</span>${undo ? '<button class="small" data-act="undo">Undo</button>' : ''}`;
  $('#toast').hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $('#toast').hidden = true; }, 8000);
}
function store() {
  if (demo || state.sample) return;
  try { save(state); } catch { toast('This browser could not save. Its storage may be full or turned off.'); }
}
/** Every change goes through here, so every change can be undone and is saved. */
function change(what, text) {
  before = JSON.stringify(state);
  what();
  try { checkState(state); } catch { // what can't be opened again must not be saved
    state = JSON.parse(before);
    before = null;
    throw new Error('That is more than this app can save, so nothing was changed.');
  }
  store();
  if (text) toast(text, true);
}

/** Updates the small live texts while typing, without drawing the whole screen again. */
function update() {
  const f = ui.form, set = (selector, text) => { const el = $(selector); if (el) el.textContent = text; };
  const best = guess(f.what);
  set('#guess', f.category || !best ? '' : best.chance >= model.minConfidence ? `Suggested: ${best.name}, ${Math.round(best.chance * 100)}% sure` : 'Not sure about this one. Please choose.');
  const g = formGroup();
  if ($('#sum')) {
    let text = '';
    if (/[^\d.\s]/.test(f.amount)) try { text = `= ${money(calculate(f.amount), g?.currency || state.currency)}`; } catch { text = 'Finish the calculation'; }
    $('#sum').textContent = text;
  }
  if (!g) return;
  try {
    const { shares, left, cents } = splitNow();
    for (const el of document.querySelectorAll('[data-cents]')) el.textContent = shares ? money(shares[el.dataset.cents] || 0, g.currency) : '';
    const amount = f.how === 'percent' ? `${Math.abs(left) / 100}%` : money(Math.abs(left), g.currency);
    set('#left', left > 0 ? `${amount} left to give out` : left < 0 ? `${amount} too much` : `Adds up to ${money(cents, g.currency)}`);
    $('#left').classList.toggle('bad', left !== 0);
  } catch (error) {
    document.querySelectorAll('[data-cents]').forEach((el) => { el.textContent = ''; });
    set('#left', f.amount.trim() ? error.message : '');
  }
}
function keepForm() {
  if (ui.screen !== 'add' || !$('#what')) return;
  for (const id of ['what', 'amount', 'date', 'category', 'paid']) if ($(`#${id}`)) ui.form[id] = $(`#${id}`).value;
  document.querySelectorAll('[data-person]').forEach((i) => { ui.form.values[i.dataset.person] = i.type === 'checkbox' ? (i.checked ? '1' : '0') : i.value; });
  if (!ui.form.id) { state.draft = { ...ui.form, scan: undefined }; store(); }
}
const clearForm = () => { ui.form = null; state.draft = null; };

function saveExpense(sure) {
  const f = ui.form, g = formGroup(), text = f.what.trim(), cents = readAmount(f.amount);
  if (!text) throw new Error('Enter what it was for.');
  if (!/^\d{4}-\d\d-\d\d$/.test(f.date)) throw new Error('Choose a date.');
  const best = guess(text), category = f.category || (best && best.chance >= model.minConfidence ? best.name : null);
  if (!category) return say('Please choose a category for this one.', true);
  let shared = null;
  if (g) {
    const now = splitNow();
    if (!now.shares) throw new Error($('#left').textContent);
    shared = { paidBy: f.paid || g.me, how: f.how, values: now.values, shares: now.shares, edited: Date.now() };
  }
  const mine = g ? shared.shares[g.me] : cents, past = spending().filter((e) => e.category === category && e.id !== f.id).map((e) => e.cents);
  if (!sure && mine && (!g || g.currency === state.currency) && isUnusuallyHigh(mine, past)) {
    return say(`${cash(mine)} is much higher than your usual ${category} expense, about ${cash(Math.round(usualAmount(past)))}. Is it right?<br><button class="small" type="button" data-act="fix">Fix the amount</button><button class="small" type="button" data-act="keep">It is right</button>`, true);
  }
  const expense = { id: f.id || newId(), date: f.date, text, category, cents };
  change(() => {
    if (f.id) remove(f.id, f.from, f.where);
    if (g) {
      g.expenses = [...g.expenses.filter((e) => e.id !== expense.id), { ...expense, ...shared }];
      if (f.how !== 'exact') g.last = { how: f.how, values: shared.values };
    } else state.expenses.push(expense);
    clearForm();
  }, `${f.id ? 'Changed' : 'Saved'} ${text}, ${money(cents, g?.currency || state.currency)}`);
  if (g) ui.group = g.id;
  go(g ? 'group' : 'home');
}
/** A shared expense leaves a mark behind, so joining two copies of a group does not bring it back. */
function remove(id, from, to) {
  if (!from) state.expenses = state.expenses.filter((e) => e.id !== id);
  else if (from !== to) {
    const g = state.groups.find((x) => x.id === from);
    g.expenses = g.expenses.map((e) => (e.id === id ? { id, edited: Date.now(), deleted: true } : e));
  }
}

const FORMS = {
  add: () => saveExpense(false),
  group() {
    const name = $('#gname').value.trim(), names = $('#gpeople').value.split(',').map((n) => n.trim().slice(0, 40)).filter(Boolean);
    if (!name) throw new Error('Give the group a name.');
    if (!names.length) throw new Error('Add at least one other person.');
    if (names.length > 40) throw new Error('A group can have up to 40 people.');
    const people = ['Me', ...names].map((n) => ({ id: newId(), name: n, pay: {}, edited: Date.now() }));
    const g = { id: newId(), name, edited: Date.now(), currency: $('#gcurrency').value, me: people[0].id, people, expenses: [], payments: [] };
    change(() => state.groups.push(g), `Made ${name}`);
    ui.group = g.id;
    go('group');
  },
  person() {
    const name = $('#pname').value.trim();
    if (!name) throw new Error('Enter a name.');
    if (group().people.length >= 50) throw new Error('A group can have up to 50 people.');
    change(() => group().people.push({ id: newId(), name, pay: {}, edited: Date.now() }), `Added ${name}`);
    draw(true);
  },
  budget() {
    const cents = readAmount($('#bamount').value), c = $('#bcat').value;
    change(() => { state.budgets[c] = cents; }, `${c} budget is ${cash(cents)}`);
    draw(true);
  },
  bill() {
    const name = $('#billname').value.trim(), cents = readAmount($('#billamount').value), day = Number($('#billday').value), category = $('#billcat').value;
    if (!name) throw new Error('Enter a name for the bill.');
    if (!Number.isInteger(day) || day < 1 || day > 31) throw new Error('Enter a day from 1 to 31.');
    change(() => state.bills.push({ id: newId(), name, cents, category, day, paidMonth: day < now.getDate() ? month : '' }), `Added ${name}`);
    draw(true);
  },
  pay() {
    const p = ui.pay, cents = readAmount($('#part').value);
    if (cents > p.owed) throw new Error(`The amount is more than the ${money(p.owed, group().currency)} owed.`);
    markPaid(p.from, p.to, cents);
    go('group');
  },
  mypay() {
    const names = {};
    for (const kind of Object.keys(APPS)) {
      const name = cleanName(kind, $(`#my-${kind}`).value);
      if (name && !validPay(kind, name)) throw new Error(`Check your ${APPS[kind].label}.`);
      if (name) names[kind] = name;
    }
    change(() => {
      state.pay = names;
      for (const g of state.groups) Object.assign(g.people.find((p) => p.id === g.me), { pay: names, edited: Date.now() });
    }, 'Saved your payment names');
    draw(true);
  },
  /** An installed app on an iPhone keeps its own data, but a link opens in Safari. So a link can be pasted too. */
  paste() {
    const code = $('#link').value.match(/#g=([\w-]+)/)?.[1];
    if (!code) throw new Error('Paste the whole invite link.');
    unpack(code).then((theirs) => { ui.incoming = theirs; go('incoming'); }, (error) => say(esc(error.message), true));
  },
  join() {
    const theirs = ui.incoming, who = document.querySelector('[name=who]:checked')?.value, name = $('#myname').value.trim();
    if (!who) throw new Error('Choose which person you are.');
    if (who === 'new' && !name) throw new Error('Enter your name.');
    if (state.sample) state = emptyState(theirs.currency);
    change(() => {
      if (who === 'new') theirs.people.push({ id: (theirs.me = newId()), name, pay: {}, edited: Date.now() });
      else theirs.me = who;
      state.groups = [...state.groups.filter((g) => g.id !== theirs.id), theirs];
    });
    ui.group = theirs.id;
    go('group');
    toast(`You joined ${theirs.name}`);
  },
};

const markPaid = (from, to, cents) => change(() => group().payments.push({ id: newId(), edited: Date.now(), date: today, from, to, cents }), `Marked ${money(cents, group().currency)} as paid`);
async function makeLink() {
  ui.link = '';
  const code = await pack(group(), ui.withPay);
  ui.link = `${location.origin}${location.pathname}#g=${code}`;
  if (ui.screen === 'invite') draw(true);
}
async function openInvite() {
  const code = location.hash.match(/^#g=([\w-]+)$/)?.[1];
  if (!code) return;
  history.replaceState(null, '', location.pathname + location.search);
  try { ui.incoming = await unpack(code); go('incoming'); } catch (error) { toast(error.message); }
}
/** The phone's own share sheet, or the clipboard where there is none. */
async function share(text, url) {
  try {
    if (navigator.share && matchMedia('(pointer:coarse)').matches) await navigator.share({ text, ...(url && { url }) });
    else { await navigator.clipboard.writeText(url ? `${text} ${url}` : text); toast('Copied. Paste it into a message.'); }
  } catch (error) { if (error.name !== 'AbortError') toast('Could not share from this browser.'); }
}
async function scan(file) {
  if (!file) return;
  keepForm();
  const mine = ui.form, tell = (html, sure) => { mine.scan = { html, sure }; if (ui.form === mine && ui.screen === 'add') draw(true); };
  tell('Opening the reader. The first time takes a little longer…');
  try {
    const text = await textFromFile(file, (n) => { const el = $('.scan-bar i'); if (el) el.style.width = `${n * 100}%`; else { keepForm(); tell('Reading the receipt on this device…<span class="bar scan-bar"><i></i></span>'); } });
    if (ui.form !== mine) return;
    const got = readReceipt(text, { dayFirst: state.currency !== 'USD', today });
    if (!got.cents && !got.store) throw new Error('No text could be read. Try a flatter photo in better light, or type it yourself.');
    keepForm();
    // Fill in the empty boxes, but never replace what the person typed.
    const found = { what: got.store, amount: got.cents ? plain(got.cents) : '', date: got.date }, old = mine.found || { what: '', amount: '', date: today };
    for (const key of Object.keys(found)) if (found[key] && mine[key] === old[key]) mine[key] = found[key];
    mine.found = { ...old, ...found };
    const check = [!got.cents && 'No amount was found, so type it.', got.cents && !got.sure && 'No line called “total” was found, so this is the biggest amount on it.', !got.date && 'No date was found, so it says today.'].filter(Boolean);
    tell(`<b>Check these before saving.</b> The scan can make mistakes. ${check.join(' ')}<details><summary>See the text it read</summary><pre>${esc(text.trim().slice(0, 3000))}</pre></details>`, got.sure);
  } catch (error) { keepForm(); tell(esc(error.message), false); }
}
function addBankFile(content) {
  const { added, repeated, skipped, order } = readBankFile(content, state.expenses, state.currency !== 'USD');
  let unsure = 0;
  if (added.length) change(() => {
    for (const line of added) {
      const best = guess(line.text), known = line.category || (best && best.chance >= model.minConfidence && best.name);
      unsure += known ? 0 : 1;
      state.expenses.push({ id: newId(), ...line, category: known || 'Other' });
    }
  }, `Added ${added.length} expenses`);
  say(`Added ${added.length}. Already saved: ${repeated}. Skipped, such as money coming in: ${skipped}.${unsure ? ` ${unsure} went to Other, because the app was not sure.` : ''}${order ? ` Dates were read as ${order}.` : ''}`);
}
const SAMPLE_BANK = ['SAFEWAY #1197,-64.12', 'CHEVRON 0385291,-41.20', 'TST* GOLDEN DRAGON,-38.75', 'PGANDE WEB ONLINE,-88.30', 'WALGREENS #4021,-15.49', 'PAYROLL DEPOSIT,900.00', 'ZQ HOLDINGS 88213,-12.00'];

const ACTIONS = {
  async install() {
    installer.prompt();
    const { outcome } = await installer.userChoice;
    installer = null; // a browser allows the question only once
    if (outcome !== 'accepted') draw(true);
  },
  go: (b) => {
    if (b.dataset.to === 'add') ui.form = state.draft && !ui.form?.id ? { ...newForm(), ...state.draft } : ui.form?.id ? null : ui.form;
    go(b.dataset.to);
  },
  own() { state = emptyState(state.currency); clearForm(); store(); go('home'); toast('This is yours now. It is saved on this device.'); },
  open: (b) => { ui.group = b.dataset.id; go('group'); },
  share: () => { ui.form = newForm(ui.group); go('add'); },
  how: (b) => { changeHow(b.dataset.how); ui.message = ''; draw(true); },
  unpay: (b) => { change(() => { group().payments = group().payments.map((p) => (p.id === b.dataset.id ? { id: p.id, edited: Date.now(), deleted: true } : p)); }, 'Removed the payment'); draw(true); },
  leave: (b) => { change(() => Object.assign(group().people.find((p) => p.id === b.dataset.id), { deleted: true, edited: Date.now() }), 'Removed the person'); draw(true); },
  drop: () => { change(() => { state.groups = state.groups.filter((g) => g.id !== ui.group); if (state.draft?.where === ui.group) clearForm(); }, 'Deleted the group'); go('groups'); },
  undo() {
    if (!before) return;
    state = JSON.parse(before);
    before = null;
    store();
    $('#toast').hidden = true;
    go(PARENT[ui.screen] && ui.screen !== 'group' ? PARENT[ui.screen] : ui.screen === 'group' && !group() ? 'groups' : ui.screen);
  },
  bill(b) {
    const bill = state.bills.find((x) => x.id === b.dataset.id);
    change(() => { bill.paidMonth = month; state.expenses.push({ id: newId(), date: today, text: bill.name, category: bill.category, cents: bill.cents }); }, `Added ${bill.name} to this month`);
    draw(true);
  },
  unbill: (b) => { change(() => { state.bills = state.bills.filter((x) => x.id !== b.dataset.id); }, 'Removed the bill'); draw(true); },
  unbudget: (b) => { change(() => { delete state.budgets[b.dataset.name]; }, 'Removed the budget'); draw(true); },
  fix() { ui.message = ''; draw(true); $('#amount').focus(); $('#amount').select(); },
  keep: () => saveExpense(true),
  month: (b) => { ui.back = Number(b.dataset.back); draw(true); },
  behind: (b) => { Object.assign(ui, { category: b.dataset.name, when: monthKey(ui.back), query: '' }); go('find'); },
  find: () => { Object.assign(ui, { category: '', when: '', query: '' }); go('find'); },
  edit(b) {
    const where = b.dataset.group, g = state.groups.find((x) => x.id === where), e = (g ? g.expenses : state.expenses).find((x) => x.id === b.dataset.id);
    ui.form = { ...newForm(where), id: e.id, from: where, what: e.text, amount: plain(e.cents), date: e.date, category: e.category, ...(g && { paid: e.paidBy, how: e.how, values: typedValues(e.how, e.values) }) };
    go('add');
  },
  delete() {
    const f = ui.form;
    change(() => { remove(f.id, f.from, null); clearForm(); }, `Deleted ${f.what}`);
    ui.group = f.from;
    go(f.from ? 'group' : 'home');
  },
  clear: () => { clearForm(); store(); go('add'); },
  calc: () => { ui.form.pad = !ui.form.pad; draw(true); },
  key(b) {
    const box = $('#amount'), key = b.dataset.key;
    if (key === '⌫') box.value = box.value.slice(0, -1);
    else if (box.value.length < 60) box.value += key;
    keepForm();
    update();
  },
  use() {
    try { ui.form.amount = plain(readAmount(ui.form.amount)); ui.form.pad = false; ui.message = ''; draw(true); } catch (error) { $('#sum').textContent = error.message; }
  },
  why: (b) => { ui.who = b.dataset.id || b.dataset.name; go('why'); },
  pay: (b) => { const { from, to, cents } = b.dataset; ui.pay = { from, to, owed: Number(cents), amount: plain(Number(cents)) }; go('pay'); },
  kind: (b) => { ui.pay.kind = b.dataset.kind; ui.message = ''; draw(true); },
  'save-pay'() {
    const p = ui.pay, name = cleanName(p.kind, $('#handle').value);
    if (!validPay(p.kind, name)) return say(`Check the ${APPS[p.kind].label}.`, true);
    ui.message = '';
    change(() => { const person = group().people.find((x) => x.id === p.to); person.pay = { ...person.pay, [p.kind]: name }; person.edited = Date.now(); if (p.to === group().me) state.pay[p.kind] = name; });
    draw(true);
  },
  'forget-pay'() {
    const p = ui.pay;
    change(() => { const person = group().people.find((x) => x.id === p.to); person.pay = { ...person.pay }; delete person.pay[p.kind]; person.edited = Date.now(); if (p.to === group().me) delete state.pay[p.kind]; });
    draw(true);
  },
  remind() {
    const g = group(), p = ui.pay, to = g.people.find((x) => x.id === p.to), handle = p.to === g.me ? { ...to.pay, ...state.pay }[p.kind] : to.pay[p.kind], cents = readAmount(p.amount);
    share(`Hi ${nameOf(g, p.from)}, a reminder about ${g.name}: ${money(cents, g.currency)} to ${p.to === g.me ? 'me' : to.name}.`, handle && !state.sample ? APPS[p.kind].link(handle, cents, g.currency, g.name, to.name) : '');
  },
  invite: () => { ui.withPay = true; ui.link = ''; go('invite'); makeLink(); },
  send: () => ui.link && share(`Join "${group().name}" to see who owes what:`, ui.link),
  merge() {
    const theirs = ui.incoming;
    change(() => { state.groups = state.groups.map((g) => (g.id === theirs.id ? merge(g, theirs) : g)); }, 'Joined both copies');
    ui.group = theirs.id;
    go('group');
  },
  'sample-receipt': async () => scan(await sampleReceipt(today)),
  'sample-bank': () => addBankFile(`Date,Description,Amount\n${SAMPLE_BANK.map((l) => `${today},${l}`).join('\n')}`),
  backup: () => download(`expenses-backup-${today}.json`, JSON.stringify({ ...state, sample: undefined }), 'application/json'),
  csv: () => download(`expenses-${today}.csv`, `\uFEFF${toCsv([['Date', 'Amount', 'Category', 'Description', 'Group'], ...spending().map((e) => [e.date, plain(e.cents), e.category, e.text, e.group?.name || ''])])}`, 'text/csv'),
  wipe() {
    if (!confirm('Delete every expense, group and budget on this device? This cannot be undone.')) return;
    forget();
    clearForm();
    before = null;
    state = sampleState();
    go('home');
  },
};

// ---- Events ----
document.addEventListener('click', (event) => {
  const button = event.target.closest('[data-act]');
  if (!button || !state) return;
  keepForm();
  try { ACTIONS[button.dataset.act](button); } catch (error) { say(esc(error.message), true); }
});
document.addEventListener('submit', (event) => {
  event.preventDefault();
  keepForm();
  ui.message = '';
  try { FORMS[event.target.dataset.form](); } catch (error) { say(esc(error.message), true); }
});
document.addEventListener('input', (event) => {
  if (ui.screen === 'add' && event.target.type !== 'file') { keepForm(); update(); }
  if (event.target.id === 'query') { ui.query = event.target.value; $('#found').innerHTML = found(); }
  if (event.target.id === 'part') { ui.pay.amount = event.target.value; const at = event.target.selectionStart; draw(true); $('#part').setSelectionRange(at, at); }
});
document.addEventListener('change', async (event) => {
  const { id, value, files, checked } = event.target;
  if (id === 'where') {
    const kept = ui.form;
    ui.form = { ...newForm(value), ...Object.fromEntries(['id', 'from', 'what', 'amount', 'date', 'category', 'pad', 'scan'].map((k) => [k, kept[k]])) };
    draw(true);
  }
  if (id === 'currency') { change(() => { state.currency = value; }); draw(true); }
  if (id === 'fcategory' || id === 'fwhen') { ui[id === 'fwhen' ? 'when' : 'category'] = value; draw(true); }
  if (id === 'who') { ui.who = value; draw(true); }
  if (id === 'withpay') { ui.withPay = checked; makeLink(); draw(true); }
  if (id === 'photo') scan(files[0]);
  try {
    if (id === 'bank' && files[0]) addBankFile(await files[0].text());
    if (id === 'restore' && files[0]) {
      const next = checkState(JSON.parse(await files[0].text()));
      if (!state.sample && !confirm('Replace everything on this device with the backup?')) return;
      change(() => { state = next; }, 'Opened the backup');
      go('home');
    }
  } catch (error) { say(error instanceof SyntaxError ? 'This file is not a backup.' : esc(error.message), true); }
});
document.addEventListener('pointermove', readPace);
document.addEventListener('pointerdown', readPace);
addEventListener('hashchange', openInvite);
addEventListener('ask-link', () => demo && dispatchEvent(new CustomEvent('invite-link', { detail: ui.link })));
// The app can stay open for days, so it starts again when the date has changed.
document.addEventListener('visibilitychange', () => { if (!document.hidden && !demo && iso(new Date()) !== today) location.reload(); });
// Another tab changed the data, so show the same here.
addEventListener('storage', (event) => { if (event.key === 'expense-tracker' && !demo) { state = load() || sampleState(); before = null; go('home'); } });

addEventListener('beforeinstallprompt', (event) => { event.preventDefault(); installer = event; if (ui.screen === 'settings') draw(true); });
addEventListener('appinstalled', () => { installer = null; toast('Installed. Open it from its icon.'); });
if (INSTALLED) navigator.storage?.persist?.(); // asks the browser not to clear the data when space is low
try { state = (!demo && load()) || sampleState(); } catch (error) {
  state = sampleState();
  toast(`${error.message} A copy was kept in this browser, and this is sample data.`);
}
draw();
if (new URLSearchParams(location.search).has('add')) { // from a long press on the icon
  history.replaceState(null, '', location.pathname + location.hash);
  ACTIONS.go({ dataset: { to: 'add' } });
}
await openInvite();
try {
  const answer = await fetch('model.json');
  if (!answer.ok) throw new Error();
  model = await answer.json();
  if (ui.screen === 'add') update();
} catch { toast('The category suggestions did not load. You can still choose one.'); }
if ('serviceWorker' in navigator && !demo) navigator.serviceWorker.register('offline.js');
