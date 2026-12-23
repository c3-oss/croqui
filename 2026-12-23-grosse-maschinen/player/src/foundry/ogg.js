// Wraps Opus packets of 20 ms in an Ogg file that any browser can seek.
const table = Uint32Array.from({length:256},(_,i) => { let r = i<<24; for (let k=0; k<8; ++k) r = r&0x80000000 ? r<<1^0x04c11db7 : r<<1; return r>>>0; });
const text = s => new TextEncoder().encode(s);

function page(packets, {flags = 0, at = 0, number = 0}) {
  const laces = packets.flatMap(p => [...Array(Math.floor(p.length/255)).fill(255),p.length%255]);
  const size = packets.reduce((n,p) => n+p.length,27+laces.length), out = new Uint8Array(size), view = new DataView(out.buffer);
  out.set(text('OggS')); out[5] = flags;
  view.setBigUint64(6,BigInt(at),true); view.setUint32(14,0x4d41,true); view.setUint32(18,number,true);
  out[26] = laces.length; out.set(laces,27);
  let k = 27+laces.length;
  for (const p of packets) { out.set(p,k); k += p.length; }
  let crc = 0;
  for (const b of out) crc = (crc<<8^table[(crc>>>24^b)&255])>>>0;
  view.setUint32(22,crc,true);
  return out;
}

// frames is the length of the sound at 48 kHz, and skip what the encoder put before it.
export function ogg(packets, {frames, skip, title}) {
  const head = new Uint8Array(19), view = new DataView(head.buffer), maker = text('croqui'), name = text(`TITLE=${title}`);
  head.set(text('OpusHead')); head[8] = 1; head[9] = 2; view.setUint16(10,skip,true); view.setUint32(12,48000,true);
  const tags = new Uint8Array(8+4+maker.length+4+4+name.length), notes = new DataView(tags.buffer);
  tags.set(text('OpusTags')); notes.setUint32(8,maker.length,true); tags.set(maker,12);
  notes.setUint32(12+maker.length,1,true); notes.setUint32(16+maker.length,name.length,true); tags.set(name,20+maker.length);
  const pages = [page([head],{flags:2}),page([tags],{number:1})], end = frames+skip;
  // Half a second a page. The last one says where the sound stops.
  let from = 0;
  while (from<packets.length) {
    let to = from, laces = 0;
    while (to<packets.length && to-from<25 && laces+Math.floor(packets[to].length/255)+1<=255) laces += Math.floor(packets[to++].length/255)+1;
    const last = to===packets.length;
    pages.push(page(packets.slice(from,to),{flags:last ? 4 : 0,at:last ? end : Math.min(end,to*960),number:pages.length}));
    from = to;
  }
  return new Blob(pages,{type:'audio/ogg; codecs=opus'});
}
