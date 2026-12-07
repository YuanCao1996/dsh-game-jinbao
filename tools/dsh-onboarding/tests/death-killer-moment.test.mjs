import test from 'node:test';
import assert from 'node:assert/strict';
import { initialOverlayState, applyOverlayEvent } from '../overlay-state.mjs';

function stateWithRoster() {
  const state = initialOverlayState();
  applyOverlayEvent(state, {
    game: 'lol', kind: 'game_start', t: 100,
    me: { champion: '安妮', name: 'Me', riotId: 'Me#0001' },
    enemies: [
      { name: 'EnemyOne', champion: '盖伦' },
      { name: 'EnemyTwo', champion: '劫' },
    ],
    allies: [],
  }, 'm');
  return state;
}

test('阵亡时记录真正击杀者，而不是敌方第一人', () => {
  const state = stateWithRoster();
  state.gameSeconds = 120;
  applyOverlayEvent(state, { game: 'lol', kind: 'event', t: 5000, name: 'ChampionKill', killer: 'EnemyTwo', victim: 'Me' }, 'm');
  assert.equal(state.lastDeathKiller?.name, '劫', '被劫击杀时应记下劫，而不是盖伦');
  assert.ok(Math.abs(Number(state.lastDeathKiller.gameSeconds) - 120) <= 1, '记录阵亡时的游戏时间');
});

test('击杀者是队友/未知时不写阵亡对手（避免报错人）', () => {
  const state = stateWithRoster();
  state.gameSeconds = 60;
  applyOverlayEvent(state, { game: 'lol', kind: 'event', t: 6000, name: 'ChampionKill', killer: 'SomeoneElse', victim: 'Me' }, 'm');
  assert.equal(state.lastDeathKiller, null, '认不出英雄的击杀者不能塞进台词');
});
