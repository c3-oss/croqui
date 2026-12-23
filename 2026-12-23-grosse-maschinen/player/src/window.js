// The view ahead: one landscape of big machines per track. The flight passes
// them faster at a peak and slower in a break. Their lights belong to one part. Every track has two
// places, and the flight changes from one to the other every sixteen bars.
import {Raster, INK, LINE, MUTED, PAPER, ACCENT, blend} from './raster.js';
import {clamp, ease} from './flight.js';

const TAU = 2*Math.PI, REACH = 300; // sixteenths of sight
const luck = (k,salt) => { const n = Math.sin(k*127.1+salt*311.7)*43758.5453; return n-Math.floor(n); };
const DARK = blend(INK,LINE,.3), DIM = blend(INK,LINE,.62), MID = blend(LINE,MUTED,.45), BODY = blend(INK,LINE,.12);
const fog = d => d>190 ? DARK : d>100 ? DIM : d>52 ? LINE : d>22 ? MID : MUTED;

export class Window {
  constructor(w, h) {
    this.r = new Raster(w,h); this.w = w; this.h = h;
    this.stars = Array.from({length:130},(_,i) => [luck(i,1)*2.4-1.2,luck(i,2)**1.5*.62+.02,luck(i,3)]);
    this.towns = Array.from({length:90},(_,i) => [luck(i,4)*2.6-1.3,3+luck(i,5)**3*13,.006+luck(i,6)*.02]);
  }

  // f is a reading of the flight. stick adds the pilot's hand, from -1 to 1,
  // and view moves the camera: meters aside and up, and a share of the screen.
  // A calm flight stands still and moves on once a bar.
  draw(flight, f, {stick = {x:0,y:0}, calm = false, hud = true, view = {}} = {}) {
    const {r,w,h} = this, m = r.cam, accent = f.accent, q = f.part, s = f.s;
    const roll = calm ? 0 : (f.bank*.075+stick.x*.42), nose = calm ? 0 : f.climb*h*.05-stick.y*h*.24;
    const kick = calm ? 0 : q.pulse('kick',s,1.1), place = calm ? 16*Math.floor(f.p/16)+6 : f.way;
    m.f = Math.min(w*.46,h*1.5); m.z = place; m.x = (calm ? 0 : -f.bank*.9+stick.x*2.5)+(view.x || 0); m.y = Math.max(1.3,2.6+f.height*4.6+stick.y*1.5+(view.y || 0));
    m.cx = Math.round(w*(.5+(view.turn || 0))); m.cy = Math.round(h*(.52-(view.nose || 0))+nose+kick*.8); m.c = Math.cos(roll); m.s = Math.sin(roll);
    this.sky(f,accent,roll);
    this.ground(flight,f,accent,calm);

    const things = [];
    for (const part of flight.parts) {
      const first = part===flight.parts[0] ? -4 : 4, end = part===flight.parts.at(-1) ? part.session.bars+24 : part.session.bars+(flight.parts[flight.parts.indexOf(part)+1].start-part.end)/16+4;
      const land = lands[part.index%4];
      for (let k=Math.max(first,Math.floor((place-part.start)/16)-1); k<end; ++k) {
        const z = part.start+16*k-place;
        if (z > REACH) break;
        land(k,(dz,draw) => { if (z+dz>.5 && z+dz<REACH) things.push([z+dz,draw,part]); });
      }
    }
    things.sort((a,b) => b[0]-a[0]);
    for (const [d,draw,part] of things) {
      const step = f.p-part.start;
      draw({r,d,z:place+d,c:fog(d),part,step,way:f.way-part.start,accent:ACCENT[part.face],calm,
            glow:(name,decay) => part.pulse(name,step,decay),
            lamp:(x,y,z,on,size) => this.lamp(x,y,z,on,ACCENT[part.face],size)});
    }
    if (hud) this.sight(m.cx,Math.round(h*(.52-(view.nose || 0))),roll,accent);
    return r.image;
  }

  lamp(x, y, z, on, color, size = 1) {
    const {r} = this, [u,v,d] = r.see(x,y,z), k = Math.max(1,Math.round(size*(d<14 ? 5 : d<30 ? 4 : d<70 ? 3 : d<140 ? 2 : 1)));
    const c = on>.12 ? (on>.6 ? PAPER : color) : d<70 ? DIM : DARK, a = Math.round(u)-(k>>1), b = Math.round(v)-(k>>1);
    r.box(a,b,k,k,c);
    if (on>.35 && k>2) { for (let i=k; i<k+3; ++i) for (const [x,y] of [[i,0],[-i+k-1,0],[0,i],[0,-i+k-1]]) if (i&1) r.dot(a+x+(y ? k>>1 : 0),b+y+(x ? k>>1 : 0),color); }
  }

  sky(f, accent, roll) {
    const {r,w,h} = this, {cx,cy} = r.cam, slope = Math.tan(roll);
    r.clear(INK);
    const far = w*1.05, turn = f.way*.00022;
    for (const [a,e,b] of this.stars) {
      const x = (((a-turn*.2+1.2)%2.4+2.4)%2.4-1.2)*far, y = -e*h*1.1;
      if (b>.86 || (Math.floor(f.p/4+b*40)&7)) r.dot(cx+x*Math.cos(roll)-y*Math.sin(roll),cy+x*Math.sin(roll)+y*Math.cos(roll),b>.93 ? PAPER : b>.6 ? MUTED : LINE);
    }
    // The glow of the works behind the horizon grows with the music.
    const tint = blend(INK,accent,.34), haze = blend(INK,accent,.16), reach = h*(.1+.36*f.power);
    for (let x=0; x<w; ++x) {
      const base = cy+(x-cx)*slope, side = 1-Math.abs(x-cx)/(w*.62);
      for (let y=Math.max(0,Math.ceil(base-reach)); y<Math.min(h,base); ++y) {
        const k = 1-(base-y)/reach;
        r.veil(x,y,k*k*side*1.15,k>.62 ? tint : haze);
      }
    }
    for (const [a,tall,wide] of this.towns) {
      const x = (((a-turn+1.3)%2.6+2.6)%2.6-1.3)*far, u = cx+x*Math.cos(roll), v = cy+x*Math.sin(roll), k = Math.round(wide*w*.5), t = Math.round(tall*h/300);
      r.box(Math.round(u),Math.round(v-t),k,t+2,BODY);
      if (tall>9) r.dot(Math.round(u)+(k>>1),Math.round(v-t)-1,(Math.floor(f.p/8)+k)&1 ? LINE : ACCENT.red);
    }
    if (f.power>.62) for (const side of [-1,1]) {
      const k = (f.power-.62)/.38, a = side*(.32+.3*Math.sin(f.p/64*TAU/2+side)), x = cx+side*w*.24, y = cy+(x-cx)*slope, l = h*1.2;
      const p = d => [x+Math.sin(a+d)*l,y-Math.cos(a+d)*l], c = blend(INK,accent,.3), edge = [[x,y],p(-.05),p(.05)];
      this.beam(edge,c,.34*k);
    }
    r.fill([[-9,cy+(-9-cx)*slope],[w+9,cy+(w+9-cx)*slope],[w+9,h+h],[-9,h+h]],INK);
  }
  beam(pts, c, share) {
    const {r} = this;
    // Only the dithered share is painted, so stars stay visible behind it.
    const low = pts[0][1];
    for (let y=0; y<Math.min(this.h,low); ++y) {
      const k = (low-y)/(low-pts[1][1]), a = pts[0][0]+(pts[1][0]-pts[0][0])*k, b = pts[0][0]+(pts[2][0]-pts[0][0])*(low-y)/(low-pts[2][1]);
      for (let x=Math.max(0,Math.round(Math.min(a,b))); x<=Math.min(this.w-1,Math.round(Math.max(a,b))); ++x) r.veil(x,y,share*(1-k*.7),c);
    }
  }

  // Lines cross the ground every four meters. Each kick sends a wave of light ahead.
  ground(flight, f, accent, calm) {
    const {r} = this, m = r.cam, q = f.part, since = q.since('kick',f.s), first = Math.ceil(m.z/4)*4;
    for (let z=first+232; z>=first; z-=4) {
      const d = z-m.z, bar = Math.round(z-q.start)%16===0;
      if (d<1 || d>64 && !bar) continue;
      const front = calm ? 0 : clamp(1-Math.abs(d-6-since*15)/9), wide = 34;
      const c = front>.1 && since<13 ? blend(DIM,accent,.25+.7*front*clamp(1.2-since/11)) : d>120 ? DARK : bar && d<60 ? LINE : d<30 ? DIM : DARK;
      r.edge([-wide,0,z],[wide,0,z],c);
    }
    for (const x of [-34,-22,-12,12,22,34]) r.edge([x,0,m.z+.8],[x,0,m.z+230],Math.abs(x)<20 ? DIM : DARK);
    // Two rows of runway lights. The hi-hat runs along them.
    const run = Math.max(q.pulse('hats',f.s,.9),q.pulse('shaker',f.s,.7),q.pulse('basket',f.s,.7));
    for (let z=first+136-first%8; z>=m.z+2; z-=8) for (const x of [-3.4,3.4]) {
      const [u,v,d] = r.see(x,.05,z), k = d<12 ? 3 : d<34 ? 2 : 1;
      r.box(Math.round(u)-(k>>1),Math.round(v)-(k>>1),k,k,run>.3 && (Math.round(z/8)&1)===(f.six>>1&1) ? PAPER : d<70 ? MID : LINE);
    }
  }

  // The sight: a boresight, a pitch ladder and the horizon.
  sight(cx, cy, roll, accent) {
    const {r} = this, c = Math.cos(roll), s = Math.sin(roll), gap = 26, y = r.cam.cy-cy;
    const seg = (x0,x1,v,color,dash) => r.line(cx+x0*c-v*s,cy+x0*s+v*c,cx+x1*c-v*s,cy+x1*s+v*c,color,dash);
    for (const n of [-2,-1,1,2]) for (const side of [-1,1]) {
      seg(side*34,side*(n&1 ? 52 : 60),y-n*gap,LINE,n<0 ? 2 : 0);
      seg(side*34,side*34,y-n*gap,LINE);
    }
    for (const side of [-1,1]) seg(side*70,side*118,y,MID);
    r.line(cx-15,cy,cx-6,cy,PAPER); r.line(cx+6,cy,cx+15,cy,PAPER);
    r.line(cx-6,cy,cx-3,cy+3,PAPER); r.line(cx+6,cy,cx+3,cy+3,PAPER);
    r.dot(cx,cy,accent);
  }
}

// --- Draht: pylons and cables. The wire shakes them ---
function mast(g, x, tall) {
  const {r,z,c,d} = g, at = (u,y,k = 0) => [x+u,y,z+k], half = y => 1.9*(1-y/tall)**1.3+.28;
  const deep = d<70 ? 2.2 : 0, levels = d<150 ? [0,.2,.38,.54,.68,.8,.9,1] : [0,.4,.7,1];
  for (const k of deep ? [deep,0] : [0]) {
    const shade = k ? blend(INK,c,.55) : c;
    for (let i=1; i<levels.length; ++i) {
      const a = levels[i-1]*tall, b = levels[i]*tall, p = half(a), n = half(b);
      r.edge(at(-p,a,k),at(-n,b,k),shade); r.edge(at(p,a,k),at(n,b,k),shade);
      if (d<150) { r.edge(at(-p,a,k),at(n,b,k),shade); r.edge(at(p,a,k),at(-n,b,k),shade); }
      r.edge(at(-n,b,k),at(n,b,k),shade);
    }
  }
  for (const [y,l] of arms) {
    const h = y*tall;
    r.edge(at(-l,h),at(l,h),c); r.edge(at(-l,h),at(0,h+1),c); r.edge(at(l,h),at(0,h+1),c);
    if (d<90) for (const u of [-l,l]) r.edge(at(u,h),at(u,h-.7),MUTED);
  }
  g.lamp(x,tall+.4,z,g.glow('hats',2),1);
}
const arms = [[.62,4.4],[.78,3.5],[.93,2.5]];
const second = k => k>>4&1; // which of the two places a bar belongs to
// Where the six wires of one side hang.
function hooks(k, side) {
  const tall = 17+4*luck(k>>3,side+3), x = side*(13+3*luck(k>>3,side+7));
  return arms.flatMap(([y,l],i) => [-1,1].map(u => second(k) ? [side*(3+4.2*i+1.4*(u*side+1)),i===1 ? 17.3 : 14.3] : [x+u*l,y*tall-.7]));
}
function cables(g, k, side) {
  const {r,z,d,accent,step,calm} = g, span = 32, to = hooks(k+2,side), hit = calm ? 0 : g.glow('wire',5), hot = g.glow('wire',1.3);
  const n = d<60 ? 12 : d<130 ? 6 : 3;
  for (const [i,[x,y]] of hooks(k,side).entries()) {
    const pts = [], tone = i>>1;
    for (let j=0; j<=n; ++j) {
      const t = j/n, wave = hit*.42*Math.sin(t*Math.PI*(3+tone)+step*2.6+tone)*Math.sin(t*Math.PI);
      pts.push([x+(to[i][0]-x)*t,y+(to[i][1]-y)*t-5.6*t*(1-t)+wave,z+span*t]);
    }
    r.path(pts,hot>.35 && d<120 ? blend(LINE,accent,.45+.5*hot) : d>150 ? DARK : DIM);
  }
}
function draht(k, put) {
  if (k&1) return;
  for (const side of [-1,1]) {
    const x = side*(13+3*luck(k>>3,side+7)), tall = 17+4*luck(k>>3,side+3);
    put(31.5,g => cables({...g,z:g.z-31.5,d:Math.max(1,g.d-31.5)},k,side));
    if (!second(k)) put(0,g => mast(g,x,tall));
  }
  if (second(k)) put(0,portal);
  if (k%8===4) put(9,g => drum(g,(k%16===4 ? -1 : 1)*8.2));
}
// A gate across the road. The wires hang from its beam.
function portal(g) {
  const {r,z,c,d} = g, wide = 16.5, high = 15.2;
  for (const side of [-1,1]) for (const u of [0,1.8]) r.edge([side*(wide-1+u*1.4),0,z],[side*(wide-3+u),high+2.8,z],c);
  if (d<150) for (const side of [-1,1]) for (let y=1; y<high; y+=2.8) { const a = side*(wide-1-2*y/18), b = side*(wide+1.5-2.7*y/18); r.edge([a,y,z],[b,y+1.4,z],c); r.edge([b,y+1.4,z],[a-side*.3,y+2.8,z],c); }
  for (const y of [high,high+2.8]) r.edge([-wide-3,y,z],[wide+3,y,z],c);
  if (d<150) for (let x=-wide-3; x<wide+2.9; x+=3) { r.edge([x,high,z],[x+1.5,high+2.8,z],c); r.edge([x+1.5,high+2.8,z],[x+3,high,z],c); }
  for (const x of [-wide-3,0,wide+3]) g.lamp(x,high+3.4,z,g.glow(x ? 'hats' : 'wire',2));
}
// A drum of wire as tall as a house.
function drum(g, x) {
  const {r,z,c,way} = g, n = g.d<90 ? 22 : 12, a = -way*.12, ring = (rad,k = 0) => Array.from({length:n},(_,i) => [x+rad*Math.cos(i/n*TAU),3.1+rad*Math.sin(i/n*TAU),z+k]);
  if (g.d<4) return;
  r.face(ring(3,3),BODY); r.path(ring(3,3),blend(INK,c,.6),true);
  r.face(ring(3),BODY,DARK,.5); r.path(ring(3),c,true); r.path(ring(1.9),c,true); r.path(ring(.5),c,true);
  for (let i=0; i<6; ++i) { const t = a+i/6*TAU; r.edge([x+.5*Math.cos(t),3.1+.5*Math.sin(t),z],[x+1.9*Math.cos(t),3.1+1.9*Math.sin(t),z],c); }
  g.lamp(x,3.1,z,g.glow('bass',1.5));
}

// --- Knurren: a shipyard. The friction drum hoists the load ---
function gantry(g, k) {
  const {r,z,c,d,step} = g, wide = 11, high = 14.5, deep = d<80 ? 3 : 0;
  for (const dz of deep ? [deep,0] : [0]) {
    const shade = dz ? blend(INK,c,.5) : c;
    for (const side of [-1,1]) {
      const x = side*wide;
      r.face([[x-1.8,0,z+dz],[x-.9,0,z+dz],[x+side*.1+.3,high,z+dz],[x-.5,high,z+dz]],BODY);
      r.edge([x-1.8,0,z+dz],[x-.4,high,z+dz],shade); r.edge([x+1.8,0,z+dz],[x+.4,high,z+dz],shade);
      for (const y of [3.4,6.8,10.2]) { const u = 1.8-y*.097; r.edge([x-u,y,z+dz],[x+u,y,z+dz],shade); if (d<120) r.edge([x-u,y,z+dz],[x+u-.33,y+3.4,z+dz],shade); }
    }
    r.face([[-wide-4,high,z+dz],[wide+4,high,z+dz],[wide+4,high+1.7,z+dz],[-wide-4,high+1.7,z+dz]],BODY,DARK,.35);
    r.path([[-wide-4,high,z+dz],[wide+4,high,z+dz],[wide+4,high+1.7,z+dz],[-wide-4,high+1.7,z+dz]],shade,true);
    if (d<140) for (let x=-wide-4; x<wide+3.9; x+=2) { r.edge([x,high,z+dz],[x+1,high+1.7,z+dz],shade); r.edge([x+1,high+1.7,z+dz],[x+2,high,z+dz],shade); }
  }
  const cry = g.glow('cuica',6), x = 6.5*Math.sin(step/64*TAU/2+k), y = 6.5+4.2*g.part.pitch('cuica',step)*cry;
  r.edge([x-.8,high,z],[x-.8,y+2.2,z],c); r.edge([x+.8,high,z],[x+.8,y+2.2,z],c);
  const load = [[x-2.4,y,z],[x+2.4,y,z],[x+2.4,y+2.2,z],[x-2.4,y+2.2,z]];
  r.face(load,BODY,g.accent,.1+.5*g.glow('cuica',3)); r.path(load,cry>.2 ? g.accent : c,true);
  if (d<90) for (let u=-1.8; u<2.4; u+=.6) r.edge([x+u,y+.2,z],[x+u,y+2,z],blend(INK,c,.6));
  g.lamp(-wide-4,high+2.2,z,g.glow('snare',2)); g.lamp(wide+4,high+2.2,z,g.glow('tamborim',1.2));
}
function crane(g, x, k) {
  const {r,z,c,d,step,way} = g, tall = 19+4*luck(k,8), turn = way/16*.12*TAU*(k&2 ? 1 : -1)+k, dx = Math.cos(turn), dz = Math.sin(turn);
  for (const u of [-.7,.7]) r.edge([x+u,0,z],[x+u,tall,z],c);
  if (d<150) for (let y=0; y<tall-1; y+=2) { r.edge([x-.7,y,z],[x+.7,y+1,z],c); r.edge([x+.7,y+1,z],[x-.7,y+2,z],c); }
  const tip = [x+dx*13,tall,z+dz*13], back = [x-dx*5,tall,z-dz*5], top = [x,tall+3.4,z];
  r.edge(back,tip,c); r.edge([x,tall+1,z],[tip[0],tall+.4,tip[2]],c); r.edge(top,tip,blend(INK,c,.6)); r.edge(top,back,blend(INK,c,.6)); r.edge([x,tall,z],top,c);
  r.edge([x+dx*9,tall,z+dz*9],[x+dx*9,tall-5-3*Math.sin(step/32),z+dz*9],c);
  g.lamp(...top,g.glow('comp',2)); g.lamp(...tip,g.glow('comp',2),.8);
}
function stack(g, x, k) {
  const {r,z,c,d} = g, on = g.glow('surdo',2.5);
  for (let i=0; i<3; ++i) for (let j=0; j<3-((i+k)%3); ++j) {
    const a = x+i*2.7*Math.sign(x), b = a+2.5*Math.sign(x), y = j*2.2, lit = luck(k*9+i*3+j,5)>.72;
    const box = [[a,y,z],[b,y,z],[b,y+2.1,z],[a,y+2.1,z]];
    if (d<60) { r.face([[a,y,z],[a,y,z+6],[a,y+2.1,z+6],[a,y+2.1,z]],INK,DIM,.25); r.path([[a,y+2.1,z],[a,y+2.1,z+6],[a,y,z+6]],blend(INK,c,.6)); }
    r.face(box,BODY,lit ? g.accent : LINE,lit ? .06+.4*on : .16); r.path(box,c,true);
  }
}
// The ribs of a ship on the slip. The road runs through the hull.
const hull = Array.from({length:13},(_,i) => { const t = (i/12-.5)*2, a = Math.abs(t); return [Math.sign(t)*13.5*Math.min(1,a*1.7)**.6,a<.3 ? .15 : 15.5*((a-.3)/.7)**1.25+.15]; });
function rib(g, k) {
  const {r,z,c,d,accent} = g, grow = 1-.35*Math.max(0,Math.abs((k&15)-7.5)-4)/3.5, at = ([x,y],w = 0) => [x*grow+Math.sign(x)*w,y,z];
  const on = Math.max(g.glow('bass',2),.7*g.glow('sub',2)), lit = on>.25 ? blend(c,accent,on) : c;
  r.path(hull.map(p => at(p)),lit);
  if (d<130) r.path(hull.map(p => at(p,.9)),blend(INK,c,.6));
  if ((k&15)<15) { const next = 1-.35*Math.max(0,Math.abs((k&15)-6.5)-4)/3.5; for (const i of [0,2,4,8,10,12]) { const [x,y] = hull[i]; r.edge([x*grow,y,z],[x*next,y,z+16],d>150 ? DARK : DIM); } }
  for (const i of [0,12]) g.lamp(hull[i][0]*grow,16.4,z,g.glow(i ? 'snare' : 'tamborim',1.6));
}
function knurren(k, put) {
  if (second(k)) {
    put(0,g => rib(g,k)); if (k%4===2) put(4,g => crane(g,(k&4 ? 1 : -1)*24,k));
    return;
  }
  if (k%4===0) put(0,g => gantry(g,k));
  if (k%4===2) { const side = k&4 ? 1 : -1; put(4,g => crane(g,side*17,k)); put(0,g => crane(g,-side*24,k+1)); }
  put(8,g => stack(g,(k&1 ? 1 : -1)*(7+4*luck(k,6)),k));
}

// --- Ungerade: gears of three, five and seven teeth. Each lights up with its
// gate and turns by one tooth in a bar ---
function gear(g, n, name, x, y, size) {
  const {r,z,c,d,way,accent} = g, on = g.glow(name,3), a = -way/16/n*TAU+Math.PI/2;
  const teeth = n, outline = [], back = [], per = TAU/teeth;
  for (let i=0; i<teeth; ++i) for (const [t,k] of [[-.27,.78],[-.17,1],[.17,1],[.27,.78]]) {
    const u = a+(i+t)*per;
    outline.push([x+size*k*Math.cos(u),y+size*k*Math.sin(u),z]);
    back.push([x+size*k*Math.cos(u),y+size*k*Math.sin(u),z+1.6]);
  }
  const edge = on>.25 ? blend(c,accent,on) : c, circle = (rad,m = 20) => Array.from({length:m},(_,i) => [x+rad*Math.cos(i/m*TAU),y+rad*Math.sin(i/m*TAU),z]);
  // The post behind it.
  if (y-size>-1) for (const u of [-1,1]) { r.edge([x+u*size*.5,0,z+1],[x+u*.4,y,z+1],blend(INK,c,.7)); }
  if (d<80) { r.face(back,BODY); r.path(back,blend(INK,c,.5),true); }
  r.face(outline,BODY,accent,.05+.3*on); r.path(outline,edge,true);
  r.face(circle(size*.5),INK); r.path(circle(size*.5),edge,true);
  for (let i=0; i<n; ++i) { const u = a+i/n*TAU; r.edge([x+size*.14*Math.cos(u),y+size*.14*Math.sin(u),z],[x+size*.5*Math.cos(u),y+size*.5*Math.sin(u),z],edge); }
  r.path(circle(size*.14,10),edge,true);
  // The first tooth carries the lamp.
  g.lamp(x+size*.86*Math.cos(a),y+size*.86*Math.sin(a),z,on,1.2);
}
// A ring with its teeth inside. The road runs through a train of them.
function ring(g, n, name, size) {
  const {r,z,c,d,way,accent} = g, on = g.glow(name,3), a = way/16/n*TAU*(n===5 ? -1 : 1)+Math.PI/2, y = size*.52;
  const inner = [], per = TAU/n, round = (rad,m) => Array.from({length:m},(_,i) => [rad*Math.cos(i/m*TAU),y+rad*Math.sin(i/m*TAU),z]);
  for (let i=0; i<n; ++i) for (const [t,k] of [[-.4,.84],[-.27,.86],[-.13,.66],[.13,.66],[.27,.86],[.4,.84]]) { const u = a+(i+t)*per; inner.push([size*k*Math.cos(u),y+size*k*Math.sin(u),z]); }
  const edge = on>.25 ? blend(c,accent,on) : c, rim = round(size,d<100 ? 40 : 24);
  r.path(rim,c,true); if (d<130) r.path(rim.map(([x,v,w]) => [x,v,w+2]),blend(INK,c,.5),true);
  r.path(inner,edge,true);
  if (on>.2 && d<170) for (let i=0; i<n; ++i) { const t = inner.slice(6*i+1,6*i+5); r.face(t,BODY,accent,.5*on); r.path(t,edge,true); }
  g.lamp(size*.75*Math.cos(a),y+size*.75*Math.sin(a),z,on,1.2);
}
function ungerade(k, put) {
  if (second(k)) {
    if (k%2===0) { const n = [3,5,7][(k>>1)%3], name = {3:'three',5:'five',7:'seven'}[n]; put(0,g => ring(g,n,name,15+2*((k>>1)%3))); }
    return;
  }
  if (k%4===0) { put(0,g => gear(g,5,'five',-12.5,6.6,6.2)); put(16,g => gear(g,7,'seven',12.5,7.2,6.8)); }
  if (k%8===4) put(4,g => gear(g,3,'three',0,18.5,6.4));
  if (k%8===2) for (const side of [-1,1]) put(0,g => {
    const {r,z,c} = g, x = side*22, on = g.glow('glass',10);
    const p = [[x-1.4,0,z],[x-.9,20,z],[x+.9,20,z],[x+1.4,0,z]];
    r.face(p,BODY,g.accent,.55*on); r.path(p,on>.3 ? g.accent : c); for (const y of [15,17.5]) r.edge([x-1.1,y,z],[x+1.1,y,z],c);
    g.lamp(x,20.6,z,on,1.4);
  });
  if (k%4===2) put(0,g => { // teeth of a rack along the ground
    const {r,z,c} = g;
    for (const side of [-1,1]) { const pts = []; for (let i=0; i<9; ++i) { const y = i&1 ? 1.5 : .3; pts.push([side*(5.5),y,z+i*2.4],[side*(5.5),y,z+i*2.4+2.4]); } r.path(pts,g.glow('sub',2)>.4 ? blend(c,g.accent,.6) : blend(INK,c,.8)); }
  });
}

// --- Gebet: mills, and a nave of steel arches ---
function mill(g, x, k) {
  const {r,z,c,d,way,accent} = g, tall = 9.5+2*luck(k,2), on = g.glow('chant',3), a = way/16*Math.PI*.7*(x<0 ? 1 : -1)+k;
  const body = [[x-2.3,0,z],[x-1.25,tall,z],[x+1.25,tall,z],[x+2.3,0,z]];
  r.face(body,BODY,DIM,.3); r.path(body,c,true); r.path([[x-1.25,tall,z],[x,tall+1.9,z],[x+1.25,tall,z]],c);
  if (d<110) for (const y of [.3,.6]) { const u = 2.3-1.05*y; r.edge([x-u,y*tall,z],[x+u,y*tall,z],blend(INK,c,.7)); }
  const eye = [[x-.45,tall*.42,z],[x-.45,tall*.42+1.2,z],[x+.45,tall*.42+1.2,z],[x+.45,tall*.42,z]];
  r.face(eye,on>.2 ? accent : DARK); if (d<110) r.path(eye,c,true);
  for (let i=0; i<4; ++i) {
    const u = a+i/4*TAU, dx = Math.cos(u), dy = Math.sin(u), at = (l,s) => [x+dx*l-dy*s,tall+.4+dy*l+dx*s,z-.6];
    r.edge(at(0,0),at(7.4,0),c);
    r.path([at(1.6,0),at(1.6,1.5),at(7.4,1.5),at(7.4,0)],on>.4 ? blend(c,accent,on) : c);
    if (d<120) for (let l=2.6; l<7.2; l+=1.2) r.edge(at(l,0),at(l,1.5),blend(INK,c,.75));
    if (d<60) r.edge(at(1.6,.75),at(7.4,.75),blend(INK,c,.75));
  }
  g.lamp(x,tall+.4,z-.6,g.glow('bell',1.4));
}
function arch(g) {
  const {r,z,c,d} = g, on = g.glow('reply',3), wide = 9.6, foot = 5.5, n = d<120 ? 10 : 5, deep = d<90 ? [1.8,0] : [0];
  for (const dz of deep) for (const inset of d<140 ? [0,1] : [0]) for (const side of [-1,1]) {
    // Two arcs meet in a point, each centered on the opposite foot.
    const rad = 2*wide-inset, pts = [[side*(wide-inset),0,z+dz]];
    for (let i=0; i<=n; ++i) { const t = i/n*Math.acos(wide/rad); pts.push([side*(rad*Math.cos(t)-wide),foot+rad*Math.sin(t)*.82,z+dz]); }
    r.path(pts,dz ? blend(INK,c,.5) : on>.3 ? blend(c,g.accent,on) : c);
  }
  if (d<140) for (const side of [-1,1]) for (let y=1; y<foot; y+=1.5) r.edge([side*wide,y,z],[side*(wide-1),y+.7,z],c);
  g.lamp(0,foot+13.6,z,on,1.2);
}
function gebet(k, put) {
  if (second(k)) { for (const [x,dz] of [[-12,0],[13,8],[-27,10],[28,3]]) if (luck(k,x)>.3) put(dz,g => mill(g,x,k+x)); return; }
  if (k%2===0) put(0,arch);
  if (k%4===1) put(0,g => mill(g,-15.5,k)); if (k%4===3) put(0,g => mill(g,15.5,k));
}
const lands = [draht,knurren,ungerade,gebet];
