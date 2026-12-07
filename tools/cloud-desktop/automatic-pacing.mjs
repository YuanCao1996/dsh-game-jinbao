export const isAutomatic=request=>request.automatic===true||(request.priority!=='manual'&&['advice','equipment'].includes(request.topic));
// One shared admission gate for coach and background builds; never queue here.
//
// The interval is tracked per topic. A single shared window let the far more frequent
// background build starve the battle advice: every automatic run closed the gate for
// a whole interval, so in a live match "advice" almost never got a turn (observed:
// 20 output_backpressure skips in 12 minutes, advicePublished 0).
const topicOf=request=>{const value=request?.topic;return typeof value==='string'&&value?value:'advice';};
export function createAutomaticPacing({now=Date.now,busy=()=>false,intervalMs=60000,onSkip=()=>{}}={}){
 let active=false;
 let idleWaiters=[];
 const nextAt=new Map();
 const waitIdle=()=>new Promise(resolve=>idleWaiters.push(resolve));
 const releaseWaiters=()=>{const waiters=idleWaiters.splice(0);for(const resolve of waiters)resolve();};
 // Coarse gate for pre-flight checks: the coach asks this before building context.
 // Whether this particular topic may run is decided in run(), the real admission point.
 // `urgent` covers the moments the player explicitly asked for guidance (a confirmed
// augment): waiting for a quiet voice queue starved them (9 of ~24 confirmations produced
// advice in a four-match log), so an urgent request may pass a busy queue while still
// waiting for the in-flight turn and the per-topic window.
const allowed=request=>!active&&(request?.urgent===true||!busy());
 // urgent 连每主题间隔也要豁免：实测 20:25 连续 6 次团战窗口全被 60 秒间隔挡在门外，
// 等间隔过去窗口早关了。urgent 仍受单飞约束（同一时刻只跑一个回合）。
const openFor=request=>request?.urgent===true||now()>=(nextAt.get(topicOf(request))??-Infinity);
 const status=()=>({active,nextAt:[...nextAt.values()].reduce((max,value)=>Math.max(max,value),-Infinity),intervalMs,topics:Object.fromEntries(nextAt)});
 return {canRequest:()=>allowed(),status,
  async run(request,execute){
   if(!isAutomatic(request))return execute(request);
   const topic=topicOf(request);
   // urgent（确认海克斯后的装备重算）立即放弃会一直输给正在跑的普通建议，
   // 实测要等 1.5~2.5 分钟才更新六件。改成排队等当前回合结束：最多等 120 秒，
   // 仍然是单飞执行，只是不再把窗口让掉。
   if(!allowed(request)&&request?.urgent===true){
    const deadline=now()+120000;
    while(active&&now()<deadline)await waitIdle();
   }
   if(!allowed(request)||!openFor(request)){
    try{onSkip(request);}catch{}
    throw Object.assign(Error('Automatic analysis deferred'),{code:'auto_deferred',status:409,retryAt:Math.max(now()+3000,nextAt.get(topic)??-Infinity)});
   }
   active=true;
   try{return await execute({...request,automatic:true});}
   finally{active=false;nextAt.set(topic,now()+intervalMs);releaseWaiters();}
  }};
}
