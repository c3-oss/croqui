// The house. Every part lives in a room: high parts upstairs, and from left to
// right by their place in the stereo image. Notes come up the cables and reach
// the window when they sound.
import {W, pix, INK, SKY, LAMP, WALL, PAINT, BAYER, clip, unclip, originX, dot, rect, line, dither, shade, frame} from './pixels.js';
import {bigText, bigWidth} from './font.js';
import {draw} from './figures.js';
import {last, openness, presence, sense, clamp} from './score.js';

const K = INK, PACE = 5; // pixels of cable per sixteenth
const OPEN = -128;

export function drawSky(e, top, bottom) {
  for (let y=top; y<bottom; ++y) for (let x=0; x<W; ++x) {
    const v = (11+38*e+30*(y-top)/(bottom-top)+(BAYER[(y&3)<<2|x&3]>>1))>>4;
    pix[y*W+x] = SKY+(v>5 ? 5 : v);
  }
}

export class House {
  constructor(session, w, top, bottom, rowY) {
    Object.assign(this,{session,w,top,bottom,h:bottom-top});
    this.wide = w>400;
    this.x0 = this.wide ? 96 : 50; this.x1 = w-(this.wide ? 24 : 6);
    this.roof = top+23; this.ground = bottom-4;
    this.paint = PAINT[(session.number-1)%PAINT.length];
    this.settle();
    this.build();
    this.wire(rowY);
  }

  settle() {
    const all = this.session.channels, n = all.length, floors = n>8 ? 3 : n>3 ? 2 : 1;
    const top = floors===1 ? n : Math.round(n*(floors===3 ? .39 : .55)), mid = floors===3 ? Math.round((n-top)*.53) : n-top;
    const cut = [0,top,top+mid,n], tall = (this.ground-this.roof)/floors;
    this.windows = []; this.slabs = [];
    for (let f=0; f<floors; ++f) {
      const group = all.slice(cut[f],cut[f+1]).sort((a,b) => a.meanPan-b.meanPan);
      const y = Math.round(this.roof+f*tall), band = Math.max(9,2*group.length+2);
      this.slabs.push(y);
      // Parts that share the center put the loudest in the middle.
      for (let i=0; i<group.length;) {
        let j = i; while (j<group.length && Math.abs(group[j].meanPan-group[i].meanPan)<.02) ++j;
        const same = group.slice(i,j).sort((a,b) => a.top-b.top);
        group.splice(i,j-i,...same.filter((_,k) => k%2===0),...same.filter((_,k) => k%2).reverse()); i = j;
      }
      const loud = Math.max(...group.map(c => c.top)), weight = c => (c.kind==='Kick' ? 1.35 : .82)+.4*clamp(1-(loud-c.top)/70);
      const total = group.reduce((a,c) => a+weight(c),0), gap = this.wide ? 12 : 5, room = this.x1-this.x0-gap;
      let x = this.x0+gap;
      group.forEach((ch,k) => {
        const cell = Math.round(room*weight(ch)/total)-gap, wide = this.wide ? Math.min(cell,ch.kind==='Kick' ? 118 : 78+((ch.top*7)%5)*5) : cell;
        this.windows.push({ch,floor:f,order:k,x:x+((cell-wide)>>1),y:y+band,w:wide,h:Math.round(tall)-band-4,s:this.state(ch)});
        x += cell+gap;
      });
    }
  }

  state(ch) {
    const count = new Map();
    if (ch.cycle) for (const n of ch.grid) count.set(n%ch.cycle,(count.get(n%ch.cycle) || 0)+1);
    const most = Math.max(...count.values(),1), none = {t:9,v:0,p:0}, s = {f:LAMP[ch.lamp],hot:LAMP[ch.lamp]+3,cycle:ch.cycle,register:ch.register,of:Math.max(1,ch.scale.length)};
    s.plays = i => (count.get(i) || 0) > .1*most;
    s.struck = i => {
      for (let k=s.index; k>=0 && k>s.index-ch.cycle; --k)
        if (ch.grid[k]%ch.cycle === i) return {t:(s.at-ch.at[k])*s.beat/4,v:ch.vel[k],p:s.place(ch.pitch[k])};
      return none;
    };
    s.place = p => ch.high>ch.low ? clamp((p-ch.low)/(ch.high-ch.low)) : .5;
    return s;
  }

  // Everything that does not move, as offsets in sixteenths of a paint shade.
  build() {
    const {w,h,top,x0,x1} = this, tex = this.tex = new Int8Array(w*h).fill(OPEN), kind = (this.session.number-1)%4;
    let seed = 7+this.session.number*31;
    const noise = () => (seed = seed*1103515245+12345&0x7fffffff)/0x7fffffff;
    const put = (x,y,v) => { if (x>=0 && x<w && y>=top && y<top+h) tex[(y-top)*w+x] = v; };
    const add = (x,y,v) => { const i = (y-top)*w+x; if (x>=0 && x<w && y>=top && y<top+h && tex[i]!==OPEN) tex[i] = Math.max(-60,Math.min(60,tex[i]+v)); };
    for (let y=this.roof-3; y<this.bottom; ++y) for (let x=x0; x<x1; ++x) {
      const u = x-x0, v = y-this.roof;
      let o = noise()<.05 ? -5 : 0;
      if (kind===0) o += u%22===0 ? -9 : v%17===0 ? -5 : 0;
      if (kind===1) o += u%6===0 ? -7 : u%6===1 ? 4 : 0;
      if (kind===2) o += u%4===0 || v%4===0 ? -7 : noise()<.12 ? 7 : 0;
      if (kind===3) o += v%7===0 ? -9 : v%7===1 ? 5 : 0;
      put(x,y,o-Math.round(5*v/h));
    }
    for (let x=x0-2; x<x1+2; ++x) { put(x,this.roof-4,16); put(x,this.roof-3,8); put(x,this.roof-2,-12); }
    this.slabs.forEach((y,f) => {
      const tall = 2+Math.max(7,2*this.windows.filter(q => q.floor===f).length);
      for (let x=x0; x<x1; ++x) { for (let j=0; j<tall; ++j) add(x,y+j,-6); add(x,y+tall,9); if (f) add(x,y-1,-14); }
    });
    for (const q of this.windows) for (let k=0; k<5; ++k) {
      const x = q.x+Math.floor(noise()*q.w), n = 3+Math.floor(noise()*14);
      for (let j=0; j<n; ++j) add(x,q.y+q.h+2+j,-5);
    }
    for (let x=x0; x<x1; ++x) for (let y=this.ground; y<this.bottom; ++y) add(x,y,-18);
    // Water tank and aerial.
    const tx = x1-(this.wide ? 74 : 40);
    for (let j=0; j<12; ++j) for (let i=0; i<(j<2 ? 25 : 22-(j>>2)); ++i) put(tx+(j<2 ? 0 : 1+(j>>3))+i,this.roof-19+j,j===2 ? -14 : j<2 ? 8 : i<3 ? 6 : i>15 ? -10 : -2);
    for (const i of [3,18]) for (let j=0; j<4; ++j) put(tx+i,this.roof-7+j,-8);

    for (const q of this.windows) {
      const at = [], v = [], reach = 30;
      for (let y=Math.max(top,q.y-reach); y<Math.min(this.bottom,q.y+q.h+reach); ++y)
        for (let x=Math.max(0,q.x-reach); x<Math.min(w,q.x+q.w+reach); ++x) {
          const dx = Math.max(q.x-x,0,x-q.x-q.w+1), dy = Math.max(q.y-y,0,(y-q.y-q.h+1)*.8), d = Math.hypot(dx,dy);
          if (d===0 || d>=reach || tex[(y-top)*w+x]===OPEN) continue;
          at.push((y-top)*w+x); v.push(Math.round(44*Math.pow(1-d/reach,1.8)));
        }
      q.spillAt = Int32Array.from(at); q.spill = Uint8Array.from(v);
    }
    this.light = new Uint8Array(w*h);
  }

  // One cable per part: rack, pole, a loose span to the house, its floor, its window.
  wire(rowY) {
    const n = this.session.channels.length;
    for (const q of this.windows) {
      const row = this.session.channels.indexOf(q.ch), col = 4+2*(n-1-row), xs = [], ys = [], sway = [];
      const go = (x,y,u = 0) => {
        let a = xs.at(-1) ?? x, b = ys.at(-1) ?? y;
        do { a += Math.sign(x-a); b += Math.sign(y-b); xs.push(a); ys.push(b); sway.push(u); } while (a!==x || b!==y);
      };
      const slab = this.slabs[q.floor]+1+2*q.order, y0 = rowY(row), hang = slab-5+(row*5)%7;
      go(37,y0); go(col,y0); go(col,hang);
      const sag = (this.wide ? 6 : 2)+(row*7)%(this.wide ? 9 : 3), from = col, span = this.x0-from;
      for (let i=1; i<=span; ++i) { const u = i/span; go(from+i,Math.round(hang+(slab-hang)*u+4*sag*u*(1-u)),4*u*(1-u)); }
      const x = q.x+(q.w>>1);
      go(x,slab); go(x,q.y);
      Object.assign(q,{xs:Int16Array.from(xs),ys:Int16Array.from(ys),sway:Float32Array.from(sway)});
    }
  }

  draw(step, view) {
    const {session,w,h,top} = this, bpm = view.bpm, beat = 60/bpm, full = session.full(step), out = step<-session.pre || step>session.steps;
    const e = out ? 0 : full;
    this.light.fill(0);
    for (const q of this.windows) {
      q.open = out ? 0 : view.calm ? (presence(q.ch,step) ? 1 : 0) : openness(q.ch,step);
      const v = sense(q.ch,'level',step), g = sense(q.ch,'glow',step), range = 72;
      q.lev = clamp((v-q.ch.top+range)/range); q.glow = clamp((g-q.ch.top+range+20)/(range+20))*q.open;
      const muted = view.solo && view.solo!==q.ch;
      if (q.glow>.02 && !muted) { const a = Math.round(q.glow*256), {spillAt,spill} = q, light = this.light; for (let i=0; i<spillAt.length; ++i) light[spillAt[i]] += spill[i]*a>>8; }
    }
    this.lightHouse(e);
    this.drawRoof(step,e);
    this.drawPole(e);
    let kick = 9, force = 0;
    const drum = session.channels.find(c => c.kind==='Kick');
    if (drum && !view.calm) { const i = last(drum,step); if (i>=0) { kick = (step-drum.at[i])*beat/4; force = drum.vel[i]; } }
    const shake = 2.2*force*Math.exp(-kick/.13)*Math.cos(kick*34);
    for (const q of this.windows) this.drawWindow(q,step,view,beat,e);
    for (const q of this.windows) this.drawCable(q,step,view,shake);
  }

  lightHouse(e) {
    const {w,h,top,tex,light,paint} = this, off = originX(), a = Math.max(0,-off), b = Math.min(w,W-off);
    const wall = Math.round(14+58*e);
    for (let j=0; j<h; ++j) {
      const row = j*w, to = (top+j)*W+off, by = (top+j&3)<<2;
      for (let x=a; x<b; ++x) {
        const o = tex[row+x];
        if (o === OPEN) continue;
        const v = (wall+o+light[row+x]+(BAYER[by|x&3]>>2))>>4;
        pix[to+x] = paint+(v<0 ? 0 : v>5 ? 5 : v);
      }
    }
  }

  drawRoof(step, e) {
    const {x0,x1,roof,session} = this, x = x0+(this.wide ? 14 : 6), y = roof-20, done = clamp(step/session.steps), end = x+bigWidth(session.title);
    // The sign lights up as the track goes by.
    const now = x+(end-x)*done, on = LAMP[0]+2, off = e>.5 ? K+4 : K+3;
    for (let i=x+3; i<end; i+=16) rect(i,y+13,1,5,K+2);
    rect(x-3,y+16,end-x+6,1,K+2);
    bigText(session.title,x,y,p => p<=now && done>0 ? on : off);
    const ax = x1-(this.wide ? 26 : 12);
    line(ax,roof-5,ax,roof-22,K+3); for (let k=0; k<4; ++k) rect(ax-6+k,roof-21+3*k,13-2*k,1,K+3);
  }

  drawPole(e) {
    const {top,bottom} = this, x = 14;
    rect(x,top+7,7,bottom-top-7,K+2); rect(x,top+7,2,bottom-top-7,K+3); rect(x+6,top+7,1,bottom-top-7,K+1);
    for (const y of [top+16,...this.slabs.slice(1).map(s => s-8)]) { rect(2,y,this.wide ? 38 : 34,3,K+2); rect(2,y,this.wide ? 38 : 34,1,K+3); for (let i=4; i<34; i+=6) rect(i,y-2,2,2,K+4); }
    // The street lamp follows the whole song.
    const lx = x+(this.wide ? 34 : 20), ly = top+6, lamp = LAMP[0];
    line(x+5,top+8,lx,ly-1,K+3); rect(lx-4,ly-2,11,3,K+3);
    const r = Math.round(3+15*e);
    for (let k=3; k>0; --k) dither(lx+1-(r*k/2|0),ly+1,(r*k|0)+1,Math.round(r*k*.55),k>1 ? lamp : lamp+1,e*(.55-.14*k)+.02);
    rect(lx-3,ly+1,9,2,e>.62 ? lamp+3 : e>.2 ? lamp+2 : lamp+1);
  }

  drawWindow(q, step, view, beat, e) {
    const {ch,x,y,w,h,s} = q, P = this.paint, tone = e>.66 ? 3 : e>.33 ? 2 : 1, muted = view.solo && view.solo!==ch, chosen = view.solo===ch;
    rect(x-1,y-1,w+2,h+2,K+0);
    if (q.open > 0) {
      const i = s.index = last(ch,step), t = i<0 ? 99 : (step-ch.at[i])*beat/4;
      s.t = t; s.at = step; s.beat = beat; s.pos = Math.floor(step+.02); s.sec = step*beat/4; s.calm = view.calm; s.lev = q.lev; s.glow = q.glow; s.n = i;
      s.v = i<0 ? 0 : ch.vel[i]; s.tone = i<0 ? .5 : ch.tone[i]; s.p = i<0 ? 0 : s.place(ch.pitch[i]); s.i = i<0 ? 0 : Math.max(0,ch.scale.indexOf(Math.round(ch.pitch[i])));
      s.u = i<0 ? 99 : (step-ch.at[i])/Math.max(.25,ch.len[i]); s.next = i+1<ch.count ? ch.at[i+1]-step : 99;
      s.broken = ch.kind==='Wire' ? this.session.broken(step) : -1;
      clip(x,y,w,h);
      const hit = s.v*Math.exp(-t/.11), warm = .25+.6*q.glow, F = s.f, lit = WALL[ch.lamp];
      rect(x,y,w,h,F+0);
      // The lamp hangs where the cable comes in.
      const cx = x+(w>>1);
      const reach = 9+(h-6)*warm;
      for (let j=0; j<reach+3 && j<h-3; ++j) {
        const r = Math.round((7+w*.34*warm)*Math.sqrt(Math.max(0,1-j*j/(reach*reach)))+j*.5), soft = j>reach-3;
        if (r<2) continue;
        soft ? dither(cx-r,y+j,2*r+1,1,lit,.5) : (rect(cx-r+3,y+j,2*r-5,1,lit),dither(cx-r-1,y+j,4,1,lit,.5),dither(cx+r-2,y+j,4,1,lit,.5));
      }
      rect(x,y+h-3,w,3,K+1); rect(x,y+h-3,w,1,K+2); dither(x,y+h-3,w,1,F+1,q.glow);
      draw(ch.figure,s,cx,y+h-3,w,h-3);
      const on = view.calm ? clamp(1-t/.35) : hit;
      rect(cx-1,y,3,2,on>.4 ? F+3 : on>.1 ? F+2 : F+1); if (on > .55) { rect(cx-2,y,5,2,F+3); }
      if (muted) shade(x,y,w,h,1);
      const down = Math.round(h*(1-q.open));
      if (down) this.shutter(x,y,w,down,P,tone);
      unclip();
    } else this.shutter(x,y,w,h,P,tone);
    const edge = chosen ? K+6 : P+Math.min(5,tone+1+(q.glow>.5 && !muted ? 1 : 0));
    rect(x-2,y+h+1,w+4,2,edge); rect(x-1,y-1,w+2,1,P+Math.max(0,tone-1));
    if (chosen) frame(x-2,y-2,w+4,h+4,K+6);
  }
  shutter(x, y, w, h, P, tone) {
    rect(x,y,w,h,P+Math.max(0,tone-1));
    for (let j=0; j<h; j+=3) rect(x,y+j,w,1,P+tone);
    rect(x,y+h-1,w,1,P+Math.min(5,tone+1));
  }

  drawCable(q, step, view, shake) {
    const {session} = this, {ch,xs,ys,sway,s} = q, n = xs.length, muted = view.solo && view.solo!==ch, F = s.f, live = q.open>0 && !muted;
    for (let i=0; i<n; ++i) dot(xs[i],ys[i]+(sway[i] ? sway[i]*shake : 0),live ? F+0 : K+1);
    if (muted || step<-session.pre-1) return;
    let i = last(ch,step);
    const put = (k,c) => { if (k>=0 && k<n) dot(xs[k],ys[k]+(sway[k] ? sway[k]*shake : 0),c); };
    if (i>=0) {
      const t = (step-ch.at[i])*15/view.bpm, a = ch.vel[i]*Math.exp(-t/(view.calm ? .3 : .14)), m = Math.round((view.calm ? 26 : 11)*a);
      for (let k=0; k<m; ++k) put(n-1-k,k<m*.5 && a>.5 ? F+3 : F+2);
    }
    if (view.calm) return;
    for (++i; i<ch.count; ++i) {
      const d = ch.at[i]-step, head = n-1-Math.round(d*PACE);
      if (head < -8) break;
      const gap = i+1<ch.count ? ch.at[i+1]-ch.at[i] : 9, long = Math.max(1,Math.min(Math.round(ch.len[i]*PACE)-1,Math.round(gap*PACE)-2)), v = ch.vel[i];
      for (let k=0; k<long; ++k) put(head-k,v>.72 ? (k ? F+2 : F+3) : v>.4 ? F+2 : F+1);
    }
    // A bed has no notes, so its cable carries the level itself.
    if (!ch.count) for (let k=0; k<n; ++k) {
      const v = clamp((sense(ch,'level',step+(n-1-k)/PACE)-ch.top+72)/72);
      if (v > .3) put(k,v>.8 ? F+2 : F+1);
    }
  }

  hit(x, y) { return this.windows.find(q => x>=q.x-2 && x<q.x+q.w+2 && y>=q.y-2 && y<q.y+q.h+3)?.ch; }
}
