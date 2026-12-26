// Reads a receipt on the device. The photo is never uploaded: only the reading program is downloaded, on first use.
const TESSERACT = { src: 'https://cdn.jsdelivr.net/npm/tesseract.js@7.0.0/dist/tesseract.min.js', integrity: 'sha384-2BQ3U3OdKOb0Uczxqr41I9UvZkzr4V9Hv8uSzMMZAlmhsFClvdZX5wi5fDCzG+tM' };
const PDF = 'https://cdn.jsdelivr.net/npm/pdfjs-dist@6.5.438/build/';

const AMOUNT = /(?<![\d.,])(\d{1,3}(?:[, ]\d{3})+|\d+) ?[.,] ?(\d{2})(?![\d%]|[.,]\d)/g;
const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
const amountsIn = (line) => [...line.matchAll(AMOUNT)].map((m) => Number(m[1].replace(/\D/g, '')) * 100 + Number(m[2])).filter((cents) => cents > 0 && cents < 1e8);

function findTotal(lines) {
  const skip = /sub ?-?t[o0]ta|t[o0]ta[l1] *\(?(item|qty|quantit|sav|disc|tax|gst|excl|includes)|tax t[o0]ta|excl|sav(ed|ing)|chang[e3]|tender/i;
  for (const words of [/(grand|net|nett) ?t[o0]ta[l1]|(amount|balance|total) ?(due|payable)|amount paid/i, /t[o0]ta[l1]/i]) {
    const found = lines.flatMap((line, i) => {
      if (!words.test(line) || skip.test(line)) return [];
      const next = lines[i + 1] || '', here = amountsIn(line);
      return here.length || /[a-z]{3}/i.test(next) ? here : amountsIn(next); // the amount may be on the next line
    });
    // Many receipts end with a second total for the tax, which is smaller than the real one.
    if (found.length) return { cents: Math.max(...found), sure: true };
  }
  const all = lines.filter((l) => !/cash|chang[e3]|tender/i.test(l)).flatMap(amountsIn);
  return { cents: all.length ? Math.max(...all) : 0, sure: false };
}

function findDate(text, dayFirst, today) {
  const make = (y, m, d) => {
    const year = y < 100 ? 2000 + y : y, date = `${year}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
    return m >= 1 && m <= 12 && d >= 1 && d <= new Date(year, m, 0).getDate() && year >= 2000 && date <= today ? date : null;
  };
  for (const [, y, m, d] of text.matchAll(/\b(20\d{2})[-/.](\d{1,2})[-/.](\d{1,2})\b/g)) if (make(+y, +m, +d)) return make(+y, +m, +d);
  for (const [, a, b, y] of text.matchAll(/\b(\d{1,2})[-/.](\d{1,2})[-/.](20\d{2}|\d{2})\b/g)) {
    const date = dayFirst ? make(+y, +b, +a) || make(+y, +a, +b) : make(+y, +a, +b) || make(+y, +b, +a);
    if (date) return date;
  }
  const names = MONTHS.join('|'), month = (word) => MONTHS.indexOf(word.toLowerCase()) + 1;
  for (const [, d, m, y] of text.matchAll(new RegExp(`\\b(\\d{1,2})[ -]?(${names})[a-z]*[ ,.-]*(20\\d{2}|\\d{2})\\b`, 'gi'))) if (make(+y, month(m), +d)) return make(+y, month(m), +d);
  for (const [, m, d, y] of text.matchAll(new RegExp(`\\b(${names})[a-z]*\\.? ?(\\d{1,2})(?:st|nd|rd|th)?[ ,]+(20\\d{2})\\b`, 'gi'))) if (make(+y, month(m), +d)) return make(+y, month(m), +d);
  return null;
}

/** Finds the shop, date and total in the text of a receipt. */
export function readReceipt(text, { dayFirst = false, today = '9999-12-31' } = {}) {
  const lines = text.split('\n').map((l) => l.replace(/\s+/g, ' ').trim()).filter(Boolean);
  const store = lines.slice(0, 8).find((l) => /[a-z]{3}/i.test(l) && !/receipt|invoice|welcome|order|date|www|tel\b|phone|@/i.test(l)) || '';
  return { store: store.replace(/^[^a-z0-9]+|[^a-z0-9.)!]+$/gi, '').slice(0, 60), date: findDate(text, dayFirst, today), ...findTotal(lines) };
}

let reader;
const loadReader = () => (reader ??= new Promise((done, fail) => {
  const script = Object.assign(document.createElement('script'), { ...TESSERACT, crossOrigin: 'anonymous', onload: done, onerror: () => { reader = null; fail(new Error('The reader could not load. Check your internet connection, or type the amount yourself.')); } });
  document.head.append(script);
}));

/** Makes the photo grey, and a size that is easy to read. */
async function prepare(file) {
  const picture = await createImageBitmap(file).catch(() => { throw new Error('This file is not a photo or a PDF the app can open.'); });
  const scale = Math.min(3, 1600 / Math.min(picture.width, picture.height), 3500 / Math.max(picture.width, picture.height));
  const canvas = Object.assign(document.createElement('canvas'), { width: Math.round(picture.width * scale), height: Math.round(picture.height * scale) });
  const pen = canvas.getContext('2d');
  pen.filter = 'grayscale(1)';
  pen.drawImage(picture, 0, 0, canvas.width, canvas.height);
  return canvas;
}

async function textFromPdf(file) {
  const pdf = await import(`${PDF}pdf.min.mjs`).catch(() => { throw new Error('The PDF reader could not load. Check your internet connection.'); });
  pdf.GlobalWorkerOptions.workerSrc = `${PDF}pdf.worker.min.mjs`;
  const document = await pdf.getDocument({ data: await file.arrayBuffer() }).promise;
  const lines = [];
  for (let n = 1; n <= Math.min(document.numPages, 3); n++) {
    const rows = new Map(); // words at the same height belong to one line
    for (const { str, transform } of (await (await document.getPage(n)).getTextContent()).items) {
      const height = Math.round(transform[5] / 3);
      rows.set(height, [...(rows.get(height) || []), [transform[4], str]]);
    }
    lines.push(...[...rows].sort((a, b) => b[0] - a[0]).map(([, words]) => words.sort((a, b) => a[0] - b[0]).map((w) => w[1]).join(' ')));
  }
  if (!lines.join('').trim()) throw new Error('This PDF is a picture inside a file. Take a photo or a screenshot of it instead.');
  return lines.join('\n');
}

/** progress gets a number from 0 to 1 */
export async function textFromFile(file, progress) {
  if (file.type === 'application/pdf') return textFromPdf(file);
  const picture = await prepare(file);
  await loadReader();
  const worker = await Tesseract.createWorker('eng', 1, { logger: (m) => m.status === 'recognizing text' && progress(m.progress) });
  try {
    await worker.setParameters({ tessedit_pageseg_mode: '4', preserve_interword_spaces: '1' });
    return (await worker.recognize(picture)).data.text;
  } finally {
    await worker.terminate();
  }
}

/** A made-up receipt, so the scan can be tried without one. */
export function sampleReceipt(today) {
  const canvas = Object.assign(document.createElement('canvas'), { width: 640, height: 760 }), pen = canvas.getContext('2d');
  pen.fillStyle = '#fff';
  pen.fillRect(0, 0, 640, 760);
  pen.fillStyle = '#222';
  pen.font = '34px monospace';
  pen.fillText('GREEN TABLE CAFE', 150, 80);
  pen.font = '26px monospace';
  const [y, m, d] = today.split('-');
  [['Date', `${m}/${d}/${y}`], [], ['Noodle bowl', '14.50'], ['Rice plate', '13.00'], ['Spring rolls', '7.50'], ['Iced tea', '4.00'], [], ['Subtotal', '39.00'], ['Tax', '3.90'], ['Tip', '7.10'], ['TOTAL', '$50.00'], [], ['Card', '50.00'], ['Thank you!']]
    .forEach(([left = '', right = ''], i) => { pen.textAlign = 'left'; pen.fillText(left, 60, 150 + i * 42); pen.textAlign = 'right'; pen.fillText(right, 580, 150 + i * 42); });
  return new Promise((done) => canvas.toBlob((blob) => done(new File([blob], 'sample.png', { type: 'image/png' }))));
}
