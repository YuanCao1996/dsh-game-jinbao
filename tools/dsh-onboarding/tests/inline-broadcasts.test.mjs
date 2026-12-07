import test from 'node:test';
import assert from 'node:assert/strict';
import {initialOverlayState,overlayView,applyOverlayEvent} from '../overlay-state.mjs';

// 用户反馈：大框里不该有单独浮层盖住正文；播报要像其他消息一样只出现在正文里。
test('大框播报写进正文的“最近播报”，不再依赖浮层',()=>{
 const now=Date.now();
 const state=initialOverlayState();
 Object.assign(state,{game:'lol',match:'m',matchStartedAt:now-60000,at:now-1000});
 applyOverlayEvent(state,{game:'lol',match:'m',at:now-3000,kind:'coach',broadcast:'第一句播报内容'},'x');
 applyOverlayEvent(state,{game:'lol',match:'m',at:now-1500,kind:'coach',broadcast:'第二句播报内容'},'x');
 applyOverlayEvent(state,{game:'lol',match:'m',at:now-800,kind:'coach',broadcast:'最新一句播报'},'x');
 const view=overlayView(state);
 assert.match(view.advice,/最近播报/);
 assert.match(view.advice,/第一句播报内容/);
 assert.match(view.advice,/第二句播报内容/);
 assert.doesNotMatch(view.advice,/浮层/);
});

test('最近播报去重且最多 5 条',()=>{
 const now=Date.now();
 const state=initialOverlayState();
 Object.assign(state,{game:'lol',match:'m',matchStartedAt:now-60000,at:now-1000});
 for(let i=0;i<8;i+=1){
  applyOverlayEvent(state,{game:'lol',match:'m',at:now-9000+i*1000,kind:'coach',broadcast:'第'+i+'条不一样的播报'},'x');
 }
 applyOverlayEvent(state,{game:'lol',match:'m',at:now-500,kind:'coach',broadcast:'第7条不一样的播报'},'x');
 const view=overlayView(state);
 const lines=String(view.advice).split('\n').filter((line)=>line.startsWith('· '));
 assert.ok(lines.length<=5,'最近播报最多 5 条');
 const texts=lines.map((line)=>line.replace(/^· \d{2}:\d{2} /,''));
 assert.equal(new Set(texts).size,texts.length,'同一句播报不重复出现');
 assert.match(view.advice,/第7条不一样的播报/,'最新一条作为正文当前建议显示');
});
