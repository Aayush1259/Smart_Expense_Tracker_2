// Draws a QR code as an SVG. The code itself comes from lib/qrcode.mjs (qrcode-generator 2.0.4, MIT licence).
import { qrcode } from './lib/qrcode.mjs';

const MOST = 1200; // a longer text makes squares too small for a phone camera

export function qrSvg(text, label) {
  if (text.length > MOST) return null;
  const code = qrcode(0, 'L');
  code.addData(text);
  code.make();
  const size = code.getModuleCount();
  let path = '';
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) if (code.isDark(y, x)) path += `M${x + 4} ${y + 4}h1v1h-1z`;
  return `<svg class="qr" viewBox="0 0 ${size + 8} ${size + 8}" role="img" aria-label="${label}" shape-rendering="crispEdges"><path fill="#fff" d="M0 0h${size + 8}v${size + 8}H0z"/><path d="${path}"/></svg>`;
}
