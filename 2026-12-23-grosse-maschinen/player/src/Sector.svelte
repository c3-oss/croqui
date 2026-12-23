<script>
  // The sector. Every part is an aircraft, and each stroke sends a ring from it.
  import {MovementTrail, Blip, DataTag, Callout, Marker} from '@totemui/svelte';
  import {plot, LINE, MUTED, PAPER, ACCENT, FAINT, blend, INK} from './plot.svelte.js';
  import {track} from './sector.js';
  import {last} from '../../apartments/score.js';
  let {f, turn = 64, size = 384, tags = true, vectors = true, sweep = true, choose, calls = true} = $props();
  const px = p => ({left:Math.round((p.x+64)*size/128),top:Math.round((64-p.y)*size/128)});
  const chosen = $derived(f.planes.find(a => a.chosen));
  const trail = $derived.by(() => { const t = chosen ? track(chosen.c,chosen.step,14,2) : []; return t.length>1 ? t : [{x:0,y:-90},{x:0,y:-90}]; });

  const paint = r => {
    const mid = size/2, accent = f.accent;
    if (sweep) {
      const a = f.p/turn*2*Math.PI, reach = size*.72;
      for (let k=0; k<26; ++k) {
        const u = a-k*.018, c = k ? blend(INK,accent,.36*(1-k/26)) : blend(INK,accent,.8);
        r.line(mid,mid,mid+reach*Math.sin(u),mid-reach*Math.cos(u),c,k ? 1+(k>>3) : 0);
      }
    }
    // The airway from west to east.
    for (const y of [.44,.52]) r.line(0,size*y,size,size*(y-.21),LINE,2);
    for (const a of f.planes) {
      const at = px(a), way = a.leaving ? [] : track(a.c,a.step,16,2), dim = a.guest || a.state==='out';
      if (!a.chosen) way.forEach((p,i) => { const q = px(p); r.dot(q.left,q.top,i>10 ? MUTED : LINE); if (i>12) r.dot(q.left+1,q.top,LINE); });
      if (vectors && !a.leaving) {
        const end = {x:a.x,y:a.y}, was = track(a.c,a.step,3,2)[0] || end, l = Math.hypot(end.x-was.x,end.y-was.y) || 1, k = (8+a.speed*.13)/l;
        r.line(at.left,at.top,at.left+(end.x-was.x)*k,at.top-(end.y-was.y)*k,a.chosen ? ACCENT.pink : dim ? FAINT : a.hit ? PAPER : MUTED);
      }
      if (a.c.count && !dim) {
        const s = a.step+(f.p-a.at), i = last(a.c,s), age = i<0 ? 9 : s-a.c.at[i];
        if (age < 3) {
          const rad = 5+age*(a.kind==='diamond' ? 9 : 5), c = blend(INK,a.chosen ? ACCENT.pink : accent,(1-age/3)*(.35+.65*a.c.vel[i])), n = Math.ceil(rad*3);
          for (let j=0; j<n; ++j) r.dot(at.left+Math.round(rad*Math.cos(j/n*6.283)),at.top+Math.round(rad*Math.sin(j/n*6.283)),c);
        }
      }
    }
    for (const [a,b] of f.conflicts) { const p = px(a), q = px(b); r.line(p.left,p.top,q.left,q.top,ACCENT.red,2); }
  };

  const alarm = $derived.by(() => {
    if (!calls || !f.conflicts.length) return null;
    const [a,b] = f.conflicts[0], p = px(a);
    return {left:Math.max(4,Math.min(p.left-40,size-90)),top:p.top>size-90 ? p.top-72 : p.top+26,text:`${a.code} ${b.code}`};
  });
  // Tags take the first free place around their aircraft.
  const placed = $derived.by(() => {
    const taken = [], out = new Map(), w = 58, h = 28, hot = f.conflicts.flat();
    if (alarm) taken.push([alarm.left,alarm.top,86,60]);
    if (chosen) { const p = px(chosen); taken.push([p.left-8,p.top-8,16,16]); out.set(chosen,spot(p,82,60,taken)); }
    for (const a of f.planes) if (!a.chosen && a.state!=='out') { const p = px(a); out.set(a,{...spot(p,w,h,taken),hot:hot.includes(a)}); }
    return out;
  });
  function spot(p, w, h, taken) {
    const gap = 9, tries = [[gap,-h+4],[gap,2],[-gap-w,-h+4],[-gap-w,2],[-w/2,-h-gap],[-w/2,gap]];
    let best = null, least = 1e9;
    for (const [dx,dy] of tries) {
      const x = Math.max(2,Math.min(size-w-2,p.left+dx)), y = Math.max(2,Math.min(size-h-2,p.top+dy));
      const over = taken.reduce((sum,[a,b,c,d]) => sum+Math.max(0,Math.min(x+w,a+c)-Math.max(x,a))*Math.max(0,Math.min(y+h,b+d)-Math.max(y,b)),0);
      if (over < least) { least = over; best = {left:Math.round(x),top:Math.round(y)}; }
      if (!over) break;
    }
    taken.push([best.left,best.top,w,h]);
    return {...best,crowded:least>w*h*.35};
  }
  const three = n => String(Math.round(n)%360).padStart(3,'0');
</script>

<div class="sector" style:width="{size}px" style:height="{size}px">
  <canvas {@attach plot(size,size,paint)}></canvas>
  <div class="grid" style:zoom={size/128}>
    <MovementTrail points={trail} om={{grid:{om:{divisions:true,quadrants:{upperLeft:'N W',upperRight:'N E',lowerLeft:'S W',lowerRight:'S E'}}},points:true}} />
  </div>
  {#each f.planes as a (a.id)}
    {@const p = px(a)}
    <button type="button" tabindex="-1" class={{dim:a.guest || a.state==='out'}} style:left="{p.left}px" style:top="{p.top}px" aria-label={`Follow ${a.c.label}`} onclick={() => choose?.(a.c.name)}>
      <Blip kind={a.kind} tone={a.chosen ? 'pink' : a.guest || a.state==='out' ? 'muted' : a.hit ? 'paper' : 'blue'} />
    </button>
  {/each}
  {#if tags}
    {#each placed as [a,at] (a.id)}
      {#if a.chosen}
        <div class="tag" style:left="{at.left}px" style:top="{at.top}px"><Callout accent="signal" lines={[`${a.code} ${a.c.squawk}`,`FL${a.fl} ${three(f.telemetry.course)}`,`${a.speed}KT ${a.state==='in' ? 'ARR' : a.hit ? 'HIT' : '---'}`]} om={{third:true}} /></div>
      {:else if !at.crowded}
        <div class="tag" style:left="{at.left}px" style:top="{at.top}px"><DataTag title={a.code} value={`FL${a.fl}`} state={at.hot || a.state==='in' ? 'selected' : 'idle'} /></div>
      {/if}
    {/each}
  {/if}
  {#if alarm}
    <div class="tag alert" style:left="{alarm.left}px" style:top="{alarm.top}px"><Callout accent="secondary" lines={['CONFLICT',alarm.text]} /></div>
  {/if}
</div>

<style>
  .sector { position: relative; overflow: hidden; }
  canvas, .grid { position: absolute; left: 0; top: 0; }
  canvas { image-rendering: pixelated; z-index: 1; mix-blend-mode: lighten; }
  button { all: unset; position: absolute; z-index: 2; display: grid; place-content: center; width: 15px; height: 15px; translate: -7px -7px; cursor: pointer; }
  .dim { opacity: .5; }
  .tag { position: absolute; z-index: 2; pointer-events: none; }
  .tag :global([data-totem]) { background: var(--tt-ink); }
  .alert { background: var(--tt-ink); }
</style>
