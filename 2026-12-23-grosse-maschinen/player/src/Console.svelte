<script>
  import {onMount} from 'svelte';
  import {Panel, Transport, Scrubber, Selector, Fader, Binding, Label, Value, Encoder, Switch, TriggerPad, RangeSelector, Sparkline, Meter, EventLanes, TimeAxis,
          FrequencyTag, Delta, Counter, Live, Time, Status, DataTag, Header, Chip} from '@totemui/svelte';
  import {Flight, clamp, ease, TAIL} from './flight.js';
  import {Splice} from './look.js';
  import {Decks} from './decks.js';
  import {paced} from './paces.svelte.js';
  import {blend, css} from './raster.js';
  import {Desk, REST} from './sound.js';
  import {TITLE} from './parts.js';
  import Sector from './Sector.svelte'; import Spectrum from './Spectrum.svelte'; import Steps from './Steps.svelte'; import Chart from './Chart.svelte';
  import Phase from './Phase.svelte'; import View from './View.svelte'; import Telemetry from './Telemetry.svelte'; import Phrase from './Phrase.svelte';
  import Comms from './Comms.svelte'; import Strips from './Strips.svelte'; import Caution from './Caution.svelte'; import Mixer from './Mixer.svelte'; import Wipe from './Wipe.svelte';

  let {scores, mix, from, go = false, query} = $props();
  const quiet = matchMedia('(prefers-reduced-motion: reduce)');
  const decks = new Decks(), desk = new Desk(decks.all.map(d => d.audio));

  // A track in the making shows how far it has come, in the width of its name.
  let clock = $state(0);
  const making = (n,name) => { clock; return `${n} ${from.has(n) ? name : `${Math.floor(100*from.share(n-1))}%`.padEnd(name.length,'\u00a0')}`; };
  const options = $derived([...scores.map((s,i) => ({id:String(i+1),label:s ? making(i+1,s.title.toUpperCase()) : `${i+1} ---`,disabled:!s || !from.has(i+1)})),
                   ...(mix ? [{id:'5',label:making(5,'NONSTOP'),disabled:!from.has(5)}] : [])]);
  let key = $state(''), flight = $state.raw(null), playing = $state(false), loading = $state(false);
  let solo = $state(null), motion = $state(!(query.has('calm') || quiet.matches)), volume = $state(100), warning = $state(''), voice = $state('');
  let low = $state(0), high = $state(100), res = $state(0), drive = $state(0), echo = $state(0), pads = $state.raw(new Set());
  let tags = $state(true), vectors = $state(true), sweep = $state(true);
  let dirty = true, ticket = 0, rate = $state(60);
  const held = {q:['lows','NO LOW','red'],w:['dive','DIVE','green'],e:['echo','ECHO','pink'],r:['loop','LOOP','blue']};
  let values = $state.raw({...REST});

  // The moment on screen, and the one that it replaces while it does.
  let moment = $state.raw({f:null,past:null,ghost:null,k:1}), look = null, change = null, armed = null;
  const f = $derived(moment.f);

  // Tracks open while the page is idle, and their sound is measured on demand.
  const flights = new Map(), heard = new Map(), files = new Map(), still = query.has('bar');
  const once = (map, name, make) => { if (!map.has(name)) map.set(name,make()); return map.get(name); };
  const plan = name => once(flights,name,() => new Flight(Number(name),scores,mix));
  const listen = name => once(heard,name,async () => { const data = await from.look(Number(name)), made = plan(name); if (data) made.hear(data); return made; });
  const audioFor = next => once(files,next.key,() => from.sound(next.key,next.file));
  const soon = window.requestIdleCallback || (go => setTimeout(go,200));
  function ahead(left = options.filter(o => !o.disabled && !flights.has(o.id))) { if (left.length) soon(() => { plan(left[0].id); ahead(left.slice(1)); }); }

  // Loads a track on the spare deck, while the main one plays on.
  function prepare(name, at) {
    if (armed?.name===name && armed.at===at) return armed.promise;
    const mine = armed = {name,at};
    return mine.promise = (async () => {
      const next = await listen(name), url = still ? null : await audioFor(next);
      decks.hurry();
      while (decks.pass && armed===mine) await new Promise(yes => setTimeout(yes,30));
      if (armed!==mine) return null;
      decks.load(url,next.length,at);
      await decks.ready();
      return armed===mine ? {next,url} : null;
    })();
  }
  // go: play it, or do as the present track does. end: it follows the last bar.
  async function board(name, at = 0, go = null, end = null) {
    const mine = ++ticket;
    key = name; loading = true; warning = '';
    const made = await prepare(name,at);
    if (mine !== ticket || !made) return;
    if (flight && decks.playing) await decks.until(flight.bpm,end);
    if (mine !== ticket) return;
    const {next,url} = made, both = decks.playing, from = next.step(at);
    const long = !flight ? .001 : !both ? .7 : end ? TAIL : 8*60/next.bpm;
    go ??= both; armed = null; loading = false; solo = null;
    const started = decks.start({go,tempo:next.bpm/(flight?.bpm || next.bpm),bpm:next.bpm,long,ring:end!==null});
    if (flight) {
      const p = flight.step(decks.spare.clock.now);
      change = {flight,look,clock:decks.spare.clock,at:decks.spare.clock.now,rows:true};
      look = new Splice(look,next.look,p-from,from,both ? next.step(long) : 0);
    } else look = next.look;
    flight = next; dirty = true;
    document.title = `${flight.title} · Große Maschinen`; voice = flight.title;
    if (!url && !still) warning = name==='5' ? 'NO AUDIO: make mix' : 'NO AUDIO: make ep';
    if (query.has('part')) solo = query.get('part');
    try { await started; } catch (e) { silence(e); }
    ahead();
  }
  function silence(e) {
    if (e.name === 'AbortError' || e.name === 'NotAllowedError') return;
    const {clock} = decks.main, at = clock.now;
    clock.load(null,flight.length); clock.seek(at); warning = 'NO AUDIO'; clock.play();
  }
  async function toggle() {
    if (decks.playing) decks.pause();
    else try { await decks.play(); } catch (e) { silence(e); }
    dirty = true;
  }
  const seek = t => { decks.seek(clamp(t,0,flight.length),jumped); dirty = true; };
  function jumped(from, to) {
    const p = flight.step(from), q = flight.step(to), was = look;
    look = new Splice(look,flight.look,p-q,q,decks.playing ? 2 : 0);
    change ??= {flight,look:was,at:from,began:performance.now(),long:350};
    dirty = true;
  }
  function walk(bars) {
    const b = flight.step(decks.now)/16, base = f.part.start/16, at = b-base;
    seek(flight.seconds(16*(base+(bars>0 ? Math.floor(at+1e-6)+bars : Math.ceil(at-.25)+bars))));
  }
  function command(name) {
    if (name==='play' || name==='pause') return toggle();
    if (name==='stop') { decks.pause(); return seek(0); }
    // Inside the set the arrows go from track to track.
    const starts = flight.parts.map(p => flight.seconds(p.start)), now = decks.now, k = starts.findLastIndex(t => t<=now+.01);
    if (name==='back') { if (now-starts[k]>3) seek(starts[k]); else if (k>0) seek(starts[k-1]); else if (Number(key)>1 && key!=='5') board(String(key-1)); else seek(0); }
    else if (k+1<starts.length) seek(starts[k+1]); else if (Number(key)<4) board(String(Number(key)+1));
  }
  function choose(name) { solo = solo===name ? null : name; dirty = true; voice = solo ? f.channels.find(c => c.name===solo)?.label || '' : 'AUTO FOLLOW'; }
  function hold(name, on) { const next = new Set(pads); if (on) next.add(name); else next.delete(name); pads = next; dirty = true; }
  function reset() { low = 0; high = 100; res = 0; drive = 0; echo = 0; pads = new Set(); dirty = true; }
  $effect(() => { if (flight) values = desk.set({low,high,res,drive,echo},pads,flight.bpm); });

  function keydown(e) {
    if (e.ctrlKey || e.metaKey || e.altKey || !flight) return;
    const k = e.key.toLowerCase(), slider = e.target instanceof HTMLInputElement || e.target.role==='slider', button = e.target instanceof HTMLButtonElement;
    if (k===' ') { if (button) return; if (!e.repeat) toggle(); }
    else if (k.startsWith('arrow') && (slider || e.target.role==='radio')) return;
    else if (k==='arrowright') walk(e.shiftKey ? 8 : 1);
    else if (k==='arrowleft') walk(e.shiftKey ? -8 : -1);
    else if (k==='arrowup' || k==='arrowdown') {
      const all = f.channels.map(c => c.name), i = all.indexOf(solo), n = i<0 ? (k==='arrowdown' ? 0 : all.length-1) : i+(k==='arrowdown' ? 1 : -1);
      choose(all[n] ?? solo);
    }
    else if (k==='home') seek(0);
    else if (k==='escape') { solo = null; dirty = true; }
    else if (held[k]) { if (!e.repeat) hold(held[k][0],true); }
    else if (k==='x') reset();
    else if (/^[1-5]$/.test(k)) { if (k!==key && options.some(o => o.id===k && !o.disabled)) board(k); }
    else if (k==='m') { motion = !motion; dirty = true; }
    else if (k==='f') document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.().catch(() => {});
    else return;
    e.preventDefault();
  }
  const keyup = e => { const k = held[e.key.toLowerCase()]; if (k && pads.has(k[0])) hold(k[0],false); };
  // A slider or button used with the mouse gives the keyboard back.
  const release = () => setTimeout(() => document.activeElement?.blur());

  onMount(() => {
    const asked = query.get('track'), first = asked==='mix' && mix ? '5' : options.find(o => o.id===asked && !o.disabled)?.id ?? options.find(o => !o.disabled).id;
    const set = plan(first);
    board(first,set.seconds(16*Number(query.get('bar') || 0)+Number(query.get('step') || 0)),go);
    for (const {audio} of decks.all) for (const e of ['seeked','ended']) audio.addEventListener(e,() => { dirty = true; });
    quiet.addEventListener('change',() => { motion = !quiet.matches; dirty = true; });
    const progress = setInterval(() => { if (from.note) ++clock; },500);
    let frame, count = 0, since = performance.now();
    function loop(ms) {
      frame = requestAnimationFrame(loop);
      if (++count===30) { rate = Math.round(30000/(ms-since)); count = 0; since = ms; }
      turn(ms);
    }
    frame = requestAnimationFrame(loop);
    // A hidden page gets no frames, and its music still has to go on.
    const spare = setInterval(() => { if (document.hidden) turn(performance.now()); },40);
    return () => { cancelAnimationFrame(frame); clearInterval(spare); clearInterval(progress); };
  });
  function turn(ms) {
    const was = decks.main.clock.now;
    decks.tick(ms);
    const {now} = decks.main.clock;
    playing = decks.playing;
    if (!flight) return;
    follow(now);
    if (!dirty && was===now && !change) return;
    dirty = false;
    const p = flight.step(now), next = {...flight.read(now,solo),look:look = look.newest(p)};
    let past = null, k = 1;
    if (change) {
      const {pass} = decks;
      if (!change.rows) k = clamp((ms-change.began)/change.long);
      else if (pass) { k = pass.k; if (pass.old.clock===change.clock) change.at = change.clock.now; }
      if (k<1) {
        past = {...change.flight.read(change.at),look:change.look};
        next.accent = past.accent = blend(past.accent,next.accent,Math.floor(12*k)/12);
      } else { change = null; dirty = true; }
    }
    moment = {f:next,past:change?.rows ? past : null,ghost:past,k};
  }
  // The next track gets ready near the end and starts right after the last bar.
  function follow(now) {
    const next = key<'4' && !loading && !still && options[Number(key)];
    if (!next || next.disabled || !(playing || now>=flight.length-.05 && decks.main.audio.ended)) return;
    const end = flight.seconds(flight.steps);
    if (end-now<20) prepare(next.id,0);
    if (end-now<.12) board(next.id,0,true,end);
  }
  $effect(() => { decks.volume = volume/100; decks.levels(); });

  const at = () => moment, mine = () => solo, slow = n => () => motion ? n : 16;
  const fast = paced(at,slow(0)), bands = paced(at,slow(1)), pulse = paced(at,1), figures = paced(at,2), titles = paced(at,4,.3,mine), chart = paced(at,2,.3,mine), away = paced(at,4,.6,mine);
  const data = paced(at,2,.12,mine), gauges = paced(at,0,.12,mine), steps = paced(at,1,.25,mine), lanes = paced(at,0,.38,mine), mixer = paced(at,.5,.5,mine), knobs = paced(at,1,.62,mine), phrase = paced(at,1,.74);
  const sector = paced(at,slow(0),0,mine);
  // The parts of a track that leaves fly out as the new ones come in.
  const traffic = $derived.by(() => {
    const {past,k} = moment, now = sector.f;
    if (!past || !motion) return now;
    const gone = past.planes.map(a => ({...a,id:`-${a.id}`,guest:true,leaving:true,chosen:false,hit:false,state:'out',x:a.x+1.4*(a.c.home.gate.x-a.x)*ease(k),y:a.y+1.4*(a.c.home.gate.y-a.y)*ease(k)}));
    return {...now,planes:[...now.planes,...gone]};
  });

  const end = $derived(flight ? Math.floor(flight.step(flight.length)) : 1), t = $derived(data.f?.telemetry), v = $derived(knobs.f?.telemetry);
  const levels = $derived(pulse.f?.look.levels(pulse.f.p)), read = $derived(figures.f?.look.levels(figures.f.p)), peaks = $derived(titles.f?.look.peaks(titles.f.p,2) || []);
  const history = $derived(Array.from({length:48},(_,i) => Math.round(clamp((figures.f.look.levels(figures.f.p-2*(47-i)).both+30)/26)*100)));
  const wave = $derived(Array.from(mixer.f.look.middle(mixer.f.p),v => Math.round(clamp(.5+(v/255-.5)*1.5)*100)));
  const shape = $derived(Array.from(pulse.f.look.calm(pulse.f.p),v => Math.round(v/2.55)));
  const meter = db => Math.round(clamp((db+36)/36)*100);
  const hz = v => v>=1000 ? `${(v/1000).toFixed(v<10000 ? 2 : 1)}K` : v.toFixed(1);
  const cut = v => hz(30*Math.pow(16000/30,v/100));
  const clockwise = v => `${String(Math.floor(v/60)).padStart(2,'0')}:${String(Math.floor(v%60)).padStart(2,'0')}`;
  const direct = $derived(!(values.low>0 || values.high<100 || values.drive>0 || values.echo>0 || pads.has('loop')));
  const stick = $derived({x:0,y:values.high<100 ? (values.high-100)/90 : values.low/90});
</script>

<svelte:window onkeydown={keydown} onkeyup={keyup} onpointerup={release} onblur={() => { pads = new Set(); }} />

{#if f}
  <main class="console" style="--tt-blue: {css(f.accent)}">
    <header>
      <h1>{TITLE}</h1>
      <Selector label="Track" {options} columns={options.length} bind:value={() => key, v => { if (v!==key) board(v); }} />
      <div class="line wide">
        <Value value={`${String(f.bar+1).padStart(3,'0')}.${f.beat+1}`} om={{prefix:'BAR'}} /><Value value={String(f.bpm)} om={{prefix:'BPM'}} /><Value value={String(figures.f.level).padStart(3,'0')} om={{prefix:'FL'}} />
        <Value value={String(titles.f.conflicts.length)} om={{prefix:'CONFLICTS'}} /><Value value={`${Math.round(100*titles.f.power)}`} om={{prefix:'THRUST',unit:'%'}} />
      </div>
      <Header title={titles.f.title} om={{keys:{keys:Object.entries(held).map(([k,[,action,face]]) => ({key:k.toUpperCase(),action,face}))},status:warning || `${from.note ? `${from.note}  /  ` : ''}${loading ? 'LOADING' : moment.past ? 'HANDOVER' : playing ? 'PLAYING' : 'HOLDING'}  /  STEP ${String(f.six+1).padStart(2,'0')}`,readouts:{simulation:60,motion:rate}}} />
    </header>

    <section class="top">
      <Panel title="SECTOR / {titles.f.title}">
        <Sector f={traffic} {tags} {vectors} sweep={sweep && motion} {choose} />
        <div class="line spread"><Label text="LOW PARTS SOUTH, HIGH PARTS NORTH" tone="muted" /><Value value={f.planes.length} om={{prefix:'TRK'}} /><Label text={solo ? 'LOCK' : 'AUTO'} tone={solo ? 'pink' : 'blue'} /></div>
      </Panel>
      <Panel title="SPECTRUM / 30 HZ - 16 KHZ">
        <div class="center"><Spectrum f={bands.f} look={bands.f.look} {values} /></div>
        <div class="split pair">
          <div class="stack">
            <RangeSelector label="PASSBAND" max={64} minSpan={4} bind:value={() => [Math.round(values.low*.64),Math.round(values.high*.64)], v => { low = Math.round(v[0]/.64); high = Math.round(v[1]/.64); }}
              om={{span:false,endpoints:false,distribution:{samples:shape,min:0,max:100,plot:'filled',om:false}}} />
            <div class="line tight"><Live state={playing ? 'live' : 'held'} /><Counter current={f.bar+1} total={f.bars} /></div>
          </div>
          <div class="stack">
            <div class="line tight">{#each peaks as p, i (i)}<FrequencyTag frequency={hz(p.hz)} state={i ? 'idle' : 'live'} />{/each}</div>
            <Sparkline samples={history} min={0} max={100} plot="stepped" om={false} />
            <Meter value={meter(levels.left)} fill="segmented" om={{peak:meter(pulse.f.look.held(pulse.f.p,'left')),scale:false}} aria-label="Left level" />
            <Meter value={meter(levels.right)} fill="segmented" om={{peak:meter(pulse.f.look.held(pulse.f.p,'right')),scale:false}} aria-label="Right level" />
          </div>
        </div>
      </Panel>
      <div class="column">
        <Panel title="TELEMETRY / {t.label}"><Wipe k={data.fresh}><Telemetry {t} live={gauges.f.telemetry} /></Wipe></Panel>
        <Panel title="PHASE">
          <div class="split">
            <Phase f={fast.f} look={f.look} />
            <div class="stack">
              <DataTag title="LIKENESS" value={figures.f.look.likeness(figures.f.p).toFixed(2)} state="selected" />
              <DataTag title="LEFT" value={`${read.left.toFixed(1)} DB`} state="idle" />
              <DataTag title="RIGHT" value={`${read.right.toFixed(1)} DB`} state="idle" />
              <DataTag title="LEAN" value={`${read.left>read.right ? 'WEST' : 'EAST'} ${Math.abs(read.left-read.right).toFixed(1)}`} state="idle" />
            </div>
          </div>
        </Panel>
        <div class="split"><Caution f={away.f} /><div class="stack right"><Value value={clockwise(f.left)} om={{prefix:'LEFT'}} /><Value value={f.next ? f.next.title : flight.parts[flight.parts.indexOf(f.part)+1]?.title || (flight.key<4 && scores[flight.key]?.title.toUpperCase() || 'END')} treatment="plain" om={{prefix:'THEN'}} /></div></div>
      </div>
      <div class="column">
        <Panel title="WINDOW"><View {f} ghost={moment.ghost} k={moment.k} height={186} options={{stick,calm:!motion}} /></Panel>
        <Panel title="COMMS"><Wipe k={away.fresh}><Comms f={away.f} lines={5} /></Wipe></Panel>
        <Panel title="NEXT / BARS TO GO"><Wipe k={away.fresh}><Strips f={away.f} count={3} /></Wipe></Panel>
      </div>
    </section>

    <section class="bottom">
      <Panel title="STEPS / BAR {String(steps.f.bar+1).padStart(3,'0')}"><Wipe k={steps.fresh}><Steps f={steps.f} {solo} {choose} tall={236} /></Wipe></Panel>
      <Panel title="LANES"><Wipe k={lanes.fresh}><EventLanes tracks={lanes.f.tracks} window={lanes.f.window} om={{labels:true,playhead:{at:lanes.f.s,om:{now:false}}}} /></Wipe><TimeAxis elapsed={figures.f.seconds} span={Number(flight.seconds(32).toFixed(1))} ticks="major" /></Panel>
      <Panel title="MIX / DB BELOW FULL SCALE"><div class="split"><Wipe k={mixer.fresh}><Mixer f={mixer.f} {solo} {choose} /></Wipe><div class="fader"><Label text="VOL" tone="paper" /><Fader label="Volume" orientation="vertical" bind:value={volume} om={false} /><em>{volume}</em></div></div></Panel>
      <Panel title="VOICE / {v.label}">
        <div class="knobs read">
          {#each [['TONE',v.tone],['VEL',v.velocity],['ECHO',v.echo],['ROOM',v.room],['HALL',v.hall],['DUCK',v.duck]] as [label,value] (label)}<Encoder {label} {value} disabled om={{label:true,value:true}} />{/each}
        </div>
        <Sparkline samples={wave} min={0} max={100} plot="stepped" om={false} />
      </Panel>
      <Panel title="FILTER / LIVE">
        <div class="knobs">
          <Encoder label="LOW" bind:value={() => values.low, v => low = Math.min(v,high-6)} om={{label:true,value:{format:cut}}} />
          <Encoder label="HIGH" bind:value={() => values.high, v => high = Math.max(v,low+6)} om={{label:true,value:{format:cut}}} />
          <Encoder label="RES" bind:value={res} om={{label:true,value:true}} />
          <Encoder label="DRIVE" bind:value={drive} om={{label:true,value:true}} />
          <Encoder label="ECHO" bind:value={() => values.echo, v => echo = v} om={{label:true,value:true}} />
        </div>
        <div class="pads">
          {#each Object.entries(held) as [k,[name,action,face]] (k)}
            <div class={{down:pads.has(name)}}><TriggerPad {action} tabindex={-1} onhit={() => hold(name,true)} onrelease={() => hold(name,false)} om={{binding:{input:'key',keys:[k.toUpperCase()],face}}} /></div>
          {/each}
        </div>
        <div class="line"><Label text="SOUND" tone="muted" /><Label text={direct ? 'DIRECT FROM FILE' : 'THROUGH THE DESK'} tone={direct ? 'green' : 'pink'} /></div>
      </Panel>
      <Panel title="PHRASE / 8 BARS"><Wipe k={phrase.fresh}><Phrase f={phrase.f} /></Wipe>
        <div class="switches"><Switch label="TAGS" bind:checked={tags} om={{label:true}} /><Switch label="SWEEP" bind:checked={sweep} om={{label:true}} /><Switch label="MOTION" bind:checked={motion} om={{label:true}} /></div>
      </Panel>
    </section>

    <footer>
      <div class="drive">
        <Transport label="Playback" playback={playing ? 'playing' : f.seconds>0 ? 'paused' : 'stopped'} position={Math.min(f.seconds,flight.length)} duration={flight.length} oncommand={command} om={{clock:true}} />
        <Scrubber label="Position in sixteenths" duration={end} step={1} bind:value={() => Math.min(Math.floor(f.p),end), v => seek(flight.seconds(v))} om={false} />
      </div>
      <Chart flight={chart.f.flight} f={chart.f} {solo} width={870} seek={p => seek(flight.seconds(p))} />
      <div class="keys">
        <Binding input="key" keys={['SPACE']} om={{action:playing ? 'PAUSE' : 'PLAY'}} />
        <Binding input="key" keys={['←','→']} om={{action:'BAR'}} />
        <Binding input="key" keys={['↑','↓']} om={{action:'PART'}} />
        <Binding input="key" keys={['1-5']} om={{action:'TRACK'}} />
        <Binding input="key" keys={['QWER']} om={{action:'HOLD FX'}} />
        <Binding input="key" keys={['X']} om={{action:'RESET FX'}} />
        <Binding input="key" keys={['M']} om={{action:'MOTION'}} />
        <Binding input="key" keys={['F']} om={{action:'FULL SCREEN'}} />
      </div>
    </footer>
    <p role="status" aria-live="polite">{voice}</p>
  </main>
{/if}

<style>
  .console { position: relative; box-sizing: border-box; width: 1440px; height: 810px; padding: 4px; overflow: hidden; display: grid; grid-template-rows: 36px 418px 262px 1fr; gap: 4px; background: var(--tt-ink); color: var(--tt-paper); font: 11px/13px var(--tt-font); letter-spacing: 1px; -webkit-font-smoothing: none; user-select: none; }
  header { display: flex; align-items: center; gap: 12px; min-width: 0; }
  h1 { margin: 0 6px 0 2px; font: 400 22px/22px var(--tt-font); letter-spacing: 2px; white-space: nowrap; }
  .top { display: grid; grid-template-columns: 392px 396px 284px 1fr; gap: 4px; min-width: 0; }
  .bottom { display: grid; grid-template-columns: 264px 222px 340px 176px 250px 1fr; gap: 4px; min-width: 0; }
  .column { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
  .column > :global(:nth-child(2)) { flex: 1; }
  .right { justify-items: end; align-content: space-evenly; padding-right: 4px; }
  .wide { gap: 14px; margin-right: auto; }
  .line { display: flex; align-items: center; gap: 6px; }
  .tight { gap: 2px; }
  .spread { justify-content: space-between; width: 100%; padding: 0 2px; box-sizing: border-box; }
  .center { display: grid; justify-content: center; width: 100%; }
  .split { display: flex; justify-content: space-between; gap: 6px; width: 100%; }
  .pair { display: grid; grid-template-columns: 181px 181px; justify-content: space-between; }
  .stack { display: grid; gap: 3px; align-content: start; justify-items: start; }
  .fader { display: grid; justify-items: center; gap: 2px; padding-left: 4px; }
  .fader em { font-style: normal; }
  .knobs { display: grid; grid-template-columns: repeat(5, 44px); gap: 2px 3px; }
  .read { grid-template-columns: repeat(3, 54px); --tt-pink: var(--tt-blue); }
  .read :global([aria-disabled="true"]) { filter: none; opacity: 1; cursor: default; }
  .pads { display: grid; grid-template-columns: repeat(2, max-content); gap: 0 14px; margin: -2px 0 -4px; }
  .down :global([data-part="face"]) { background: var(--tt-pink); color: var(--tt-ink); }
  .switches { display: flex; justify-content: space-between; width: 100%; }
  footer { display: grid; grid-template-columns: 200px 870px 1fr; gap: 10px; min-width: 0; }
  .drive { display: grid; align-content: start; gap: 4px; }
  .keys { display: flex; flex-wrap: wrap; align-content: start; gap: 2px 9px; }
  p { position: absolute; width: 1px; height: 1px; margin: 0; overflow: hidden; clip-path: inset(50%); }

</style>
