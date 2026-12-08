import {readFile,writeFile,rename,mkdir,appendFile,readdir,stat,unlink} from 'node:fs/promises';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {runSpeechProcess} from './speech-process.mjs';
import {createHash,randomUUID} from 'node:crypto';
import {setTimeout as sleep} from 'node:timers/promises';
import {limitedJson,serviceUrl} from '../dsh-game-services/client.mjs';
import {roles,roleById,briefSpeech,speechPause} from './roles.mjs';

const failure=(code,status=503)=>Object.assign(Error('语音服务暂不可用'),{code,status});
const VOICE_MODES=new Set(['quiet','light','balanced']);
export function playNative(audio,signal){
 return runSpeechProcess(fileURLToPath(new URL('./audio-player.ps1',import.meta.url)),audio,{signal}).catch(()=>{throw failure(signal.aborted?'speech_cancelled':'speech_playback_failed');});
}
export function ownSpeech({getKey}){
 return async(text,role,signal)=>{
  const key=await getKey();if(!key)throw failure('speech_key_required',401);
  let stdout;try{stdout=await runSpeechProcess(fileURLToPath(new URL('./synthesize-speech.ps1',import.meta.url)),{text,role,key},{signal,timeout:35000,maxBuffer:2500000});}catch{throw failure(signal.aborted?'speech_cancelled':'speech_provider_unavailable');}
  try{return validateAudio(JSON.parse(stdout));}catch{throw failure('speech_audio_invalid',502);}
 };
}
function validateAudio(value){
 if(value.mediaType!=='audio/wav'||typeof value.audioBase64!=='string'||!/^[A-Za-z0-9+/]*={0,2}$/.test(value.audioBase64)||value.audioBase64.length>2400060)throw failure('speech_audio_invalid',502);
 const bytes=Buffer.from(value.audioBase64,'base64');if(bytes.length<44||bytes.toString('ascii',0,4)!=='RIFF'||bytes.toString('ascii',8,12)!=='WAVE')throw failure('speech_audio_invalid',502);
 return {mediaType:'audio/wav',audioBase64:value.audioBase64};
}
export function cloudSpeech({getToken,fetchImpl=fetch,serviceBaseUrl='https://api.jinbaoai.top'}){
 const base=serviceUrl(serviceBaseUrl);
 return async(text,role,signal)=>{
  const token=await getToken();if(!token)throw failure('speech_login_required',401);
  const response=await fetchImpl(new URL('/desktop/agent-preview/speech',base),{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify({text,role}),signal:AbortSignal.any([signal,AbortSignal.timeout(35000)]),redirect:'error'});
  if(!response.ok){await response.body?.cancel();throw failure(response.status===401?'speech_login_required':response.status===429?'speech_rate_limited':'speech_provider_unavailable',response.status);}
  const value=await limitedJson(response,2500000);
  return validateAudio(value);
 };
}

// 播报频率三档：安静（只保留决策/情绪关键句）、轻度（信息型不播）、推荐（轻度+战术降频）。
// 默认为安静，设置页可选。分类优先用播放条目上的 voiceCategory，旧条目/测试条目走文本兜底。
function voiceCategoryOf(item){
 const text=String(item?.text??'').trim();
 const known=typeof item?.voiceCategory==='string'?item.voiceCategory:'';
 if(/^(局势|局势估计|我方\s*高于|敌方\s*高于)/.test(text)||/^(选人建议|阵容建议)/.test(text))return 'info';
 if(/^(状态满格[，,]?\s*开打|7级这波亏了|安静发育|这局结束|嘿嘿[，,]?\s*一起上分|来了来了|开局走起|打完啦|这局开始)/.test(text))return 'chatter';
 if(/^(金币不足[，,]?\s*暂无新成装|下一件[\s：:]+[\u4e00-\u9fa5]{1,8}[。！]?$)/.test(text))return 'equipment-status';
 if(known)return known;
 if(item?.topic==='chat')return 'chat';
 if(item?.topic==='praise')return 'praise';
 if(item?.urgentSpeech)return 'confirm';
 return 'other';
}
function voiceAllowed(mode,category,item){
 if(category==='chat'||category==='preview')return true;
 if(category==='confirm'||item?.urgentSpeech===true)return true;
 if(mode==='quiet')return ['praise','augment','augment-picked','death','confirm','other'].includes(category); // augment-note 只上屏
 if(category==='info'||category==='chatter'||category==='equipment-status')return false;
 return true;
}

export async function createSpeech({stateDir,view=()=>({}),synthesize,play=playNative,now=Date.now,trace=()=>{},minIntervalMs=45000,praiseQuietMs=15000,repeatDedupeMs=10*60_000,pause=(ms,signal)=>sleep(ms,undefined,{signal})}){
 const path=join(stateDir,'speech-settings.json');await mkdir(stateDir,{recursive:true});
 let config={enabled:false,chat:true,role:'jinbao',source:'official',voiceMode:'quiet'},closed=false,scope='',generation=0,queue=[],active=null,pumping=null,writes=Promise.resolve(),lastCode='',phase='idle',cooldownUntil=0;
 const seen=new Map(),recent=new Map();let nextSpeechAt=-Infinity,lastPraiseAt=-Infinity,lastTacticalAt=-Infinity,lastEquipmentAt=-Infinity;
 try{const saved=JSON.parse(await readFile(path,'utf8'));if(typeof saved.enabled==='boolean')config.enabled=saved.enabled;if(typeof saved.chat==='boolean')config.chat=saved.chat;if(roles.some(r=>r.id===saved.role))config.role=saved.role;if(['official','byok'].includes(saved.source))config.source=saved.source;if(VOICE_MODES.has(saved.voiceMode))config.voiceMode=saved.voiceMode;}catch(error){if(error.code==='ENOENT')try{config.enabled=JSON.parse(await readFile(join(stateDir,'overlay-display.json'),'utf8')).speech===true;}catch{}}
 // 跨重启去重：同一句话 10 分钟内不重复念（修客户端/重启时，日志回放会把旧夸奖和开局台词再念一遍）。
 const recentFile=join(stateDir,'speech-recent.json');
 const persistent=new Map();
 try{const saved=JSON.parse(await readFile(recentFile,'utf8'));for(const row of Array.isArray(saved?.entries)?saved.entries:[]){if(typeof row?.signature==='string'&&Number.isFinite(Number(row.at))&&now()-Number(row.at)<900_000)persistent.set(row.signature,Number(row.at));}}catch{}
 let persistWrite=Promise.resolve();
 const persistRecent=()=>{persistWrite=persistWrite.catch(()=>{}).then(async()=>{try{const entries=[...persistent].map(([signature,at])=>({signature,at})).sort((a,b)=>a.at-b.at).slice(-256);await writeFile(recentFile+'.tmp',JSON.stringify({at:now(),entries}),{mode:0o600});await rename(recentFile+'.tmp',recentFile);}catch{}});};
 const currentKey=()=>{const v=view();return (v.game||'lol')+':'+(v.match||'waiting');};
 const emit=(action,value={})=>{try{trace({action,role:config.role,...value});}catch{}};
 // 语音审计：把「本来要念的文本」和「实际念出去的文本」都落盘，
 // 之后可以跟界面显示内容逐条比对（谁被压缩、谁被丢弃、谁被中断）。
 const auditFile=join(stateDir,'logs','speech.jsonl');
 let auditWrite=Promise.resolve();
 // 合成结果落盘缓存：同一角色同一句不再重复调用供应商。
 const cacheDir=join(stateDir,'cache','speech');
 const cacheKey=(role,text)=>createHash('sha256').update(role+'\n'+text).digest('hex');
 let cacheHits=0,cacheMisses=0,cacheWrites=0;
 const cacheGet=async(role,text)=>{
  if(process.env.JINBAO_SPEECH_CACHE==='0')return null;
  try{
   const bytes=await readFile(join(cacheDir,cacheKey(role,text)+'.wav'));
   if(bytes.length>=44&&bytes.toString('ascii',0,4)==='RIFF'&&bytes.toString('ascii',8,12)==='WAVE'){cacheHits++;return{mediaType:'audio/wav',audioBase64:bytes.toString('base64')};}
  }catch{}
  cacheMisses++;return null;
 };
 const cachePut=async(role,text,audio)=>{
  if(process.env.JINBAO_SPEECH_CACHE==='0')return;
  if(!audio||audio.mediaType!=='audio/wav'||typeof audio.audioBase64!=='string')return;
  try{
   const bytes=Buffer.from(audio.audioBase64,'base64');
   if(bytes.length<44||bytes.toString('ascii',0,4)!=='RIFF')return;
   await mkdir(cacheDir,{recursive:true});
   const file=join(cacheDir,cacheKey(role,text)+'.wav');
   await writeFile(file+'.tmp',bytes,{mode:0o600});await rename(file+'.tmp',file);
   if(++cacheWrites%50===0){const names=await readdir(cacheDir);for(const name of names){if(!name.endsWith('.wav'))continue;const info=await stat(join(cacheDir,name)).catch(()=>null);if(info&&Date.now()-info.mtimeMs>7*86400000)await unlink(join(cacheDir,name)).catch(()=>{});}}
  }catch{}
 };
 const audit=entry=>{auditWrite=auditWrite.catch(()=>{}).then(async()=>{
  try{await mkdir(join(stateDir,"logs"),{recursive:true});
   await appendFile(auditFile,JSON.stringify({at:now(),scope:currentKey(),role:config.role,...entry})+'\n',{mode:0o600});}catch{}});};
 const state=()=>({supported:true,...config,roleName:roleById(config.role).name,voice:roleById(config.role).voice,model:roleById(config.role).model,state:phase,queueDepth:queue.length,lastCode,cacheHits,cacheMisses,roles,minIntervalMs,maxChars:60,pendingLimit:1,nextSpeechAt:Number.isFinite(nextSpeechAt)?nextSpeechAt:0,quietRemainingMs:Number.isFinite(nextSpeechAt)?Math.max(0,nextSpeechAt-now()):0});
 let statusWrite=Promise.resolve();
 const publish=()=>{statusWrite=statusWrite.catch(()=>{}).then(async()=>{await writeFile(join(stateDir,'speech-status.json.tmp'),JSON.stringify({at:now(),...state()}),{mode:0o600});await rename(join(stateDir,'speech-status.json.tmp'),join(stateDir,'speech-status.json'));}).catch(()=>{});};
 // 长句播放/合成时状态文件也要保持新鲜：形象层只认 5 秒内的 playing/synthesizing。
 let statusBeat=null;
 const startStatusBeat=()=>{if(statusBeat)return;statusBeat=setInterval(()=>{try{publish()}catch{}},2000);try{statusBeat.unref?.()}catch{}};
 const stopStatusBeat=()=>{if(statusBeat){clearInterval(statusBeat);statusBeat=null;}};
 const stop=()=>{generation++;active?.controller.abort();queue=[];stopStatusBeat();};
 const stale=item=>{const v=view();return item.scope!==currentKey()||item.expiresAt<=now()||(!item.preview&&(!config.enabled||item.topic==='advice'&&(v.ended||v.phase==='CapturePaused'||!Number.isFinite(v.updatedAt)||now()-v.updatedAt>30000||(v.revokedPlayback??[]).includes(item.id))));};
 const prune=()=>{const remaining=queue.filter(item=>!stale(item));if(remaining.length<queue.length)emit('speech_discarded',{reason:'queue_expired'});queue=remaining;};
 function pump(){
  if(pumping||closed)return;
  pumping=(async()=>{
   while(queue.length&&!closed){
    prune();if(!queue.length)break;
    const head=queue[0];
    if(!head.preview&&!head.prewarmed&&head.playAfter&&now()<head.playAfter){
     head.prewarmed=true;
     const epoch=generation;
     try{
      const cached=await cacheGet(config.role,head.text);
      if(!cached){
       audit({event:'prewarm',id:String(head.id??''),spoken:head.text});
       const audio=await synthesize(head.text,config.role,new AbortController().signal,config.source);
       if(epoch===generation)await cachePut(config.role,head.text,audio);
      }
     }catch(error){lastCode=['speech_login_required','speech_key_required','speech_rate_limited','speech_audio_invalid'].includes(error.code)?error.code:'speech_provider_unavailable';}
     let prewarmWaitLoops=0;
     while(queue[0]===head&&!closed&&generation===epoch&&now()<head.playAfter){if(++prewarmWaitLoops>400)break;await pause(Math.min(250,head.playAfter-now()));}
     if(queue[0]!==head)continue;
     if(closed||generation!==epoch)break;
     if(stale(head)){queue.shift();audit({event:'discarded',id:String(head.id??''),reason:'stale',spoken:head.text});continue;}
    }
    // urgentSpeech（三选一确认）几秒窗口；importantSpeech（装备更新）允许在当前条后补播、并跳过 45 秒间隔。
    if(!queue[0].preview&&!queue[0].urgentSpeech&&!queue[0].importantSpeech&&queue[0].topic!=='praise'&&now()<nextSpeechAt)break;
    const item=queue.shift();if(stale(item)){emit('speech_discarded');audit({event:'discarded',id:String(item.id??''),reason:'stale',spoken:item.text});continue;}
    const epoch=generation,controller=new AbortController();let played=false;active={...item,controller};
    try{
     lastCode='';const segments=[item.text];emit('speech_started',{segments:1});audit({event:'started',id:String(item.id??''),spoken:item.text});
     for(const text of segments){
      // 已经开始出声就别中途切断：过期只用于丢弃还在排队的条目。
      if(closed||controller.signal.aborted||epoch!==generation||(!played&&stale(item)))break;
      phase='synthesizing';startStatusBeat();publish();
        let audio=await cacheGet(config.role,text);
        if(!audio){audio=await synthesize(text,config.role,controller.signal,config.source);await cachePut(config.role,text,audio);}
      if(controller.signal.aborted||epoch!==generation||stale(item))break;
      phase='playing';played=true;startStatusBeat();publish();const started=now();await play(audio,controller.signal);emit('speech_segment_done',{elapsedMs:now()-started});
      await pause(speechPause(text),controller.signal);
     }
     // 只有「真的被取消」才算中断。曾经把 stale(item) 也算进中断：一条播报念完时
     // 刚好超过 20 秒有效期，就会被记成 interrupted —— 实测一局 11 条「中断」里
     // 大部分其实完整念完了，日志因此误导排查方向。过期只用于「还没开口就放弃」。
     const aborted=controller.signal.aborted||epoch!==generation;
     audit({event:aborted?'interrupted':'completed',id:String(item.id??''),spoken:item.text,...(aborted?{reason:epoch!==generation?'scope_changed':'cancelled'}:{})});
     emit(aborted?'speech_discarded':'speech_completed');
    }catch(error){
     if(controller.signal.aborted){emit('speech_cancelled');}
     else{lastCode=['speech_login_required','speech_key_required','speech_rate_limited','speech_audio_invalid','speech_playback_failed'].includes(error.code)?error.code:'speech_provider_unavailable';phase='unavailable';cooldownUntil=now()+15000;queue=[];emit('speech_failed',{code:lastCode});}
    }finally{stopStatusBeat();if(played)nextSpeechAt=now()+(item.topic==='praise'?praiseQuietMs:minIntervalMs);active=null;if(phase!=='unavailable')phase='idle';publish();}
   }
  })().finally(()=>{pumping=null;});
 }
 function enqueue(item){
  if(closed||(!item.preview&&(!config.enabled||item.topic==='chat'&&!config.chat))||!item.text?.trim()||item.scope!==currentKey())return false;
  const originalText=item.text;
  const category=voiceCategoryOf({...item,text:String(originalText)});
  if(!voiceAllowed(config.voiceMode,category,item)){emit('speech_discarded',{reason:'voice_mode',category});audit({event:'discarded',id:String(item.id??''),reason:'voice_mode',category,spoken:String(originalText)});return false;}
  // 确认提示只有几秒窗口（8 秒后自动标记未确认）：不能排在当前播报后面等，
  // 否则就是"语音在念旧建议，玩家听不到确认提示"。直接打断当前条。
  const urgentSpeech=item.urgentSpeech===true;
  if(urgentSpeech){
   try{generation++;active?.controller.abort();}catch{}
   queue=[];
  }
  item={...item,text:briefSpeech(item.text),expiresAt:Math.min(urgentSpeech?now()+12000:item.importantSpeech?now()+45000:(item.expiresAt??now()+20000),urgentSpeech?now()+12000:item.importantSpeech?now()+45000:now()+20000)};
  if(!item.text){emit('speech_discarded',{reason:'text_too_long'});return false;}
  if(item.voiceCategory===undefined&&category!=='other')item.voiceCategory=category;
  if(item.preview&&(active?.preview||queue.some(entry=>entry.preview)))return false;
  const signature=createHash('sha256').update(item.scope+item.text.replace(/\s+/g,'').slice(0,6000)).digest('hex');
  // 跨重启重复：自动播报 10 分钟内同一句不再重念；聊天/确认/试听不受影响。
  if(repeatDedupeMs>0&&!item.preview&&!item.urgentSpeech&&item.topic!=='chat'&&category!=='augment'){
   const prior=persistent.get(signature);
   if(prior!==undefined&&now()-prior<repeatDedupeMs){emit('speech_discarded',{reason:'repeat_after_restart',category});audit({event:'discarded',id:String(item.id??''),reason:'repeat_after_restart',category,spoken:item.text});return false;}
  }
  if(urgentSpeech){
   item.playAfter=0;
  }else if(item.topic==='advice'){
   if(active&&!active.controller.signal.aborted){
    // 装备更新不丢：先挂起，当前这条念完立刻补播（普通建议仍按最新优先丢弃）。
    if(!item.importantSpeech){emit('speech_discarded',{reason:'output_backpressure'});return false;}
   }
   if(now()<nextSpeechAt&&!item.importantSpeech){
    const wait=nextSpeechAt-now();
    if(wait>30000){emit('speech_discarded',{reason:'output_backpressure'});return false;}
    item.playAfter=nextSpeechAt;
    item.expiresAt=nextSpeechAt+10000;
   }
  }else if(queue.length){queue=[];}
  const normalized=item.text.replace(/\s+/g,'').slice(0,6000),recentSignature=createHash('sha256').update(item.scope+normalized).digest('hex');
  const recentPrior=recent.get(recentSignature);if(!item.preview&&recentPrior!==undefined&&now()-recentPrior<(item.priority>=2?15000:60000))return false;
  if(!item.preview&&now()<cooldownUntil)return false;
  // 推荐档：自动战术建议 75 秒内只播一条；装备更新 3 分钟内只播一条。
  if(config.voiceMode==='balanced'&&!item.preview&&!item.urgentSpeech){
   if(category==='tactical'&&now()-lastTacticalAt<75_000){emit('speech_discarded',{reason:'voice_rhythm',category});audit({event:'discarded',id:String(item.id??''),reason:'voice_rhythm',category,spoken:item.text});return false;}
   if(category==='equipment'&&now()-lastEquipmentAt<180_000){emit('speech_discarded',{reason:'voice_rhythm',category});audit({event:'discarded',id:String(item.id??''),reason:'voice_rhythm',category,spoken:item.text});return false;}
  }
  // Praise is allowed past the 45s quiet window because the moment would otherwise be
  // gone, but two chains still cannot talk back to back.
  if(item.topic==='praise'){if(now()-lastPraiseAt<8000){emit('speech_discarded',{reason:'praise_throttled'});return false;}lastPraiseAt=now();}
  if(!item.preview){
   if(category==='tactical')lastTacticalAt=now();
   if(category==='equipment')lastEquipmentAt=now();
   persistent.set(signature,now());persistRecent();
  }
  recent.set(recentSignature,now());if(recent.size>128)recent.delete(recent.keys().next().value);
  audit({event:'queued',id:String(item.id??''),kind:item.topic??'',category,original:String(originalText??''),spoken:item.text});
  if(queue.length)emit('speech_queue_trimmed');
  queue=[item]; // At most one pending manual answer; newest replaces older.
  emit('speech_queued');publish();pump();return true;
 }
 const api={status:state,role:()=>config.role,
  async configure(next){
   const task=writes.catch(()=>{}).then(async()=>{
    if(closed)throw failure('speech_closed',409);
    if(Object.keys(next).some(k=>!['enabled','chat','role','source','voiceMode'].includes(k))||next.enabled!==undefined&&typeof next.enabled!=='boolean'||next.chat!==undefined&&typeof next.chat!=='boolean'||next.role!==undefined&&!roles.some(r=>r.id===next.role)||next.source!==undefined&&!['official','byok'].includes(next.source)||next.voiceMode!==undefined&&!VOICE_MODES.has(next.voiceMode))throw failure('speech_invalid',400);
    const value={...config,...next};await writeFile(path+'.tmp',JSON.stringify(value),{mode:0o600});await rename(path+'.tmp',path);
    const reset=value.role!==config.role||value.source!==config.source||!value.enabled;
    if(reset)stop();else if(!value.chat){queue=queue.filter(item=>item.topic!=='chat');if(active?.topic==='chat')active.controller.abort();}
    config=value;lastCode='';if(!active)phase='idle';cooldownUntil=0;publish();return state();
   });writes=task;return task;
  },
  tick(){
   if(closed)return;const v=view(),key=currentKey();
   if(scope!==key){stop();scope=key;seen.clear();recent.clear();cooldownUntil=0;}
   // 正在出声时只允许「换对局/关闭语音」打断；过期判断留给还在排队的条目，
   // 否则合成+播放只要超过有效期，末尾就会被人为切断。
   if(active&&(active.scope!==currentKey()||!config.enabled||(phase!=='playing'&&stale(active)))){active.controller.abort();}
   prune();
   for(const item of (v.playback??[]).slice(-40)){
    if(!item||typeof item.id!=='string'||seen.has(item.id))continue;
    // 主播模式：观众回复只上屏、不朗读（默认不给观众的话配音）。
    if(item.noSpeech===true){seen.set(item.id,now());continue;}
    seen.set(item.id,now());if(seen.size>256)seen.delete(seen.keys().next().value);
    if(!Number.isFinite(item.at)||now()-item.at>30000||item.at>now()+500)continue;
    enqueue({...item,topic:item.topic==='praise'?'praise':'advice',scope:key,expiresAt:Math.min(item.expiresAt??now()+45000,item.at+90000)});
   }
   publish();pump();
  },
  chat({game,match,text}){syncScope();return enqueue({id:randomUUID(),scope:game+':'+match,text,topic:'chat',priority:2,expiresAt:now()+90000});},
  preview(){syncScope();const ok=enqueue({id:randomUUID(),scope:currentKey(),topic:'preview',text:roleById(config.role).intro,priority:2,expiresAt:now()+30000,preview:true});return {queued:ok};},
  canAutoRequest(){return !closed&&!active&&!pumping&&!queue.length&&(!config.enabled||now()>=nextSpeechAt);},
  async settle(){await pumping;await statusWrite;await persistWrite;},
  async close(){if(closed)return;closed=true;stop();stopStatusBeat();await Promise.allSettled([pumping,writes,statusWrite,persistWrite]);phase='stopped';publish();await statusWrite;},
 };
 function syncScope(){const key=currentKey();if(scope!==key){stop();scope=key;seen.clear();recent.clear();cooldownUntil=0;}}
 publish();await statusWrite;return api;
}
