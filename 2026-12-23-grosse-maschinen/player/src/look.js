// What the finished audio looks like, as measured by spectrum.h: four frames
// per sixteenth, each with 64 bands, 64 points of the middle and of the side
// signal, and the levels of left, right and both.
export const BANDS = 64, POINTS = 64;
const SIZE = BANDS+2*POINTS+4, LOW = 30, HIGH = 16000;

export const hertz = band => LOW*Math.pow(HIGH/LOW,band/BANDS);
export const bandAt = hz => BANDS*Math.log(hz/LOW)/Math.log(HIGH/LOW);
const NOTES = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'];
export const noteName = midi => `${NOTES[((Math.round(midi)%12)+12)%12]}${Math.floor(Math.round(midi)/12)-1}`;

const FADE = 1e-3, REACH = 192; // the longest history on screen, in sixteenths

export class Look {
  constructor(buffer) {
    this.data = new Uint8Array(buffer || 0); this.frames = Math.floor(this.data.length/SIZE);
    this.none = new Uint8Array(SIZE); this.depth = 0;
    // The loudness of every beat, for the charts of the whole track.
    this.beats = Array.from({length:Math.ceil(this.frames/16)},(_,b) => {
      let top = 0;
      for (let i=16*b; i<Math.min(this.frames,16*b+16); ++i) top += this.data[i*SIZE+SIZE-2];
      return top/16;
    });
  }
  newest() { return this; }
  frame(step) {
    const i = Math.floor(step*4);
    return i<0 || i>=this.frames ? this.none : this.data.subarray(i*SIZE,(i+1)*SIZE);
  }
  bands(step) { return this.frame(step).subarray(0,BANDS); }
  // The mean of the bands over an eighth note, for pictures that move slowly.
  calm(step, span = 2) {
    const out = new Uint8Array(BANDS), n = 4*span;
    const all = Array.from({length:n},(_,k) => this.frame(step+k/4+1e-3));
    for (let i=0; i<BANDS; ++i) { let sum = 0; for (const f of all) sum += f[i]; out[i] = sum/n; }
    return out;
  }
  middle(step) { return this.frame(step).subarray(BANDS,BANDS+POINTS); }
  side(step) { return this.frame(step).subarray(BANDS+POINTS,BANDS+2*POINTS); }
  levels(step) {
    const f = this.frame(step), db = v => 48*(v/255-1);
    return {left:db(f[SIZE-4]),right:db(f[SIZE-3]),both:db(f[SIZE-2])};
  }
  // The highest level since a moment before, for a mark that falls slowly.
  held(step, key, back = 12) {
    let top = -48;
    for (let i=0; i<back; ++i) top = Math.max(top,this.levels(step-i/2)[key]-i*.35);
    return top;
  }
  // The strongest separate peaks, loudest first.
  peaks(step, count = 3) {
    const b = this.bands(step), all = [];
    for (let i=1; i<BANDS-1; ++i) if (b[i]>60 && b[i]>=b[i-1] && b[i]>b[i+1]) all.push([b[i],hertz(i+.5)]);
    all.sort((x,y) => y[0]-x[0]);
    return all.slice(0,count).map(([v,hz]) => ({hz,level:v/255}));
  }
  // How alike left and right are: 1 for mono, 0 for unrelated.
  likeness(step) {
    const m = this.middle(step), s = this.side(step);
    let mm = 1e-6, ss = 0;
    for (let i=0; i<POINTS; ++i) { mm += ((m[i]-127.5)*2)**2; ss += (s[i]-127.5)**2; }
    return (mm-ss)/(mm+ss);
  }
}

// Two sounds joined where one track hands over to the next. Steps count from
// the start of the second, and the first is shift steps further on.
export class Splice extends Look {
  constructor(a, b, shift, from, length) { super(); a = a.newest(from+shift); if (a.depth>23) a = a.b; this.depth = a.depth+1; Object.assign(this,{a,b,shift,from,length}); }
  newest(step) { return step>this.from+this.length+REACH ? this.b : this; }
  share(step) { return step<this.from ? 0 : this.length ? (step-this.from)/this.length : 1; }
  accent(step) { return this.share(step)<.5 ? this.a.accent(step+this.shift) : this.b.accent(step); }
  frame(step) {
    const k = this.share(step);
    if (k<=0) return this.a.frame(step+this.shift);
    if (k>=1) return this.b.frame(step);
    const x = this.a.frame(step+this.shift), y = this.b.frame(step), out = new Uint8Array(SIZE);
    // Bands and levels are in decibels, the points in between are samples.
    const quiet = g => 20*Math.log10(g+FADE)*255/54, u = quiet(1-k), v = quiet(k);
    for (let i=0; i<SIZE; ++i) out[i] = i<BANDS || i>=SIZE-4 ? Math.max(0,x[i]+u,y[i]+v) : x[i]*(1-k)+y[i]*k;
    return out;
  }
}
