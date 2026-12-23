<script>
  // The film: one station at a time, the window in a corner and the whole set
  // below. window.show(seconds) draws one moment.
  import {flushSync, untrack} from 'svelte';
  import {Panel, Value, Label, EventLanes, DataTag, Meter, Sparkline} from '@totemui/svelte';
  import {Flight, clamp} from './flight.js';
  import {direct, shotAt} from './cuts.js';
  import {TITLE, FACES} from './parts.js';
  import {paced} from './paces.svelte.js';
  import {css} from './raster.js';
  import Sector from './Sector.svelte'; import Spectrum from './Spectrum.svelte'; import Steps from './Steps.svelte'; import Chart from './Chart.svelte';
  import Phase from './Phase.svelte'; import View from './View.svelte'; import Telemetry from './Telemetry.svelte'; import Phrase from './Phrase.svelte'; import Caution from './Caution.svelte'; import Wipe from './Wipe.svelte';

  let {scores, mix, look, query} = $props();
  const flight = untrack(() => new Flight(5,scores,mix,look)), cuts = direct(flight);
  let f = $state.raw(flight.read(0)), forced = $state(null);
  const scene = $derived(shotAt(cuts,f.p)), shot = $derived(forced || scene.shot);
  const at = () => ({f,past:null,k:1}), step = paced(at,1), pair = paced(at,2), beat = paced(at,4);
  const levels = $derived(flight.look.levels(step.f.p)), read = $derived(flight.look.levels(pair.f.p));
  const history = $derived(Array.from({length:48},(_,i) => Math.round(clamp((flight.look.levels(pair.f.p-2*(47-i)).both+30)/26)*100)));
  // After a cut the panels are drawn one after the other.
  const fresh = n => forced ? 1 : Math.round(8*clamp((f.p-scene.since-n)/3))/8;
  const time = t => `${String(Math.floor(t/60)).padStart(2,'0')}:${String(Math.floor(t%60)).padStart(2,'0')}`;
  const meter = db => Math.round(clamp((db+36)/36)*100);

  window.film = {length:flight.length,cuts:cuts.map(c => ({...c,seconds:flight.seconds(c.p)}))};
  window.show = (seconds, name = null) => flushSync(() => { f = flight.read(seconds); forced = name; });
  window.show(Number(untrack(() => query.get('time')) || 0),untrack(() => query.get('shot')));
</script>

<main class="film" style="--tt-blue: {css(f.accent)}">
  <header>
    <b>{f.part.index+1} {f.title}</b><span>{TITLE}</span>
    <Value value={`${String(f.bar+1).padStart(3,'0')}.${f.beat+1}`} om={{prefix:'BAR'}} /><Value value={String(f.bpm)} om={{prefix:'BPM'}} /><Value value={time(f.seconds)} treatment="plain" />
  </header>

  <section class={shot}>
    {#if shot==='window'}
      <View {f} width={948} height={420} zoom={2} figures={false} options={{view:scene.view}} />
    {:else}
      <!-- The window keeps its place and size at every station. -->
      <div class="corner"><Panel title="WINDOW"><View f={{...f,announce:null}} width={400} height={192} figures={false} /></Panel></div>
      {#if shot==='sector'}
        <div class="tall"><Panel title="SECTOR"><Wipe k={fresh(0)}><Sector {f} turn={64} /><div class="line"><Label text="LOW PARTS SOUTH, HIGH PARTS NORTH" tone="muted" /><Value value={f.planes.length} om={{prefix:'TRK'}} /></div></Wipe></Panel></div>
        <Panel title={pair.f.telemetry.label}><Wipe k={fresh(2)}><Telemetry t={pair.f.telemetry} scale={false} narrow /></Wipe></Panel>
        <div class="wide"><Panel title="SPECTRUM"><Wipe k={fresh(4)}><div class="center"><Spectrum f={step.f} look={flight.look} unit={8} tall={164} deep={0} /></div></Wipe></Panel></div>
      {:else if shot==='steps'}
        <div class="tall"><Panel title="STEPS"><Wipe k={fresh(0)}><Steps f={step.f} cell={30} tall={394} /></Wipe></Panel></div>
        <div class="pair"><Panel title="LANES"><Wipe k={fresh(2)}><EventLanes tracks={f.tracks.slice(-9)} window={f.window} om={{labels:true,playhead:{at:f.s,om:{now:false}}}} /></Wipe></Panel><Panel title="PHRASE"><Wipe k={fresh(4)}><Phrase f={step.f} /></Wipe></Panel></div>
      {:else}
        <div class="tall"><Panel title="SPECTRUM / 30 HZ - 16 KHZ"><Wipe k={fresh(0)}><div class="center"><Spectrum f={step.f} look={flight.look} unit={8} tall={134} deep={250} /></div></Wipe></Panel></div>
        <Panel title="PHASE"><Wipe k={fresh(2)}><div class="levels"><Phase {f} look={flight.look} turn={16} />
          <div class="tags"><DataTag title="LIKENESS" value={flight.look.likeness(pair.f.p).toFixed(2)} state="selected" /><DataTag title="LEFT" value={`${read.left.toFixed(1)} DB`} /><DataTag title="RIGHT" value={`${read.right.toFixed(1)} DB`} /></div>
          <div class="tags"><Caution f={beat.f} /><Sparkline samples={history} min={0} max={100} plot="stepped" om={false} />
            {#each ['left','right'] as key (key)}<Meter value={meter(levels[key])} fill="segmented" om={{peak:meter(flight.look.held(step.f.p,key)),scale:false}} aria-label={key} />{/each}</div></div></Wipe>
        </Panel>
      {/if}
    {/if}
  </section>

  <footer>
    <div class="names">{#each flight.parts as q, i (q.start)}<span class={{now:q===f.part}} style="left:{Math.round(q.start/flight.steps*948)}px; --leg: var(--face-{FACES[i]})">{q.title}</span>{/each}</div>
    <Chart {flight} f={pair.f} width={948} />
  </footer>
</main>

<style>
  .film { box-sizing: border-box; width: 960px; height: 540px; padding: 6px; overflow: hidden; display: grid; grid-template-rows: 26px 420px 1fr; gap: 4px; background: var(--tt-ink); color: var(--tt-paper); font: 11px/13px var(--tt-font); letter-spacing: 1px; -webkit-font-smoothing: none; }
  header { display: flex; align-items: center; gap: 12px; }
  header b { padding: 0 6px 1px 8px; background: var(--tt-paper); color: var(--tt-ink); font: 400 22px/25px var(--tt-font); letter-spacing: 2px; }
  header span { margin-right: auto; font: 400 22px/25px var(--tt-font); letter-spacing: 2px; color: var(--tt-muted); }
  section { display: grid; gap: 4px; min-width: 0; min-height: 0; }
  section:not(.window) { grid-template-rows: 212px 204px; grid-template-columns: 528px 416px; }
  .sector:not(.window) { grid-template-columns: 392px 132px 416px; }
  .corner { grid-row: 1; grid-column: -2; }
  .tall { grid-row: 1 / 3; grid-column: 1; }
  .wide { grid-row: 2; grid-column: 2 / 4; }
  .corner, .tall, .wide { display: grid; min-width: 0; min-height: 0; }
  .pair { display: grid; grid-template-columns: 1fr 168px; gap: 4px; min-width: 0; min-height: 0; }
  .levels { display: grid; grid-template-columns: 128px 78px 1fr; gap: 9px; width: 100%; }
  .tags { display: grid; gap: 3px; align-content: start; justify-items: start; }
  .center { display: grid; justify-content: center; width: 100%; }
  .line { display: flex; justify-content: space-between; width: 100%; }
  footer { display: grid; align-content: end; gap: 1px; }
  .names { position: relative; height: 12px; }
  .names span { position: absolute; color: var(--tt-muted); line-height: 12px; }
  .names .now { color: var(--leg); }
</style>
