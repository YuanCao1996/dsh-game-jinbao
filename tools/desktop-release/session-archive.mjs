#!/usr/bin/env node
// 对局归档 CLI：
//   node tools/desktop-release/session-archive.mjs                 # 补齐所有已打完但未归档的对局
//   node tools/desktop-release/session-archive.mjs --since=2026-12-06
//   node tools/desktop-release/session-archive.mjs --match=lol-live-1796545016511.jsonl
import {archiveCompletedSessions,archiveSession,DEFAULT_ARCHIVE_ROOT} from '../shared/session-archive.mjs';

const args=process.argv.slice(2);
const option=(name,fallback)=>{
  const hit=args.find(arg=>arg===`--${name}`||arg.startsWith(`--${name}=`));
  if(!hit)return fallback;
  if(hit===`--${name}`)return true;
  return hit.slice(name.length+3);
};
const stateDir=option('state-dir',process.env.JINBAO_STATE_DIR??'C:/Users/Administrator/.jinbao-cloud-preview');
const destRoot=option('dest',process.env.JINBAO_SESSION_ARCHIVE??DEFAULT_ARCHIVE_ROOT);
const matchFile=option('match','');
const sinceRaw=option('since','');
const since=sinceRaw?Date.parse(String(sinceRaw).includes('T')?sinceRaw:String(sinceRaw)+'T00:00:00+08:00'):0;
try{
  if(matchFile){
    const result=await archiveSession({stateDir,matchFile:String(matchFile),destRoot});
    console.log(JSON.stringify({mode:'single',result},null,2));
  }else{
    const results=await archiveCompletedSessions({stateDir,destRoot,since:Number.isFinite(since)?since:0});
    console.log(JSON.stringify({mode:'scan',archived:results.filter(item=>!item.skipped&&!item.error).length,skipped:results.filter(item=>item.skipped).length,errors:results.filter(item=>item.error).length,results},null,2));
  }
}catch(error){
  console.error('session archive failed: '+String(error?.message??error));
  process.exit(1);
}
