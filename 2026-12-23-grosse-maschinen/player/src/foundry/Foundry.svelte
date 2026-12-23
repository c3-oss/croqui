<script>
  // The first visit: the page makes the music, and shows it being made.
  import {onMount} from 'svelte';
  import {Panel, Value, Label, Live, Meter, StateLamp, ChatOutput, Counter} from '@totemui/svelte';
  import {Flight, clamp} from '../flight.js';
  import {Window} from '../window.js';
  import {Raster, css} from '../raster.js';
  import {plot, shades, INK, LINE, MUTED, PAPER, ACCENT, FAINT, PANEL, blend} from '../plot.svelte.js';
  import {TITLE, FACES, badge} from '../parts.js';

  let {works, scores, mix, enter} = $props();
  const quiet = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let now = $state(performance.now()), leaving = $state(false);
  const t = $derived((now-works.began)/1000), beat = $derived(quiet ? 0 : Math.floor(t*12));
  const share = $derived(works.share(undefined,now)), ready = $derived(works.has(1));
  const colors = FACES.map(f => ACCENT[f]), tones = [...colors,PAPER], ramps = tones.map(c => shades(c,16));
  const luck = (a,b = 0) => { const n = Math.sin(a*127.1+b*311.7)*43758.5453; return n-Math.floor(n); };
  const clock = s => `${String(Math.floor(s/60)).padStart(2,'0')}:${String(Math.floor(s%60)).padStart(2,'0')}`;

  const words = {bus:'BUS',limiter:'LIMITER',spectrum:'SPECTRUM',encoder:'ENCODER'};
  const lines = $derived([...scores.map(s => s.title),'Nonstop'].map((title,line) => {
    const jobs = works.jobs.filter(j => j.line===line), busy = jobs.filter(j => j.state==='busy'), piece = works.made[line+1], j = busy[0];
    const doing = piece==='file' ? 'FROM THE FINISHED FILE' : piece ? 'READY' : !j ? 'WAITING' : line===4 && j.id!=='5' ? `PARTS ${busy.map(b => Number(b.id[1])+1).join(', ')}` : words[j.step] || badge(j.step ?? 'bus').label;
    return {line,title,jobs,busy,piece,doing,share:works.share(line,now),face:css(tones[line])};
  }));
  // The window goes round the tracks in work.
  const active = $derived.by(() => {
    const all = lines.flatMap(l => l.line<4 ? l.busy.length ? [l.line] : [] : l.busy.map(j => j.id==='5' ? 3 : Number(j.id[1])));
    return all.length ? all[Math.floor(t/7)%all.length] : 3;
  });

  // Every finished channel leaves its level in each bar. The one in work is
  // scanned from left to right over the strokes that the score asks for.
  const W = 568, H = 104;
  const chart = line => plot(W,H,r => {
    const {jobs, piece} = lines[line], ramp = ramps[line], tone = tones[line];
    if (line===4) return set(r,jobs,piece);
    const s = scores[line], [j] = jobs, bars = s.bars, high = Math.floor(H/s.channels.length), x = b => Math.round(b/bars*W);
    for (let b=0; b<=bars; b+=16) for (let y=0; y<H; y+=3) r.dot(x(b),y,FAINT);
    const after = piece || j.at>=s.channels.length, press = after && !piece ? clamp((j.at-s.channels.length+j.within(now,works.pace))/4) : 1;
    s.channels.forEach((c,k) => {
      const y = k*high, row = j.rows[k], head = !piece && j.state==='busy' && j.at===k ? j.within(now,works.pace) : -1;
      for (const [a,e] of spans[line][k]) r.box(x(a),y+(high>>1),Math.max(1,x(e)-x(a)),1,LINE);
      if (row || piece) for (let b=0; b<bars; ++b) {
        const v = row ? clamp((row[b]-100)/130) : spans[line][k].some(([a,e]) => b>=a && b<e) ? .6 : 0;
        if (v>0) r.box(x(b),y,x(b+1)-x(b),high-1,ramp[Math.round(v*(after && b/bars>press ? 9 : 14))]);
      }
      if (head<0) return;
      const hx = Math.round(head*W);
      for (let i=0; i<hx; i+=2) if (luck(i,k+beat)<.5) r.dot(i,y+Math.floor(luck(i,beat+7)*(high-1)),tone);
      for (let i=0; i<40; ++i) if (luck(i,beat)<.6*(1-i/40)) r.dot(hx-i,y+Math.floor(luck(i,beat+3)*(high-1)),PAPER);
      r.box(hx,y,2,high-1,PAPER);
    });
    if (after && !piece) { const px = Math.round(press*W); r.box(px,0,1,H,PAPER); for (let y=0; y<H; ++y) if (luck(y,beat)<.5) r.dot(px+1+Math.floor(luck(y,beat+1)*10),y,tone); }
  });
  // The set: its four parts, each where it plays.
  function set(r, jobs, piece) {
    const all = mix.length, x = p => Math.round(p/all*W);
    mix.tracks.forEach((q,i) => {
      const a = x(q.at+q.from), b = x(q.at+q.to), y = 3+i*26, j = jobs[i], done = piece ? 1 : j.share(now,works.pace), hx = a+Math.round((b-a)*done), ramp = ramps[i];
      for (let k=a; k<b; ++k) for (let v=0; v<20; ++v) {
        if (k<hx) r.dot(k,y+v,ramp[Math.round(4+9*luck(k>>2,(v>>2)+9*i))]); else if ((k+v)%4===0 && v%4===0) r.dot(k,y+v,FAINT);
      }
      if (done>0 && done<1) { r.box(hx,y-1,2,22,PAPER); for (let n=0; n<10; ++n) r.dot(hx-Math.floor(luck(n,beat)*24),y+Math.floor(luck(n,beat+5)*20),PAPER); }
    });
    const join = jobs[4];
    if (join.state==='busy' && !piece) { const px = Math.round(join.share(now,works.pace)*W); r.box(px,0,2,H,PAPER); for (let y=0; y<H; y+=2) r.dot(px-2-Math.floor(luck(y,beat)*16),y,PAPER); }
  }
  // The bars in which each channel plays.
  const spans = scores.map((s,i) => { const {channels} = new Flight(i+1,scores,mix).parts[0].session; return s.channels.map(({name}) => channels.find(c => c.name===name).spans.map(([a,e]) => [Math.max(0,a/16),Math.min(s.bars,e/16)])); });

  // A gear for each line, turning while the line works.
  const gear = line => plot(40,40,r => {
    const l = lines[line], on = l.busy.length>0, teeth = [8,10,7,12,16][line], a = on && !quiet ? now/1000*(line&1 ? -1 : 1)*1.1 : 0, tone = l.piece ? tones[line] : on ? PAPER : LINE;
    const ring = (n,f) => Array.from({length:n},(_,i) => { const [q,b] = f(i); return [20+q*Math.cos(b),20+q*Math.sin(b)]; });
    const body = ring(4*teeth,i => [(i&3)<2 ? 18 : 14,a+(i-.5)/(4*teeth)*2*Math.PI]);
    r.fill(body,blend(INK,tone,l.piece ? .5 : .18),tone,l.piece ? .5 : .25);
    body.forEach(([x,y],i) => { const [u,v] = body[(i+1)%body.length]; r.line(x,y,u,v,tone); });
    r.fill(ring(20,i => [6,i/20*2*Math.PI]),INK);
    for (let i=0; i<3; ++i) { const b = a+i/3*2*Math.PI; r.dot(20+10*Math.cos(b),20+10*Math.sin(b),PAPER); r.dot(21+10*Math.cos(b),20+10*Math.sin(b),PAPER); }
  });

  // The landscape of the track in work, drawn as far as the whole has come.
  const VW = 516, VH = 214, trip = new Flight(5,scores,mix), view = new Window(VW,VH), bare = new Raster(VW,VH);
  const scene = plot(VW,VH,r => {
    const q = trip.parts[active], f = trip.read(trip.seconds(q.start+16*40)+(quiet ? 0 : t*1.2)%150);
    view.draw(trip,f,{calm:quiet,hud:false});
    const head = Math.round(share*VH);
    bare.clear(INK);
    for (let y=0; y<VH; y+=6) for (let x=0; x<VW; x+=6) bare.dot(x,y,FAINT);
    for (let i=0; i<VW*VH; ++i) { const y = Math.floor(i/VW), x = i%VW; r.px[i] = y<head || (x&3)===0 && (y&1)===0 ? view.r.px[i] : bare.px[i]; }
    if (share<1) {
      const tone = tones[active];
      r.box(0,head,VW,1,PAPER);
      for (let x=0; x<VW; ++x) { const d = Math.floor(luck(x,beat)**3*18); if (d) r.box(x,head-d,1,d,blend(INK,tone,.7)); }
    }
  });

  // The sound that came last.
  const signal = plot(516,64,r => {
    const w = works.wave;
    for (let x=0; x<516; x+=4) r.dot(x,32,LINE);
    if (!w) return;
    let top = .02; for (const v of w.data) top = Math.max(top,Math.abs(v));
    const age = clamp((now-seen)/400), n = Math.floor(516*age), y = i => Math.round(32-28*w.data[Math.min(479,Math.floor(i/516*480))]/top);
    for (let x=1; x<n; ++x) r.line(x-1,y(x-1),x,y(x),tones[w.line]);
    if (n<516) r.box(n,2,2,60,PAPER);
  });
  let seen = $state(0);
  $effect(() => { if (works.wave) seen = performance.now(); });

  // The big bar: one block a step, and a light that runs through it.
  const BLOCKS = 118;
  const bar = plot(BLOCKS*8,40,r => {
    const full = share*BLOCKS, run = quiet ? -9 : (t*70)%(BLOCKS+40);
    for (let i=0; i<BLOCKS; ++i) {
      const x = 8*i, tone = colors[Math.floor(i/BLOCKS*4)], near = Math.max(0,1-Math.abs(run-i)/9);
      if (i+1<=full) { r.box(x,0,6,40,blend(tone,PAPER,.75*near)); for (let y=1; y<40; y+=2) r.box(x,y,6,1,blend(blend(INK,tone,.55),PAPER,.5*near)); }
      else if (i<full) { const h = Math.round(40*(full-i)); r.box(x,40-h,6,h,PAPER); for (let y=0; y<40-h; y+=4) r.box(x,y,6,1,LINE); }
      else { r.box(x,0,6,40,PANEL); r.box(x,19,6,2,near>.4 ? MUTED : LINE); }
    }
  });

  const runs = $derived(works.lines.slice(-15).map((l,i,all) => ({text:`${clock(l.at)} ${l.who.toUpperCase().padEnd(9,'\u00a0')}${l.text}${i<all.length-1 ? '\n' : ''}`,highlight:l.tone || undefined})));
  const left = $derived.by(() => {
    // The bar's own speed says when the first track and the rest are due.
    const first = works.share(0,now);
    return {first:first>.04 ? Math.max(1,t*(1-first)/first) : null,all:share-works.base>.04 ? Math.max(1,t*(1-share)/(share-works.base)) : null};
  });
  const memory = $derived(works.jobs.filter(j => j.state==='busy').length);

  function go() { if (!ready || leaving) return; leaving = true; enter(); }
  const keydown = e => { if ((e.key==='Enter' || e.key===' ') && ready && !(e.target instanceof HTMLButtonElement)) { e.preventDefault(); go(); } };
  onMount(() => {
    let frame, last = 0;
    const step = quiet ? 500 : 66;
    const loop = ms => { frame = requestAnimationFrame(loop); if (ms-last>=step) { last = ms; now = performance.now(); } };
    frame = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(frame);
  });
  // The page wipes away over the console.
  const wipe = () => ({duration:quiet ? 0 : 480,css:k => `clip-path: inset(${Math.round(12*(1-k))/12*100}% 0 0 0)`});
</script>

<svelte:window onkeydown={keydown} />

<main class="foundry" out:wipe>
  <header>
    <h1>{TITLE}</h1><b>FOUNDRY</b>
    <Label text="YOUR BROWSER IS SYNTHESIZING THE ALBUM FROM ITS SCORE" tone="muted" />
    <div class="line push">
      <Value value={String(works.cores)} om={{prefix:'CORES'}} /><Value value={`${memory}/${works.crew}`} om={{prefix:'WORKERS'}} /><Value value={clock(t)} om={{prefix:'TIME'}} />
      <Live state={works.complete ? 'held' : 'live'} om={{word:false}} />
    </div>
  </header>

  <section class="work">
    <Panel title="PRODUCTION / 4 TRACKS, 1 SET">
      <div class="lines">
        {#each lines as l (l.line)}
          <article class={{busy:l.busy.length,done:l.piece}} style="--tt-blue: {l.face}">
            <canvas {@attach gear(l.line)}></canvas>
            <div class="name">
              <b>{l.title.toUpperCase()}</b>
              <StateLamp state={l.piece ? 'on' : l.busy.length ? 'selected' : 'pending'} om={{word:false}} /><span class="doing">{l.doing}</span>
              <Meter value={Math.round(100*l.share)} fill="segmented" om={{scale:false}} aria-label={l.title} />
              {#if l.line<4}<Counter current={l.piece ? l.jobs[0].steps.length : l.jobs[0].at} total={l.jobs[0].steps.length} />{:else}<Counter current={l.piece ? 5 : l.jobs.filter(j => j.state==='done').length} total={5} />{/if}
            </div>
            <canvas class="chart" {@attach chart(l.line)}></canvas>
            <em>{String(Math.floor(100*l.share)).padStart(3,'0')}</em>
          </article>
        {/each}
      </div>
    </Panel>
    <div class="side">
      <Panel title="WINDOW / {scores[active].title.toUpperCase()}"><canvas {@attach scene}></canvas></Panel>
      <Panel title="SIGNAL / {works.wave ? `${works.wave.title.toUpperCase()} WITH ${works.wave.name}` : 'SILENCE'}"><canvas {@attach signal}></canvas></Panel>
      <Panel title="LOG"><div class="log"><ChatOutput {runs} size="compact" highlight="ink" style="--tt-chat-width:510px" om={{}} /></div></Panel>
    </div>
  </section>

  <footer>
    <strong>{String(Math.floor(100*share)).padStart(3,'0')}<i>%</i></strong>
    <div class="total">
      <canvas {@attach bar}></canvas>
      <div class="line spread"><Label text={works.complete ? 'EVERYTHING IS READY' : left.all ? `ABOUT ${clock(left.all)} TO GO. YOU CAN LISTEN WHILE IT WORKS` : 'WARMING UP'} tone="paper" /><Label text="KEPT IN THIS BROWSER FOR THE NEXT VISIT" tone="muted" /></div>
    </div>
    <div class="go">
      <button class="enter" disabled={!ready} onclick={go}>{ready ? 'ENTER' : left.first ? `DRAHT IN ${clock(left.first)}` : 'DRAHT FIRST'}</button>
      {#if !works.complete}<button class="skip" onclick={() => works.skip()}>USE THE FINISHED FILES INSTEAD</button>{/if}
    </div>
  </footer>
  <p role="status" aria-live="polite">{ready ? 'Draht is ready. Press Enter.' : 'Making the music.'}</p>
</main>

<style>
  .foundry { position: absolute; z-index: 1; box-sizing: border-box; width: 1440px; height: 810px; padding: 4px; overflow: hidden; display: grid; grid-template-rows: 36px 1fr 112px; gap: 4px; background: var(--tt-ink); color: var(--tt-paper); font: 11px/13px var(--tt-font); letter-spacing: 1px; -webkit-font-smoothing: none; user-select: none; }
  header, .line { display: flex; align-items: center; gap: 12px; }
  h1 { margin: 0 0 0 2px; font: 400 22px/22px var(--tt-font); letter-spacing: 2px; }
  header > b { padding: 0 6px 1px 8px; background: var(--tt-paper); color: var(--tt-ink); font: 400 22px/25px var(--tt-font); letter-spacing: 2px; }
  .push { margin-left: auto; padding-right: 4px; }
  .spread { justify-content: space-between; width: 100%; }
  canvas { display: block; image-rendering: pixelated; }
  .work { display: grid; grid-template-columns: 1fr 528px; gap: 4px; min-height: 0; }
  .side { display: grid; grid-template-rows: 236px 86px 1fr; gap: 4px; min-height: 0; }
  .lines { display: grid; grid-template-rows: repeat(5,1fr); width: 100%; height: 100%; }
  article { display: grid; grid-template-columns: 40px 184px 568px 1fr; align-items: center; gap: 8px; border-top: 1px solid var(--tt-line); color: var(--tt-muted); }
  article:first-child { border-top: 0; }
  article.busy, article.done { color: var(--tt-paper); }
  .name { display: grid; grid-template-columns: auto 1fr; gap: 5px; align-items: center; min-width: 0; }
  .name b, .name :global([data-totem="Meter"]), .name :global([data-totem="Counter"]) { grid-column: 1 / 3; }
  .name b { font: 400 22px/22px var(--tt-font); letter-spacing: 0; }
  .done b { color: var(--tt-blue); }
  .doing { overflow: hidden; white-space: nowrap; }
  article em { justify-self: center; font: 400 22px/22px var(--tt-font); letter-spacing: 1px; }
  .log { display: flex; align-items: end; width: 100%; height: 100%; overflow: hidden; }
  .log :global(.chat) { padding: 0 2px; }
  footer { display: grid; grid-template-columns: 216px 944px 1fr; align-items: center; gap: 14px; border-top: 1px solid var(--tt-line); }
  strong { font: 400 88px/88px var(--tt-font); letter-spacing: -2px; white-space: nowrap; }
  strong i { font: 400 22px/22px var(--tt-font); }
  .total { display: grid; gap: 9px; }
  .go { display: grid; gap: 8px; justify-items: stretch; }
  button { padding: 0; border: 0; background: none; color: var(--tt-muted); font: 11px/13px var(--tt-font); letter-spacing: 1px; cursor: pointer; }
  .enter { height: 52px; border: 1px solid var(--tt-line); font-size: 22px; line-height: 22px; }
  .enter:enabled { background: var(--tt-paper); color: var(--tt-ink); animation: call 1s steps(2) infinite; }
  .enter:disabled { cursor: progress; background: repeating-conic-gradient(var(--tt-ink) 0 25%, #1e1e24 25% 50%) 0 0 / 4px 4px; }
  .skip:hover, button:focus-visible { color: var(--tt-paper); }
  .enter:enabled:hover, .enter:enabled:focus-visible { background: var(--tt-green); color: var(--tt-ink); }
  button:focus-visible { outline: 1px solid var(--tt-paper); outline-offset: 2px; }
  @keyframes call { 0% { box-shadow: 0 0 0 1px var(--tt-ink), 0 0 0 2px var(--tt-paper); } 50% { box-shadow: none; } }
  @media (prefers-reduced-motion: reduce) { .enter:enabled { animation: none; } }
  p { position: absolute; width: 1px; height: 1px; margin: 0; overflow: hidden; clip-path: inset(50%); }
</style>
