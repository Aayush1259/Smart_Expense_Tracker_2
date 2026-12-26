// An invite is a link that carries the whole group, so no server is needed.
// The data sits after the # sign, and browsers never send that part of a link to a website.
import { checkGroup } from './store.js';

const LIMIT = 2_000_000;

const read = async (stream) => {
  const parts = [];
  let size = 0;
  for (const reader = stream.getReader(); ;) {
    const { done, value } = await reader.read();
    if (done) break;
    if ((size += value.length) > LIMIT) throw new Error('This invite is too big.');
    parts.push(value);
  }
  return new Uint8Array(await new Blob(parts).arrayBuffer());
};

export async function pack(group, withPay) {
  const { me, last, ...shared } = group;
  if (!withPay) shared.people = shared.people.map((p) => ({ ...p, pay: {} }));
  const bytes = await read(new Blob([JSON.stringify(shared)]).stream().pipeThrough(new CompressionStream('deflate-raw')));
  let text = '';
  for (const byte of bytes) text += String.fromCharCode(byte);
  return btoa(text).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

export async function unpack(code) {
  try {
    const bytes = Uint8Array.from(atob(code.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0));
    const json = await read(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate-raw')));
    return checkGroup(JSON.parse(new TextDecoder().decode(json)));
  } catch {
    throw new Error('This invite link is damaged or not complete. Ask for a new one.');
  }
}

/** The newer edit wins. A tie is broken by the text, so both phones always choose the same one. */
const newer = (a, b) => (a.edited !== b.edited ? a.edited > b.edited : JSON.stringify(a) >= JSON.stringify(b)) ? a : b;
function mergeList(mine, theirs) {
  const all = new Map(mine.map((x) => [x.id, x]));
  for (const x of theirs) all.set(x.id, all.has(x.id) ? newer(all.get(x.id), x) : x);
  return [...all.values()].sort((a, b) => (a.id < b.id ? -1 : 1));
}

/** Joins two copies of a group. The result is the same whichever phone does it. */
export function merge(mine, theirs) {
  // The newer payment name wins too, or a friend who changed theirs would be paid at the old one.
  const pays = (id) => {
    const a = mine.people.find((p) => p.id === id), b = theirs.people.find((p) => p.id === id);
    if (!a || !b) return (a || b).pay;
    return newer(a, b) === a ? { ...b.pay, ...a.pay } : { ...a.pay, ...b.pay };
  };
  return {
    ...mine, name: newer({ edited: mine.edited, name: mine.name }, { edited: theirs.edited, name: theirs.name }).name, edited: Math.max(mine.edited, theirs.edited),
    people: mergeList(mine.people, theirs.people).map((p) => ({ ...p, pay: pays(p.id) })),
    expenses: mergeList(mine.expenses, theirs.expenses), payments: mergeList(mine.payments, theirs.payments),
  };
}

/** What a merge would change, for the person to read before saying yes. */
export function changes(mine, theirs) {
  const count = { added: 0, changed: 0, deleted: 0, joined: 0, pay: [] };
  for (const p of merge(mine, theirs).people) {
    const old = mine.people.find((x) => x.id === p.id);
    if (!old) count.joined++;
    if (Object.entries(p.pay).some(([kind, name]) => old?.pay[kind] !== name)) count.pay.push(p.name);
  }
  for (const key of ['expenses', 'payments']) {
    const before = new Map(mine[key].map((x) => [x.id, x]));
    for (const x of merge(mine, theirs)[key]) {
      const old = before.get(x.id);
      if (JSON.stringify(old) === JSON.stringify(x)) continue;
      if (x.deleted) count.deleted += old && !old.deleted ? 1 : 0;
      else count[old && !old.deleted ? 'changed' : 'added']++;
    }
  }
  return count;
}
