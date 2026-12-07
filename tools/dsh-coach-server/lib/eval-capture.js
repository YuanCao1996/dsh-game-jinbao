// Evaluation capture hook, shipped inside the coach plugin so it is available on the host line.
//
// Gate: only runs when JINBAO_EVAL_CAPTURE=1. That flag belongs to development and internal
// builds; a production install never writes frames, because screenshots contain player names.
//
// The pair format matches tools/eval (PNG + JSON sidecar, same basename) so the review console
// can pick it up directly.

import { mkdirSync, writeFileSync, readFileSync, existsSync, readdirSync, statSync, unlinkSync, utimesSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';

const FLAG = 'JINBAO_EVAL_CAPTURE';

/** Capture pairing is opt-in per process; never inferred from NODE_ENV. */
export function evalCaptureEnabled(env = process.env) {
  return String(env?.[FLAG] ?? '') === '1';
}

const stamp = at => {
  const d = new Date(at);
  const p = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}_${String(d.getMilliseconds()).padStart(3, '0')}`;
};

/** Facts we are willing to persist: bounded, no free-form user text. */
export function captureFacts(state = {}, { game, match } = {}) {
  const me = state.me ?? {};
  const pickNumber = value => (Number.isFinite(Number(value)) ? Number(value) : null);
  return {
    game: state.game ?? game ?? null,
    match: state.match ?? match ?? null,
    gameSeconds: pickNumber(state.gameSeconds),
    phase: typeof state.phase === 'string' ? state.phase : null,
    me: {
      champion: typeof me.champion === 'string' ? me.champion : null,
      level: pickNumber(me.level),
      k: pickNumber(me.k), d: pickNumber(me.d), a: pickNumber(me.a),
      gold: pickNumber(me.gold),
    },
    ownedAugments: Array.isArray(state.ownedAugments) ? state.ownedAugments.slice(0, 12) : [],
    // Live truth: the panel currently on screen knows its own three options.
    offers: Array.isArray(state.offers) ? state.offers.slice(0, 1).map(offer => ({
      roll: pickNumber(offer?.roll),
      options: Array.isArray(offer?.options) ? offer.options.filter(v => typeof v === 'string').slice(0, 3) : [],
    })) : [],
    // Equipment names are already parsed for the coach; reuse them instead of re-reading pixels.
    items: Array.isArray(state.me?.items) ? state.me.items.map(i => (typeof i === 'string' ? i : i?.name)).filter(v => typeof v === 'string').slice(0, 8) : [],
    enemyItems: Array.isArray(state.enemyItems) ? state.enemyItems.map(i => (typeof i === 'string' ? i : i?.name)).filter(v => typeof v === 'string').slice(0, 8) : [],
    // A closed panel plus an owned augment means a choice happened; the newest one is it.
    pickedAugment: !Array.isArray(state.offers) || state.offers.length === 0
      ? (Array.isArray(state.ownedAugments) && state.ownedAugments.length ? String(state.ownedAugments[state.ownedAugments.length - 1]) : null)
      : null,
    allies: Array.isArray(state.allies) ? state.allies.map(p => p?.champion).filter(v => typeof v === 'string').slice(0, 5) : [],
    enemies: Array.isArray(state.enemies) ? state.enemies.map(p => p?.champion).filter(v => typeof v === 'string').slice(0, 5) : [],
    ended: state.ended === true,
  };
}

/**
 * Turn live facts into ready-to-score labels.
 *
 * This is the point of recording during a match: the game log already knows the answer, so a
 * frame can carry its own ground truth. Human review becomes sampling, not labelling.
 */
export function deriveLabels(facts = {}) {
  const labels = [];
  const offer = facts.offers?.[0];
  if (offer?.options?.length === 3) {
    labels.push({
      task: 'augment-recognition',
      prompt: '读出海克斯三选一面板上的三个强化名称，按从左到右的顺序输出 JSON 数组。',
      ground_truth: { options: offer.options, roll: offer.roll ?? null },
      scoring: { type: 'exact-set', fields: ['options'], partial_credit: true },
    });
  }
  if (facts.allies?.length || facts.enemies?.length) {
    labels.push({
      task: 'hero-recognition',
      prompt: '列出画面中的双方英雄（自家 5 个、敌方 5 个），按上排与下排分开输出。',
      ground_truth: { allies: facts.allies ?? [], enemies: facts.enemies ?? [] },
      scoring: { type: 'exact-set', fields: ['allies', 'enemies'], partial_credit: true },
    });
  }
  if (facts.items?.length || facts.enemyItems?.length) {
    labels.push({
      task: 'equipment-recognition',
      prompt: '读出画面中我的装备与敌方关键装备，输出 JSON：{"mine":[...],"enemy":[...]}。看不清的用 null。',
      ground_truth: { mine: facts.items ?? [], enemy: facts.enemyItems ?? [] },
      scoring: { type: 'exact-set', fields: ['mine', 'enemy'], partial_credit: true },
    });
  }
  if (facts.pickedAugment) {
    labels.push({
      task: 'post-augment-advice',
      prompt: '针对刚选下的强化，说明：触发条件与连招顺序、什么时候用什么时候留、敌方最大威胁是谁、与当前装备/已选强化的协同。',
      ground_truth: {
        augment: facts.pickedAugment,
        // Deterministic assertions a human or judge can check without knowing the "best" answer.
        must_mention: [facts.pickedAugment],
        must_not_mention: (facts.ownedAugments ?? []).filter(name => name !== facts.pickedAugment),
        must_cover: ['trigger', 'combo', 'enemy_threat'],
        champion: facts.me?.champion ?? null,
      },
      scoring: { type: 'rubric', fields: ['executable', 'specific', 'grounded', 'human'], assertions: true },
    });
  }
  labels.push({
    task: 'scene-understanding',
    prompt: '读出画面 HUD 的：游戏时间、KDA、等级、金币。输出 JSON（clock/kda/level/gold），看不清给 null。',
    ground_truth: {
      clock: Number.isFinite(Number(facts.gameSeconds)) ? Number(facts.gameSeconds) : null,
      kda: { k: facts.me?.k ?? null, d: facts.me?.d ?? null, a: facts.me?.a ?? null },
      level: facts.me?.level ?? null,
      gold: facts.me?.gold ?? null,
    },
    scoring: { type: 'field-match', fields: ['clock', 'kda', 'level', 'gold'], partial_credit: true },
  });
  return labels;
}

const hashesByDir = new Map();
function knownHashes(dir) {
  if (hashesByDir.has(dir)) return hashesByDir.get(dir);
  const set = new Set();
  if (existsSync(dir)) {
    for (const name of readdirSync(dir)) {
      if (!name.endsWith('.json')) continue;
      try {
        const side = JSON.parse(readFileSync(join(dir, name), 'utf8'));
        if (side.sha256) set.add(side.sha256);
      } catch { /* torn sidecar */ }
    }
  }
  hashesByDir.set(dir, set);
  return set;
}

/**
 * Write one pair. Returns null when capture pairing is disabled.
 *
 * @param {object} options
 * @param {string} options.stateDir  state directory; pairs go to <stateDir>/capture-pairs
 * @param {Buffer} options.image     JPEG/PNG bytes
 * @param {object} options.facts     facts true at capture time
 * @param {number} [options.at]
 * @param {string} [options.source]  'host' | 'standalone'
 */
export function maybeSavePair({ stateDir, image, facts, at = Date.now(), source = 'host', env = process.env } = {}) {
  if (!evalCaptureEnabled(env) || !stateDir || !image?.length || !facts) return null;
  return savePair({ dir: join(stateDir, 'capture-pairs'), image, facts, at, source });
}

/** Internal builds keep at most seven days or two gigabytes of paired frames. */
export const CAPTURE_RETENTION = Object.freeze({ maxAgeMs: 7 * 86_400_000, maxBytes: 2 * 1024 ** 3 });

/**
 * Delete the oldest pairs until the directory fits the retention budget.
 * A pair is a .png plus its .json; removing one removes both.
 */
export function prunePairs(dir, { maxAgeMs = CAPTURE_RETENTION.maxAgeMs, maxBytes = CAPTURE_RETENTION.maxBytes, now = Date.now } = {}) {
  if (!existsSync(dir)) return { removed: 0, bytes: 0 };
  const entries = [];
  for (const name of readdirSync(dir)) {
    if (!name.endsWith('.png')) continue;
    const png = join(dir, name);
    try { const st = statSync(png); entries.push({ png, json: join(dir, name.replace(/\.png$/, '.json')), mtime: st.mtimeMs, bytes: st.size }); } catch { /* vanished */ }
  }
  entries.sort((a, b) => a.mtime - b.mtime);
  let total = entries.reduce((sum, e) => sum + e.bytes, 0);
  let removed = 0;
  for (const entry of entries) {
    const expired = now() - entry.mtime > maxAgeMs;
    if (!expired && total <= maxBytes) continue;
    for (const path of [entry.png, entry.json]) { try { unlinkSync(path); } catch { /* already gone */ } }
    total -= entry.bytes;
    removed++;
  }
  return { removed, bytes: total };
}

// Pruning is throttled: a capture burst must not scan the directory on every frame.
const lastPrune = new Map();
const PRUNE_INTERVAL_MS = 3_600_000;

export function savePair({ dir, image, facts, at = Date.now(), source = 'unknown' } = {}) {
  if (!dir) throw Error('dir is required');
  if (!image?.length) return { written: false, reason: 'empty_image' };
  if (!facts || typeof facts !== 'object') return { written: false, reason: 'facts_required' };

  const sha = createHash('sha256').update(image).digest('hex');
  mkdirSync(dir, { recursive: true });
  if (knownHashes(dir).has(sha)) return { written: false, reason: 'duplicate_frame' };

  const base = `${stamp(at)}_${sha.slice(0, 8)}`;
  const png = join(dir, `${base}.png`);
  const json = join(dir, `${base}.json`);
  writeFileSync(png, image);
  writeFileSync(json, JSON.stringify({
    at: new Date(at).toISOString(),
    source,
    sha256: sha,
    bytes: image.length,
    facts,
    // Labels are derived here, at capture time, from what the game already told us.
    labels: deriveLabels(facts),
  }, null, 2), { mode: 0o600 });
  knownHashes(dir).add(sha);
  const last = lastPrune.get(dir) ?? 0;
  if (at - last >= PRUNE_INTERVAL_MS) {
    lastPrune.set(dir, at);
    prunePairs(dir, { now: () => at });
  }
  return { written: true, png, json };
}
