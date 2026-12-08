import test from 'node:test';
import assert from 'node:assert/strict';
import { initialOverlayState, overlayView, applyOverlayEvent } from '../overlay-state.mjs';

function stateAt(now) {
  const state = initialOverlayState();
  Object.assign(state, { game: 'lol', match: 'm', matchStartedAt: now - 5000, at: now - 100, gameSeconds: 60 });
  return state;
}

test('播报上屏前清洗：编造名/散件/占位词不会进入正文与播报队列', () => {
  const now = Date.now();
  const state = stateAt(now);
  applyOverlayEvent(state, {
    game: 'lol', match: 'm', at: now, kind: 'cloud-advice', key: 'postAugment',
    broadcast: '夜色终结者买不起，先买无用大棒吧。敌方海克斯未知，暂按无强化考虑待确认。等莫甘娜先手控住，你再接大招。',
  }, 'x');
  const view = overlayView(state);
  const all = JSON.stringify({ advice: view.advice, playback: view.playback ?? [], broadcasts: state.broadcasts });
  assert.doesNotMatch(all, /夜色终结者/);
  assert.doesNotMatch(all, /无用大棒/);
  assert.doesNotMatch(all, /待确认/);
  assert.match(view.advice, /莫甘娜/);
});

test('清洗后为空也不丢六件顺序：图标层仍按 equipmentPlan 更新', () => {
  const now = Date.now();
  const state = stateAt(now);
  applyOverlayEvent(state, {
    game: 'lol', match: 'm', at: now, kind: 'equipment-advice',
    broadcast: '六件顺序：1 卢登的回声 2 法师之靴 3 影焰 4 灭世者的死亡之帽。',
    equipmentPlan: '六件顺序：1 卢登的回声 2 法师之靴 3 影焰 4 灭世者的死亡之帽',
  }, 'x');
  const view = overlayView(state);
  const names = (view.recommendedItemRows ?? []).map(row => row.name);
  assert.ok(names.includes('卢登的回声'), 'plan rows must survive an emptied broadcast');
  assert.doesNotMatch(JSON.stringify(state.broadcasts), /六件顺序/);
});

test('连续播报开头重复：第二次会去掉重复口头禅', () => {
 const now=Date.now();
 const state=stateAt(now);
 applyOverlayEvent(state,{game:'lol',match:'m',at:now-2000,kind:'cloud-advice',key:'situation',broadcast:'别犹豫，先做穿甲装，对面亚索要小心。'},'x');
 applyOverlayEvent(state,{game:'lol',match:'m',at:now,kind:'cloud-advice',key:'situation',broadcast:'别犹豫，先补中娅，别被开团。'},'x');
 const playback=(overlayView(state).playback??[]).map(row=>row.text);
 const second=playback.at(-1)??'';
 assert.doesNotMatch(second,/^别犹豫/,'repeated filler must be stripped from the later broadcast');
 assert.match(second,/先补中娅/);
});

test('装备更新播报带 importantSpeech 标记（语音忙时补播而不是丢弃）', () => {
 const now=Date.now();
 const state=stateAt(now);
 applyOverlayEvent(state,{game:'lol',match:'m',at:now,kind:'equipment-advice',broadcast:'下一件成装：卢登的回声，配超凡邪恶叠法强。'},'x');
 const item=(overlayView(state).playback??[]).find(row=>/卢登/.test(row.text));
 assert.ok(item,'equipment advice must be in playback');
 assert.equal(item.importantSpeech,true);
});
test('同一播报事件被应用两次（装备教练 direct + 回放）只保留一条，不重复朗读', () => {
 const now=Date.now();
 const state=stateAt(now);
 const event={game:'lol',match:'m',at:now,kind:'equipment-advice',broadcast:'下一件成装：卢登的回声，配超凡邪恶叠法强。'};
 applyOverlayEvent(state,event,'coach_broadcasts.jsonl');
 applyOverlayEvent(state,{...event},'coach_broadcasts.jsonl');
 const rows=(state.broadcasts??[]).filter(row=>/卢登/.test(row.text));
 assert.equal(rows.length,1,'同一时间戳的同一事件不能存两条播报');
 const playback=(overlayView(state).playback??[]).filter(row=>/卢登/.test(row.text));
 assert.equal(playback.length,1,'也不能给语音队列两条');
});
test('海克斯提醒语音策略：推荐/改选补播、核对出装只上屏', () => {
 const now=Date.now();
 const state=stateAt(now);
 state.notices=[
  {key:'aug-offer:r1',brief:'推荐选 珠光护手（No.3 T1）',at:now-1500},
  {key:'aug-fix:r2',brief:'哎呀不对，物理转魔法的排名更高，选这个！',at:now-1200},
  {key:'equip-check:珠光护手',brief:'核对六件出装',at:now-900},
 ];
 const playback=overlayView(state).playback??[];
 const offer=playback.find(row=>row.id==='notice:aug-offer:r1');
 const fix=playback.find(row=>row.id==='notice:aug-fix:r2');
 const check=playback.find(row=>row.id==='notice:equip-check:珠光护手');
 assert.equal(offer?.importantSpeech,true,'推荐提醒要补播但不打断');
 assert.equal(fix?.importantSpeech,true,'改选提醒要补播但不打断');
 assert.equal(check?.noSpeech,true,'核对出装只上屏、不朗读');
});
test('播报条目携带语音分类，供设置页三档频率过滤', () => {
 const now=Date.now();
 const state=stateAt(now);
 applyOverlayEvent(state,{game:'lol',match:'m',at:now,kind:'equipment-advice',broadcast:'下一件成装：卢登的回声。'},'x');
 applyOverlayEvent(state,{game:'lol',match:'m',at:now+1,kind:'cloud-advice',broadcast:'跟赛恩一起压上去。'},'x');
 applyOverlayEvent(state,{game:'lol',match:'m',at:now+2,kind:'confirmation-prompt',broadcast:'刚才选了哪个海克斯？在悬浮窗里点一下确认。'},'x');
 state.notices=[{key:'aug-offer:r1',brief:'推荐选 珠光护手（No.3 T1）',at:now-500},{key:'lineup',brief:'阵容 · 局势估计 · 我方 51%',at:now-600},{key:'aug-offer:r2',brief:'三个都排名靠后',at:now-700},{key:'aug-picked:黄金阶',brief:'选了黄金阶，获得随机黄金阶强化符文。',at:now-800}];
 const playback=overlayView(state).playback??[];
 assert.equal(playback.find(row=>/卢登/.test(row.text))?.voiceCategory,'equipment');
 assert.equal(playback.find(row=>/跟赛恩/.test(row.text))?.voiceCategory,'tactical');
 assert.equal(playback.find(row=>/刚才选了哪个海克斯/.test(row.text))?.voiceCategory,'confirm');
 assert.equal(playback.find(row=>row.id==='notice:aug-offer:r1')?.voiceCategory,'augment');
 assert.equal(playback.find(row=>row.id==='notice:lineup')?.voiceCategory,'info','阵容/局势是信息型，安静档应静音');
 assert.equal(playback.find(row=>row.id==='notice:aug-offer:r2')?.voiceCategory,'augment-note','排名靠后的提示只上屏');
 assert.equal(playback.find(row=>row.id==='notice:aug-picked:黄金阶')?.voiceCategory,'augment-picked');
 assert.equal(playback.find(row=>row.id==='notice:aug-picked:黄金阶')?.importantSpeech,true,'已选海克斯要保证出声');
});