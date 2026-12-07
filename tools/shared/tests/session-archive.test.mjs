import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,mkdir,writeFile,readFile,stat,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {archiveSession,archiveCompletedSessions} from '../session-archive.mjs';

async function fixture(){
  const root=await mkdtemp(join(tmpdir(),'jinbao-archive-'));
  const stateDir=join(root,'state');await mkdir(join(stateDir,'logs'),{recursive:true});
  const start=Date.now()-60_000;
  const liveName=`lol-live-${start}.jsonl`;
  const rows=[
    {game:'lol',t:start,kind:'game_start',me:{champion:'安妮'}},
    {game:'lol',t:start+1000,kind:'state',mode:'KIWI',me:{champion:'安妮',riotId:'我#1'}},
    {game:'lol',t:start+2000,kind:'event',name:'ChampionKill',killer:'敌方#1',victim:'我#1'},
    {game:'lol',t:start+3000,kind:'augment_offer',roll:1,options:[{name:'甲',slot:0}]},
    {game:'lol',t:start+4000,kind:'augment_picked',who:'self',augment:'甲',roll:1},
    {game:'lol',t:start+5000,kind:'event',name:'GameEnd',Result:'Win'},
  ];
  await writeFile(join(stateDir,'logs',liveName),rows.map(r=>JSON.stringify(r)).join('\n')+'\n','utf8');
  await writeFile(join(stateDir,'logs','coach_broadcasts.jsonl'),JSON.stringify({at:start+1500,kind:'equipment-advice',broadcast:'下一件成装：卢登的回声。'})+'\n','utf8');
  const scope='lol:'+liveName+'#1';
  await writeFile(join(stateDir,'logs','speech.jsonl'),[JSON.stringify({at:start+1600,scope,event:'queued',id:'x',spoken:'下一件成装：卢登的回声。'}),JSON.stringify({at:start+1700,scope,event:'started',id:'x',spoken:'下一件成装：卢登的回声。'})].join('\n')+'\n','utf8');
  await writeFile(join(stateDir,'logs','agent-activity.jsonl'),JSON.stringify({at:start+1800,kind:'task_started',topic:'equipment'})+'\n','utf8');
  const framesRoot=join(root,'frames');
  await mkdir(join(framesRoot,'20261206-000000-000'),{recursive:true});
  await writeFile(join(framesRoot,'20261206-000000-000','panel.jpg'),Buffer.from([0xff,0xd8,0xff,0xd9]));
  await writeFile(join(framesRoot,'20261206-000000-000','meta.json'),'{"names":["甲"]}','utf8');
  const destRoot=join(root,'archive');
  return {root,stateDir,liveName,start,destRoot,framesRoot};
}

test('归档一局：原始日志压缩、截图限 2 张、回放数据与清单生成，且幂等', async t=>{
  const f=await fixture();
  const oldEnv=process.env.JINBAO_FRAMES_DIR;
  process.env.JINBAO_FRAMES_DIR=f.framesRoot;
  t.after(async()=>{
    if(oldEnv===undefined)delete process.env.JINBAO_FRAMES_DIR;else process.env.JINBAO_FRAMES_DIR=oldEnv;
    await rm(f.root,{recursive:true,force:true,maxRetries:5});
  });
  const result=await archiveSession({stateDir:f.stateDir,matchFile:f.liveName,destRoot:f.destRoot});
  assert.equal(result.skipped,false);
  const dir=result.dir;
  assert.ok((await stat(join(dir,'logs',f.liveName+'.gz'))).size>0,'raw live log must be archived');
  const replay=JSON.parse(await readFile(join(dir,'replay.json'),'utf8'));
  assert.equal(replay.champion,'安妮');
  assert.ok(replay.events.some(row=>row.kind==='augment_picked'));
  assert.equal(replay.broadcasts.length,1);
  assert.equal(replay.speech.length,2);
  assert.equal(replay.screenshots.length,1);
  assert.ok((await stat(join(dir,'screenshots',replay.screenshots[0].panel))).size>0);
  const manifest=JSON.parse(await readFile(join(f.destRoot,'manifest.json'),'utf8'));
  assert.equal(manifest.sessions.length,1);
  // 再次归档同一局应跳过
  const again=await archiveSession({stateDir:f.stateDir,matchFile:f.liveName,destRoot:f.destRoot});
  assert.equal(again.skipped,true);
});

test('扫描补档只处理已结束且未归档的对局', async t=>{
  const f=await fixture();
  t.after(async()=>{await rm(f.root,{recursive:true,force:true,maxRetries:5})});
  const oldEnv=process.env.JINBAO_FRAMES_DIR;
  process.env.JINBAO_FRAMES_DIR=f.framesRoot;
  t.after(()=>{if(oldEnv===undefined)delete process.env.JINBAO_FRAMES_DIR;else process.env.JINBAO_FRAMES_DIR=oldEnv});
  const first=await archiveCompletedSessions({stateDir:f.stateDir,destRoot:f.destRoot});
  assert.equal(first.filter(item=>!item.skipped&&!item.error).length,1);
  const second=await archiveCompletedSessions({stateDir:f.stateDir,destRoot:f.destRoot});
  assert.equal(second.length,0,'已归档的对局不应重复扫描');
});
