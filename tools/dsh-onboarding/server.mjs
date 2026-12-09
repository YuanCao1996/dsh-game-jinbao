import {readFileSync} from 'node:fs';
import {createLocalExploration} from './exploration-local.mjs';
import {createItemIconStore} from './item-icons.mjs';
import { createAnnotations, ANNOTATION_TAGS } from './annotations.mjs';
import { createHighlights, matchFolder } from './highlights.mjs';
import { createBilibiliDanmaku, createViewerFilter } from '../lol-companion/danmaku-bridge.mjs';
import { viewerReply } from '../lol-companion/viewer-reply.mjs';
import { createAudienceResponder } from '../lol-companion/audience-agent.mjs';
import http from 'node:http';
import { experienceRoute, experienceListPayload, correctRequest, publicLibraryRoute, publicQueryParams, publicUpsertBody, mdEditRoute, mdEditBody } from "./experience-routes.mjs";
import { createPublicLibrary } from "../dsh-coach-server/lib/public-library.mjs";
import { createExperienceStore } from "../dsh-coach-server/lib/experience-store.js";
import { createExperienceRuntime } from "../dsh-coach-server/lib/experience-runtime.mjs";
import { syncPublicMemory } from "../dsh-coach-server/lib/public-remote.mjs";
import { randomBytes,timingSafeEqual,randomUUID } from 'node:crypto';
import { mkdir,readFile,writeFile,rename,readdir,stat,open,rm,appendFile } from 'node:fs/promises';
import { join } from 'node:path';
import { hostname } from 'node:os';
import { once } from 'node:events';
import { serviceUrl,chatUrl,limitedJson } from '../dsh-game-services/client.mjs';
import { createOverlayService } from './overlay-state.mjs';
import { createPhoneSync } from './phone-sync.mjs';
import {chatFailureMessage} from './chat-errors.mjs';
import {createUserMemory} from '../cloud-desktop/user-memory.mjs';
import { createTeamBridge } from '../team-room/bridge.mjs';
import { readTeamFlag, writeTeamFlag } from '../team-room/settings-flag.mjs';
import { savePort } from '../shared/port-preference.mjs';
import { createTeamLocalRoutes, serveTeamPage } from '../team-room/local-routes.mjs';
import { createDesktopExploration } from './exploration.mjs';
import { currentHeroSuggestion, currentModeSuggestion } from './exploration-evidence.mjs';
import { createShutdown } from '../cloud-desktop/shutdown.mjs';
// A cached navigation link is optional; an access-denied write must not take
// down the authenticated settings server. Never alter its ACL or expose URL.
export async function saveSettingsLink(path,url,writer=writeFile){
 try{await writer(path,url,{mode:0o600});return true;}
 catch(error){if(['EPERM','EACCES'].includes(error?.code))return false;throw error;}
}
const refs={local:'JINBAO_LOCAL_ACCESS_KEY',cloud:'JINBAO_SERVICE_TOKEN',byok:'JINBAO_USER_MODEL_API_KEY',speech:'JINBAO_USER_SPEECH_API_KEY',sync:'JINBAO_SYNC_TOKEN'};
const same=(a,b)=>typeof a==='string'&&a.length===b.length&&timingSafeEqual(Buffer.from(a),Buffer.from(b));
const send=(res,status,value,headers)=>{res.writeHead(status,{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store',...(headers??{})});res.end(JSON.stringify(value));};
const error=status=>Object.assign(Error('setup operation failed'),{status});
async function body(req,max=512*1024,onBytes){const declared=Number(req.headers['content-length']);if(Number.isFinite(declared)&&declared>max){onBytes?.(declared);req.resume();throw error(413);}let size=0;const chunks=[];for await(const c of req){size+=c.length;onBytes?.(size);if(size>max)throw error(413);chunks.push(c);}try{const b=JSON.parse(Buffer.concat(chunks));if(!b||typeof b!=='object'||Array.isArray(b))throw 0;return b;}catch{throw error(400);}}
export async function createSetupServer({credentials,stateDir,port=3084,coachPort=3081,serviceBaseUrl='https://api.jinbaoai.top',fetchImpl=fetch,cloudAgent,localAgent,runtimeId,prepareModel,onModelChange,updateController,observation,nativeInstaller,logSource,userMemory,activity,thinking=null,diagnostics,speech,diary,canAutoRequest,teamRooms=false,teamHostPreview=false,teamCacheStore,teamCacheReports,teamUsageOutbox,teamUsageError=false,teamCacheError=false,storage,danmakuFactory=createBilibiliDanmaku,audienceAgent=null}) {
 if(!Number.isInteger(coachPort)||coachPort<1||coachPort>65535)throw Error('Invalid coach port');
 const coachOrigin='http://127.0.0.1:'+coachPort;
 const service=serviceUrl(serviceBaseUrl),nonce=randomBytes(32).toString('hex');
 await mkdir(join(stateDir,'logs'),{recursive:true});
 const filename=join(stateDir,'settings.json');
 let config={mode:'cloud',baseUrl:'',model:''};
 try{config={...config,...JSON.parse(await readFile(filename,'utf8'))};}catch(e){if(e.code!=='ENOENT')throw Error('Invalid Jinbao settings file');}
 let local=(await credentials.resolve(refs.local))?.value;
 if(!local){local=randomBytes(32).toString('hex');await credentials.set(refs.local,local);}
 let pairing=null,mutation=Promise.resolve(),accepting=true;
 let wechat={enabled:false,checkedAt:0};
 let email={enabled:false,checkedAt:0};
 let nextRenewAttempt=0;
 let nextSyncRenewAttempt=0;
 let pairingUpgrade=null,syncForgotten=false,nextPairUpgradeAttempt=0;
 try{syncForgotten=JSON.parse(await readFile(join(stateDir,'sync-forgotten.json'),'utf8')).forgotten===true;}catch{}
 const locked=fn=>{if(!accepting)return Promise.reject(error(409));const next=mutation.then(fn);mutation=next.catch(()=>{});return next;};
 const resolve=async key=>(await credentials.resolve(refs[key]))?.value;
 // 探索记录改为本地版：不联网、不上传、没有排行榜（排行榜/跨设备同步才需要服务器）。
const explorationCatalog=JSON.parse(readFileSync(new URL('./exploration-catalog.json',import.meta.url),'utf8'));
const exploration=createLocalExploration({stateDir,catalog:explorationCatalog});
 // 装备图标：首次按 id 从公开 CDN 拉一张并缓存到状态目录，之后完全本地读取。
 const itemIcons=createItemIconStore({stateDir});
 // 批注追加式存储；高光截图默认开启（只截游戏画面、本机存储、可关闭）。
 const annotations = createAnnotations({ stateDir });
 const highlights = createHighlights({ stateDir, enabled: () => highlightSettings.enabled });
 const highlightSettings = { enabled: true };
 try { const saved = JSON.parse(await readFile(join(stateDir, 'highlights.json'), 'utf8')); if (typeof saved?.enabled === 'boolean') highlightSettings.enabled = saved.enabled; } catch {}

// 打完一局自动记录探索足迹：每 20 秒看一眼当前对局，只在本局英雄/模式已确定时写入，
// 记录本身幂等，重启后也不会重复计数。
try{
 const explorationTicker=setInterval(()=>{try{
  const view=overlay?.view?.();
  if(!view||view.game!=='lol')return;
  // 注意：投影视图里的 events / augments 是渲染用字符串，不是数组；
  // 从这里 map 会抛 TypeError，被外层 catch 吞掉，导致回忆一条都写不进去（实测三局全丢）。
  // 胜负与高光改由 recordMatch 自己读本局日志得到。
  exploration.recordMatch(view).catch(()=>{});
 }catch{}},20000);
 explorationTicker.unref?.();
}catch{}
  // ── 主播模式（B站弹幕）──────────────────────────────
  // 默认关闭；开关/房间号/触发方式存 stream.json，与 settings.json 分开，避免影响现有设置。
  const streamFile = join(stateDir, 'stream.json');
  let streamState = { enabled: false, roomId: '', trigger: 'at', showNick: true, reply: true, status: 'idle', lastError: '' };
  try { streamState = { ...streamState, ...JSON.parse(await readFile(streamFile, 'utf8')) }; } catch {}
  streamState.status = 'idle';
  streamState.lastError = '';
  let streamBridge = null;
  let streamRoomRenewTimer = null;
  const audienceResponder=createAudienceResponder({agent:audienceAgent});
  let streamMetrics={received:0,accepted:0,filtered:0,replied:0,logErrors:0,lastReceivedAt:null,lastFilterReason:'',lastReplySource:''};
  let streamStartRevision = 0;
  const viewerFilter = createViewerFilter({ trigger: streamState.trigger || 'at' });
  const saveStream = async next => {
    streamState = { ...streamState, ...next };
    viewerFilter.configure?.({ trigger: streamState.trigger || 'at' });
    // 运行状态（status/lastError）是瞬时的，不落盘：否则重启后会出现
    // 「开关关着、状态灯却显示已就绪」这种自相矛盾的显示。
    const { status, lastError, ...persisted } = streamState;
    await writeFile(streamFile + '.tmp', JSON.stringify(persisted), { mode: 0o600 });
    await rename(streamFile + '.tmp', streamFile);
  };
  const stopStream = async ({unbind=false}={}) => {
    audienceResponder.bind('');
    clearInterval(streamRoomRenewTimer);streamRoomRenewTimer=null;
    if(unbind)await audienceResponder.configureRoom('');
    const revision = ++streamStartRevision;
    const previous = streamBridge;
    streamBridge = null;
    try { previous?.stop(); } catch {}
    streamState.status = 'idle';
    return revision;
  };
  const streamFacts = () => {
    // 观众应答只读当前视图，不额外调模型。
    try {
      const view = overlay?.view?.();
      if (!view) return {};
      const live = view.liveStats ?? {};
      const kda = String(live.kda ?? '').match(/(\d+)\s*\/\s*(\d+)\s*\/\s*(\d+)/);
      return {
        champion: String(live.champion ?? view.selfChampion ?? ''),
        kda: kda ? [Number(kda[1]), Number(kda[2]), Number(kda[3])] : null,
        gold: Number(live.gold) || null,
        items: view.viewerFacts?.items ?? [],
        augments: view.viewerFacts?.augments ?? [],
        enemies: view.viewerFacts?.enemies ?? [],
      };
    } catch { return {}; }
  };
  const startStream = async () => {
    if (!streamState.enabled || !streamState.roomId) { await stopStream({unbind:true});return; }
    const revision = await stopStream();
    if(revision !== streamStartRevision) return;
    audienceResponder.bind(streamState.roomId);
    const roomId=String(streamState.roomId);
    void audienceResponder.configureRoom(streamState.reply===false?'':roomId).then(result=>{
      if(revision===streamStartRevision)streamState.audienceRoomBound=result.configured===true;
    });
    streamMetrics={received:0,accepted:0,filtered:0,replied:0,logErrors:0,lastReceivedAt:null,lastFilterReason:''};
    const bridge = danmakuFactory({
      roomId: String(streamState.roomId),
      onStatus: status => {
        if (streamBridge !== bridge) return;
        streamState.status = status.state;
        if (status.error) streamState.lastError = status.error;
        else if (status.state === 'authorized') streamState.lastError = '';
      },
      onMessage: async message => {
        if (streamBridge !== bridge || !streamState.enabled) return;
        streamMetrics.received++;streamMetrics.lastReceivedAt=Date.now();
        const verdict = viewerFilter.check(message);
        if (!verdict.accept){streamMetrics.filtered++;streamMetrics.lastFilterReason=verdict.reason??'filtered';return;}
        streamMetrics.accepted++;
        const currentView=overlay?.view?.();
        const boundGame=currentView?.game||'lol',boundMatch=currentView?.match||null;
        const viewerMessageId=randomUUID();
        const at = Date.now();
        const row = {
          game: boundGame, match:boundMatch,viewerMessageId,t: at, kind: 'viewer_message', platform: message.platform,
          user: streamState.showNick === false ? '观众' : message.user,
          text: message.text, superChat: message.superChat === true, price: message.price ?? 0,
        };
        try { await appendFile(join(stateDir, 'logs', 'viewer.jsonl'), JSON.stringify(row) + '\n', { mode: 0o600 }); } catch {streamMetrics.logErrors++;}
        const latestView=overlay?.view?.();
        if(streamBridge!==bridge||!streamState.enabled||(latestView?.match||null)!==boundMatch||(latestView?.game||'lol')!==boundGame)return;
        if (streamState.reply === false) return;
        const selectedRole=speech?.role?.()??'jinbao';
        const response=await audienceResponder.reply(message.text,{...latestView,viewerFacts:{...latestView?.viewerFacts,...streamFacts()}},selectedRole);
        if(streamBridge!==bridge||!streamState.enabled||(overlay?.view?.()?.match||null)!==boundMatch
          ||(overlay?.view?.()?.game||'lol')!==boundGame||(speech?.role?.()??'jinbao')!==selectedRole)return;
        const answer = response?.text;
        if (!answer) return;
        const reply = {
          game: boundGame,match:boundMatch,viewerMessageId,t: Date.now(), kind: 'viewer_reply', broadcast: answer,
          viewerReply: true, noSpeech: true, user: row.user, question: message.text,
        };
        try { await appendFile(join(stateDir, 'logs', 'coach_broadcasts.jsonl'), JSON.stringify(reply) + '\n', { mode: 0o600 });streamMetrics.replied++;streamMetrics.lastReplySource=response.source==='agent'?'agent':'local'; } catch {streamMetrics.logErrors++;}
      },
    });
    streamBridge = bridge;
    if(streamState.reply!==false){
      streamRoomRenewTimer=setInterval(()=>{
        if(streamBridge!==bridge||!streamState.enabled)return;
        void audienceResponder.configureRoom(String(streamState.roomId));
      },45*60*1000);
      streamRoomRenewTimer.unref?.();
    }
    try { await bridge.start(); }
    catch (error) { if(streamBridge === bridge){streamState.status = 'error'; streamState.lastError = String(error?.message ?? error).slice(0, 120);} }
  };
  try { if (streamState.enabled && streamState.roomId) void startStream(); } catch {}

 async function saveConfig(next){await writeFile(filename+'.tmp',JSON.stringify(next),{mode:0o600});await rename(filename+'.tmp',filename);config=next;}
 async function acceptCloud(result){
  if(typeof result.sessionToken!=='string'||!/^j[cdw]_[a-f0-9]{64}$/.test(result.sessionToken))throw error(502);
  const previous=await resolve('cloud');
  await credentials.set(refs.cloud,result.sessionToken);
  if(previous&&previous===await resolve('sync')&&result.sessionToken.startsWith('jd_'))await acceptSync(result);
  nextRenewAttempt=0;
  // 新登录/续期成功后必须清掉旧的“需要重新登录”记录：否则设置页会继续显示
  // “自动续期连续失败 N 次，请重新登录”，用户以为刚登录没生效。
  cloudRenew={state:'idle',at:Date.now(),status:null,code:null,failures:0};
  await rm(join(stateDir,'cloud-renew.json'),{force:true}).catch(()=>{});
  if(Number.isFinite(result.expiresIn)&&result.expiresIn>0&&result.expiresIn<=2592000){
   await writeFile(join(stateDir,'cloud-login.json'),JSON.stringify({expiresAt:Date.now()+result.expiresIn*1000,renewAfter:Date.now()+86400000}));
   await writeFile(join(stateDir,'cloud-session.json'),JSON.stringify({expiresAt:Date.now()+result.expiresIn*1000,remainingMs:result.expiresIn*1000,state:'idle',checkedAt:Date.now()},{mode:0o600})).catch(()=>{});
  }else await rm(join(stateDir,'cloud-login.json'),{force:true});
  // A deliberate BYOK choice survives account linking. New installations default to cloud.
  if(config.mode!=='byok')await saveConfig({mode:'cloud',baseUrl:'',model:''});
  pairing=null;
 }
 async function acceptSync(result){
  if(typeof result.sessionToken!=='string'||!/^j[dp]_[a-f0-9]{64}$/.test(result.sessionToken))throw error(502);
  await credentials.set(refs.sync,result.sessionToken);nextSyncRenewAttempt=0;nextPairUpgradeAttempt=0;
  syncForgotten=false;await rm(join(stateDir,'sync-forgotten.json'),{force:true});
  if(Number.isFinite(result.expiresIn)&&result.expiresIn>0&&result.expiresIn<=2592000){
   await writeFile(join(stateDir,'sync-login.json'),JSON.stringify({expiresAt:Date.now()+result.expiresIn*1000,renewAfter:Date.now()+86400000}));
  }else await rm(join(stateDir,'sync-login.json'),{force:true});
 }
 async function acceptLinkedLogin(result,login=false){
  const current=await resolve('cloud');
  await acceptSync(result);
  // Existing trial/activation billing stays independent of WeChat device association.
  if(login&&!current?.startsWith('jc_'))await acceptCloud(result);
  pairing=null;void phoneSync.enable().catch(()=>{});
 }
 // Renewal used to live only inside GET /api/status, so a user who never opened the
 // settings page never renewed: cloud-login.json kept its login-time renewAfter, the
 // token expired unnoticed and every model call started failing with 401. It also
 // required now<expiresAt, which made a just-expired token unrecoverable without a
 // fresh login, and the failure was swallowed by a bare catch. The renewal now runs on
 // a background timer, is attempted once past renewAfter even if already expired, and
 // records its outcome so the failure can be surfaced instead of staying silent.
 let cloudRenew={state:'idle',at:0,status:null,failures:0};
 // 续期结果落盘，重启后仍能提示“需要重新登录”，而不是每次重启都忘记失败过。
 try{const saved=JSON.parse(await readFile(join(stateDir,'cloud-renew.json'),'utf8'));if(saved&&Number.isFinite(saved.failures))cloudRenew={...cloudRenew,...saved};}catch{}
 async function renewCloudSession({force=false}={}){
  if((cloudRenew.state==='expired'||cloudRenew.state==='invalid')&&!force)return cloudRenew;
  const token=await resolve('cloud');
  if(!token){cloudRenew={state:'absent',at:Date.now(),status:null,failures:0};return cloudRenew;}
  let lifetime=null;
  try{lifetime=JSON.parse(await readFile(join(stateDir,'cloud-login.json'),'utf8'));}catch{}
  const now=Date.now();
  if(!force&&!(lifetime&&Number.isFinite(lifetime.renewAfter)&&now>lifetime.renewAfter))return cloudRenew;
  if(!force&&now<nextRenewAttempt)return cloudRenew;
  nextRenewAttempt=now+300000;
  try{
   await locked(async()=>{
    const current=await resolve('cloud');
    if(current!==token)return;
    await acceptCloud(await remote('/desktop/auth/session/renew',current,{}));
   });
   cloudRenew={state:'renewed',at:Date.now(),status:200,failures:0};
   await writeFile(join(stateDir,'cloud-renew.json'),JSON.stringify(cloudRenew),{mode:0o600}).catch(()=>{});
  }catch(error){
   const status=Number.isFinite(error?.status)?error.status:null;
   // 401/403 有两种含义：只是“续期这条路”被拒（token 本身还能用），或者 token 已被
   // 服务端撤销/过期（只能重新登录）。差别决定用户是“先继续玩”还是“现在去登录”，
   // 所以这里用 /desktop/account 实测一次，而不是按失败次数猜。
   let remoteCode=typeof error?.remoteCode==='string'?error.remoteCode:null;
   let invalid=false;
   if(status===401||status===403){
    try{await remote('/desktop/account',token);}
    catch(probe){
     const probeStatus=Number.isFinite(probe?.status)?probe.status:null;
     if(probeStatus===401||probeStatus===403){invalid=true;if(typeof probe?.remoteCode==='string')remoteCode=probe.remoteCode;}
    }
   }
   // 401/403 且账号接口也拒绝，才是服务端最终答案：这个 token 再也续不回来。
   cloudRenew={state:invalid?'invalid':status===401||status===403?'expired':'failed',at:Date.now(),status,code:remoteCode??null,failures:(Number(cloudRenew.failures)||0)+1};
   await writeFile(join(stateDir,'cloud-renew.json'),JSON.stringify(cloudRenew),{mode:0o600}).catch(()=>{});
  }
  return cloudRenew;
 }
 // 模型请求已经实测拿到 401 时，不再等下一次续期：立刻标记，让悬浮窗/设置页在
 // 玩家重新登录前一直显示原因，而不是一条普通的“模型请求失败”。
 async function markAuthInvalid(remoteCode){
  cloudRenew={state:'invalid',at:Date.now(),status:401,code:typeof remoteCode==='string'?remoteCode.slice(0,80):null,failures:(Number(cloudRenew.failures)||0)+1};
  await writeFile(join(stateDir,'cloud-renew.json'),JSON.stringify(cloudRenew),{mode:0o600}).catch(()=>{});
  return cloudRenew;
 }
 async function syncToken(){
  let token=await resolve('sync')??(syncForgotten?null:await resolve('cloud'));
  if(token?.startsWith('jp_'))return token;
  if(!token?.startsWith('jd_'))return null;
  if(Date.now()>=nextPairUpgradeAttempt){
   if(!pairingUpgrade)pairingUpgrade=(async()=>{
    nextPairUpgradeAttempt=Date.now()+300000;
    try{
     const device=JSON.parse(await readFile(join(stateDir,'sync-device.json'),'utf8'));
     const remembered=await remote('/desktop/auth/pair/remember',token,{deviceId:device.id});
     if(!/^jp_[a-f0-9]{64}$/.test(remembered.sessionToken??''))return;
     if((await resolve('sync')??await resolve('cloud'))===token&&!syncForgotten)await acceptSync(remembered);
    }catch{} // An older server or temporary outage retains the existing pairing.
   })().finally(()=>{pairingUpgrade=null;});
   await pairingUpgrade;
   token=await resolve('sync')??(syncForgotten?null:await resolve('cloud'));
   if(token?.startsWith('jp_'))return token;
  }
  try{
   const path=join(stateDir,await resolve('sync')?'sync-login.json':'cloud-login.json');
   const lifetime=JSON.parse(await readFile(path,'utf8'));
   if(Date.now()>lifetime.renewAfter&&Date.now()<lifetime.expiresAt&&Date.now()>=nextSyncRenewAttempt){
    await locked(async()=>{
     const current=await resolve('sync')??await resolve('cloud');
     if(current!==token||Date.now()<nextSyncRenewAttempt)return;
     nextSyncRenewAttempt=Date.now()+300000;
     const result=await remote('/desktop/auth/session/renew',current,{});
     if(current===await resolve('cloud'))await acceptCloud(result);
     await acceptSync(result);
    });token=await resolve('sync')??await resolve('cloud');
   }
  }catch{}
  return token;
 }
 async function remote(path,token,data){
  const response=await fetchImpl(new URL(path,service),{method:data===undefined?'GET':'POST',headers:{...(token?{Authorization:'Bearer '+token}:{}),...(data===undefined?{}:{'Content-Type':'application/json'})},...(data===undefined?{}:{body:JSON.stringify(data)}),redirect:'error',signal:AbortSignal.timeout(10000)});
  if(!response.ok){
   // 服务端会给出 invalid_or_expired_code 这类具体原因；只留 401 的话，既解释不清
   // “为什么掉登录”，也没法在设置页区分“该重新登录”还是“稍后再试”。
   let remoteCode=null;
   try{const raw=await response.text();if(raw&&raw.length<=2048){const parsed=JSON.parse(raw);const value=typeof parsed?.error==='string'?parsed.error:parsed?.error?.code;if(typeof value==='string'&&/^[A-Za-z0-9_.-]{1,80}$/.test(value))remoteCode=value;}}catch{}
   const failure=error(response.status);if(remoteCode)failure.remoteCode=remoteCode;throw failure;
  }
  return limitedJson(response,16384);
 }
 async function diagnostic(){
  const files=(await readdir(join(stateDir,'logs'))).filter(n=>n.endsWith('.jsonl')&&!n.startsWith('coach_'));
  let recent=null;
  for(const name of files){const info=await stat(join(stateDir,'logs',name));if(!recent||info.mtimeMs>recent.modifiedAt)recent={name,modifiedAt:info.mtimeMs,bytes:info.size};}
  let validTail=false;
  if(recent&&recent.bytes){const f=await open(join(stateDir,'logs',recent.name),'r');try{const n=Math.min(recent.bytes,65536),buffer=Buffer.alloc(n);await f.read(buffer,0,n,recent.bytes-n);const lines=buffer.toString('utf8').trim().split('\n');if(recent.bytes>n)lines.shift();validTail=lines.slice(-10).every(line=>{try{return !!JSON.parse(line);}catch{return false;}});}finally{await f.close();}}
  let coachReady=!!cloudAgent&&config.mode==='cloud'||!!localAgent&&config.mode==='byok';if(!coachReady&&runtimeId!=='standalone')try{const r=await fetchImpl(coachOrigin+'/coach/state',{headers:{Authorization:'Bearer '+local},signal:AbortSignal.timeout(2000),redirect:'error'});if(r.ok)coachReady=(await limitedJson(r,1024*1024)).monitor?.ready===true;else await r.body?.cancel();}catch{}
  const snapshot=overlay.view();
  return {logsDir:join(stateDir,'logs'),logCount:files.length,recent,validTail,coachReady,
   activeGame:snapshot.game,activeMatch:snapshot.match,matchActive:!!snapshot.match&&snapshot.gameTime!=='等待对局'&&!snapshot.ended&&Date.now()-snapshot.updatedAt<30000,updateBlocked:!!snapshot.match&&!snapshot.ended&&(snapshot.gameTime!=='等待对局'||snapshot.phase==='ChampSelect')&&Date.now()-snapshot.updatedAt<30000};
 }
 // 经验库：每局结束自动沉淀（JINBAO_EXPERIENCE=off 可关闭）。目录跟状态目录走，不新增配置。
const experienceStore=createExperienceStore({dir:join(stateDir,'experience'),
 // 学到的东西直接进悬浮窗的智能体动态，让玩家看见系统刚学到了什么（失败绝不影响入库）。
 onLearn:(event)=>{try{if(activity&&activity.isEnabled&&activity.isEnabled()&&activity.note)activity.note({task:'learn',topic:'learn',label:event.text,clock:''});}catch{}}});
// 私有经验的归属：默认本机单人；将来接账号时换成账号标识。
const PLAYER_ID=String(process.env.JINBAO_PLAYER_ID||'local');
const publicLibrary=createPublicLibrary({dir:join(stateDir,'experience','community')});
const experienceRuntime=createExperienceRuntime({store:experienceStore,enabled:String(process.env.JINBAO_EXPERIENCE??'on').toLowerCase()!=='off'});
// 社区经验同步：只有配置了地址才启动；默认完全静默，离线也不影响任何本地功能。
const publicExperienceUrl=String(process.env.JINBAO_PUBLIC_EXPERIENCE_URL??'').trim();
if(publicExperienceUrl){
 const syncOnce=()=>{syncPublicMemory({store:experienceStore,dir:join(stateDir,'experience'),baseUrl:publicExperienceUrl,patch:String(process.env.JINBAO_GAME_PATCH??'')||null}).catch(()=>{});};
 const syncTimer=setInterval(syncOnce,30*60*1000);
 // 局内自动探索打点：此前 markSuggestion 只有接口、没有任何调用方，
 // 于是玩多少局图鉴都是空的。这里在每局确认英雄后自动记一次英雄与模式。
 const markedMatches=new Set();
 const markTimer=setInterval(()=>{void (async()=>{
  try{
   const view=overlay.view();
   const hero=currentHeroSuggestion(view);
   if(!hero||!hero.matchKey||markedMatches.has(hero.matchKey))return;
   await exploration.mark('lol_pc','','英雄',hero.entity,true);
   const mode=currentModeSuggestion(view);
   if(mode)await exploration.mark('lol_pc','','模式',mode.entity,true);
   markedMatches.add(hero.matchKey);
   if(markedMatches.size>200)markedMatches.clear();
  }catch{}
 })();},20000);markTimer.unref();

 syncTimer.unref?.();
 setTimeout(syncOnce,5000).unref?.();
}
const overlay=await createOverlayService({stateDir,activity,canAutoRequest,experience:experienceRuntime,
  agentChat:async request=>{
   if(config.mode==='demo')throw error(409);
   if(config.mode==='cloud'&&cloudAgent)return cloudAgent.ask(request);
   if(config.mode==='byok'&&localAgent)return localAgent.ask(request);
   let response;
   try { response=await fetchImpl(coachOrigin+'/coach/chat',{method:'POST',headers:{Authorization:'Bearer '+local,'Content-Type':'application/json'},body:JSON.stringify(request),redirect:'error',signal:AbortSignal.timeout(300000)}); }
   catch { throw error(503); }
   if(!response.ok){await response.body?.cancel();throw error(response.status);}
   const result=await limitedJson(response,64*1024);
   if(typeof result.answer!=='string'||!result.answer.trim())throw error(502);
   return result.answer;
  },
  // Only the BYOK route can attach images today: it already talks to the user's
  // own chat endpoint, which may accept image_url blocks. The cloud and legacy
  // gateways only take text turns, so there the watcher's own decision stands.
  agentImage:async request=>{
   if(config.mode==='byok'&&typeof localAgent?.askImage==='function')return localAgent.askImage(request);
   throw error(503);
  },
  search:async query=>{const token=await resolve('cloud');if(!token)throw error(401);return remote(runtimeId==='standalone'?'/desktop/agent-preview/knowledge':'/site/search',token,query);},
 });
 const phoneSync=await createPhoneSync({stateDir,view:overlay.view,ask:overlay.ask,getToken:syncToken,serviceBaseUrl:service,fetchImpl});
 // 装备图标提前采集：空闲时把随包映射里的全部图标缓存到状态目录，
 // 第一次遇到某件装备就能立即显示；对局中暂停，断网/连续失败会退避。
 const itemIconPrefetch={task:null,done:false,retryAt:0,timer:null};
 const itemGameActive=()=>{try{const view=overlay.view();return !!view.match&&!view.ended&&(view.gameTime!=='等待对局'||view.phase==='ChampSelect')&&Date.now()-view.updatedAt<30000;}catch{return false;}};
 const warmItemIcons=async()=>{
  if(itemIconPrefetch.done||itemIconPrefetch.task||Date.now()<itemIconPrefetch.retryAt)return;
  if(itemGameActive())return;
  itemIconPrefetch.task=(async()=>{
   try{
    const result=await itemIcons.prefetch({concurrency:3,spacingMs:25,shouldStop:itemGameActive});
    if(result.stopped)itemIconPrefetch.retryAt=Date.now()+5*60*1000;
    // 个别图标在 CDragon 上本来就可能缺失，不值得每 10 分钟重试整轮。
    else if(result.failed>2)itemIconPrefetch.retryAt=Date.now()+10*60*1000;
    else itemIconPrefetch.done=true;
   }catch{itemIconPrefetch.retryAt=Date.now()+10*60*1000;}
  })().finally(()=>{itemIconPrefetch.task=null;});
 };
 // 测试会注入假的 fetchImpl：不在这里发真实网络请求。真实运行默认开启。
 if(fetchImpl===fetch&&!process.env.NODE_TEST_CONTEXT){
  itemIconPrefetch.timer=setInterval(()=>{void warmItemIcons();},30000);itemIconPrefetch.timer.unref?.();
  setTimeout(()=>{void warmItemIcons();},8000).unref?.();
 }
 const memories=userMemory??createUserMemory({stateDir});
 // 开黑桥可以随时建/拆：设置页打开开关就立刻生效，不用重启。
 const teamOptions={stateDir,serviceBaseUrl:service,getToken:()=>resolve('cloud'),getFacts:()=>overlay.getTeamFacts(),fetchImpl,
  localHost:teamHostPreview&&runtimeId==='standalone'?{credentials,getConfig:async()=>({...config}),getKey:()=>resolve('byok'),cacheStore:teamCacheStore,cacheReports:teamCacheReports,usageOutbox:teamUsageOutbox}:undefined,
  applyConfirmation:input=>input.dismiss||input.timeoutDefault?overlay.confirm(input):overlay.confirmTeamSelection(input)};
 let team=null,teamRoutes=null;
 async function setTeamEnabled(enabled){
  if(enabled&&!team){team=await createTeamBridge(teamOptions);teamRoutes=createTeamLocalRoutes(team);}
  else if(!enabled&&team){const previous=team;team=null;teamRoutes=null;try{await previous.close();}catch{}}
  return !!team;
 }
 if(teamRooms)await setTeamEnabled(true);
 const server=http.createServer(async(req,res)=>{
  const expectedHost='127.0.0.1:'+server.address().port;
  if(req.headers.host!==expectedHost){send(res,403,{error:'invalid_host'});return;}
  res.setHeader('X-Content-Type-Options','nosniff');res.setHeader('Referrer-Policy','no-referrer');
  try{
   if(req.url==='/v1/chat/completions'&&req.method==='POST'){
    if(!same(req.headers.authorization,'Bearer '+local))throw error(401);
    const diagnostic={at:Date.now(),bytes:0};
    res.once('finish',()=>{void writeFile(join(stateDir,'model-proxy-diagnostics.json'),JSON.stringify({...diagnostic,status:res.statusCode})).catch(()=>{});});
    const b=await body(req,1024*1024,size=>diagnostic.bytes=size);if(!Array.isArray(b.messages))throw error(400);
    const textOnly={...b,messages:b.messages.map(m=>({...m,content:Array.isArray(m.content)?m.content.map(p=>p?.type==='image_url'?{type:'image_url',image_url:{url:'[inline image]'}}:p):m.content}))};
    if(Buffer.byteLength(JSON.stringify(textOnly))>512*1024)throw error(413);
    diagnostic.messageCount=b.messages.length;diagnostic.toolCount=Array.isArray(b.tools)?b.tools.length:0;diagnostic.systemBytes=Buffer.byteLength(JSON.stringify(b.messages.filter(m=>m.role==='system')));
    // The gateway meters quota in bytes (prompt + tools + max_tokens + 256), so the
    // tool-schema cost has to be visible next to the message bytes.
    diagnostic.toolsBytes=Array.isArray(b.tools)?Buffer.byteLength(JSON.stringify(b.tools)):0;
    if(config.mode==='demo')throw error(409);
    const token=await resolve(config.mode==='byok'?'byok':'cloud');if(!token)throw error(401);
    const endpoint=config.mode==='byok'?chatUrl(config.baseUrl):new URL('/v1/chat/completions',service);
    if(config.mode==='byok'&&endpoint.origin===service.origin)throw error(400);
    const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),60000);
    res.on('close',()=>controller.abort());
    try{
     const upstream=await fetchImpl(endpoint,{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify({...b,model:config.mode==='byok'?config.model:'game-fast',max_tokens:Math.min(Number.isInteger(b.max_tokens)?b.max_tokens:2048,2048)}),redirect:'error',signal:controller.signal});
     if(!upstream.ok){
      // Keep the gateway's backoff hint. Rate limiting is by far the most common
      // upstream failure (2,993 responses in three days), and a caller can only pace
      // itself if the server's Retry-After survives this hop.
      const retryAfter=upstream.headers.get('retry-after');
      if(upstream.status===400){
       let problem;try{problem=await limitedJson(upstream,4096);}catch{}
       const code=problem?.error?.code,message=String(problem?.error?.message??'');
       if(['context_length_exceeded','context_window_exceeded','CONTEXT_WINDOW_EXCEEDED'].includes(code)||/maximum.{0,30}context|context.{0,30}(length|window).{0,30}(exceed|limit)/i.test(message)){
        diagnostic.errorCode='context_length_exceeded';send(res,400,{error:{type:'invalid_request_error',code:'context_length_exceeded',message:'maximum context length exceeded'}});return;
       }
      }else await upstream.body?.cancel();
      const wait=/^[0-9]{1,5}$/.test(String(retryAfter??''))&&Number(retryAfter)>0?String(retryAfter):null;
      throw Object.assign(error(upstream.status),wait?{retryAfter:wait}:{});
     }
     res.writeHead(200,{'Content-Type':b.stream?'text/event-stream':'application/json','Cache-Control':'no-store'});
     let bytes=0;for await(const chunk of upstream.body){bytes+=chunk.length;if(bytes>2*1024*1024)throw error(502);if(!res.write(chunk))await once(res,'drain',{signal:controller.signal});}res.end();
    }finally{clearTimeout(timer);}
    return;
   }
   if(team&&await serveTeamPage(req,res))return;
   if(req.method==='GET'&&['/exploration-poster.jpg','/exploration-icon.png'].includes(req.url)){
    res.writeHead(200,{'Content-Type':req.url.endsWith('.jpg')?'image/jpeg':'image/png','Cache-Control':'public, max-age=86400','X-Content-Type-Options':'nosniff'});
    res.end(await readFile(new URL('.'+req.url,import.meta.url)));return;
   }
   // 英雄头像本地缓存：/exploration-icon/<alias>.jpg
   // 首次请求时从公开 CDN 下载并写盘，之后只读本地文件，页面不再依赖外部网络。
   if(req.method==='GET'&&req.url.startsWith('/exploration-icon/')){
    const alias=decodeURIComponent(String(req.url.slice('/exploration-icon/'.length))).replace(/\.jpg$/i,'');
    if(!/^[A-Za-z0-9_.]{1,40}$/.test(alias)){send(res,400,{error:'bad alias'});return;}
    const iconDir=join(stateDir,'exploration-icons');await mkdir(iconDir,{recursive:true});
    const iconFile=join(iconDir,alias+'.jpg');
    let iconBytes=null;
     // 先读随包发布的图标（tools/dsh-onboarding/exploration-icons），命中就完全不联网。
     try{iconBytes=await readFile(new URL('./exploration-icons/'+alias+'.jpg',import.meta.url));}catch{}
    if(!iconBytes){
     try{const upstream=await fetch('https://ddragon.leagueoflegends.com/cdn/img/champion/tiles/'+alias+'_0.jpg');
      if(upstream.ok){iconBytes=Buffer.from(await upstream.arrayBuffer());await writeFile(iconFile,iconBytes);}}catch{}
    }
    if(!iconBytes){send(res,404,{error:'icon missing'});return;}
    res.writeHead(200,{'Content-Type':'image/jpeg','Cache-Control':'public, max-age=604800','Content-Length':iconBytes.length});
    res.end(iconBytes);return;
   }
   // 装备图标本地缓存：/item-icon/<id>.png。首次请求走 CDN 并落盘，之后不再联网。
   if(req.method==='GET'&&req.url.startsWith('/item-icon/')){
    const id=decodeURIComponent(String(req.url.slice('/item-icon/'.length))).replace(/\.png$/i,'');
    let icon=null;try{icon=await itemIcons.get(id);}catch{}
    if(!icon){send(res,404,{error:'icon missing'});return;}
    res.writeHead(200,{'Content-Type':icon.type,'Cache-Control':'public, max-age=604800','Content-Length':icon.bytes.length});res.end(icon.bytes);return;
   }
   if(req.method==='GET'&&req.url==='/exploration'){
    res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' blob: https://game.gtimg.cn; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"});
    res.end(await readFile(new URL('./exploration.html',import.meta.url)));return;
   }
   // 金宝日记：独立一页，读的是本机 diary 目录，不联网。
   if(req.method==='GET'&&req.url==='/diary'){
    res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"});
    res.end(await readFile(new URL('./diary.html',import.meta.url)));return;
   }
   // First-run guide: real overlay screenshots plus CSS transitions. The filenames are
   // an explicit allowlist so the route cannot read anything outside welcome/.
   if(req.method==='GET'&&req.url==='/welcome'){
    res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"});
    res.end(await readFile(new URL('./welcome.html',import.meta.url)));return;
   }
   if(req.method==='GET'&&req.url.startsWith('/welcome/')&&/\.(png|gif)$/.test(req.url)){
    const name=req.url.slice('/welcome/'.length);
    if(!['advice','augments','players','settings','collapsed','overlay-settings','overlay-modes'].includes(name.slice(0,-4)))throw error(404);
    res.writeHead(200,{'Content-Type':req.url.endsWith('.gif')?'image/gif':'image/png','Cache-Control':'public, max-age=86400','X-Content-Type-Options':'nosniff'});
    res.end(await readFile(new URL('./welcome/'+name,import.meta.url)));return;
   }
   if(req.method==='GET'&&(req.url==='/'||req.url==='/?page=voice')){
    res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"});
    res.end(await readFile(new URL('./settings.html',import.meta.url)));return;
   }
   // 允许本机页面自取 nonce：直接用无 hash 的地址打开时，所有 API 会因为缺 nonce 全部 403。
   // 只对回环地址开放，跨源请求仍然会被下面的 Origin 校验拦住。
   if(req.url==='/api/setup-nonce'&&req.method==='GET'){
    const remote=String(req.socket?.remoteAddress??'');
    if(!/^(127\.|::1$|::ffff:127\.)/.test(remote))throw error(403);
    send(res,200,{nonce});return;
   }
   if(!same(req.headers['x-jinbao-setup'],nonce)){send(res,403,{error:'设置页面已失效，请从金宝重新打开设置页面。'});return;}
   if(req.headers.origin&&req.headers.origin!=='http://'+expectedHost)throw error(403);
   // 测试功能开关：写文件，下次启动生效；这里只负责读写，不改变当前进程是否已启用。
   if(req.url==='/api/team/settings'&&(req.method==='GET'||req.method==='POST')){
    if(req.method==='GET'){send(res,200,{...await readTeamFlag(stateDir),active:!!team});return;}
    if(!String(req.headers['content-type']).startsWith('application/json'))throw error(400);
    const value=await body(req,512);
    if(typeof value.enabled!=='boolean'||Object.keys(value).length!==1)throw error(400);
    const flag=await writeTeamFlag(stateDir,{enabled:value.enabled});
    let live=!!team;
    if(flag.enabled!==live){
      try{live=await setTeamEnabled(flag.enabled);}
      catch(error){send(res,503,{...flag,active:!!team,error:'开黑队伍启动失败，稍后重试或重启金宝。'});return;}
    }
    send(res,200,{...flag,active:live,requiresRestart:false});return;
   }
   if(teamRoutes&&await teamRoutes(req,res))return;
   // 登录剩余有效期：设置页据此提示「还剩 X 小时，重启应用会自动续期」。
   if(req.url==='/api/login-lifetime'&&req.method==='GET'){
    let lifetime=null;try{lifetime=JSON.parse(await readFile(join(stateDir,'cloud-login.json'),'utf8'));}catch{}
    const expiresAt=lifetime&&Number.isFinite(Number(lifetime.expiresAt))?Number(lifetime.expiresAt):null;
    const failures=Number(cloudRenew.failures)||0;const invalid=cloudRenew.state==='invalid';
    send(res,200,{expiresAt,remainingMs:expiresAt?Math.max(0,expiresAt-Date.now()):null,state:cloudRenew.state,code:cloudRenew.code??null,tokenUsable:!invalid,failures,reauthRequired:invalid||(failures>=2&&cloudRenew.state==='expired')});
    return;
   }
   if(req.url==='/api/exploration/suggestion'&&req.method==='GET'){const view=overlay.view();send(res,200,{suggestion:currentHeroSuggestion(view),modeSuggestion:currentModeSuggestion(view)});return;}
   const detailUrl=new URL(req.url,'http://127.0.0.1');
   // 对局详情：回忆 + 当时的播报（云端与本地）+ 高光截图 + 批注
   if(detailUrl.pathname==='/api/match-detail'&&req.method==='GET'){
    const match=detailUrl.searchParams.get('match')??'';
    if(!match)throw error(400);
    const records=await (async()=>{try{return JSON.parse(await readFile(join(stateDir,'exploration','records.json'),'utf8'))}catch{return{matches:[]}}})();
    const memory=(records.matches??[]).find(row=>row.id===match)??null;
    const readLines=async name=>{try{return (await readFile(join(stateDir,'logs',name),'utf8')).split(String.fromCharCode(10)).filter(Boolean).map(line=>{try{return JSON.parse(line)}catch{return null}}).filter(Boolean)}catch{return[]}};
    const cloud=(await readLines('coach_broadcasts.jsonl')).filter(row=>row.match===match);
    const local=(await readLines('local-moments.jsonl')).filter(row=>row.match===match);
    const broadcasts=[...cloud,...local].map(row=>({at:typeof row.at==='number'?row.at:Date.parse(String(row.at??'')),text:String(row.broadcast??''),key:String(row.key??row.kind??''),local:row.local===true})).filter(row=>row.text&&Number.isFinite(row.at)).sort((a,b)=>a.at-b.at);
    const shots=await highlights.list(match);
    const notes=await annotations.list({match});
    send(res,200,{memory,broadcasts,shots,notes,tags:ANNOTATION_TAGS});return;
   }
   // 高光截图：列表 + 开关
   // 形象层：收起形态旁边的人物形象（默认开启，大小 28~96）
if(detailUrl.pathname==='/api/pet'&&req.method==='GET'){
 const petFile=join(stateDir,'pet.json');
 let pet={enabled:true,size:56,fullSize:210};
 try{const saved=JSON.parse(await readFile(petFile,'utf8'));if(typeof saved?.enabled==='boolean')pet.enabled=saved.enabled;if(Number.isFinite(Number(saved?.size)))pet.size=Math.min(96,Math.max(28,Number(saved.size)));if(Number.isFinite(Number(saved?.fullSize)))pet.fullSize=Math.min(260,Math.max(120,Number(saved.fullSize)));}catch{}
 send(res,200,pet);return;
}
if(detailUrl.pathname==='/api/pet'&&req.method==='POST'){
 const value=await body(req,1024);
 const pet={enabled:value.enabled!==false,size:Number.isFinite(Number(value.size))?Math.min(96,Math.max(28,Math.round(Number(value.size)))):56,fullSize:Number.isFinite(Number(value.fullSize))?Math.min(260,Math.max(120,Math.round(Number(value.fullSize)))):210};
 await writeFile(join(stateDir,'pet.json'),JSON.stringify(pet),{mode:0o600});
 send(res,200,{ok:true,...pet});return;
}
  if(detailUrl.pathname==='/api/storage'&&req.method==='GET'){if(!storage)throw error(503);send(res,200,await storage.report());return;}
  if(detailUrl.pathname==='/api/storage/cleanup'&&req.method==='POST'){if(!storage)throw error(503);const value=await body(req,1024);const target=String(value.target??'all');if(!['all','releases','memory','logs','legacy'].includes(target))throw error(400);send(res,200,await storage.cleanup(target));return;}
  if(detailUrl.pathname==='/api/storage/migrate'&&req.method==='POST'){if(!storage)throw error(503);const value=await body(req,2048);try{const result=await storage.migrate(value.path);send(res,202,result);setTimeout(()=>process.exit(0),1200);}catch(problem){send(res,problem.status||400,{error:problem.message||'迁移失败'});}return;}
if(detailUrl.pathname==='/api/highlights'&&req.method==='GET'){send(res,200,{enabled:highlightSettings.enabled,count:(await highlights.list()).length});return;}
   if(detailUrl.pathname==='/api/highlights'&&req.method==='POST'){const value=await body(req,1024);highlightSettings.enabled=value.enabled===true;await writeFile(join(stateDir,'highlights.json'),JSON.stringify({enabled:highlightSettings.enabled}),{mode:0o600});send(res,200,{ok:true,enabled:highlightSettings.enabled});return;}
   // 批注：追加与查询
   if(detailUrl.pathname==='/api/annotations'&&req.method==='POST'){const value=await body(req,4096);const entry=await annotations.add(value);send(res,200,{ok:true,entry});return;}
   if(detailUrl.pathname==='/api/annotations'&&req.method==='GET'){const match=detailUrl.searchParams.get('match')??'';const champion=detailUrl.searchParams.get('champion')??'';send(res,200,{notes:await annotations.list({match,match:match||undefined,champion:champion||undefined}),tags:ANNOTATION_TAGS});return;}
   // 高光图片（只允许读 highlights 索引里的文件）
   if(detailUrl.pathname==='/api/match-shot'&&req.method==='GET'){
    const match=detailUrl.searchParams.get('match')??'',file=detailUrl.searchParams.get('file')??'';
    const rows=await highlights.list(match);
    const hit=rows.find(row=>row.file===file);
    if(!hit)throw error(404);
    const data=await readFile(join(stateDir,'highlights',matchFolder(hit.match),hit.file));
    res.writeHead(200,{'Content-Type':'image/jpeg','Cache-Control':'private, max-age=86400','Content-Length':data.length});res.end(data);return;
   }
   if(req.url.startsWith('/api/diary')){
    if(!diary){send(res,503,{error:'日记还没准备好'});return;}
   if(req.url==='/api/diary'&&req.method==='GET'){
    const entries=await diary.list({limit:120});
    send(res,200,{enabled:(await diary.settings()).enabled,count:await diary.count(),entries});return;
   }
   if(req.url==='/api/diary'&&req.method==='DELETE'){send(res,200,{removed:await diary.removeAll()});return;}
   if(req.url==='/api/diary/settings'&&req.method==='POST'){
    if(!String(req.headers['content-type']).startsWith('application/json'))throw error(400);
    const value=await body(req,512);
    if(typeof value.enabled!=='boolean'||Object.keys(value).length!==1)throw error(400);
    send(res,200,await diary.setSettings({enabled:value.enabled}));return;
   }
   // 手动写一篇：只在设置页/调试时用，仍然受「一天最多一篇」和同一套校验约束。
   if(req.url==='/api/diary/write'&&req.method==='POST'){
    if(!String(req.headers['content-type']).startsWith('application/json'))throw error(400);
    await body(req,256);
    const written=await diary.tick({force:true});
    send(res,200,{written:(written??[]).map(entry=>({day:entry.day,title:entry.title,chars:entry.chars}))});return;
   }
   if(req.url.startsWith('/api/diary/on-this-day')&&req.method==='GET'){
    const url=new URL(req.url,'http://127.0.0.1');
    const day=url.searchParams.get('day')??'';
    if(!/^\d{4}-\d{2}-\d{2}$/.test(day))throw error(400);
    send(res,200,{entry:await diary.onThisDay(day)});return;
   }
   if(req.url.startsWith('/api/diary/')&&(req.method==='GET'||req.method==='DELETE')){
    const day=decodeURIComponent(req.url.slice('/api/diary/'.length));
    if(!/^\d{4}-\d{2}-\d{2}$/.test(day))throw error(400);
    if(req.method==='DELETE'){send(res,200,{removed:await diary.remove(day)});return;}
    const entry=await diary.get(day);
    if(!entry){send(res,404,{error:'那天她没动笔'});return;}
    send(res,200,{entry});return;
   }
   }
   if(req.url.startsWith('/api/exploration')){
    try{
     const url=new URL(req.url,'http://127.0.0.1');
     if(url.pathname!=='/api/exploration')throw error(404);
     if(req.method==='GET'){
      const game=url.searchParams.get('game')??'lol_pc',season=url.searchParams.get('season')??'',category=url.searchParams.get('category')??'英雄';
      send(res,200,await exploration.view(game,season,category));return;
     }
     if(req.method!=='POST'||!String(req.headers['content-type']).startsWith('application/json'))throw error(400);
     const value=await body(req,4096);let result;
     if(value.action==='mark'&&Object.keys(value).sort().join(',')==='action,category,entity,explored,game,season')result=await exploration.mark(value.game,value.season,value.category,value.entity,value.explored);
     else if(value.action==='markSuggestion'&&Object.keys(value).sort().join(',')==='action,alias,category,entity,game,matchKey,observedEntity,season'){
      const view=overlay.view(),current=value.category==='模式'?currentModeSuggestion(view):value.category==='英雄'?currentHeroSuggestion(view):null;
      if(!current||!value.matchKey||current.matchKey!==value.matchKey||current.entity!==value.observedEntity||current.alias!==value.alias||current.game!==value.game||current.season!==value.season||current.category!==value.category)throw error(409);
      result=await exploration.mark(value.game,value.season,value.category,value.entity,true);
     }
     else if(value.action==='participation'&&Object.keys(value).sort().join(',')==='action,enabled')result=await exploration.participation(value.enabled);
     else if(value.action==='sync'&&Object.keys(value).length===1)result=await exploration.sync();
     else if(value.action==='conflict'&&Object.keys(value).length===1)result=await exploration.conflict();
     else if(value.action==='resolve'&&Object.keys(value).sort().join(',')==='action,operationId,revision')result=await exploration.resolve(value.operationId,value.revision);
     else throw error(400);
     send(res,200,result);return;
    }catch(problem){
     const status=[400,401,403,404,409,413,429,502,503].includes(problem.status)?problem.status:503;
     const safe=/^(请先登录已验证的账号|登录账号已变化|服务器地址不可用|响应过大|服务响应异常|探索图鉴服务尚未开放，请稍后再试|账号身份无法确认|探索服务暂不可用|其他设备的数据已变化，需要检查差异|已退出探索榜|该图鉴暂未开放|探索记录无效|当前图鉴中没有该条目|本机探索记录过大|本机探索记录异常|账号身份已变化|待同步记录过多，请先同步|参与状态无效|请先参与探索榜|同步结果无法核验|当前没有可检查的冲突|冲突信息无效|数据再次变化，请重新检查差异)$/.test(problem.message)?problem.message:'探索服务暂不可用，请稍后重试';
     send(res,status,{error:safe});return;
    }
   }
   if(req.url==='/api/stream/recover'&&req.method==='POST'){
    if(Object.keys(await body(req,1024)).length)throw error(400);
    send(res,200,await audienceResponder.recover());return;
   }
   if(req.url==='/api/stream'&&req.method==='GET'){
    send(res,200,{enabled:streamState.enabled,roomId:streamState.roomId,trigger:streamState.trigger,showNick:streamState.showNick,reply:streamState.reply,status:streamState.status,lastError:streamState.lastError,metrics:{...streamMetrics},audienceAgent:audienceResponder.status()});
    return;
   }
   if(req.url==='/api/stream'&&req.method==='POST'){
    const value=await body(req,2048);
    const next={};
    if(value.enabled!==undefined)next.enabled=value.enabled===true;
    if(value.roomId!==undefined){
     const room=String(value.roomId).trim();
     if(room&&!/^[0-9]{1,12}$/.test(room))throw error(400);
     next.roomId=room;
    }
    if(value.trigger!==undefined){if(!['at','keyword','all'].includes(value.trigger))throw error(400);next.trigger=value.trigger;}
    if(value.showNick!==undefined)next.showNick=value.showNick===true;
    if(value.reply!==undefined)next.reply=value.reply===true;
    await locked(async()=>{await saveStream(next);await startStream();});
    send(res,200,{ok:true,status:streamState.status,error:streamState.lastError||''});
    return;
   }
   if(req.url==='/api/speech'&&req.method==='GET'){send(res,200,speech?{...speech.status(),keyConfigured:!!await resolve('speech')}:{supported:false});return;}
   if(req.url==='/api/speech'&&req.method==='POST'&&speech){await locked(async()=>{const value=await body(req,2048),key=value.apiKey;delete value.apiKey;if(key!==undefined&&(typeof key!=='string'||key.length>512||/[\r\n]/.test(key)))throw error(400);const result=await speech.configure(value);if(key!==undefined){if(key.trim())await credentials.set(refs.speech,key.trim());else await credentials.unset(refs.speech);}send(res,200,{...result,keyConfigured:!!await resolve('speech')});});return;}
   if(req.url==='/api/speech/preview'&&req.method==='POST'&&speech){await body(req,1024);send(res,200,speech.preview());return;}
   // 经验库：列出当前会注入的教训，以及一键否决。
  if(experienceRoute(req.method,req.url).action==='list'){
   const rows=experienceStore?await experienceStore.load():[];
   send(res,200,experienceListPayload(rows));return;
  }
  if(experienceRoute(req.method,req.url).action==='correct'){
   const value=correctRequest(await body(req,1024));
   const result=value.ok&&experienceStore?await experienceStore.correct(value.id,value.reason):value;
   send(res,200,result);return;
  }
  // 公有经验库：匿名化后的共享知识，任何人都能读，写入必须过闸门。
  if(publicLibraryRoute(req.method,req.url).action==='query'){
   send(res,200,{lessons:await publicLibrary.query(publicQueryParams(req.url))});return;
  }
  if(publicLibraryRoute(req.method,req.url).action==='upsert'){
   const payload=publicUpsertBody(await body(req,65536));
   send(res,200,await publicLibrary.upsert(payload.lessons));return;
  }
  // 私有经验 md：读出来给编辑器，写回去立刻生效（改 md 会退役旧条目、新增新条目）。
  if(mdEditRoute(req.method,req.url).action==='read'){
   const url=new URL(req.url,'http://127.0.0.1');const kind=String(url.searchParams.get('kind')??'');
   const file=join(stateDir,'experience','private',PLAYER_ID,kind+'.md');
   const text=await readFile(file,'utf8').catch(()=>'');
   send(res,200,{kind,mdText:text});return;
  }
  if(mdEditRoute(req.method,req.url).action==='write'){
   const parsed=mdEditBody(await body(req,16384));
   if(!parsed.ok){send(res,400,{error:parsed.reason});return;}
   const result=await experienceStore.applyMdEdit({kind:parsed.kind,player:PLAYER_ID,mdText:parsed.mdText,by:parsed.by,reason:parsed.reason});
   send(res,200,result);return;
  }
  // 聊天框是否展开：截图脚本每次会回报聊天区 OCR 读到的行数，这里给出人话结论。
 if(req.url==='/api/chat-status'&&req.method==='GET'){
  let value={};try{value=JSON.parse(await readFile(join(stateDir,'augment-diagnostics.json'),'utf8'));}catch{}
  const at=Number(value.at)||0,age=Date.now()-at;
  send(res,200,{available:Number(value.chatLines)>0,chatLines:Number(value.chatLines)||0,
   inGame:value.available===true&&value.foreground===true,fresh:age>=0&&age<120000,age,at:at||null});
  return;
 }
 if(req.url==='/api/diagnostics'&&req.method==='GET'){send(res,200,diagnostics?.status()??{recording:false,supported:false});return;}
   if(req.url==='/api/diagnostics/mark'&&req.method==='POST'&&diagnostics){const value=await body(req,1024);send(res,200,diagnostics.mark(value.kind));return;}
   if(req.url==='/api/diagnostics/export'&&req.method==='GET'&&diagnostics){res.setHeader('Content-Disposition','attachment; filename="jinbao-diagnostics.json"');send(res,200,await diagnostics.export());return;}
  if(req.url==='/api/diagnostics/upload'&&req.method==='POST'&&diagnostics){
    const token=await resolve('cloud');
    if(!token)throw error(401);
    const data=await diagnostics.export();
    let version=null;try{version=JSON.parse(await readFile(join(stateDir,'launcher-state.json'),'utf8')).version??null;}catch{}
    const payload={format:'jinbao-diagnostics-v1',createdAt:Date.now(),runtime:runtimeId??null,version,platform:process.platform,arch:process.arch,diagnostics:data};
    const encoded=JSON.stringify(payload);
    if(Buffer.byteLength(encoded)>12*1024*1024)throw error(413);
    let response;
    try{response=await fetchImpl(new URL('/desktop/agent-preview/diagnostics',service),{method:'POST',redirect:'error',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:encoded,signal:AbortSignal.timeout(30000)});}
    catch{throw error(503);}
    let result=null;try{result=await response.json();}catch{}
    if(!response.ok)throw error(response.status===429?429:502);
    send(res,200,{accepted:true,id:typeof result?.id==='string'?result.id:null,at:Number(result?.at)||Date.now(),bytes:Buffer.byteLength(encoded)});return;
  }
   const memoryPage=/^\/api\/memory\/(lol|wzry|generic)$/.exec(req.url);
   if(memoryPage&&req.method==='GET'){send(res,200,{game:memoryPage[1],preferences:await memories.list(memoryPage[1])});return;}
   if(req.url==='/api/overlay'&&req.method==='GET'){send(res,200,overlay.view());return;}
   // 显示设置：网页设置页读写，悬浮窗监听文件变化即时生效。
   if(req.url==='/api/display'&&req.method==='GET'){
    let value={mode:'large',subtitle:true,speech:false,width:260,clickThrough:true};
    try{value=JSON.parse(await readFile(join(stateDir,'overlay-display.json'),'utf8'));}catch{}
    send(res,200,value);return;
   }
   if(req.url==='/api/display'&&req.method==='POST'){
    if(!String(req.headers['content-type']).startsWith('application/json'))throw error(400);
    const input=await body(req,1024);
    const allowed=new Set(['mode','subtitle','speech','width','collapseStyle','clickThrough']);
    if(Object.keys(input).some((key)=>!allowed.has(key)))throw error(400);
    if(input.mode!==undefined&&!['large','narrow','silent'].includes(input.mode))throw error(400);
    if(input.subtitle!==undefined&&typeof input.subtitle!=='boolean')throw error(400);
    if(input.speech!==undefined&&typeof input.speech!=='boolean')throw error(400);
    if(input.width!==undefined&&!(Number.isInteger(input.width)&&input.width>=220&&input.width<=900))throw error(400);
if(input.clickThrough!==undefined&&typeof input.clickThrough!=='boolean')throw error(400);
    let current={mode:'large',subtitle:true,speech:false,width:260};
    try{current=JSON.parse(await readFile(join(stateDir,'overlay-display.json'),'utf8'));}catch{}
    const next={...current,...input,widthVersion:2};
    // 收起后形态：ball=圆形小球，bar-subtitle=窄条字幕，bar-scroll=窄条跑马灯
    if(input.collapseStyle!==undefined){
     if(!['ball','bar-subtitle','bar-scroll'].includes(input.collapseStyle))throw error(400);
     next.mode=input.collapseStyle==='ball'?'silent':'narrow';
     next.subtitle=input.collapseStyle!=='bar-scroll';
    }
    const target=join(stateDir,'overlay-display.json');
    const temp=target+'.'+Date.now()+'.tmp';
    await writeFile(temp,JSON.stringify(next));await rename(temp,target);
    send(res,200,next);return;
   }
   if(req.url==='/api/agent-activity'&&req.method==='GET'){send(res,200,activity?.status()??{supported:false,enabled:false});return;}
   if(req.url==='/api/agent-thinking'&&req.method==='GET'){send(res,200,thinking?.status()??{supported:false,enabled:false});return;}
   if(req.url==='/api/agent-thinking'&&req.method==='POST'){
    if(!thinking)throw error(409);if(!String(req.headers['content-type']).startsWith('application/json'))throw error(400);
    const value=await body(req,1024);if(Object.keys(value).length!==1||typeof value.enabled!=='boolean')throw error(400);
    send(res,200,await thinking.set(value.enabled));return;
   }
   if(req.url==='/api/agent-activity'&&req.method==='POST'){
    if(!activity)throw error(409);if(!String(req.headers['content-type']).startsWith('application/json'))throw error(400);
    const value=await body(req,1024);if(Object.keys(value).length!==1||typeof value.enabled!=='boolean')throw error(400);
    send(res,200,await activity.setEnabled(value.enabled));return;
   }
   if(req.url==='/api/observation/windows'&&req.method==='GET'&&observation){send(res,200,{windows:await observation.list()});return;}
    if(req.url==='/api/overlay/confirm'&&req.method==='POST'){const input=await body(req,4096);send(res,200,team&&!input.timeoutDefault&&team.canConfirmLocal(input.id)?await team.command('local-confirmation',input):await overlay.confirm(input));return;}
   if(['/api/overlay/ask','/api/overlay/refresh'].includes(req.url)&&req.method==='POST'){
    if(!String(req.headers['content-type']).startsWith('application/json'))throw error(400);
    const b=await body(req,8192);
    let result;
    try{result=req.url.endsWith('/ask')?await overlay.ask(b.question,b.topic):await overlay.refresh();}
    catch(e){const status=[400,401,403,409,429,502,503,504].includes(e.status)?e.status:503;send(res,status,{error:chatFailureMessage({...e,status})});return;}
    send(res,200,result??{refreshed:true});return;
   }
   if(req.url==='/api/advice'&&req.method==='GET'){
    let snapshot={};try{const state=join(stateDir,'coach_live_state.json');if((await stat(state)).size<=1024*1024)snapshot=JSON.parse(await readFile(state,'utf8'));}catch{}
    const reply=snapshot.lastReply;
    send(res,200,{text:typeof reply?.text==='string'?reply.text.slice(0,2000):'',updatedAt:Number.isFinite(reply?.at)?reply.at:null,game:typeof snapshot.game==='string'?snapshot.game.slice(0,32):null});return;
   }
   if(req.url==='/api/welcome/seen'&&req.method==='POST'){
    const value={at:Date.now(),version:typeof config?.version==='string'?config.version:null};
    await writeFile(join(stateDir,'welcome-seen.json'),JSON.stringify(value),{mode:0o600}).catch(()=>{});
    send(res,200,{seen:true,at:value.at});return;
   }
   if(req.url==='/api/status'&&req.method==='GET'){
    if(Date.now()-email.checkedAt>60000){try{const capability=await remote('/desktop/auth/email/capabilities');email={enabled:capability.enabled===true,checkedAt:Date.now()};}catch{email={enabled:false,checkedAt:Date.now()};}}
    if(Date.now()-wechat.checkedAt>60000){try{const capability=await remote('/desktop/auth/wechat/capabilities');wechat={enabled:capability.enabled===true,checkedAt:Date.now()};}catch{wechat={enabled:false,checkedAt:Date.now()};}}
    await renewCloudSession();
    let token=await resolve('cloud');let account=null,accountError=null;
    if(token)try{account=await remote('/desktop/account',token);}catch(e){accountError=e.status??503;}
    let update=null;
    try{const path=join(stateDir,'updates/status.json');if((await stat(path)).size<16384){const saved=JSON.parse(await readFile(path,'utf8'));update=Object.fromEntries(['state','version','currentVersion','message','at','notes','downloadedBytes','totalBytes','percent','bytesPerSecond','failedPhase','retryable'].filter(k=>saved[k]!==undefined).map(k=>[k,saved[k]]));}}catch{}
    let updateApply=null,updateResult=null;
    for(const [name,assign]of [['apply-status',v=>{updateApply=v;}],['result',v=>{updateResult=v;}]])try{const path=join(stateDir,'updates',name+'.json');if((await stat(path)).size<16384)assign(JSON.parse(await readFile(path,'utf8')));}catch{}
    let phoneCaptureEnabled=false;try{phoneCaptureEnabled=JSON.parse(await readFile(join(stateDir,'phone-capture.json'),'utf8')).enabled===true;}catch{}
    let pluginUpdatePending=false;let version=null;try{const launcher=JSON.parse(await readFile(join(stateDir,'launcher-state.json'),'utf8'));version=launcher.version??null;pluginUpdatePending=launcher.pluginUpdatePending===true;}catch{}
    let releaseNotes=null;try{const bundled=JSON.parse(await readFile(new URL('./release-notes.json',import.meta.url),'utf8'));if(bundled.version===version)releaseNotes=bundled.notes;}catch{}
    let maintenance=null;try{maintenance=JSON.parse(await readFile(join(stateDir,'maintenance-status.json'),'utf8'));}catch{}
    let emailDisplay=null;if(account?.loginMethod==='email')try{emailDisplay=JSON.parse(await readFile(join(stateDir,'email-account.json'),'utf8')).display;}catch{}
    send(res,200,{...config,settingsLinkSaved,welcomeSeen:await readFile(join(stateDir,'welcome-seen.json'),'utf8').then(()=>true,()=>false),agentActivity:activity?.status()??{supported:false,enabled:false},agentThinking:thinking?.status()??{supported:false,enabled:false},agentRuntime:runtimeId??(cloudAgent?'cloud-preview':'local-dsh'),observation:observation?.status(),logSource:logSource?.status(),nativeInstallation:nativeInstaller?.status(),version,pluginUpdatePending,phoneCaptureEnabled,emailEnabled:email.enabled,wechatEnabled:wechat.enabled,emailDisplay,cloudConfigured:!!token,byokConfigured:!!await resolve('byok'),account,accountError,cloudRenew,update,updateApply,updateResult,releaseNotes,maintenance,mobileUrl:new URL('/desktop/mobile',service).href,teamSupported:!!team,teamCache:teamCacheStore?{...teamCacheStore.status(),reports:teamCacheReports?.status()}:{supported:false,...(teamCacheError?{error:'cleanup_unavailable'}:{})},teamUsage:teamUsageOutbox?teamUsageOutbox.status():{supported:false,...(teamUsageError?{error:'usage_unavailable'}:{})},phoneSync:phoneSync.status(),...await diagnostic()});return;
   }
   if(req.method!=='POST'||!String(req.headers['content-type']).startsWith('application/json'))throw error(404);
   const b=await body(req,8192);
   if(req.url==='/api/native/install'&&nativeInstaller){send(res,202,nativeInstaller.start());return;}
   if(req.url==='/api/maintenance'){
    if(!['repair','exit'].includes(b.action)||Object.keys(b).some(k=>k!=='action'))throw error(400);
    if(b.action==='repair'&&runtimeId==='standalone'){await prepareModel?.(config);await onModelChange?.(config);send(res,200,{message:'已重新检查运行环境，下一次请求将重新建立 Agent 连接。'});return;}
    await locked(async()=>{
     if(b.action==='repair'){
      await writeFile(join(stateDir,'repair-pending.json'),JSON.stringify({at:Date.now()}));
      await writeFile(join(stateDir,'maintenance-status.json'),JSON.stringify({state:'pending',message:'修复已安排，请保存工作并正常退出 DSH，金宝会自动修复扩展。'}));
     }else{
      await writeFile(join(stateDir,'overlay-control.json'),JSON.stringify({action:'exit',at:Date.now()}));
      await writeFile(join(stateDir,'overlay-stopped'),'closed');
     }
    });send(res,202,{message:b.action==='repair'?'修复已安排，请保存工作并正常退出 DSH；不会强制关闭。':'金宝悬浮窗和采集正在退出，DSH 保持运行。'});return;
   }
   if(req.url==='/api/phone/capture'){
    if(typeof b.enabled!=='boolean')throw error(400);
    await locked(async()=>{const path=join(stateDir,'phone-capture.json');await writeFile(path+'.tmp',JSON.stringify({enabled:b.enabled}));await rename(path+'.tmp',path);});send(res,200,{enabled:b.enabled});return;
   }
   if(req.url==='/api/update/ack'){
    await locked(async()=>{const path=join(stateDir,'updates/result.json');let result;try{result=JSON.parse(await readFile(path,'utf8'));}catch{throw error(409);}if(result.id!==b.id)throw error(409);await writeFile(path+'.tmp',JSON.stringify({...result,acknowledged:true}));await rename(path+'.tmp',path);});send(res,200,{acknowledged:true});return;
   }
   if(req.url==='/api/update/cancel'){
    let current;try{current=JSON.parse(await readFile(join(stateDir,'updates/apply-status.json'),'utf8'));}catch{}
    if(current?.state!=='waiting-host'||typeof current.id!=='string')throw error(409);
    await writeFile(join(stateDir,'updates/apply-cancel.json'),JSON.stringify({id:current.id,at:Date.now()}));send(res,202,{message:'已请求取消自动安装，确认后可从原入口重新打开金宝。'});return;
   }
   if(req.url==='/api/update/apply'){
    if(updateController){
     // The controller refuses for several distinct reasons (busy, a live match, nothing
     // downloaded, a launch mode that cannot relaunch). Reporting them all through the
     // generic 409 mapping told users to configure a model, which was never the problem.
     try{const result=await updateController.apply(overlay.view());send(res,202,result);}
     catch(problem){
      const status=[400,401,403,404,409,413,429,502,503].includes(problem.status)?problem.status:503;
      const message={update_busy:'正在处理上一次更新请求，请稍候再试。',update_game_active:'正在选英雄或对局中，请结束后再安装；后台下载不受影响。',update_missing:'暂无可安装的新版本，请先检查更新。',update_restart_unavailable:'当前启动方式无法自动重启，请退出金宝后重新打开以完成安装。'}[problem.code]??'更新暂不可用，请稍后重试。';
      send(res,status,{error:message});
     }
     return;
    }
    if(cloudAgent){send(res,409,{error:'云端预览包暂不接收正式版更新。'});return;}
    const view=overlay.view();if(view.match&&!view.ended&&(view.gameTime!=='等待对局'||view.phase==='ChampSelect')&&Date.now()-view.updatedAt<30000){send(res,409,{error:'正在选英雄或对局，请结束后再安装。后台下载不会影响游戏。'});return;}
    await locked(async()=>{
     let launcher,update;try{launcher=JSON.parse(await readFile(join(stateDir,'launcher-state.json'),'utf8'));update=JSON.parse(await readFile(join(stateDir,'updates/status.json'),'utf8'));}catch{throw error(409);}
     if(Date.now()-launcher.updatedAt>30000||['stopped','error','legacy-active'].includes(launcher.phase)||(update.state!=='ready'&&!launcher.pluginUpdatePending))throw error(409);
     const request={id:randomUUID(),at:Date.now()};await mkdir(join(stateDir,'updates'),{recursive:true});
     await writeFile(join(stateDir,'updates/apply-request.json'),JSON.stringify(request));
     await writeFile(join(stateDir,'updates/apply-status.json'),JSON.stringify({...request,state:'requested',version:update.version,message:'正在安排安装，请稍候…'}));
     const path=join(stateDir,'launcher-control.json');await writeFile(path+'.tmp',JSON.stringify({action:'apply-update',at:Date.now()}));await rename(path+'.tmp',path);
    });send(res,202,{message:'已安排更新。金宝会先退出，请保存工作并正常退出 DSH，随后将自动重新启动。'});return;
   }
   if(req.url==='/api/update/check'){
    if(updateController){void (updateController.retry?updateController.retry():updateController.check());send(res,202,{message:'正在检查独立桌面版更新…'});return;}
    if(cloudAgent){send(res,409,{error:'云端预览包暂不接收正式版更新。'});return;}
    let launcher;try{launcher=JSON.parse(await readFile(join(stateDir,'launcher-state.json'),'utf8'));}catch{}
    if(!launcher||Date.now()-launcher.updatedAt>30000||['stopped','error','legacy-active'].includes(launcher.phase)){send(res,409,{error:'金宝启动器未运行，请双击“开始使用”后再检查更新。'});return;}
    // 用户主动点「重试更新」时清除启动失败标记，否则同一版本会被 rejected 永久挡住。
    await rm(join(stateDir,'updates/rejected.json'),{force:true}).catch(()=>{});
    const path=join(stateDir,'launcher-control.json');await writeFile(path+'.tmp',JSON.stringify({action:'check-update',at:Date.now()}));await rename(path+'.tmp',path);
    send(res,202,{message:'已请求检查更新，下载完成后下次启动生效。'});return;
   }
   if(req.url==='/api/memory/forget'){
    if(Object.keys(b).some(key=>!['game','id','confirm'].includes(key))||!['lol','wzry','generic'].includes(b.game)||!/^[a-f0-9]{24}$/.test(b.id??'')||b.confirm!==true)throw error(400);
    send(res,200,await memories.forget(b));return;
   }
   if(req.url==='/api/sync/forget'){
    if(b.confirm!==true||Object.keys(b).some(key=>key!=='confirm'))throw error(400);
    await phoneSync.disable();await pairingUpgrade;
    const token=await resolve('sync');
    if(token?.startsWith('jp_'))await remote('/desktop/auth/pair/forget',token,{});
    syncForgotten=true;await writeFile(join(stateDir,'sync-forgotten.json'),JSON.stringify({forgotten:true}),{mode:0o600});
    await credentials.unset(refs.sync);await rm(join(stateDir,'sync-login.json'),{force:true});
    phoneSync.forgotten();
    send(res,200,{forgotten:true});return;
   }
   if(req.url==='/api/logout'&&(await resolve('sync')??await resolve('cloud'))===await resolve('cloud'))await phoneSync.disable();
   const value=await locked(async()=>{
    if(req.url==='/api/sync/disable'){
     // Avoid calling credential renewal while holding the mutation lock.
     return {disableSync:true};
    }
    if(req.url==='/api/sync/enable')return {enableSync:true};
    if(req.url==='/api/model'){
     if(!['demo','byok','cloud'].includes(b.mode))throw error(400);
     const next={mode:b.mode,baseUrl:'',model:''};
     if(b.mode==='byok'){
      if(cloudAgent&&!localAgent)throw error(409);
      const endpoint=chatUrl(b.baseUrl);if(endpoint.origin===service.origin)throw error(400);
      if(typeof b.model!=='string'||b.model.length<1||b.model.length>120)throw error(400);
      next.baseUrl=b.baseUrl;next.model=b.model;
      if(b.desktopPath!==undefined){if(typeof b.desktopPath!=='string'||b.desktopPath.length>1024)throw error(400);next.desktopPath=b.desktopPath;}
      else if(config.desktopPath)next.desktopPath=config.desktopPath;
      if(b.apiKey!==undefined){if(typeof b.apiKey!=='string'||!b.apiKey.trim()||b.apiKey.length>4096)throw error(400);await credentials.set(refs.byok,b.apiKey.trim());}
      if(!await resolve('byok'))throw error(401);
     }
     if(b.mode==='cloud'&&!await resolve('cloud'))throw error(401);
     await prepareModel?.(next);await saveConfig(next);await team?.reconfigureHost();await onModelChange?.(next);return {saved:true};
    }
    if(req.url==='/api/observation/start'&&observation){const result=await observation.start(b);await logSource?.stop();return result;}
    if(req.url==='/api/observation/stop'&&observation)return observation.stop();
    if(req.url==='/api/observation/confirm'&&observation)return observation.confirm(b);
    if(req.url==='/api/observation/new-round'&&observation){if(b.confirmed!==true)throw error(400);return observation.newRound();}
    if(req.url==='/api/log-source/start'&&logSource){const result=await logSource.start(b);await observation?.stop();return result;}
    if(req.url==='/api/log-source/stop'&&logSource)return logSource.stop();
    if(req.url==='/api/login/ip'){
     const result=await remote('/desktop/auth/ip/register',null,{});
     await acceptCloud(result);
     return {status:'approved',nickname:result.nickname,seat:result.seat,seats:result.seats,modelLimit:result.modelLimit};
    }
    if(req.url==='/api/login/email/send'){
     if(typeof b.email!=='string'||!['login','bind'].includes(b.purpose??'login'))throw error(400);
     const result=await remote('/desktop/auth/email/send',b.purpose==='bind'?await resolve('cloud'):null,{email:b.email,purpose:b.purpose??'login'});
     if(typeof result.challengeId!=='string'||!/^[a-f0-9]{48}$/.test(result.challengeId))throw error(502);
     const address=b.email.trim();
     await writeFile(join(stateDir,'email-pending.json'),JSON.stringify({challengeId:result.challengeId,display:address.replace(/^(.).*(@.*)$/,'$1***$2')}),{mode:0o600});
     return {challengeId:result.challengeId,expiresIn:result.expiresIn,retryAfter:result.retryAfter};
    }
    if(req.url==='/api/login/email/verify'){
     let result;try{result=await remote('/desktop/auth/email/verify',await resolve('cloud'),{challengeId:b.challengeId,code:b.code});}
     catch(e){if(e.status===401){send(res,401,{error:'验证码错误、已过期或已使用，请重试或重新获取。'});return {emailRejected:true};}if(e.status===409){send(res,409,{error:'该邮箱已绑定其他账号，请直接使用邮箱登录。'});return {emailRejected:true};}throw e;}
     await acceptCloud(result);
     try{const pending=JSON.parse(await readFile(join(stateDir,'email-pending.json'),'utf8'));if(pending.challengeId===b.challengeId)await writeFile(join(stateDir,'email-account.json'),JSON.stringify({display:pending.display}),{mode:0o600});}catch{}
     await rm(join(stateDir,'email-pending.json'),{force:true});
     return {status:'approved'};
    }
    if(req.url==='/api/login/code'){
     if(typeof b.activationCode!=='string')throw error(400);
     const activationCode=b.activationCode.trim().toUpperCase();
     if(!/^JB-[A-F0-9]{32}$/.test(activationCode))throw error(400);
     const result=await remote('/desktop/auth/code/redeem',null,{activationCode});
     await acceptCloud(result);return {status:'approved'};
    }
    if(req.url==='/api/login/start'){
     pairing=await remote('/desktop/auth/device/start',null,{deviceName:hostname().slice(0,80)});
     return {userCode:pairing.userCode,expiresIn:pairing.expiresIn};
    }
    if(req.url==='/api/login/wechat/start'){
     const result=await remote('/desktop/auth/wechat/start',null,{deviceName:hostname().slice(0,80)});
     const authorize=new URL(result.authorizationUrl);
     if(authorize.origin!=='https://open.weixin.qq.com'||authorize.pathname!=='/connect/qrconnect'||authorize.username||authorize.password||typeof result.deviceSecret!=='string'||!Number.isFinite(result.expiresIn))throw error(502);
     pairing={...result,login:true};
     return {authorizationUrl:authorize.href,expiresIn:result.expiresIn};
    }
    if(req.url==='/api/login/poll'){
     if(!pairing)throw error(410);
     const result=await remote('/desktop/auth/device/poll',null,{deviceSecret:pairing.deviceSecret});
     if(result.status==='approved'){await acceptLinkedLogin(result,pairing.login===true);return {status:'approved'};}
     return {status:'pending'};
    }
    if(req.url==='/api/logout'){
     const token=await resolve('cloud');if(token)await remote('/desktop/auth/logout',token,{});
     const linked=await resolve('sync');
     if(linked===token){await credentials.unset(refs.sync);await rm(join(stateDir,'sync-login.json'),{force:true});}
     await credentials.unset(refs.cloud);await rm(join(stateDir,'cloud-login.json'),{force:true});nextRenewAttempt=0;pairing=null;return {loggedOut:true};
    }
    throw error(404);
   });
   if(value?.emailRejected)return;
   if(value?.disableSync){await phoneSync.disable();send(res,200,{disabled:true});return;}
   if(value?.enableSync){await phoneSync.enable();send(res,200,{enabled:true});return;}
   send(res,200,value);
  }catch(e){if(res.headersSent){res.destroy();return;}if(e.code==='local_dsh_unavailable'){send(res,409,{error:'未找到兼容的 DSH 原生引擎。请使用此页的官方安装按钮安装或更新 DSH，或填写正确的程序路径；官方云端仍可使用。'});return;}const status=[400,401,403,404,409,410,413,429,502,503].includes(e.status)?e.status:503;send(res,status,{error:status===401?'请登录或配置模型密钥':status===403?'配置访问被拒绝':status===409?'请先配置模型或重新生成配对码':status===410?'配对码已过期':status===429?'首批体验名额已满或请求过于频繁':status===400?'配置格式不正确':'连接失败，请稍后重试'},status===429&&e.retryAfter?{'Retry-After':e.retryAfter}:undefined);}
 });
  const listenOn = preferred => new Promise((resolve, reject) => {
    const onError = error => { server.off('listening', onListening); reject(error); };
    const onListening = () => { server.off('error', onError); resolve(); };
    server.once('error', onError); server.once('listening', onListening);
    server.listen(preferred, '127.0.0.1');
  });
  try { await listenOn(port); }
  catch (error) {
    // 端口被别的程序占了就退回随机，不让金宝因为一个端口起不来。
    if (error?.code !== 'EADDRINUSE' || !port) throw error;
    await listenOn(0);
  }
  // 只有真的用上期望端口才记下来：临时被占用的那次不要污染下次的选择。
  if (!port || server.address().port === port) await savePort(stateDir, server.address().port);
 const url='http://127.0.0.1:'+server.address().port+'/#'+nonce;
 const settingsLinkSaved=await saveSettingsLink(join(stateDir,'settings-link.txt'),url);
 // Renew on a timer so the session no longer depends on someone opening the settings page.
 const renewTimer=setInterval(()=>{void renewCloudSession().catch(()=>{});},60000);
 // 启动时补一次续期：App 关机跨过过期时刻时，60 秒定时器救不回来（过期后只能重新登录）。
 // 只在「已过可续期时间」或「剩余不足 36 小时」时触发，避免每次启动都换一次令牌。
 void (async()=>{try{
  let lifetime=null;try{lifetime=JSON.parse(await readFile(join(stateDir,'cloud-login.json'),'utf8'));}catch{}
  if(lifetime&&Number.isFinite(lifetime.expiresAt)){
   const remaining=Number(lifetime.expiresAt)-Date.now();
   const due=Number.isFinite(lifetime.renewAfter)?Date.now()>Number(lifetime.renewAfter):true;
   if(due||remaining<36*3600*1000)await renewCloudSession({force:true});
   else{
    // 没到续期时间也要抽查一次：服务端可能已经撤销了还没到期的 token。只靠到期前
    // 续期的话，用户会在一整局里撞见“模型请求失败”却不知道是登录掉了。
    const token=await resolve('cloud');
    if(token)try{
     await remote('/desktop/account',token);
     if(cloudRenew.state!=='idle'&&cloudRenew.state!=='renewed'&&cloudRenew.state!=='failed'){
      cloudRenew={state:'idle',at:Date.now(),status:null,code:null,failures:0};
      await rm(join(stateDir,'cloud-renew.json'),{force:true}).catch(()=>{});
     }
    }catch(probe){
     const probeStatus=Number.isFinite(probe?.status)?probe.status:null;
     if(probeStatus===401||probeStatus===403)await markAuthInvalid(typeof probe?.remoteCode==='string'?probe.remoteCode:null);
    }
   }
   await writeFile(join(stateDir,'cloud-session.json'),JSON.stringify({
    expiresAt:Number(lifetime.expiresAt),remainingMs:Math.max(0,remaining),
    state:cloudRenew.state,checkedAt:Date.now()},{mode:0o600})).catch(()=>{});
  }
 }catch{}})();
 renewTimer.unref?.();
 let httpClosing;
 const stopAccepting=()=>{accepting=false;team?.stopAccepting();if(!httpClosing){httpClosing=new Promise(resolve=>server.close(()=>resolve()));server.closeAllConnections();}};
 const stopSetup=createShutdown({quiesce:stopAccepting,steps:[['renewal',()=>{clearInterval(renewTimer);}],['item_icons',()=>{clearInterval(itemIconPrefetch.timer);}],['commands',()=>mutation],['stream',()=>stopStream({unbind:true})],['audience_agent',()=>audienceResponder.close()],['phone',()=>phoneSync.close()],['team',()=>team?.close()],['memories',()=>memories.close()],['overlay',()=>overlay.close()],['http',()=>httpClosing]]});
 return {url,settingsLinkSaved,port:server.address().port,stopAccepting,view:overlay.view,config:()=>({...config}),markAuthInvalid:async code=>{try{return await markAuthInvalid(code);}catch{return cloudRenew;}},ensureTrialLogin:()=>locked(async()=>{if(config.mode!=='cloud'||await resolve('cloud'))return;await acceptCloud(await remote('/desktop/auth/ip/register',null,{}));}),search:async query=>{const token=await resolve('cloud');if(!token)throw error(401);return remote('/site/search',token,query);},close:async()=>{if((await stopSetup()).failed.length)throw Error('setup_shutdown_failed');}};
}
