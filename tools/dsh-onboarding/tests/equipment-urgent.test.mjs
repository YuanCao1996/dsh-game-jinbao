import test from 'node:test';
import assert from 'node:assert/strict';
import {createEquipmentCoach} from '../equipment-context.mjs';

const view=(owned,items=[{name:'残疫',completed:true}])=>({
  game:'lol',match:'one',matchStartedAt:1,at:Date.now(),phase:'InProgress',ended:false,
  me:{champion:'安妮',items},allies:[],enemies:[],ownedAugments:owned,augmentRounds:[],
});
const settle=()=>new Promise(r=>setTimeout(r,25));

test('a confirmed augment refreshes the build advice even while the voice queue is busy',async()=>{
 const calls=[];
 let allowed=true,state=view(['甲']);
 const coach=createEquipmentCoach({getState:()=>state,agentChat:async request=>{calls.push(request);return '下一件做中娅沙漏';},
  save:async()=>{},onAdvice:async()=>{},canRequest:()=>allowed,debounceMs:0,cooldownMs:60000});

 // Baseline turn: it records the augments the advice was built from.
 coach.tick();await settle();
 assert.equal(calls.length,1,'the first turn runs normally');
 assert.ok(!calls[0].urgent,'the baseline turn is not a confirmation');

 // The player confirms another augment while the voice queue is busy.
 allowed=false;state=view(['甲','乙']);
 coach.tick();await settle();
 assert.equal(calls.length,2,'a confirmation must not wait for a quiet queue');
 assert.equal(calls[1].urgent,true);
 assert.equal(state.equipment,'下一件做中娅沙漏');

 // A change that is not a confirmation still waits.
 state=view(['甲','乙'],[{name:'残疫',completed:true},{name:'虚空之杖',completed:true}]);
 coach.tick();await settle();
 assert.equal(calls.length,2,'an ordinary change still respects the busy gate');
 assert.match(state.equipmentStatus??'',/低频更新|等待低频|正在结合/);
 coach.close();
});

test('回答缺「六件顺序」时立即重试一次，而不是把旧计划当完成',async()=>{
 let clock=10_000;const calls=[],advice=[];let state=view(['甲']);
 const coach=createEquipmentCoach({
  getState:()=>state,now:()=>clock,
  agentChat:async request=>{calls.push(request);return calls.length===1?'先补一件成装吧。':'下一件成装补卢登。六件顺序：1 卢登的回声 2 法师之靴 3 影焰 4 灭世者的死亡之帽 5 中娅沙漏 6 虚空之杖';},
  save:async()=>{},onAdvice:async(current,answer)=>{advice.push(answer);return {hasPlan:/六件顺序/.test(answer)};},
  canRequest:()=>true,debounceMs:0,cooldownMs:0,
 });
 coach.tick();await settle();
 assert.equal(calls.length,1);
 assert.match(state.equipmentStatus??'',/出装顺序缺失|正在重试/,'缺计划不能当完成');
 clock+=1000;coach.tick();await settle();
 assert.equal(calls.length,2,'缺六件顺序要立刻重试');
 assert.ok(advice.some(a=>/六件顺序/.test(a)),'重试回答应带上计划');
 assert.match(state.equipment,/卢登/);
 coach.close();
});