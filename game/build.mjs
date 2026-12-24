// Empaqueta el juego dentro de la app: Three.js incluido, sin CDN.
import { build, context } from 'esbuild';
import { cp } from 'node:fs/promises';

const out = '../mobile/assets/game';
const options = {
  entryPoints: ['src/main.js'],
  bundle: true,
  minify: true,
  format: 'iife',
  target: 'chrome100',
  legalComments: 'eof', // conserva las licencias
  outfile: `${out}/game.js`,
};

await cp('public', out, { recursive: true });
if (process.argv.includes('--serve')) {
  const ctx = await context(options);
  const { port } = await ctx.serve({ servedir: out, host: '127.0.0.1', port: 8123 });
  console.log(`http://127.0.0.1:${port}/index.html?track=aldea-nevada`);
} else {
  await build(options);
}
