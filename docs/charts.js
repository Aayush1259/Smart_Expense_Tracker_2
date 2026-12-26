// The charts, drawn as SVG and HTML with no library.
import { money } from './logic.js';

/** One column for each month. Tap a column to see that month. */
export function monthChart(months, chosen, currency) {
  const top = Math.max(...months.map((m) => m.cents), 1);
  return `<div class="chart">${months.map((m) => `<button type="button" data-act="month" data-back="${m.back}" class="${m.forecast ? 'next' : ''}" aria-pressed="${m.back === chosen && !m.forecast}"${m.forecast ? ' disabled' : ''} aria-label="${m.name}${m.forecast ? ' forecast' : ''}: ${money(m.cents, currency)}"><i style="height:${(m.cents / top) * 82}%"></i><span>${m.short}</span></button>`).join('')}</div>`;
}

/** Running total by day: this month against last month. Move over it to read a day. */
export function paceChart(now, before, currency, names) {
  const W = 330, H = 170, left = 44, bottom = 24, right = 8, top = 10;
  const days = Math.max(before.length, now.length, 28), most = Math.max(...now, ...before, 1);
  const step = [1, 2, 2.5, 5, 10].map((n) => n * 10 ** Math.floor(Math.log10(most / 2))).find((n) => n * 2 >= most) || most / 2;
  const x = (day) => left + ((day - 1) / (days - 1)) * (W - left - right), y = (cents) => H - bottom - (cents / (step * 2)) * (H - top - bottom);
  const line = (values) => values.map((v, i) => `${i ? 'L' : 'M'}${x(i + 1).toFixed(1)} ${y(v).toFixed(1)}`).join('');
  const short = (cents) => (cents >= 100000 ? `${+(cents / 100000).toFixed(1)}k` : Math.round(cents / 100));
  return `<div class="pace" data-now="${now}" data-before="${before}" data-names="${names}" data-currency="${currency}">
    <p class="key"><span><i></i>${names[0]}</span><span><i class="old"></i>${names[1]}</span></p>
    <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Spending so far, day by day. ${names[0]}: ${money(now.at(-1), currency)} by day ${now.length}. ${names[1]}: ${money(before[Math.min(now.length, before.length) - 1] || 0, currency)} by the same day.">
      ${[0, 1, 2].map((n) => `<line class="grid" x1="${left}" x2="${W - right}" y1="${y(n * step)}" y2="${y(n * step)}"/><text x="${left - 6}" y="${y(n * step) + 4}" text-anchor="end">${short(n * step)}</text>`).join('')}
      ${[1, 10, 20, days].map((d) => `<text x="${x(d)}" y="${H - 6}" text-anchor="${d === 1 ? 'start' : d === days ? 'end' : 'middle'}">${d}</text>`).join('')}
      <path class="old" d="${line(before)}"/><path class="now" d="${line(now)}"/><circle cx="${x(now.length)}" cy="${y(now.at(-1))}" r="4.5"/>
      <line class="hair" y1="${top}" y2="${H - bottom}" x1="-9" x2="-9"/>
    </svg><p class="read" aria-live="off">Day ${now.length}: ${money(now.at(-1), currency)}, against ${money(before[Math.min(now.length, before.length) - 1] || 0, currency)}</p></div>`;
}

export function readPace(event) {
  const box = event.target.closest?.('.pace');
  if (!box) return;
  const area = box.querySelector('svg').getBoundingClientRect(), now = box.dataset.now.split(',').map(Number), before = box.dataset.before.split(',').map(Number);
  const days = Math.max(before.length, now.length, 28), at = ((event.clientX - area.left) / area.width) * 330;
  const day = Math.max(1, Math.min(days, Math.round(1 + ((at - 44) / 278) * (days - 1)))), x = 44 + ((day - 1) / (days - 1)) * 278;
  const names = box.dataset.names.split(','), show = (v) => (v === undefined ? 'not yet' : money(v, box.dataset.currency)), hair = box.querySelector('.hair');
  hair.setAttribute('x1', x);
  hair.setAttribute('x2', x);
  box.querySelector('.read').textContent = `Day ${day}: ${names[0]} ${show(now[day - 1])}, ${names[1]} ${show(before[day - 1] ?? before.at(-1))}`;
}

/** Bars, longest first. Tap one to see what is behind it. */
export const bars = (rows, currency, act) => rows.map(({ name, cents, small, id }) => `<button type="button" class="barrow" data-act="${act}" data-name="${id ?? name}"><span><span>${name}${small ? `<small>${small}</small>` : ''}</span><span>${money(cents, currency)}</span></span><span class="bar"><i style="width:${(cents / Math.max(rows[0].cents, 1)) * 100}%"></i></span></button>`).join('');
