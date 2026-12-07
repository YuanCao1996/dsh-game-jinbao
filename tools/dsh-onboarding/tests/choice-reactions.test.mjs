import { test } from 'node:test';
import assert from 'node:assert/strict';
import { choiceReaction, recordChoice, settleChoiceReactions, resetChoiceReactions, CHOICE_ROLES } from '../choice-reactions.mjs';
import { applyOverlayEvent, initialOverlayState } from '../overlay-state.mjs';

// 玩家做完选择要立刻有人味反馈：听劝就夸，不听就调侃，且跟着所选导师换语气。

function stateWith(adviceText, at = Date.now() - 1000) {
  return {
    broadcasts: adviceText ? [{ at, text: adviceText, priority: 1 }] : [],
    pendingChoices: [],
    choiceStreak: { agree: 0, disagree: 0 },
  };
}

test('四种人设各有自己的句子，且同结果不同文案', () => {
  const seen = new Set();
  for (const role of CHOICE_ROLES) {
    const agree = choiceReaction({ role, kind: 'item', agreed: true, pick: 0, name: '心之钢' });
    const disagree = choiceReaction({ role, kind: 'item', agreed: false, pick: 0, name: '心之钢' });
    assert.ok(agree.length > 0, role + ' 需要肯定文案');
    assert.ok(disagree.length > 0, role + ' 需要调侃文案');
    assert.ok(agree.length <= 30, role + ' 肯定文案要短: ' + agree);
    assert.ok(disagree.length <= 30, role + ' 调侃文案要短: ' + disagree);
    seen.add(agree);
  }
  assert.ok(seen.size >= 3, '四种人设不能说着几乎一样的话');
});

test('听了推荐 → 肯定；没听 → 调侃', () => {
  const agreeState = stateWith('下一件优先做心之钢，攒钱买巨人腰带。');
  recordChoice(agreeState, { kind: 'item', name: '心之钢', at: Date.now() - 500 });
  assert.equal(settleChoiceReactions(agreeState, Date.now(), { role: 'jinbao' }), true);
  const agreed = agreeState.broadcasts.at(-1);
  assert.equal(agreed.agreed, true);
  assert.equal(agreed.praise, true, '走语音的 praise 通道，才能即时出声');
  assert.equal(agreed.choiceKind, 'item');

  const disagreeState = stateWith('下一件优先做心之钢，攒钱买巨人腰带。');
  recordChoice(disagreeState, { kind: 'item', name: '破败王者之刃', at: Date.now() - 500 });
  assert.equal(settleChoiceReactions(disagreeState, Date.now(), { role: 'jinbao' }), true);
  assert.equal(disagreeState.broadcasts.at(-1).agreed, false);
});

test('没有可比的建议时保持安静', () => {
  const state = stateWith('');
  recordChoice(state, { kind: 'item', name: '心之钢', at: Date.now() - 500 });
  assert.equal(settleChoiceReactions(state, Date.now(), { role: 'jinbao' }), false);
  assert.equal(state.broadcasts.length, 0);
});

test('只有出装/强化类播报才参与判断', () => {
  const state = stateWith('稳住节奏，别单独追人。', Date.now() - 1000);
  recordChoice(state, { kind: 'item', name: '心之钢', at: Date.now() - 500 });
  assert.equal(settleChoiceReactions(state, Date.now(), { role: 'jinbao' }), false, '普通建议不当作推荐依据');
});

test('连续不听话会升级语气', () => {
  const state = stateWith('下一件优先做心之钢。');
  const first = [];
  for (let i = 0; i < 3; i += 1) {
    recordChoice(state, { kind: 'item', name: '破败王者之刃' + i, at: Date.now() - 500 });
    settleChoiceReactions(state, Date.now(), { role: 'wangbatian' });
    first.push(state.broadcasts.at(-1).text);
  }
  assert.ok(first[0] !== first[2], '第三次的措辞应该更重：' + JSON.stringify(first));
});

test('过期选择不再补话，避免马后炮', () => {
  const state = stateWith('下一件优先做心之钢。');
  const stale = Date.now() - 60_000;
  recordChoice(state, { kind: 'item', name: '心之钢', at: stale });
  assert.equal(settleChoiceReactions(state, Date.now(), { role: 'jinbao' }), false);
});

test('同一件装备重复读取不会重复播', () => {
  const state = stateWith('下一件优先做心之钢。');
  const at = Date.now() - 300;
  recordChoice(state, { kind: 'item', name: '心之钢', at });
  recordChoice(state, { kind: 'item', name: '心之钢', at: at + 100 });
  assert.equal(state.pendingChoices.length, 1, '20 秒内的同名选择只记一次');
});

test('重置后清空待处理与连击计数', () => {
  const state = stateWith('下一件优先做心之钢。');
  recordChoice(state, { kind: 'item', name: '心之钢' });
  state.choiceStreak.disagree = 3;
  resetChoiceReactions(state);
  assert.equal(state.pendingChoices.length, 0);
  assert.deepEqual(state.choiceStreak, { agree: 0, disagree: 0 });
});

test('模型说「补 X」也要能认出推荐（真实播报措辞）', () => {
  const cases = [
    ['下次能买时直接补狂热，跟无尽、收集者凑满暴击嘛。', '狂热'],
    ['下次能买时先补夺萃之镰，暴击转冷却更稳呀。', '夺萃之镰'],
    ['先补十字镐合暴风之剑，两把都在包里呀。', '十字镐'],
    ['补充斯特拉克的挑战护手，用来扛住暴击爆发。', '斯特拉克的挑战护手'],
  ];
  for (const [advice, expected] of cases) {
    const state = stateWith(advice, Date.now() - 1000);
    recordChoice(state, { kind: 'item', name: expected, at: Date.now() - 500 });
    assert.equal(settleChoiceReactions(state, Date.now(), { role: 'jinbao' }), true, '应当给出反馈: ' + advice);
    const row = state.broadcasts.at(-1);
    assert.equal(row.agreed, true, '买的就是推荐的那件，应当算听劝: ' + advice + ' -> ' + row.text);
  }
});

test('教练播报用 broadcast 字段时也能认出推荐（真实落库形态）', () => {
  const state = {
    broadcasts: [{ at: Date.now() - 1000, broadcast: '下次能买时先补夺萃之镰，暴击转冷却更稳呀。' }],
    pendingChoices: [],
    choiceStreak: { agree: 0, disagree: 0 },
  };
  recordChoice(state, { kind: 'item', name: '夺萃之镰', at: Date.now() - 500 });
  assert.equal(settleChoiceReactions(state, Date.now(), { role: 'jinbao' }), true, 'broadcast 字段的播报也要参与判断');
  assert.equal(state.broadcasts.at(-1).agreed, true);
});

// 端到端：日志里根本没有 purchase 事件，买装备只能靠 items 差分发现。
// 这条用例覆盖「差分 → 记下选择 → 按推荐给反馈」整条链路。
test('自己买成装（items 差分）会触发选择反馈', () => {
  const s = initialOverlayState();
  const t0 = Date.now();
  applyOverlayEvent(s, { game: 'lol', match: 'm1', t: t0, kind: 'game_start', me: { champion: '安妮', riotId: '我#1', items: [] }, allies: [], enemies: [] }, 'm1');
  s.broadcasts = [{ at: t0 + 100, broadcast: '下次能买时先补夺萃之镰，暴击转冷却更稳呀。', priority: 1 }];
  applyOverlayEvent(s, { game: 'lol', match: 'm1', t: t0 + 5000, kind: 'state', me: { champion: '安妮', riotId: '我#1', items: [{ id: 6676, name: '夺萃之镰' }] } }, 'm1');
  assert.equal((s.pendingChoices ?? []).length, 1, '差分出的新成装应当被记下');
  assert.equal(s.pendingChoices[0].kind, 'item');
  assert.equal(settleChoiceReactions(s, t0 + 6000, { role: 'jinbao' }), true);
  const reaction = (s.broadcasts ?? []).find(b => b.choiceReaction);
  assert.ok(reaction, '应当有反馈');
  assert.equal(reaction.agreed, true, '买的就是推荐的那件: ' + reaction.text);
});

test('选完海克斯也会触发反馈（事件链路）', () => {
  const s = initialOverlayState();
  const t0 = Date.now();
  applyOverlayEvent(s, { game: 'lol', match: 'm1', t: t0, kind: 'game_start', me: { champion: '安妮', riotId: '我#1' }, allies: [], enemies: [] }, 'm1');
  s.broadcasts = [{ at: t0 + 100, broadcast: '推荐选 小丑学院（No.15 T1）', priority: 1 }];
  applyOverlayEvent(s, { game: 'lol', match: 'm1', t: t0 + 5000, kind: 'augment_picked', augment: '小丑学院', who: 'self', source: 'vision-click', confidence: 'high', gameTime: 300 }, 'm1');
  assert.equal((s.pendingChoices ?? []).length, 1);
  assert.equal(s.pendingChoices[0].kind, 'augment');
  assert.equal(settleChoiceReactions(s, t0 + 6000, { role: 'jinbao' }), true);
  const reaction = (s.broadcasts ?? []).find(b => b.choiceReaction);
  assert.ok(reaction && reaction.agreed === true, '选了推荐的强化应当被肯定');
});

test('装备/海克斯反馈词库扩充：同结果也能取到足够多的不同句子',()=>{
 const agreeItems=new Set(), disagreeItems=new Set(), escalateItems=new Set();
 const agreeAugments=new Set(), disagreeAugments=new Set();
 for(let pick=0;pick<60;pick+=1){
  agreeItems.add(choiceReaction({role:'jinbao',kind:'item',agreed:true,pick,name:'心之钢'}));
  disagreeItems.add(choiceReaction({role:'jinbao',kind:'item',agreed:false,pick,name:'心之钢'}));
  escalateItems.add(choiceReaction({role:'jinbao',kind:'item',agreed:false,repeat:2,pick,name:'心之钢'}));
  agreeAugments.add(choiceReaction({role:'jinbao',kind:'augment',agreed:true,pick,name:'珠光护手'}));
  disagreeAugments.add(choiceReaction({role:'jinbao',kind:'augment',agreed:false,pick,name:'珠光护手'}));
 }
 assert.ok(agreeItems.size>=8,'肯定装备反馈至少 8 句，实际 '+agreeItems.size);
 assert.ok(disagreeItems.size>=8,'不同意见装备反馈至少 8 句，实际 '+disagreeItems.size);
 assert.ok(escalateItems.size>=5,'升级语气至少 5 句，实际 '+escalateItems.size);
 assert.ok(agreeAugments.size>=6,'肯定海克斯反馈至少 6 句，实际 '+agreeAugments.size);
 assert.ok(disagreeAugments.size>=6,'不同意见海克斯反馈至少 6 句，实际 '+disagreeAugments.size);
});