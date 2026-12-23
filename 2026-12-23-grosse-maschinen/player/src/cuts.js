// The film's cuts. Three stations take turns of sixteen bars. Each track opens
// at the window, and so does every return of the kick.
const TURN = 128, STATIONS = ['sector','steps','spectrum'];

export function direct(flight) {
  const cuts = [];
  let turn = 0;
  flight.parts.forEach((q,i) => {
    const from = i ? q.start+64 : 0, next = flight.parts[i+1], to = next ? next.start+64 : flight.steps;
    let last = 'window', held = 0;
    cuts.push({p:from,shot:last});
    for (let s=i ? TURN : 96; q.start+s<to-32; s+=i || s>96 ? TURN : 32) {
      const kick = flight.phase(q,'kick',s+1);
      let shot = last;
      if (s>TURN && kick.there && kick.since<8) shot = 'window';
      else if (last==='window' || held>1) shot = STATIONS[turn++%3];
      held = shot===last ? held+1 : 1;
      if (shot!==last) cuts.push({p:q.start+s,shot});
      last = shot;
    }
  });
  return cuts;
}
// Each cut to the window takes a new place in the air.
const views = [{},{x:-7,y:-1,turn:.1},{y:8,nose:.13},{x:7,turn:-.1},{y:-3},{x:-3,y:5,turn:.06,nose:.06}];
export function shotAt(cuts, p) {
  const k = Math.max(0,cuts.findLastIndex(c => c.p<=p+1e-6)), {shot} = cuts[k];
  return {shot,since:cuts[k].p,view:shot==='window' ? views[cuts.slice(0,k).filter(c => c.shot===shot).length%views.length] : {}};
}
