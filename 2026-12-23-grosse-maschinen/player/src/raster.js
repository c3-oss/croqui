// A small pixel surface with a perspective camera. Lines are one pixel wide
// and shades are dithered, like the instruments around it.
export const rgb = hex => { const n = parseInt(hex.slice(1),16); return (0xff000000|(n&255)<<16|(n&0xff00)|n>>16)>>>0; };
export function blend(a, b, k) {
  let c = 0xff000000;
  for (const s of [0,8,16]) c |= Math.round((a>>s&255)*(1-k)+(b>>s&255)*k)<<s;
  return c>>>0;
}
export const css = c => `#${[c,c>>8,c>>16].map(v => (v&255).toString(16).padStart(2,'0')).join('')}`;
export const INK = rgb('#07070a'), LINE = rgb('#3c3c44'), MUTED = rgb('#8a8a92'), PAPER = rgb('#ecebe6');
export const ACCENT = {blue:rgb('#7aa8ff'),green:rgb('#3ee0a8'),pink:rgb('#f08ccc'),red:rgb('#ff5c5c')};
const bayer = [0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5].map(v => (v+.5)/16);
const NEAR = .7;

export class Raster {
  constructor(w, h) {
    this.w = w; this.h = h;
    this.image = new ImageData(w,h);
    this.px = new Uint32Array(this.image.data.buffer);
    this.cam = {x:0,y:4,z:0,f:420,cx:w/2,cy:h/2,c:1,s:0};
  }
  clear(c) { this.px.fill(c); }
  dot(x, y, c) { x |= 0; y |= 0; if (x>=0 && x<this.w && y>=0 && y<this.h) this.px[y*this.w+x] = c; }
  box(x, y, w, h, c) {
    const x1 = Math.min(this.w,x+w), y1 = Math.min(this.h,y+h);
    x = Math.max(0,x);
    for (let j=Math.max(0,y); j<y1; ++j) if (x1>x) this.px.fill(c,j*this.w+x,j*this.w+x1);
  }
  // Keeps a share of this picture and takes the rest from another.
  mix(other, share) {
    const {w,px} = this;
    for (let i=0; i<px.length; ++i) if (bayer[(Math.floor(i/w)&3)*4+(i%w&3)] >= share) px[i] = other.px[i];
  }
  // Paints a share of the pixels, in a fixed order, from none at 0 to all at 1.
  veil(x, y, share, c) { if (bayer[(y&3)*4+(x&3)] < share) this.px[y*this.w+x] = c; }

  line(x0, y0, x1, y1, c, dash = 0) {
    // Clip first, so a line close to the camera stays short.
    let a = 0, b = 1;
    const dx = x1-x0, dy = y1-y0;
    for (const [p,q] of [[-dx,x0],[dx,this.w-1-x0],[-dy,y0],[dy,this.h-1-y0]]) {
      if (p===0) { if (q<0) return; continue; }
      const r = q/p;
      if (p<0) { if (r>b) return; if (r>a) a = r; } else { if (r<a) return; if (r<b) b = r; }
    }
    let x = Math.round(x0+a*dx), y = Math.round(y0+a*dy);
    const ex = Math.round(x0+b*dx), ey = Math.round(y0+b*dy);
    const ax = Math.abs(ex-x), ay = Math.abs(ey-y), sx = x<ex ? 1 : -1, sy = y<ey ? 1 : -1;
    let e = ax-ay;
    for (let i=0; ; ++i) {
      if (!dash || i%(2*dash)<dash) this.dot(x,y,c);
      if (x===ex && y===ey) break;
      const t = 2*e;
      if (t>-ay) { e -= ay; x += sx; }
      if (t<ax) { e += ax; y += sy; }
    }
  }
  // Even-odd fill. A second color takes a share of the pixels.
  fill(pts, c, over, share = 0) {
    let top = 1e9, low = -1e9;
    for (const [,y] of pts) { top = Math.min(top,y); low = Math.max(low,y); }
    top = Math.max(0,Math.ceil(top-.5)); low = Math.min(this.h-1,Math.floor(low+.5));
    for (let y=top; y<=low; ++y) {
      const cut = [];
      for (let i=0, j=pts.length-1; i<pts.length; j=i++) {
        const [x0,y0] = pts[j], [x1,y1] = pts[i];
        if ((y0<=y) !== (y1<=y)) cut.push(x0+(y-y0)*(x1-x0)/(y1-y0));
      }
      cut.sort((a,b) => a-b);
      for (let k=0; k+1<cut.length; k+=2) {
        const a = Math.max(0,Math.round(cut[k])), b = Math.min(this.w-1,Math.round(cut[k+1]));
        for (let x=a; x<=b; ++x) this.px[y*this.w+x] = over!==undefined && bayer[(y&3)*4+(x&3)]<share ? over : c;
      }
    }
  }

  // World to screen. x runs right, y up and z ahead.
  see(x, y, z) {
    const m = this.cam, d = z-m.z, k = m.f/Math.max(NEAR,d), u = (x-m.x)*k, v = (y-m.y)*k;
    return [m.cx+u*m.c+v*m.s,m.cy+u*m.s-v*m.c,d];
  }
  edge(a, b, c, dash) {
    const m = this.cam, da = a[2]-m.z, db = b[2]-m.z;
    if (da<NEAR && db<NEAR) return;
    const cut = (p,q,dp,dq) => { const k = (NEAR-dp)/(dq-dp); return p.map((v,i) => v+(q[i]-v)*k); };
    if (da<NEAR) a = cut(a,b,da,db); else if (db<NEAR) b = cut(b,a,db,da);
    const [x0,y0] = this.see(...a), [x1,y1] = this.see(...b);
    this.line(x0,y0,x1,y1,c,dash);
  }
  path(pts, c, closed = false) {
    for (let i=1; i<pts.length; ++i) this.edge(pts[i-1],pts[i],c);
    if (closed) this.edge(pts.at(-1),pts[0],c);
  }
  face(pts, c, over, share) {
    const out = [], z = this.cam.z+NEAR;
    pts.forEach((p,i) => {
      const q = pts[(i+1)%pts.length];
      if (p[2]>=z) out.push(p);
      if ((p[2]>=z) !== (q[2]>=z)) { const k = (z-p[2])/(q[2]-p[2]); out.push(p.map((v,j) => v+(q[j]-v)*k)); }
    });
    if (out.length>2) this.fill(out.map(p => this.see(...p)),c,over,share);
  }
}
