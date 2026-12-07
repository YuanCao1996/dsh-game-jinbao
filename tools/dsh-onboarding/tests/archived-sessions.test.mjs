import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {initialOverlayState,applyOverlayEvent} from '../overlay-state.mjs';

// 归档目录在本机（不随代码库提交）；没有归档时整组跳过，不阻塞其他环境。
const ROOT=process.env.JINBAO_SESSION_ARCHIVE??'D:/JinbaoData/test-sessions';

async function manifest(){
  try{return JSON.parse(await readFile(join(ROOT,'manifest.json'),'utf8'))}catch{return null}
}

test('本机对局归档：结构完整，回放同一时间戳的旧重复事件只留一条',async t=>{
  const m=await manifest();
  if(!m?.sessions?.length){t.skip('本机暂无对局归档');return}
  const sessions=m.sessions.slice(0,10);
  for(const session of sessions){
    const replay=JSON.parse(await readFile(join(ROOT,session.matchId,'replay.json'),'utf8'));
    assert.ok(replay.version===1, 'replay version');
    assert.ok(replay.events?.length>0,'events archived');
    assert.ok(replay.start>0&&replay.end>=replay.start,'time window');
    assert.ok((replay.screenshots??[]).length<=2,'截图按局最多 2 张');
    // 旧版本存在“同一毫秒的播报事件被应用两次”的日志；现行代码回放应只剩一条。
    const groups=new Map();
    for(const row of replay.broadcasts??[]){
      const at=typeof row.at==='string'?Date.parse(row.at):Number(row.at);
      if(!Number.isFinite(at))continue;
      const key=String(at);groups.set(key,[...(groups.get(key)??[]),row]);
    }
    for(const [,rows] of groups){
      if(rows.length<2)continue;
      const state=initialOverlayState();
      const at=typeof rows[0].at==='string'?Date.parse(rows[0].at):Number(rows[0].at);
      Object.assign(state,{game:'lol',match:'archived',matchStartedAt:at-10_000,at:at-10_000});
      for(const row of rows){
        applyOverlayEvent(state,{...row,game:'lol',match:'archived',at:Number(row.at)||Date.parse(row.at)},'archived');
      }
      const sameAt=(state.broadcasts??[]).filter(item=>Number(item.at)===at);
      assert.equal(sameAt.length,1,'同一时间的重复播报事件只能保留一条');
    }
  }
});
