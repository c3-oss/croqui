<script>
  import {ChatOutput} from '@totemui/svelte';
  let {f, lines = 6, width = 338} = $props();
  const runs = $derived(f.radio.slice(-lines).map((c,i,all) => ({
    text:`${String(c.bar+1).padStart(3,'0')} ${c.text}${i<all.length-1 ? '\n' : ''}`,highlight:i===all.length-1 ? c.tone || undefined : c.tone==='red' ? 'red' : undefined,
  })));
</script>
<div class="comms" style:height="{lines*18}px" style:width="{width}px"><ChatOutput {runs} size="compact" highlight="ink" style="--tt-chat-width:{width}px" om={{}} /></div>
<style>
  .comms { display: flex; align-items: end; overflow: hidden; }
  .comms :global(.chat) { padding: 0 2px; }
</style>
