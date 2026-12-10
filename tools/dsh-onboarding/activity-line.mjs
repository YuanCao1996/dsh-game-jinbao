// Presentation queue only. Never requests a model, replays an event twice, or leaks raw OCR.
import {createHash} from 'node:crypto';
const queues=new WeakMap();
// 识别到的队聊/信号也进动态行；节流见下方 lastChatAt。
const CHAT_KINDS=new Set(['chat']);
const kinds=new Set(['chat','Ace','TurretKilled','InhibKilled','InhibRespawningSoon','InhibRespawned','DragonKill','BaronKill','HeraldKill','Multikill','Death','ChampionKill','kill','death','ace','tower','turret','augment_offer','augment_picked','augment_picked_chat','inventory','augment_mutate','purchase']);
export function activityLine(base,state,now=Date.now()){
 if(!base.enabled)return {...base,rows:[]};
 let q=queues.get(state);
 if(!q||q.match!==state.match){q={match:state.match,seen:new Set(),pending:[],current:null,until:0,stepId:null,stepRow:null,stepUntil:0};queues.set(state,q);}
 const events=[...(state.events??[]),...(state.activityEvents??[])];
 for(const e of events){
  if(!kinds.has(e.kind)||!e.text)continue;
 // 击杀不进动态行（普通击杀没有决策价值，只会刷屏）。
 if(e.kind==='kill'||e.kind==='ChampionKill')continue;
  if(e.kind==='augment_mutate'&&/归属未确认|归属不明/.test(e.text))continue;
  const key=e.key??JSON.stringify([e.kind,e.time,e.text]);
  if(q.seen.has(key))continue;
 if(CHAT_KINDS.has(e.kind)){
  // 聊天类两档节流：距上一条不足 8 秒直接不排队；排队里最多留两条，避免顶掉工具进度。
  if(q.lastChatAt&&now-Number(q.lastChatAt)<8000)continue;
  if(q.pending.filter(row=>CHAT_KINDS.has(row.kind)).length>=2)continue;
  q.lastChatAt=now;
 }
 q.seen.add(key);
  q.pending.push({id:'event-'+createHash('sha256').update(String(key)).digest('hex').slice(0,20),task:'events',topic:'本局事件',kind:e.kind,clock:e.time??'',label:String(e.text).replace(/\s+/g,' ').slice(0,180),phase:'done',expires:now+24000,...(e.equipment?{equipment:e.equipment}:{})});
 }
 // Bound bursts: newest six announcements, one readable slot per four seconds.
 q.pending=q.pending.filter(e=>e.expires>now).slice(-6);
 if(q.seen.size>1000)q.seen=new Set([...q.seen].slice(-600));
 if(!q.current||now>=q.until){q.current=q.pending.shift()??null;q.until=now+4000;}
 const steps=base.rows??[];
 const learn=steps.find(e=>e.topic==='我记点经验'&&Number.isFinite(e.at)&&now-e.at>=0&&now-e.at<5000);
 const isRunning=entry=>!!entry&&['running','queued'].includes(entry.phase);
 // 具体步骤（工具/模型）优先；没有运行中的步骤时，宁可停在“这一步想好了”，
 // 也不要落回任务行“呃，我看下这局”（模型多步之间会来回跳）。
 const anyRunning=[...steps].reverse().find(isRunning);
 let candidate;
 if(anyRunning){
  const runningStep=[...steps].reverse().find(entry=>isRunning(entry)&&String(entry.id)!==String(entry.task));
  candidate=runningStep??([...steps].reverse().find(entry=>String(entry.id)!==String(entry.task)&&entry.phase!=='draft')??anyRunning);
 }else{
  // 任务行 id===task 是原地更新的：完成时它会被改成「我说完了」但位置仍在最前面，
  // 所以不能直接取最后一条（那可能是“这一步想好了”），要优先找终态任务行。
  const finished=[...steps].reverse().find(entry=>String(entry.id)===String(entry.task)&&['done','failed','cancelled','unavailable'].includes(entry.phase));
  candidate=finished??steps[steps.length-1];
 }
 const isTerminalTask=entry=>!!entry&&String(entry.id)===String(entry.task)&&['done','cancelled','failed','unavailable'].includes(entry.phase);
 const critical=!!q.current||!!learn||!candidate||isTerminalTask(candidate);
 if(!critical){
  if(q.stepId===candidate.id){q.stepRow=candidate;}
  else if(q.stepId&&q.stepUntil&&now<q.stepUntil){
   // 关键步骤最短停留：工具行/模型行切换太快会让玩家只看到闪屏。
   const kept=steps.find(entry=>entry.id===q.stepId)||q.stepRow;
   if(kept)candidate=kept;
  }else{q.stepId=candidate.id;q.stepRow=candidate;q.stepUntil=now+900;}
 }
 // 正文草稿只作为“正在写这句”的信号：动态行展示过程，不再重复正文/播报内容，
 // 也不随文本增长刷新 revision（否则一行会被每秒几十次覆盖，根本看不清）。
 const draft=[...steps].reverse().find(entry=>entry.phase==='draft'&&entry.text);
 const writing=!!draft&&!!anyRunning&&anyRunning.task===draft.task&&candidate.id===anyRunning.id;
 // 模型自述思考：先给至少 2.5 秒可读时间；任务结束时额外保留 1.2 秒（holdUntil），
 // 避免“思考刚出现就说完了”。正文开始后由下一优先级接管。
 const thinking=[...steps].reverse().find(entry=>entry.phase==='thinking'&&entry.text);
 const thinkingFresh=!!thinking&&Number.isFinite(thinking.at)&&now-thinking.at<2500;
 const holdActive=!!thinking&&Number.isFinite(thinking.holdUntil)&&thinking.holdUntil>now;
 const thinkingVisible=thinkingFresh||holdActive;
 const writingRow=writing?{...candidate,label:'我正在写这句',phase:'running'}:null;
 const thinkingRow=thinking?{...thinking,label:'思考中'}:null;
 const step=writingRow??candidate;
 const row=q.current??learn??(thinkingVisible?thinkingRow:null)??writingRow??step;
 return {...base,revision:JSON.stringify([base.revision,row?.id,row?.label,row?.phase,row?.elapsedMs,writing?1:0]),rows:row?[row]:[]};
}
