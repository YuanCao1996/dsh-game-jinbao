import test from 'node:test';
import assert from 'node:assert/strict';
import {createNodeTaskAgent, createNodeTaskPreviewRouter} from '../node-task-agent.mjs';

const ref = {taskId: 'a'.repeat(32), budgetId: 'b'.repeat(64)};
const request = {game: 'lol', match: 'one', topic: 'chat', question: '怎么出装？'};
const binding = {game: 'lol', match: 'one', deviceId: 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', matchKey: 'c'.repeat(64)};
const options = {enabled: true, getToken: async () => 'jc_' + 'd'.repeat(64), getBinding: async () => binding, pollMs: 1, timeoutMs: 5000};

test('disabled agent and missing synchronized binding do not submit', async () => {
  const disabled = createNodeTaskAgent({getToken: () => assert.fail(), fetchImpl: () => assert.fail()});
  await assert.rejects(disabled.ask(request)); await disabled.close();
  const waiting = createNodeTaskAgent({...options, getBinding: async () => null, fetchImpl: () => assert.fail()});
  await assert.rejects(waiting.ask(request), error => error.code === 'collector_not_ready'); await waiting.close();
});

test('one bounded question submits once, polls and returns only the final answer', async () => {
  const calls = []; let polls = 0;
  const agent = createNodeTaskAgent({...options, fetchImpl: async (url, wire) => {
    assert.equal(url, 'https://www.jinbaoai.top/desktop/node-agent/v1/tasks'); assert.equal(wire.redirect, 'error');
    const body = JSON.parse(wire.body); calls.push(body);
    if (body.action === 'submit') { assert.equal(body.text, request.question); assert.ok(!JSON.stringify(body).includes('context')); return Response.json({...ref, state: 'pending'}); }
    return Response.json({...ref, state: ++polls === 1 ? 'claimed' : 'completed', text: polls === 1 ? null : '先做重伤。', accountingState: 'settled'});
  }});
  try { assert.equal(await agent.ask(request), '先做重伤。'); assert.equal(calls.filter(body => body.action === 'submit').length, 1); assert.equal(calls.filter(body => body.action === 'status').length, 2); }
  finally { await agent.close(); }
});

test('unknown submission acknowledgement never retries or falls back to another model task', async () => {
  let calls = 0;
  const agent = createNodeTaskAgent({...options, fetchImpl: async () => { calls++; throw Error('network disconnected'); }});
  await assert.rejects(agent.ask(request)); await assert.rejects(agent.ask(request), /状态未确认/); assert.equal(calls, 1); await agent.close();
});

test('explicitly closed preview cannot create a task and does not leave an uncertain reservation', async () => {
  let calls = 0;
  const agent = createNodeTaskAgent({...options, fetchImpl: async () => { calls++; return Response.json({error: 'node_task_preview_closed'}, {status: 503}); }});
  await assert.rejects(agent.ask(request)); await assert.rejects(agent.ask(request), error => error.notSubmitted === true); assert.equal(calls, 2); await agent.close();
});

test('changed game fences a late reply and cancels the original task', async () => {
  let current = true; const calls = [];
  const agent = createNodeTaskAgent({...options, isCurrent: () => current, fetchImpl: async (_url, wire) => {
    const body = JSON.parse(wire.body); calls.push(body.action);
    if (body.action === 'submit') return Response.json({...ref, state: 'pending'});
    if (body.action === 'status') { current = false; return Response.json({...ref, state: 'completed', text: '旧局建议'}); }
    return Response.json({...ref, state: 'cancelled'});
  }});
  await assert.rejects(agent.ask(request), /对局已切换/); assert.deepEqual(calls, ['submit', 'status', 'cancel']); await agent.close();
});

test('shutdown waits for the original task cancellation and never submits again', async () => {
  let ready; const started = new Promise(resolve => { ready = resolve; }); const calls = [];
  const agent = createNodeTaskAgent({...options, fetchImpl: async (_url, wire) => {
    const body = JSON.parse(wire.body); calls.push(body.action);
    if (body.action === 'submit') return Response.json({...ref, state: 'pending'});
    if (body.action === 'cancel') return Response.json({...ref, state: 'cancelled'});
    ready(); return new Promise((_, reject) => wire.signal.addEventListener('abort', () => reject(Error('aborted')), {once: true}));
  }});
  const result = agent.ask(request); const rejected = assert.rejects(result); await started; await agent.close(); await rejected; assert.deepEqual(calls, ['submit', 'status', 'cancel']); assert.equal(agent.busy(), false);
});

test('preview router isolates manual node chat from the existing automatic coach', async () => {
  let legacy = 0, node = 0;
  const router = createNodeTaskPreviewRouter({ask: async () => { node++; throw Error('node unavailable'); }, close: async () => {}}, {ask: async () => { legacy++; return 'automatic'; }, close: async () => {}});
  await assert.rejects(router.ask(request)); assert.equal(legacy, 0);
  assert.equal(await router.ask({...request, automatic: true, topic: 'advice'}), 'automatic'); assert.equal(node, 1); assert.equal(legacy, 1); await router.close();
});

test('answer returns immediately while archive is checked, and next question waits without submitting',async()=>{
 let release,seen;const checked=new Promise(resolve=>{seen=resolve;});let submissions=0,polls=0;const events=[];
 const agent=createNodeTaskAgent({...options,archivePollMs:1,archivePollLimit:3,onProgress:e=>events.push(e),fetchImpl:async(_url,wire)=>{
  const body=JSON.parse(wire.body);
  if(body.action==='submit'){submissions++;return Response.json({...ref,state:'pending'});}
  if(++polls===1)return Response.json({...ref,state:'completed',text:'answer',archiveState:'pending'});
  seen();await new Promise(resolve=>{release=resolve;});return Response.json({...ref,state:'completed',text:'answer',archiveState:'ready'});
 }});
 try{
  assert.equal(await agent.ask(request),'answer');await checked;
  await assert.rejects(agent.ask(request),error=>error.code==='archive_pending');assert.equal(submissions,1);
  release();for(let n=0;n<50&&agent.archiveStatus()?.state!=='ready';n++)await new Promise(resolve=>setTimeout(resolve,2));
  assert.equal(agent.archiveStatus().state,'ready');assert.ok(events.some(e=>e.event==='archive_ready'));
 }finally{release?.();await agent.close();}
});

test('archive diagnostics are scoped and disappear on match or login change',async()=>{
 let match='one',token='jc_'+'d'.repeat(64);const events=[];let submissions=0;
 const agent=createNodeTaskAgent({...options,isCurrent:(_g,m)=>m===match,getToken:async()=>token,archivePollMs:1000,onProgress:e=>events.push(e),fetchImpl:async(_url,wire)=>{
  const body=JSON.parse(wire.body);if(body.action==='submit'){submissions++;return Response.json({...ref,state:'pending'});}
  return Response.json({...ref,state:'completed',text:'answer',archiveState:'attention',archiveReason:'context_changed'});
 }});
 try{
  assert.equal(await agent.ask(request),'answer');assert.equal(agent.archiveStatus().reason,'context_changed');
  await assert.rejects(agent.ask(request),/重新同步/);assert.equal(submissions,1);
  token='jc_'+'e'.repeat(64);assert.equal(await agent.ask(request),'answer');assert.equal(submissions,2);
  match='two';assert.equal(agent.archiveStatus().match,'one');
 }finally{await agent.close();}
});

test('archive monitor stops on close and only polls existing task references',async()=>{
 let calls=0;const agent=createNodeTaskAgent({...options,archivePollMs:10000,fetchImpl:async(_url,wire)=>{
  calls++;const body=JSON.parse(wire.body);return Response.json(body.action==='submit'?{...ref,state:'pending'}:{...ref,state:'completed',text:'answer',archiveState:'pending'});
 }});
 assert.equal(await agent.ask(request),'answer');await agent.close();assert.equal(calls,2);
});

test('expired archive monitor can be restarted by the next explicit attempt',async()=>{
 let polls=0,submits=0;const agent=createNodeTaskAgent({...options,archivePollMs:1,archivePollLimit:1,fetchImpl:async(_url,wire)=>{
  const body=JSON.parse(wire.body);if(body.action==='submit'){submits++;return Response.json({...ref,state:'pending'});}
  polls++;return Response.json({...ref,state:'completed',text:'answer',archiveState:polls>=3?'ready':'pending'});
 }});
 try{
  assert.equal(await agent.ask(request),'answer');
  for(let n=0;n<50&&agent.archiveStatus()?.state!=='attention';n++)await new Promise(resolve=>setTimeout(resolve,2));
  assert.equal(agent.archiveStatus().reason,'delayed');await assert.rejects(agent.ask(request),error=>error.code==='archive_pending');
  for(let n=0;n<50&&agent.archiveStatus()?.state!=='ready';n++)await new Promise(resolve=>setTimeout(resolve,2));
  assert.equal(agent.archiveStatus().state,'ready');assert.equal(submits,1);
 }finally{await agent.close();}
});
