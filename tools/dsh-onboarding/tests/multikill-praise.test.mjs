import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,mkdir,writeFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {initialOverlayState,applyOverlayEvent,overlayView,createOverlayService} from '../overlay-state.mjs';
import {praiseText,settlePraise,whoKilled,recordMultikill,PRAISE_SETTLE_MS,PRAISE_MAX_WAIT_MS} from '../multikill-praise.mjs';
import {createSpeech} from '../../cloud-desktop/speech.mjs';

// Anchored near real time: overlayView revokes playback entries whose expiresAt has
// already passed against Date.now(), so a fixed historical constant would be dropped.
const START=Date.now()-5_000;
const ME='我#1234';
function board({allies=[]}={}){
  const state=initialOverlayState();
  applyOverlayEvent(state,{game:'lol',match:'m1',t:START,kind:'game_start',
    me:{champion:'安妮',riotId:ME},allies}, 'm1');
  return state;
}
const kill=(state,{streak,killer=ME,at})=>applyOverlayEvent(state,
  {game:'lol',match:'m1',t:at,kind:'event',name:'Multikill',KillStreak:streak,killer}, 'm1');
const praises=state=>state.broadcasts.filter(reply=>reply.praise);

test('every level and every role has its own praise; teammates only get quadra and penta',()=>{
  const self=new Set();
  for(const level of [2,3,4,5]){
    const text=praiseText({streak:level});
    assert.ok(text,`self level ${level} needs praise`);
    assert.ok(text.length<=24,`self level ${level} must stay speakable`);
    assert.ok(!self.has(text),'self levels must not reuse a line');
    self.add(text);
  }
  // Tone really changes with the selected mentor.
  assert.notEqual(praiseText({streak:5,role:'jinbao'}),praiseText({streak:5,role:'wangbatian'}));
  assert.notEqual(praiseText({streak:4,role:'liurufeng'}),praiseText({streak:4,role:'tiezhi'}));
  for(const role of ['jinbao','liurufeng','wangbatian','tiezhi']){
    assert.ok(praiseText({streak:5,role}),`role ${role} needs a penta line`);
  }
  // Teammates: quadra/penta yes, triple no.
  assert.equal(praiseText({streak:3,side:'ally',hero:'锐雯'}),'','an ally triple kill is not praised');
  assert.ok(praiseText({streak:4,side:'ally',hero:'锐雯'}).includes('锐雯'));
  assert.ok(praiseText({streak:5,side:'ally',hero:'锐雯'}).includes('锐雯'));
  assert.ok(!praiseText({streak:4,side:'ally'}).includes('{hero}'),'a missing hero name must not leak the placeholder');
  assert.equal(praiseText({streak:1}),'');
  assert.equal(praiseText({streak:6}),'');
});

test('own multi-kill is praised once at the highest level of the chain',()=>{
  const state=board();
  kill(state,{streak:2,at:START+1000});
  assert.equal(settlePraise(state,START+1000+PRAISE_SETTLE_MS-1),false,'must wait for the chain to settle');
  kill(state,{streak:3,at:START+2000});
  kill(state,{streak:5,at:START+3500});
  assert.equal(settlePraise(state,START+3500+PRAISE_SETTLE_MS),true);
  assert.equal(praises(state).length,1);
  assert.equal(praises(state)[0].streak,5);
  assert.equal(praises(state)[0].praiseSide,'self');
  assert.equal(praises(state)[0].priority,2);
  assert.equal(settlePraise(state,START+60_000),false,'a settled chain is never re-praised');
  assert.equal(praises(state).length,1);
});

test('the praise reaches the overlay playback and is marked as praise for speech',()=>{
  const state=board();
  kill(state,{streak:4,at:START+1000});
  settlePraise(state,START+1000+PRAISE_SETTLE_MS);
  const praise=overlayView(state).playback.filter(row=>row.topic==='praise');
  assert.equal(praise.length,1);
  assert.match(praise[0].text,/四杀/);
});

test('an ally quadra kill is praised with the champion name, a double kill is not',()=>{
  const ally={champion:'锐雯',riotId:'队友#9999'};
  const state=board({allies:[ally]});
  kill(state,{streak:2,killer:'队友#9999',at:START+1000});
  assert.equal(settlePraise(state,START+1000+PRAISE_SETTLE_MS),false,'ally double kills stay quiet');
  kill(state,{streak:4,killer:'队友#9999',at:START+5000});
  assert.equal(settlePraise(state,START+5000+PRAISE_SETTLE_MS),true);
  const praise=praises(state);
  assert.equal(praise.length,1);
  assert.equal(praise[0].praiseSide,'ally');
  assert.equal(praise[0].praiseHero,'锐雯');
  assert.match(praise[0].text,/锐雯/);
});

test('an enemy multi-kill is never praised',()=>{
  const state=board();
  kill(state,{streak:5,killer:'对面#0001',at:START+1000});
  assert.deepEqual(state.praiseChains,{});
  assert.equal(settlePraise(state,START+1001+PRAISE_SETTLE_MS),false);
  assert.equal(praises(state).length,0);
});

test('without a known self identity no praise is invented',()=>{
  const state=initialOverlayState();
  applyOverlayEvent(state,{game:'lol',match:'m1',t:START,kind:'game_start',me:{champion:'安妮'}},'m1');
  kill(state,{streak:3,at:START+1000});
  assert.deepEqual(state.praiseChains,{});
  assert.equal(whoKilled(state,{killer:'谁#1'}).side,'other');
});

test('a stalled chain still gets its praise instead of being dropped',()=>{
  const state=board();
  kill(state,{streak:2,at:START+1000});
  assert.equal(settlePraise(state,START+1000+PRAISE_MAX_WAIT_MS),true);
  assert.equal(praises(state).length,1);
});

// 云端一句话优先：链安静后先等宽限，云端到了就只上一条；
// 否则玩家会先听到固定文案，再被云端文案覆盖成两句。
test('云端点评优先：宽限内不出本地文案，云端到了只上一条',()=>{
  const state=board();
  kill(state,{streak:3,at:START+1000});
  assert.equal(settlePraise(state,START+1000+PRAISE_SETTLE_MS,{cloudGraceMs:3000}),false,'宽限内不落本地文案');
  const pending=overlayView(state).pendingPraise;
  assert.equal(pending.length,1,'view 要暴露待点评的链给云端教练');
  assert.equal(pending[0].streak,3);
  assert.equal(pending[0].side,'self');
  assert.equal(praises(state).length,0);

  applyOverlayEvent(state,{game:'lol',match:'m1',t:START+3000,broadcast:'三杀！这波节奏彻底拿回来了。',praise:true,praiseChain:pending[0].chain,priority:2},'coach');
  const praise=overlayView(state).playback.filter(row=>row.topic==='praise');
  assert.equal(praise.length,1);
  assert.equal(praise[0].text,'三杀！这波节奏彻底拿回来了。');
  assert.equal(praise[0].praiseChain,pending[0].chain);

  // 云端已经说过，宽限到期也绝不能再补一条本地模板文案。
  assert.equal(settlePraise(state,START+60_000,{cloudGraceMs:3000}),false);
  assert.equal(praises(state).length,1);
  assert.equal(overlayView(state).pendingPraise.length,0);
});

test('云端没回来就在宽限到期用本地兜底；云端晚到只换文案不重播',()=>{
  const state=board();
  kill(state,{streak:4,at:START+1000});
  assert.equal(settlePraise(state,START+1000+PRAISE_SETTLE_MS,{cloudGraceMs:3000}),false);
  assert.equal(settlePraise(state,START+1000+PRAISE_SETTLE_MS+3000,{cloudGraceMs:3000}),true,'宽限到期交给本地兜底');
  const local=praises(state);
  assert.equal(local.length,1);
  const before=overlayView(state).playback.find(row=>row.topic==='praise');
  assert.match(before.text,/四杀/);

  applyOverlayEvent(state,{game:'lol',match:'m1',t:START+9000,broadcast:'四杀！锐雯那笔仇报了。',praise:true,praiseChain:local[0].praiseChain,priority:2},'coach');
  const praise=overlayView(state).playback.filter(row=>row.topic==='praise');
  assert.equal(praise.length,1,'同一条链只能有一条播报');
  assert.equal(praise[0].text,'四杀！锐雯那笔仇报了。');
  assert.equal(praise[0].id,before.id,'文案换掉但 id 稳定，语音不会重播');
});

test('praise bypasses the 45s quiet window but leaves tactical advice room again after 15s',async t=>{
  const dir=await mkdtemp(join(tmpdir(),'jinbao-praise-'));
  let time=START;
  const view={game:'lol',match:'one',updatedAt:time,playback:[]};
  const played=[];
  const speech=await createSpeech({stateDir:dir,view:()=>view,now:()=>time,minIntervalMs:45000,
    synthesize:async text=>({text}),play:async audio=>{played.push(audio.text);},pause:async()=>{},trace:()=>{}});
  t.after(async()=>{await speech.close();await rm(dir,{recursive:true,force:true});});
  await speech.configure({enabled:true});

  view.playback=[{id:'a1',text:'普通建议。',at:time,expiresAt:time+90000,priority:0}];
  speech.tick();await speech.settle();
  assert.deepEqual(played,['普通建议。']);

  // 1s later the advice quiet window is still open, yet the praise must be spoken now.
  time+=1000;view.updatedAt=time;
  view.playback=[...view.playback,{id:'p1',text:'五杀！这波太漂亮了！',at:time,expiresAt:time+12000,priority:2,topic:'praise'}];
  speech.tick();await speech.settle();
  assert.deepEqual(played,['普通建议。','五杀！这波太漂亮了！']);

  // 10s after the praise, advice is still blocked (the praise quiet window is 15s)...
  time+=10_000;view.updatedAt=time;
  view.playback=[...view.playback,{id:'a2',text:'十秒后的战术建议。',at:time,expiresAt:time+90000,priority:0}];
  speech.tick();await speech.settle();
  assert.equal(played.length,2,'advice does not speak inside the 15s praise window');

  // ...but 16s after the praise it speaks again, instead of waiting a full 45s.
  time+=6_000;view.updatedAt=time;
  view.playback=[...view.playback,{id:'a3',text:'十六秒后的战术建议。',at:time,expiresAt:time+90000,priority:0}];
  speech.tick();await speech.settle();
  assert.equal(played.length,3,'tactical advice resumes after 15s, not 45s');
  assert.equal(played.at(-1),'十六秒后的战术建议。');
});

test('the live service uses the mentor the player actually picked',async t=>{
  const dir=await mkdtemp(join(tmpdir(),'jinbao-praise-role-'));
  await mkdir(join(dir,'logs'));
  // The overlay service and the speech module share stateDir, so the chosen mentor is
  // read from the speech settings instead of being threaded through as a callback.
  await writeFile(join(dir,'speech-settings.json'),JSON.stringify({enabled:true,chat:true,role:'tiezhi',source:'official'}));
  const at=Date.now()-6_000;
  const rows=[
    {kind:'game_start',me:{champion:'安妮',riotId:ME}},
    {kind:'event',name:'Multikill',KillStreak:5,killer:ME},
  ].map((row,index)=>JSON.stringify({game:'lol',match:'m1',t:at+index*100,...row})).join('\n')+'\n';
  await writeFile(join(dir,'logs/live.jsonl'),rows);
  const service=await createOverlayService({stateDir:dir,pollMs:10,search:async()=>({results:[]}),praiseCloudGraceMs:0});
  t.after(async()=>{await service.close();await rm(dir,{recursive:true,force:true,maxRetries:3});});
  let praise=null;
  for(let i=0;i<200&&!praise;i++){
    await new Promise(resolve=>setTimeout(resolve,10));
    praise=service.view().playback.find(row=>row.topic==='praise')??null;
  }
  assert.ok(praise,'the service must surface the praise');
  // 词句会在词库/句式中随机取，不再对应固定 pick：校验它来自所选导师的词库。
  const tiezhiTexts=new Set(Array.from({length:400},(_,i)=>praiseText({streak:5,role:'tiezhi',pick:i})));
  assert.ok(tiezhiTexts.has(praise.text),'tone must follow the selected mentor');
  assert.ok(!new Set(Array.from({length:80},(_,i)=>praiseText({streak:5,role:'liurufeng',pick:i}))).has(praise.text),'must not fall back to another mentor');
});

test('台词按「叹词/夸奖开头 + 多杀 + 反应 + 夸奖 + 被击杀者 + 幽默」组合',()=>{
  const one=praiseText({streak:3,pick:0,victims:['安妮']});
  assert.match(one,/^[^，]{1,8}[，！]/,'要以短叹词或夸奖开头、并断开');
  assert.match(one,/三杀/,'要有主语和多杀详情');

  assert.match(one,/对面的安妮/,'要点名被击杀者');
  assert.match(one,/麻瓜|不吭声|说不出来|找不着北|发愣|懵|逃跑|开关|傻眼|变形|苦笑|复活点/,'要有一句幽默说法');
  assert.ok(Array.from(one).length<=60,'语音单段上限: '+one);

  const two=praiseText({streak:3,pick:0,victims:['安妮','塞拉斯']});
  assert.match(two,/对面的安妮和塞拉斯/,'两个被击杀者用「和」连接');

  // 没拿到被击杀者时只保留前半段，不出现半截句子
  const bare=praiseText({streak:3,pick:0});
  assert.ok(!/对面/.test(bare),'没有受害者就不该出现「对面的」: '+bare);

  // 复仇优先于点名
  const revenge=praiseText({streak:3,pick:0,victims:['安妮'],revenge:['塞拉斯']});
  assert.match(revenge,/塞拉斯那笔仇报了/,'复仇优先');
});

test('同一角色不同 pick 能组合出大量不同句子',()=>{
  const seen=new Set();
  for(let pick=0;pick<16;pick++) seen.add(praiseText({streak:3,pick,victims:['安妮']}));
  assert.ok(seen.size>=12,'16 次里至少 12 句不同，实际 '+seen.size);
  const roles=new Set();
  for(const role of ['jinbao','liurufeng','wangbatian','tiezhi']) roles.add(praiseText({streak:4,role,pick:3,victims:['安妮']}));
  assert.equal(roles.size,4,'四个人设不能被同一套词覆盖');
  for(const text of roles) assert.ok(Array.from(text).length<=60,'不超过语音单段上限: '+text);
});

test('不同队友的同级连杀不再撞同一句台词',()=>{
 const state={praiseChains:{},praiseVariantSeq:0};
 recordMultikill(state,{streak:4,side:'ally',hero:'锐雯',at:1000});
 recordMultikill(state,{streak:4,side:'ally',hero:'劫',at:2000});
 assert.equal(settlePraise(state,2000+PRAISE_SETTLE_MS),true);
 const texts=(state.broadcasts??[]).map(row=>row.text);
 assert.equal(texts.length,2);
 assert.notEqual(texts[0],texts[1],'两个不同队友的四杀不能套同一句');
});

test('词库扩充后单角色可组合出足够多的不同台词',()=>{
 const seen=new Set();
 for(let pick=0;pick<40;pick++) seen.add(praiseText({streak:4,pick}));
 assert.ok(seen.size>=20,'40 次里至少 20 句不同，实际 '+seen.size);
});
test('多杀夸奖经过语音预处理后不能被截成半句（真实事故：只念出「天呐！双杀！」）', async () => {
 const { briefSpeech } = await import('../../cloud-desktop/roles.mjs');
 for (let pick = 0; pick < 30; pick += 1) {
  const full = praiseText({ streak: 3, pick, victims: ['安妮', '韦鲁斯'] });
  const spoken = briefSpeech(full);
  assert.ok(spoken.length >= 8, 'spoken line must not collapse: ' + JSON.stringify({ pick, full, spoken }));
  assert.match(spoken, /安妮|韦鲁斯/, '被击杀者不能被语音预处理吃掉: ' + JSON.stringify({ pick, full, spoken }));
 }
});

test('队友夸奖不使用“替你/看你”这类对玩家说的话', () => {
 for (let pick = 0; pick < 12; pick += 1) {
  const text = praiseText({ streak: 4, side: 'ally', hero: '锐雯', pick });
  assert.doesNotMatch(text, /替你|看你|你太/, 'ally praise must stay third-person: ' + text);
 }
});