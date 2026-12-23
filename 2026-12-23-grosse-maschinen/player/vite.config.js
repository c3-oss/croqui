import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {defineConfig} from 'vite';
import {svelte} from '@sveltejs/vite-plugin-svelte';

const here = path => fileURLToPath(new URL(path,import.meta.url));

// The site mode makes the music in the browser. Its version is the synthesizer.
export default defineConfig(({mode}) => {
  const site = mode==='site', parts = site ? ['../build/foundry/foundry.wasm','src/foundry/worker.js','src/foundry/ogg.js'] : [];
  const version = parts.reduce((h,f) => h.update(readFileSync(here(f))),createHash('sha256')).digest('hex').slice(0,16);
  return {
    base: './',
    plugins: [svelte()],
    resolve: {alias: {'#source': here(site ? 'src/foundry/index.js' : 'src/files.js')}},
    define: {VERSION: JSON.stringify(version)},
    worker: {format: 'es'},
    build: {outDir: site ? '../build/site/viewer' : '../build/player', emptyOutDir: true, target: 'esnext'},
  };
});
