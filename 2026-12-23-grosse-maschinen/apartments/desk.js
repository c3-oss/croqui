// The session: a strip with what comes next, one row per channel, and the
// whole song. Also the transport on top and the controls at the bottom.
import {W, H, INK, LAMP, WALL, NONE, clip, unclip, dot, rect, line, plate, blit, shade} from './pixels.js';
import {ROW, text, textRight, width, bigText, bigWidth} from './font.js';
import {last, presence, sense, clamp} from './score.js';

const K = INK;
export const TOP = 16, HELP = 11, STRIP = 25, LINE = 8, RULER = 9, MIXBAR = 13;
export const YELLOW = LAMP[0]+2;

export class Rack {
  constructor(session, w, y, strip = STRIP) {
    Object.assign(this,{session,w,y,strip});
    this.wide = w>400;
    this.rows = y+strip+RULER;
    const wide = this.wide;
    this.name = 41; this.meter = wide ? 95 : 94; this.meterW = wide ? 36 : 24; this.pan = 134;
    this.steps = wide ? 149 : 121; this.cell = wide ? 5 : 4;
    this.lane = wide ? 240 : 194; this.laneW = wide ? Math.min(384,Math.floor(384/session.bars)*session.bars || 384) : w-this.lane-6;
    this.lanes = session.channels.map(c => this.paintLane(c));
    const pitched = session.channels.filter(c => c.scale.length && c.kind!=='Whip');
    this.low = Math.min(...pitched.map(c => c.low),60)-1; this.high = Math.max(...pitched.map(c => c.high),61)+1;
    this.view = session.cycles.length ? 'wall' : 'notes';
  }
  rowY(i) { return this.rows+i*LINE; }

  // A clip per stretch of playing, with its loudness inside.
  paintLane(c) {
    const w = this.laneW, h = LINE-1, img = new Uint8Array(w*h).fill(NONE), F = LAMP[c.lamp], per = this.session.steps/w;
    for (let x=0; x<w; ++x) {
      const a = x*per, b = a+per;
      if (!c.spans.some(([s,e]) => s<b && e>a+.2*per)) continue;
      let top = 0, sum = 0, n = 0;
      for (let k=Math.floor(4*a); k<4*b; ++k) { const v = sense(c,'level',k/4); top = Math.max(top,v); sum += v; ++n; }
      const tall = Math.max(1,Math.round(h*clamp((top-c.top+75)/75))), body = Math.round(h*clamp((sum/n-c.top+90)/90)*.8);
      for (let j=0; j<h; ++j) img[j*w+x] = j>=h-body ? F+2 : j>=h-tall ? F+1 : F+0;
    }
    return img;
  }

  draw(step, view) {
    const {session,w,rows} = this, n = session.channels.length, bar = Math.floor(clamp(step,-session.pre,session.steps-1)/16);
    const live = step>=-session.pre && step<=session.steps;
    rect(37,this.y,w-37,H-this.y,K+0);
    this.drawStrip(step,view,live);
    this.drawRuler(step,view,live);
    session.channels.forEach((c,i) => this.drawRow(c,i,step,view,bar,live));
    const x = this.lane+Math.round(this.laneW*clamp(step/session.steps));
    if (live) { rect(x,rows-3,1,n*LINE+3,K+6); rect(x-1,rows-4,3,2,K+6); }
  }

  drawRow(c, i, step, view, bar, live) {
    const {cell} = this, y = this.rowY(i), h = LINE-1, F = LAMP[c.lamp], here = live && presence(c,step), muted = view.solo && view.solo!==c;
    const k = live ? last(c,step) : -1, t = k<0 ? 9 : (step-c.at[k])*15/view.bpm, hit = k<0 ? 0 : c.vel[k]*Math.exp(-t/.12);
    if (view.solo === c) rect(37,y,this.w-37,h,K+2); else if (i&1) rect(37,y,this.lane-40,h,K+1);
    rect(37,y+1,2,h-2,here ? (hit>.35 ? F+3 : F+2) : F+0);
    text(c.label,this.name,y,here ? (hit>.4 ? K+6 : K+5) : K+4,ROW);

    // Meter from -45 to -12 dB, with the peak held.
    const scale = v => clamp((v-64)/140), m = Math.round(this.meterW*scale(live ? sense(c,'meter',step) : 0)), p = Math.round(this.meterW*scale(live ? sense(c,'peak',step) : 0));
    for (let x=0; x<this.meterW; x+=2) rect(this.meter+x,y+1,1,h-2,x<m ? (x>this.meterW*.8 ? F+3 : F+2) : K+2);
    if (p > 1) rect(this.meter+Math.min(this.meterW-1,p),y+1,1,h-2,K+6);
    if (this.wide) {
      const pan = c.pan[clamp(bar,0,c.pan.length-1)] || 0;
      rect(this.pan,y+(h>>1),11,1,K+2); rect(this.pan+5+Math.round(pan/20),y+1,1,h-2,here ? K+5 : K+3);
    }

    // The sixteen steps of this bar. Pitch moves the mark up and down.
    const at = s => this.steps+s*cell+(s>>2), now = Math.floor(step)-bar*16;
    for (let s=0; s<16; ++s) rect(at(s),y,cell-1,h,live && s===now ? K+3 : here ? K+2 : K+1);
    if (live && c.count) {
      let j = k; while (j>=0 && c.grid[j]>=bar*16) --j;
      for (++j; j<c.count && c.grid[j]<bar*16+16; ++j) {
        const s = c.grid[j]-bar*16;
        if (s < 0) continue;
        const v = c.vel[j], ink = s===now && hit>.12 ? F+3 : v>.7 ? F+2 : F+1, twice = j && c.grid[j-1]===c.grid[j] || j+1<c.count && c.grid[j+1]===c.grid[j];
        const split = twice ? Math.round((c.at[j]-Math.floor(c.at[j]))*(cell-1)) : 0, wide = twice ? 1 : cell-1;
        if (c.pitched) { const tall = 2, up = Math.round((h-tall)*(c.pitch[j]-c.low)/(c.high-c.low)); rect(at(s)+split,y+h-tall-up,wide,tall,ink); }
        else { const tall = Math.max(2,Math.round(h*(.3+.7*v))); rect(at(s)+split,y+h-tall,wide,tall,ink); }
      }
    } else if (here && !c.count) for (let s=0; s<16; ++s) {
      const tall = Math.round(h*clamp((sense(c,'level',bar*16+s+.5)-c.top+72)/72));
      rect(at(s),y+h-tall,cell-1,tall,s===now ? F+2 : F+1);
    }
    blit(this.lanes[i],this.laneW,h,this.lane,y);
    if (muted || !live) shade(37,y,this.w-37,h,muted ? 1 : 2);
  }

  drawRuler(step, view, live) {
    const {session,lane,laneW,rows} = this, y = rows-RULER, every = this.wide ? 16 : 32;
    for (let b=0; b<session.bars; b+=every/2) {
      const x = lane+Math.round(laneW*b/session.bars), big = b%every===0;
      rect(x,rows-(big ? 3 : 2),1,big ? 3 : 2,K+3);
      if (big && b<session.bars-6) text(String(b),x+2,y,K+4);
    }
    if (session.meet) for (let n=session.meet; n<session.steps; n+=session.meet) {
      // Where all the cycles meet, larger when it is also a bar line.
      const x = lane+Math.round(laneW*n/session.steps), full = n%16===0;
      if (full && !this.wide) rect(x-1,rows-2,3,2,YELLOW);
      else if (full) { rect(x-1,rows-5,3,3,YELLOW); dot(x,rows-6,YELLOW); dot(x,rows-2,YELLOW); }
      else dot(x,rows-2,n<=step ? YELLOW : K+4);
    }
    if (!live) return;
    if (view.solo && session.channels.includes(view.solo)) {
      const c = view.solo, facts = [c.name!==c.label ? c.name : '',c.count ? `${c.count} strokes` : 'continuous',c.cycle ? `cycle of ${c.cycle}` : ''].filter(Boolean);
      text(facts.join(', '),this.name,y,LAMP[c.lamp]+2);
      return;
    }
    // What enters or leaves next, if it is less than four bars away.
    const ahead = session.changes.filter(c => c.at>step+.05 && c.at<step+64), all = ahead.filter(c => c.bar===ahead[0].bar);
    let x = this.name, said = '';
    if (all.length) x = text(`${this.wide ? 'bar ' : ''}${all[0].bar}: `,x,y,K+4)+1;
    for (let i=0; i<all.length; ++i) {
      const {verb,who} = all[i], words = (verb===said ? '' : verb)+who+(i+1<all.length ? ', ' : '');
      if (x+width(words)+10 > lane-4) { text(`+${all.length-i}`,x,y,K+4); break; }
      x = text(words,x,y,verb==='enter ' ? K+5 : K+4)+1; said = verb;
    }
  }

  drawStrip(step, view, live) {
    const {y,w} = this, solo = view.solo && this.session.channels.includes(view.solo) ? view.solo : null;
    clip(38,y,w-38,this.strip);
    if (this.view==='wall' && !solo) this.drawWall(step,view,live); else this.drawNotes(step,view,solo,live);
    unclip();
  }

  // Four bars of every pitched part, or all the strokes of the chosen one.
  drawNotes(step, view, solo, live) {
    const {session,y,w} = this, px = this.wide ? 9 : 4, x0 = 38, h = this.strip-3, now = x0+(this.wide ? 72 : 40), first = step-(now-x0)/px, end = first+(w-x0)/px;
    rect(x0,y,w,this.strip,K+0);
    for (let s=Math.ceil(first); s<end; ++s) {
      if (s<0 || s>session.steps) continue;
      const x = now+(s-step)*px;
      if (s%16 === 0) { rect(x,y,1,h,K+3); text(String(s/16),x+3,y-1,K+4,ROW); } else if (s%4 === 0) rect(x,y,1,h,K+1); else if (this.wide) for (let j=1; j<h; j+=4) dot(x,y+j,K+1);
    }
    const low = solo ? solo.low-1 : this.low, high = solo ? solo.high+1 : this.high;
    for (const c of solo ? [solo] : session.channels) {
      if (!c.count || (!solo && !c.scale.length)) continue;
      const F = LAMP[c.lamp], flat = !c.pitched && solo;
      let i = Math.max(0,last(c,first-8));
      for (; i<c.count && c.at[i]<end; ++i) {
        const a = c.at[i], b = a+c.len[i]; if (b < first) continue;
        const x = now+(a-step)*px, long = Math.max(2,Math.round(c.len[i]*px)-1), on = live && a<=step && b>step, v = c.vel[i];
        const ink = on ? F+3 : a>step ? (v>.6 ? F+2 : F+1) : F+1;
        if (flat) { const tall = Math.round(3+20*v); rect(x,y+h-tall-2,Math.min(long,px-2),tall,ink); }
        else rect(x,y+h-3-Math.round((h-9)*(c.pitch[i]-low)/(high-low)),long,solo ? 3 : 2,ink);
      }
    }
    rect(now,y,1,h,K+6); rect(now-1,y,3,1,K+6);
  }

  // A wall whose bricks are as long as each cycle. The joints line up where
  // the cycles meet, and all of them only at both ends.
  drawWall(step, view, live) {
    const {session,y,w,strip} = this, {cycles,meet} = session, cw = Math.floor((w-44)/meet) || 1, x0 = w-4-cw*meet, lap = Math.floor(step/meet), pos = step-lap*meet;
    const n = cycles.length, h = Math.floor((strip-4)/n)-1, end = y+n*(h+1)+1, since = s => live && pos>=s ? Math.exp(-(pos-s)*15/view.bpm/.5) : 0;
    if (live && lap>=0) {
      const left = `in ${Math.ceil(meet-pos)}`;
      text(`lap ${lap+1}`,41,y+4,K+4);
      if (this.wide) { text('meeting',41,y+16,K+4); text(left,41,y+28,YELLOW); } else text(left,41,y+14,YELLOW);
    }
    if (x0 > 90) {
      cycles.forEach((c,i) => textRight(String(c.cycle),x0-5,y+i*(h+1)+Math.ceil((h-6)/2),live && presence(c,step) ? LAMP[c.lamp]+3 : K+4,ROW));
    }
    cycles.forEach((c,i) => {
      const F = LAMP[c.lamp], p = c.cycle, yy = y+1+i*(h+1), here = live && presence(c,step), high = c.pitched ? c.high-c.low : 1;
      for (let b=0; b*p<meet; ++b) {
        const x = x0+b*p*cw, inside = live && pos>=b*p && pos<b*p+p, done = pos>=b*p+p;
        rect(x+1,yy,p*cw-1,h,here && inside ? F+1 : here && done ? F+0 : inside ? K+2 : K+1);
        rect(x+1,yy,p*cw-1,1,here && inside ? F+2 : here && done ? WALL[c.lamp] : K+2);
      }
      for (let j=Math.max(0,last(c,lap*meet-1)); j<c.count && c.grid[j]<(lap+1)*meet; ++j) {
        const s = c.grid[j]-lap*meet; if (s < 0) continue;
        const past = step>=c.at[j], e = live && past ? c.vel[j]*Math.exp(-(step-c.at[j])*15/view.bpm/.25) : 0, up = Math.round((h-5)*(c.pitch[j]-c.low)/high);
        const x = x0+s*cw+1, m = yy+h-3-up;
        if (e > .25) rect(x-1,m-1,Math.max(3,cw+1),4,F+2);
        rect(x,m,cw>3 ? cw-1 : 2,2,e>.25 ? K+6 : past ? F+2 : F+1);
      }
    });
    for (let s=0; s<=meet; ++s) {
      const who = cycles.map((c,i) => s%c.cycle===0 ? i : -1).filter(i => i>=0);
      if (who.length < 2) continue;
      const x = x0+s*cw, e = since(s), all = who.length===n, ink = e>.15 ? YELLOW : all || pos>=s ? K+5 : K+3;
      if (all) rect(x,y,1,end-y,ink);
      else for (const i of who) rect(x,y+1+i*(h+1)-(i>who[0] ? 1 : 0),1,h+(i>who[0] ? 1 : 0),ink);
    }
    if (!live) return;
    // The meeting lights both edges of the wall and lets go.
    const glow = Math.round(cw*meet*since(0)); if (lap>0 && glow>8) { rect(x0,y,glow,1,YELLOW); rect(x0,end-1,glow,1,YELLOW); }
    const x = x0+Math.floor(pos*cw); rect(x,y,1,end-y,K+6); rect(x-1,end-1,3,2,K+6); rect(x-1,y,3,1,K+6);
  }

  // What a click landed on.
  hit(x, y) {
    const i = Math.floor((y-this.rows)/LINE), c = this.session.channels[i];
    if (y>=this.rows-RULER && x>=this.lane && x<this.lane+this.laneW && y<this.rows+this.session.channels.length*LINE)
      return {step:(x-this.lane)/this.laneW*this.session.steps};
    if (y>=this.rows && c && x>=37) return {channel:c};
    return null;
  }
}

const icons = {play:['#....','###..','#####','###..','#....'],pause:['##.##','##.##','##.##','##.##','##.##']};
const pad = (n,k) => String(Math.max(0,n)).padStart(k,'0');
export const clock = s => `${Math.floor(Math.max(0,s)/60)}:${pad(Math.floor(Math.max(0,s)%60),2)}`;

export class Transport {
  constructor(tabs) { this.tabs = tabs; }
  draw(state) {
    rect(0,0,W,TOP,K+0);
    let x = 4;
    for (const t of this.tabs) {
      const label = `${t.key} ${t.title}`, w = width(label)+13, on = state.current===t.key;
      Object.assign(t,{x,w});
      if (on) plate(x,2,w,12,YELLOW,5); else plate(x,2,w,12,K+1,5);
      text(label,x+5,4,on ? K+0 : t.ready ? K+4 : K+2);
      if (state.hover === t && !on) rect(x,13,w-5,1,K+4);
      x += w+2;
    }
    if (state.warning) text(state.warning,x+6,4,YELLOW);
    if (!state.ready) { this.button = W; return; }
    // Position, large. Then time and tempo.
    const at = Math.max(0,state.step), text1 = `${pad(Math.floor(at/16),3)}.${1+(Math.floor(at)>>2)%4}`, bx = W-4-bigWidth('000.0');
    bigText(text1,bx,1,K+6);
    textRight(`${Math.round(state.bpm*10)/10} bpm`,bx-10,4,K+4);
    textRight(`${clock(state.time)} / ${clock(state.length)}`,bx-50,4,K+5);
    this.button = bx-124; const on = state.playing;
    plate(this.button,2,17,12,on ? LAMP[3]+1 : K+2,4);
    (on ? icons.pause : icons.play).forEach((r,j) => [...r].forEach((c,i) => { if (c==='#') rect(this.button+5+i,5+j,1,1,K+6); }));
  }
  hit(x, y) {
    if (y >= TOP) return null;
    if (x>=this.button && x<this.button+17) return {play:true};
    const tab = this.tabs.find(t => x>=t.x && x<t.x+t.w);
    return tab ? {tab} : null;
  }
}

export function help(state) {
  const y = H-HELP;
  rect(0,y,W,HELP,K+1); rect(0,y,W,1,K+2);
  const keys = [['space',state.playing ? 'pause' : 'play'],['← →','bar'],['↑ ↓','channel'],[`1-${state.tabs}`,'track'],['click','highlight or seek'],
    ['C',state.view==='wall' ? 'notes' : 'cycles',state.cycles],['M',state.calm ? 'full motion' : 'less motion'],['F','full screen'],['H','hide']].filter(k => k[2]!==false);
  let x = 5;
  for (const [key,what] of keys) {
    const w = width(key)+4;
    rect(x,y+2,w,9,K+3); text(key,x+2,y+3,K+6);
    x = text(what,x+w+3,y+3,K+4)+8;
  }
}

// The tracks of the set. Where two overlap, one ramp falls as the other rises.
export class MixBar {
  constructor(mix, y) { this.mix = mix; this.y = y; this.x = 5; this.w = W-10; }
  at(p) { return this.x+Math.round(this.w*clamp(p/this.mix.length)); }
  draw(p) {
    const {tracks} = this.mix, y = this.y+1, h = MIXBAR-3, now = this.at(p);
    rect(0,this.y,W,MIXBAR,K+0);
    tracks.forEach((t,i) => {
      const a = this.at(t.first), b = this.at(t.last), rise = tracks[i-1] ? this.at(tracks[i-1].last) : a, fall = tracks[i+1] ? this.at(tracks[i+1].first) : b;
      for (let x=a; x<b; ++x) {
        const u = x<rise ? (x-a)/(rise-a) : x>=fall ? (b-x)/(b-fall) : 1, tall = Math.max(1,Math.round(h*u));
        if (u >= 1) rect(x,y,1,h,x<=now ? K+3 : K+2);
        else { if (x<rise) rect(x,y,1,h,K+1); rect(x,y+h-tall,1,tall,x<=now ? K+3 : K+2); }
        dot(x,y+h-tall,K+4);
      }
      text(t.title,Math.max(rise,a)+5,y+1,p>=t.first && p<t.last ? K+6 : K+4);
    });
    rect(now,this.y,1,MIXBAR-1,YELLOW); rect(now-1,this.y,3,2,YELLOW);
  }
  hit(x, y) { return y>=this.y && y<this.y+MIXBAR ? {position:clamp((x-this.x)/this.w)*this.mix.length} : null; }
}
