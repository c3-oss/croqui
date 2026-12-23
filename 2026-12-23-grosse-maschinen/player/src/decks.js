// Two decks. The next track gets ready on one while the other plays, starts on
// a beat, and takes over while the old one leaves at the same tempo.
import {Clock} from '../../apartments/clock.js';
import {clamp} from '../../apartments/score.js';

const DIP = 35, RISE = 90; // milliseconds
const SILENCE = 'data:audio/wav;base64,UklGRiYAAABXQVZFZm10IBAAAAABAAEAgLsAAAB3AQACABAAZGF0YQIAAAAAAA==';
const gain = k => Math.pow(clamp(k),.7);

export class Decks {
  constructor() {
    this.all = [0,1].map(() => { const audio = new Audio(); audio.preload = 'auto'; audio.preservesPitch = false; return {audio,clock:new Clock(audio),url:null}; });
    [this.main,this.spare] = this.all;
    this.volume = 1; this.pass = null; this.aim = null; this.dip = 1; this.stamp = 0; this.opened = false;
    this.early = .05; // seconds that a start takes, learned from each one
  }
  get now() { return this.aim ?? this.main.clock.now; }
  get playing() { return this.main.clock.playing; }

  load(url, length, at = 0) {
    const d = this.spare;
    if (this.pass?.old===d) this.finish();
    d.clock.load(url,length); d.url = url; d.audio.playbackRate = 1;
    if (at) d.clock.seek(at);
  }
  // Enough of the spare deck's sound is there to start it.
  ready(limit = 8000) {
    const {audio,url} = this.spare;
    if (!url || audio.readyState>2) return Promise.resolve();
    return new Promise(yes => {
      const done = () => { clearTimeout(timer); for (const e of ['canplay','error']) audio.removeEventListener(e,done); yes(); }, timer = setTimeout(done,limit);
      for (const e of ['canplay','error']) audio.addEventListener(e,done);
    });
  }
  // Waits for the main deck's next beat, or for a given moment of it.
  until(bpm, moment = null) {
    const beat = 60/bpm, now = this.main.clock.now, left = (moment ?? Math.ceil(now/beat+.1)*beat)-now-this.early;
    return new Promise(yes => setTimeout(yes,Math.max(0,1000*left)));
  }
  // The spare deck takes over. ring keeps the old one at full level to its end.
  start({go, tempo = 1, bpm = 120, long = 1, ring = false}) {
    const old = this.main, now = performance.now(), both = go && old.clock.playing;
    if (this.pass) this.finish();
    this.main = this.spare; this.spare = old; this.aim = null; this.dip = 1;
    this.pass = {old,both,ring,began:now,long:1000*long,k:0};
    if (both && !ring) old.audio.playbackRate = tempo; else if (!both) old.clock.pause();
    this.levels();
    if (both && !ring) setTimeout(() => this.align(old,bpm),260);
    return go ? this.main.clock.play() : Promise.resolve();
  }
  // Both kicks land together: the new track makes up what its start took.
  align(old, bpm) {
    const {audio} = this.main, beat = 60/bpm;
    if (this.pass?.old!==old || audio.paused || old.audio.paused) return;
    const phase = a => a.currentTime/a.playbackRate/beat, off = phase(old.audio)-phase(audio), late = (off-Math.round(off))*beat;
    this.early = clamp(this.early+.7*late,0,.15);
    if (Math.abs(late)<.003) return;
    const rate = 1+clamp(late/.5,-.08,.08);
    audio.playbackRate = rate;
    setTimeout(() => { audio.playbackRate = 1; },Math.min(1000,Math.abs(1000*late/(rate-1))));
  }
  // A passage that something else waits for ends early.
  hurry() {
    const p = this.pass, now = performance.now();
    if (p && (1-p.k)*p.long>250) { p.long = 250/(1-p.k); p.began = now-p.k*p.long; }
  }
  finish() {
    const {old} = this.pass;
    old.clock.pause(); old.audio.playbackRate = 1; this.pass = null;
    this.levels();
  }
  pause() { this.main.clock.pause(); if (this.pass) this.pass.old.clock.pause(); }
  // Safari lets a page start only the players that a gesture has started.
  play() {
    if (!this.opened) {
      this.opened = true;
      const {audio,url} = this.spare;
      if (!url) { audio.src = SILENCE; audio.play().then(() => { if (!this.spare.url) audio.pause(); },() => {}); }
    }
    return this.main.clock.play();
  }
  // The sound dips for a moment around a jump. jumped tells when it is made.
  seek(t, jumped) {
    this.jumped = jumped;
    if (this.playing && !this.main.clock.silent) this.aim = t; else { this.aim = null; this.leap(t); }
  }
  leap(t) { const from = this.main.clock.now; this.main.clock.seek(t); this.jumped?.(from,this.main.clock.now); }
  tick(ms) {
    const past = Math.min(100,ms-this.stamp); this.stamp = ms;
    this.main.clock.tick(ms);
    if (this.aim!==null) {
      this.dip = Math.max(0,this.dip-past/DIP);
      if (!this.dip) { const t = this.aim; this.aim = null; this.leap(t); }
    } else if (this.dip<1 && !this.main.audio.seeking) this.dip = Math.min(1,this.dip+past/RISE);
    if (this.pass) {
      this.pass.old.clock.tick(ms);
      this.pass.k = clamp((ms-this.pass.began)/this.pass.long);
      if (this.pass.k===1) this.finish();
    }
    this.levels();
  }
  levels() {
    const p = this.pass, set = (d,v) => { v = clamp(v*this.volume*this.volume); if (d.audio.volume!==v) d.audio.volume = v; };
    set(this.main,this.dip*(p?.both && !p.ring ? gain(p.k) : 1));
    set(this.spare,p?.both ? (p.ring ? 1 : gain(1-p.k)) : 0);
  }
}
