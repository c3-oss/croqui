import '@totemui/svelte/theme.css';
import './style.css';
import {mount} from 'svelte';
import {source} from '#source';
import {files, get} from './files.js';
import Console from './Console.svelte';
import Film from './Film.svelte';
import Cover from './Cover.svelte';

const [scores,mix] = await Promise.all([Promise.all([1,2,3,4].map(n => get(`../score/${n}.json`))),get('../score/mix.json')]);
const query = new URLSearchParams(location.search), stage = document.getElementById('stage'), note = document.getElementById('note');
await document.fonts.load('11px "Departure Mono"');

const whole = scores.every(Boolean) ? mix : null, page = whole && query.has('film') ? Film : whole && query.has('cover') ? Cover : Console;
const size = page===Console ? [1440,810] : [960,540];

// As large as the window allows, in whole device pixels when that costs little.
function fit() {
  const d = devicePixelRatio || 1, k = Math.min(innerWidth*d/size[0],innerHeight*d/size[1]), even = Math.floor(k)>.94*k;
  stage.style.zoom = (even ? Math.floor(k) : k)/d;
  stage.classList.toggle('between',!even);
}
addEventListener('resize',fit);
fit();

if (scores.some(Boolean)) {
  note.remove();
  stage.style.width = `${size[0]}px`; stage.style.height = `${size[1]}px`;
  const {from, go, leave} = page===Console && whole ? await source(stage,{scores,mix:whole,query}) : {from:files};
  mount(page,{target:stage,props:{scores,mix:whole,from,go,look:page===Film ? await files.look(5) : null,query}});
  leave?.();
}
