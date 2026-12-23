// The parts' names, their three-letter codes, and their marks in the sector and
// in the note lanes.
export const TITLE = 'GROẞE MASCHINEN';
export const FACES = ['blue','green','pink','red']; // one accent per track

const parts = {
  kick:['KICK','KCK','diamond','square'], shadow:['RUMBLE','RMB','dot','dot'], bass:['BASS','BAS','chevron','chevron'],
  sub:['SUB BASS','SUB','chevron','square'], wire:['WIRE','WIR','cross','cap'], hot:['EMBERS','EMB','cross','dot'],
  basket:['CAXIXI','CAX','tick','tick'], shaker:['SHAKER','SHK','tick','tick'], hats:['HI-HAT','HAT','tick','tick'],
  ride:['RIDE','RID','tick','tick'], skin:['CONGA','CON','plus','plus'], pipe:['PIPE','PIP','plus','rise'],
  clap:['CLAP','CLP','plus','cross'], drone:['DRONE','DRN','dot','dot'], tamborim:['TAMBORIM','TAM','plus','tick'],
  surdo:['SURDO','SUR','diamond','plus'], snare:['SNARE','SNR','plus','cross'], cuica:['CUICA','CUI','cross','cap'],
  comp:['STRINGS','STR','cross','cap'], cup:['BELL','BEL','dot','diamond'], bell:['BELL','BEL','dot','diamond'],
  hum:['HUM','HUM','dot','dot'], organ:['ORGAN','ORG','dot','dot'], three:['THREE','THR','cross','cap'],
  five:['FIVE','FIV','cross','cap'], seven:['SEVEN','SEV','cross','cap'], glass:['GLASS','GLS','diamond','diamond'],
  stick:['CLAVES','CLV','plus','plus'], iron:['IRON','IRN','dot','rise'], breath:['BREATH','BRT','dot','dot'],
  chant:['CHANT','CHA','cross','cap'], reply:['REPLY','REP','cross','rise'],
};
export function badge(name) {
  const [label,code,blip,mark] = parts[name] || [name.toUpperCase(),name.slice(0,3).toUpperCase(),'dot','dot'];
  return {label,code,blip,mark};
}
