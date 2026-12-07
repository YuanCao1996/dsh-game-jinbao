import test from 'node:test';
import assert from 'node:assert/strict';
import { createCloudCoach } from '../auto-coach.mjs';

const base = () => ({
  game: 'lol', match: 'one', phase: 'InProgress', gameSeconds: 600,
  me: { champion: '安妮', level: 11, items: [] }, allies: [{ champion: '盖伦', dead: false }], enemies: [{ champion: '莫甘娜', dead: false }],
  offers: [{ name: '珠光护手', slot: 0 }], ownedAugments: [], revealedAugments: [], events: [],
});

test('云端教练发布前清洗播报文案（编造名/散件/海克斯当装备）', async () => {
  const state = { time: 10_000, entries: [], calls: 0 };
  const coach = createCloudCoach({
    view: () => ({ game: 'lol', match: 'one', updatedAt: state.time }),
    getContext: async () => ({ current: base() }),
    now: () => state.time,
    agent: {
      ask: async () => {
        state.calls += 1;
        return '先出珠光护手。夜色终结者买不起，先买无用大棒吧。等莫甘娜先手控住，你再接大招。';
      },
    },
    publish: async entry => state.entries.push(entry),
  });
  await coach.tick();
  coach.close();

  const broadcast = state.entries.map(entry => entry.broadcast).filter(Boolean).join(' ');
  assert.ok(broadcast, 'expected one published broadcast');
  assert.doesNotMatch(broadcast, /珠光护手/, 'augment must not be sold as an item');
  assert.doesNotMatch(broadcast, /夜色终结者/, 'fabricated item must be dropped');
  assert.doesNotMatch(broadcast, /无用大棒/, 'component recommendation must be dropped');
  assert.match(broadcast, /莫甘娜/, 'clean sentences must survive');
});
