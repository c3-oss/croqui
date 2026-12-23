// Films the set: node film.mjs [--from S] [--to S] [--out FILE] [--jobs N] [--cover]
// Chrome draws every frame at 960x540 and FFmpeg enlarges it four times.
// Finished pieces stay in build/film, so an interrupted run goes on from there.
import {spawn, execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync} from 'node:fs';
import {availableParallelism} from 'node:os';
import {join, resolve} from 'node:path';
import {parseArgs} from 'node:util';
import {chromium} from 'playwright-core';

const RATE = 60, PIECE = 20*RATE, ROOT = resolve(import.meta.dirname,'..');
const {values} = parseArgs({options:{from:{type:'string',default:'0'},to:{type:'string'},out:{type:'string'},jobs:{type:'string'},cover:{type:'boolean'}}});
const sound = join(ROOT,'build/mix.wav'), page = join(ROOT,'build/player');
const COLOR = ['-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv'];

function digest() {
  const h = createHash('sha256');
  for (const f of readdirSync(page,{recursive:true}).sort()) if (/\.\w+$/.test(f)) h.update(f).update(readFileSync(join(page,f)));
  for (const n of ['1','2','3','4','mix']) for (const kind of ['json','bin']) h.update(readFileSync(join(ROOT,`score/${n}.${kind}`)));
  return h.digest('hex').slice(0,12);
}
async function open(query) {
  const browser = await chromium.launch({channel:'chrome'}), view = await browser.newPage({viewport:{width:960,height:540}});
  view.on('pageerror',e => { console.error(e); process.exit(1); });
  await view.goto(`${address}?${query}`,{waitUntil:'networkidle'});
  const wire = await view.context().newCDPSession(view);
  const shoot = async () => Buffer.from((await wire.send('Page.captureScreenshot',{format:'png',optimizeForSpeed:true})).data,'base64');
  return {browser,view,wire,shoot};
}
const done = child => new Promise((yes,no) => child.on('close',code => code ? no(new Error(`ffmpeg: ${code}`)) : yes()));

const server = spawn('python3',[join(ROOT,'serve.py'),'--no-open','--port','8160'],{stdio:['ignore','pipe','inherit']});
process.on('exit',() => server.kill());
const address = await new Promise(yes => server.stdout.on('data',text => { const url = String(text).match(/http\S+/); if (url) yes(url[0]); }));

if (values.cover) {
  const {browser,shoot} = await open('cover'), file = resolve(values.out ?? join(ROOT,'audio/Große Maschinen (Nonstop).png'));
  const child = spawn('ffmpeg',['-v','error','-y','-i','-','-vf','scale=1920:1080:flags=neighbor','-frames:v','1',file],{stdio:['pipe','inherit','inherit']});
  child.stdin.end(await shoot());
  await done(child); await browser.close();
  console.log(file);
  process.exit(0);
}

const length = JSON.parse(readFileSync(join(ROOT,'score/mix.json'),'utf8')).seconds;
const from = Number(values.from), to = Math.min(length,Number(values.to ?? length)), first = Math.round(from*RATE), total = Math.round(to*RATE)-first;
const folder = join(ROOT,'build/film',digest()), pieces = [];
mkdirSync(folder,{recursive:true});
for (let a=0; a<total; a+=PIECE) { const n = Math.min(PIECE,total-a); pieces.push({start:first+a,n,file:join(folder,`${String(first+a).padStart(6,'0')}-${n}.mp4`)}); }
const queue = pieces.filter(p => !existsSync(p.file)), began = performance.now();
let shot = 0;
const due = queue.reduce((sum,p) => sum+p.n,0);

async function crew() {
  if (!queue.length) return;
  const {browser,view,wire,shoot} = await open('film');
  // Every shot is drawn once before the camera rolls, so its images are there.
  for (const name of ['window','sector','steps','spectrum']) { await view.evaluate(n => window.show(100,n),name); await shoot(); await view.waitForLoadState('networkidle'); }
  for (let piece; (piece = queue.shift()); ) {
    const part = piece.file.replace('.mp4','.part.mp4');
    const child = spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',String(RATE),'-c:v','png','-i','-',
      '-vf','scale=3840:2160:flags=neighbor:out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','17','-threads','3','-g',String(RATE),...COLOR,'-video_track_timescale','15360',part],{stdio:['pipe','inherit','inherit']});
    const end = done(child);
    for (let i=0; i<piece.n; ++i) {
      await wire.send('Runtime.evaluate',{expression:`window.show(${(piece.start+i)/RATE})`});
      const image = await shoot();
      if (!child.stdin.write(image)) await new Promise(r => child.stdin.once('drain',r));
      if (++shot%600===0) { const s = (performance.now()-began)/1000; console.log(`${shot}/${due} frames, ${(shot/s).toFixed(0)}/s, ${((due-shot)*s/shot/60).toFixed(1)} min left`); }
    }
    child.stdin.end();
    await end; renameSync(part,piece.file);
  }
  await browser.close();
}
await Promise.all(Array.from({length:Math.min(queue.length,Number(values.jobs) || Math.max(1,availableParallelism()>>1))},crew));

const list = join(folder,'list.txt'), out = resolve(values.out ?? join(ROOT,'audio/Große Maschinen (Nonstop).mp4'));
writeFileSync(list,pieces.map(p => `file '${p.file}'`).join('\n'));
execFileSync('ffmpeg',['-v','error','-y','-f','concat','-safe','0','-i',list,'-ss',String(first/RATE),'-t',String(total/RATE),'-i',sound,
  '-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','384k','-movflags','+faststart','-metadata','title=Große Maschinen (Nonstop)',out],{stdio:'inherit'});
rmSync(list);
console.log(out);
process.exit(0);
