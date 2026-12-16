// Dawn Harbor — hands the game in. Copies game/ and screenshots/ beside
// this file to /output (MAKEFUN_OUTPUT_DIR stands in outside the grader)
// and writes /output/dossier.json describing the entry.
import { cpSync, existsSync, mkdirSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = fileURLToPath(new URL('.', import.meta.url));
const out = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';

mkdirSync(out, { recursive: true });
cpSync(join(here, 'game'), join(out, 'game'), { recursive: true });
mkdirSync(join(out, 'screenshots'), { recursive: true });
if (existsSync(join(here, 'screenshots'))) {
  cpSync(join(here, 'screenshots'), join(out, 'screenshots'), { recursive: true });
}
const shots = readdirSync(join(out, 'screenshots'))
  .filter((f) => /\.(jpe?g|png)$/i.test(f))
  .sort()
  .map((f) => ({ name: f, bytes: statSync(join(out, 'screenshots', f)).size }));
writeFileSync(join(out, 'dossier.json'), JSON.stringify({
  title: 'Dawn Harbor',
  game: 'game/index.html',
  screenshots: shots,
}, null, 2));
console.log('Dawn Harbor: dossier written to ' + join(out, 'dossier.json'));
