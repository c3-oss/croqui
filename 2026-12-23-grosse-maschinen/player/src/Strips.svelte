<script>
  // The next entrances and exits, like the strips on a controller's desk.
  import {Marker} from '@totemui/svelte';
  let {f, count = 6} = $props();
  const next = $derived(f.ahead.slice(0,count));
</script>
<div class="strips">
  {#each next as c (c.p+c.text)}
    <div class={{near:c.left<=2}}><b>{String(c.left).padStart(2,'0')}</b><Marker shape={c.enters===undefined ? 'outline' : c.enters ? 'plus' : 'tick'} tone={c.enters===undefined ? 'blue' : c.enters ? 'green' : 'red'} /><span>{c.who || c.text}</span><i style:width="{Math.min(100,100*(1-Math.min(16,c.left)/16))}%"></i></div>
  {/each}
</div>
<style>
  .strips { display: grid; gap: 2px; width: 100%; align-content: start; }
  div > div { position: relative; display: flex; align-items: center; gap: 5px; height: 15px; border: 1px solid var(--tt-line); color: var(--tt-muted); letter-spacing: 0; overflow: hidden; white-space: nowrap; }
  b { padding: 0 3px; font-weight: 400; background: var(--tt-line); color: var(--tt-paper); align-self: stretch; }
  .near { color: var(--tt-paper); border-color: var(--tt-muted); }
  .near b { background: var(--tt-paper); color: var(--tt-ink); }
  i { position: absolute; left: 0; bottom: 0; height: 1px; background: var(--tt-blue); }
</style>
