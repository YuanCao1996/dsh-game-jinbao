// Presentation queue only. Never requests a model, replays an event twice, or leaks raw OCR.
import {createHash} from 'node:crypto';
const queues=new WeakMap();
// 识别到的队聊/信号也进动态行；节流见下方 lastChatAt。
const CHAT_KINDS=new Set(['chat']);
const kinds=new Set(['chat','Ace','TurretKilled','InhibKilled','InhibRespawningSoon','InhibRespawned','DragonKill','BaronKill','HeraldKill','Multikill','Death','ChampionKill','kill','death','ace','tower','turret','augment_offer','augment_picked','augment_picked_chat','inventory','augment_mutate','purchase']);
export function activityLine(base,state,now=Date.now()){
 if(!base.enabled)return {...base,rows:[]};
 let q=queues.get(state);
 if(!q||q.match!==state.match){q={match:state.match,seen:new Set(),pending:[],current:null,until:0};queues.set(state,q);}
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
 // 正文流式草稿优先：它才是用户要看的“正在写的话”，别被“我想一想”阶段行挡住。
 const draft=[...steps].reverse().find(e=>e.phase==='draft'&&e.text);
 const step=draft??steps.find(e=>['running','queued'].includes(e.phase))??steps[0];
 const row=q.current??learn??step;
 // revision 必须包含草稿文本，否则文本增长但 revision 不变，悬浮窗会跳过刷新。
 return {...base,revision:JSON.stringify([base.revision,row?.id,row?.label,row?.phase,row?.elapsedMs,row?.text]),rows:row?[row]:[]};
}
