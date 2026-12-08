import test from 'node:test';
import assert from 'node:assert/strict';
import {augmentPickLine,cleanAugmentEffect} from '../augment-pick-line.mjs';

test('海克斯选择语音：名称 + 清洗后的效果，不带占位符',()=>{
 const gold=augmentPickLine('质变：黄金阶');
 assert.equal(gold,'选了质变：黄金阶，获得1个随机黄金阶强化符文。');
 const pearl=augmentPickLine('珠光护手');
 assert.match(pearl,/^选了珠光护手，/);
 assert.match(pearl,/暴击/);
 assert.doesNotMatch(pearl,/[@{}]|%|已造成/,'不能把占位符/统计尾巴念出来: '+pearl);
 assert.ok(Array.from(pearl).length<=60,'语音单段上限: '+pearl);
 const missing=augmentPickLine('不存在的强化');
 assert.equal(missing,'选了不存在的强化。');
});

test('效果清洗：去掉计数尾巴/占位符并限长',()=>{
 assert.equal(cleanAugmentEffect('获得@Omnivamp*100@%全能吸血。'),'获得全能吸血');
 assert.equal(cleanAugmentEffect('你的技能可以造成暴击，造成@CritDamage*100@%总伤害。已造成额外伤害的总和：@f2@'),'你的技能可以造成暴击，造成总伤害');
 assert.equal(cleanAugmentEffect(''),'');
 const long=cleanAugmentEffect('这是一个很长很长的效果说明，包含了很多很多细节，需要被截断到适合语音的长度');
 assert.ok(Array.from(long).length<=32,long);
});

test('占位符残留的句式补完整：不念出半截“施加”/括号',()=>{
 const illusion=augmentPickLine('虚幻武器');
 assert.match(illusion,/可施加攻击特效。$/);
 const fanatic=augmentPickLine('狂热者');
 assert.doesNotMatch(fanatic,/并施加。$/);
 assert.equal(cleanAugmentEffect('获得 () 攻击力。'),'获得攻击力');
 const critDefense=augmentPickLine('会心防御');
 assert.doesNotMatch(critDefense,/[(（)）]/,'TTS 不念括号: '+critDefense);
});