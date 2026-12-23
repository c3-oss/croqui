<script>
  import {DataTag, Scale, Meter, Counter} from '@totemui/svelte';
  let {t, live = t, scale = true, narrow = false} = $props();
  const three = n => String(Math.round(n)%360).padStart(3,'0');
</script>
<div class="telemetry">
  <div class="tags">
    <DataTag title="ALT" value={`FL${t.height}`} state="selected" />
    <DataTag title="HDG" value={three(t.course)} state="idle" />
    <DataTag title="SPD" value={`${t.speed} KT`} state="idle" />
    <DataTag title="SQUAWK" value={t.squawk} state="pinned" />
    <DataTag title="NOTE" value={t.pitched ? t.note : '---'} state={t.pitched ? 'selected' : 'idle'} />
    <DataTag title="FREQ" value={t.hz>=1000 ? `${(t.hz/1000).toFixed(2)}K` : t.hz.toFixed(1)} state="idle" />
  </div>
  {#if !narrow}<div class="tags">
    <DataTag title="LEVEL" value={t.on ? `${t.level} DB` : '---'} state="selected" />
    <DataTag title="STROKES" value={t.total ? `${t.strokes}/${t.total}` : 'HELD'} state="idle" />
    <DataTag title="CYCLE" value={t.cycle ? `${t.cycle} STEPS` : 'FREE'} state={t.cycle%2 ? 'selected' : 'idle'} />
    <DataTag title="PAN" value={t.pan ? `${t.pan<0 ? 'WEST' : 'EAST'} ${Math.abs(t.pan)}` : 'MID'} state="idle" />
    <DataTag title="VEL" value={String(t.velocity)} state="idle" />
    <DataTag title="STATUS" value={t.on ? 'IN SECTOR' : 'AWAY'} state={t.on ? 'idle' : 'pinned'} />
  </div>{/if}
  {#if scale}
    <div class="scales">
      <Scale orientation="vertical" min={0} max={400} ticks={[0,100,200,300,400]} om={{labels:true}} />
      <Meter value={Math.min(400,live.height)} max={400} orientation="vertical" om={{scale:false}} aria-label="Altitude" />
      <Meter value={Math.round(live.meter)} max={100} orientation="vertical" fill="segmented" om={{peak:Math.round(live.peak),scale:false}} aria-label="Level" />
    </div>
  {/if}
</div>
<style>
  .telemetry { display: flex; justify-content: space-between; width: 100%; }
  .tags { display: grid; gap: 3px; align-content: start; justify-items: start; }
  .scales { display: flex; gap: 7px; }
</style>
