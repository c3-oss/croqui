// On the web the browser makes the music itself. The first visit waits here,
// and a later one goes straight to the console.
import {mount, unmount} from 'svelte';
import {files} from '../files.js';
import {Works} from './works.svelte.js';
import Foundry from './Foundry.svelte';

export async function source(stage, {scores, mix, query}) {
  // Phones and tablets close a page that needs this much memory.
  const handheld = matchMedia('(pointer: coarse)').matches;
  if (handheld || query.has('files') || !globalThis.WebAssembly) return {from:files};
  const works = new Works(scores,mix);
  if (await works.recall(VERSION)) return {from:works};
  let page;
  await new Promise(enter => { page = mount(Foundry,{target:stage,props:{works,scores,mix,enter}}); works.start(); });
  return {from:works,go:true,leave:() => unmount(page,{outro:true})};
}
