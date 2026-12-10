import {mkdir,readFile,writeFile,rename,unlink,appendFile,stat} from 'node:fs/promises';
import {join} from 'node:path';
import {randomUUID} from 'node:crypto';
import {setTimeout as sleep} from 'node:timers/promises';

const tools={get_current_match_state:'呃我瞅下对局',get_lineup_context:'我瞄下阵容',get_recent_match_events:'我翻下刚才',query_match_events:'我翻翻本局记录',query_current_match_events:'我翻翻本局记录',search_local_knowledge:'我查下资料',site_query:'我查下资料',search_game_guides:'我上网找找',web_search:'我上网找找',web_fetch:'我读下原文',inspect_latest_screen:'我瞅瞅画面',get_user_memory:'我想想你的习惯',manage_user_memory:'我记下你的偏好',set_observation_plan:'我调下观察'};
const topics={chat:'陪你聊',equipment:'我看出装',advice:'我提醒你',learn:'我记点经验',praise:'我夸你两句'};
const clock=value=>Number.isFinite(value)?String(Math.floor(value/60)).padStart(2,'0')+':'+String(Math.floor(value%60)).padStart(2,'0'):'等你开局';
const safeId=value=>typeof value==='string'&&/^[a-zA-Z0-9_-]{1,80}$/.test(value);
export function sanitizeActivityText(value,sensitive=[]){
 let text=String(value??'').slice(0,6000).replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g,'');
 text=text.replace(/(?:https?:\/\/|(?:[a-zA-Z]:[\\/])|(?:\/(?:home|Users|var|etc|opt|tmp)\/))[^\s，。！？；<>]*/g,'[地址已隐藏]')
  .replace(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi,'[邮箱已隐藏]')
  .replace(/\b(?:sk[-_]|j[cdwp]_)[a-zA-Z0-9_-]+/g,'[凭据已隐藏]')
  .replace(/\b(?:bearer\s+|(?:api[_ -]?key|authorization|token|secret|password)\s*[:=]\s*)[^\s，。；]+/gi,'[凭据已隐藏]')
  .replace(/\b(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?\b/g,'[地址已隐藏]');
 for(const name of [...new Set(sensitive)].filter(v=>typeof v==='string'&&v.length>=2).sort((a,b)=>b.length-a.length))text=text.split(name).join('[玩家已隐藏]');
 return text.length>900?'…'+text.slice(-899):text;
}

const LOG_MAX_BYTES=4*1024*1024;
export async function createAgentActivity({stateDir,getView=()=>null,now=Date.now}={}){
 const instanceId=randomUUID();
 const path=join(stateDir,'agent-activity-settings.json');let enabled=false,revision=0,scope='',rows=[],tasks=new Map(),writes=Promise.resolve(),closed=false;
 // 面板每次只显示一行，但排查问题需要整局的步骤时间线。这里把每一行
 // 以 JSONL 追加到 logs/agent-activity.jsonl：批量写、串行落盘、绝不抛错，
 // 也不写 row.text（草稿正文可能含玩家原话），只写展示用的字段。
 const logPath=join(stateDir,'logs','agent-activity.jsonl');
 let logQueue=[],logTimer=null,logWrites=Promise.resolve();
 const flushLog=()=>{
  if(!logQueue.length)return logWrites;
  const payload=logQueue.join('');logQueue=[];
  logWrites=logWrites.then(async()=>{
   try{
    await mkdir(join(stateDir,'logs'),{recursive:true});
    try{const info=await stat(logPath);if(info.size+Buffer.byteLength(payload)>LOG_MAX_BYTES)await rename(logPath,logPath+'.1').catch(()=>{});}catch{}
    await appendFile(logPath,payload,{mode:0o600});
   }catch{}
  });
  return logWrites;
 };
 const appendLog=entry=>{
  if(closed)return;
  logQueue.push(JSON.stringify({schema:1,...entry})+'\n');
  if(logQueue.length>=24){if(logTimer){clearTimeout(logTimer);logTimer=null;}void flushLog();return;}
  if(!logTimer){logTimer=setTimeout(()=>{logTimer=null;void flushLog();},500);if(typeof logTimer.unref==='function')logTimer.unref();}
 };
 try{const bytes=await readFile(path);if(bytes.length<=1024)enabled=JSON.parse(bytes).enabled===true;}catch{}
 function row(id,task,label,phase,extra={},logKind='row'){
  let entry=rows.find(value=>value.id===id);
  if(entry){const updates={label,phase,...extra};if(Object.entries(updates).every(([key,value])=>entry[key]===value))return;Object.assign(entry,updates);}
  else{entry={id,task:task.id,topic:topics[task.topic]??'智能体',clock:task.clock,label,phase,at:Number(now()),...extra};rows.push(entry);}
  rows=rows.slice(-40);revision++;
  appendLog({at:Number(now()),kind:logKind,scope,game:scope.split(':')[0],match:scope.slice(scope.indexOf(':')+1),
   id:entry.id,task:entry.task,topic:entry.topic,clock:entry.clock,label:entry.label,phase:entry.phase,
   ...(entry.elapsedMs!=null?{elapsedMs:entry.elapsedMs}:{}),...(entry.text?{hasText:true}:{}),
   ...(Number.isFinite(entry.status)?{status:entry.status}:{}),revision});
 }
 const allowed=request=>{const view=getView();return !view||((view.game||'lol')===request.game&&(view.match||'waiting')===request.match);};
 const api={
  // 记点经验等一次性事件：直接写一行，不参与任务生命周期。
  note({task='learn',label='',clock='',topic='learn'}={}){
   if(closed)return false;
   const text=sanitizeActivityText(label);
   if(!String(text).trim())return false;
   row('note-'+randomUUID(),{id:task,topic,clock},text,'done',{at:Number(now())},'note');
   return true;
  },
  isEnabled:()=>enabled&&!closed,
  // 单调递增的内部修订号：悬浮窗快通道用它判断“这份快照是不是比整份状态文件更新”。
  revision:()=>revision,
  status:()=>({supported:true,enabled}),
  async setEnabled(value){
   if(typeof value!=='boolean')throw Object.assign(Error('Invalid activity setting'),{status:400});
   const task=writes.catch(()=>{}).then(async()=>{
    await mkdir(stateDir,{recursive:true});const temporary=path+'.'+randomUUID()+'.tmp';
    try{await writeFile(temporary,JSON.stringify({enabled:value}),{mode:0o600});for(let attempt=0;;attempt++){try{await rename(temporary,path);break;}catch(error){if(attempt>=4||!['EPERM','EACCES','EBUSY'].includes(error.code))throw error;await sleep(20*(attempt+1));}}}finally{await unlink(temporary).catch(()=>{});}
    enabled=value;rows=[];tasks.clear();scope='';revision++;appendLog({at:Number(now()),kind:'enabled',enabled:value,revision});
   });writes=task;await task;return api.status();
  },
  accept(event){
   if(!enabled||closed||!event||!safeId(event.requestId)||!['lol','wzry','generic'].includes(event.game)||typeof event.match!=='string'||!allowed(event))return;
   const key=event.game+':'+event.match;if(scope!==key){scope=key;rows=[];tasks.clear();revision++;appendLog({at:Number(now()),kind:'scope',scope:key,game:event.game,match:event.match,revision});}
   // 完成后的思考行只多留 1.2 秒给玩家读完；过期即清，避免顶住后续任务。
   const stamp=Number(now());
   if(rows.some(entry=>entry.phase==='thinking'&&Number.isFinite(entry.holdUntil)&&entry.holdUntil<=stamp))
    rows=rows.filter(entry=>!(entry.phase==='thinking'&&Number.isFinite(entry.holdUntil)&&entry.holdUntil<=stamp));
   let task=tasks.get(event.requestId);
   // Only the local router may open a display task. A delayed remote event
   // cannot recreate a terminal task after its bounded cache entry was evicted.
   if(!task){if(!['task_queued','task_started'].includes(event.event))return;const view=getView();task={id:event.requestId,topic:event.topic,clock:view?.gameTime??clock(view?.gameSeconds),at:now(),draft:'',thinking:'',thinkingAt:0,seq:{},tools:0};tasks.set(task.id,task);if(tasks.size>8){const oldest=tasks.keys().next().value;tasks.delete(oldest);rows=rows.filter(entry=>entry.task!==oldest);revision++;}if(rows.some(entry=>entry.phase==='thinking')){rows=rows.filter(entry=>entry.phase!=='thinking');revision++;}}
   if(task.terminal)return;
   const current=getView();task.clock=current?.gameTime??clock(current?.gameSeconds);
   if(Number.isSafeInteger(event.seq)){
    const channel=event.channel??'control';if(event.seq<=(task.seq[channel]??0))return;task.seq[channel]=event.seq;
   }
   const type=event.event,id=task.id;
   if(type==='task_queued')row(id,task,'排队中，稍等','queued');
   else if(type==='task_waiting_handoff')row(id,task,'稍等，前一句还没说完','queued');
   else if(type==='task_started')row(id,task,'呃，我看下这局','running');
   else if(type==='cancellation_wait')row(id,task,'先接你这个问题','queued');
   else if(type==='tool_start'){
    const index=Number.isSafeInteger(event.index)?event.index:++task.tools;task.lastTool=index;
    row(id+':tool:'+index,task,tools[event.name]??'我翻下资料','running');
   }else if(type==='tool_end'){
    const index=Number.isSafeInteger(event.index)?event.index:task.lastTool;
    if(index!=null)row(id+':tool:'+index,task,tools[event.name]??'我翻下资料',event.success===false?'unavailable':'done',{elapsedMs:Number.isFinite(event.elapsed_ms)?Math.max(0,Math.min(300000,event.elapsed_ms)):null});
   }else if(type==='web_search_result'){
    const empty=['no_usable_results','rss_no_usable_results'].includes(event.reason);
    const label=event.status==='ok'?'嘿嘿，找到了':empty?'啊这，没查到这模式':event.reason==='rate_limited'?'攻略那边有点忙':'哎呦，攻略连不上';
    row(id+':search-summary',task,label,event.status==='ok'?'done':'unavailable');
   }else if(type==='model_start')row(id+':model:'+Number(event.request_index??0),task,'我想一想','running');
   else if(type==='model_end')row(id+':model:'+Number(event.request_index??0),task,event.status===429?'云端有点忙，稍后再试':event.status>=400?'模型那边出错了':'这一步想好了',event.status===429?'queued':event.status>=400?'failed':'done',{elapsedMs:Number.isFinite(event.elapsed_ms)?Math.max(0,Math.min(300000,event.elapsed_ms)):null,...(Number.isFinite(Number(event.status))?{status:Number(event.status)}:{})});
   else if(type==='compaction')row(id+':compact',task,'我理一下上下文','running');
   else if(type==='rate_limited')row(id+':wait',task,'云端忙，等一下','queued');
   else if(type==='connection_retry')row(id+':connection',task,'网断了，我重连','queued');
   else if(type==='connection_restored')row(id+':connection',task,'连回来了，继续','done');
   else if(type==='thinking_text'&&typeof event.text==='string'){
    // 模型自述思考：只做展示；节流到约 350ms 更新一次，避免逐字刷屏。
    // 审计日志只记 hasText 不记正文；不进上下文、不播报，任务结束即清。
    task.thinking=((event.reset?'':task.thinking)+event.text.slice(0,1600)).slice(0,1600);
    const visible=task.thinking.trim();
    if(visible.length>=2){
     const stamp=Number(now());
     if(!task.thinkingAt||stamp-task.thinkingAt>=350){
      task.thinkingAt=stamp;
      row(id+':thinking',task,'思考中','thinking',{text:visible.slice(-140)});
     }
    }
   }else if(type==='public_text'&&typeof event.text==='string'){
    // Only explicit assistant text is accepted. Raw reasoning/tool arguments
    // never enter this store. Hold unfinished clauses before redaction/display.
    task.draft=((event.reset?'':task.draft)+event.text.slice(0,3600)).slice(0,3600);
    // 草稿正文不再铺到动态行（玩家反馈：和正文/播报重复且刷得太快，看不清）。
    // 这里只把它当作“正在写”的信号：首次出现时建一行，之后只更新内部文本，
    // 不递增 revision，悬浮窗就不会逐字刷新。
    const visible=task.draft.trim(),draftId=id+':draft';
    const draftRow=rows.find(entry=>entry.id===draftId);
    if(visible.length>=2){
     if(draftRow)draftRow.text=task.draft;
     else row(draftId,task,'我在写这句','draft',{text:task.draft});
    }else if(draftRow){rows=rows.filter(entry=>entry.id!==draftId);revision++;}
   }else if(['task_completed','task_failed','task_cancelled','task_stale'].includes(type)){
    task.terminal=true;task.draft='';task.thinking='';
    rows=rows.filter(entry=>entry.id!==id+':draft');
    // 思考刚出现就结束的任务也留 1.2 秒：否则玩家只看到“说完了”，思考一闪而过。
    const thinkingRow=rows.find(entry=>entry.id===id+':thinking');
    if(thinkingRow)thinkingRow.holdUntil=Number(now())+1200;
    for(const entry of rows)if(entry.task===id&&['running','queued'].includes(entry.phase))entry.phase=type==='task_completed'?'done':'cancelled';
    // 失败不上面板：用户明确不要看到「这回没看成」。失败照样进日志，排查时看 agent-activity.jsonl。
  if(type==='task_failed'){const detail={at:Number(now()),kind:'task_failed',task:id,code:String(event.code??event.reason??'')};
    if(event.status!=null)detail.status=event.status;
    if(event.message)detail.message=String(event.message).slice(0,200);
    else if(event.detail)detail.message=String(event.detail).slice(0,200);
    appendLog(detail);revision++;}
  else row(id,task,({task_completed:'我说完了',task_cancelled:'先不看了',task_stale:'对局变了，重来'})[type],type==='task_completed'?'done':'cancelled');
   }
  },
  snapshot(state){
   if(!enabled)return{supported:true,enabled:false,instanceId,revision,rows:[]};
   const currentScope=(state.game||'lol')+':'+(state.match||'waiting');
   if(scope&&scope!==currentScope){scope=currentScope;rows=[];tasks.clear();revision++;appendLog({at:Number(now()),kind:'scope',scope:currentScope,game:state.game,match:state.match,revision});}
   const sensitive=[state.me,...(state.allies??[]),...(state.enemies??[])].filter(Boolean).flatMap(p=>['name','player','riotId','summonerName','puuid'].map(k=>p[k]));
   return{supported:true,enabled:true,instanceId,revision,rows:rows.map(entry=>({...entry,...(entry.text?{text:sanitizeActivityText(entry.text,sensitive)}:{})}))};
  },
  async close(){closed=true;rows=[];tasks.clear();if(logTimer){clearTimeout(logTimer);logTimer=null;}await flushLog();await logWrites;await writes;}
 };return api;
}
