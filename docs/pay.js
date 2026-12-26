// Payment links. The app never moves money: it opens Venmo, PayPal or a UPI app with the amount filled in.
import { plain } from './logic.js';

export const APPS = {
  venmo: { name: 'Venmo', label: 'Venmo username', currencies: ['USD'], link: (to, cents, _, note) => `https://venmo.com/${to}?txn=pay&amount=${plain(cents)}&note=${encodeURIComponent(note)}` },
  paypal: { name: 'PayPal', label: 'PayPal.Me name', currencies: ['USD', 'EUR', 'GBP', 'CAD'], link: (to, cents, currency) => `https://paypal.me/${to}/${plain(cents)}${currency}` },
  upi: { name: 'UPI', label: 'UPI ID', currencies: ['INR'], link: (to, cents, _, note, name) => `upi://pay?pa=${to}&pn=${encodeURIComponent(name)}&am=${plain(cents)}&cu=INR&tn=${encodeURIComponent(note)}` },
};
export const appsFor = (currency) => Object.keys(APPS).filter((kind) => APPS[kind].currencies.includes(currency));
/** People type @name or paste a whole link, so keep only the name. */
export const cleanName = (kind, typed) => (kind === 'upi' ? typed.trim() : typed.trim().replace(/^(https?:\/\/)?(www\.)?(venmo\.com|paypal\.me|paypal\.com\/paypalme)\/(u\/)?/i, '').replace(/^@/, '').split(/[/?]/)[0]);
