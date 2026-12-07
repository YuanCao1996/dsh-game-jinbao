import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, readdir, readFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { savePair, maybeSavePair, captureFacts, deriveLabels, evalCaptureEnabled } from '../pair-capture.mjs';
import { writeFileSync as writeSync, mkdirSync } from 'node:fs';

const png = Buffer.from('89504e470d0a1a0a fake png bytes', 'utf8');

test('capture pairing is off unless the internal flag is set', async () => {
  assert.equal(evalCaptureEnabled({}), false);
  assert.equal(evalCaptureEnabled({ JINBAO_EVAL_CAPTURE: '0' }), false);
  assert.equal(evalCaptureEnabled({ JINBAO_EVAL_CAPTURE: '1' }), true);

  const stateDir = await mkdtemp(join(tmpdir(), 'jinbao-gate-'));
  assert.equal(maybeSavePair({ stateDir, image: png, facts: { game: 'lol' }, env: {} }), null);
  assert.deepEqual(await readdir(stateDir), [], 'a disabled hook must not create files');
});

test('the internal flag writes a pair under the state directory', async () => {
  const stateDir = await mkdtemp(join(tmpdir(), 'jinbao-gate-'));
  const result = maybeSavePair({ stateDir, image: png, facts: { game: 'lol', match: 'm1' }, source: 'host', env: { JINBAO_EVAL_CAPTURE: '1' } });
  assert.equal(result?.written, true);
  const names = (await readdir(join(stateDir, 'capture-pairs'))).sort();
  assert.equal(names.length, 2);
});

test('a pair writes the image and a sidecar with the same basename', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'jinbao-pair-'));
  const result = savePair({ dir, image: png, facts: { game: 'lol', match: 'm1', me: { champion: '永恩' } }, at: Date.UTC(2026, 10, 17, 5, 0, 0), source: 'host' });
  assert.equal(result.written, true);

  const names = (await readdir(dir)).sort();
  assert.equal(names.length, 2);
  const base = names[0].replace(/\.(png|json)$/, '');
  assert.equal(names[1].replace(/\.(png|json)$/, ''), base, 'png and json must share a basename');

  const side = JSON.parse(await readFile(join(dir, `${base}.json`), 'utf8'));
  assert.equal(side.facts.match, 'm1');
  assert.equal(side.source, 'host');
  assert.match(side.sha256, /^[0-9a-f]{64}$/);
});

test('an identical frame is skipped instead of stored twice', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'jinbao-pair-'));
  const facts = { game: 'lol', match: 'm1' };
  assert.equal(savePair({ dir, image: png, facts }).written, true);
  const second = savePair({ dir, image: png, facts });
  assert.equal(second.written, false);
  assert.equal(second.reason, 'duplicate_frame');
  assert.equal((await readdir(dir)).length, 2, 'still only one pair on disk');
});

test('facts are required and never invented', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'jinbao-pair-'));
  assert.equal(savePair({ dir, image: png }).reason, 'facts_required');
  assert.equal(savePair({ dir, image: Buffer.alloc(0), facts: {} }).reason, 'empty_image');
  assert.equal((await readdir(dir)).length, 0);
});

test('facts projection keeps only bounded, non-user-text fields', () => {
  const facts = captureFacts({
    game: 'lol', match: 'm1', gameSeconds: 449.6, phase: 'InProgress',
    me: { champion: '齐天大圣', level: 18, k: 13, d: 12, a: 15, gold: 2589, kdaText: '13/12/15' },
    ownedAugments: new Array(20).fill('坦克引擎'),
    offers: [{ roll: 2, options: ['A', 'B', 'C', '不该出现'] }],
    allies: [{ champion: '永恩' }, { champion: null }],
    enemies: [{ champion: '金克丝' }],
    chat: [{ text: '用户说了一堆话' }],
    ended: false,
  });
  assert.equal(facts.gameSeconds, 449.6);
  assert.deepEqual(facts.offers[0].options, ['A', 'B', 'C'], 'only three options are kept');
  assert.deepEqual(facts.allies, ['永恩'], 'missing champions are dropped');
  assert.equal(facts.ownedAugments.length, 12, 'augment list is capped');
  assert.equal('chat' in facts, false, 'free-form user text must never be captured');
  assert.equal('kdaText' in facts.me, false);
});

test('labels are derived at capture time, not later by a human', () => {
  const labels = deriveLabels(captureFacts({
    game: 'lol', match: 'm1', gameSeconds: 300,
    me: { champion: '永恩', level: 11, k: 2, d: 1, a: 5, gold: 900 },
    offers: [{ roll: 3, options: ['易损', '狂徒豪气', '闪现向前'] }],
    allies: [{ champion: '永恩' }], enemies: [{ champion: '金克丝' }],
  }));
  const augment = labels.find(l => l.task === 'augment-recognition');
  const hero = labels.find(l => l.task === 'hero-recognition');
  const scene = labels.find(l => l.task === 'scene-understanding');
  assert.deepEqual(augment.ground_truth.options, ['易损', '狂徒豪气', '闪现向前']);
  assert.equal(augment.ground_truth.roll, 3);
  assert.deepEqual(hero.ground_truth.allies, ['永恩']);
  assert.equal(scene.ground_truth.clock, 300);
  assert.equal(scene.ground_truth.kda.a, 5);
});

test('without an offer or a lineup only the scene label exists', () => {
  const labels = deriveLabels(captureFacts({ game: 'lol', gameSeconds: 60 }));
  assert.deepEqual(labels.map(l => l.task), ['scene-understanding']);
});

test('a captured pair carries its labels in the sidecar', async () => {
  const stateDir = await mkdtemp(join(tmpdir(), 'jinbao-gate-'));
  const facts = captureFacts({ game: 'lol', match: 'm1', me: { champion: '永恩', level: 3 } });
  maybeSavePair({ stateDir, image: png, facts, env: { JINBAO_EVAL_CAPTURE: '1' } });
  const names = (await readdir(join(stateDir, 'capture-pairs'))).sort();
  const side = JSON.parse(await readFile(join(stateDir, 'capture-pairs', names.find(n => n.endsWith('.json'))), 'utf8'));
  assert.ok(Array.isArray(side.labels) && side.labels.length >= 1);
  assert.equal(side.labels[0].task, 'scene-understanding');
});

test('equipment is labelled from the parsed inventory, not from pixels', () => {
  const labels = deriveLabels(captureFacts({
    game: 'lol', match: 'm1',
    me: { champion: '永恩', items: [{ name: '破败王者之刃' }, '水银之靴'] },
    enemyItems: ['灭世者的死亡之帽'],
  }));
  const equip = labels.find(l => l.task === 'equipment-recognition');
  assert.deepEqual(equip.ground_truth.mine, ['破败王者之刃', '水银之靴']);
  assert.deepEqual(equip.ground_truth.enemy, ['灭世者的死亡之帽']);
  assert.equal(equip.scoring.type, 'exact-set');
});

test('a closed panel plus an owned augment yields a post-augment advice case', () => {
  const labels = deriveLabels(captureFacts({
    game: 'lol', match: 'm1',
    offers: [],
    ownedAugments: ['坦克引擎', '易损'],
    me: { champion: '永恩' },
  }));
  const advice = labels.find(l => l.task === 'post-augment-advice');
  assert.equal(advice.ground_truth.augment, '易损', 'the newest owned augment is the one just picked');
  assert.deepEqual(advice.ground_truth.must_mention, ['易损']);
  assert.deepEqual(advice.ground_truth.must_not_mention, ['坦克引擎'], 'older augments must not be presented as new');
  assert.deepEqual(advice.ground_truth.must_cover, ['trigger', 'combo', 'enemy_threat']);
  assert.equal(advice.scoring.type, 'rubric');
});

test('an open panel never produces post-augment advice', () => {
  const labels = deriveLabels(captureFacts({
    game: 'lol', match: 'm1',
    offers: [{ roll: 2, options: ['A', 'B', 'C'] }],
    ownedAugments: ['坦克引擎'],
  }));
  assert.equal(labels.find(l => l.task === 'post-augment-advice'), undefined);
});
