<script>
  import {Meter} from '@totemui/svelte';
  let {f, width = 288, solo = null, choose} = $props();
  const each = $derived(Math.floor(width/f.channels.length));
</script>
<div class="mixer">
  {#each f.channels as c (c.name)}
    <button type="button" style:width="{each}px" tabindex="-1" class={{on:c.on,dim:c.dim,solo:solo===c.name}} aria-pressed={solo===c.name} aria-label={`Follow ${c.label}`} onclick={() => choose?.(c.name)}>
      <span>{c.code}</span>
      <Meter value={Math.round(c.level)} orientation="vertical" fill="segmented" om={{peak:Math.round(c.peak),scale:false}} aria-label={`${c.label} level`} />
      <em>{c.on && c.db>-60 ? -c.db : '--'}</em>
    </button>
  {/each}
</div>
<style>
  .mixer { display: flex; gap: 0; }
  button { all: unset; display: grid; justify-items: center; gap: 2px; color: var(--tt-line); letter-spacing: 0; cursor: pointer; }
  .on { color: var(--tt-paper); }
  .dim { opacity: .45; }
  .solo span { background: var(--tt-pink); color: var(--tt-ink); }
  em { font-style: normal; color: var(--tt-muted); }
</style>
