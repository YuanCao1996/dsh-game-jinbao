import test from 'node:test';import assert from 'node:assert/strict';
import {mkdtemp,rm,writeFile,readFile,appendFile,mkdir} from 'node:fs/promises';import {join} from 'node:path';import {tmpdir} from 'node:os';
import {createGameMemory} from '../../dsh-coach-server/lib/game-memory.js';
import {createCollectorPreview} from '../collector-preview.mjs';
import {canonical,sha,normalizeCollectorRows,planCollectorUploads} from '../collector-codec.mjs';
import {readCollectorArchive} from '../collector-archive.mjs';
import {projectCollectorSnapshot} from '../collector-snapshot.mjs';
const flush=()=>new Promise(resolve=>setImmediate(resolve));
async function fixture(){
 const stateDir=await mkdtemp(join(tmpdir(),'jinbao-node-collector-'));let time=10000,mode='cloud',login='jc_'+'a'.repeat(64),view={game:'lol',match:'one',updatedAt:time};const requests=[];
 const memory=createGameMemory(stateDir);await memory.record(view,{kind:'purchase',time:'03:56',item:'残疫',champion:'安妮',who:'private-player',text:'private OCR'},'fixture');
 const fetchImpl=async(url,options)=>{
  const body=JSON.parse(options.body);requests.push({url,options,body});
  if(url.endsWith('/session')){
   if(body.action==='identity')return Response.json({collectorId:sha('verified-test-email')});
   if(body.action==='status')return Response.json({version:0,expiresAt:0});
   return Response.json({version:1,expiresAt:time+3600000,matchKey:body.matchKey});
  }
  if(url.endsWith('/grant'))return Response.json({producerToken:'producer.'+body.deviceId+'.'+'b'.repeat(43),expiresAt:time+10000});
  return Response.json({accepted:true,digest:sha(canonical(body))});
 };
 const options={enabled:true,stateDir,getView:()=>view,getMode:()=>mode,getToken:async()=>login,now:()=>time,fetchImpl};
 return {stateDir,memory,options,requests,setTime:v=>time=v,setMode:v=>mode=v,setLogin:v=>login=v,setView:v=>view=v,cleanup:()=>rm(stateDir,{recursive:true,force:true})};
}

test('disabled collector has no filesystem login or network side effects',async()=>{
 const collector=createCollectorPreview({getView:()=>assert.fail(),getToken:()=>assert.fail(),fetchImpl:()=>assert.fail()});
 assert.equal((await collector.tick()).state,'disabled');await collector.close();assert.equal((await collector.tick()).state,'stopped');
});

test('task binding exposes only a fresh registered device and match, never credentials',async()=>{
 const f=await fixture(),collector=createCollectorPreview(f.options);
 try{
  assert.equal(await collector.binding('lol','one'),null);await collector.tick();
  const binding=await collector.binding('lol','one');assert.equal(binding.matchKey,sha('lol:one'));
  assert.deepEqual(Object.keys(binding).sort(),['deviceId','game','match','matchKey']);
  f.setLogin('jc_'+'b'.repeat(64));assert.equal(await collector.binding('lol','one'),null);
  f.setLogin('jc_'+'a'.repeat(64));f.setMode('byok');assert.equal(await collector.binding('lol','one'),null);
 }finally{await collector.close();assert.equal(await collector.binding('lol','one'),null);await f.cleanup();}
});

test('registration without an upload receipt is not a task-ready binding',async()=>{
 const f=await fixture(),collector=createCollectorPreview({...f.options,fetchImpl:async(url,options)=>url.endsWith('/events')?Response.json({error:'unavailable'},{status:503}):f.options.fetchImpl(url,options)});
 try{assert.equal((await collector.tick()).state,'retry_wait');assert.equal(await collector.binding('lol','one'),null);}
 finally{await collector.close();await f.cleanup();}
});

test('actual game-memory archive uploads only normalized data and persists receipt cursor',async()=>{
 const f=await fixture();const collector=createCollectorPreview(f.options);
 try{
  assert.equal((await collector.tick()).state,'synced');assert.equal(f.requests.length,5);
  const [grant,upload]=f.requests.filter(r=>!r.url.endsWith('/session'));assert.equal(grant.body.matchKey,sha('lol:one'));assert.equal(upload.body.archive,grant.body.matchKey);
  assert.deepEqual(upload.body.events[0].details,{champion:'安妮',item:'残疫'});assert.ok(!JSON.stringify(upload.body).includes('private'));
  assert.equal(grant.options.redirect,'error');assert.equal(grant.options.headers.Authorization,'Bearer '+'jc_'+'a'.repeat(64));assert.match(upload.options.headers.Authorization,/^Bearer producer\./);
  const cursor=await readCollectorArchive({stateDir:f.stateDir,key:sha('lol:one'),account:sha('jc_'+'a'.repeat(64)),game:'lol',match:'one'});assert.equal(cursor.advancedBytes,0);
  f.setTime(12000);assert.equal((await collector.tick()).state,'idle');assert.equal(f.requests.length,5);
  await collector.close();const restarted=createCollectorPreview(f.options);assert.equal((await restarted.tick()).state,'idle');assert.equal(f.requests.length,5);await restarted.close();
 }finally{await collector.close();await f.cleanup();}
});

test('lost receipt retains cursor and reuses event IDs after backoff',async()=>{
 const f=await fixture();let fail=true;const sent=[];const collector=createCollectorPreview({...f.options,fetchImpl:async(url,options)=>{
  if(url.endsWith('/events')){sent.push(JSON.parse(options.body));if(fail)throw Error('private transport detail');}return f.options.fetchImpl(url,options);
 }});
 try{const first=await collector.tick();assert.equal(first.state,'retry_wait');assert.ok(!JSON.stringify(first).includes('private'));fail=false;f.setTime(first.retryAt);assert.equal((await collector.tick()).state,'synced');assert.deepEqual(sent[0],sent[1]);}finally{await collector.close();await f.cleanup();}
});

test('mismatched receipt blocks further requests without advancing cursor',async()=>{
 const f=await fixture();const collector=createCollectorPreview({...f.options,fetchImpl:async(url,options)=>url.endsWith('/events')?Response.json({accepted:true,digest:'bad'}):f.options.fetchImpl(url,options)});
 try{assert.equal((await collector.tick()).state,'blocked');assert.equal((await collector.tick()).state,'blocked');const batch=await readCollectorArchive({stateDir:f.stateDir,key:sha('lol:one'),account:sha('jc_'+'a'.repeat(64)),game:'lol',match:'one'});assert.ok(batch.advancedBytes>0);}finally{await collector.close();await f.cleanup();}
});

test('BYOK anonymous stale ended or waiting matches cannot upload',async()=>{
 const f=await fixture();const collector=createCollectorPreview(f.options);
 try{
  f.setMode('byok');assert.equal((await collector.tick()).state,'waiting');f.setMode('cloud');f.setLogin('trial');assert.equal((await collector.tick()).state,'waiting');f.setLogin('jc_'+'a'.repeat(64));
  for(const view of [{game:'lol',match:'waiting',updatedAt:10000},{game:'lol',match:'one',updatedAt:10000,ended:true},{game:'lol',match:'one',updatedAt:-200000}]){f.setView(view);assert.equal((await collector.tick()).state,'waiting');}
  assert.equal(f.requests.length,0);
 }finally{await collector.close();await f.cleanup();}
});

test('changing match while grant is pending aborts and never uploads stale data',async()=>{
 const f=await fixture();let entered;const ready=new Promise(resolve=>entered=resolve);let signal;
 const collector=createCollectorPreview({...f.options,fetchImpl:async(url,options)=>{signal=options.signal;entered();return new Promise((resolve,reject)=>options.signal.addEventListener('abort',()=>reject(Error('aborted')),{once:true}));}});
 try{const pending=collector.tick();await ready;assert.equal((await collector.tick()).state,'busy');f.setView({game:'lol',match:'two',updatedAt:10000});assert.equal((await collector.tick()).state,'switching');assert.ok(signal.aborted);assert.equal((await pending).state,'cancelled');assert.equal((await collector.tick()).state,'waiting');}finally{await collector.close();await f.cleanup();}
});

test('close aborts in-flight transport and waits before reporting stopped',async()=>{
 const f=await fixture();let entered;const ready=new Promise(resolve=>entered=resolve);
 const collector=createCollectorPreview({...f.options,fetchImpl:async(url,options)=>{entered();return new Promise((resolve,reject)=>options.signal.addEventListener('abort',()=>reject(Error('aborted')),{once:true}));}});
 try{const task=collector.tick();await ready;await collector.close();await task;assert.equal(collector.status().state,'stopped');assert.equal((await collector.tick()).state,'stopped');}finally{await collector.close();await f.cleanup();}
});

test('archive prefix changes or wrong match rows block even before uploading',async()=>{
 const f=await fixture();const collector=createCollectorPreview(f.options),file=join(f.stateDir,'game-memory',sha('lol:one')+'.jsonl');
 try{assert.equal((await collector.tick()).state,'synced');const previous=await readFile(file);const changed=Buffer.from(previous);changed[5]=changed[5]===97?98:97;await writeFile(file,changed);f.setTime(12000);assert.equal((await collector.tick()).state,'blocked');assert.equal(f.requests.length,5);}finally{await collector.close();await f.cleanup();}
 const g=await fixture();const other=createCollectorPreview(g.options);try{await writeFile(join(g.stateDir,'game-memory',sha('lol:one')+'.jsonl'),JSON.stringify({game:'lol',match:'other',event:{kind:'purchase',item:'item'}})+'\n');assert.equal((await other.tick()).state,'blocked');assert.equal(g.requests.length,0);}finally{await other.close();await g.cleanup();}
});

test('partial rows wait for newline and later append uses original byte offset',async()=>{
 const f=await fixture(),key=sha('lol:one'),account=sha('jc_'+'a'.repeat(64)),file=join(f.stateDir,'game-memory',key+'.jsonl');
 try{let batch=await readCollectorArchive({stateDir:f.stateDir,key,account,game:'lol',match:'one'});await batch.commit();const offset=(await readFile(file)).length;const row=JSON.stringify({game:'lol',match:'one',event:{kind:'purchase',item:'item'}});await appendFile(file,row);batch=await readCollectorArchive({stateDir:f.stateDir,key,account,game:'lol',match:'one'});assert.equal(batch.advancedBytes,0);await appendFile(file,'\n');batch=await readCollectorArchive({stateDir:f.stateDir,key,account,game:'lol',match:'one'});assert.equal(batch.rows[0].offset,offset);}finally{await f.cleanup();}
});

test('nested Chinese events are bounded by wire bytes; unconfirmed choices stay unknown',()=>{
 const row={kind:'chat_events',time:'03:00',events:Array.from({length:64},()=>({kind:'augment_offer',options:Array(6).fill('强'.repeat(20))}))};
 const normalized=normalizeCollectorRows([{row,offset:99}],sha('lol:one'));assert.equal(normalized.events.length,64);
 const packages=planCollectorUploads(sha('lol:one'),normalized.events);assert.ok(packages.length>1);assert.ok(packages.every(p=>Buffer.byteLength(canonical(p))<=30000));
 const skipped=normalizeCollectorRows([{row:{kind:'augment_picked',augment:'强化',source:'ocr-inferred'},offset:0}],sha('lol:one'));assert.equal(skipped.events.length,0);assert.equal(skipped.issues,1);
});

test('new events refresh an expiring grant; a 401 requires a fresh grant after backoff',async()=>{
 const f=await fixture();let rejectOnce=false,grants=0;
 const collector=createCollectorPreview({...f.options,fetchImpl:async(url,options)=>{
  if(url.endsWith('/grant'))grants++;
  if(url.endsWith('/events')&&rejectOnce){rejectOnce=false;return Response.json({error:'expired'},{status:401});}
  return f.options.fetchImpl(url,options);
 }});
 try{
  assert.equal((await collector.tick()).state,'synced');assert.equal(grants,1);
  f.setTime(18000);await f.memory.record({game:'lol',match:'one'},{kind:'purchase',item:'item-two'},'fixture');
  assert.equal((await collector.tick()).state,'synced');assert.equal(grants,2);
  f.setTime(20000);rejectOnce=true;await f.memory.record({game:'lol',match:'one'},{kind:'purchase',item:'item-three'},'fixture');
  const failed=await collector.tick();assert.equal(failed.state,'retry_wait');assert.equal(grants,2);
  f.setTime(failed.retryAt);assert.equal((await collector.tick()).state,'synced');assert.equal(grants,3);
 }finally{await collector.close();await f.cleanup();}
});

test('account change and switching to BYOK abort the previous upload',async()=>{
 for(const change of ['account','mode']){
  const f=await fixture();let entered;const ready=new Promise(resolve=>entered=resolve);let signal;
  const collector=createCollectorPreview({...f.options,fetchImpl:async(url,options)=>{signal=options.signal;entered();return new Promise((resolve,reject)=>signal.addEventListener('abort',()=>reject(Error('cancelled')),{once:true}));}});
  try{const pending=collector.tick();await ready;if(change==='account')f.setLogin('jc_'+'b'.repeat(64));else f.setMode('byok');assert.equal((await collector.tick()).state,'switching');await pending;assert.ok(signal.aborted);}finally{await collector.close();await f.cleanup();}
 }
});

test('rejected registration never requests a grant or uploads events',async()=>{
 const f=await fixture();const collector=createCollectorPreview({...f.options,fetchImpl:async(url,options)=>url.endsWith('/session')?Response.json({error:'denied'},{status:403}):assert.fail('unregistered upload')});
 try{assert.equal((await collector.tick()).state,'retry_wait');const batch=await readCollectorArchive({stateDir:f.stateDir,key:sha('lol:one'),account:sha('jc_'+'a'.repeat(64)),game:'lol',match:'one'});assert.ok(batch.advancedBytes>0);}finally{await collector.close();await f.cleanup();}
});

test('a new email login session reuses the same server identity device file',async()=>{
 const f=await fixture();const collector=createCollectorPreview(f.options);
 try{await collector.tick();const first=f.requests.find(r=>r.url.endsWith('/grant')).body.deviceId;f.setLogin('jc_'+'d'.repeat(64));f.setTime(12000);assert.equal((await collector.tick()).state,'synced');const grants=f.requests.filter(r=>r.url.endsWith('/grant'));assert.equal(grants.length,2);assert.equal(grants[1].body.deviceId,first);}finally{await collector.close();await f.cleanup();}
});

test('frequent state snapshots are scanned locally without delaying critical events by whole pages',async()=>{
 const f=await fixture(),file=join(f.stateDir,'game-memory',sha('lol:one')+'.jsonl');
 const state=JSON.stringify({game:'lol',match:'one',event:{kind:'state',me:{champion:'Annie'}}});
 await writeFile(file,Array(200).fill(state).join('\n')+'\n'+JSON.stringify({game:'lol',match:'one',event:{kind:'purchase',item:'item'}})+'\n');
 const collector=createCollectorPreview(f.options);
 try{const first=await collector.tick();assert.equal(first.requests,0);assert.equal(f.requests.length,0);f.setTime(12000);assert.equal((await collector.tick()).requests,0);f.setTime(14000);assert.equal((await collector.tick()).converted,1);assert.equal(f.requests.filter(r=>r.url.endsWith('/events')).length,1);}finally{await collector.close();await f.cleanup();}
});

test('snapshot alone registers and syncs without waiting for a purchase event',async()=>{
 const f=await fixture();await rm(join(f.stateDir,'game-memory',sha('lol:one')+'.jsonl'));
 await f.memory.snapshot({game:'lol',match:'one',at:10000,mode:'KIWI',me:{champion:'安妮',level:6,items:['残疫'],teamKills:3,enemyKills:2},ownedAugments:[{name:'珠光护手',source:'user-confirmed'}],chat:[{text:'private-chat'}]});
 const collector=createCollectorPreview(f.options);
 try{
  assert.equal((await collector.tick()).state,'synced');let contexts=f.requests.filter(r=>r.url.endsWith('/context'));assert.equal(contexts.length,1);assert.ok(!JSON.stringify(contexts[0].body).includes('private'));
  assert.equal(contexts[0].body.packet.current_match_state.game_time_seconds,undefined);assert.deepEqual(contexts[0].body.packet.current_match_state.team_score,{ally:3,enemy:2});
  f.setTime(12000);assert.equal((await collector.tick()).state,'idle');assert.equal(f.requests.filter(r=>r.url.endsWith('/context')).length,1);
  await f.memory.snapshot({game:'lol',match:'one',at:10000,mode:'KIWI',me:{champion:'安妮',level:7,items:['残疫','中娅沙漏']}});f.setTime(14000);
  assert.equal((await collector.tick()).state,'synced');contexts=f.requests.filter(r=>r.url.endsWith('/context'));assert.equal(contexts.length,2);assert.ok(contexts[1].body.packet.current_match_state.revision>contexts[0].body.packet.current_match_state.revision);assert.equal(contexts[1].body.packet.current_match_state.captured_at_ms,10000);
 }finally{await collector.close();await f.cleanup();}
});

test('projection separates assumed augments and excludes private fields',()=>{
 const result=projectCollectorSnapshot({game:'lol',match:'one',at:10000,gameSeconds:234,me:{champion:'安妮',playerName:'private-player',api_key:'private-key',items:[{name:'残疫',description:'private-desc'}],spells:[{name:'闪现',ready:true,cooldown:0,private:'secret'}]},ownedAugments:[{name:'已确认',selection_status:'observed'},{name:'倒计时',selection_status:'default_confirmed'},{name:'推测',source:'ocr-inferred'}],offers:[{name:'候选甲'}],broadcasts:['private-broadcast']},{game:'lol',match:'one',now:10000});
 const state=result.packet.current_match_state;assert.deepEqual(state.owned_augments,['已确认']);assert.deepEqual(state.assumed_augments,['倒计时','推测']);assert.deepEqual(state.offers,['候选甲']);assert.ok(!JSON.stringify(result.packet).includes('private'));assert.ok(!JSON.stringify(result.packet).includes('secret'));
});

test('stale snapshot cannot be made fresh by a new upload poll',async()=>{
 const f=await fixture();await rm(join(f.stateDir,'game-memory',sha('lol:one')+'.jsonl'));await f.memory.snapshot({game:'lol',match:'one',at:131000,gameplayAt:10000,me:{champion:'安妮'}});f.setTime(131000);f.setView({game:'lol',match:'one',updatedAt:131000});const collector=createCollectorPreview(f.options);
 try{assert.equal((await collector.tick()).state,'waiting');assert.equal(f.requests.length,0);}finally{await collector.close();await f.cleanup();}
});

test('wrong snapshot receipt blocks and a cross-match snapshot never reaches network',async()=>{
 const f=await fixture();await f.memory.snapshot({game:'lol',match:'one',at:10000,me:{champion:'安妮'}});const collector=createCollectorPreview({...f.options,fetchImpl:async(url,options)=>url.endsWith('/context')?Response.json({accepted:true,digest:'bad'}):f.options.fetchImpl(url,options)});
 try{assert.equal((await collector.tick()).state,'blocked');assert.equal(f.requests.filter(r=>r.url.endsWith('/events')).length,0);}finally{await collector.close();await f.cleanup();}
 assert.throws(()=>projectCollectorSnapshot({game:'lol',match:'other',at:10000},{game:'lol',match:'one',now:10000}));
});

test('snapshot transport is aborted on round change without sending old events',async()=>{
 const f=await fixture();await f.memory.snapshot({game:'lol',match:'one',at:10000,me:{champion:'安妮'}});let entered;const ready=new Promise(resolve=>entered=resolve);let signal;
 const collector=createCollectorPreview({...f.options,fetchImpl:async(url,options)=>{if(!url.endsWith('/context'))return f.options.fetchImpl(url,options);signal=options.signal;entered();return new Promise((resolve,reject)=>signal.addEventListener('abort',()=>reject(Error('cancelled')),{once:true}));}});
 try{const task=collector.tick();await ready;f.setView({game:'lol',match:'two',updatedAt:10000});assert.equal((await collector.tick()).state,'switching');await task;assert.ok(signal.aborted);assert.equal(f.requests.filter(r=>r.url.endsWith('/events')).length,0);}finally{await collector.close();await f.cleanup();}
});
