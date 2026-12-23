// Reads the scores and works out what the picture needs to know: when each
// part is present, how it cycles, how high it sits and how loud the song is.
const labels = {
  kick:'kick', shadow:'rumble', wire:'wire', hot:'embers', string:'string', roll:'roll', rolling:'rolling',
  bass:'bass', sub:'bass', trunk:'bass', basket:'caxixi', shaker:'shaker', hats:'hi-hat', ride:'ride',
  skin:'conga', pipe:'pipe', clap:'clap', snap:'snap', drone:'drone', hum:'hum', organ:'organ',
  tamborim:'tamborim', surdo:'surdo', first:'first', second:'second', snare:'snare', cuica:'cuica',
  comp:'strings', cup:'agogo', bell:'agogo', slabs:'clappers', three:'three', five:'five',
  seven:'seven', glass:'glass', summit:'big glass', floor:'long note', stick:'claves', iron:'iron', breath:'breath', chant:'chant',
  below:'low chant', word:'word', reply:'reply',
};
// kind: figure, lamp, and the register of parts that have no pitch.
const kinds = {
  Kick:['kick',0,24], Hat:['hat',2,102], Ride:['ride',2,99], Shaker:['shaker',2,96], Clap:['clap',0,80],
  Snare:['snare',0,74], Body:['',0,60], Cuica:['cuica',4,74], Growl:['growl',4,43], Creak:['creak',4,62],
  Wire:['wire',3,50], Strum:['strum',3,56], Whip:['whip',3,66], Throat:['throat',4,50], Sub:['cone',1,30],
  Trunk:['trunk',1,32], Fm:['tube',1,44], Mono:['radio',1,43], Gate:['gate',3,60], Pair:['pair',3,57],
  Stab:['stab',3,60], Organ:['organ',3,60], Key:['keys',3,57], Drone:['fridge',5,40], Air:['curtain',5,90],
};
const bodies = {
  skin:['conga',0], conga:['conga',0], tamborim:['tamborim',0], surdo:['surdo',0], first:['surdo',0], second:['surdo',0],
  tom:['surdo',0], pipe:['pipes',2], cup:['agogo',2], bell:['agogo',2], agogo:['agogo',2], glass:['glass',2], summit:['glass',2],
  stick:['clave',0], clave:['clave',0], wood:['clave',0], iron:['rail',2], anvil:['rail',2], slabs:['slabs',0], slab:['slabs',0],
};
const named = { shadow:['shadow',0,26], organ:['organ',5,42], basket:['basket',2,95], hot:['valve',3,64] };

const median = a => a.length ? Float64Array.from(a).sort()[a.length>>1] : 0;
const gcd = (a,b) => b ? gcd(b,a%b) : a;
export const lcm = (a,b) => a/gcd(a,b)*b;
export const clamp = (x,a = 0,b = 1) => x<a ? a : x>b ? b : x;
export const ease = x => { x = clamp(x); return x*x*(3-2*x); };

function decode(text) {
  const raw = atob(text || ''), out = new Uint8Array(raw.length);
  for (let i=0; i<raw.length; ++i) out[i] = raw.charCodeAt(i);
  return out;
}

function ramp(points, step) {
  if (!points.length || step<points[0][0]) return points[0]?.[1] ?? 0;
  const i = points.findLastIndex(p => p[0]<=step), [a,x] = points[i], next = points[i+1];
  return next ? x+(next[1]-x)*(step-a)/(next[0]-a) : x;
}

// An unnamed struck body is judged by its pitch.
function identify(name, kind, pitch) {
  if (named[name]) return named[name];
  if (kind === 'Body') {
    const [figure,lamp] = bodies[name] || (pitch<52 ? ['surdo',0] : pitch<66 ? ['conga',0] : pitch<76 ? ['pipes',2] : ['agogo',2]);
    return [figure,lamp,60];
  }
  return kinds[kind] || ['valve',5,60];
}

// The shortest cycle that the strokes repeat, in sixteenths. Zero if none.
function cycle(steps, spans) {
  const on = new Set(steps);
  if (steps.length < 12) return 0;
  const end = new Map();
  for (const [a,b] of spans) for (let n=Math.floor(a); n<=b; ++n) end.set(n,b);
  for (let p=2; p<=64; ++p) {
    let hit = 0, all = 0;
    for (const n of on) if (n+p <= (end.get(n) ?? 0)) { ++all; if (on.has(n+p)) ++hit; }
    if (all>8 && hit>.93*all && on.size<.95*(steps.at(-1)-steps[0])) return p;
  }
  return 0;
}

// A set may fade a channel and bring it in early, before the track's first step.
function read(raw, steps, plan) {
  const pre = plan?.pre || 0, fades = plan?.fades.filter(f => f.channel===raw.name) || [], guest = plan?.guests.get(raw.name);
  const gain = step => fades.reduce((sum,f) => sum+ramp(f.db,step),0);
  const own = decode(raw.level), level = new Uint8Array(pre*4+own.length);
  own.forEach((v,i) => { if (v) level[pre*4+i] = Math.max(0,v+gain(i/4)*4.25); });
  let notes = (raw.notes || []).filter(x => gain(x[0])>-36);
  if (guest) {
    const {shift,from,to} = guest;
    for (let i=from*4; i<to*4; ++i) { const k = i+4*(shift+pre); if (k>=0) level[k] = Math.max(level[k] || 0,own[i] || 0); }
    notes.push(...(raw.notes || []).filter(x => x[0]>=from-.1 && x[0]<to-.1 && x[0]+shift<-.1).map(x => [x[0]+shift,...x.slice(1)]));
  }
  notes.sort((a,b) => a[0]-b[0]);
  const n = notes.length;
  const pick = k => Float32Array.from(notes,x => x[k]);
  const c = {name:raw.name || '', kind:raw.kind || '', pan:raw.pan || [], level, pre, count:n,
             at:pick(0), len:pick(1), pitch:pick(2), vel:pick(3), tone:pick(4), cursor:0};
  for (const k of ['echo','room','hall']) c[k] = raw[k] || [];
  c.duck = raw.duck || 0;
  c.label = labels[c.name] || c.name || 'unnamed';

  const pitches = Array.from(c.pitch).filter(p => p>0);
  c.low = Math.min(...pitches,127); c.high = Math.max(...pitches,0);
  c.pitched = pitches.length>0 && c.high>c.low;
  c.scale = [...new Set(pitches.map(Math.round))].sort((a,b) => a-b);
  const [figure,lamp,register] = identify(c.name,c.kind,median(pitches));
  c.figure = figure; c.lamp = lamp;
  c.register = pitches.length && c.kind!=='Whip' ? median(pitches) : register;
  c.meanPan = c.pan.length ? c.pan.reduce((a,b) => a+b,0)/c.pan.length/100 : 0;

  // Meters fall slowly, glows slower still.
  const m = c.level.length;
  c.top = Math.max(1,...sample(c.level,1));
  c.meter = new Uint8Array(m); c.peak = new Uint8Array(m); c.glow = new Uint8Array(m);
  let a = 0, b = 0, held = 0, g = 0;
  for (let i=0; i<m; ++i) {
    const v = c.level[i];
    a = Math.max(v,a-7); c.meter[i] = a;
    if (v>=b) { b = v; held = 0; } else if (++held>12) b = Math.max(0,b-4);
    c.peak[i] = b;
    g = Math.max(v,g-2.2); c.glow[i] = g;
  }

  c.spans = n ? played(c) : heard(c);
  for (const s of c.spans) s[1] = Math.min(s[1],steps);
  c.grid = Array.from(c.at,x => Math.floor(x+.35));
  c.cycle = n ? cycle(c.grid,c.spans) : 0;
  return c;
}
function* sample(a, k) { for (let i=0; i<a.length; i+=k) yield a[i]; }

function played(c) {
  const gaps = [];
  for (let i=1; i<c.count; ++i) gaps.push(c.at[i]-c.at[i-1]);
  gaps.sort((a,b) => a-b);
  // Sparse parts may wait longer between strokes and still be there.
  const wait = clamp(1.35*(gaps[Math.floor(gaps.length*.9)] || 0),13,60), spans = [];
  for (let i=0; i<c.count; ++i) {
    const a = c.at[i], b = a+Math.max(c.len[i],1), s = spans.at(-1);
    if (s && a-s[1] <= wait) s[1] = Math.max(s[1],b); else spans.push([a,b]);
  }
  // A part stays while its last note rings.
  spans.forEach((s,k) => {
    const end = Math.min(s[1]+48,(spans[k+1] || [1e9])[0]-5);
    while (s[1]<end && sense(c,'level',s[1]) > c.top-105) s[1] += .5;
  });
  return spans;
}
function heard(c) {
  const floor = Math.max(38,c.top-128), spans = [];
  for (let i=0; i<c.level.length; ++i) {
    if (c.level[i] < floor) continue;
    const a = i/4-c.pre, s = spans.at(-1);
    if (s && a-s[1] <= 12) s[1] = a+.25; else spans.push([a,a+.25]);
  }
  return spans.filter(s => s[1]-s[0]>1);
}

export class Session {
  constructor(raw, number, plan) {
    this.pre = plan?.pre || 0;
    this.ride = (raw.ride || []).map((dB,bar) => [16*bar,dB]);
    this.number = number; this.title = raw.title || `Track ${number}`;
    this.bpm = raw.bpm || 120; this.bars = raw.bars || 1; this.steps = this.bars*16;
    this.channels = (raw.channels || []).map(c => read(c,this.steps,plan));
    const named = name => this.channels.find(c => c.name===name);
    if ((named('trunk') || named('sub')) && named('bass')) named('bass').label = 'upper bass';
    // High parts on top, as in the house.
    this.channels.sort((a,b) => b.register-a.register);
    this.measure();
    this.findCycles();
    this.findChanges();
    this.wire = this.channels.find(c => c.kind==='Wire');
    this.whip = this.channels.find(c => c.kind==='Whip');
  }
  seconds(step) { return step*15/this.bpm; }

  // How full the song is, from 0 to 1. It jumps at a drop and lets go slowly.
  // The ride counts twice: a held-back passage can have more parts than the peak.
  measure() {
    const n = this.pre+this.steps+1, sum = new Float32Array(n), count = new Float32Array(n);
    for (const c of this.channels) {
      for (let i=0; i<n; ++i) for (let k=0; k<4; ++k) sum[i] += Math.pow(10,(c.level[4*i+k] || 0)*6/255-6)/4;
      for (const [a,b] of c.spans) for (let i=Math.max(0,Math.round(a+this.pre)); i<b+this.pre && i<n; ++i) count[i] += 1;
    }
    const smooth = sum.map((_,i) => { let s = 0; for (let k=0; k<8; ++k) s += sum[Math.min(n-1,i+k)]; return 10*Math.log10(s/8+1e-7)+2*ramp(this.ride,i-this.pre); });
    const top = Float32Array.from(smooth).sort()[Math.floor(n*.98)], most = Math.max(1,...count);
    this.energy = new Float32Array(n);
    let e = 0;
    for (let i=0; i<n; ++i) {
      const goal = clamp(1+(smooth[i]-top)/15)*(.6+.4*count[i]/most);
      e += (goal-e)*(goal>e ? .75 : .16);
      this.energy[i] = e;
    }
    // Ordinary passages stay at half light, so a peak has somewhere to go.
    const peak = Float32Array.from(this.energy).sort()[Math.floor(n*.985)] || 1;
    this.energy = this.energy.map(x => Math.pow(Math.min(1,x/peak),2.2));
  }
  full(step) {
    const x = clamp(step+this.pre,0,this.energy.length-1.001), i = Math.floor(x);
    return this.energy[i]+(this.energy[i+1]-this.energy[i])*(x-i);
  }

  // Cycles that slide against the bar, as long as their meeting stays in reach.
  findCycles() {
    const odd = new Map();
    for (const c of this.channels)
      if (c.cycle>2 && c.cycle<=21 && 16%c.cycle && c.cycle%2 && !odd.has(c.cycle)) odd.set(c.cycle,c);
    this.cycles = []; this.meet = 1;
    for (const [p,c] of [...odd].sort((a,b) => a[0]-b[0])) {
      if (lcm(this.meet,p) > 160) break;
      this.meet = lcm(this.meet,p); this.cycles.push(c);
    }
    if (this.cycles.length < 2) { this.cycles = []; this.meet = 0; }
  }

  // Entrances and exits in order. Short breaths inside a part do not count.
  findChanges() {
    this.changes = [];
    for (const c of this.channels) c.spans.forEach(([a,b],i) => {
      const before = a-(c.spans[i-1]?.[1] ?? -99), after = (c.spans[i+1]?.[0] ?? 1e9)-b;
      for (const [at,verb,rest] of [[a,'enter ',before],[b,'exit ',after]])
        if (at>=4 && at<=this.steps-8 && rest>=24) this.changes.push({at,verb,who:c.label,bar:Math.floor(at/16+.12)});
    });
    this.changes.sort((a,b) => a.bar-b.bar || a.verb.localeCompare(b.verb) || a.at-b.at);
  }

  // After the wire snaps it stays broken until it sings an open note again.
  broken(step) {
    const {wire,whip} = this;
    if (!wire || !whip) return -1;
    const i = last(whip,step);
    if (i < 0) return -1;
    for (let k=last(wire,step); k>=0 && wire.at[k]>whip.at[i]; --k) if (wire.tone[k] > .5) return -1;
    return step-whip.at[i];
  }
}

// Index of the last note struck at or before a step.
export function last(c, step) {
  let i = c.cursor;
  if (i>=c.count || (i>=0 && c.at[i]>step)) {
    let a = 0, b = c.count;
    while (a < b) { const m = (a+b)>>1; if (c.at[m] <= step) a = m+1; else b = m; }
    i = a-1;
  }
  while (i+1<c.count && c.at[i+1]<=step) ++i;
  c.cursor = Math.max(0,i);
  return i;
}
export function presence(c, step) {
  for (const [a,b] of c.spans) if (step>=a-.3 && step<b) return true;
  return false;
}
// How far the shutter is up. It rises in the beat before the part enters.
export function openness(c, step) {
  let o = 0;
  for (const [a,b] of c.spans) {
    if (step < a-4) break;
    o = Math.max(o,Math.min(a<1 ? 1 : ease((step-a+4)/4),1-ease((step-b-2)/5)));
  }
  return o;
}
// Level, meter, peak or glow of a channel at a step.
export const sense = (c,key,step) => c[key][Math.floor((step+c.pre)*4)] || 0;

export class Mix {
  constructor(raw, scores) {
    this.title = raw.title || 'Nonstop'; this.bpm = raw.bpm || 120; this.length = raw.length || 1;
    this.tracks = (raw.tracks || []).filter(t => scores[t.number-1]).map(t => {
      const fades = (raw.fades || []).filter(f => f.number===t.number);
      const guests = new Map((raw.guests || []).filter(g => g.number===t.number)
        .map(g => [g.channel,{shift:g.at-t.at,from:g.from,to:g.to}]));
      const pre = Math.max(0,...[...guests.values()].map(g => -g.shift-g.from));
      return {...t,first:t.at+t.from-pre,last:t.at+t.to,session:new Session(scores[t.number-1],t.number,{fades,guests,pre})};
    }).sort((a,b) => a.first-b.first);
    this.tempo = raw.tempo?.length ? raw.tempo : [[0,this.bpm]];
    // Seconds at each tempo point. The tempo is a straight line over position.
    this.marks = [0];
    for (let i=1; i<this.tempo.length; ++i) this.marks.push(this.marks[i-1]+this.stretch(i-1,this.tempo[i][0]));
    this.lead = this.tempo[0][0]*15/this.tempo[0][1];
  }
  stretch(i, p) {
    const [a,x] = this.tempo[i], [b,y] = this.tempo[i+1] || [a+1,x], k = (y-x)/(b-a);
    return Math.abs(k)<1e-9 ? (p-a)*15/x : 15/k*Math.log((x+k*(p-a))/x);
  }
  tempoAt(p) {
    let i = this.tempo.findLastIndex(t => t[0]<=p);
    if (i < 0) return this.tempo[0][1];
    const [a,x] = this.tempo[i], next = this.tempo[i+1];
    return next ? x+(next[1]-x)*(p-a)/(next[0]-a) : x;
  }
  seconds(p) {
    const i = this.tempo.findLastIndex(t => t[0]<=p);
    return i<0 ? p*15/this.tempo[0][1] : this.lead+this.marks[i]+this.stretch(i,p);
  }
  step(seconds) {
    const t = seconds-this.lead, i = this.marks.findLastIndex(m => m<=t);
    if (t<0 || i<0) return seconds*this.tempo[0][1]/15;
    const [a,x] = this.tempo[i], next = this.tempo[i+1], k = next ? (next[1]-x)/(next[0]-a) : 0, u = t-this.marks[i];
    return Math.abs(k)<1e-9 ? a+u*x/15 : a+x*(Math.exp(k*u/15)-1)/k;
  }
}
