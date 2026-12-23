<script>
  // The whole flight: loudness on top and one line per part. A click goes there.
  import {plot, INK, LINE, MUTED, PAPER, ACCENT, FAINT, blend} from './plot.svelte.js';
  let {flight, f, width = 800, line = 3, crown = 18, solo = null, seek} = $props();
  const most = $derived(Math.max(...flight.parts.map(q => q.session.channels.length))), height = $derived(crown+2+most*line);
  const x = p => Math.round(p/flight.steps*(width-1));
  const chart = $derived(plot(width,height,r => {
    const now = x(f.p), beats = flight.look.beats, n = beats.length;
    if (n) for (let i=0; i<width; ++i) {
      const a = Math.floor(i/width*n), b = Math.max(a+1,Math.floor((i+1)/width*n));
      let v = 0; for (let k=a; k<b; ++k) v = Math.max(v,beats[k]);
      const h = Math.round(Math.max(0,v/255-.45)/.45*crown), part = flight.parts.findLast(q => q.start<=i/width*flight.steps);
      r.box(i,crown-h,1,h,i<=now ? ACCENT[part.face] : blend(INK,ACCENT[part.face],.38));
    }
    for (const q of flight.parts) {
      const accent = ACCENT[q.face];
      for (let b=0; b<=q.session.bars; b+=16) { const a = x(q.start+16*b); for (let y=crown+1; y<height; y+=2) r.dot(a,y,FAINT); }
      q.session.channels.forEach((c,j) => {
        for (const [s,e] of c.spans) {
          const a = x(q.start+Math.max(0,s)), b = Math.max(a+1,x(q.start+e)), y = crown+2+j*line, live = f.p>=q.start+s && f.p<q.start+e;
          const tone = solo===c.name ? ACCENT.pink : live ? PAPER : null;
          r.box(a,y,b-a,line-1,tone || blend(INK,accent,.3));
          if (!tone && now>a) r.box(a,y,Math.min(b,now)-a,line-1,blend(INK,accent,.75));
        }
      });
    }
    r.box(now-1,0,3,2,PAPER); r.box(now,0,1,height,PAPER);
  }));
  function go(e) {
    if (e.buttons!==1) return;
    const box = e.currentTarget.getBoundingClientRect();
    seek?.(Math.max(0,Math.min(1,(e.clientX-box.left)/box.width))*flight.steps);
  }
</script>

<div class="chart" style:height="{height}px" role="presentation" onpointerdown={e => { e.currentTarget.setPointerCapture(e.pointerId); go(e); }} onpointermove={go}><canvas {@attach chart}></canvas></div>

<style>
  .chart { cursor: pointer; touch-action: none; }
  canvas { display: block; image-rendering: pixelated; }
</style>
