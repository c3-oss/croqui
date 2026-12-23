<script>
  // The window: the machines, with the bar, the level and the tempo.
  import {Value, Label} from '@totemui/svelte';
  import {Window} from './window.js';
  let {f, ghost = null, k = 1, width = 344, height = 196, figures = true, zoom = 1, options = {}} = $props();
  let canvas, view, other;
  $effect(() => {
    if (view?.w !== width || view?.h !== height) { view = new Window(width,height); canvas.width = width; canvas.height = height; }
    view.draw(f.flight,f,options);
    // A picture that leaves dissolves into this one.
    if (ghost && k<1) {
      if (other?.w !== width || other?.h !== height) other = new Window(width,height);
      other.draw(ghost.flight,ghost,options); view.r.mix(other.r,k);
    }
    canvas.getContext('2d').putImageData(view.r.image,0,0);
  });
  const pad = (n,k = 3) => String(n).padStart(k,'0');
</script>
<div class="view" style:width="{width}px" style:height="{height}px">
  <canvas bind:this={canvas}></canvas>
  {#if f.announce}<div class="title" style:zoom={zoom}><Label text={f.announce.number} tone="muted" /><b>{f.announce.text}</b></div>{/if}
  {#if figures}
    <div class="row" style:zoom={zoom}><span><Label text="BAR" tone="muted" /><Value value={pad(f.bar+1)} treatment="inverse" /><Label text={`/${f.bars}`} tone="muted" /></span><span><Label text="FL" tone="muted" /><Value value={pad(f.level)} /></span></div>
  {/if}
</div>
<style>
  .view { position: relative; overflow: hidden; background: var(--tt-ink); }
  canvas { display: block; image-rendering: pixelated; }
  .row { position: absolute; left: 4px; right: 4px; top: 4px; display: flex; justify-content: space-between; }
  .row span { display: flex; align-items: center; gap: 5px; padding: 1px 2px; background: var(--tt-ink); }
  .title { position: absolute; left: 0; right: 0; bottom: 14px; display: grid; justify-items: center; gap: 2px; }
  b { padding: 0 6px 1px 8px; font: 400 22px/24px var(--tt-font); letter-spacing: 2px; background: var(--tt-paper); color: var(--tt-ink); -webkit-font-smoothing: none; white-space: nowrap; }
  b:empty { display: none; }
</style>
