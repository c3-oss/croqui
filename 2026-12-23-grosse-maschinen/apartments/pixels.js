// Indexed framebuffer. Every color on screen is one of the entries below.
export const W = 640, H = 360;
export const pix = new Uint8Array(W*H);

const ramps = [
  // Ink to paper.
  ['#0c0911','#1a161f','#322b36','#675a66','#9a8b85','#d8c7ad','#f8efd9'],
  // A cloudy city sky, lit from below.
  ['#120e18','#1a1520','#251d2a','#352835','#4a3740','#66494a'],
  // Lamps: drums, low end, metal, strings, voices, beds.
  ['#38260f','#855618','#e9ae2c','#fff0b2'],
  ['#38141a','#8b2a27','#e6502f','#ffb68c'],
  ['#233037','#587879','#afcfc1','#f1fbe7'],
  ['#0f3230','#1e7063','#46c095','#cbf7d0'],
  ['#381a2e','#87385a','#e2749a','#ffd2cf'],
  ['#1a223d','#384d83','#7298ce','#d5e5f6'],
  // House paint, one per track.
  ['#13141b','#1b1f28','#272e39','#3a454f','#566367','#808c86'],
  ['#18120f','#271c15','#3f2d1c','#614423','#89622b','#b68a3b'],
  ['#0f1719','#162527','#203737','#2f504c','#477065','#6f9c87'],
  ['#1a1017','#291820','#43242d','#65353c','#8d4f4e','#b8766c'],
  // A wall under each lamp.
  ['#543813'],['#571b20'],['#35474d'],['#154742'],['#54253f'],['#263258'],
];
export const palette = new Uint32Array(256);
const base = [], darker = new Uint8Array(256);
{
  let n = 0;
  for (const ramp of ramps) {
    base.push(n);
    ramp.forEach((hex,i) => {
      const v = parseInt(hex.slice(1),16);
      palette[n] = 0xff000000|(v&255)<<16|(v&0xff00)|v>>16;
      darker[n] = i ? n-1 : n;
      ++n;
    });
  }
}
export const INK = base[0], SKY = base[1], LAMP = base.slice(2,8), PAINT = base.slice(8,12), WALL = base.slice(12);
WALL.forEach((w,i) => { darker[w] = LAMP[i]; });
export const NONE = 255;
export const BAYER = Uint8Array.from([0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5]);

let ox = 0, x0 = 0, y0 = 0, x1 = W, y1 = H;
const saved = [];
export const origin = x => { ox = x; };
export const originX = () => ox;
export function clip(x, y, w, h) {
  saved.push(x0,y0,x1,y1);
  x = Math.round(x)+ox; y = Math.round(y);
  x0 = Math.max(x0,x); y0 = Math.max(y0,y); x1 = Math.min(x1,x+w); y1 = Math.min(y1,y+h);
}
export function unclip() { y1 = saved.pop(); x1 = saved.pop(); y0 = saved.pop(); x0 = saved.pop(); }
export const clear = c => pix.fill(c);

export function dot(x, y, c) {
  x = Math.round(x)+ox; y = Math.round(y);
  if (x>=x0 && x<x1 && y>=y0 && y<y1) pix[y*W+x] = c;
}
export function rect(x, y, w, h, c) {
  x = Math.round(x)+ox; y = Math.round(y);
  const a = Math.max(x,x0), b = Math.min(x+Math.round(w),x1), e = Math.min(y+Math.round(h),y1);
  if (b <= a) return;
  for (let j=Math.max(y,y0); j<e; ++j) pix.fill(c,j*W+a,j*W+b);
}
export function frame(x, y, w, h, c) {
  rect(x,y,w,1,c); rect(x,y+h-1,w,1,c); rect(x,y,1,h,c); rect(x+w-1,y,1,h,c);
}
// Amount runs from 0 to 1 through an ordered pattern.
export function dither(x, y, w, h, c, amount) {
  const n = amount*16;
  if (n <= 0) return;
  x = Math.round(x)+ox; y = Math.round(y);
  const a = Math.max(x,x0), b = Math.min(x+w,x1), e = Math.min(y+h,y1);
  for (let j=Math.max(y,y0); j<e; ++j)
    for (let i=a; i<b; ++i) if (BAYER[(j&3)<<2|i&3] < n) pix[j*W+i] = c;
}
export function shade(x, y, w, h, times = 1) {
  x = Math.round(x)+ox; y = Math.round(y);
  const a = Math.max(x,x0), b = Math.min(x+w,x1), e = Math.min(y+h,y1);
  for (let j=Math.max(y,y0); j<e; ++j)
    for (let i=j*W+a; i<j*W+b; ++i) for (let k=0; k<times; ++k) pix[i] = darker[pix[i]];
}
export function line(xa, ya, xb, yb, c, thick = 1) {
  const n = Math.max(1,Math.round(Math.max(Math.abs(xb-xa),Math.abs(yb-ya))));
  for (let i=0; i<=n; ++i) {
    const x = xa+(xb-xa)*i/n, y = ya+(yb-ya)*i/n;
    thick>1 ? rect(x,y,thick,thick,c) : dot(x,y,c);
  }
}
export function oval(cx, cy, rx, ry, c) {
  for (let j=-Math.floor(ry); j<=ry; ++j) {
    const w = Math.floor(rx*Math.sqrt(Math.max(0,1-j*j/((ry+.35)*(ry+.35))))+.5);
    rect(cx-w,cy+j,2*w+1,1,c);
  }
}
export function ovalRing(cx, cy, rx, ry, c) {
  const n = Math.ceil(5*Math.max(rx,ry))+4;
  for (let i=0; i<n; ++i) dot(cx+rx*Math.cos(6.2832*i/n),cy+ry*Math.sin(6.2832*i/n),c);
}
export const disc = (x,y,r,c) => oval(x,y,r,r,c);
export const ring = (x,y,r,c) => ovalRing(x,y,r,r,c);

// Rows of characters. Each character picks an ink, and a dot leaves a hole.
export function sprite(rows, x, y, inks, flip = false) {
  rows.forEach((row,j) => {
    for (let i=0; i<row.length; ++i) {
      const c = inks[row[flip ? row.length-1-i : i]];
      if (c !== undefined) dot(x+i,y+j,c);
    }
  });
}
// Copy an image of palette entries.
export function blit(img, w, h, x, y) {
  x = Math.round(x)+ox; y = Math.round(y);
  const a = Math.max(x,x0), b = Math.min(x+w,x1);
  for (let j=Math.max(0,y0-y); j<h && y+j<y1; ++j)
    for (let i=a; i<b; ++i) { const c = img[j*w+i-x]; if (c !== NONE) pix[(y+j)*W+i] = c; }
}
// A panel with one corner cut.
export function plate(x, y, w, h, c, cut = 4) {
  for (let j=0; j<h; ++j) rect(x,y+j,w-Math.max(0,cut-(h-1-j)),1,c);
}

const out = new Uint32Array(W*H);
export const bytes = new Uint8ClampedArray(out.buffer);
export function develop() { for (let i=0; i<out.length; ++i) out[i] = palette[pix[i]]; }
