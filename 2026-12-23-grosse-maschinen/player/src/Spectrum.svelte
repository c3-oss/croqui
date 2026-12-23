<script>
  // The spectrum of the finished sound and, below it, where it has been. The
  // two share one scale of 64 bands.
  import {plot, INK, LINE, MUTED, PAPER, ACCENT, FAINT, blend, shades} from './plot.svelte.js';
  import {BANDS, bandAt} from './look.js';
  import {Desk} from './sound.js';
  let {f, look, values = {low:0,high:100}, unit = 6, tall = 116, deep = 156, row = 1, pace = 1} = $props();
  const width = $derived(BANDS*unit);
  const marks = [[50,'50'],[100,'100'],[200,'200'],[500,'500'],[1000,'1K'],[2000,'2K'],[5000,'5K'],[10000,'10K']];
  const gate = $derived(Array.from({length:BANDS},(_,i) => Desk.through(values,i+.5)));

  const bars = r => {
    const accent = f.accent, now = look.calm(f.p), low = blend(INK,accent,.45), mid = blend(INK,accent,.8);
    for (let y=tall-1-Math.round(tall/4); y>0; y-=Math.round(tall/4)) for (let x=0; x<width; x+=4) r.dot(x,y,LINE);
    // A cap stays where a band has just peaked, then falls.
    const past = Array.from({length:12},(_,k) => look.calm(f.p-k));
    for (let i=0; i<BANDS; ++i) {
      const g = gate[i], h = Math.round(now[i]/255*g*(tall-4)/3)*3, x = i*unit;
      for (let y=0; y<h; y+=3) r.box(x,tall-3-y,unit-1,2,y+3>=h ? PAPER : y>tall*.55 ? accent : y>tall*.25 ? mid : low);
      let cap = 0;
      past.forEach((b,k) => { cap = Math.max(cap,b[i]*g-k*7); });
      r.box(x,tall-4-Math.round(cap/255*(tall-4)),unit-1,1,MUTED);
      if (g<.5) for (let y=i&1; y<tall; y+=4) r.dot(x+2,y,LINE);
    }
  };
  const fall = r => {
    const tones = new Map(), top = Math.floor(f.p*pace), rows = Math.ceil(deep/row), start = f.part.start;
    for (let j=0; j<rows; ++j) {
      const at = (top-j)/pace, b = look.calm(at), line = Number.isInteger((at-start)/16), dim = 1-.35*j/rows;
      const c = look.accent(at), tone = tones.get(c) || tones.set(c,shades(c)).get(c);
      for (let i=0; i<BANDS; ++i) {
        const v = Math.max(0,b[i]/255*1.12-.16)*gate[i]*dim;
        if (v>.03) r.box(i*unit,j*row,unit,row,tone[Math.min(tone.length-1,Math.floor(v*tone.length))]);
        else if (line && i%2===0) r.box(i*unit,j*row,2,1,LINE);
      }
    }
    if (values.low>0) r.box(Math.round(values.low*.64*unit),0,1,deep,ACCENT.pink);
    if (values.high<100) r.box(Math.round(values.high*.64*unit),0,1,deep,ACCENT.pink);
  };
</script>

<div class="spectrum" style:width="{width}px">
  <canvas {@attach plot(width,tall,bars)}></canvas>
  <div class="axis">{#each marks as [hz,text]}<span style:left="{Math.round(bandAt(hz)*unit)}px">{text}</span>{/each}</div>
  {#if deep}<canvas {@attach plot(width,deep,fall)}></canvas>{/if}
</div>

<style>
  .spectrum { display: grid; }
  canvas { display: block; image-rendering: pixelated; }
  .axis { position: relative; height: 13px; color: var(--tt-muted); border-top: 1px solid var(--tt-line); }
  .axis span { position: absolute; padding-left: 3px; border-left: 1px solid var(--tt-muted); height: 12px; line-height: 13px; letter-spacing: 0; }
</style>
