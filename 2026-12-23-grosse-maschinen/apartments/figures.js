// The bodies. Each one is drawn from what its note is doing now:
//   t seconds since the stroke, u progress through the note (1 = its end),
//   v strength, tone 0..1, p place inside the part's own range,
//   i place on the part's scale of `of` pitches, n strokes so far,
//   lev and glow the live level against the part's own top, sec song time.
// c is the middle of the room and b its floor.
import {INK, dot, rect, line, oval, ovalRing, disc, ring, sprite, dither, frame} from './pixels.js';

const K = INK, TAU = Math.PI*2;
const fade = (t,tau) => Math.exp(-t/tau);
const mix = (a,b,x) => a+(b-a)*x;
const clamp = x => x<0 ? 0 : x>1 ? 1 : x;

// A vibrating string shows the two edges of its swing.
function string(xa, ya, xb, yb, amp, core, edge, harm = 1) {
  const dx = xb-xa, dy = yb-ya, n = Math.round(Math.max(Math.abs(dx),Math.abs(dy))), flat = Math.abs(dx)>=Math.abs(dy);
  for (let i=0; i<=n; ++i) {
    const u = i/n, o = Math.round(amp*Math.abs(Math.sin(Math.PI*harm*u))), x = xa+dx*u, y = ya+dy*u;
    if (o) { dot(flat ? x : x-o,flat ? y-o : y,edge); dot(flat ? x : x+o,flat ? y+o : y,edge); }
    if (o<2) dot(x,y,core);
  }
}
// Pressure leaving a struck body.
function waves(x, y, s, c, from, to, life, flat = 1) {
  if (s.t > life || s.calm) return;
  for (let k=0; k<2; ++k) {
    const u = s.t/life-k*.22;
    if (u<0 || u>1) continue;
    const r = mix(from,to,u), n = Math.ceil(3*r);
    for (let i=0; i<n; ++i) if (((i>>1)+k)%(u>.5 ? 3 : 2) === 0) dot(x+r*Math.cos(TAU*i/n),y+flat*r*Math.sin(TAU*i/n),c);
  }
}
function mallet(x, y, s, dir, c, reach = 9) {
  const back = clamp(s.t/.12), a = mix(.05,.85,back);
  const hx = x+dir*reach*2.1, hy = y-reach*1.2;
  const tx = hx-dir*Math.cos(a)*reach*2, ty = hy+Math.sin(1.2-a)*reach*1.25;
  line(hx,hy,tx,ty,K+4);
  disc(tx,ty,2,c);
}
function barrel(x, y, top, bottom, h, side, light, dark) {
  for (let j=0; j<h; ++j) {
    const r = Math.round(mix(top,bottom,j/h));
    rect(x-r,y+j,2*r+1,1,side);
    rect(x-r+1,y+j,Math.max(1,r>>2),1,light);
    rect(x+r-Math.max(1,r>>1),y+j,Math.max(1,r>>1)+1,1,dark);
  }
}

const F = {
  kick(s, c, b, w, h) {
    const r = Math.min(17,(w>>1)-3,(h-3)>>1), y = b-r-2, f = s.f, e = s.v*fade(s.t,.1);
    line(c-r+2,b-1,c-r-4,b,K+4); line(c+r-2,b-1,c+r+4,b,K+4);
    disc(c,y,r+1,K+0); disc(c,y,r,f+1); disc(c,y,r-2,K+1);
    disc(c,y,r-3,e>.45 ? f+3 : e>.12 ? K+5 : K+4);
    for (let j=3; j<r-3; ++j) { const q = Math.floor(Math.sqrt((r-3.5)*(r-3.5)-j*j)); dither(c-q,y+j,2*q+1,1,e>.45 ? f+2 : K+3,.35); }
    disc(c,y,r-3-Math.round((r-6)*clamp(s.t/.16)),e>.2 ? f+2 : K+4);
    ring(c,y,r-3,K+2);
    for (let i=0; i<8; ++i) dot(c+(r-.5)*Math.cos(TAU*(i+.5)/8),y+(r-.5)*Math.sin(TAU*(i+.5)/8),K+6);
    if (s.v > .5) waves(c,y,s,f+2,r+2,r+15,.22);
  },
  // Only what the room keeps of the kick.
  shadow(s, c, b, w, h) {
    const y = b-(h>>1)+1;
    for (let k=3; k>=0; --k) {
      const r = (6+k*5)*mix(.55,1.12,s.lev);
      disc(c,y,r,k===3 ? K+2 : k===2 ? K+1 : K+0);
    }
    if (s.lev > .55) ring(c,y,21*mix(.55,1.12,s.lev),s.f+1);
  },
  wire(s, c, b, w, h) {
    const half = Math.min(40,(w>>1)-4), f = s.f, y = b-Math.min(14,h-14), xa = c-half, xb = c+half, gx = xa+13, broke = s.broken>=0;
    const arch = broke ? 6 : Math.min(17,h-(b-y)-2);
    // Bow, with its bark on the back.
    for (let i=0; i<=2*half; ++i) {
      const u = i/(2*half), o = y-arch*Math.pow(Math.sin(Math.PI*u),.7);
      dot(xa+i,o,K+5); dot(xa+i,o-1,K+4); if (i%7===3) dot(xa+i,o-1,K+3);
    }
    const lift = broke ? 2 : 0;
    // Gourd, open toward the room.
    disc(gx,y+7+lift,7,K+0); disc(gx,y+7+lift,6,f+1); oval(gx-1,y+10+lift,3,2,K+0); rect(gx-3,y+3+lift,2,2,f+2);
    line(gx,y-10+lift,gx,y,K+3);
    const amp = 4.6*Math.pow(s.lev,1.3)*(s.t<.5 ? 1 : .6), high = s.tone>.5 && s.p>.5, buzz = s.tone<=.5, sx = gx+12;
    if (broke) {
      const t = s.broken*s.beat/4, curl = (x0,dir) => {
        let x = x0, yy = y, a = dir>0 ? .3 : Math.PI-.3;
        for (let i=0; i<half*.85; ++i) {
          a += dir*(.05+.11*i/half)+(s.calm ? 0 : Math.sin(t*26-i*.35)*.09*fade(t,.8));
          x += Math.cos(a); yy += Math.sin(a);
          dot(x,Math.min(yy,b-1),i%5===4 ? K+6 : f+2);
        }
      };
      curl(xa,1); curl(xb,-1);
    } else if (high || buzz) {
      string(xa,y,sx,y,0,f+2,f+1);
      string(sx,y,xb,y,buzz ? amp*.5 : amp,buzz ? f+1 : s.hot,f+2,buzz ? 3 : 1);
      if (buzz && s.t<.12) for (let i=0; i<5; ++i) dot(sx+3+i*3,y-3-(i*7+s.n)%4,K+6);
    } else string(xa,y,xb,y,amp*1.15,s.hot,f+2);
    // The stone, pressed or resting on the wire.
    rect(sx-1,y+(broke ? 11 : high ? 0 : buzz ? 1 : 5),4,3,s.t<.15 && (high || buzz) ? K+6 : K+4);
    if (!broke) {
      const k = clamp(s.t/.1), x = c+half*.35;
      line(x+7,b-1,x+mix(0,-6,k),y+mix(1,4,k),K+5);
    }
  },
  whip(s, c, b, w, h) {
    const f = s.f, top = b-h+4, tight = s.t>90;
    rect(c-1,top-2,3,2,K+4); rect(c-1,b-2,3,2,K+4);
    if (tight) {
      // Taut, and shaking harder as its only stroke gets near.
      string(c,top,c,b-2,s.calm ? 0 : 2.4*clamp(1-s.next/16),f+3,f+1,3);
      return;
    }
    const wild = fade(s.t,.7), free = (x,y,a,dir,n) => {
      for (let i=0; i<n; ++i) {
        a += dir*(.035+.004*i)*(1-.6*wild)+Math.sin(i*.33-s.t*(s.calm ? 0 : 31))*.24*wild;
        x += Math.cos(a); y += Math.sin(a);
        dot(x,Math.min(y,b-1),i%6===5 || s.t<.06 ? K+6 : f+2);
      }
    };
    free(c,top,1.57,1,Math.round(h*.8)); free(c,b-2,-1.57,1,Math.round(h*.7));
    waves(c,(top+b)>>1,s,f+3,4,w*.6,.45);
  },
  gate(s, c, b, w, h) {
    // One bar for each step of the cycle.
    const f = s.f, bars = s.cycle>1 && s.cycle<14 ? s.cycle : 4, tall = Math.min(h-8,32), gap = Math.min(12,Math.floor((w-16)/bars)), half = (bars*gap)>>1;
    const x0 = c-half, y0 = b-tall, on = ((s.pos%bars)+bars)%bars;
    rect(x0-2,y0-1,2,tall+1,K+3); rect(x0+bars*gap,y0-1,2,tall+1,K+3);
    rect(x0-2,y0-2,bars*gap+4,2,K+3); rect(x0,b-3,bars*gap,1,K+3);
    for (let i=0; i<bars; ++i) {
      const x = x0+i*gap+(gap>>1), hit = s.struck(i), t = hit.t, e = hit.v*fade(t,.16);
      string(x,y0+1,x,b-4,e*Math.min(3.6,gap*.42),e>.08 ? s.hot : s.plays(i) ? f+1 : K+3,f+2);
      if (s.plays(i)) { dot(x,y0-4,f+1); }
      if (i === on) { rect(x-1,y0-5,3,2,K+6); }
      if (e > .3) { const y = Math.round(mix(b-7,y0+5,hit.p)); rect(x-1,y,3,2,K+6); }
    }
  },
  strum(s, c, b, w) {
    const f = s.f, half = Math.min(34,(w>>1)-4), xa = c-half, xb = c+half, y = b-15;
    // Small box on the right, neck to the left.
    disc(xb-9,y+3,10,K+0); disc(xb-9,y+3,9,f+1); disc(xb-20,y+3,7,f+1); disc(xb-15,y+3,3,K+0);
    rect(xa,y-1,2*half-24,8,K+2); for (let i=1; i<6; ++i) rect(xa+i*7,y-1,1,8,K+3);
    rect(xa-3,y-2,4,10,K+3); rect(xb-5,y-1,2,9,K+5);
    const muted = s.tone<.4, up = s.n&1;
    for (let k=0; k<4; ++k) {
      const at = (up ? 3-k : k)*.007, t = s.t-at, a = t<0 ? 0 : s.v*fade(t,muted ? .03 : .2)*2.2;
      string(xa+1,y+2*k,xb-5,y+2*k,a,a>.2 ? s.hot : K+5,f+2);
    }
    const hy = up ? y+7-clamp(s.t/.06)*10 : y-3+clamp(s.t/.06)*10;
    if (s.t < .5) { rect(xb-17,hy,3,3,K+6); rect(xb-15,hy+1,5,5,K+4); }
    if (muted && s.t<.4) rect(xa+18,y-3,9,11,K+4);
  },
  hat(s, c, b) {
    const f = s.f, open = s.tone>.5, y = b-18, e = s.v*fade(s.t,open ? .28 : .05);
    rect(c,y-10,1,b-y+9,K+4); line(c-8,b-1,c,b-7,K+4); line(c+8,b-1,c,b-7,K+4); rect(c-5,b-2,11,1,K+3);
    // Closed plates touch. Open ones float apart and settle.
    const lift = open ? Math.round(5*clamp(1-s.t/.34)) : 0, rock = s.calm ? 0 : 2.4*e*Math.sin(s.t*55);
    const plate = (yy,up,tilt,edge) => {
      for (let i=-19; i<=19; ++i) {
        const n = Math.abs(i)<4 ? 3 : Math.abs(i)<12 ? 2 : 1, o = Math.round(tilt*i/19), top = up ? yy-n+1 : yy;
        rect(c+i,top+o,1,n,Math.abs(i)<12 && Math.abs(i)>3 ? f+2 : f+1);
        dot(c+i,(up ? yy-n+1 : yy+n-1)+o,edge);
      }
    };
    plate(y+1,false,0,f+1); plate(y-1-lift,true,rock,e>.3 ? K+6 : f+2);
    rect(c-1,y-6-lift,3,2,K+5);
    if (open && e>.1) for (const d of [-1,1]) for (let k=0; k<3; ++k) rect(c+d*(23+4*k),y-2-lift+(k-1)*2,2,1,k<2 ? f+2 : f+1);
    else if (e > .3) for (const d of [-1,1]) rect(c+d*23-1,y,3,1,f+2);
  },
  ride(s, c, b) {
    const f = s.f, y = b-17, e = s.v*fade(s.t,.35), rock = (s.calm ? 0 : .13*e*Math.sin(s.t*21))+.16;
    rect(c,y,1,b-y,K+4); line(c-8,b-1,c,b-7,K+4); line(c+8,b-1,c,b-7,K+4);
    for (let i=-23; i<=23; ++i) {
      const n = Math.round(5*Math.sqrt(1-i*i/540)), o = y-Math.round(rock*i);
      rect(c+i,o-n,1,2*n+1,Math.abs(i)%8<4 ? f+1 : f+2); dot(c+i,o-n,f+2); dot(c+i,o+n,e>.3 ? K+6 : f+3);
    }
    oval(c,y-1,5,2,f+2); rect(c-2,y-3,3,1,K+6);
    const k = clamp(s.t/.12); line(c+27,y-17-2*k,c+12,y-4-5*k,K+5); rect(c+11,y-5-5*k,2,2,K+6);
    if (s.v*fade(s.t,.12) > .2) waves(c,y,s,f+2,24,34,.3,.35);
  },
  // Grains cross the tube and hit its wall.
  shaker(s, c, b) {
    const f = s.f, y = b-15, swing = s.n&1 ? 1 : -1, go = clamp(s.t/.05), x = c+swing*Math.round(4*Math.sin(Math.PI*clamp(s.t/.16)));
    rect(x-20,y-8,41,17,K+0); rect(x-19,y-7,39,15,f+1); rect(x-19,y-7,39,2,f+2); rect(x-15,y-4,31,10,K+0);
    rect(x-20,y-8,4,17,f+2); rect(x+17,y-8,4,17,f+2); rect(x-20,y-8,4,2,f+3); rect(x+17,y-8,4,2,f+3);
    for (let i=0; i<13; ++i) {
      const r = (i*37%13)/13, side = mix(-swing,swing,Math.min(1,go*(.7+.5*r)));
      const hop = s.t>.05 && s.t<.2 ? Math.round(3*s.v*((i*5)%3)/2*(1-(s.t-.05)/.15)) : 0;
      rect(x+Math.round(side*(13-r*15)),y+4-2*(i%3)-hop,2,2,s.t<.14 ? K+6 : f+3);
    }
  },
  basket(s, c, b, w, h) {
    const f = s.f, tilt = (s.n&1 ? 1 : -1)*Math.round(3*Math.sin(Math.PI*clamp(s.t/.17))), top = b-Math.min(28,h-1), tall = b-top-8;
    for (let i=0; i<16; ++i) { const a = Math.PI*i/15; dot(c+tilt+6*Math.cos(a),top+5-7*Math.sin(a),f+2); }
    for (let j=0; j<tall; ++j) {
      const r = Math.round(4+10*Math.pow(j/(tall-1),.7)), x = c+Math.round(tilt*(1-j/(tall-1)));
      rect(x-r-1,top+6+j,2*r+3,1,K+0); rect(x-r,top+6+j,2*r+1,1,f+1);
      for (let i=-r+(j&2 ? 1 : 0); i<=r; i+=4) rect(x+i,top+6+j,2,1,j%4<2 ? f+2 : K+2);
    }
    rect(c-14,b-2,29,2,f+2);
    if (s.t < .16) for (let i=0; i<6; ++i) dot(c-12+i*5,b-4-Math.round(9*s.v*Math.sin(Math.PI*clamp(s.t/.16))*((i*3)%4+1)/4),K+6);
  },
  clap(s, c, b, w, h) {
    const f = s.f, apart = Math.round(10*clamp((s.t-.05)/.16)), y = b-(h>>1)-8, hit = s.t<.12;
    const hand = ['....22.22.....','.22.22.22.....','.22.22.22.22..','.22.22.22.22..','.22.22.22.22..','.22222222222..','.22222222222.2',
                  '.2222222222222','.122222222222.','.11222222222..','..1122222221..','...11222211...','....333333....','....333333....'];
    const inks = {1:f+1,2:hit ? f+3 : f+2,3:K+3};
    sprite(hand,c-14-apart,y,inks); sprite(hand,c+1+apart,y,inks,true);
    if (hit) for (let i=0; i<7; ++i) { const a = Math.PI*(1.08+.84*i/6); line(c+17*Math.cos(a),y+7+12*Math.sin(a),c+22*Math.cos(a),y+7+16*Math.sin(a),K+6); }
  },
  snare(s, c, b) {
    const f = s.f, y = b-14, e = s.v*fade(s.t,.07), sag = Math.round(2*e);
    line(c-9,b,c,y+9,K+3); line(c+9,b,c,y+9,K+3);
    rect(c-17,y-2,35,12,K+0); rect(c-16,y,33,9,f+1); for (let i=0; i<6; ++i) rect(c-14+i*6,y+1,1,7,f+2);
    rect(c-17,y-2+sag,35,2,e>.2 ? K+6 : K+5); rect(c-17,y+8,35,1,K+5);
    for (let i=0; i<11; ++i) dot(c-15+i*3,y+10+(s.t<.14 && !s.calm ? (i+Math.floor(s.t*60))&1 : 0),f+3);
    for (const d of [-1,1]) {
      const mine = (s.n&1 ? 1 : -1)===d, k = mine ? clamp(s.t/.13) : 1;
      line(c+d*20,y-13,c+d*3,y-3-9*k,K+5); rect(c+d*3-(d>0 ? 1 : 0),y-4-9*k,2,2,K+6);
    }
  },
  tamborim(s, c, b) {
    const f = s.f, y = b-14, strong = s.v>.4, e = s.v*fade(s.t,.06), turned = s.tone<.4 && strong;
    disc(c-3,y,12,K+0); disc(c-3,y,11,f+1); disc(c-3,y,9,strong && e>.25 ? K+6 : K+5); for (let j=2; j<9; ++j) { const q = Math.floor(Math.sqrt(76-j*j)); dither(c-3-q,y+j,2*q+1,1,K+4,.4); }
    for (let i=0; i<8; ++i) dot(c-3+10.5*Math.cos(TAU*i/8),y+10.5*Math.sin(TAU*i/8),K+6);
    // A finger mutes from behind on the soft strokes.
    if (!strong && s.t<.12) disc(c-6,y+3,3,f+2);
    const k = strong ? clamp(s.t/.09) : 1, a = mix(0,.9,k), x = c+22, yy = y+(turned ? 12 : -10);
    for (const o of [-2,0,2]) line(x,yy,x-20*Math.cos(a)+o*.2,yy+(turned ? -1 : 1)*(12-16*Math.sin(a)*.9)+o,K+4+(o===0));
    rect(x-1,yy-1,5,3,f+2);
  },
  surdo(s, c, b, w, room) {
    const f = s.f, r = Math.min(s.register<34 ? 21 : s.register<42 ? 17 : 14,(w>>1)-5), h = Math.min(Math.round(r*1.05),room-7), y = b-h-2, e = s.v*fade(s.t,.22), muted = s.tone<.3;
    rect(c-r,b-2,3,2,K+3); rect(c+r-2,b-2,3,2,K+3);
    barrel(c,y,r,r,h,f+1,f+2,f+0); oval(c,b-2,r,1,K+3);
    for (let i=-r+3; i<r; i+=6) line(c+i,y+4,c+i,b-3,K+3);
    rect(c-r-1,y+3,2*r+3,1,K+5);
    oval(c,y,r+1,4,K+0); oval(c,y,r,3,e>.4 ? f+3 : K+5);
    if (e>.08) { const q = clamp(s.t/.25); ovalRing(c,y,r*mix(.2,.9,q),3*mix(.2,.9,q),e>.4 ? f+2 : K+3); }
    if (muted) { rect(c-r+2,y-3,9,4,K+4); rect(c-r-2,y-4,6,4,K+4); }
    mallet(c+2,y-1,s,1,K+6,10);
    if (!muted && s.v>.4) waves(c,y+2,s,f+2,r+2,r+14,.4,.5);
  },
  conga(s, c, b, w, h) {
    const f = s.f, of = Math.min(3,Math.max(2,s.of)), which = Math.min(of-1,Math.floor(s.i*of/Math.max(1,s.of))), slap = s.tone<.4;
    const step = Math.min(21,Math.floor((w-6)/of));
    for (let k=0; k<of; ++k) {
      const x = c+Math.round((k-(of-1)/2)*step), r = Math.min(9-k,(step>>1)-1), tall = Math.min(25,h-4)-3*k, y = b-tall, hit = k===which, e = hit ? s.v*fade(s.t,.12) : 0;
      barrel(x,y,r,r-3,tall,f+1,f+2,f+0); rect(x-r,y+5,2*r+1,1,K+5); rect(x-r+1,y+12,2*r-1,1,K+3);
      oval(x,y,r,2,K+0); oval(x,y,r-1,1,e>.3 ? K+6 : e>.08 ? f+3 : K+5);
      if (hit && s.t<.16) { const u = s.t/.16, hy = y-3-Math.round(9*u); rect(x-3+(slap ? 4 : 0),hy,7,2,K+5); rect(x-1+(slap ? 4 : 0),hy-2,6,2,K+4); }
      if (hit && s.v>.4) waves(x,y,s,f+2,r+1,r+9,.24,.45);
    }
  },
  pipes(s, c, b, w, h) {
    const f = s.f, of = Math.min(7,Math.max(3,s.of)), gap = Math.min(11,Math.floor((w-8)/of)), top = b-h+3;
    rect(c-(of*gap>>1)-3,top,of*gap+6,2,K+4);
    for (let k=0; k<of; ++k) {
      const x = c+Math.round((k-(of-1)/2)*gap), n = Math.round(mix(h-10,(h-10)*.5,k/(of-1))), hit = k===s.i, e = hit ? s.v*fade(s.t,.16) : 0;
      const o = s.calm ? 0 : Math.round(2.4*e*Math.sin(s.t*38));
      line(x,top+2,x+o*.3,top+4,K+3);
      rect(x-2+o,top+4,5,n,K+0); rect(x-1+o,top+4,3,n,e>.35 ? K+6 : e>.06 ? f+3 : f+1); rect(x-1+o,top+4,1,n,e>.06 ? K+6 : f+2);
      if (e>.3) { rect(x-5,top+n,2,1,f+2); rect(x+4,top+n,2,1,f+2); }
    }
  },
  agogo(s, c, b, w, h) {
    // Bells hang from one bent rod, the lowest one largest.
    const f = s.f, of = Math.min(3,Math.max(2,s.of)), top = b-h+4, step = Math.min(of>2 ? 18 : 24,Math.floor((w-22)/(of-1))), x0 = c-((of-1)*step>>1);
    for (let i=0; i<=(of-1)*step; ++i) rect(x0+i,top+Math.round(3*Math.pow(2*i/((of-1)*step)-1,2)),1,2,K+4);
    for (let k=0; k<of; ++k) {
      const hit = Math.min(of-1,s.i)===k, e = hit ? s.v*fade(s.t,.2) : 0, tall = 23-4*k, wide = Math.min(9,step*.5)-1.6*k, o = s.calm ? 0 : 2*e*Math.sin(s.t*45), y = top+4;
      for (let j=0; j<tall; ++j) {
        const q = Math.round(1+wide*Math.pow(j/tall,1.25)), x = x0+k*step+Math.round(o*j/tall);
        rect(x-q-1,y+j,2*q+3,1,K+0); rect(x-q,y+j,2*q+1,1,e>.4 ? f+3 : f+1); rect(x-q,y+j,Math.max(1,q>>1),1,e>.1 ? K+6 : f+2);
      }
      const x = x0+k*step+Math.round(o), q = Math.round(1+wide);
      rect(x-q-1,y+tall,2*q+3,2,e>.1 ? K+6 : f+2); rect(x-q+1,y+tall,2*q-1,1,K+0);
      if (hit) waves(x,y+tall-2,s,f+2,q+3,q+13,.3,.7);
    }
  },
  glass(s, c, b, w, h) {
    const f = s.f, e = s.v*fade(s.t,.7), deep = Math.min(24,h-8), top = b-deep-5, fill = Math.round(mix(deep*.62,deep*.33,s.p)), y = b-7-fill;
    for (let j=0; j<deep; ++j) { const r = Math.round(9-3*j/deep); rect(c-r,top+j,1,1,f+2); rect(c+r,top+j,1,1,f+2); if (top+j>=y) rect(c-r+1,top+j,2*r-1,1,f+1); }
    rect(c-6,b-5,13,2,f+2); rect(c-7,b-3,15,1,f+1);
    ovalRing(c,top,9,2,e>.4 ? K+6 : f+2);
    // The surface keeps shaking as long as the glass rings.
    for (let i=-6; i<=6; ++i) dot(c+i,y+(s.calm ? 0 : Math.round(1.9*e*Math.sin(i*1.6+s.sec*24))),K+6);
    rect(c-6,top+4,1,12,K+6);
    for (let k=0; k<3; ++k) {
      const u = s.t/1.1-k*.16;
      if (u>0 && u<1 && !s.calm) { const r = 11+u*26; ovalRing(c,top+1,r,r*.32,u<.35 ? K+6 : u<.7 ? f+2 : f+1); }
    }
    if (s.calm && e>.3) ovalRing(c,top+1,15,5,f+2);
  },
  clave(s, c, b) {
    const f = s.f, k = clamp(s.t/.1), y = b-13, o = Math.round(6*k);
    for (let i=0; i<4; ++i) { line(c-20,y+7+i,c+16,y-3+i,i===0 ? f+3 : i===3 ? f+0 : f+1); }
    for (let i=0; i<4; ++i) { line(c-6+o*.4,y-14-o+i,c+21,y+5-o*1.2+i,i===0 ? K+6 : i===3 ? f+1 : f+2); }
    if (s.t < .07) for (let i=0; i<4; ++i) { const a = -2.4+i*.55; line(c+8+6*Math.cos(a),y-4+6*Math.sin(a),c+8+10*Math.cos(a),y-4+10*Math.sin(a),K+6); }
  },
  rail(s, c, b, w, h) {
    // A length of rail hung on two ropes.
    const f = s.f, half = Math.min(28,(w>>1)-5), e = s.v*fade(s.t,.15), o = s.calm ? 0 : Math.round(1.7*e*Math.sin(s.t*50)), y = b-15+o;
    line(c-half+6,b-h,c-half+6,y,K+3); line(c+half-6,b-h,c+half-6,y,K+3);
    rect(c-half,y-1,2*half+1,4,e>.45 ? K+6 : f+2); rect(c-half,y+3,2*half+1,4,f+1); rect(c-half,y+7,2*half+1,3,e>.2 ? f+3 : f+2); rect(c-half,y+4,2*half+1,1,K+1);
    const x = c-half+5+Math.round((2*half-10)*s.p), k = clamp(s.t/.12);
    line(x+1,y-4-6*k,x+13,y-14-3*k,K+4); rect(x-2,y-6-7*k,5,5,K+5);
    if (s.t<.09) for (let i=0; i<5; ++i) { const a = Math.PI+(i+.5)*Math.PI/5, r = 4+s.t*110; dot(x+r*Math.cos(a),y-1+r*Math.sin(a)*.8,K+6); }
  },
  slabs(s, c, b) {
    // Two slabs hinged on a board. They fly open and slap shut.
    const f = s.f, open = Math.sin(Math.PI*clamp(s.t/.2)), y = b-15, e = s.v*fade(s.t,.05);
    rect(c-4,y-13,9,27,K+0); rect(c-3,y-12,7,25,f+2); rect(c-3,y-12,2,25,f+3); rect(c-1,b-4,3,4,f+1);
    for (const d of [-1,1]) {
      const a = open*.8*(.5+.5*s.v);
      for (let i=0; i<20; ++i) {
        const x = c+d*(5+Math.sin(a)*i), yy = y+10-Math.cos(a)*i;
        rect(d>0 ? x : x-4,yy,5,2,i%6<1 ? K+2 : f+1); dot(d>0 ? x+4 : x-4,yy,f+0);
      }
      rect(c+d*6-1,y+9,3,2,K+5);
    }
    if (e > .4) for (const d of [-1,1]) for (let i=0; i<3; ++i) line(c+d*13,y-8+i*7,c+d*18,y-10+i*8,K+6);
  },
  cuica(s, c, b) {
    const f = s.f, on = s.u<1.2, u = clamp(s.u), rise = s.tone>.5, g = rise ? Math.pow(u,.6) : 1-Math.pow(u,.6), y = b-15, xl = c-23;
    // The shell is cut open to show the stick inside.
    rect(xl,y-11,25,23,K+0); rect(xl+1,y-10,23,21,f+1); rect(xl+3,y-6,21,13,K+1); rect(xl+1,y-10,23,1,f+2);
    for (let i=0; i<3; ++i) rect(xl+5+i*7,y-10,1,3,K+5);
    const bulge = on ? Math.round(1+4*g*s.v) : 0, shake = on && !s.calm ? Math.floor(s.sec*40)&1 : 0;
    for (let j=-10; j<=10; ++j) { const q = Math.round((bulge+shake*.8)*(1-j*j/121)); rect(xl-q-1,y+j,2,1,on ? K+6 : K+5); }
    line(xl,y,c+22,y,K+5); line(xl,y+1,c+22,y+1,K+4);
    // The wet cloth pulls along the stick for as long as the note lasts.
    const x = Math.round(c-14+(on ? 26*(rise ? u : 1-u) : 12));
    rect(x-3,y-4,7,9,K+0); rect(x-2,y-3,5,7,f+2); rect(x-2,y-3,5,2,on ? K+6 : f+3); line(x+2,y+3,x+9,y+11,f+2,3);
    if (on) for (let k=0; k<3; ++k) { const r = 4+k*4, dy = -Math.round(12*g)+4; line(xl-6-r,y+dy-r*.5,xl-7-r,y+dy+r*.5,k<2 ? f+2 : f+1); }
  },
  growl(s, c, b, w, h) {
    // A skin too large for the room. It opens as the stick climbs.
    const f = s.f, on = s.u<1.15, arc = on ? Math.sin(Math.PI*Math.pow(Math.min(1,s.u/1.1),.8)) : 0, open = arc*(.35+.65*s.tone)*s.v;
    const r = Math.min(20,(h>>1)-1), y = b-r-1, jag = on && !s.calm ? Math.floor(s.sec*34)&1 : 0;
    disc(c,y,r+1,K+0); disc(c,y,r,f+0); ring(c,y,r-1,f+1);
    const rows = [[-13,-4],[-9,-11],[-1,-14],[8,-11],[13,-3],[-14,5],[14,6],[-5,-8],[5,-7],[-9,0],[9,1]];
    for (const [dx,dy] of rows) {
      const q = 1+.22*open, x = c+dx*q*r/19+(jag && open>.3 ? 1 : 0), yy = y+dy*q*r/19;
      dot(x-1,yy,f+2); dot(x+1,yy-1,f+2); dot(x+1,yy+1,f+2); dot(x,yy,K+0); if (open>.4) dot(x-1,yy+1,f+2);
    }
    // Two lugs catch the light.
    const lid = Math.round(2.4*open);
    for (const d of [-1,1]) { rect(c+d*7-2,y-3-(lid>>1),4,1+lid,on ? K+6 : f+1); if (lid>1) dot(c+d*7-(d>0),y-3,K+0); }
    const mw = Math.round(5+7*open), mh = Math.round(1+8*open);
    oval(c,y+8,mw,Math.max(1,mh>>1),K+0);
    if (open > .15) {
      for (let i=-mw+2; i<mw-1; i+=3) { const t = Math.round((mh>>1)*Math.sqrt(1-(i*i)/(mw*mw))); dot(c+i,y+8-t+jag,K+6); if (open>.4) dot(c+i+1,y+8+t-1,K+5); }
    }
    line(c,y+8,c+Math.round(3*arc),b,K+5,2);
    if (on) for (let k=0; k<3; ++k) if (open > .2+.2*k) for (const d of [-1,1])
      for (let j=-6-3*k; j<=6+3*k; ++j) dot(c+d*(r+4+4*k+((j+jag+20)&1)),y+j,k ? f+1 : f+2);
  },
  creak(s, c, b, w, h) {
    // A door ajar, moving on a dry hinge.
    const f = s.f, on = s.u<1, a = on ? .25+.55*Math.sin(Math.PI*Math.pow(s.u,.7)*.5) : .8, tall = h-6, half = 13;
    frame(c-half,b-tall,2*half,tall,K+4); rect(c-half+1,b-tall+1,2*half-2,tall-1,K+0);
    const dw = Math.round((2*half-3)*(1-a*.8));
    for (let i=0; i<dw; ++i) { const o = Math.round(i*a*.25); rect(c-half+1+i,b-tall+1+o,1,tall-1-o,i%6===5 ? f+0 : f+1); }
    dot(c-half+dw-1,b-(tall>>1),K+6);
    for (const y of [b-tall+5,b-7]) rect(c-half-1,y,3,3,on && Math.floor(s.sec*28)&1 ? K+6 : K+5);
  },
  throat(s, c, b, w, h) {
    // Vowels in the order of the tone: u o a e i.
    const shapes = [[6,5,1],[10,10,.8],[17,13,.3],[20,7,.1],[22,4,0]];
    const at = clamp(s.tone)*3.999, k = Math.floor(at), x = at-k, pick = j => mix(shapes[k][j],shapes[k+1][j],x);
    const on = s.u<1, e = on ? clamp(s.t/.05) : Math.max(0,1-(s.u-1)*3), f = s.f, y = b-(h>>1)+1;
    const mw = Math.round(mix(13,pick(0),e)), mh = Math.round(pick(1)*e*mix(.75,1,s.v)), round = pick(2);
    const wide = mw+Math.round(mix(4,6,round)), upper = mix(5,6,round), lower = mix(6,7,round);
    for (let i=-wide-1; i<=wide+1; ++i) {
      const q = Math.max(0,1-i*i/((wide+.5)*(wide+.5))), o = Math.abs(i)<=mw ? mh/2*Math.sqrt(1-i*i/((mw+.5)*(mw+.5))) : 0;
      const top = Math.round(y-o-upper*Math.pow(q,.8)*(1-.38*Math.exp(-i*i/9))), bottom = Math.round(y+o+lower*Math.pow(q,.6)), gap = Math.round(o);
      rect(c+i,top-1,1,bottom-top+3,K+0);
      if (Math.abs(i) > wide) continue;
      rect(c+i,top,1,y-gap-top,f+1); rect(c+i,y+gap,1,Math.max(1,bottom-y-gap),f+2);
      if (Math.abs(i)<wide*.45 && Math.abs(i)>1) dot(c+i,top,f+2);
      if (gap) rect(c+i,y-gap,1,2*gap,K+0); else dot(c+i,y,K+0);
      if (round<.6 && gap>1 && Math.abs(i)<mw*.75) rect(c+i,y-gap,1,mh>8 ? 3 : 2,Math.abs(i)%5===0 ? K+5 : K+6);
      if (mh>7 && Math.abs(i)<mw*.5) rect(c+i,y+gap-3,1,3,f+1);
    }
    rect(c-Math.round(wide*.3),y+Math.round(mh/2)+3,Math.round(wide*.6),1,f+3);
    // The cords, below, tremble while the voice sounds.
    const cy = b-3;
    for (const d of [-1,1]) for (let i=0; i<13; ++i) {
      const o = on && !s.calm ? Math.round(1.6*Math.sin(Math.PI*i/12)*Math.sin(s.sec*52*(d>0 ? 1 : .97))) : 0;
      dot(c-6+i,cy+d+o,on ? f+3 : f+1);
    }
    if (on && s.v>.4) for (let k=0; k<2; ++k) for (const d of [-1,1]) for (let j=-3-3*k; j<=3+3*k; ++j) dot(c+d*(wide+5+4*k-Math.abs(j)*.4),y+j,k ? f+1 : f+2);
  },
  cone(s, c, b, w, h) {
    const f = s.f, half = Math.min(19,(h>>1)), y = b-half, push = Math.round(4*s.lev);
    rect(c-half-1,b-2*half,2*half+3,2*half,K+0); rect(c-half,b-2*half+1,2*half+1,2*half-1,K+2); rect(c-half,b-2*half+1,2*half+1,1,K+3);
    const r = half-3;
    disc(c,y+1,r,K+1); disc(c,y+1,r-1,f+1); disc(c,y+1,r-3,s.lev>.6 ? f+2 : f+1); ring(c,y+1,r-2,f+0);
    disc(c,y+1,r-6,f+0); disc(c,y+1,3+push,s.lev>.75 ? f+3 : f+2); dot(c-2,y,K+6);
    for (const [dx,dy] of [[-1,-1],[1,-1],[-1,1],[1,1]]) dot(c+dx*(half-2),y+dy*(half-2)+1,K+4);
    if (s.lev>.5 && !s.calm) waves(c,y,{...s,t:s.t%.5},f+1,half+4,half+16,.35);
  },
  trunk(s, c, b, w) {
    // One thick string along a trunk. The bridge moves with the pitch.
    const f = s.f, half = Math.min(42,(w>>1)-4), y = b-18, on = s.u<1, a = 7*Math.pow(s.lev,1.2)*(on ? 1 : .5), stop = c-half+6+Math.round(s.p*half*.55);
    rect(c-half,b-10,2*half,10,K+0); rect(c-half,b-9,2*half,8,f+1); rect(c-half,b-9,2*half,1,f+2); rect(c-half,b-2,2*half,2,f+0);
    for (let i=0; i<2*half; i+=9) { rect(c-half+i,b-7+(i%2)*2,5,1,f+0); rect(c-half+i+4,b-4,4,1,f+0); }
    oval(c+half,b-5,3,5,f+2); ovalRing(c+half,b-5,1,2,f+0);
    rect(c-half+2,y-3,3,12,K+4); rect(c+half-5,y-3,3,12,K+4);
    string(c-half+4,y,stop,y,0,K+5,K+4); string(c-half+4,y+1,stop,y+1,0,K+4,K+3);
    string(stop,y,c+half-5,y,a,s.hot,f+2); string(stop,y+1,c+half-5,y+1,a,f+3,f+2);
    if (a > 2) string(stop,y,c+half-5,y,a*.45,f+3,f+1,2);
    rect(stop-1,y-2,3,11,s.t<.12 ? K+6 : K+5);
    if (s.v*fade(s.t,.06) > .3) waves(stop+(c+half-stop)*.5,y,s,f+2,10,30,.25,.5);
  },
  tube(s, c, b, w, h) {
    // The wave itself, bent by its second operator, on an old set.
    const f = s.f, half = 21, tall = Math.min(30,h-1), top = b-tall, index = (1+5*s.tone)*(.2+.8*fade(s.t,.07)), a = 8*s.lev;
    rect(c-half-1,top,2*half+3,tall-2,K+0); rect(c-half,top+1,2*half+1,tall-4,K+2); rect(c-half,top+1,2*half+1,1,K+3);
    rect(c-half+2,top+3,32,tall-9,K+0); rect(c-half+3,top+2,30,tall-7,K+0); dither(c-half+3,top+3,30,tall-9,f+0,.25+.6*s.glow);
    let last = null;
    for (let i=0; i<30; ++i) {
      const q = TAU*i/15, y = top+(tall>>1)-2-Math.round(a*Math.sin(q+index*Math.sin(q)));
      if (last !== null) line(c-half+3+i,last,c-half+3+i,y,f+2);
      dot(c-half+3+i,y,s.lev>.4 ? f+3 : f+2); last = y;
    }
    disc(c+half-4,top+7,2,K+4); dot(c+half-4+Math.round(1.5*Math.cos(3+4*s.tone)),top+7+Math.round(1.5*Math.sin(3+4*s.tone)),K+6);
    disc(c+half-4,top+14,2,K+4); for (let y=top+19; y<b-5; y+=2) rect(c+half-6,y,5,1,K+0);
    line(c-3,top,c-12,top-7,K+4); line(c+3,top,c+10,top-6,K+4); rect(c-14,b-2,3,2,K+3); rect(c+12,b-2,3,2,K+3);
  },
  radio(s, c, b) {
    // The needle finds the pitch and the grille moves with the level.
    const f = s.f, half = 23, top = b-23;
    rect(c-half-1,top-1,2*half+3,23,K+0); rect(c-half,top,2*half+1,21,f+1); rect(c-half,top,2*half+1,1,f+2);
    rect(c-half+3,top+3,23,15,K+0);
    for (let j=0; j<7; ++j) { const n = Math.round(21*clamp(s.lev*(1.25-.11*Math.abs(j-3)*2))); rect(c-half+4,top+4+2*j,21,1,f+0); rect(c-half+4+((21-n)>>1),top+4+2*j,n,1,s.lev>.7 ? f+3 : f+2); }
    rect(c+4,top+3,17,6,K+6); for (let i=0; i<6; ++i) rect(c+5+3*i,top+3,1,i%2 ? 1 : 2,K+3);
    rect(c+5+Math.round(14*s.p),top+3,1,6,K+0); rect(c+6+Math.round(14*s.p),top+4,1,5,f+2);
    disc(c+8,top+14,3,K+1); disc(c+17,top+14,3,K+1); dot(c+8+2*Math.cos(4*s.tone+3),top+14+2*Math.sin(4*s.tone+3),K+6); dot(c+17+2*Math.cos(4*s.v+3),top+14+2*Math.sin(4*s.v+3),K+6);
    line(c+half-2,top-1,c+half-14,top-11,K+5); rect(c-half+1,b-2,4,2,K+2); rect(c+half-5,b-2,4,2,K+2);
  },
  // A copy of another part, burnt in a valve.
  valve(s, c, b, w, room) {
    const f = s.f, q = s.lev, most = Math.min(20,room-11);
    rect(c-21,b-9,43,9,K+0); rect(c-20,b-8,41,7,K+2); rect(c-20,b-8,41,1,K+3); for (let i=0; i<4; ++i) rect(c-17+i*4,b-5,2,2,K+4);
    disc(c+13,b-4,2,K+4); dot(c+13+1.5*Math.cos(3+4*q),b-4+1.5*Math.sin(3+4*q),K+6);
    for (const [dx,r,h] of [[-11,5,most],[3,5,most],[14,3,Math.round(most*.65)]]) {
      const x = c+dx, top = b-9-h;
      dither(x-r-2,top-1,2*r+5,h+1,f+1,q*.6);
      oval(x,top+r,r,r,f+0); rect(x-r,top+r,2*r+1,h-r,f+0);
      rect(x-r,top+r,1,h-r,f+1); rect(x+r,top+r,1,h-r,f+1); ovalRing(x,top+r,r,r,f+1); rect(x-1,top-1,3,1,K+4);
      rect(x-r+2,b-9-Math.round((h-r)*.9),2*r-3,Math.round((h-r)*.8),K+2);
      const hot = Math.round((h-r-1)*q);
      rect(x-1,b-10-hot,3,hot,q>.7 ? K+6 : f+3); if (q>.35) rect(x,b-10-hot-1,1,1,f+3); rect(x-r+1,top+r,1,h-r-4,f+2);
    }
  },
  fridge(s, c, b, w, h) {
    // It hums in the kitchen all night.
    const f = s.f, tall = Math.min(h-2,36), o = s.lev>.45 && !s.calm ? Math.floor(s.sec*25)&1 : 0, x = c-11+o, top = b-tall;
    rect(x-1,top-1,25,tall,K+0); rect(x,top,23,tall-3,f+1); rect(x,top,23,2,f+2); rect(x+1,top+2,2,tall-6,f+2); rect(x,top+Math.round(tall*.33),23,1,K+0);
    rect(x+19,top+5,1,5,K+5); rect(x+19,top+Math.round(tall*.33)+4,1,8,K+5); rect(x+2,b-3,4,3,K+3); rect(x+17,b-3,4,3,K+3);
    rect(x+7,top+4,6,2,s.lev>.3 ? K+6 : K+3);
    const n = Math.round(4*s.lev);
    for (let k=0; k<n; ++k) for (const d of [-1,1]) for (let j=0; j<9+4*k; ++j) {
      const y = top+tall*.55-(9+4*k)/2+j;
      dot(c+d*(17+5*k)+(s.calm ? 0 : Math.round(1.3*Math.sin(j*.9+s.sec*9*d))),y,k<2 ? f+2 : f+1);
    }
  },
  organ(s, c, b, w, h) {
    // The bellows open with the level.
    const f = s.f, n = 7, open = Math.round(mix(9,h-12,s.lev)), top = b-open-5;
    rect(c-19,b-5,39,5,K+0); rect(c-18,b-4,37,3,f+1);
    for (let j=0; j<open; ++j) { const q = Math.abs(((j*n*2/open)%2)-1), r = Math.round(13+4*q); rect(c-r,top+j,2*r+1,1,q>.6 ? f+2 : q>.25 ? f+1 : f+0); }
    rect(c-19,top-4,39,5,K+0); rect(c-18,top-3,37,3,f+2); rect(c-5,top-6,11,2,K+4);
    if (s.lev > .5) for (let k=0; k<3; ++k) for (const d of [-1,1]) rect(c+d*(23+3*k),b-14-4*k,1,6+3*k,f+1);
  },
  curtain(s, c, b, w, h) {
    // Nobody is home. The wind comes in with the breath.
    const f = s.f, q = s.lev, top = b-h+3, tall = h-7, half = Math.min(30,(w>>1)-3);
    rect(c-half-2,top-2,2*half+5,1,K+5);
    frame(c-13,top+3,27,tall-6,K+3); rect(c,top+3,1,tall-6,K+3); rect(c-12,top+4,12,tall-8,K+0); rect(c+1,top+4,12,tall-8,K+0);
    for (const d of [-1,1]) for (let i=0; i<half-5; ++i) {
      const x0 = c+d*(half-i), u = i/(half-5);
      for (let j=0; j<tall; ++j) {
        const v = j/tall, lift = q*v*v, blow = Math.sin(3.2*v+u*2-(s.calm ? 0 : s.sec*2.2)+(d>0 ? 1 : 0));
        const x = x0-d*Math.round(lift*(10+9*u)+3*q*v*blow), y = top+j-Math.round(lift*u*9);
        const fold = Math.sin(i*1.05+blow*q*1.5);
        dot(x,y,fold>.55 ? f+3 : fold>-.35 ? f+2 : f+1);
      }
    }
  },
  pair(s, c, b, w, h) {
    // Two tubes, slightly apart in tune.
    const f = s.f, half = Math.min(30,(w>>1)-4);
    for (const d of [0,1]) {
      const y = b-(h>>1)-6+d*12, a = clamp(s.lev*(1+.25*Math.sin(s.sec*(3+d*.7)))), n = Math.round(half*a);
      rect(c-half-3,y-2,4,6,K+4); rect(c+half,y-2,4,6,K+4); rect(c-half,y-1,2*half,4,f+0); rect(c-n,y-1,2*n,4,f+1); rect(c-n,y,2*n,2,a>.6 ? f+3 : f+2);
    }
  },
  stab(s, c, b) {
    const f = s.f, e = s.v*fade(s.t,.2);
    for (let k=0; k<4; ++k) { const x = c-21+14*k, y = b-13-3*k; line(x,b-1,x,y+5,K+3); disc(x,y,5,K+0); disc(x,y,4,e>.5 ? f+3 : e>.15 ? f+2 : f+1); dot(x-1,y-2,K+6); if (e>.5) ring(x,y,7,f+2); }
  },
  keys(s, c, b) {
    const f = s.f, on = s.u<1.5;
    rect(c-25,b-18,51,18,K+0);
    for (let k=0; k<8; ++k) { const down = on && Math.round(s.p*7)===k; rect(c-24+6*k,b-17+(down ? 2 : 0),5,15,down ? f+3 : K+5); }
    for (const k of [1,2,4,5,6]) rect(c-26+6*k,b-17,3,8,K+1);
  },
};

export const draw = (name, s, c, b, w, h) => (F[name] || F.valve)(s,c,b,w,h);
