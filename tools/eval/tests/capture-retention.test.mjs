import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, readdir, writeFile, utimes } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { prunePairs, savePair, CAPTURE_RETENTION } from '../pair-capture.mjs';
import { createCloudCapture } from '../../cloud-desktop/capture.mjs';

const png = Buffer.from('89504e470d0a1a0a image', 'utf8');

async function seed(dir, count, { ageDays = 0, bytes = 1024, start = 0 } = {}) {
  for (let i = 0; i < count; i++) {
    const base = `p${String(start + i).padStart(3, '0')}`;
    const body = Buffer.alloc(bytes, i + 1);
    await writeFile(join(dir, `${base}.png`), body);
    await writeFile(join(dir, `${base}.json`), '{"sha256":"x"}');
    if (ageDays) {
      const at = (Date.now() - ageDays * 86_400_000) / 1000;
      await utimes(join(dir, `${base}.png`), at, at);
      await utimes(join(dir, `${base}.json`), at, at);
    }
  }
}

test('pairs older than the retention window are removed', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'jinbao-prune-'));
  await seed(dir, 3, { ageDays: 30 });
  await seed(dir, 2, { ageDays: 0, start: 10 });
  const result = prunePairs(dir);
  assert.equal(result.removed, 3);
  const names = (await readdir(dir)).sort();
  assert.equal(names.length, 4, 'the two fresh pairs keep png+json');
  assert.ok(!names.includes('p000.png'));
});

test('the oldest pairs are dropped until the size budget fits', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'jinbao-prune-'));
  await seed(dir, 5, { bytes: 1000 });
  const result = prunePairs(dir, { maxBytes: 2500, maxAgeMs: Number.MAX_SAFE_INTEGER });
  assert.equal(result.removed, 3);
  assert.ok(result.bytes <= 2500);
  const names = (await readdir(dir)).filter(n => n.endsWith('.png'));
  assert.deepEqual(names.sort(), ['p003.png', 'p004.png']);
});

test('nothing is deleted while both budgets have room', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'jinbao-prune-'));
  await seed(dir, 2);
  const result = prunePairs(dir);
  assert.equal(result.removed, 0);
  assert.equal((await readdir(dir)).length, 4);
});

test('the retention defaults are seven days and two gigabytes', () => {
  assert.equal(CAPTURE_RETENTION.maxAgeMs, 7 * 86_400_000);
  assert.equal(CAPTURE_RETENTION.maxBytes, 2 * 1024 ** 3);
});

test('the standalone capture path writes a pair when the internal flag is on', async () => {
  const stateDir = await mkdtemp(join(tmpdir(), 'jinbao-cloud-'));
  const now = 1_700_000_000_000;
  const state = { game: 'lol', match: 'm1', updatedAt: now - 1000, me: { champion: '永恩', level: 3 }, gameSeconds: 120, offers: [{ roll: 1, options: ['A', 'B', 'C'] }] };
  const capture = createCloudCapture({
    readState: () => state,
    stateDir,
    now: () => now,
    capture: async () => ({ available: true, game: 'lol', mediaType: 'image/jpeg', data: png.toString('base64'), capturedAt: now - 500 }),
  });

  const before = process.env.JINBAO_EVAL_CAPTURE;
  try {
    delete process.env.JINBAO_EVAL_CAPTURE;
    assert.ok(await capture({ game: 'lol', match: 'm1' }), 'capture still returns a frame with the flag off');
    await assert.rejects(readdir(join(stateDir, 'capture-pairs')), 'no directory is created while disabled');

    process.env.JINBAO_EVAL_CAPTURE = '1';
    assert.ok(await capture({ game: 'lol', match: 'm1' }));
    const names = (await readdir(join(stateDir, 'capture-pairs'))).sort();
    assert.equal(names.length, 2, 'one png and one sidecar');
  } finally {
    if (before === undefined) delete process.env.JINBAO_EVAL_CAPTURE;
    else process.env.JINBAO_EVAL_CAPTURE = before;
  }
});
