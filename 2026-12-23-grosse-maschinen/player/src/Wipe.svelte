<script>
  // Draws its content again from the top, line by line, when k restarts.
  let {k = 1, children} = $props();
</script>
<div style:clip-path={k<1 ? `inset(0 0 ${Math.round(100*(1-k))}% 0)` : null}>{@render children()}</div>
<style>
  div { display: flex; flex-direction: column; align-items: flex-start; gap: 4px; width: 100%; min-width: 0; min-height: 0; }
</style>
