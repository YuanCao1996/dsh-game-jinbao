import test from 'node:test';
import assert from 'node:assert/strict';
import {activityLine} from '../activity-line.mjs';

// 玩家反馈：正文草稿逐字铺到动态行会每秒被覆盖几十次，看不清；动态行应该展示
// “智能体在做什么”，正文只用来提示“正在写这句”。
test('动态行显示过程而不是正文，正在写时显示“我正在写这句”且不随文本增长刷新',()=>{
 const state={match:'m',events:[],activityEvents:[]};
 const rows=[
  {id:'t',task:'t',topic:'我提醒你',phase:'running',label:'呃，我看下这局',clock:'15:00',at:1000},
  {id:'t:model:1',task:'t',topic:'我提醒你',phase:'running',label:'我想一想',clock:'15:00',at:1200},
  {id:'t:draft',task:'t',topic:'我提醒你',phase:'draft',label:'我在写这句',clock:'15:00',at:1500,text:'敌方打野在上路。'},
 ];
 const first=activityLine({enabled:true,revision:1,rows},state,2000);
 assert.equal(first.rows.length,1);
 assert.equal(first.rows[0].id,'t:model:1','动态行显示具体步骤（模型/工具），不是正文草稿');
 assert.equal(first.rows[0].label,'我正在写这句','第一次出字后提示正在写');
 assert.ok(!JSON.stringify(first.rows).includes('敌方打野'),'不能把正文铺到动态行');
 const before=first.revision;
 const grown=activityLine({enabled:true,revision:1,rows:[rows[0],rows[1],{...rows[2],text:'敌方打野在上路，先别压线。'}]},state,2500);
 assert.equal(grown.revision,before,'正文增长不再触发刷新，否则一行会被刷成闪屏');
 assert.equal(grown.rows[0].label,'我正在写这句');
});

test('没有正在写的正文时显示最新步骤，并给关键步骤最短停留时间',()=>{
 const state={match:'m2',events:[],activityEvents:[]};
 const rows=[
  {id:'t',task:'t',topic:'我提醒你',phase:'running',label:'呃，我看下这局',clock:'15:00',at:1000},
  {id:'t:tool:1',task:'t',topic:'我提醒你',phase:'done',label:'我查下资料',clock:'15:00',at:1200},
  {id:'t:model:1',task:'t',topic:'我提醒你',phase:'running',label:'我想一想',clock:'15:01',at:1500},
 ];
 const first=activityLine({enabled:true,revision:1,rows},state,2000);
 assert.equal(first.rows[0].id,'t:model:1');
 // 900ms 内来了新步骤：先保持当前行，避免工具行互相顶掉闪屏。
 const second=activityLine({enabled:true,revision:2,rows:[...rows,{id:'t:tool:2',task:'t',topic:'我提醒你',phase:'running',label:'我翻翻本局记录',clock:'15:01',at:1600}]},state,2200);
 assert.equal(second.rows[0].id,'t:model:1','900ms 内的新步骤先排队，避免闪屏');
 // 超过最短停留后允许切换。
 const third=activityLine({enabled:true,revision:3,rows:[...rows,{id:'t:tool:2',task:'t',topic:'我提醒你',phase:'running',label:'我翻翻本局记录',clock:'15:01',at:1600}]},state,3100);
 assert.equal(third.rows[0].id,'t:tool:2','超过最短停留后显示新步骤');
});

test('任务完成后显示终态任务行（说完了），即使它排在最前面',()=>{
 const state={match:'m3',events:[],activityEvents:[]};
 // 真实行序：任务行最先创建、完成时原地改成“我说完了”；模型行是后来追加的。
 const rows=[
  {id:'t',task:'t',topic:'我提醒你',phase:'done',label:'我说完了',clock:'15:01',at:1000},
  {id:'t:tool:1',task:'t',topic:'我提醒你',phase:'done',label:'我查下资料',clock:'15:00',at:1200},
  {id:'t:model:1',task:'t',topic:'我提醒你',phase:'done',label:'这一步想好了',clock:'15:01',at:1600},
 ];
 const out=activityLine({enabled:true,revision:1,rows},state,2000);
 assert.equal(out.rows[0].label,'我说完了');
});

test('思考行优先于过程步骤，正文开始后让位给“我正在写这句”',()=>{
 const state={match:'m4',events:[],activityEvents:[]};
 const rows=[
  {id:'t',task:'t',topic:'我提醒你',phase:'running',label:'呃，我看下这局',clock:'15:00',at:1000},
  {id:'t:model:1',task:'t',topic:'我提醒你',phase:'running',label:'我想一想',clock:'15:00',at:1200},
  {id:'t:thinking',task:'t',topic:'我提醒你',phase:'thinking',label:'思考中',clock:'15:00',at:1300,text:'先看对局状态，再决定怎么答。'},
 ];
 const out=activityLine({enabled:true,revision:1,rows},state,2000);
 assert.equal(out.rows[0].id,'t:thinking','有思考行时优先显示思考');
 assert.equal(out.rows[0].label,'思考中');
 assert.ok(!JSON.stringify(out.rows).includes('这是回答'));
 const withDraft=activityLine({enabled:true,revision:2,rows:[rows[0],rows[1],{id:'t:draft',task:'t',topic:'我提醒你',phase:'draft',label:'我在写这句',clock:'15:00',at:1400,text:'这是回答。'}]},state,2200);
 assert.equal(withDraft.rows[0].label,'我正在写这句','正文开始后思考行让位');
});

test('思考行在任务完成后保留到 holdUntil，再切终态行',()=>{
 const state={match:'m5',events:[],activityEvents:[]};
 const rows=[
  {id:'t',task:'t',topic:'我提醒你',phase:'done',label:'我说完了',clock:'15:01',at:1000},
  {id:'t:thinking',task:'t',topic:'我提醒你',phase:'thinking',label:'思考中',clock:'15:00',at:1500,text:'先看对局状态。',holdUntil:4000},
 ];
 const shown=activityLine({enabled:true,revision:1,rows},state,3000);
 assert.equal(shown.rows[0].label,'思考中','holdUntil 内继续显示思考');
 const after=activityLine({enabled:true,revision:2,rows},state,4200);
 assert.equal(after.rows[0].label,'我说完了','hold 结束后显示终态行');
});

test('连续事件行也遵守最短停留，避免装备更新互相闪屏',()=>{
 const state={match:'m6',events:[],activityEvents:[]};
 const rows=[{id:'e1',task:'events',topic:'本局事件',phase:'done',label:'装备更新：甲 · 新增 残疫',clock:'15:00',at:1000}];
 const first=activityLine({enabled:true,revision:1,rows},state,2000);
 assert.equal(first.rows[0].id,'e1');
 const second=activityLine({enabled:true,revision:2,rows:[...rows,{id:'e2',task:'events',topic:'本局事件',phase:'done',label:'装备更新：乙 · 新增 心之钢',clock:'15:00',at:1200}]},state,2200);
 assert.equal(second.rows[0].id,'e1','900ms 内连续事件行不互相顶掉');
 const third=activityLine({enabled:true,revision:3,rows:[...rows,{id:'e2',task:'events',topic:'本局事件',phase:'done',label:'装备更新：乙 · 新增 心之钢',clock:'15:00',at:1200}]},state,3100);
 assert.equal(third.rows[0].id,'e2','超过最短停留后显示新事件');
});