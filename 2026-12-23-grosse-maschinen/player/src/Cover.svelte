<script>
  // The cover: one strip of landscape per track, at a full moment of each.
  import {untrack} from 'svelte';
  import {Flight} from './flight.js';
  import {Window} from './window.js';
  import {FACES} from './parts.js';
  let {scores, mix} = $props();
  const moments = [[1,14,152],[72,10,360],[89,15,418],[52,12,556]]; // bar, sixteenth, left edge
  function paint(canvas, i) {
    const flight = untrack(() => new Flight(i+1,scores,mix)), [bar,step,x] = moments[i], f = flight.read(flight.seconds(16*bar+step));
    f.bank = 0; f.announce = null;
    canvas.getContext('2d').putImageData(new Window(960,540).draw(flight,f,{hud:false}),-x,-64);
  }
</script>
<main>
  {#each scores as s, i}<div style="--face: var(--face-{FACES[i]})"><canvas width="239" height="540" use:paint={i}></canvas><span>{i+1} {s.title.toUpperCase()}</span></div>{/each}
  <h1><b>GROẞE</b><b>MASCHINEN</b></h1>
</main>
<style>
  main { position: relative; display: flex; gap: 1px; width: 960px; height: 540px; overflow: hidden; background: var(--tt-line); font-family: var(--tt-font); -webkit-font-smoothing: none; }
  div { position: relative; width: 239.25px; background: var(--tt-ink); }
  canvas { display: block; image-rendering: pixelated; }
  span { position: absolute; left: 10px; top: 10px; padding: 1px 6px 3px; background: var(--face); color: var(--tt-ink); font-size: 22px; line-height: 24px; letter-spacing: 1px; }
  h1 { position: absolute; inset: 0; display: grid; justify-items: center; align-content: end; gap: 6px; margin: 0; padding-bottom: 14px; }
  b { padding: 0 10px 6px 18px; background: var(--tt-paper); color: var(--tt-ink); font: 400 88px/84px var(--tt-font); letter-spacing: 8px; }
</style>
