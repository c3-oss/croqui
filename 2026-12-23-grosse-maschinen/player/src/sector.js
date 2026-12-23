// The air traffic. Every part of a track is an aircraft in a sector 128 units
// wide: high parts fly in the north, pan leans a part to its side, and each
// one flies a holding pattern. A part arrives from the border when it enters
// the music and leaves the same way.
import {clamp, ease, last} from '../../apartments/score.js';

const TAU = 2*Math.PI, ARRIVE = 24, LEAVE = 36; // sixteenths
const luck = (k,salt) => { const n = Math.sin(k*127.1+salt*311.7)*43758.5453; return n-Math.floor(n); };

// Gives every part of a track its place, once.
export function assign(channels) {
  const n = channels.length;
  channels.forEach((c,i) => {
    // Cymbals circle fast, basses slowly, and what only breathes hardly moves.
    const odd = c.cycle>2 && c.cycle%2, period = !c.count ? 720 : c.blip==='tick' ? 56 : c.register<48 ? 288 : c.blip==='plus' ? 104 : 168, x = ((i*.618+.2)%1-.5)*78, y = 46-92*i/(n-1);
    c.home = {x,y,rx:8+7*luck(i,1),ry:5+5*luck(i,2),turn:i&1 ? -1 : 1,phase:luck(i,3),period:odd ? 16*c.cycle : period,tick:!c.count ? 4 : c.blip==='tick' ? .5 : c.register<48 ? 2 : 1};
    const a = Math.atan2(x,y)+.5*(luck(i,4)-.5);
    c.home.gate = {x:clamp(100*Math.sin(a),-70,70),y:clamp(100*Math.cos(a),-70,70)};
    c.squawk = String((c.count*7+i*1111)%7778).padStart(4,'0').replace(/[89]/g,'7');
  });
}

function pattern(c, s) {
  const h = c.home, a = TAU*h.turn*(s/h.period+h.phase), at = clamp(s/16,0,c.pan.length-1.001), b = Math.floor(at);
  const pan = c.pan.length ? c.pan[b]+((c.pan[b+1] ?? c.pan[b])-c.pan[b])*ease(at-b) : 0;
  return {x:clamp(h.x+.42*pan+h.rx*Math.sin(a),-60,60),y:clamp(h.y+h.ry*Math.cos(a),-58,58)};
}
// Where a part is, or null when it is outside the sector.
export function position(c, s) {
  for (const [a,b] of c.spans) {
    if (s < a-.3) return null;
    if (s >= b+LEAVE) continue;
    const p = pattern(c,s), g = c.home.gate, k = s<b ? 1-ease((s-a)/ARRIVE) : ease((s-b)/LEAVE)**1.5;
    return {x:p.x+(g.x-p.x)*k,y:p.y+(g.y-p.y)*k,state:s>=b ? 'out' : s-a<ARRIVE ? 'in' : 'here',since:s-a};
  }
  return null;
}
export function track(c, s, back = 20, every = 2) {
  const out = [];
  // Whole steps stay put on the screen while the aircraft moves on.
  for (let n=Math.floor(s/every)*every, k=0; k<back; ++k, n-=every) { const p = position(c,n); if (!p) break; out.unshift({x:Math.round(p.x),y:Math.round(p.y)}); }
  return out;
}

// Strokes in the sixteenths before s.
export function rate(c, s, span = 16) {
  if (!c.count) return 0;
  let n = 0;
  for (let i=last(c,s); i>=0 && c.at[i]>s-span; --i) ++n;
  return n;
}
