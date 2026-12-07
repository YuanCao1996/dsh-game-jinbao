// 对局归档：每局结束后把原始日志、抽样截图、可回放的事件/播报/语音记录收进本机测试库。
// 目标：对局越多，回归样例越多，但截图只抽样（避免几十 GB），日志压缩保留（几 MB/局）。
import {readFile,writeFile,mkdir,readdir,stat,copyFile} from 'node:fs/promises';
import {gzipSync} from 'node:zlib';
import {basename,join} from 'node:path';

export const DEFAULT_ARCHIVE_ROOT='D:/JinbaoData/test-sessions';
const SHARED_LOGS=['speech.jsonl','coach_broadcasts.jsonl','coach-timeline.jsonl','overlay-page.jsonl','overlay-messages.jsonl','overlay-mode.jsonl','overlay-ui.jsonl','overlay-pointer.jsonl','agent-activity.jsonl'];
const REPLAY_SKIP_KINDS=new Set(['state','augment_capture_status']);
const KEEP_CHAT_EVENTS=true;

const exists=async path=>{try{await stat(path);return true}catch{return false}};
const readJson=async path=>{try{return JSON.parse(await readFile(path,'utf8'))}catch{return null}};
const fileStamp=name=>Number(String(name).match(/lol-live-(\d+)\./)?.[1]||0);
async function readRows(path){try{return (await readFile(path,'utf8')).split('\n').filter(Boolean).map(line=>{try{return JSON.parse(line)}catch{return null}}).filter(Boolean)}catch{return[]}}
const rowAt=row=>Number(row?.t??row?.at)||0;

// 选出某局期间的截图（按目录 mtime），最多 N 张，优先有 panel.jpg 的。
async function pickScreenshots({framesRoot,start,end,limit}){
  if(!framesRoot)return [];
  const out=[];
  try{
    const entries=await readdir(framesRoot,{withFileTypes:true});
    const dirs=[];
    for(const entry of entries){
      if(!entry.isDirectory())continue;
      const full=join(framesRoot,entry.name);
      const info=await stat(full).catch(()=>null);
      if(!info)continue;
      const at=info.mtimeMs;
      if(at<start-10*60_000||at>end+5*60_000)continue;
      dirs.push({name:entry.name,full,at});
    }
    dirs.sort((a,b)=>a.at-b.at);
    for(const dir of dirs){
      if(out.length>=limit)break;
      const panel=join(dir.full,'panel.jpg');
      if(!await exists(panel))continue;
      out.push({dir:dir.name,panel,meta:join(dir.full,'meta.json')});
    }
  }catch{}
  return out;
}

export async function archiveSession({stateDir,matchFile,destRoot=DEFAULT_ARCHIVE_ROOT,screenshotLimit=2,force=false}={}){
  if(!stateDir||!matchFile)throw new Error('stateDir and matchFile are required');
  const logsDir=join(stateDir,'logs');
  const livePath=join(logsDir,basename(matchFile));
  if(!await exists(livePath))throw new Error('live log not found: '+livePath);
  const rows=await readRows(livePath);
  if(!rows.length)throw new Error('empty live log: '+livePath);
  const start=fileStamp(matchFile)||rowAt(rows[0]);
  const endRow=[...rows].reverse().find(row=>row.kind==='event'&&String(row.name||row.EventName)==='GameEnd');
  const end=endRow?rowAt(endRow):rowAt(rows.at(-1));
  const stateRow=rows.find(row=>row.kind==='state'&&row.me?.champion)||{};
  const champion=stateRow.me?.champion||'';
  const mode=stateRow.mode||'';
  const result=(()=>{const r=endRow?.Result||endRow?.result;return r==='Win'?'win':r==='Lose'?'lose':''})();
  const matchId=basename(matchFile,'.jsonl');
  const dir=join(destRoot,matchId);
  const markerPath=join(dir,'archived.json');
  const previous=await readJson(markerPath);
  if(previous&&!force&&previous.status==='complete'&&previous.end>=end)return {skipped:true,matchId,dir};
  await mkdir(join(dir,'logs'),{recursive:true});
  await mkdir(join(dir,'screenshots'),{recursive:true});
  const gz=async(name,content)=>{
    if(!content)return false;
    await writeFile(join(dir,'logs',name+'.gz'),gzipSync(Buffer.from(content,'utf8'),{level:9}));
    return true;
  };
  // 1) 原始对局日志全量保留（gzip）
  await gz(basename(livePath),await readFile(livePath,'utf8'));
  // 2) 共享日志按本局窗口过滤后保留（只留相关记录，避免每局复制整份大文件）
  const scope='lol:'+basename(livePath)+'#1';
  let sharedCount=0;
  for(const name of SHARED_LOGS){
    const path=join(logsDir,name);
    if(!await exists(path))continue;
    const list=(await readRows(path)).filter(row=>{
      const at=rowAt(row);
      if(!at||at<start-5*60_000||at>end+2*60_000)return false;
      if(name==='speech.jsonl')return row.scope===scope;
      return true;
    });
    if(!list.length)continue;
    sharedCount+=list.length;
    await gz(name,list.map(row=>JSON.stringify(row)).join('\n')+'\n');
  }
  // 3) 截图抽样（默认每局 2 张）
  const shots=await pickScreenshots({framesRoot:process.env.JINBAO_FRAMES_DIR??'D:/JinbaoData/augment-frames',start,end,limit:screenshotLimit});
  const savedShots=[];
  for(const shot of shots){
    const target=join(dir,'screenshots',shot.dir+'-panel.jpg');
    await copyFile(shot.panel,target).catch(()=>null);
    if(await exists(shot.meta))await copyFile(shot.meta,join(dir,'screenshots',shot.dir+'-meta.json')).catch(()=>null);
    savedShots.push({dir:shot.dir,panel:basename(target)});
  }
  // 4) 可回放的“模拟接口”记录：模型输入侧事件 + 模型输出播报 + 语音流水
  const replayEvents=rows.filter(row=>{
    if(!row||REPLAY_SKIP_KINDS.has(String(row.kind)))return false;
    if(String(row.kind)==='chat'&&!KEEP_CHAT_EVENTS)return false;
    return true;
  });
  const broadcasts=(await readRows(join(logsDir,'coach_broadcasts.jsonl'))).filter(row=>{const at=rowAt(row);return at>=start&&at<=end+60_000});
  const speech=(await readRows(join(logsDir,'speech.jsonl'))).filter(row=>row.scope===scope);
  const activity=(await readRows(join(logsDir,'agent-activity.jsonl'))).filter(row=>{const at=rowAt(row);return at>=start&&at<=end+60_000});
  const replay={version:1,matchId,source:basename(livePath),start,end,champion,mode,result,
    events:replayEvents,broadcasts,speech,activity,screenshots:savedShots};
  await writeFile(join(dir,'replay.json'),JSON.stringify(replay),'utf8');
  const marker={status:'complete',matchId,source:basename(livePath),start,end,champion,mode,result,
    archivedAt:Date.now(),stats:{events:replayEvents.length,broadcasts:broadcasts.length,speech:speech.length,activity:activity.length,screenshots:savedShots.length,sharedRows:sharedCount}};
  await writeFile(markerPath,JSON.stringify(marker,null,2),'utf8');
  // 5) 更新总清单
  const manifestPath=join(destRoot,'manifest.json');
  const manifest=(await readJson(manifestPath))??{version:1,sessions:[]};
  manifest.sessions=(manifest.sessions??[]).filter(item=>item.matchId!==matchId);
  manifest.sessions.push({matchId,start,end,champion,mode,result,dir,stats:marker.stats});
  manifest.sessions.sort((a,b)=>b.start-a.start);
  manifest.updatedAt=Date.now();
  await writeFile(manifestPath,JSON.stringify(manifest,null,2),'utf8');
  return {skipped:false,matchId,dir,stats:marker.stats};
}

// 扫描状态目录里已经打完的对局，把还没归档的补进去。CLI 和自测都走这里。
export async function archiveCompletedSessions({stateDir=process.env.JINBAO_STATE_DIR??'C:/Users/Administrator/.jinbao-cloud-preview',destRoot=DEFAULT_ARCHIVE_ROOT,limit=0,since=0}={}){
  const logsDir=join(stateDir,'logs');
  const files=(await readdir(logsDir)).filter(name=>/^lol-live-\d+\.jsonl$/.test(name));
  files.sort((a,b)=>fileStamp(b)-fileStamp(a));
  const manifest=(await readJson(join(destRoot,'manifest.json')))??{sessions:[]};
  const done=new Set((manifest.sessions??[]).map(item=>item.matchId));
  const results=[];
  for(const name of files){
    if(limit&&results.filter(item=>!item.skipped).length>=limit)break;
    if(since&&fileStamp(name)<since)continue;
    if(done.has(basename(name,'.jsonl')))continue;
    const path=join(logsDir,name);
    const rows=await readRows(path);
    const finished=rows.some(row=>row.kind==='event'&&String(row.name||row.EventName)==='GameEnd')
      ||rows.some(row=>row.kind==='phase'&&['PreEndOfGame','EndOfGame','Lobby'].includes(String(row.phase)));
    if(!finished)continue;
    try{results.push(await archiveSession({stateDir,matchFile:name,destRoot}))}catch(error){results.push({skipped:false,error:String(error?.message??error),matchFile:name})}
  }
  return results;
}
