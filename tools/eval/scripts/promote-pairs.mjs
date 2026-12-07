// Turn captured pairs into eval cases.
//
// A pair written during a match already carries its labels (see deriveLabels in
// eval-capture.js), so this script needs no model and no human: it only reshapes files.
// Human review happens afterwards on the review console, as sampling.

import { readdirSync, readFileSync, writeFileSync, existsSync, mkdirSync, statSync } from 'node:fs';
import { join, dirname } from 'node:path';

const dir = process.argv[2] ?? 'D:/work/DSH/work/eval-pairs';
const out = process.argv[3] ?? 'cases/auto-captured.jsonl';

if (!existsSync(dir)) {
  console.log(JSON.stringify({ error: 'pairs directory not found', dir }, null, 1));
  process.exit(0);
}

const existing = new Set();
if (existsSync(out)) {
  for (const line of readFileSync(out, 'utf8').split('\n')) {
    if (!line.trim()) continue;
    try { existing.add(JSON.parse(line).id); } catch { /* torn tail */ }
  }
}

const cases = [];
let skipped = 0;
let unlabeled = 0;
for (const name of readdirSync(dir)) {
  if (!name.endsWith('.json')) continue;
  let side;
  try { side = JSON.parse(readFileSync(join(dir, name), 'utf8')); } catch { continue; }
  const base = name.replace(/\.json$/, '');
  const png = join(dir, `${base}.png`);
  if (!existsSync(png)) { skipped++; continue; }
  const bytes = statSize(png);
  const labels = Array.isArray(side.labels) ? side.labels : [];
  if (!labels.length) { unlabeled++; continue; }

  for (const label of labels) {
    const id = `${base}--${label.task}`;
    if (existing.has(id)) { skipped++; continue; }
    cases.push({
      id,
      task: label.task,
      status: 'labeled',
      prompt: label.prompt,
      image: { path: png, sha256: side.sha256, bytes },
      ground_truth: label.ground_truth,
      scoring: label.scoring,
      meta: {
        source: 'capture-pairs',
        labeled_by: 'live-log',
        captured_at: side.at,
        line: side.source ?? 'unknown',
      },
    });
  }
}

mkdirSync(dirname(out), { recursive: true });
const prefix = existsSync(out) ? readFileSync(out, 'utf8') : '';
writeFileSync(out, prefix + cases.map(c => JSON.stringify(c)).join('\n') + (cases.length ? '\n' : ''), 'utf8');
console.log(JSON.stringify({ cases: cases.length, skipped, unlabeled, out }, null, 1));

function statSize(path) {
  try { return statSync(path).size; } catch { return null; }
}
