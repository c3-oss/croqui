// What this browser has made, kept for the next visit. A new synthesizer
// empties the store.
const BOX = 'grosse-maschinen', at = name => new URL(`../made/${name}`,location.href).href;

export async function open(version) {
  try {
    const box = await caches.open(BOX), old = await box.match(at('version'));
    if (old && await old.text()===version) return;
    await caches.delete(BOX);
    await (await caches.open(BOX)).put(at('version'),new Response(version));
  } catch { /* a private window may keep nothing */ }
}
export async function find(name) {
  try {
    const box = await caches.open(BOX), [sound,look] = await Promise.all([box.match(at(`${name}.sound`)),box.match(at(`${name}.look`))]);
    return sound && look ? {sound:await sound.blob(),look:await look.arrayBuffer()} : null;
  } catch { return null; }
}
export async function keep(name, {sound, look}) {
  try {
    const box = await caches.open(BOX);
    await box.put(at(`${name}.look`),new Response(look));
    await box.put(at(`${name}.sound`),new Response(sound,{headers:{'Content-Type':sound.type}}));
    return true;
  } catch { return false; }
}
