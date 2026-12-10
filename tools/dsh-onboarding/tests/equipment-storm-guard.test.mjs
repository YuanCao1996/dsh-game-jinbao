import test from 'node:test';
import assert from 'node:assert/strict';
import {createEquipmentCoach} from '../equipment-context.mjs';

const view=(items,owned=[])=>({
 game:'lol',match:'one',matchStartedAt:1,at:Date.now(),phase:'InProgress',ended:false,
 me:{champion:'安妮',items},allies:[],enemies:[],ownedAugments:owned,augmentRounds:[],
});
const settle=()=>new Promise(resolve=>setTimeout(resolve,25));
const plan='下一件做中娅沙漏。六件顺序：1 中娅沙漏 2 法师之靴 3 影焰 4 灭世者的死亡之帽 5 虚空之杖 6 卢登的回声';

test('被拦截的回答不会立刻重试同一决策，也不会连环起任务',async()=>{
 let clock=10000,calls=0;const state=view([{name:'残疫',completed:true}]);
 const coach=createEquipmentCoach({getState:()=>state,now:()=>clock,debounceMs:0,cooldownMs:60000,minGapMs:0,
  agentChat:async()=>{calls+=1;return '亚索先出装。';},save:async()=>{},onAdvice:async()=>({hasPlan:true})});
 coach.tick();await settle();
 assert.equal(calls,1);
 assert.match(state.equipmentStatus??'',/拦截/);
 for(let i=0;i<5;i++){clock+=1000;coach.tick();await settle();}
 assert.equal(calls,1,'同一决策被拦截后不能在冷却内反复重试');
 coach.close();
});

test('出装任务有两轮最小间隔和每局次数上限',async()=>{
 let clock=10000,calls=0;const state=view([{name:'残疫',completed:true}]);
 const coach=createEquipmentCoach({getState:()=>state,now:()=>clock,debounceMs:0,cooldownMs:0,minGapMs:8000,maxTasksPerMatch:20,
  agentChat:async()=>{calls+=1;return plan;},save:async()=>{},onAdvice:async()=>({hasPlan:true})});
 for(let i=0;i<18;i++){
  state.me.items.push({name:'测试成装'+i,completed:true});
  coach.tick();await settle();
  clock+=1000;
 }
 assert.ok(calls<=3,'18 秒内最多允许 3 轮（0/8/16 秒）');
 assert.ok(calls>=2);
 coach.close();
});

test('每局出装任务达到上限后停止自动刷新',async()=>{
 let clock=10000,calls=0;const state=view([{name:'残疫',completed:true}]);
 const coach=createEquipmentCoach({getState:()=>state,now:()=>clock,debounceMs:0,cooldownMs:0,minGapMs:0,maxTasksPerMatch:2,
  agentChat:async()=>{calls+=1;return plan;},save:async()=>{},onAdvice:async()=>({hasPlan:true})});
 for(let i=0;i<6;i++){
  state.me.items.push({name:'上限成装'+i,completed:true});
  coach.tick();await settle();
  clock+=1000;
 }
 assert.equal(calls,2,'达到每局上限后不再发起新任务');
 assert.match(state.equipmentStatus??'',/暂停自动刷新/);
 coach.close();
});

test('被抢占后的快速重试有次数上限，之后回到正常冷却',async()=>{
 let clock=10000,calls=0;const state=view([{name:'残疫',completed:true}]);
 const coach=createEquipmentCoach({getState:()=>state,now:()=>clock,debounceMs:0,cooldownMs:30000,minGapMs:0,
  agentChat:async()=>{calls+=1;throw Object.assign(Error('preempted'),{code:'agent_preempted'});},save:async()=>{}});
 coach.tick();await settle();assert.equal(calls,1);
 for(let i=0;i<4;i++){clock+=1000;coach.tick();await settle();}
 assert.equal(calls,4,'前 3 次被抢占可以 1 秒后快速重试，第 4 次起回到冷却');
 clock+=1000;coach.tick();await settle();assert.equal(calls,4,'冷却内不再重试');
 clock+=40000;coach.tick();await settle();assert.equal(calls,5,'冷却/退避结束后允许重试');
 coach.close();
});

test('确认后的 urgent 任务失败不会连续按 urgent 重试',async()=>{
 let clock=10000;const calls=[];let state=view([{name:'残疫',completed:true}]);
 const coach=createEquipmentCoach({getState:()=>state,now:()=>clock,debounceMs:0,cooldownMs:0,minGapMs:0,
  agentChat:async request=>{calls.push(request);if(calls.length===1)return plan;throw Object.assign(Error('preempted'),{code:'agent_preempted'});},
  save:async()=>{},onAdvice:async()=>({hasPlan:true})});
 coach.tick();await settle();
 assert.equal(calls.length,1);
 state=view([{name:'残疫',completed:true}],['甲']);
 coach.tick();await settle();
 assert.equal(calls.length,2);assert.equal(calls[1].urgent,true,'海克斯确认要紧急刷新一次');
 clock+=1000;coach.tick();await settle();
 assert.ok(calls.length>=3,'被抢占后允许一次快速重试');
 for(const request of calls.slice(2))assert.ok(request.urgent!==true,'确认已处理过，后续重试不能继续走 urgent');
 coach.close();
});