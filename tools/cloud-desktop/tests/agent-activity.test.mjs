import test from 'node:test';import assert from 'node:assert/strict';
import {mkdtemp,rm,writeFile,readFile} from 'node:fs/promises';import {join} from 'node:path';import {tmpdir} from 'node:os';
import {createAgentActivity} from '../../agent-activity/activity.mjs';
import {readChatCompletion} from '../../agent-activity/openai-stream.mjs';
import {createRuntimeRouter} from '../runtime-router.mjs';
import {createSetupServer} from '../../dsh-onboarding/server.mjs';
import {phoneSnapshot} from '../../dsh-onboarding/phone-sync.mjs';
import {createCloudAgent} from '../cloud-agent.mjs';

async function fixture(t){const stateDir=await mkdtemp(join(tmpdir(),'jinbao-trace-'));let view={game:'lol',match:'one',gameTime:'08:32',me:{name:'测试玩家'}};const a=await createAgentActivity({stateDir,getView:()=>view});t.after(async()=>{await a.close();await rm(stateDir,{recursive:true,force:true});});return{a,stateDir,get view(){return view;},set view(v){view=v;},event(event,extra={}){a.accept({game:'lol',match:'one',topic:'advice',requestId:'test-1',event,...extra});},snapshot:()=>a.snapshot(view)};}
test('waiting-room chat activity survives polling and is excluded from phone sync',async t=>{const f=await fixture(t);f.view={game:'lol',match:null,gameTime:'等待对局'};await f.a.setEnabled(true);f.event('task_started',{match:'waiting'});f.event('public_text',{match:'waiting',text:'仅供直播的草稿。'});assert.equal(f.snapshot().rows.length,2);assert.equal(f.snapshot().rows.length,2);const phone=phoneSnapshot({...f.view,agentActivity:f.snapshot()});assert.equal(phone.agentActivity,undefined);assert.ok(!JSON.stringify(phone).includes('仅供直播'));});
test('trace defaults off, persists separately and serializes rapid toggles',async t=>{const f=await fixture(t);assert.equal(f.a.isEnabled(),false);await writeFile(join(f.stateDir,'settings.json'),'login-settings');await Promise.all([f.a.setEnabled(true),f.a.setEnabled(false),f.a.setEnabled(true)]);assert.equal(f.a.isEnabled(),true);const other=await createAgentActivity({stateDir:f.stateDir});assert.equal(other.isEnabled(),true);await other.close();assert.equal(await readFile(join(f.stateDir,'settings.json'),'utf8'),'login-settings');});

test('search display distinguishes no matching mode from network failure without copying web content',async t=>{
 const f=await fixture(t);await f.a.setEnabled(true);f.event('task_started');
 f.event('web_search_result',{status:'unavailable',reason:'no_usable_results',sources:[{title:'PRIVATE'}]});
 assert.match(JSON.stringify(f.snapshot()),/啊这，没查到这模式/);assert.ok(!JSON.stringify(f.snapshot()).includes('PRIVATE'));
 f.event('web_search_result',{status:'unavailable',reason:'search_timeout'});assert.match(JSON.stringify(f.snapshot()),/哎呦，攻略连不上/);
});
test('trace shows real tool duration and public clauses, ignores reasoning, arguments and cancelled tails',async t=>{const f=await fixture(t);await f.a.setEnabled(true);f.event('task_started');f.event('tool_start',{name:'web_search',index:1,args:{secret:'never-copy'}});f.event('tool_end',{name:'web_search',index:1,elapsed_ms:432,success:true,result:{secret:'never-copy'}});f.event('reasoning_content',{text:'PRIVATE-REASONING'});f.event('public_text',{text:'测试玩家使用 sk-abc'});assert.ok(!JSON.stringify(f.snapshot()).includes('sk-abc'),'未完成的正文也必须先脱敏');f.event('public_text',{text:'def。联系 test@example.com。'});const json=JSON.stringify(f.snapshot());assert.ok(!/测试玩家|sk-abc|test@example|PRIVATE-REASONING|never-copy/.test(json));assert.equal(f.snapshot().rows.find(r=>r.elapsedMs).elapsedMs,432);f.event('task_cancelled');f.event('public_text',{text:'晚到的数据。'});assert.ok(!JSON.stringify(f.snapshot()).includes('晚到'));assert.ok(!f.snapshot().rows.some(r=>r.phase==='draft'));});
test('trace scopes matches and cursors independently, bounded to 40 rows',async t=>{const f=await fixture(t);await f.a.setEnabled(true);f.event('task_started',{seq:3});f.event('public_text',{text:'公开文本。',seq:1,channel:'activity'});f.event('public_text',{text:'重复内容。',seq:1,channel:'activity'});assert.ok(!JSON.stringify(f.snapshot()).includes('重复内容'));for(let i=1;i<80;i++)f.event('tool_start',{index:i,name:'get_current_match_state'});assert.equal(f.snapshot().rows.length,40);f.view={...f.view,match:'two'};assert.deepEqual(f.snapshot().rows,[]);f.event('tool_end',{index:79});assert.deepEqual(f.snapshot().rows,[]);});
test('late events cannot revive evicted tasks during a long broadcast',async t=>{const f=await fixture(t);await f.a.setEnabled(true);for(let i=0;i<1000;i++){f.event('task_started',{requestId:'round-'+i});f.event('tool_start',{requestId:'round-'+i,name:'get_current_match_state',index:1});f.event('task_completed',{requestId:'round-'+i});}const before=f.snapshot();f.event('public_text',{requestId:'round-0',text:'旧任务不应复活。'});f.event('tool_start',{requestId:'round-0',name:'web_search',index:2});assert.deepEqual(f.snapshot(),before);assert.ok(f.snapshot().rows.length<=40);assert.ok(new Set(f.snapshot().rows.map(r=>r.task)).size<=8);});
test('partial model draft updates in place without bumping revision',async t=>{const f=await fixture(t);await f.a.setEnabled(true);f.event('task_started');f.event('public_text',{text:'这是上一步的草稿。',reset:true});assert.ok(f.snapshot().rows.some(r=>r.phase==='draft'));f.event('public_text',{text:'新步骤尚未完整',reset:true});assert.ok(f.snapshot().rows.some(r=>r.phase==='draft'),'未完成句子也要实时显示草稿');const revision=f.snapshot().revision;f.event('public_text',{text:'这一段还在生成'});assert.equal(f.snapshot().revision,revision,'草稿增长不再触发刷新，动态行只显示过程');const draftRow=f.snapshot().rows.find(r=>r.phase==='draft');assert.match(draftRow.text,/新步骤尚未完整这一段还在生成/);});
test('model HTTP errors are never displayed as successful completion',async t=>{const f=await fixture(t);await f.a.setEnabled(true);f.event('task_started');f.event('model_start',{request_index:1});f.event('model_end',{request_index:1,status:503,elapsed_ms:100});assert.equal(f.snapshot().rows.find(r=>r.id.endsWith(':model:1')).phase,'failed');});
test('long cumulative snapshots show the latest complete text after redaction',async t=>{const f=await fixture(t);await f.a.setEnabled(true);f.event('task_started');f.event('public_text',{reset:true,text:'旧内容。'.repeat(260)+'新信息 test@example.com，不要漏掉这句。'});const draft=f.snapshot().rows.find(r=>r.phase==='draft').text;assert.ok(draft.endsWith('不要漏掉这句。'));assert.ok(!draft.includes('test@example.com'));assert.ok(draft.length<=900);});
test('cloud polling reconnects visibly without duplicating drafts or repeating model tasks',async t=>{const f=await fixture(t);await f.a.setEnabled(true);let creates=0,polls=0;const snapshots=[];const progress=e=>{f.a.accept(e);snapshots.push(f.snapshot());};const router=createRuntimeRouter({getMode:()=> 'cloud',onEvent:progress,factories:{cloud:()=>createCloudAgent({getToken:async()=> 'fixture',getContext:async()=>({}),getActivityEnabled:()=>true,onProgress:progress,pollMs:1,fetchImpl:async(url)=>{if(new URL(url).pathname.endsWith('/tasks')){creates++;return Response.json({task_id:'a'.repeat(32)});}if(++polls===2)throw Error('network disconnected');return Response.json({cursor:1,status:polls>=4?'completed':'running',reply:polls>=4?'最终建议':null,events:[],activity:[{seq:1,event:'public_text',text:'只显示一次的草稿。'}]});}})}});try{assert.equal(await router.ask({game:'lol',match:'one',topic:'advice',question:'怎么打'}),'最终建议');assert.equal(creates,1);assert.ok(snapshots.some(v=>v.rows.some(r=>r.label==='网断了，我重连')));assert.ok(snapshots.some(v=>v.rows.some(r=>r.label==='连回来了，继续')));assert.ok(snapshots.every(v=>v.rows.filter(r=>r.phase==='draft').length<=1));assert.ok(!f.snapshot().rows.some(r=>r.phase==='draft'));}finally{await router.close();}});
test('activity setting is nonce protected and validates input',async t=>{const f=await fixture(t);const server=await createSetupServer({stateDir:f.stateDir,port:0,activity:f.a,credentials:{resolve:async()=>undefined,set:async()=>{},unset:async()=>{}},fetchImpl:async()=>Response.json({enabled:false})});t.after(()=>server.close());const url=new URL(server.url),endpoint=url.origin+'/api/agent-activity',headers={'content-type':'application/json','x-jinbao-setup':url.hash.slice(1)};assert.equal((await fetch(endpoint,{method:'POST',body:'{"enabled":true}',headers:{'content-type':'application/json'}})).status,403);assert.equal((await fetch(endpoint,{method:'POST',body:'{"enabled":"true"}',headers})).status,400);assert.equal((await fetch(endpoint,{method:'POST',body:'{"enabled":true,"extra":1}',headers})).status,400);assert.equal((await fetch(endpoint,{method:'POST',body:'{"enabled":true}',headers})).status,200);assert.equal(f.a.isEnabled(),true);});
test('router emits lifecycle IDs and cancellation when manual chat preempts coaching',async()=>{const events=[];let started,fail;const wait=new Promise(r=>started=r);const router=createRuntimeRouter({getMode:()=> 'cloud',onEvent:e=>events.push(e),factories:{cloud:()=>({ask:r=>r.topic==='chat'?Promise.resolve('ok'):new Promise((_r,reject)=>{fail=reject;started();}),close:async()=>fail?.(Error('cancelled'))})}});try{const old=router.ask({game:'lol',match:'one',topic:'advice'});const rejected=assert.rejects(old);await wait;assert.equal(await router.ask({game:'lol',match:'one',topic:'chat'}),'ok');await rejected;assert.equal(events.filter(e=>e.event==='task_cancelled').length,1);assert.equal(events.filter(e=>e.event==='task_completed').length,1);assert.equal(new Set(events.map(e=>e.requestId)).size,2);}finally{await router.close();}});

const sse=data=>'data: '+(typeof data==='string'?data:JSON.stringify(data))+'\r\n\r\n';
test('SSE publishes public text before finish and assembles fragmented tool calls without leaking reasoning',async()=>{let feed;const response=new Response(new ReadableStream({start(c){feed=c;}}),{headers:{'content-type':'text/event-stream'}});const seen=[];const result=readChatCompletion(response,{onText:t=>seen.push(t)});const write=v=>feed.enqueue(new TextEncoder().encode(sse(v)));write({choices:[{index:0,delta:{reasoning_content:'PRIVATE',content:'先查资料。'}}]});await new Promise(r=>setTimeout(r,0));assert.deepEqual(seen,['先查资料。']);write({choices:[{index:0,delta:{tool_calls:[{index:0,id:'call-1',function:{name:'get_current_',arguments:'{"a":'}}]}}]});write({choices:[{index:0,delta:{tool_calls:[{index:0,function:{name:'match_state',arguments:'1}'}}]},finish_reason:'tool_calls'}]});write('[DONE]');feed.close();const data=await result;assert.equal(data.choices[0].message.tool_calls[0].function.name,'get_current_match_state');assert.equal(data.choices[0].message.reasoning_content,'PRIVATE');assert.ok(!seen.join('').includes('PRIVATE'));});
test('SSE rejects incomplete tool calls, truncated streams, excess bytes; JSON fallback works',async()=>{const response=v=>new Response(v,{headers:{'content-type':'text/event-stream'}});await assert.rejects(readChatCompletion(response(sse({choices:[{delta:{content:'未完成'}}]}))));await assert.rejects(readChatCompletion(response(sse({choices:[{delta:{tool_calls:[{index:0,id:'x',function:{name:'tool',arguments:'{'}}]},finish_reason:'tool_calls'}]})+sse('[DONE]'))));await assert.rejects(readChatCompletion(response('x'.repeat(100)),{maxBytes:50}));assert.equal((await readChatCompletion(Response.json({choices:[{message:{content:'完整回答'},finish_reason:'stop'}]}))).choices[0].message.content,'完整回答');});

test('a learning note becomes its own activity row', async () => {  const dir = await mkdtemp(join(tmpdir(), 'jinbao-activity-note-'));
  try {
    const activity = await createAgentActivity({ stateDir: dir });
    await activity.setEnabled(true);
    assert.equal(activity.note({ label: '我记下了一条规律：对面双坦先补重伤 · 已验证 3/3 局' }), true);
    const snap = activity.snapshot({ game: 'lol', match: 'm1' });
    assert.equal(snap.rows.length, 1);
    assert.equal(snap.rows[0].topic, '我记点经验');
    assert.match(snap.rows[0].label, /对面双坦先补重伤/);
    assert.equal(activity.note({ label: '   ' }), false, 'empty notes never create blank rows');
  } finally { await rm(dir, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }); }
});

// 面板只显示一行，对局结束后要把整局的步骤时间线留下来才能复盘。
test('每一行智能体动态都会落盘，且不写草稿正文', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'jinbao-activity-log-'));
  const view = { game: 'lol', match: 'm1', gameTime: '03:12' };
  const activity = await createAgentActivity({ stateDir: dir, getView: () => view });
  try {
    await activity.setEnabled(true);
    const send = (event, extra = {}) => activity.accept({ game: 'lol', match: 'm1', topic: 'advice', requestId: 'req-1', event, ...extra });
    send('task_started');
    send('tool_start', { name: 'query_match_events', index: 1 });
    send('tool_end', { name: 'query_match_events', index: 1, elapsed_ms: 432, success: true });
    send('model_end', { request_index: 1, status: 429, elapsed_ms: 100 });
    send('public_text', { text: '玩家原话不应该被写进日志。' });
    send('thinking_text', { text: '思考原文也不应该被写进日志。' });
  } finally {
    await activity.close();
  }
  try {
    const lines = (await readFile(join(dir, 'logs', 'agent-activity.jsonl'), 'utf8'))
      .split('\n').filter(Boolean).map(line => JSON.parse(line));
    assert.ok(lines.length >= 5, `落盘行数不足: ${lines.length}`);
    assert.ok(lines.every(line => line.schema === 1));
    const labels = lines.map(line => line.label).filter(Boolean);
    assert.ok(labels.some(label => /我看下这局/.test(label)), '任务开始要落盘');
    assert.ok(labels.some(label => /我翻翻本局记录/.test(label)), '工具调用要落盘');
    assert.ok(labels.some(label => /云端有点忙/.test(label)), '限流要落盘');
    const throttled = lines.find(line => line.status === 429);
    assert.ok(throttled, '429 必须带状态码，否则复盘看不出是被限流');
    assert.equal(throttled.elapsedMs, 100);
    assert.equal(throttled.game, 'lol');
    assert.equal(throttled.match, 'm1');
    assert.ok(lines.some(line => line.kind === 'enabled'), '开关变化也要留痕');
    assert.ok(!JSON.stringify(lines).includes('玩家原话'), '草稿正文绝不能落盘');
    assert.ok(!JSON.stringify(lines).includes('思考原文'), '思考正文也不能落盘');
    assert.ok(labels.some(label => /思考中/.test(label)), '思考行要落盘（只记状态不记正文）');
  } finally {
    await rm(dir, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 });
  }
});

test('activity exposes a monotonic revision for the fast display channel',async t=>{
 const f=await fixture(t);await f.a.setEnabled(true);
 const start=f.a.revision();
 f.event('task_started');
 assert.ok(f.a.revision()>start,'打开任务后修订号必须增长');
 const next=f.a.revision();
 f.event('public_text',{text:'流式草稿'});
 assert.ok(f.a.revision()>next,'流式正文更新后修订号必须增长');
});
test('model thinking is display-only, throttled and held briefly after task end',async t=>{
 const f=await fixture(t);await f.a.setEnabled(true);
 f.event('task_started');
 f.event('thinking_text',{text:'先看对局状态，再决定怎么答。'});
 const thinking=f.snapshot().rows.find(r=>r.phase==='thinking');
 assert.ok(thinking,'思考事件要显示成一行');
 assert.match(thinking.text,/先看对局状态/);
 assert.equal(thinking.label,'思考中');
 const revision=f.snapshot().revision;
 f.event('thinking_text',{text:'补充一句。'});
 assert.equal(f.snapshot().revision,revision,'350ms 内的思考更新不刷新，避免刷屏');
 f.event('public_text',{text:'这是最终回答。'});
 assert.ok(f.snapshot().rows.some(r=>r.phase==='thinking'),'思考行先留着，由展示层给足阅读时间');
 f.event('task_completed');
 const held=f.snapshot().rows.find(r=>r.phase==='thinking');
 assert.ok(held&&Number.isFinite(held.holdUntil),'完成后思考行要保留 1.2 秒');
 f.event('task_started',{requestId:'next-task'});
 assert.ok(!f.snapshot().rows.some(r=>r.phase==='thinking'),'下一个任务开始时清掉旧思考行');
});