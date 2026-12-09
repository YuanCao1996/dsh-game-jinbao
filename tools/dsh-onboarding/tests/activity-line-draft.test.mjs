import test from 'node:test';
import assert from 'node:assert/strict';
import {activityLine} from '../activity-line.mjs';

test('智能体动态优先显示正文草稿，且草稿增长会触发刷新',()=>{
 const state={match:'m',events:[],activityEvents:[]};
 const base={enabled:true,revision:1,rows:[
  {id:'tool',topic:'我提醒你',phase:'running',label:'我想一想',clock:'15:00'},
  {id:'draft',topic:'我提醒你',phase:'draft',label:'话还没说完…',clock:'15:00',text:'敌方打野在上路。'},
 ]};
 const first=activityLine(base,state,1000);
 assert.equal(first.rows.length,1);
 assert.equal(first.rows[0].id,'draft','有正文草稿时不能只显示“我想一想”');
 const before=first.revision;
 const second=activityLine({...base,revision:2,rows:[
  base.rows[0],
  {...base.rows[1],text:'敌方打野在上路，先别压线。'},
 ]},state,1500);
 assert.notEqual(second.revision,before,'草稿文本增长必须改变 revision，否则悬浮窗不会刷新');
 assert.match(second.rows[0].text,/先别压线/);
});

test('没有正文草稿时仍显示当前步骤',()=>{
 const state={match:'m2',events:[],activityEvents:[]};
 const out=activityLine({enabled:true,revision:1,rows:[{id:'tool',topic:'我提醒你',phase:'running',label:'我想一想',clock:'15:00'}]},state,1000);
 assert.equal(out.rows[0].id,'tool');
});
