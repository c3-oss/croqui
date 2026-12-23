// Binds a canvas to a function that paints pixels. The function runs again
// whenever a reading that it uses changes.
import {Raster, rgb, blend, INK} from './raster.js';
export {INK, LINE, MUTED, PAPER, ACCENT, blend, css} from './raster.js';
export const PANEL = rgb('#101015'), FAINT = rgb('#1e1e24');

export function plot(w, h, paint) {
  return canvas => {
    const r = new Raster(w,h), context = canvas.getContext('2d');
    canvas.width = w; canvas.height = h;
    $effect(() => { r.clear(INK); paint(r); context.putImageData(r.image,0,0); });
  };
}
export const shades = (accent,n = 24) => Array.from({length:n},(_,i) => { const k = i/(n-1); return k<.62 ? blend(INK,accent,k/.62*.86) : blend(blend(INK,accent,.86),0xffe6ebec,(k-.62)/.38); });
