import test from 'node:test';
import assert from 'node:assert/strict';
import { sanitizeBroadcast, inspectBroadcast } from '../broadcast-copy.mjs';

test('编造装备名（买不起/出不起的主语）整句丢弃', () => {
  const out = sanitizeBroadcast('夜色终结者买不起，先出花晓之剑嘛，它能在你复活的空档里持续为你提供推塔和清线能力。');
  assert.equal(out, '', 'a fabricated item name must not reach the broadcast');
});

test('海克斯被当成可购买装备时丢弃；正常“装备+海克斯联动”保留', () => {
  assert.equal(sanitizeBroadcast('先出珠光护手，暴击流直接拉满。'), '');
  const kept = sanitizeBroadcast('下次能买时补卢登的回声吧，配超凡邪恶叠法强更顺手呢。');
  assert.match(kept, /卢登的回声/);
  assert.match(kept, /超凡邪恶/);
});

test('推荐买散件的句子丢弃，敌方装备里的散件（分析语境）保留', () => {
  assert.equal(sanitizeBroadcast('先买无用大棒，为“影焰”铺路。'), '');
  assert.equal(sanitizeBroadcast('锯齿短匕搭配你的孤立无援，能更快收掉落单的泽丽。'), '');
  const enemy = sanitizeBroadcast('布兰德带了幽魂面具，魔抗堆起来后补虚空之杖穿透。');
  assert.match(enemy, /幽魂面具/);
  assert.match(enemy, /虚空之杖/);
});

test('简称不能被误杀：灭世者死帽、水银弯刀解控', () => {
  assert.match(sanitizeBroadcast('1376金币不够买下一件成装呢，留着攒灭世者死帽吧。'), /灭世者死帽/);
  assert.match(sanitizeBroadcast('补水银弯刀解控，配合物理转魔法还能转出法强呢。'), /水银弯刀/);
});

test('六件顺序行只交给图标层，正文里剥掉', () => {
  const out = sanitizeBroadcast('先补中娅，别贪。六件顺序：1 卢登的回声 2 法师之靴 3 影焰。');
  assert.equal(out, '先补中娅，别贪。');
});

test('占位词、“下一件 成装”空词、赛前冗余句丢弃', () => {
  assert.equal(sanitizeBroadcast('敌方海克斯未知，暂按无强化考虑待确认。'), '');
  assert.equal(sanitizeBroadcast('下一件 成装呢。'), '');
  assert.equal(sanitizeBroadcast('局势 我方低于敌方'), '');
});

test('标点规整：去掉句号后的、号与多余空格', () => {
  const out = sanitizeBroadcast('金宝来啦～ 你已选超凡邪恶、点亮他们！ 、物理转魔法。');
  assert.doesNotMatch(out, /！\s*、/, 'the stray dunhao after a sentence must be removed');
  assert.doesNotMatch(out, / {2,}/, 'duplicate spaces must be collapsed');
  assert.doesNotMatch(out, /\s+([，。！？；])/, 'no space before punctuation');
  assert.match(out, /物理转魔法/);
});

test('干净播报原样保留（幂等）', () => {
  const clean = '等莫甘娜先手控住，你再接大招，先打瑟提。';
  assert.equal(sanitizeBroadcast(clean), clean);
  assert.equal(sanitizeBroadcast(sanitizeBroadcast(clean)), clean);
  assert.equal(inspectBroadcast(clean).changed, false);
});

test('清理别扭句式：下一件 等窗口补X、出装 啊这、…', () => {
  assert.equal(sanitizeBroadcast('下一件 等窗口补破败。'), '等窗口补破败。');
  assert.equal(sanitizeBroadcast('出装 啊这、亡者板甲、振奋盔甲。'), '出装：亡者板甲、振奋盔甲。');
});