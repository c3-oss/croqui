import {W, H, INK, bytes, clear, clip, unclip, develop, origin, rect, plate} from './pixels.js';
import {text, width} from './font.js';
import {Session, Mix, ease, clamp} from './score.js';
import {House, drawSky} from './scene.js';
import {Rack, Transport, MixBar, help, TOP, HELP, STRIP, LINE, RULER, MIXBAR, YELLOW} from './desk.js';
import {Clock} from './clock.js';

const K = INK, query = new URLSearchParams(location.search);
const canvas = document.getElementById('screen'), voice = document.getElementById('voice');
const context = canvas.getContext('2d',{alpha:false}), image = new ImageData(bytes,W,H);
const quiet = matchMedia('(prefers-reduced-motion: reduce)');
const time = new Clock(new Audio());
time.audio.preload = 'auto';

const TAIL = 3; // seconds after the last bar
const scores = [], tabs = [];
let mix = null, scene = null, solo = null, calm = query.has('calm') || quiet.matches, controls = true, hover = null;
let dirty = true, notice = [], warning = '', drag = null;

const say = s => { voice.textContent = s; };
const get = async url => { try { const r = await fetch(url); return r.ok ? await r.json() : null; } catch { return null; } };

async function audioFor(name) {
  for (const type of ['mp3','wav']) {
    const url = `../audio/${encodeURIComponent(`${name}.${type}`)}`;
    try { if ((await fetch(url,{method:'HEAD'})).ok) return url; } catch { /* the next one */ }
  }
  return null;
}

// One track fills the screen. In the set each track takes half of it and the
// view walks along the street.
function stage(sessions, w, mixbar) {
  const most = Math.max(...sessions.map(s => s.channels.length));
  const top = TOP+(mixbar ? MIXBAR : 0), strip = !mixbar && sessions[0].meet ? STRIP+15 : STRIP, y = H-HELP-most*LINE-RULER-strip-1;
  return sessions.map(s => {
    const rack = new Rack(s,w,y,strip);
    return {session:s,w,rack,house:new House(s,w,top,y,i => rack.rowY(i)+(LINE>>1))};
  });
}

let ticket = 0;
async function open(key, at = 0) {
  const mine = ++ticket, tab = tabs.find(t => t.key===key), playing = time.playing;
  time.pause();
  solo = null; notice = []; warning = ''; scene = null;
  if (!tab.ready) {
    time.load(null,0);
    notice = !scores.some(Boolean) ? ['There are no scores to show yet.','Run make ep in this folder and reload the page.']
      : [`Track ${key} has not been rendered yet.`,'Run make ep in this folder and reload the page.'];
    scene = {key,parts:[],length:0,bpm:0};
    dirty = true; say(notice.join(' '));
    return;
  }
  if (key === 5) {
    scene = {key,mix,bar:new MixBar(mix,TOP),parts:stage(mix.tracks.map(t => t.session),W/2,true),title:mix.title,
             length:mix.seconds(mix.length),toStep:t => mix.step(t),toTime:p => mix.seconds(p),steps:mix.length};
    scene.parts.forEach((p,i) => { p.cue = mix.tracks[i]; });
  } else {
    const s = new Session(scores[key-1],key);
    scene = {key,parts:stage([s],W),title:s.title,length:s.seconds(s.steps)+TAIL,
             toStep:t => t*s.bpm/15,toTime:p => s.seconds(p),steps:s.steps};
  }
  const view = query.get('view');
  if (view) for (const p of scene.parts) if (view!=='wall' || p.session.meet) p.rack.view = view;
  document.title = `${scene.title}, Große Maschinen`;
  dirty = true;
  const still = query.has('bar'), url = still ? null : await audioFor(key===5 ? mix.title : `${String(key).padStart(2,'0')} - ${scene.title}`);
  if (mine !== ticket) return;
  time.load(url,scene.length);
  if (!url && !still) warning = 'No audio: run make ep';
  if (at) time.seek(at);
  if (playing) toggle();
  say(warning ? `${scene.title}. ${warning}. The score plays in silence.` : scene.title);
  dirty = true;
}

async function toggle() {
  if (!scene?.length) return;
  if (time.playing) { time.pause(); say('Paused'); }
  else try { await time.play(); say('Playing'); } catch (e) {
    if (e.name === 'AbortError' || e.name === 'NotAllowedError') return;
    const at = time.now;
    time.load(null,scene.length); time.seek(at);
    warning = 'The audio did not open';
    time.play();
  }
  dirty = true;
}

const seek = step => { if (scene?.length) { time.seek(scene.toTime(clamp(step,0,scene.steps))); dirty = true; } };
const position = () => scene.toStep(time.now);
function walk(bars) {
  if (!scene?.length) return;
  const at = position()/16;
  // A step back soon after a bar line goes to the bar before.
  seek(16*(bars>0 ? Math.floor(at+1e-6)+bars : Math.ceil(at-.25)+bars));
}

// Tracks on screen now, and where each one stands.
function layout() {
  if (!scene.mix) return scene.parts.map(p => ({...p,x:0,step:position()}));
  const p = position(), weight = c => calm ? Number(p>=c.first && p<c.last) : ease((p-c.first+16)/16)*(1-ease((p-c.last)/16));
  let sum = 0, at = 0;
  scene.parts.forEach((q,i) => { const w = weight(q.cue); sum += w; at += w*i; });
  const n = scene.parts.length, middle = sum>.001 ? at/sum : p<scene.parts[0].cue.first ? 0 : n-1, focus = n>1 ? clamp(middle,.5,n-1.5) : 0;
  return scene.parts.map((q,i) => ({...q,x:Math.round((i-focus+.5)*W/2),step:p-q.cue.at})).filter(q => q.x<W && q.x>-q.w);
}

function plaque(lines, y) {
  const w = Math.max(...lines.map(s => width(s)))+20, x = (W-w)>>1;
  plate(x,y,w,lines.length*12+8,K+0,6); rect(x,y,3,lines.length*12+8,YELLOW);
  lines.forEach((s,i) => text(s,x+11,y+7+12*i,i ? K+4 : K+6));
}

function paint() {
  clear(K+0); origin(0);
  const bottom = scene?.parts[0]?.rack.y ?? H-HELP;
  const top = TOP+(scene?.mix ? MIXBAR : 0);
  if (scene) {
    const bpm = scene.mix ? scene.mix.tempoAt(position()) : scene.parts[0]?.session.bpm || 120, view = {bpm,solo,calm};
    const shown = scene.length ? layout() : [];
    drawSky(Math.max(0,...shown.map(q => q.step>=-q.session.pre && q.step<=q.session.steps ? q.session.full(q.step) : 0)),top,bottom);
    for (const q of shown) {
      origin(q.x);
      clip(0,top,q.w,H-top);
      q.house.draw(q.step,view);
      q.rack.draw(q.step,view);
      unclip();
    }
    origin(0);
    if (scene.mix) scene.bar.draw(position());
    const main = shown.length>1 ? shown.reduce((a,b) => Math.abs(b.x-W/4)<Math.abs(a.x-W/4) ? b : a) : shown[0];
    transport.draw({current:scene.key,playing:time.playing,step:scene.length ? position() : 0,bpm:scene.length ? bpm : 0,time:time.now,length:scene.length,ready:scene.length>0,hover,warning});
    if (notice.length) plaque(notice,150);
    if (controls) help({tabs:tabs.length,playing:time.playing,calm,view:main?.rack.view,cycles:shown.some(q => q.session.meet)});
  } else plaque(['Opening the scores...'],150);
  develop();
  context.putImageData(image,0,0);
}

function fit() {
  const d = devicePixelRatio || 1, k = Math.min(innerWidth*d/W,innerHeight*d/H), s = Math.floor(k)>.94*k ? Math.floor(k) : k;
  canvas.style.width = `${W*s/d}px`; canvas.style.height = `${H*s/d}px`;
  dirty = true;
}

function find(event) {
  const r = canvas.getBoundingClientRect(), x = Math.floor((event.clientX-r.left)*W/r.width), y = Math.floor((event.clientY-r.top)*H/r.height);
  const bar = transport.hit(x,y);
  if (bar || !scene?.length) return bar;
  const spot = scene.mix?.tracks && scene.bar.hit(x,y);
  if (spot) return spot;
  for (const q of layout()) {
    if (x<q.x || x>=q.x+q.w) continue;
    const got = q.rack.hit(x-q.x,y);
    if (got?.step !== undefined) return {position:got.step+(q.cue?.at || 0),lane:q};
    if (got) return got;
    const channel = q.house.hit(x-q.x,y);
    if (channel) return {channel};
  }
  return null;
}

canvas.addEventListener('pointerdown',event => {
  const got = find(event);
  canvas.focus();
  if (!got) { if (solo) { solo = null; dirty = true; } return; }
  if (got.play) toggle();
  if (got.tab) open(got.tab.key);
  if (got.channel) { solo = solo===got.channel ? null : got.channel; say(solo ? `Channel ${solo.label}` : 'All channels'); }
  if (got.position !== undefined) { drag = got.lane ? 'lane' : 'bar'; canvas.setPointerCapture(event.pointerId); seek(got.position); }
  dirty = true;
});
canvas.addEventListener('pointermove',event => {
  const got = find(event);
  if (drag && got?.position !== undefined && (drag==='lane') === Boolean(got.lane)) seek(got.position);
  canvas.style.cursor = got ? 'pointer' : 'default';
  if (hover !== (got?.tab || null)) { hover = got?.tab || null; dirty = true; }
});
for (const e of ['pointerup','pointercancel']) canvas.addEventListener(e,() => { drag = null; });

addEventListener('keydown',event => {
  if (event.ctrlKey || event.metaKey || event.altKey) return;
  const key = event.key, all = scene?.parts.flatMap(p => p.session.channels) || [];
  if (key===' ') { if (!event.repeat) toggle(); }
  else if (key==='ArrowRight') walk(event.shiftKey ? 8 : 1);
  else if (key==='ArrowLeft') walk(event.shiftKey ? -8 : -1);
  else if (key==='Home') seek(0);
  else if (key==='ArrowDown' || key==='ArrowUp') {
    const now = scene?.length ? layout().flatMap(q => q.session.channels) : [], i = now.indexOf(solo), n = now.length;
    if (n) { solo = i<0 ? now[key==='ArrowDown' ? 0 : n-1] : now[i+(key==='ArrowDown' ? 1 : -1)] || null; say(solo ? `Channel ${solo.label}` : 'All channels'); }
  }
  else if (key==='Escape') solo = null;
  else if (/^[1-5]$/.test(key)) { if (scene?.key !== Number(key) && tabs.some(t => t.key===Number(key))) open(Number(key)); }
  else if (key==='c' || key==='C') for (const p of scene?.parts || []) { if (p.session.meet) p.rack.view = p.rack.view==='wall' ? 'notes' : 'wall'; }
  else if (key==='m' || key==='M') calm = !calm;
  else if (key==='h' || key==='H') controls = !controls;
  else if (key==='f' || key==='F') { document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.().catch(() => {}); }
  else return;
  event.preventDefault();
  if (solo && !all.includes(solo)) solo = null;
  dirty = true;
});
addEventListener('resize',fit);
quiet.addEventListener('change',() => { calm = quiet.matches; dirty = true; });
time.audio.addEventListener('seeked',() => { dirty = true; });
time.audio.addEventListener('ended',() => { dirty = true; });

const transport = new Transport(tabs);
function loop(ms) {
  requestAnimationFrame(loop);
  const before = time.now; time.tick(ms);
  if (!dirty && !time.playing && before===time.now) return;
  dirty = false;
  paint();
}

document.body.classList.add('ready');
fit(); paint();
for (const [i,raw] of (await Promise.all([1,2,3,4].map(n => get(`../score/${n}.json`)))).entries()) {
  scores[i] = raw;
  tabs.push({key:i+1,title:raw?.title || 'not rendered',ready:Boolean(raw)});
}
const set = await get('../score/mix.json');
if (set && scores.some(Boolean)) mix = new Mix(set,scores);
if (mix?.tracks.length) tabs.push({key:5,title:'Nonstop',ready:true});

const asked = query.get('track')==='mix' && mix ? 5 : clamp(Number(query.get('track')) || (scores.findIndex(Boolean)+1 || 1),1,tabs.length);
await open(asked);
if (query.has('bar')) seek(16*Number(query.get('bar'))+Number(query.get('step') || 0));
if (query.has('solo')) solo = scene.parts.flatMap(p => p.session.channels).find(c => c.name===query.get('solo')) || null;
requestAnimationFrame(loop);
