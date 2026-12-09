import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,readFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createOverlayService} from '../overlay-state.mjs';

// 快通道：整份 overlay-state 之外，单独把智能体动态写成一个约 1KB 的小文件，
// 悬浮窗用 50ms 定时器读它，正文草稿的可见延迟不再受扫描周期限制。
test('agent activity fast channel publishes a small snapshot without waiting for the state scan',async t=>{
 const dir=await mkdtemp(join(tmpdir(),'jinbao-fast-activity-'));
 t.after(()=>rm(dir,{recursive:true,force:true}));
 let revision=1;
 const rows=[{id:'fast-1',task:'fast-1',topic:'主动提醒',clock:'08:32',label:'我先看下',phase:'running'}];
 const activity={
  snapshot:()=>({supported:true,enabled:true,instanceId:'fast-instance',revision,rows}),
  revision:()=>revision,
 };
 const service=await createOverlayService({stateDir:dir,pollMs:100000,search:async()=>({results:[]}),activity});
 t.after(()=>service.close());
 const file=join(dir,'overlay-activity.json');
 const waitFor=async predicate=>{
  const deadline=Date.now()+1500;
  while(Date.now()<deadline){
   try{const payload=JSON.parse(await readFile(file,'utf8'));if(predicate(payload))return payload;}catch{}
   await new Promise(resolve=>setTimeout(resolve,20));
  }
  return null;
 };
 const first=await waitFor(payload=>payload?.rows?.[0]?.id==='fast-1');
 assert.ok(first,'快通道文件应在一秒内出现');
 assert.equal(first.enabled,true);
 assert.equal(first.rev,1,'快照带单调修订号');
 assert.equal(first.rows[0].phase,'running');
 assert.ok(JSON.stringify(first).length<4096,'快通道只写动态行，不复制整份状态');
 rows[0].label='我先看下这局的出装';rows[0].phase='draft';rows[0].text='对面 AP 多，先出负极斗篷。';revision=2;
 const second=await waitFor(payload=>payload?.rev===2&&payload?.rows?.[0]?.phase==='draft');
 assert.ok(second,'动态更新后快通道应重新发布');
 assert.match(String(second.rows[0].text),/负极斗篷/);
 assert.equal(second.rev,2);
});
