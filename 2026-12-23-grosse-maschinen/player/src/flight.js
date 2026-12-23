// Turns the scores into a flight. Every reading is a function of the position
// in the music, so a frame looks the same whenever it is drawn.
import {Session, Mix, last, presence, sense, clamp, ease} from '../../apartments/score.js';
import {FACES, TITLE, badge} from './parts.js';
import {Look, noteName} from './look.js';
import {assign, position, rate} from './sector.js';
import {ACCENT, blend} from './raster.js';

export {clamp, ease};
export const TAIL = 3; // seconds after the last bar
export const HANDOVER = 64;   // sixteenths before a new track in the set takes the lead

function smooth(a, sigma) {
  const reach = Math.ceil(3*sigma), k = Array.from({length:2*reach+1},(_,i) => Math.exp(-.5*((i-reach)/sigma)**2));
  return a.map((_,i) => {
    let sum = 0, all = 0;
    for (let j=-reach; j<=reach; ++j) { const v = a[clamp(i+j,0,a.length-1)]; sum += v*k[j+reach]; all += k[j+reach]; }
    return sum/all;
  });
}
// Rounded steps between samples, so nothing jerks at a sample.
function at(a, x) {
  x = clamp(x,0,a.length-1.001);
  const i = Math.floor(x);
  return a[i]+(a[i+1]-a[i])*ease(x-i);
}
const quantile = (a,q) => [...a].sort((x,y) => x-y)[Math.floor(q*(a.length-1))];

// One value per sixteenth: a stroke from 41 to 255, a ringing note up to 40.
function fill(c, steps) {
  const out = new Uint8Array(steps);
  for (let i=0; i<c.count; ++i) {
    const n = Math.floor(c.at[i]+.35);
    for (let k=1; k<c.len[i]-.4; ++k) if (n+k>=0 && n+k<steps) out[n+k] = Math.max(out[n+k],40);
    if (n>=0 && n<steps) out[n] = Math.max(out[n],60+195*clamp(c.vel[i]));
  }
  if (!c.count) for (let n=0; n<steps; ++n) if (presence(c,n+.5)) out[n] = clamp(40-(c.top-sense(c,'level',n+.5))/4,1,40);
  return out;
}

export class Part {
  constructor(session, index, start) {
    this.session = session; this.index = index; this.start = start;
    this.title = session.title.toUpperCase(); this.face = FACES[index%4];
    for (const c of session.channels) Object.assign(c,badge(c.name));
    session.findChanges();
    this.find = Object.fromEntries(session.channels.map(c => [c.name,c]));
    const busy = session.channels.filter(c => c.count).sort((a,b) => b.count-a.count).slice(0,10);
    this.lanes = session.channels.filter(c => busy.includes(c));
    for (const c of session.channels) c.cells = fill(c,session.steps);
    assign(session.channels);
  }
  get end() { return this.start+this.session.steps; }
  // How freshly a part was struck, from 1 down to 0.
  pulse(name, step, decay = 1.6) {
    const c = this.find[name];
    if (!c || !c.count) return 0;
    const i = last(c,step);
    return i<0 ? 0 : clamp(1.15*c.vel[i])*Math.exp(-(step-c.at[i])/decay);
  }
  since(name, step) {
    const c = this.find[name], i = c?.count ? last(c,step) : -1;
    return i<0 ? 1e6 : step-c.at[i];
  }
  pitch(name, step) {
    const c = this.find[name], i = c?.count ? last(c,step) : -1;
    return i<0 || c.high<=c.low ? .5 : (c.pitch[i]-c.low)/(c.high-c.low);
  }
}

export class Flight {
  constructor(key, scores, mix, look = null) {
    this.key = key;
    if (key === 5) {
      this.set = new Mix(mix,scores);
      this.parts = this.set.tracks.map(t => new Part(t.session,t.number-1,t.at));
      this.title = 'NONSTOP'; this.file = this.set.title; this.bpm = this.set.bpm;
      this.steps = this.parts.at(-1).end; this.length = mix.seconds;
    } else {
      const s = new Session(scores[key-1],key);
      this.parts = [new Part(s,key-1,0)];
      this.title = this.parts[0].title; this.file = `${String(key).padStart(2,'0')} - ${s.title}`; this.bpm = s.bpm;
      this.steps = s.steps; this.length = s.seconds(s.steps)+TAIL;
    }
    this.hear(look);
    this.survey();
    this.listen();
  }
  hear(look) { this.look = new Look(look); this.look.accent = p => this.accent(p); }
  step(seconds) { return seconds*this.bpm/15; }
  seconds(step) { return step*15/this.bpm; }

  lead(p) {
    let k = 0;
    this.parts.forEach((q,i) => { if (i && p >= q.start+HANDOVER) k = i; });
    return this.parts[k];
  }
  // The color of the leading track, blended after a handover.
  accent(p) {
    const q = this.lead(p), i = this.parts.indexOf(q), k = i ? Math.floor(12*clamp((p-q.start-HANDOVER)/12))/12 : 1;
    return k<1 ? blend(ACCENT[this.parts[i-1].face],ACCENT[q.face],k) : ACCENT[q.face];
  }
  next(p) { const q = this.parts[this.parts.indexOf(this.lead(p))+1]; return q && p>=q.start ? q : null; }

  // Altitude and bank, once per beat.
  survey() {
    const n = Math.ceil(this.steps/4)+2, power = [], lean = [];
    for (let b=0; b<n; ++b) {
      let full = 0, sum = 0, all = 1e-6;
      for (const q of this.parts) {
        const s = 4*b-q.start;
        if (s<0 || s>q.session.steps) continue;
        full = Math.max(full,q.session.full(s));
        for (const c of q.session.channels) {
          const w = Math.pow(10,(sense(c,'glow',s)-255)*3/255);
          sum += w*(c.pan[Math.floor(s/16)] || 0)/100; all += w;
        }
      }
      power.push(full); lean.push(sum/all);
    }
    const height = smooth(power,6), low = quantile(height,.01), high = quantile(height,.99);
    this.height = height.map(v => clamp((v-low)/(high-low)));
    this.power = smooth(power,1.5).map(v => clamp(v));
    const bank = smooth(lean,3), middle = quantile(bank,.5), most = Math.max(1e-6,quantile(bank.map(v => Math.abs(v-middle)),.95));
    this.bank = bank.map(v => clamp((v-middle)/most,-1.2,1.2));
    // The road under the flight. It runs slower through a break and faster at a
    // peak, and each track still starts where its music does.
    const speed = this.height.map((v,i) => .42+.5*v+.55*at(this.power,i));
    this.road = [0];
    this.parts.forEach((q,i) => {
      const from = q.start>>2, to = i+1<this.parts.length ? this.parts[i+1].start>>2 : n;
      const all = speed.slice(from,to).reduce((a,b) => a+b,0)/(to-from);
      for (let b=from; b<to; ++b) this.road[b+1] = this.road[b]+4*speed[b]/all;
    });
  }
  way(p) {
    const x = clamp(p/4,0,this.road.length-1.001), i = Math.floor(x);
    return this.road[i]+(this.road[i+1]-this.road[i])*(x-i);
  }
  altitude(p) { return at(this.height,p/4); }

  // What the tower says, in order.
  listen() {
    const calls = [];
    this.parts.forEach((q,i) => {
      calls.push({p:q.start,bar:0,text:i ? `${q.title} CHECKS IN` : 'CLEARED FOR TAKEOFF',tone:'blue'});
      if (i) calls.push({p:q.start+HANDOVER,bar:4,text:`HANDOVER TO ${q.title}`,tone:'blue'});
      for (const c of q.session.changes) {
        const enters = c.verb.startsWith('enter');
        calls.push({p:q.start+c.at,bar:c.bar,who:c.who,enters,text:`${c.who} ${enters ? 'ENTERS' : 'LEAVES'}`,tone:enters ? 'green' : c.who==='KICK' ? 'red' : null});
      }
    });
    calls.push({p:this.steps-1,bar:this.parts.at(-1).session.bars-1,text:'LANDED',tone:'blue'});
    this.calls = calls.sort((a,b) => a.p-b.p);
  }

  // The spans of a part around a step: is it in, since when, until when.
  phase(q, name, s) {
    const c = q.find[name];
    if (!c) return {there:false,since:1e6,left:1e6};
    let before = -1e6;
    for (const [a,b] of c.spans) {
      if (s < a-.3) return {there:false,since:s-before,left:a-s};
      if (s < b) return {there:true,since:s-a,left:b-s};
      before = b;
    }
    return {there:false,since:s-before,left:1e6};
  }
  caution(q, s, p) {
    const next = this.next(p), kick = this.phase(q,'kick',s), wait = left => left<1e5 ? `${Math.max(1,Math.ceil(left/16))} ${left>16 ? 'BARS' : 'BAR'} TO GO` : 'GLIDING';
    const bass = q.find.bass ? ['bass','sub'].map(n => this.phase(q,n,s)).reduce((a,b) => a.there ? a : b.there ? b : a.left<b.left ? a : b) : this.phase(q,'sub',s);
    if (p >= this.steps) return {lines:['LANDED','THANK YOU'],accent:'signal',level:1};
    if (next && p<next.start+HANDOVER) return {lines:['HANDOVER',`TO ${next.title}`],accent:'signal',level:1};
    if (!kick.there && s>0) return {lines:['THRUST OUT',wait(kick.left)],accent:'secondary',level:2};
    if (kick.since<64 && s>64) return {lines:['FULL THRUST','KICK IS BACK'],accent:'signal',level:1};
    if (bass.there && bass.since<64) return {lines:['BASS IS IN','LIFT'],accent:'signal',level:1};
    if (!bass.there) return {lines:['NO BASS',wait(bass.left)],accent:'neutral',level:0};
    return {lines:['CRUISING','ALL STEADY'],accent:'neutral',level:0};
  }

  // The title appears letter by letter when a track takes the lead. The set
  // opens with its own name.
  announce(q, p) {
    const i = this.parts.indexOf(q), write = (text,number,since,long) => since<0 || since>=long ? null :
      {text:text.slice(0,Math.ceil(Math.min(since+.01,(long-since)*2))),number};
    if (this.set && !i && p<64) return write(TITLE,'NONSTOP',p,62);
    return write(q.title,`${q.index+1} / 4`,p-q.start-(this.set ? HANDOVER : 0),this.set && !i ? 62 : 96);
  }

  // The part on the telemetry panel: the one chosen, the one that has just
  // entered, or each of the present parts in turn.
  follow(q, s, solo) {
    const all = q.session.channels, chosen = all.find(c => c.name===solo);
    if (chosen) return chosen;
    const here = all.filter(c => presence(c,s)), fresh = here.filter(c => c.count && c.spans.some(([a]) => a>4 && s>=a && s-a<64)).sort((a,b) => since(a,s)-since(b,s));
    const played = here.filter(c => c.count);
    return fresh[0] || played[Math.floor(s/64)%Math.max(1,played.length)] || here[0] || all[0];
  }
  telemetry(c, s, bar) {
    const i = c.count ? last(c,s) : -1, on = presence(c,s), at = row => row.length ? row[Math.min(bar,row.length-1)] : 0;
    const pitch = i>=0 && c.pitched ? c.pitch[i] : c.register, plane = position(c,s), ahead = position(c,s+1);
    const course = plane && ahead ? (Math.atan2(ahead.x-plane.x,ahead.y-plane.y)*180/Math.PI+360)%360 : 0;
    return {name:c.name,label:c.label,code:c.code,on,pitched:c.pitched,note:noteName(pitch),hz:440*2**((pitch-69)/12),height:Math.round(pitch*4),
            course,speed:rate(c,s)*10,squawk:c.squawk,strokes:Math.max(0,i+1),total:c.count,cycle:c.cycle,
            level:decibels(sense(c,'meter',s)),meter:100*sense(c,'meter',s)/255,peak:100*sense(c,'peak',s)/255,
            velocity:i>=0 ? Math.round(100*clamp(c.vel[i])) : 0,tone:i>=0 ? Math.round(100*clamp(c.tone[i])) : 0,
            pan:at(c.pan),echo:at(c.echo),room:at(c.room),hall:at(c.hall),duck:c.duck};
  }

  // Everything the consoles show at one moment. A track of the set may be
  // named to stay in the lead.
  read(seconds, solo = null) { return this.at(this.step(seconds),solo); }
  at(where, solo = null, q = null) {
    const p = clamp(where,0,this.step(this.length)), seconds = this.seconds(p);
    q ??= this.lead(p);
    const s = p-q.start, S = q.session;
    const bar = clamp(Math.floor(s/16),0,S.bars-1), height = this.altitude(p);
    const channels = S.channels.map(c => {
      const on = s<S.steps && presence(c,s), i = c.count ? last(c,s) : -1;
      const hit = i>=0 && s-c.at[i]<1.1 && c.vel[i]>.3, soon = !on && c.spans.some(([a]) => a>s && a-s<16);
      return {name:c.name,label:c.label,code:c.code,on,hit,soon,dim:solo && solo!==c.name,
              level:100*sense(c,'meter',s)/255,peak:100*sense(c,'peak',s)/255,db:decibels(sense(c,'meter',s))};
    });
    const focus = this.follow(q,s,solo), planes = [];
    for (const part of this.parts) {
      if (p<part.start || p>=part.end+36) continue;
      for (const c of part.session.channels) {
        // High parts move often and by little, low ones seldom.
        const step = Math.floor((p-part.start)/c.home.tick)*c.home.tick, at = position(c,step);
        if (!at) continue;
        const i = c.count ? last(c,step) : -1, there = at.state!=='out', hit = there && (i>=0 ? step-c.at[i]<1.4 && c.vel[i]>.3 : sense(c,'level',step)>c.top-30);
        planes.push({...at,id:part.index+c.name,c,step,at:part.start+step,kind:c.blip,code:c.code,hit,guest:part!==q,
                     fl:Math.round(4*(i>=0 && c.pitched ? c.pitch[i] : c.register)),speed:rate(c,step)*10,chosen:part===q && c===focus});
      }
    }
    const conflicts = [];
    for (let i=0; i<planes.length; ++i) for (let j=i+1; j<planes.length; ++j) {
      const a = planes[i], b = planes[j];
      if (a.state==='here' && b.state==='here' && Math.hypot(a.x-b.x,a.y-b.y)<12) conflicts.push([a,b]);
    }
    const window = [s-10,s+22];
    const tracks = q.lanes.map(c => {
      const events = [];
      for (let i=Math.max(0,last(c,window[0])); i<c.count && c.at[i]<=window[1]; ++i) {
        const d = c.at[i]-s;
        if (c.at[i] < window[0]) continue;
        events.push({time:c.at[i],shape:c.vel[i]<.4 ? 'dot' : c.mark,tone:solo && solo!==c.name ? 'muted' : d>0 ? 'blue' : d>-1.2 ? 'paper' : 'muted'});
      }
      return {id:c.name,label:c.code,events};
    });
    const k = this.calls.findLastIndex(c => c.p<=p);
    return {
      flight:this, look:this.look, way:this.way(p), seconds, p, s, part:q, next:this.next(p), title:q.title, accent:this.accent(p), bpm:this.set ? this.bpm : S.bpm, bar, bars:S.bars,
      beat:Math.floor(s/4)%4, six:Math.floor(s)%16, height, level:Math.round(20+height*390), power:at(this.power,p/4), bank:at(this.bank,p/4),
      climb:clamp((this.altitude(p+8)-this.altitude(p-8))*4,-1,1),
      channels, planes, conflicts, focus, telemetry:this.telemetry(focus,s,bar), window, tracks,
      radio:this.calls.slice(Math.max(0,k-15),k+1),
      ahead:this.calls.slice(k+1,k+9).map(c => ({...c,left:Math.max(1,Math.ceil((c.p-p)/16))})),
      caution:this.caution(q,s,p), announce:this.announce(q,p),
      cycles:S.cycles.map(c => ({n:c.cycle,at:((Math.floor(s)%c.cycle)+c.cycle)%c.cycle,label:c.code})), meet:S.meet,
      fraction:clamp(p/this.steps), left:Math.max(0,this.length-seconds),
    };
  }
}
const decibels = v => Math.round(60*(v/255-1));
const since = (c,s) => s-(c.spans.findLast(([a]) => a<=s)?.[0] ?? -1e6);
