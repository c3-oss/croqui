// The desk behind the filter, the drive, the echo and the loop. Until the first
// of them is used the sound goes straight from the file to the speakers.
export const REST = {low:0,high:100,res:0,drive:0,echo:0};
const HZ = v => 30*Math.pow(16000/30,v/100);

export class Desk {
  constructor(players) { this.players = players; this.graph = null; this.loop = 0; }
  build() {
    const context = new AudioContext({sampleRate:48000}), g = {context}, make = (name,node) => g[name] = node;
    const gain = (name,v = 1) => { make(name,context.createGain()).gain.value = v; return g[name]; };
    gain('dry'); gain('wet',0); gain('sum'); gain('main'); gain('clean'); gain('dirty',0);
    make('high',context.createBiquadFilter()).type = 'highpass'; make('low',context.createBiquadFilter()).type = 'lowpass';
    const bend = context.createWaveShaper(), curve = new Float32Array(2049);
    for (let i=0; i<2049; ++i) curve[i] = .5*Math.tanh(2.6*(i/1024-1));
    bend.curve = curve; bend.oversample = '2x';
    for (const audio of this.players) { const source = context.createMediaElementSource(audio); source.connect(g.dry); source.connect(g.high); }
    g.dry.connect(g.sum); g.high.connect(g.low).connect(g.clean).connect(g.wet).connect(g.sum);
    g.low.connect(bend).connect(g.dirty).connect(g.wet);
    g.sum.connect(g.main).connect(context.destination);
    // The echo keeps ringing after its send closes.
    const delay = make('delay',context.createDelay(2)), back = gain('back',.52), thin = context.createBiquadFilter();
    thin.type = 'highpass'; thin.frequency.value = 380;
    g.sum.connect(gain('send',0)).connect(delay).connect(thin).connect(back).connect(delay);
    thin.connect(gain('return',.8)).connect(context.destination);
    // The loop always records the last beat, and repeats it while it is held.
    const tape = make('tape',context.createDelay(2));
    g.sum.connect(gain('record')).connect(tape); tape.connect(gain('again',0)).connect(tape); tape.connect(gain('heard',0)).connect(context.destination);
    g.born = context.currentTime;
    return g;
  }
  // values run from 0 to 100, pads is a set of held pads.
  set(values, pads, bpm) {
    const v = {...REST,...values}, held = name => pads.has(name);
    if (held('lows')) v.low = Math.max(v.low,34);
    if (held('dive')) v.high = Math.min(v.high,36);
    if (held('echo')) v.echo = 100;
    const wet = v.low>0 || v.high<100 || v.drive>0, away = wet || v.echo>0 || held('loop');
    this.values = v;
    if (!away && !this.graph) return v;
    const g = this.graph ??= this.build(), now = g.context.currentTime, beat = 60/bpm;
    if (g.context.state==='suspended') g.context.resume();
    const to = (p,x,slow = .02) => { p.cancelScheduledValues(now); p.setTargetAtTime(x,now,slow); };
    to(g.dry.gain,wet ? 0 : 1); to(g.wet.gain,wet ? 1 : 0);
    to(g.high.frequency,v.low>0 ? HZ(v.low) : 10); to(g.low.frequency,v.high<100 ? HZ(v.high) : 22000,held('dive') ? .16 : .02);
    const q = 20*Math.log10(.707+v.res*.035); // the resonance is in decibels
    to(g.low.Q,v.high<100 ? q : -3); to(g.high.Q,v.low>0 ? q*.6 : -3);
    to(g.clean.gain,1-v.drive/100); to(g.dirty.gain,v.drive/100);
    to(g.send.gain,v.echo/100*.7); g.delay.delayTime.value = .75*beat;
    // A cycle in the audio graph adds one block of 128 samples to its delay.
    g.tape.delayTime.value = (Math.round(48000*beat)-128)/48000;
    const loop = held('loop');
    if (loop !== Boolean(this.loop)) {
      // A new desk needs one beat of tape before it can repeat it.
      const at = loop ? Math.max(now,g.born+beat+.02) : now;
      for (const [p,on,off] of [[g.main.gain,0,1],[g.record.gain,0,1],[g.again.gain,1,0],[g.heard.gain,1,0]]) { p.cancelScheduledValues(now); p.setTargetAtTime(loop ? on : off,at,.004); }
      this.loop = loop;
    }
    return v;
  }
  // How much of a band the filter lets through, for the picture.
  static through(v, band) {
    const x = 100*band/64, a = v.low>0 ? 1/(1+Math.exp((v.low-x)*.55)) : 1, b = v.high<100 ? 1/(1+Math.exp((x-v.high)*.55)) : 1;
    return a*b;
  }
}
