// One moment read at several paces. Meters follow every frame, while figures
// and lists move in sixteenths, beats or bars. When a new track takes the lead
// each panel follows after its own lag, a share of the passage.
import {clamp} from '../../apartments/score.js';
import {HANDOVER} from './flight.js';

const PASSAGE = 32; // sixteenths that a handover inside the set takes

// now() gives {f, past, k}: the reading, the one of a leaving track, and how
// far the change between them has come.
export function paced(now, pace = 0, lag = 0, solo = () => null) {
  const every = () => typeof pace==='function' ? pace() : pace;
  const source = $derived.by(() => { const {f,past,k} = now(); return past && k<lag ? past : f; });
  const flight = $derived(source?.flight), look = $derived(source?.look), accent = $derived(source?.accent);
  const part = $derived(flight && (lag && flight.parts.length>1 ? flight.lead(source.p-lag*PASSAGE) : source.part));
  const main = $derived(source===now().f);
  const p = $derived(source && every() ? Math.floor(source.p/every())*every()+1e-6 : source?.p);
  const held = $derived.by(() => {
    if (!flight) return null;
    if (!every() && part===source.part) return source;
    return {...flight.at(p,main ? solo() : null,part),look,accent};
  });
  // How much of the panel has been drawn again, from 0 to 1.
  const fresh = $derived.by(() => {
    if (!flight) return 1;
    const {past,k} = now();
    const age = past ? (k<lag ? 1 : (k-lag)/.12) : part.start || flight.parts.length>1 ? (source.p-part.start-HANDOVER-lag*PASSAGE)/3 : 1;
    return !part.index && !past || age<0 ? 1 : Math.round(8*clamp(age))/8;
  });
  return {get f() { return held; },get fresh() { return fresh; }};
}
