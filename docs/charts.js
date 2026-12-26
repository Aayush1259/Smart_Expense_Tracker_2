// The charts, drawn as SVG and HTML with no library.
import { money } from './logic.js';

/** One column for each month. Tap a column to see that month. */
export function monthChart(months, chosen, currency) {
  const top = Math.max(...months.map((m) => m.cents), 1);
  return `<div class="chart">${months.map((m) => `<button type="button" data-act="month" data-back="${m.back}" class="${m.forecast ? 'next' : ''}" aria-pressed="${m.back === chosen && !m.forecast}"${m.forecast ? ' disabled' : ''} aria-label="${m.name}${m.forecast ? ' forecast' : ''}: ${money(m.cents, currency)}"><i style="height:${(m.cents / top) * 82}%"></i><span>${m.short}</span></button>`).join('')}</div>`;
}

/** Bars, longest first. Tap one to see what is behind it. */
export const bars = (rows, currency, act) => rows.map(({ name, cents, small, id }) => `<button type="button" class="barrow" data-act="${act}" data-name="${id ?? name}"><span><span>${name}${small ? `<small>${small}</small>` : ''}</span><span>${money(cents, currency)}</span></span><span class="bar"><i style="width:${(cents / Math.max(rows[0].cents, 1)) * 100}%"></i></span></button>`).join('');
