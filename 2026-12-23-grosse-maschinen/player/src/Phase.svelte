<script>
  // Left against right, turned so that the middle stands upright.
  import {Scope} from '@totemui/svelte';
  import {plot, INK, PAPER, ACCENT, blend} from './plot.svelte.js';
  let {f, look, turn = 16} = $props();
  const paint = r => {
    const accent = f.accent;
    for (let k=5; k>=0; --k) {
      const m = look.middle(f.p-k*.5), s = look.side(f.p-k*.5), c = k ? blend(INK,accent,.75-.13*k) : PAPER;
      for (let i=0; i<64; ++i) {
        const x = 64+(s[i]-127.5)*.9, y = 64-(m[i]-127.5)*.62;
        if (x>1 && x<126 && y>1 && y<126) { r.dot(x,y,c); if (!k) r.dot(x+1,y,accent); }
      }
    }
  };
</script>
<div class="phase">
  <Scope blips={[]} sweep="scanning" angle={(f.p/turn*360)%360} om={{rangeGrid:true}} />
  <canvas {@attach plot(128,128,paint)}></canvas>
</div>
<style>
  .phase { position: relative; width: 128px; height: 128px; }
  canvas { position: absolute; left: 0; top: 0; image-rendering: pixelated; mix-blend-mode: lighten; }
</style>
