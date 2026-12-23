<script>
  // One bar of every part, as a step sequencer would hold it.
  import {StateLamp, Playhead} from '@totemui/svelte';
  import {plot, INK, LINE, MUTED, PAPER, ACCENT, FAINT, blend} from './plot.svelte.js';
  let {f, cell = 14, tall = 0, solo = null, choose} = $props();
  const rows = $derived(f.part.session.channels), width = $derived(16*cell), line = $derived(tall ? Math.min(cell+6,Math.floor((tall-12)/rows.length)) : cell);
  const paint = $derived.by(() => { const n = rows.length; return plot(16*cell,n*line,r => {
    const accent = f.accent, first = 16*f.bar, now = Math.floor(f.s)-first, inside = cell-1, high = line-1;
    rows.forEach((c,j) => {
      const dim = solo && solo!==c.name, y = j*line;
      for (let i=0; i<16; ++i) {
        const x = i*cell, v = c.cells[first+i] || 0, here = i===now;
        const edge = here ? accent : i%4===0 ? LINE : FAINT;
        r.box(x,y,inside,high,edge); r.box(x+1,y+1,inside-2,high-2,INK);
        if (v>40) {
          const tone = dim ? LINE : here ? accent : v>200 ? PAPER : v>130 ? blend(MUTED,PAPER,.45) : MUTED, pad = v>200 ? 0 : v>130 ? 2 : 4;
          r.box(x+pad,y+pad,inside-2*pad,high-2*pad,tone);
        } else if (v) for (let b=2; b<high-2; ++b) for (let a=2+(b&1); a<inside-2; a+=2) if (b>high-3-v/40*(high-5)) r.dot(x+a,y+b,dim ? LINE : here ? accent : MUTED);
      }
    });
  }); });
</script>

<div class="steps">
  <div class="names">
    {#each rows as c, i (c.name)}
      {@const g = f.channels[i]}
      <button type="button" tabindex="-1" style:height="{line}px" class={{on:g?.on,hit:g?.hit && g.on,solo:solo===c.name}} aria-pressed={solo===c.name} aria-label={`Follow ${c.label}`} onclick={() => choose?.(c.name)}>{c.code}</button>
    {/each}
  </div>
  <div class="cells" style:width="{width}px">
    <canvas {@attach paint}></canvas>
    <div class="lamps">{#each {length:16} as _, i}<span style:width="{cell}px"><StateLamp state={i===f.six ? 'on' : i%4===0 ? 'pending' : 'off'} om={false} /></span>{/each}</div>
    <span class="head" style:left="{f.six*cell+(cell>>1)-24}px" style:--tt-playhead-height="{rows.length*line+12}px"><Playhead treatment="overlay" om={{now:false}} /></span>
  </div>
</div>

<style>
  .steps { display: flex; gap: 4px; }
  .names { display: grid; align-content: start; }
  button { all: unset; box-sizing: border-box; width: 26px; padding-left: 2px; color: var(--tt-line); letter-spacing: 0; display: flex; align-items: center; cursor: pointer; }
  .on { color: var(--tt-muted); }
  .hit { color: var(--tt-ink); background: var(--tt-paper); }
  .solo { color: var(--tt-pink); }
  .solo.hit { color: var(--tt-ink); background: var(--tt-pink); }
  .cells { position: relative; overflow: hidden; }
  canvas { display: block; image-rendering: pixelated; }
  .lamps { display: flex; height: 12px; }
  .lamps span { display: grid; place-content: center; margin-left: -1px; margin-right: 1px; }
  .head { position: absolute; top: 0; pointer-events: none; opacity: .6; }
</style>
