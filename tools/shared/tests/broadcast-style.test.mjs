import test from 'node:test';
import assert from 'node:assert/strict';
import { diversifyOpening, openingOf, openingPromptHint } from '../broadcast-style.mjs';

test('openingOf 取第一句前 8 字（去标点）', () => {
  assert.equal(openingOf('别犹豫，先做穿甲装。'), '别犹豫先做穿甲装');
  assert.equal(openingOf(''), '');
});

test('口头禅在最近几条出现过：本次直接去掉', () => {
  const recent = ['别犹豫，先做穿甲装，对面亚索要小心。'];
  assert.equal(diversifyOpening('别犹豫，先补中娅，别被开团。', recent), '先补中娅，别被开团。');
});

test('开头与前几条相同：短句整句删、长句删首个分句', () => {
  const recent = ['先稳住，别急着上，等他先手。'];
  const short = diversifyOpening('先稳住，别急着上。', recent);
  assert.doesNotMatch(short, /^先稳住/);
  const long = diversifyOpening('先稳住，别急着上，等他先手再进，你接魅惑。', recent);
  assert.doesNotMatch(long, /^先稳住/);
});

test('没有重复时原样返回，幂等', () => {
  const clean = '等莫甘娜先手控住，你再接大招，先打瑟提。';
  assert.equal(diversifyOpening(clean, []), clean);
  assert.equal(diversifyOpening(clean, ['跟亚索一起上呀，等他大招。']), clean);
});

test('提示词里列出最近开头并要求换一种', () => {
  const hint = openingPromptHint(['别犹豫，先做穿甲装。', '先别急，稳一下。', '先做中娅，别被开团。']);
  assert.match(hint, /换一种开头/);
  assert.match(hint, /别犹豫/);
  assert.match(hint, /先别急/);
});
