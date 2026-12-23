<script>
  // The master caution. It blinks once a beat while the kick is away.
  import {Callout} from '@totemui/svelte';
  let {f} = $props();
  const c = $derived(f.caution), lit = $derived(c.level<2 || f.beat%2===0);
</script>
<div class={['caution',{alarm:c.level===2,lit}]}><Callout lines={c.lines} accent={c.accent} /></div>
<style>
  .caution { box-sizing: border-box; min-width: 128px; height: 48px; padding: 2px 5px; overflow: hidden; border: 1px solid var(--tt-line); background: var(--tt-ink); }
  .alarm.lit { border-color: var(--tt-pink); background: repeating-conic-gradient(var(--tt-ink) 0 25%, color-mix(in srgb, var(--tt-pink) 28%, var(--tt-ink)) 25% 50%) 0 0 / 2px 2px; }
</style>
