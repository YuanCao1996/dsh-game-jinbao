import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createSetupServer} from '../server.mjs';

test('悬浮窗宽度：默认 260、允许拖到 220、低于 220 拒绝',async t=>{
 const stateDir=await mkdtemp(join(tmpdir(),'jinbao-display-width-'));
 const credentials={resolve:async()=>undefined,set:async()=>{},unset:async()=>{}};
 const setup=await createSetupServer({credentials,stateDir,port:0,fetchImpl:async()=>Response.json({})});
 t.after(async()=>{await setup.close();await rm(stateDir,{recursive:true,force:true,maxRetries:3})});
 const [base,nonce]=setup.url.split('/#');
 const headers={'X-Jinbao-Setup':nonce,'Content-Type':'application/json'};
 const fallback=await (await fetch(base+'/api/display',{headers})).json();
 assert.equal(fallback.width,260,'默认窄条宽度应为 260');
 const narrowed=await (await fetch(base+'/api/display',{method:'POST',headers,body:JSON.stringify({width:220})})).json();
 assert.equal(narrowed.width,220,'应允许拖到 220');
 const rejected=await fetch(base+'/api/display',{method:'POST',headers,body:JSON.stringify({width:200})});
 assert.equal(rejected.status,400,'低于 220 应拒绝');
});
