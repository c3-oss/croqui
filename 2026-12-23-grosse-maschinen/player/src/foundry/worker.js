// One job of the foundry: a track, a part of the nonstop set, or the join of
// those parts. It reports every step and hands over what it made.
import make from '../../../build/foundry/foundry.js';
import {ogg} from './ogg.js';

const RATE = 48000, OPUS = {codec:'opus',sampleRate:RATE,numberOfChannels:2,bitrate:192000};
const say = (kind, more = {}, give = []) => postMessage({kind,...more},give);
let m = null, middle = 0, queue = Promise.resolve();

// A glance at the sum so far, somewhere in the track.
function glance(count = 480) {
  const at = (m._sum()>>2)+middle, x = new Float32Array(count);
  for (let i=0; i<count; ++i) x[i] = m.HEAPF32[at+4*i];
  return x;
}
function tell(name) {
  if (name[0]==='+') return say('stage',{name:name.slice(1)});
  const at = m._levels();
  say('channel',{name,row:m.HEAPU8.slice(at,at+m._levelsSize()),wave:middle ? glance() : null});
}

async function opus(frames, title) {
  if (!globalThis.AudioEncoder || !(await AudioEncoder.isConfigSupported(OPUS)).supported) return null;
  const packets = [];
  let skip = 312, broken = null;
  const encoder = new AudioEncoder({error:e => { broken = e; },output:(chunk,about) => {
    const head = about?.decoderConfig?.description;
    if (head) skip = (ArrayBuffer.isView(head) ? new DataView(head.buffer,head.byteOffset) : new DataView(head)).getUint16(10,true);
    const packet = new Uint8Array(chunk.byteLength);
    chunk.copyTo(packet); packets.push(packet);
  }});
  encoder.configure(OPUS);
  const left = m._left()>>2, right = m._right()>>2, end = frames+960; // a little silence lets the encoder finish
  for (let at=0; at<end; at+=RATE) {
    const n = Math.min(RATE,end-at), own = Math.max(0,Math.min(n,frames-at)), data = new Float32Array(2*n);
    data.set(m.HEAPF32.subarray(left+at,left+at+own),0); data.set(m.HEAPF32.subarray(right+at,right+at+own),n);
    const piece = new AudioData({format:'f32-planar',sampleRate:RATE,numberOfFrames:n,numberOfChannels:2,timestamp:Math.round(at/RATE*1e6),data});
    encoder.encode(piece); piece.close();
    while (encoder.encodeQueueSize>8 && !broken) await new Promise(yes => setTimeout(yes,2));
    if (broken) throw broken;
    if (at%(4*RATE)===0) say('encoded',{share:Math.min(1,at/frames)});
  }
  await encoder.flush();
  encoder.close();
  return ogg(packets,{frames,skip,title});
}

// Sixteen bits without compression, for a browser without an Opus encoder.
function wav(frames) {
  const head = new DataView(new ArrayBuffer(44)), word = (at,s) => [...s].forEach((c,i) => head.setUint8(at+i,c.charCodeAt(0)));
  word(0,'RIFF'); head.setUint32(4,36+4*frames,true); word(8,'WAVEfmt '); head.setUint32(16,16,true); head.setUint16(20,1,true); head.setUint16(22,2,true);
  head.setUint32(24,RATE,true); head.setUint32(28,4*RATE,true); head.setUint16(32,4,true); head.setUint16(34,16,true); word(36,'data'); head.setUint32(40,4*frames,true);
  const sides = [m._left()>>2,m._right()>>2], out = [head.buffer];
  for (let at=0; at<frames; at+=RATE) {
    const n = Math.min(RATE,frames-at), x = new Int16Array(2*n);
    for (let i=0; i<2*n; ++i) x[i] = Math.round(32766*m.HEAPF32[sides[i&1]+at+(i>>1)]+Math.random()-Math.random());
    out.push(x.buffer);
  }
  return new Blob(out,{type:'audio/wav'});
}

async function pack({title, playsOpus}, frames) {
  const at = m._spectrum(), look = m.HEAPU8.slice(at,at+m._spectrumSize()).buffer;
  say('stage',{name:'encoder'});
  const sound = playsOpus && await opus(frames,title) || wav(frames);
  say('made',{sound,look,seconds:frames/RATE},[look]);
}

const jobs = {
  async track(order) { middle = Math.round(order.middle*RATE); await pack(order,m._track(order.number)); },
  part({number}) {
    const n = m._part(number), take = at => m.HEAPF32.slice(at>>2,(at>>2)+n), L = take(m._left()), R = take(m._right());
    say('part',{number,L,R},[L.buffer,R.buffer]);
  },
  begin() { m._begin(); },
  lay({number, L, R}) { [L,R].forEach((x,side) => { const loan = m._lend(x.length); m.HEAPF32.set(x,loan>>2); m._lay(loan,x.length,number,side); }); },
  async join(order) { const n = m._begun(); m._join(); await pack(order,n); },
};
onmessage = ({data}) => {
  queue = queue.then(async () => {
    m ??= await make({tell,print:() => {},printErr:line => say('note',{line})});
    await jobs[data.job](data);
  }).catch(e => { say('failed',{line:String(e?.message || e)}); });
};
