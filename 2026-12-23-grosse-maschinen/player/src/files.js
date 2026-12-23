// The sound and its measured looks as files beside the page.
export const get = async (url, type = 'json') => { try { const r = await fetch(url); return r.ok ? await r[type]() : null; } catch { return null; } };
export const files = {
  has:() => true, share:() => 1, note:'',
  look:key => get(`../score/${key===5 ? 'mix' : key}.bin`,'arrayBuffer'),
  async sound(key, name) {
    for (const type of ['mp3','wav']) {
      const url = `../audio/${encodeURIComponent(`${name}.${type}`)}`;
      try { if ((await fetch(url,{method:'HEAD'})).ok) return url; } catch { /* the next one */ }
    }
    return null;
  },
};
export const source = async () => ({from:files});
