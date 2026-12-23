// The foundry's work list: four tracks, the four parts of the nonstop set and
// their join. A few workers run at a time, and Draht comes first.
import Worker from './worker.js?worker';
import {files} from '../files.js';
import {badge} from '../parts.js';
import {find, keep, open} from './store.js';

const WEIGHT = {bus:.3,limiter:3,spectrum:1.2,encoder:2.5}, STAGES = Object.keys(WEIGHT);
const weight = step => WEIGHT[step] ?? 1;
const size = bytes => `${(bytes/1e6).toFixed(1)} MB`;

class Job {
  state = $state('waiting'); // waiting, busy, done or failed
  at = $state(0);            // the step in work
  inside = $state(0);        // how far the encoder is
  rows = $state.raw([]);     // the level of every finished channel, bar by bar
  since = 0; began = 0; spent = 0; steps = []; total = 1;
  constructor(id, line, title, steps) { Object.assign(this,{id,line,title,steps,total:steps.reduce((n,s) => n+weight(s),0)}); }
  get step() { return this.steps[this.at]; }
  get before() { return this.steps.slice(0,this.at).reduce((n,s) => n+weight(s),0); }
  move(to) { this.at = to; this.since = performance.now(); this.inside = 0; }
  // The share of the step in work is a guess from the pace so far.
  within(now, pace) { return this.step==='encoder' && this.inside ? this.inside : 1-Math.exp(-(now-this.since)/1000/(pace*weight(this.step))); }
  share(now, pace) { return this.state==='done' ? 1 : this.state==='busy' ? Math.min(1,(this.before+.96*weight(this.step)*this.within(now,pace))/this.total) : 0; }
}

export class Works {
  lines = $state.raw([]); wave = $state.raw(null); made = $state.raw({});
  jobs = []; pace = 1.2; base = 0; began = performance.now(); #sent = new Map(); #busy = 0; #join = null; #urls = {};

  constructor(scores, mix) {
    this.scores = scores; this.mix = mix; this.titles = [...scores.map(s => s.title),'Nonstop'];
    const names = s => s.channels.map(c => c.name);
    this.jobs = [...scores.map((s,i) => new Job(`${i+1}`,i,s.title,[...names(s),...STAGES])),
                 ...mix.tracks.map((t,i) => new Job(`p${i}`,4,t.title,[...names(scores[t.number-1]),'bus'])),
                 new Job('5',4,'Nonstop',['limiter','spectrum','encoder'])];
    this.cores = navigator.hardwareConcurrency || 4; this.memory = navigator.deviceMemory || 8;
    // One worker takes about a gigabyte.
    this.crew = Math.max(1,Math.min(4,Math.floor(this.cores/2),Math.floor(this.memory/4)));
    this.playsOpus = Boolean(new Audio().canPlayType('audio/ogg; codecs=opus'));
  }
  job(id) { return this.jobs.find(j => j.id===id); }
  log(who, text, tone = null) { this.lines = [...this.lines.slice(-60),{at:(performance.now()-this.began)/1000,who,text,tone}]; }

  // True when everything is here from an earlier visit.
  async recall(version) {
    await open(version);
    const found = await Promise.all([1,2,3,4,5].map(find));
    found.forEach((piece,i) => { if (piece) this.#take(i+1,piece); });
    if (this.made[5]) for (const j of this.jobs) if (j.line===4) j.state = 'done';
    return found.every(Boolean);
  }
  #take(key, piece) { this.made = {...this.made,[key]:piece}; this.job(`${key}`).state = 'done'; }

  start() {
    this.began = performance.now(); this.base = this.share();
    this.log('FOUNDRY',`${this.cores} CORES. ${this.crew} ${this.crew>1 ? 'WORKERS' : 'WORKER'} AT A TIME`);
    this.log('FOUNDRY',this.playsOpus && globalThis.AudioEncoder ? 'OUTPUT IS OPUS, 192 KBPS' : 'OUTPUT IS WAV, 16 BITS');
    for (const key of Object.keys(this.made)) this.log(this.titles[key-1],'FOUND FROM THE LAST VISIT','green');
    this.#next();
  }
  #next() {
    for (const j of this.jobs) {
      if (this.#busy>=this.crew) return;
      if (j.state!=='waiting' || j.id==='5') continue;
      this.#open(j);
      const number = Number(j.id.slice(-1));
      j.worker.postMessage(j.line<4 ? {job:'track',number,title:j.title,middle:240*96.25/this.scores[number-1].bpm,playsOpus:this.playsOpus} : {job:'part',number});
    }
  }
  #open(j) {
    ++this.#busy;
    j.state = 'busy'; j.began = performance.now(); j.move(0);
    j.worker ??= this.#hire(j);
    this.log(j.title,j.line<4 ? `${this.scores[j.line].bars} BARS AT ${this.scores[j.line].bpm} BPM` : j.id==='5' ? 'JOINING THE FOUR PARTS' : 'AGAIN AT 137 BPM FOR THE SET');
  }
  #hire(j) {
    const w = new Worker();
    w.onmessage = e => this.#hear(j,e.data);
    w.onerror = e => { e.preventDefault?.(); this.#fail(j,e.message || 'THE WORKER STOPPED'); };
    return w;
  }
  #close(j, state) { j.worker?.terminate(); j.worker = null; if (j.state==='busy') --this.#busy; j.state = state; }

  #hear(j, m) {
    if (j.state==='failed' || !j.worker) return;
    const spent = (performance.now()-j.since)/1000, was = j.step;
    if (m.kind==='channel') {
      j.rows = [...j.rows,m.row]; j.move(j.steps.indexOf(m.name)+1);
      this.pace += .25*(spent-this.pace);
      if (m.wave) this.wave = {data:m.wave,name:badge(m.name).label,title:j.title,line:j.line};
      if (j.line<4) { const n = this.scores[j.line].channels.find(c => c.name===m.name).notes.length; this.log(j.title,`${badge(m.name).label}, ${n ? `${n} STROKES` : 'HELD SOUND'}, ${spent.toFixed(1)} S`); }
    } else if (m.kind==='stage') {
      j.move(j.steps.indexOf(m.name));
      if (m.name==='limiter') this.log(j.title,'LIMITER TO -10 LUFS');
      if (m.name==='spectrum') this.log(j.title,'SPECTRUM, 64 BANDS');
      if (m.name==='encoder') this.log(j.title,'ENCODER');
    } else if (m.kind==='encoded') j.inside = m.share;
    else if (m.kind==='made') {
      const key = Number(j.id), piece = {sound:m.sound,look:m.look};
      this.#close(j,'done'); this.#take(key,piece);
      this.log(j.title,`READY. ${size(m.sound.size)} IN ${((performance.now()-j.began)/1000).toFixed(0)} S`,'green');
      keep(key,piece).then(kept => { if (!kept) this.log(j.title,'NO ROOM TO KEEP IT FOR LATER','pink'); });
      this.#next();
    } else if (m.kind==='part') {
      this.#close(j,'done');
      const join = this.job('5');
      if (join.state==='failed') return this.#next();
      if (!join.worker) { join.worker = this.#hire(join); join.worker.postMessage({job:'begin'}); }
      join.worker.postMessage({job:'lay',number:m.number,L:m.L,R:m.R},[m.L.buffer,m.R.buffer]);
      if (this.jobs.every(i => i.line!==4 || i===join || i.state==='done')) { this.#open(join); join.worker.postMessage({job:'join',title:'Große Maschinen (Nonstop)',playsOpus:this.playsOpus}); }
      this.#next();
    } else if (m.kind==='failed') this.#fail(j,m.line);
  }
  // A piece that cannot be made here comes from the finished files.
  #fail(j, why) {
    if (j.state==='failed') return;
    console.warn(j.title,why);
    this.log(j.title,'COULD NOT BE MADE HERE. TAKING THE FINISHED FILE','red');
    for (const i of j.line===4 ? this.jobs.filter(i => i.line===4) : [j]) if (i.state!=='done' || i.id==='5') this.#close(i,'failed');
    const key = j.line+1;
    this.made = {...this.made,[key]:'file'};
    this.#next();
  }
  // Leaves the rest to the finished files.
  skip() {
    for (const j of this.jobs) if (j.state!=='done') this.#close(j,'failed');
    this.made = Object.fromEntries([1,2,3,4,5].map(k => [k,this.made[k] || 'file']));
  }

  // How far one line of the five, or the whole list, has come.
  share(line, now = performance.now()) {
    const all = line===undefined ? this.jobs : this.jobs.filter(j => j.line===line);
    let sum = 0, total = 0;
    for (const j of all) { sum += j.total*(this.made[j.line+1] ? 1 : j.share(now,this.pace)); total += j.total; }
    return sum/total;
  }
  get complete() { return [1,2,3,4,5].every(k => this.made[k]); }

  // What the console asks for.
  has(key) { return Boolean(this.made[key]); }
  get note() { return this.complete ? '' : `FOUNDRY ${Object.keys(this.made).length}/5`; }
  look(key) { const p = this.made[key]; return p?.look ? p.look.slice(0) : files.look(key); }
  sound(key, name) { const p = this.made[key]; return p?.sound ? this.#urls[key] ??= URL.createObjectURL(p.sound) : files.sound(key,name); }
}
