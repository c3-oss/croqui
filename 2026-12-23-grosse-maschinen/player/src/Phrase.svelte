<script>
  // The bar inside its phrase of eight, and the beat inside the bar. Odd
  // cycles have a hand each.
  import {IdeaWheel, WheelSlot} from '@totemui/svelte';
  let {f} = $props();
  const items = ['1','2','3','4','5','6','7','8'].map(id => ({id,label:id})), tones = ['pink','green','red'];
  const at = $derived(f.bar%8), side = v => 64*Math.max(-1,Math.min(1,1.5*v));
  const place = (turn,r) => ({x:Math.round(56+r*Math.sin(turn*2*Math.PI)),y:Math.round(56-r*Math.cos(turn*2*Math.PI))});
</script>
<div class="phrase">
  {#each items as item, i (item.id)}
    {@const p = {x:56+side(Math.sin(i*Math.PI/4)),y:56-side(Math.cos(i*Math.PI/4))}}
    <span style:left="{p.x+21}px" style:top="{p.y+17}px"><WheelSlot label={item.label} state={i===at ? 'selected' : 'idle'} /></span>
  {/each}
  <div class="wheel">
    <IdeaWheel {items} selection={String(at+1)} angle={at*45+Math.floor((f.s-16*f.bar)/2)*5.625} om={{needle:true,caption:false}} />
    <svg width="112" height="112" shape-rendering="crispEdges" aria-hidden="true">
      {#each {length:16} as _, i}
        {@const a = place(i/16,50)}
        <rect x={a.x-1} y={a.y-1} width={i===f.six ? 4 : 2} height={i===f.six ? 4 : 2} fill={i===f.six ? 'var(--tt-paper)' : i%4 ? 'var(--tt-line)' : 'var(--tt-muted)'} />
      {/each}
      {#each f.cycles as c, k (c.n)}
        {@const a = place(c.at/c.n,41-9*k)}
        <rect x={a.x-2} y={a.y-2} width="5" height="5" fill="var(--tt-{tones[k%3]})" />
      {/each}
    </svg>
  </div>
</div>
<style>
  .phrase { position: relative; width: 154px; height: 146px; }
  .phrase > span { position: absolute; translate: -50% -50%; }
  .wheel { position: absolute; left: 21px; top: 17px; width: 112px; height: 112px; }
  svg { position: absolute; left: 0; top: 0; }
</style>
