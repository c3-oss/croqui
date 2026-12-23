// The song's time. It follows the audio element and fills the gaps between
// its updates. Without audio it runs on its own.
export class Clock {
  constructor(audio) {
    this.audio = audio; this.silent = true; this.length = 0; this.running = false;
    this.now = 0; this.stamp = 0; this.seen = -1;
    audio.addEventListener('ended',() => { this.running = false; });
    audio.addEventListener('pause',() => { if (!this.silent && !audio.seeking) this.running = false; });
    audio.addEventListener('waiting',() => { if (!this.silent) this.running = false; });
    audio.addEventListener('playing',() => { this.running = true; });
  }
  load(url, length) {
    this.audio.pause(); this.running = false;
    this.length = length; this.now = 0; this.seen = -1; this.silent = !url;
    if (url) this.audio.src = url; else this.audio.removeAttribute('src');
  }
  get playing() { return this.silent ? this.running : !this.audio.paused; }
  async play() {
    if (this.now >= this.length-.05) this.seek(0);
    this.stamp = performance.now();
    if (this.silent) this.running = true;
    else await this.audio.play();
  }
  pause() { this.running = false; if (!this.silent) this.audio.pause(); }
  seek(t) {
    this.now = Math.min(Math.max(0,t),this.length); this.stamp = performance.now(); this.seen = -1;
    if (!this.silent) this.audio.currentTime = this.now;
  }
  tick(ms) {
    const past = Math.min(.25,(ms-this.stamp)/1000); this.stamp = ms;
    if (this.silent) {
      if (this.running) { this.now += past; if (this.now>=this.length) { this.now = this.length; this.running = false; } }
      return this.now;
    }
    const {audio} = this;
    if (audio.seeking) return this.now;
    const heard = audio.currentTime;
    if (!this.running || audio.paused) return this.now = heard;
    this.now += Math.max(0,past)*audio.playbackRate;
    if (heard !== this.seen) {
      // Small errors close gently, large ones at once.
      const off = heard-this.now;
      this.now += Math.abs(off)>.08 ? off : off*.12;
      this.seen = heard;
    } else this.now = Math.min(this.now,heard+.3);
    return this.now;
  }
}
