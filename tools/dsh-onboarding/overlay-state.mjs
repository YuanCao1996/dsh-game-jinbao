import { commonChampionName, humanizeChampions } from '../dsh-coach-server/lib/advice-names.js';
import { sanitizeBroadcast } from '../shared/broadcast-copy.mjs';
import { diversifyOpening } from '../shared/broadcast-style.mjs';
import { augmentPickLine } from '../shared/augment-pick-line.mjs';
import {activityLine} from './activity-line.mjs';
import { condenseAdvice, stripSources } from '../cloud-desktop/advice-text.mjs';
import { hextechLeaderboardPage, heroLeaderboardPage, topRuneId, leaderboardRowData } from './leaderboard-pages.mjs';
import { createAramSnapshot, preloadAramSnapshot as runAramPreload } from './aram-snapshot.mjs';
import { mkdir, readdir, stat, open, readFile, writeFile, rename, appendFile } from 'node:fs/promises';
import { join } from 'node:path';
// 本地英雄定位表（roles + 开团/硬控标记），用于选人阶段的阵容判断。
import { readFileSync as readRosterSync } from 'node:fs';
const lolRoster=(()=>{try{return JSON.parse(readRosterSync(new URL('./lol-roster.json',import.meta.url),'utf8'));}catch{return {};}})();
// 成装白名单：图标只缓存/显示成装，散件不进界面也不落盘。
const completedItemIdSet=(()=>{try{return new Set(JSON.parse(readRosterSync(new URL('./completed-item-ids.json',import.meta.url),'utf8')).map(String));}catch{return new Set();}})();
const itemNameIds=(()=>{try{return JSON.parse(readRosterSync(new URL('./item-name-ids.json',import.meta.url),'utf8'));}catch{return {};}})();
const escapeItemName=value=>String(value).replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
const itemNamePattern=(()=>{const names=Object.keys(itemNameIds).sort((a,b)=>b.length-a.length).map(escapeItemName);return new RegExp(names.join('|'),'g');})();
import { WZRY_ADAPTER } from '../dsh-coach-server/lib/adapters/wzry.js';
import { projectWzryFacts } from '../dsh-coach-server/lib/adapters/wzry-facts.js';
import { createMatchTracker } from '../dsh-coach-server/lib/match-tracker.js';
import { rankedAugments, augmentLine, offerNames } from './augment-ranking.mjs';
import { TIEBREAK_QUESTION, tiebreakPick } from './vision-tiebreak.mjs';
import { projectProgressEvent,observeEquipment,addProgressEvent,progressSeconds,HIGH_THREAT_AUGMENTS } from './progress-events.mjs';
import { createGameMemory } from '../dsh-coach-server/lib/game-memory.js';
import { normalizeLolMode } from '../dsh-coach-server/lib/game-mode-prompt.js';
import {trackAugmentRound,updateAugmentRecommendations,createEquipmentCoach} from './equipment-context.mjs';
import {augmentConfirmation,acceptedTeamRound} from './augment-confirmation.mjs';
import {teamStrength,TEAM_STRENGTH_NOTE,liveTeamEstimate,LIVE_ESTIMATE_NOTE} from './team-strength.mjs';
import {chatFailureMessage} from './chat-errors.mjs';
import {suggestOverlayQuestion} from './chat-suggestion.mjs';
import {adviceIsValid,createAdviceValidity} from '../dsh-coach-server/lib/lol-coaching-plan.js';
import {eventWindow} from '../dsh-coach-server/lib/event-window.mjs';
import {createCompanion} from '../dsh-coach-server/lib/companion.mjs';
import {whoKilled,recordMultikill,settlePraise,PRAISE_ROLES,killInfoFromEvents} from './multikill-praise.mjs';

// 高光截图只留我方的：敌方多杀/团灭/大龙/首杀等不记录。
// 击杀类事件带 killer/Recipient，按敌方名单排除；团灭看 AcingTeam，推塔/水晶看 Team。
// 事件归属：用来决定「这张画面要不要留」。认不出名字时返回 unknown（按可能是我方处理）。
// 队友长时间不动（等级和补刀都不涨）就提醒一句：不依赖客户端的 AFK 字段，纯本地推断。
export function observeAllyActivity(state, now = Date.now()) {
  const list = Array.isArray(state?.allies) ? state.allies : [];
  for (const ally of list) {
    const key = String(ally?.name ?? ally?.champion ?? '').trim();
    if (!key) continue;
    const watch = state.allyWatch[key] ?? (state.allyWatch[key] = { level: ally.level, cs: ally.cs, at: now });
    if (ally.level !== watch.level || ally.cs !== watch.cs) {
      watch.level = ally.level; watch.cs = ally.cs; watch.at = now;
      continue;
    }
    // 队友“没动”不再播报：等级/补刀推断误报多，对决策也没有帮助。
    if (watch.announced || ally.dead === true) continue;
    if (now - watch.at < 240_000) continue;
    watch.announced = true;
  }
}

// 第一次用这个英雄：查最近 20 局记录里有没有同名英雄，没有就提醒一句。
export async function checkFirstChampion(state, memory) {
  if (!state || state.firstChampionChecked || !memory) return;
  const champion = String(state.me?.champion ?? '').trim();
  if (!champion || !state.match) return;
  state.firstChampionChecked = true;
  try {
    const rows = await memory.history(state.game ?? 'lol', state.match, 20, 0, champion);
    if (Array.isArray(rows) && rows.length === 0) {
      state.pendingMoments.push({ kind: 'firstChampion', key: 'first:' + state.match, facts: { champion } });
    }
  } catch {}
}

export function highlightSide(state, event) {
  const killer = String(event?.killer ?? event?.KillerName ?? event?.Recipient ?? event?.Acer ?? '').trim();
  if (!killer) return 'unknown';
  const who = whoKilled(state, { killer });
  if (who.side === 'self' || who.side === 'ally') return who.side;
  const enemies = Array.isArray(state?.enemies) ? state.enemies : [];
  const hit = enemies.some(e => {
    const names = [e?.name, e?.riotId, e?.champion, e?.championAlias].map(v => String(v ?? '').trim()).filter(Boolean);
    return names.some(n => n === killer || (n.length >= 2 && killer.includes(n)) || (killer.length >= 2 && n.includes(killer)));
  });
  return hit ? 'enemy' : 'unknown';
}

// 旧的敌方过滤（只挡认得出来的敌人），已由 highlightSide + shouldCapture 取代；保留仅为兼容旧调用。
export function enemyHighlight(state, event) {
  const norm = v => String(v ?? '').trim();
  const enemies = Array.isArray(state?.enemies) ? state.enemies : [];
  const sideValue = v => {
    const value = norm(v).toUpperCase();
    if (!value) return false;
    return enemies.some(e => norm(e?.team).toUpperCase() === value);
  };
  const killer = norm(event?.killer ?? event?.KillerName ?? event?.Recipient);
  if (killer) {
    const who = whoKilled(state, event);
    if (who.side === 'self' || who.side === 'ally') return false;
    return enemies.some(e => {
      const names = [e?.name, e?.riotId, e?.champion, e?.championAlias].map(norm).filter(Boolean);
      return names.some(n => n === killer || (n.length >= 2 && killer.includes(n)) || (killer.length >= 2 && n.includes(killer)));
    });
  }
  const acing = norm(event?.AcingTeam ?? event?.AcingTeamName);
  if (acing) return sideValue(acing);
  const team = norm(event?.Team);
  if (team === 'ORDER' || team === 'CHAOS') return sideValue(team);
  return false;
}

import {recordChoice,settleChoiceReactions,resetChoiceReactions} from './choice-reactions.mjs';
import {settleHumanMoments,resetHumanMoments,settleExtraMoments} from './human-moments.mjs';
import { createHighlights, shouldCapture } from './highlights.mjs';
import {champSelectPartnerText} from '../lol-companion/partner-index.mjs';
import {createKnowledgeSearch} from './knowledge-search.mjs';
import {isCompletedItem} from '../lol-companion/item-policy.mjs';

const text = value => typeof value === 'string' ? value.slice(0, 4000) : '';
const list = value => Array.isArray(value) ? value : [];
// Older LoL recordings list the four teammates separately from the local hero.
// Current live snapshots already include all five; keep their order untouched.
const observedAllies=(players,me)=>{
  const containsSelf=players.some(p=>['puuid','riotId','championAlias','championId','champion'].some(key=>me?.[key]!=null&&me[key]!==''&&p[key]===me[key]));
  return players.length===4&&me?.champion&&!containsSelf?[me,...players]:players;
};
const keyEventLabels = {
  GameStart:'对局开始',GameEnd:'对局结束',Ace:'团灭',TurretKilled:'防御塔被摧毁',
  InhibKilled:'水晶被摧毁',InhibRespawningSoon:'水晶即将重生',InhibRespawned:'水晶已重生',
  DragonKill:'小龙被击败',BaronKill:'大龙被击败',HeraldKill:'峡谷先锋被击败',
};
export function clock(seconds) {
  if (!Number.isFinite(seconds) || seconds < 0) return '等待对局';
  const n = Math.floor(seconds);
  return String(Math.floor(n / 60)).padStart(2, '0') + ':' + String(n % 60).padStart(2, '0');
}
export function initialOverlayState() {
  return { game: null, mode: '', match: null, at: 0, selfIdentityAt: 0, matchStartedAt: 0, gameSeconds: null, ended: false, phase: '',observedMatch:false,
    me: {}, allies: [], enemies: [], bench: [], playerStats: [], enemyItems: [], events: [], equipmentSnapshots:new Map(), activityEvents:[],
    ownedAugments: [], revealedAugments: [], augmentSelections: [], augmentRounds: [], offers: [], offerRound: null, offerHistory: [], augmentCaptureAvailable: null, augmentCaptureReason: '', equipment: '', equipmentPlan: '', equipmentStatus:'', equipmentAssumptions: [], augmentAdvice: '', teamfight: '', broadcasts: [], chat: [],
    agentStatus:'', agentError:'', authRequired:false, coachStatus:null, praiseChains:{}, notices:[], noticeWinRate:null,
    // 触发型台词（连杀被终结/五杀被抢/队友挂机/首次上手/连胜）由这里排队，交给 settleExtraMoments 渲染。
    pendingMoments: [], killStreak: 0, allyWatch: {}, firstChampionChecked: false, lastDeathKiller: null };
}
// Pure projection shared by live polling and log replay tests. Epoch time only orders
// records; the displayed clock always comes from the game's elapsed seconds.
// 待确认的已选：面板关闭或换轮才落账；同轮刷新掉这张说明视觉误判，直接丢弃。
function settlePendingPick(state,reason){
  const pending=state.pendingPick;
  if(!pending)return null;
  state.pendingPick=null;
  if(reason==='reroll'){state.lastPick=null;return null;}
  const before=[...state.ownedAugments];
  projectProgressEvent(state,pending.event);
  trackAugmentRound(state,pending.event,before);
  return pending.name;
}

// 播报里提到击杀对象时用英雄名，而不是对方召唤师名：先用名单里的 name/riotId 找到人，
// 再取他的英雄；认不出来才退回原名（宁可不写，也别写错英雄）。
function shortChampionName(value) {
 const name=String(value??'').trim();
 if(!name)return '';
 const parts=name.split(/\s+/).filter(Boolean);
 return parts.length>1?parts.slice(1).join(' '):name;
}

function championLabel(state, name) {
  const norm = value => String(value ?? '').split('#')[0].trim();
  const target = norm(name);
  if (!target) return '';
  const candidates = row => [row?.name, row?.riotId, row?.summonerName].map(norm).filter(Boolean);
  const matches = row => candidates(row).some(value => value === target ||
    (value.length >= 2 && target.length >= 2 && (value.includes(target) || target.includes(value))));
  const rows = [...(state.allies ?? []), ...(state.enemies ?? []), ...(state.bench ?? [])];
  for (const row of rows) {
    if (!matches(row)) continue;
    const champion = String(row.champion ?? '').trim();
    if (champion && champion !== '未知英雄') return shortChampionName(champion);
  }
  if (matches(state.me)) {
    const champion = String(state.me?.champion ?? '').trim();
    if (champion) return shortChampionName(champion);
  }
  return '';
}

// 聊天数组同时装：玩家可见对话 + 隐藏的队友 OCR 聊天。
// 以前统一 slice(-50)，队友刷屏会把玩家的问题/回复挤出界面，看起来像“没回复”。
function capOverlayChat(chat){
 const list=Array.isArray(chat)?chat:[];
 const visible=list.filter(row=>row&&row.hidden!==true).slice(-50);
 const hidden=list.filter(row=>row&&row.hidden===true).slice(-30);
 return [...visible,...hidden].sort((a,b)=>(Number(a?.at)||0)-(Number(b?.at)||0));
}

export function applyOverlayEvent(state, event, file, {continueStart=false}={}) {
 // 识别盲区是诊断事件，不进入事件页，但它是经验提炼要用的真事实，这里自己计数。
 if(event&&event.kind==='augment_capture_blind'){state.captureBlind=(Number(state.captureBlind)||0)+1;return state;}
  if (!event || typeof event !== 'object') return;
  const at = eventTimestamp(event);
  if (event.kind === 'viewer_message' || event.kind === 'viewer_reply') {
    if ((event.game && state.game && event.game !== state.game) ||
        (event.match && event.match !== state.match) || at < state.matchStartedAt) return;
    const viewerReply = event.kind === 'viewer_reply';
    const body = String(viewerReply ? event.broadcast ?? '' : event.text ?? '').trim().slice(0, 200);
    if (!body || state.chat.some(row => row.origin === 'viewer' && row.role === (viewerReply ? 'assistant' : 'user') &&
      (event.viewerMessageId ? row.viewerMessageId === event.viewerMessageId : row.at === at && row.text === body))) return;
    const nick = String(event.user ?? '观众').slice(0, 24);
    state.chat.push({role:viewerReply?'assistant':'user',origin:'viewer',text:body,nick,
      viewerMessageId:event.viewerMessageId??'',platform:String(event.platform??'bilibili'),at,noSpeech:true});
    state.chat=state.chat.slice(-200);
    if(viewerReply){
      state.broadcasts.push({at,text:'回应观众：'+body,noSpeech:true,viewerReply:true,expiresAt:at+30000,priority:0});
      state.broadcasts=state.broadcasts.slice(-12);
    }
    return state;
  }
  if (event.broadcast) {
    if(at<state.matchStartedAt||(event.game&&state.game&&event.game!==state.game)||(event.match&&event.match!==state.match))return;
    // 统一文案清洗（编造名/海克斯当装备/散件/六件顺序/占位词/标点）后再上屏与朗读；
    // 清洗后为空则不上屏，但装备六件顺序仍要交给图标层。
    const cleanText = sanitizeBroadcast(text(event.broadcast));
    if(!cleanText){
      if(event.equipmentPlan)state.equipmentPlan=String(event.equipmentPlan).slice(0,500);
      return;
    }
    // 同一事件可能被“直接 apply”和“从 coach_broadcasts 回放”各喂一次（装备教练就是这种写法）。
    // 以前同文会命中相同文本去重，但加了开头去重后第二次会变成改写版，于是两条都被朗读。
    // 这里按事件时间先去重：同一毫秒的播报只认第一条。
    const duplicateEvent = (state.broadcasts ?? []).some(row => Number(row.at) === at);
    if (duplicateEvent) {
      if (event.equipmentPlan) state.equipmentPlan = String(event.equipmentPlan).slice(0, 500);
      return;
    }
    // 跨条去重：最近几条开头词相同就删口头禅/首个分句，避免连续“别犹豫、先别急”。
    const styledText = diversifyOpening(cleanText, (state.broadcasts??[]).slice(-5).map(row=>row.text));
    if(!styledText){
      if(event.equipmentPlan)state.equipmentPlan=String(event.equipmentPlan).slice(0,500);
      return;
    }
    const reply = { at, text: styledText, cloudAdvice: event.kind==='cloud-advice', equipmentAdvice: event.kind==='equipment-advice', urgentSpeech: event.kind==='confirmation-prompt', ...(event.noSpeech===true?{noSpeech:true}:{}), validity:event.validity ?? null,priority:Number.isInteger(event.priority)?Math.max(0,Math.min(2,event.priority)):0,dimension:typeof event.dimension==='string'?event.dimension:'',stage:typeof event.key==='string'?event.key:'' };
    // 云端多杀点评：同一个 praiseChain 只留一条播报。云端先到就直接落一条；
    // 本地兜底先到就只替换文案并保留原来的 at，避免同一波连杀被播两遍。
    if (typeof event.praiseChain === 'string' && event.praiseChain) {
      const chainKey = Object.keys(state.praiseChains ?? {}).find(key => key + '@' + state.praiseChains[key]?.chainAt === event.praiseChain);
      if (!chainKey) return; // 链已随新对局清空，旧的云端点评不再上屏
      state.praiseChains[chainKey].cloudFilled = true;
      const existing = state.broadcasts.find(r => r.praiseChain === event.praiseChain);
      if (existing) {
        existing.text = reply.text; existing.priority = 2;
        existing.expiresAt = Math.max(Number(existing.expiresAt) || 0, at + 12000);
      } else {
        state.broadcasts.push({ ...reply, priority: 2, praise: true, praiseChain: event.praiseChain, expiresAt: at + 12000 });
        state.broadcasts.sort((a, b) => a.at - b.at);
        state.broadcasts = state.broadcasts.slice(-12);
      }
      return;
    }
    if (!state.broadcasts.some(r => r.at === at && r.text === reply.text)) {
      state.broadcasts.push(reply); state.broadcasts.sort((a, b) => a.at - b.at);
      state.broadcasts = state.broadcasts.slice(-12);
    }
    if(event.key==='postAugment')state.augmentPlaybook={text:reply.text,at,gameSeconds:state.gameSeconds,owned:JSON.stringify([...state.ownedAugments].sort())};
    // 云端装备调整只把隐藏的六件顺序交给图标层，不改变播报文案和装备页正文。
    if(event.equipmentPlan)state.equipmentPlan=String(event.equipmentPlan).slice(0,500);
    return;
  }
  if (!event.game) return;
  if (at < state.at) {
    // Coach-generated status/broadcast writes can advance state.at while the JSONL
    // event we are reading carries a slightly older capture time. Accept a late
    // event for the same match instead of dropping a real death/state frame.
    if (event.match && event.match !== state.match) return;
    if (state.at - at > 30000) return;
  }
  const match = event.match ?? file;
  if(!state.match){state.match=match;state.matchStartedAt=at;state.game=event.game;}
  if (((event.kind === 'game_start' || event.kind === 'match_start')&&!continueStart) || (event.kind==='state' && state.match !== match)) {
    Object.assign(state, initialOverlayState(), { match, matchStartedAt:at, game: event.game });
    resetHumanMoments(state);
  }
  state.at = Math.max(Number(state.at)||0, at);
  state.game = event.game;
  // Unrelated events must not make a previously observed hero appear fresh.
  if (state.game === 'lol' && ['game_start', 'state'].includes(event.kind)) {
    const champion = event.kind === 'state' ? (event.state?.champion ?? event.me?.champion) : event.me?.champion;
    if (typeof champion === 'string' && champion.trim()) state.selfIdentityAt = at;
  }
  if(state.game==='lol'&&['load','loading_roster'].includes(event.kind)){
    state.me={...state.me,...event.me};
    if(Array.isArray(event.allies))state.allies=observedAllies(event.allies,state.me);
    if(Array.isArray(event.enemies))state.enemies=event.enemies;
    if(!(state.gameSeconds>0)&&!['InProgress','Reconnect'].includes(state.phase))state.phase='Loading';
    observeEquipment(state);
  }
  if(event.kind==='ally_ultimate'){
    const ally=state.allies.find(p=>p.championAlias===event.championAlias&&p.championAlias!==state.me.championAlias);
    if(!ally||event.source!=='hud-indicator'||!Number.isFinite(event.capturedAt)||Math.abs(at-event.capturedAt)>4000)return;
    for(const reply of state.broadcasts)if(reply.allyUltimate===event.championAlias)reply.revoked=true;
    if(event.ready===true&&event.notify===true&&ally.dead===false){
      const message=`画面观察：队友${ally.champion}大招可用，可留意配合窗口。`;
      state.broadcasts.push({at,text:message,priority:1,allyUltimate:event.championAlias,expiresAt:event.capturedAt+4000});
      state.broadcasts=state.broadcasts.slice(-12);
      addProgressEvent(state,'ally-r:'+event.championAlias+':'+event.capturedAt,message,event.gameTime,'ally-ultimate');
    }
    return;
  }
  if(event.kind==='champ_select'){
    if(state.match!==match||state.phase!=='ChampSelect')Object.assign(state,initialOverlayState(),{match,matchStartedAt:at,game:event.game,at});
    state.phase='ChampSelect';state.me=event.me??{};state.allies=list(event.allies);state.enemies=list(event.enemies);state.bench=list(event.bench);state.gameSeconds=null;
  }
  if(['state','game_start','champ_select','phase'].includes(event.kind))state.gameplayAt=at;
  const mode=normalizeLolMode(event.mode??event.queue??event.state?.mode);
  if(state.game==='lol'&&mode)state.mode=mode;
  if(event.kind==='chat_events'){
  // 游戏内聊天框 OCR 到的公告：目前是「某人买入了某件装备」，逐条并进事件流。
  for(const item of list(event.events)){
   if(!item||item.kind!=='purchase')continue;
   const who=String(item.champion??'').trim();
   const what=String(item.item??item.itemRaw??'').trim();
   if(!what)continue;
   const key='purchase:'+[who,what,Number(item.time)||0].join('|');
   if(state.events.some(entry=>entry.key===key))continue;
   state.events.push({key,time:clock(progressSeconds(item.time,state.gameSeconds)),text:'装备更新：'+(who?who+' · ':'')+'买入 '+what,kind:'purchase'});
  }
  state.events=state.events.slice(-200);
 }
 if(event.kind==='champ_select_end'){
    state.ended=event.cancelled===true;state.phase=event.cancelled?'Lobby':'Loading';
    if(event.cancelled){state.me={};state.allies=[];state.enemies=[];state.bench=[];}
  }
  // PreEndOfGame 同样代表对局已结束：有些局不发 GameEnd 事件，只走加载页，
  // 只认 EndOfGame 会让这类对局既没有结束语、也不写进回忆。
  if (event.kind === 'phase') { state.phase = text(event.phase); if (event.phase === 'EndOfGame' || event.phase === 'PreEndOfGame') state.ended = true; }
 // GameEnd 事件同样是对局结束：只等 phase 会漏（实测 20:36:12 有 GameEnd，20:36:40 视图仍是
 // InProgress/ended=false，于是装备教练在赛后 3 分钟还发了一条出装建议）。
 if (event.kind === 'event' && event.name === 'GameEnd') state.ended = true;
  if (event.kind === 'game_start') {
    state.gameSeconds = Number.isFinite(event.gameTime) ? event.gameTime : state.gameSeconds;
    state.me = {...state.me,...event.me};
    if(state.game==='generic'){state.me.genericState=event.genericState;state.phase=event.phase==='InProgress'?'InProgress':'Observing';}
    if(Array.isArray(event.allies))state.allies=state.game==='lol'?observedAllies(event.allies,state.me):event.allies;
    if(Array.isArray(event.enemies))state.enemies=event.enemies;
    observeEquipment(state);
  }
  if (event.kind === 'state') {
    const s = event.state ?? {};
    state.me = { ...state.me, ...event.me, ...s };
    if(state.game==='generic'&&['Observing','InProgress'].includes(event.phase))state.phase=event.phase;
    if (Number.isFinite(s.time)) {state.gameSeconds = s.time;if(state.game==='lol'&&s.time>0&&!state.ended)state.phase='InProgress';}
    const allies=Array.isArray(event.allies)?event.allies:state.game==='lol'&&Array.isArray(s.allyPlayers)?s.allyPlayers:null;
    const enemies=Array.isArray(event.enemies)?event.enemies:state.game==='lol'&&Array.isArray(s.enemyPlayers)?s.enemyPlayers:null;
    if(allies)state.allies=state.game==='lol'?observedAllies(allies,state.me):allies;
    if(enemies)state.enemies=enemies;
    state.enemyItems = list(s.enemyItems);
    state.equipment = text(s.build) || state.equipment;
    state.teamfight = text(s.teamfight?.text) || state.teamfight;
    observeEquipment(state);
  }
  if (event.kind === 'augment_offer_corrected') {
    // 云端补读纠正卡名：只改当前这一轮的候选显示与推荐输入，不当作新一轮。
    const sameRound = event.roll == null || state.offerRound == null || String(event.roll) === String(state.offerRound);
    const corrected = list(event.options ?? event.cards ?? event.augments).slice(0, 3);
    if (sameRound && corrected.length) {
      state.offers = corrected;
      state.offerHistory = [...new Set([...state.offerHistory, ...offerNames(corrected)])].slice(0, 6);
    }
  }
  if (event.kind === 'player_stats') state.playerStats = list(event.rows);
  if (event.kind === 'augment_offer') {
    // 新一轮面板出现后，上一轮的“已选”通知不能继续代表当前轮。
    state.notices=(state.notices??[]).filter(n=>!String(n.key??'').startsWith('aug-picked:'));
    // 轮次变化说明上一轮已结束：把待确认的已选落账；同轮刷新则视为误判丢弃。
    if(state.pendingPick){
      const sameRoll=event.roll==null||state.pendingPick.roll==null||event.roll===state.pendingPick.roll;
      settlePendingPick(state,sameRoll?'reroll':'round');
    }
    if((event.roll!=null&&event.roll!==state.offerRound)||!state.offers.length)state.offerHistory=[];
    state.offerRound=event.roll??state.offerRound;
    state.offers=list(event.options??event.cards??event.augments).slice(0,4);
    const previousRoll=state.augmentRecommendation?.roll;
    if(event.roll!=null&&previousRoll!=null&&String(event.roll)!==String(previousRoll))state.augmentRecommendation=null;
    state.offerWasReroll=event.reroll===true;
    // 面板又出现说明上一拍「关闭」是视觉闪断：把最近这一轮重新打开，
    // 否则玩家还没点，悬浮窗就会弹「刚才选了哪个」的确认面板。
    const reopened=(state.augmentRounds??[]).at(-1);
    if(reopened&&reopened.closed&&!reopened.confirmed?.length&&(event.roll==null||reopened.id==null||String(reopened.id)===String(event.roll))){
     reopened.closed=false;reopened.closedAt=null;
    }
    state.offerHistory=[...new Set([...state.offerHistory,...offerNames(state.offers)])].slice(0,6);
    // 同一轮里还有重掷：如果刚识别到的「已选」这张已经不在新候选里，说明那次是提前触发
    // （玩家其实又刷新了），撤掉这条记录与对应消息，避免错报已选海克斯。
    const lastPick=state.lastPick??null;
    const freshPick=!!lastPick&&Date.now()-Number(lastPick.at??0)<20000;
    const rolled=offerNames(state.offers);
    if(freshPick&&rolled.length&&!rolled.includes(lastPick.name)&&Number.isFinite(Number(lastPick.roll))&&Number(lastPick.roll)===Number(state.offerRound)){
      state.ownedAugments=state.ownedAugments.filter(name=>name!==lastPick.name);
      state.notices=(state.notices??[]).filter(n=>n.key!=='aug-picked:'+lastPick.name);
      // 视觉认错又没把握时别猜：标记成待确认，等 trackAugmentRound 跑完再收尾
      // （它会因为新候选把这一轮重新置为打开状态，所以标记必须延后处理）。
      state.uncertainPick={roll:lastPick.roll??null,name:lastPick.name,at:Date.now()};
      state.lastPick=null;
    }
  }
  // 玩家做了选择 → 记下来，交给 settleChoiceReactions 按人设即时反馈。
  if (event.kind === 'purchase' && event.champion && event.champion === state.me?.champion) {
    if (isCompletedItem({ id: event.itemId, name: event.item })) recordChoice(state, { kind: 'item', name: event.item, at });
  }
  if (event.kind === 'chat_events' && Array.isArray(event.events)) {
    for (const message of event.events) {
      if (message?.kind === 'purchase' && message.champion && message.champion === state.me?.champion && isCompletedItem({ id: message.itemId, name: message.item })) {
        recordChoice(state, { kind: 'item', name: message.item, at });
      }
    }
  }
  if (event.kind === 'augment_offer_closed'){
    // 面板关掉说明这一轮结束了，视觉看到的这张就是最终选择。
    settlePendingPick(state,'close');
    state.offers=[];
    // 这一轮完全没判定出来（视觉盲区/歧义）时，把轮次置为已关闭未确认，
    // 三秒后悬浮窗会弹「刚才选了哪个」，由玩家点一下，而不是静默跳过。
    const closedRound=(state.augmentRounds??[]).at(-1);
    if(closedRound&&!closedRound.confirmed?.length&&!closedRound.dismissed&&closedRound.options?.length){
      closedRound.closed=true;
      closedRound.closedAt=Date.now();
    }
  }
  if (event.kind === 'augment_capture_status') { state.augmentCaptureAvailable=event.available===true; state.augmentCaptureReason=text(event.reason); }
  if(event.kind==='augment_picked'&&event.source==='team-user-confirmed'&&Array.isArray(event.replaces)){
    const round=state.augmentRounds.find(row=>row.id===event.roll),name=event.augment??event.name;
    if(round?.confirmationSource==='countdown-default-confirmed'&&round.options.includes(name)){
      const removed=round.confirmed.filter(value=>event.replaces.includes(value));
      state.ownedAugments=state.ownedAugments.filter(value=>!removed.includes(value)||state.augmentRounds.some(other=>other!==round&&other.confirmed.includes(value)));
      round.confirmed=round.confirmed.filter(value=>!removed.includes(value));
    }
  }
  // 已选必须离开候选才算数：面板还开着、这张卡还在候选里时，先记为待确认，
  // 等换轮（roll 变化）或面板关闭再落账；同轮刷新掉这张则视为误判，直接丢弃。
  if(event.kind==='augment_picked'&&!['team-user-confirmed','vision-model','vision-click'].includes(event.source)){
    const name=event.augment??event.name;
    const open=offerNames(state.offers);
    if(name&&open.includes(name)){
      state.pendingPick={name,event,roll:event.roll??state.offerRound??null,at:Date.now()};
      return state;
    }
  }
  const previousOwned=[...state.ownedAugments];
  // Raw kill announcements are display-only; do not change coaching/history policy.
  const announcements=event.kind==='chat_events'?list(event.events):event.kind==='event'?[{...event,kind:event.name}]:[event];
  for(const item of announcements){
    // 队友或自己的聊天/信号：进聊天时间线（origin=team），不当作关键事件。
    if(item?.kind==='team_chat'){
     const text=String(item.text??'').trim();
     if(text){
      const speaker=String(item.speaker??'').slice(0,24);
      const champion=shortChampionName(item.champion)||championLabel(state,speaker)||'';
      const who=champion||(item.self===true?'你':'队友');
      state.chat.push({role:'user',origin:'team',hidden:true,displayName:who,champion,text,at,self:item.self===true});
      state.chat=capOverlayChat(state.chat);
      // 有价值的一条：进智能体动态（刷屏由 activity-line 的节流控制）。
      state.activityEvents.push({key:'chat:'+at+':'+text,kind:'chat',time:clock(Number(state.gameSeconds)),text:who+'：'+text});
      state.activityEvents=state.activityEvents.slice(-30);
     }
     continue;
    }
    if(item?.kind==='ping'){
     const pingName=shortChampionName(item.champion)||championLabel(state,String(item.speaker??''))||(item.self===true?'你':'队友');
     state.chat.push({role:'user',origin:'team',hidden:true,displayName:pingName,champion:pingName,text:'点了信号',at,self:item.self===true,ping:true});
     if(state.chat.length>400)state.chat=state.chat.slice(-300);
     state.activityEvents.push({key:'ping:'+at+':'+pingName,kind:'chat',time:clock(Number(state.gameSeconds)),text:pingName+' 点了信号'});
     state.activityEvents=state.activityEvents.slice(-30);
     continue;
    }
    // 击杀不进智能体动态：一局几十次「发生击杀」，除了刷屏没有信息量（用户要求）。
 const labels={death:'英雄阵亡',ace:'团灭',tower:'防御塔被摧毁',turret:'防御塔被摧毁',Ace:'团灭',TurretKilled:'防御塔被摧毁'};
    if(!labels[item?.kind])continue;
    const key=JSON.stringify([item.kind,item.id??'',item.time??event.time??at,item.killer??'',item.victim??'']);
    if(!state.activityEvents.some(e=>e.key===key))state.activityEvents.push({key,kind:item.kind,time:typeof item.time==='string'?item.time:clock(Number(item.time??state.gameSeconds)),text:labels[item.kind]});
  }
  state.activityEvents=state.activityEvents.slice(-30);
  projectProgressEvent(state,event);
  trackAugmentRound(state,event,previousOwned);
  // 待确认收尾：跑完 trackAugmentRound 之后再把那一轮置为已关闭且未确认，
  // 悬浮窗据此弹出确认面板（选项按适配排名排序，第一名标「优先推荐」）。
  if(state.uncertainPick){
    const pending=state.uncertainPick;state.uncertainPick=null;
    const round=(state.augmentRounds??[]).find(r=>(pending.roll==null||r.id===pending.roll))??(state.augmentRounds??[]).at(-1);
    if(round){
      round.confirmed=(round.confirmed??[]).filter(name=>name!==pending.name);
      round.closed=true;
      round.closedAt=Date.now();
      round.dismissed=false;
    }
  }
  // 记下最近一次识别到的已选：重掷撤回时用这个状态判断，不再依赖消息卡片是否已生成。
  {
    const added=state.ownedAugments.filter(name=>!previousOwned.includes(name));
    if(added.length)state.lastPick={name:added.at(-1),roll:event.roll??state.offerRound??null,at:Date.now()};
    // 确认海克斯后立刻给一条可见反馈：装备教练随后会重算六件出装，
    // 玩家至少先看到“已确认、正在核对装备”，不用等播报。
    if(event.kind==='augment_picked'&&event.who==='self'){
      const name=added.at(-1)||String(event.augment??event.name??'');
      if(name)noticePush(state,'equip-check:'+name,{at:Date.now(),stage:'augment',dimension:'augment',text:`海克斯已确认：${name}，正在核对六件出装是否需要调整。`,brief:'核对六件出装'});
    }
  }
  if (event.kind === 'event') {
    const seconds = Number(event.time ?? event.EventTime);
    const name = event.name ?? event.EventName;
    // 击杀记录：多杀事件本身不带"杀了谁"，只能从紧邻的 ChampionKill 里取。
    // 以前只从 state.events 反推，而事件流只留塔/龙/团灭，于是 victims 永远是空的，
    // 夸奖里点不出被击杀者（2026-11-21 日志：111 次 ChampionKill，链上 victims 全是 []）。
    if (name === 'ChampionKill') {
      const killer = String(event.killer ?? event.KillerName ?? '').trim();
      const victim = String(event.victim ?? event.VictimName ?? '').trim();
      if (killer && victim) state.recentKills = [...(state.recentKills ?? []), { at: Number(event.t ?? event.EventTime ?? Date.now()), killer, victim, killerChampion: championLabel(state, killer), victimChampion: championLabel(state, victim) }].slice(-16);
    }
    if (name === 'GameEnd') {
      state.ended = true;
      // 结束语据此选措辞：赢了/输了。
      if (event.Result === 'Win') state.matchWin = true;
      else if (event.Result === 'Lose') state.matchWin = false;
    }
    // Own multi-kills (and an ally's quadra/penta) are praised locally from the game
    // event time, so an escalating chain settles into one praise at its real level.
    // 连杀计数：自己拿人头 +1，自己阵亡时如果攒到 3 杀以上就报一句"被终结"。
    if (name === 'ChampionKill') {
      const victim = String(event.victim ?? event.VictimName ?? '').trim();
      const mine = String(state.me?.champion ?? '').trim();
      // 事件里的受害者是「名字#标签」，自己的标识可能是 riotId / 召唤师名 / 英雄名，逐个比。
      const myNames = [state.me?.riotId, state.me?.summonerName, mine].map(v => String(v ?? '').trim()).filter(Boolean);
      const victimIsMe = !!victim && myNames.some(name => victim === name || victim.includes(name) || name.includes(victim));
      const who=whoKilled(state, event);
      if (who.side === 'self') state.killStreak = (Number(state.killStreak) || 0) + 1;
      if (victimIsMe) {
        // 阵亡反应要点名“真正杀你的人”，不能拿敌方第一人凑数（P0：曾经出现“又是锐雯”其实被劫杀）。
        const killerRaw=String(event.killer ?? event.KillerName ?? '').trim();
        const killerChampion=killerRaw?championLabel(state,killerRaw):'';
        if(killerChampion&&(who.side==='enemy'||who.side==='other')){
          state.lastDeathKiller={name:killerChampion,raw:killerRaw,gameSeconds:Number(state.gameSeconds)||0,at:Date.now()};
        }
        const streak = Number(state.killStreak) || 0;
        if (streak >= 3) {
          state.pendingMoments = [...(state.pendingMoments ?? []), { kind: 'streakEnded', key: 'streak:' + String(event.id ?? event.t ?? Date.now()), facts: { n: streak } }];
        }
        state.killStreak = 0;
      }
    }
    if (name === 'Multikill') {
      const killed = whoKilled(state, event);
      // 诊断：多杀夸奖一直没播出去（2026-11-19 三局 0 条）。这里把「谁杀的、认成谁、
      // 我方名字有哪些」记一行，下一局就能判断到底是身份没对上还是链没结算。
      if (Number(event.KillStreak ?? event.killStreak) >= 2) {
        const levels = { at: Date.now(), eventAt: Number(event.t ?? event.EventTime ?? 0), streak: Number(event.KillStreak ?? event.killStreak) || 0,
          killer: String(event.killer ?? event.KillerName ?? ''), side: killed.side,
          meChampion: String(state.me?.champion ?? ''), meRiotId: String(state.me?.riotId ?? ''),
          meSummoner: String(state.me?.summonerName ?? ''), allyNames: list(state.allies).map(p => String(p?.name ?? '')).filter(Boolean).slice(0, 5) };
        state.killDiagnostics = [...(state.killDiagnostics ?? []), levels].slice(-20);
      }
      // 五杀被抢：队友刚拿了五杀，而你这波也已经攒到 3 杀以上。
      if (killed.side === 'ally' && Number(event.KillStreak ?? event.killStreak) === 5 && (Number(state.killStreak) || 0) >= 3) {
        state.pendingMoments = [...(state.pendingMoments ?? []), {
          kind: 'pentaStolen', key: 'penta:' + String(event.id ?? event.t ?? Date.now()),
          facts: { ally: String(killed.hero || '队友') },
        }];
      }
      if (killed.side !== 'other') {
        // 带上“这波杀了谁”，以及其中此前杀过我的敌人（复仇播报用）。
    const killInfo=(killed.side==='self')?killInfoFromEvents({
      events:(state.events??[]).map(e=>({name:e.kind==='kill'?'ChampionKill':(e.name??''),killer:e.killer,victim:e.victim,at:e.at})),
      me:state.me?.champion??'',
      // 本局杀过我的敌人：从事件里的“我被击杀”反推，无需额外状态字段。
      killedMeBefore:(()=>{
       const mine=String(state.me?.champion??'').trim();
       if(!mine)return [];
       const who=[];
       for(const e of (state.events??[])){
        const kind=String(e?.kind??'');
        const victim=String(e?.victim??'');
        const killer=String(e?.killer??'');
        if(!victim||!killer)continue;
        if(kind!=='kill'&&kind!=='death'&&kind!=='ChampionKill')continue;
        if(victim.includes(mine)||mine.includes(victim)){const label=championLabel(state,killer)||killer;if(!who.includes(label))who.push(label);}
       }
       return who.slice(0,5);
      })(), now:at }):{victims:[],revenge:[]};
    // 被击杀者：取最近 15 秒内同一个击杀者拿到的 ChampionKill（按名字去重）。
    const victimNames = (() => {
      const killerName = String(event.killer ?? event.KillerName ?? '').trim();
      const cutoff = Number(event.t ?? Date.now()) - 15000;
      const names = [];
      for (const row of (state.recentKills ?? [])) {
        if (!row || row.at < cutoff) continue;
        const same = row.killer === killerName || row.killer.includes(killerName) || killerName.includes(row.killer);
        const label = row.victimChampion || championLabel(state, row.victim) || String(row.victim ?? '').split('#')[0].trim();
        if (!same || names.includes(label)) continue;
        names.push(label);
      }
      return names.slice(-3);
    })();
    const victimLabels = (killInfo.victims ?? []).map(name => championLabel(state, name) || String(name ?? '').split('#')[0].trim()).filter(Boolean);
    const revengeLabels = (killInfo.revenge ?? []).map(name => championLabel(state, name) || String(name ?? '').split('#')[0].trim()).filter(Boolean);
    recordMultikill(state, { streak: event.KillStreak ?? event.killStreak, side: killed.side, hero: killed.hero, at, now: at,
     victims: victimNames.length ? victimNames : victimLabels, revenge: revengeLabels });
      }
    }
    // 击杀类也进事件流：以前只收塔/龙/水晶/团灭，玩家看不到「谁杀了谁」。
    // 只记与我方有关的，避免每次团灭刷十几条。
    if(name==='Multikill'){
      const streak=Number(event.KillStreak??event.killStreak)||0;
      const killer=String(event.killer??'');
      const mine=String(state.me?.champion??'').trim();
      if(streak>=3&&killer&&mine){
        const allies=list(state.allies).map(person=>String(person?.champion??'')).filter(Boolean);
        if(killer.includes(mine)||allies.some(hero=>hero&&killer.includes(hero))){
          const key='Multikill:'+String(event.id??event.EventID??streak+':'+seconds);
          if(!state.events.some(entry=>entry.key===key))state.events.push({key,time:clock(seconds),text:`${killer} ${streak}杀`,kind:'Multikill'});
        }
      }
    }
    if(name==='ChampionKill'&&String(event.victim??event.VictimName??'').includes(String(state.me?.champion??'\u0000'))){
      const key='Death:'+String(event.id??event.EventID??seconds);
      if(!state.events.some(entry=>entry.key===key))state.events.push({key,time:clock(seconds),text:'你被击杀',kind:'Death'});
    }
    const label=Object.hasOwn(keyEventLabels,name)?keyEventLabels[name]:null;
    if(label){      const id=event.id??event.EventID;
      const key=Number.isInteger(id)?name+':'+id:JSON.stringify([name,seconds,event.turret??event.TurretKilled,event.InhibKilled??event.InhibitorKilled]);
      if(!state.events.some(e=>e.key===key)){
        const result=name==='GameEnd'?(event.Result==='Win'?'胜利':event.Result==='Lose'?'失败':null):null;
        state.events.push({key,time:clock(seconds),text:label+(result?' · '+result:''),kind:name});
        // 与 progress-events 保持一致：关键事件也不该被 40 条上限挤掉。
        state.events=state.events.slice(-200);
      }
    }
  }
  if (event.kind === 'brief' && event.text) {
    const m = event.text.match(/(\d{1,3}):(\d{2})/);
    if (m) state.gameSeconds = Number(m[1]) * 60 + Number(m[2]);
  }
}
export function eventTimestamp(event) {
  return Number(event.t) || Number(event.at) || Date.parse(event.at) || Date.parse(event.timestamp) || 0;
}

export function createOverlayRouter(limit = 64) {
  const states = new Map(), tracker = createMatchTracker(limit);
  let active = initialOverlayState();
  return {
    state: () => active,
    apply(raw, file) {
      if(raw?.clockPending)return;
      let event = raw;
      if(raw?.game==='wzry'&&typeof raw.message==='string') {
        const facts=projectWzryFacts(WZRY_ADAPTER.log.classify(raw));
        if(!facts)return;
        event={...raw,...facts,t:eventTimestamp(raw)};
      }
      if(!event||typeof event!=='object')return;
      if(event.kind==='viewer_message'||event.kind==='viewer_reply'){
        applyOverlayEvent(active,event,file);
        return; // Public audience messages must not become game observations or personal memory.
      }
      if(event.matchEnded&&!(event.kind==='event'&&event.name==='GameEnd'))return;
      if(event.broadcast){
        if(event.kind==='cloud-advice'&&(!event.match||event.match===active.match)){applyOverlayEvent(active,{...event,match:active.match},file);return active;}
        const requested=typeof event.match==='string'?event.match.replace(/^file-/,''):null;
        const legacy=event.match?.startsWith('file-')?[...states.values()].find(state=>state.game===event.game&&state.match?.endsWith('#1')&&state.source?.replace(/\.jsonl$/i,'')===requested):null;
        const target=requested?(states.get(event.game+':'+requested)??legacy):event.source
          ? [...states.values()].filter(state=>state.game===event.game&&state.source===event.source).at(-1)
          : active;
        if(target)applyOverlayEvent(target,{...event,...(requested?{match:target.match}:{})},file);
        return target;
      }
      if(!['lol','wzry','generic'].includes(event.game))return;
      const at=eventTimestamp(event);
      const identity=tracker.identify(event.game,file,{seconds:event.state?.time??event.gameTime,at,
        started:event.kind==='game_start'||event.kind==='match_start',ended:event.kind==='event'&&event.name==='GameEnd',match:event.match});
      if(identity.pending){return;}
      const key=event.game+':'+identity.match;
      let state=states.get(key);
      if(!state){
        state=initialOverlayState();
        if(states.size>=limit){const removable=[...states].find(([,candidate])=>candidate!==active);if(removable)states.delete(removable[0]);}
        states.set(key,state);
      }
      const continueStart=event.game==='lol'&&event.kind==='game_start'&&!event.match&&!identity.boundary&&state.match===identity.match&&!state.ended;
      applyOverlayEvent(state,{...event,match:identity.match},file,{continueStart});
      state.source=file;
      const isMatch=['state','game_start','match_start','champ_select','load','loading_roster'].includes(event.kind);
      if(isMatch)state.observedMatch=true;
      if(isMatch&&(!active.match||active===state||active.ended||(active.game==='generic'&&['lol','wzry'].includes(event.game)&&at>=active.at)||
          (at>=active.at&&(event.game===active.game||at-active.at>=30000))))active=state;
      if(active.ended&&event.kind!=='champ_select_end'){
        const next=[...states.values()].filter(candidate=>candidate!==active&&!candidate.ended&&candidate.observedMatch&&candidate.match&&at-candidate.at<30000)
          .sort((a,b)=>b.at-a.at)[0];
        if(next)active=next;
      }
      return state;
    },
  };
}
const personalMemoryState = state => ({...state,
  chat:(state.chat??[]).filter(row=>row.origin!=='viewer'),
  chatUnreadAt:Number(state.chatUnreadAt)||0,
  broadcasts:(state.broadcasts??[]).filter(row=>!row.viewerReply)});
const percent = v => Number.isFinite(Number(v)) && v !== null ? Number(v) + '%' : '暂无数据';
function items(value) {
  if (typeof value === 'string') {
    try { return items(JSON.parse(value)); } catch { return value.slice(0, 700); }
  }
  return list(value).map(i => typeof i === 'string' ? i : i?.name ?? i?.champion ?? '').filter(Boolean).join('、');
}
const normalizeHero=value=>String(value??'').replace(/[\s·・]/g,'').toLowerCase();
function heroStatMatches(row,champion){
 const target=normalizeHero(champion);
 return !!target&&[row.name,row.title,row.champion].some(value=>{const hero=normalizeHero(value);return !!hero&&(hero===target||target.includes(hero));});
}
const tierText=value=>value!==null&&value!==undefined&&/^(?:T)?\d+$/i.test(String(value).trim())?'T'+String(value).trim().replace(/^T/i,''):'暂无';
// 三列卡片已经展示候选与排名时，建议文本里那些「No.N · 名称」就是重复噪音，
// 在界面层直接去掉，只保留结论句——不能靠提示词让模型自己闭嘴。
// 「本局已选海克斯」整段不显示：已选由逐条卡片呈现，模型复述的名单会过期也会写错。
const stripOwnedList=text=>{
 const lines=String(text??'').split(/\r?\n/);
 const out=[];let skipping=false;
 for(const line of lines){
  if(/^\s*本局已选海克斯\s*$/.test(line)){skipping=true;continue}
  if(skipping){
   if(/^\s*$/.test(line)){skipping=false;continue}
   if(/[、,，]/.test(line)||line.trim().length<=20){continue}
   skipping=false;
  }
  out.push(line);
 }
 return out.join('\n').replace(/\n{3,}/g,'\n\n').trim();
};
const stripDuplicatedRanks=text=>String(text??'').split(/\r?\n/)
  .filter(line=>!/^\s*No\.\d+/.test(line))
  .filter(line=>!/^\s*海克斯推荐\s*·\s*当前三选一/.test(line))
  .join('\n').replace(/\n{3,}/g,'\n\n').trim();
const rosterChampions=state=>[...new Set([state.me.champion,...state.allies.map(p=>p.champion),...state.enemies.map(p=>p.champion),...state.bench.map(p=>p.champion)].filter(v=>typeof v==='string'&&v.trim()))].slice(0,state.phase==='ChampSelect'?30:11);
// 资料库偶尔把内部文件错误原文当提示语返回，玩家看不懂也不需要看路径，这里统一换成一句人话。
const friendlyKnowledgeMessage=message=>{
 const text=String(message??'').trim();
 if(!text)return '';
 return /文件不存在|移动或删除|ENOENT|no such file|路径|path/i.test(text)
  ?'资料库暂无该英雄的数据（不影响本局判断）'
  :text;
};
// 智能体动态兜底：没有活动回合时，把本局事件流（装备/海克斯/团灭…）当作行喂进去，
// 面板就不会整块空着——这类信息本来就是玩家想看的。

// 对局状态“只在变化时露一次”：记住上次的英雄/等级/KDA 组合与显示截止时间。

// —— 战况页内联信息（原「海克斯页 / 胜率页」的内容）——
// 页签取消后，这些内容以「新消息」形式进入战况时间线；brief 是给窄条/收起态的一行速览，
// 方便玩家一眼决断。同 key 只记一次，最多保留 20 条。
const noticePush=(state,key,{text,brief,stage,dimension,at,table,footer,slots}={})=>{
 if(!text)return false;
 const list=state.notices??(state.notices=[]);
 if(list.some(n=>n.key===key))return false;
 list.push({key,text,brief:String(brief??''),stage:stage??'',dimension:dimension??'',at:Number(at)||Date.now(),...(table?{table}:{}),...(footer?{footer}:{}),...(slots?{slots}:{})});
 state.notices=list.slice(-20);
 return true;
};
const noticeUpsert=(state,key,payload)=>{
 const list=state.notices??(state.notices=[]);
 const existing=list.find(n=>n.key===key);
 if(existing){existing.text=payload.text;existing.brief=String(payload.brief??'');if(payload.table)existing.table=payload.table;if('footer' in payload)existing.footer=payload.footer;if(payload.slots)existing.slots=payload.slots;return false;}
 return noticePush(state,key,payload);
};
export const withEventFallback=(activity,state)=>activityLine(activity??{supported:false,enabled:false,revision:0,rows:[]},state);

// 战况/出装等页面的正文可能来自模型或资料库，会带「来源…」和链接。视图出口统一剥一次，
// 这样任何页面都不会再把来源甩给玩家（之前只剥了播报那一条路径）。
const needsStrip=value=>typeof value==='string'&&/https?:\/\/|来源|\*\*|`/.test(value);
// 视图字段里既有字符串也有对象数组（thread 就是 [{role,text,...}]），
// 只遍历顶层字符串会漏掉数组里的正文——实测战况页因此还显示「来源 + 链接」。
const displayNameAliases=state=>{
 const list=[];
 const add=(raw,champion)=>{
  const common=shortChampionName(champion);
  const value=String(raw??'').trim();
  if(!common||value.length<2)return;
  for(const name of [value,value.split('#')[0].trim()]){
   if(name.length<2||list.some(item=>item.name===name))continue;
   if(name.toLowerCase()===common.toLowerCase())continue;
   list.push({name,common});
  }
 };
 for(const player of [state?.me,...(state?.allies??[]),...(state?.enemies??[]),...(state?.bench??[])]){
  if(!player?.champion)continue;
  add(player.riotId,player.champion);
  add(player.summonerName,player.champion);
  add(player.name,player.champion);
  const full=String(player.champion??'').trim(),short=shortChampionName(full);
  if(short&&full&&full!==short){
   list.push({name:full,common:short});
   const title=full.split(/\s+/)[0];
   if(title.length>=2&&title!==short)list.push({name:title,common:short});
  }
 }
 return list.sort((a,b)=>b.name.length-a.name.length);
};
const sanitizeDisplay=(value,aliases)=>{
 let text=String(value);
 for(const {name,common} of aliases)if(text.includes(name))text=text.split(name).join(common);
 return text;
};
const stripDeep=(value,aliases)=>{
 if(typeof value==='string'){
  const stripped=needsStrip(value)?stripSources(value):value;
  return sanitizeDisplay(stripped,aliases);
 }
 if(Array.isArray(value))return value.map(item=>stripDeep(item,aliases));
 if(value&&typeof value==='object'){
  const out={};
  for(const [key,item] of Object.entries(value))out[key]=stripDeep(item,aliases);
  return out;
 }
 return value;
};
// 导出供用例直接验证（避免只靠人工看界面）。
export const stripViewSources=(view,state=null)=>{
 const aliases=displayNameAliases(state);
 const out={};
 for(const [key,value] of Object.entries(view))out[key]=stripDeep(value,aliases);
 return out;
};
export function overlayView(state, knowledge = {}) {
  const me = state.me;
  const rows = knowledge.rows ?? [];
  const hero = rows.find(row => row._viewKind==='hero' && heroStatMatches(row,me.champion));
  const own = items(state.game==='lol'?list(me.items).filter(isCompletedItem):me.items);
  // 推荐装备：优先读本局最新的六件出装方案（开局规划/海克斯确认后的更新），
  // 资料库 coreBuilds 只提供 3 件核心装，作为补齐和兜底；两者都只显示成装图标。
  const recommendedItemRows=(()=>{
    if(state.game!=='lol')return [];
    const build=rows.find(row=>row?._type==='coreBuilds');
    const parse=value=>{if(Array.isArray(value))return value;try{const parsed=JSON.parse(value);return Array.isArray(parsed)?parsed:[]}catch{return []}};
    const fromText=source=>{
      const found=[],seen=new Set();
      for(const match of String(source??'').matchAll(itemNamePattern)){
        const name=match[0],id=itemNameIds[name];
        if(!id||!completedItemIdSet.has(String(id))||seen.has(name))continue;
        seen.add(name);found.push({id:String(id),name});
        if(found.length>=6)break;
      }
      return found;
    };
    const seen=new Set(),result=[];
    const append=row=>{
      if(!row?.id||!completedItemIdSet.has(String(row.id))||seen.has(row.id)||result.length>=6)return;
      seen.add(row.id);result.push(row);
    };
    // 最新 equipment 文本由海克斯确认/装备变化触发，能覆盖开局六件顺序；不足 4 件时继续用开局规划。
    const plan=fromText(state.equipmentPlan),live=fromText(state.equipment),opening=fromText(state.openingBuild);
    for(const row of (plan.length>=4?plan:live.length>=4?live:opening.length?opening:[]))append(row);
    if(build){
      const ids=parse(build.itemIds),names=parse(build.items);
      for(let index=0;index<ids.length;index++)append({id:String(ids[index]),name:String(names[index]??'')});
    }
    return result;
  })();
  const players = [...state.allies.map(p => ({ ...p, side: '友' })), ...state.enemies.map(p => ({ ...p, side: '敌' })),...state.bench.map(p=>({...p,side:'备选'}))];
  if(!players.length&&me.champion)players.push({...me,side:'我'});
  // 数据里的英雄名带称号（如"虚空女皇 卑尔维斯"），界面只显示名字部分。
// 官方名之外，玩家更常用的口语叫法（按需补充）。
const CHAMPION_NICKNAME={
 '蒙多医生':'蒙多','赫卡里姆':'人马','沃利贝尔':'狗熊','奥瑞利安·索尔':'龙王','特朗德尔':'巨魔',
 '卡西奥佩娅':'蛇女','玛尔扎哈':'蚂蚱','伊泽瑞尔':'EZ','亚托克斯':'剑魔','泰达米尔':'蛮王',
 '贾克斯':'武器','易大师':'剑圣','布里茨':'机器人','阿利斯塔':'牛头','索拉卡':'奶妈',
 '内瑟斯':'狗头','维迦':'小法','费德提克':'稻草人','辛吉德':'炼金','厄加特':'螃蟹',
 '斯卡纳':'蝎子','约里克':'掘墓','卡兹克':'螳螂','科加斯':'大虫子','雷克塞':'挖掘机',
 '希瓦娜':'龙女','诺提勒斯':'泰坦','维克兹':'大眼','阿木木':'木木','凯尔':'天使',
 '奈德丽':'豹女','伊莉丝':'蜘蛛','菲奥娜':'剑姬','泰隆':'男刀','卡特琳娜':'卡特',
 '悟空':'猴子','卡尔玛':'扇子妈','奥莉安娜':'球女','崔丝塔娜':'小炮','库奇':'飞机',
 '黑默丁格':'大发明家','吉格斯':'炸弹人','阿兹尔':'沙皇','雷克顿':'鳄鱼','基兰':'时光',
 '沃里克':'狼人','塔姆·肯奇':'塔姆','布兰德':'火男','厄运小姐':'女枪','格雷福斯':'男枪',
 '瑟庄妮':'猪妹','阿狸':'狐狸','乐芙兰':'妖姬','克格莫':'大嘴','图奇':'老鼠',
 '悠米':'猫猫','塔莉垭':'岩雀','塔里克':'宝石','卡蜜尔':'卡密尔','斯维因':'乌鸦',
 '迦娜':'风女','娑娜':'琴女','艾翁':'树精','雷恩加尔':'狮子狗','娜美':'美人鱼',
 '伊芙琳':'寡妇','斯莫德':'小火龙','奥拉夫':'狂战士','凯特琳':'女警','古拉加斯':'酒桶',
 '瑟提':'腕豪','努努和威朗普':'努努','菲兹':'小鱼人','艾瑞莉娅':'刀妹','黛安娜':'皎月',
 '蕾欧娜':'日女','拉莫斯':'龙龟','弗拉基米尔':'吸血鬼','萨科':'小丑','莫甘娜':'莫甘娜'};
const shortChampion=(name)=>{const s=String(name??'').trim();if(!s)return '';const parts=s.split(/\s+/);const base=parts.length>1?parts.slice(1).join(' '):s;return CHAMPION_NICKNAME[base]??CHAMPION_NICKNAME[s]??base;};
const playerRows = players.map(p => {
    const r=rows.find(row=>row._viewKind==='hero'&&heroStatMatches(row,p.champion));
    const rate=r?.winRate!=null&&r.winRate!==''?Number(r.winRate):NaN;
    const winRate=Number.isFinite(rate)&&rate>=0&&rate<=100?rate:null;
    return {side:p.side,champion:shortChampionName(p.champion)||'未知英雄',winRate,
      winRateText:winRate!==null?`${Number(winRate.toFixed(2))}%`:'暂无数据',tierText:tierText(r?.tier)};
  }).sort((a,b)=>(b.winRate??-1)-(a.winRate??-1));
  const roster=playerRows.map(p=>`${p.side} ${p.champion} · ${p.winRateText} · ${p.tierText}`);
  const weighted=side=>{const result=teamStrength(playerRows,side);return result.value===null?`待补齐 ${result.known}/5`:`${Number(result.value.toFixed(1))}%`;};
  const liveEstimate=state.game==='lol'?liveTeamEstimate(playerRows,{seconds:state.gameSeconds,allyKills:me.teamKills,enemyKills:me.enemyKills,sideSource:me.sideSource}):null;
  const fmtRate=value=>Number.isFinite(Number(value))?Math.round(Number(value))+'%':'—';
  const teamWinRates=state.game==='lol'?(liveEstimate?`局势估计 · 我方 ${fmtRate(liveEstimate.ally)} ｜ 敌方 ${fmtRate(liveEstimate.enemy)} · 击杀 ${liveEstimate.allyKills}:${liveEstimate.enemyKills}`:`加权样本 · 我方 ${weighted('友')}｜敌方 ${weighted('敌')}`):'';

  const builds = rows.filter(r => r._type === 'coreBuilds').map(r => `${items(r.items)}\n  样本胜率 ${percent(r.winRate)} · 使用率 ${percent(r.pickRate)}`);
  const ranked = rankedAugments(rows, me.champion);
  // —— 把原「海克斯页 / 胜率页」的内容按时机写进战况时间线 ——
  (() => {
    if(state.game!=='lol')return;
    // 没有数据时不要把「暂无数据 暂无」堆两列，只留阵营与英雄名。
    const champName=shortChampion(me.champion)||String(me.champion||'本英雄');
    const rosterLine=row=>{
      const blank=value=>!value||/^暂无/.test(String(value));
      return [row.side,row.champion,blank(row.winRateText)?'':row.winRateText,blank(row.tierText)?'':row.tierText].filter(Boolean).join(' ');
    };
    const owned=state.ownedAugments??[];
    // 1) 三选一出现：给出本次可选项在该英雄上的排名（决断用）
    const offeredNow=offerNames(state.offers);
    if(offeredNow.length){
      const round=Number.isInteger(Number(state.offerRound))?Number(state.offerRound):null;
      const roundKey=round!==null?'aug-offer:r'+round:'aug-offer:'+offeredNow.slice().sort().join('|');
      const pick=ranked.filter(row=>offeredNow.includes(row.name));
      // 三个选项都要出现：有排名的给排名与品质，没排名的明确写“暂无排名”，
      // 否则玩家看不到那张卡（实测漏掉过「超负荷」）。
      const rankOf=new Map(pick.map(row=>[row.name,row]));
      const order=[...pick.map(row=>row.name),...offeredNow.filter(name=>!rankOf.has(name))];
      // 三个候选按游戏面板的「左/中/右」排位输出：玩家一眼能对上说的是哪张卡，
      // 重掷时只有对应位置的内容变化，消息仍是同一条（按轮次 upsert，不新增）。
      const slotLabels=['左','中','右'];
      const slots=(state.offers??[]).slice(0,4).map((offer,index)=>{
        const raw=offer?.name??offerNames([offer])[0]??'';
        const row=rankOf.get(raw)??null;
        return {
          slot:slotLabels[index]??'',
          name:raw||'待识别',
          rank:row?(Number(row.rank)>0?'No.'+Number(row.rank):'未上榜'):'未上榜',
          tier:row?.tier??'',
        };
      });
      // 排名最高的那张标成推荐：rank 数字最小者，同分保留最左边的。
      let bestIndex=-1,bestRank=Infinity;
      slots.forEach((entry,index)=>{
        const value=entry.rank.startsWith('No.')?Number(entry.rank.slice(3)):NaN;
        if(Number.isFinite(value)&&value<bestRank){bestRank=value;bestIndex=index;}
      });
      if(bestIndex>=0)slots[bestIndex]={...slots[bestIndex],best:true};
      const lines=slots.map(entry=>entry.slot+' · '+entry.rank+' · '+entry.name+(entry.tier?' · '+entry.tier:''));
      // 语音只给一句结论：三个都在 30 名开外就让玩家刷新，否则直接推荐排名最高的那张。
      const rankOfSlot=entry=>{const hit=/^No\.(\d+)$/.exec(String(entry.rank??''));return hit?Number(hit[1]):null;};
      const rankedSlots=slots.map(entry=>({entry,value:rankOfSlot(entry)})).filter(item=>item.value!=null);
      const bestSlot=rankedSlots.sort((a,b)=>a.value-b.value)[0]??null;
      // 刷新后出现排名更高的卡：如果上一张已经播过推荐，补一句“选这个”。
      const previousRecommendation=state.augmentRecommendation;
      if(state.offerWasReroll&&previousRecommendation&&bestSlot&&Number.isFinite(Number(previousRecommendation.rank))&&bestSlot.value<Number(previousRecommendation.rank)&&previousRecommendation.name!==bestSlot.entry.name){
       const fixKey='aug-fix:'+roundKey+':'+bestSlot.entry.name;
       noticePush(state,fixKey,{at:Date.now(),stage:'augment',dimension:'augment',
        text:'海克斯刷新 · '+bestSlot.entry.name+' 排名更高',
        brief:'哎呀不对，'+bestSlot.entry.name+'的排名更高，选这个！'});
      }
      state.augmentRecommendation=bestSlot?{name:bestSlot.entry.name,rank:bestSlot.value,roll:round,at:Date.now()}:previousRecommendation;
      state.offerWasReroll=false;
      const offerBrief=!bestSlot?'三个都没进榜，建议刷新换一批'
        :bestSlot.value>30?'三个都排名靠后':('推荐选 '+bestSlot.entry.name+'（'+bestSlot.entry.rank+(bestSlot.entry.tier?' '+bestSlot.entry.tier:'')+'）');
      // 窄条弹窗用的一行摘要：悬浮窗在空闲时是收起的，靠这条 playback 把排名弹出来。
      state.augmentOfferKey = roundKey;
      // 窄条一行放不下 30 个字：标题只给推荐，三张卡按 2+1 拆成短行。
      const slotLine = entry => entry.slot + '·' + (entry.name || '待识别') + ' ' + entry.rank;
      const recommend = bestSlot ? bestSlot.entry.name + ' ' + bestSlot.entry.rank : '建议刷新';
      const slotRows=[];
for(let i=0;i<slots.length;i+=2)slotRows.push(slots.slice(i,i+2).map(slotLine).join(' / '));
state.augmentOfferText = [
'海克斯'+(slots.length===4?'四选一':'三选一')+' · 推荐 ' + recommend,
...slotRows,
].filter(Boolean).join('\n');
      noticeUpsert(state,roundKey,{
        at:Date.now(),stage:'augment',dimension:'augment',
        slots,
        text:'海克斯'+(slots.length===4?'四选一':'三选一')+' · '+champName+'排名',
        brief:offerBrief.slice(0,90),
      });
    }
    // 2) 已选：识别到新的强化
    const offerOpen=Array.isArray(state.offers)&&state.offers.some(Boolean);
    if(offerOpen)state.notices=(state.notices??[]).filter(n=>!String(n.key??'').startsWith('aug-picked:'));
    const picked=owned.at(-1);
    if(picked&&!offerOpen){
      const row=ranked.find(r=>r.name===picked);
      noticePush(state,'aug-picked:'+picked,{
        at:Date.now(),stage:'augment',dimension:'augment',
        text:`已选海克斯 · ${picked}`+(row?`（${champName} ${Number(row.rank)>0?'No.'+Number(row.rank):'排名未上榜'}${row.tier?' · '+row.tier:''}）`:''),
        brief:augmentPickLine(picked).slice(0,58),
      });
    }
    // 3) 阵容：单条消息原地更新，内容用表格（阵营/英雄/胜率/强度）——
    //    以前拼成一行文字，中文宽度不齐看起来很乱；现在交给渲染层排成四列。
    //    选人阶段只列我方且不算加权；等加载页敌方五人都到齐，才出十人 + 加权胜率。
    // 本轮已有带 slots 的三选一卡片时，建议文本去掉重复的排名行。
  const hasAugmentSlots=(state.notices??[]).some(n=>Array.isArray(n.slots)&&n.slots.length);
  if(hasAugmentSlots){
    for(const item of (state.broadcasts??[])){
      if(typeof item.text==='string'){
        if(/No\.\d+/.test(item.text))item.text=stripDuplicatedRanks(item.text);
        if(item.text.includes('本局已选海克斯'))item.text=stripOwnedList(item.text);
      }
    }
    for(const item of (state.chat??[])){
      if(item.role==='assistant'&&typeof item.text==='string'&&/No\.\d+/.test(item.text))item.text=stripDuplicatedRanks(item.text);
    }
  }
  const roster=playerRows.filter(row=>row.champion);
    // 十个人都在 roster 里、且每个人都有胜率，才算凑齐；缺人时不要拿半份数据当双方强度。
    const ratesComplete=roster.length>=10&&roster.every(row=>row.winRate!=null);
    const alliesRated=roster.filter(row=>row.side!=='敌'&&row.winRate!=null).length;
    // 加载页常常拿不到 phase（实测为空字符串），空 phase 也要出表，否则敌方 5 人的胜率永远不显示。
    const earlyPhase=state.phase==='ChampSelect'||!state.phase||['Loading','GameStart'].includes(state.phase)||(state.phase==='InProgress'&&Number(state.gameSeconds)<150);
    if(roster.length&&earlyPhase){
      const allies=roster.filter(row=>row.side!=='敌');
      // 自己可能同时出现在 me 与 allies 里，去重后再算人数（大乱斗每队 5 人）。
      const allyNames=[...new Set(allies.map(row=>String(row.champion??'').trim()).filter(Boolean))].slice(0,5);
      const enemies=roster.filter(row=>row.side==='敌');
      const full=enemies.length>=5;
      // 没有数据时留空，由渲染层补「—」，避免出现「暂无数据 暂无」两列噪音。
      const cell=value=>{const text=String(value??'').trim();return !text||/^暂无/.test(text)?'—':text;};
      const tableRows=(full?[...allies,...enemies]:allies).map(row=>[cell(row.side),cell(row.champion),cell(row.winRateText),cell(row.tierText)]);
      noticeUpsert(state,'lineup',{
        at:Date.now(),stage:'loading',dimension:'plan',
        text:full?'双方阵容 · 十人胜率':'我方阵容 · 选人中'+'（敌方未知）',
        table:{head:['阵营','英雄','胜率','强度'],rows:tableRows,me:cell(me.champion)},
        // 十人齐且有全部胜率才给双方加权；没齐时只报我方，不出现「敌方 待补齐」。
        // 数据不全时宁可不写：以前会显示「我方 待统计」，加载页播报就照念了这句话。
footer:full?(ratesComplete?teamWinRates:(alliesRated>=5?'加权样本 · 我方 '+weighted('友'):'')):'',
        brief:full?(ratesComplete?('阵容 · '+(teamWinRates||'')):(alliesRated>=5?'阵容 · 我方 '+weighted('友'):'')).slice(0,90):'',
      });
    }
    // 3.5) 选人阶段的阵容分析（独立一条消息）：定位分布、缺什么、我该干什么。
    // 职业标签统一用中文，中文玩家看得更快。
    const roleZh={Tank:'坦克',Fighter:'战士',Mage:'法师',Marksman:'射手',Support:'辅助',Assassin:'刺客'};
    if(state.phase==='ChampSelect'){
      // 选人阶段敌方与备选也在 roster 里，只取我方（side==='友'）；取不到时退回 allies。
      const mineRows=roster.filter(row=>row.side==='友');
      const mine=(mineRows.length?mineRows:roster.filter(row=>row.side!=='敌'&&row.side!=='备选'))
        .map(row=>String(row.champion??'')).filter(Boolean);
      if(mine.length>=3){
        const info=name=>lolRoster[name]??null;
        const roleCount=role=>mine.filter(name=>info(name)?.roles.includes(role)).length;
        const front=roleCount('Tank')+roleCount('Fighter');
        const damage=roleCount('Mage')+roleCount('Marksman');
        const engageCount=mine.filter(name=>info(name)?.engage).length;
        const ccCount=mine.filter(name=>info(name)?.cc).length;
        const gaps=[];
        if(front<2)gaps.push('缺前排');
        if(engageCount===0)gaps.push('缺开团');
        else if(ccCount<2)gaps.push('硬控偏少');
        if(damage<2)gaps.push('缺持续输出');
        const verdict=gaps.length?gaps.join(' · '):'结构完整（前排/开团/输出都有）';
        const meInfo=info(String(me.champion??''));
        let role='';
        if(meInfo){
          const isFront=meInfo.roles.includes('Tank')||meInfo.roles.includes('Fighter');
          const isBack=meInfo.roles.includes('Mage')||meInfo.roles.includes('Marksman')||meInfo.roles.includes('Support');
          if(isFront&&front<2)role='顶前排承伤，别一个人绕后切后排';
          else if(isFront&&engageCount===0)role='你来开团，进场先控住关键目标';
          else if(isFront)role='跟主坦一起进场，切对面前后排之间';
          else if(isBack&&front>=2)role='站后排输出，等前排开团后再进场';
          else if(isBack)role='没有前排兜底，躲在塔后消耗，别贴身';
        }
        const lines=[
          '我方阵容  '+mine.map(name=>{const row=info(name);const zh=roleZh[row?.roles?.[0]]??row?.roles?.[0]??'';return row?(name+(zh?' '+zh:'')):name;}).join(' · '),
          '阵容判断  '+verdict,
          ...(role?['你的角色  '+role]:[]),
        ];
        const selectionCreated=noticeUpsert(state,'selection-roles',{
          at:Date.now(),stage:'selection',dimension:'plan',
          text:'选人建议 · '+String(me.champion??'本局')+'\n'+lines.join('\n'),
          brief:(role||verdict).slice(0,90),
        });
        if(selectionCreated){
          state.broadcasts=[...(state.broadcasts??[]),{at:Date.now(),text:'选人建议：'+String(role||verdict).slice(0,50),priority:2,localAlert:true,expiresAt:Date.now()+15000}].slice(-12);
        }
      }
    }
    // 4) 局势估计：十人胜率没凑齐之前不播报——缺人的估算会误导，玩家会以为那就是双方强度。
    // 同样原地更新（单条消息），幅度≥1 个百分点才改写，避免无意义刷新
    if(ratesComplete&&liveEstimate&&Number.isFinite(Number(liveEstimate.ally))){
      const ally=Number(liveEstimate.ally),previous=state.noticeWinRate??null;
      if(!previous||Math.abs(ally-Number(previous.ally))>=1){
        state.noticeWinRate={at:Date.now(),ally};
        noticeUpsert(state,'situation',{
          at:Date.now(),stage:'situation',dimension:'map',
          text:`局势估计 · 我方胜率${Number(ally)>=Number(liveEstimate.enemy)?'高于':'低于'}敌方 · 击杀 ${liveEstimate.allyKills}:${liveEstimate.enemyKills}`,
          brief:`局势 ${Number(ally)>=Number(liveEstimate.enemy)?'我方高于敌方':'我方低于敌方'}`,
        });
      }
    }
  })();
  const combinations=rows.filter(r=>r._type==='combos').sort((a,b)=>Number(b.winRate)-Number(a.winRate)).slice(0,5).map(r=>{
    let cards=r.augments;try{if(typeof cards==='string')cards=JSON.parse(cards);}catch{cards=[];}
    const names=offerNames(Array.isArray(cards)?cards:[]);
    return names.length>1?names.join(' + ')+' · 样本胜率 '+percent(r.winRate):'';
  }).filter(Boolean);
  const offered = state.ended?[]:offerNames(state.offers);
 // Champion select: show each already-picked teammate's best partners so the next pick
 // can be chosen with the synergy on screen. Local dataset only, no model round-trip.
 const pickedChampions = [...new Set([state.me?.champion, ...list(state.allies).map(player => player?.champion)].filter(Boolean))];
 const partnerHint = state.game==='lol'&&state.phase==='ChampSelect'?champSelectPartnerText(pickedChampions,{limit:3,perChampion:3}):'';
  const augmentRankingRows = state.game==='lol'&&me.champion
    ? ranked.slice(0,10).map(row => ({
        rank: Number(row.rank)>0 && Number.isFinite(Number(row.rank)) ? '#'+Number(row.rank) : '—',
        name: String(row.name ?? ''),
        tier: /^T\d+$/i.test(row.tier ?? '') ? String(row.tier).toUpperCase() : '—',
      }))
    : [];
  const candidates = ranked.filter(row => offered.includes(row.name)).map(augmentLine);
  for(const name of offered)if(!ranked.some(row=>row.name===name))candidates.push(name+' · 排名未上榜');
  // Revocation is permanent: a later death or item swap must not revive old advice.
  // Two kinds are distinguished. "Hard" means the fact the advice stated is no longer
  // true (an ally ultimate that has since been used) and it must disappear. "Stale"
  // only means the match moved on: advice expires after 45-90s while automatic
  // analyses are spaced 60s+ apart, so without keeping the last text the page fell
  // back to a status label and the user effectively never saw any advice.
  for (const reply of state.broadcasts){
    // Anything revoked elsewhere (an ally ultimate that has since been consumed) stays
    // revoked for good.
    if (reply.revoked) reply.revokedHard = true;
    // Short-lived HUD reminders may be shown while fresh, but must never come back as
    // "slightly earlier advice": they assert a fact that stops being true within seconds.
    const ephemeral = !!reply.allyUltimate;
    const expired = !!(reply.expiresAt && Date.now()>=reply.expiresAt);
    const invalid = !reply.cloudAdvice && !reply.equipmentAdvice && !adviceIsValid(reply.validity,state);
    if (reply.revokedHard || expired || invalid){
      reply.revoked = true;
      if (ephemeral) reply.revokedHard = true;
    } else {
      reply.revoked = false;
      reply.revokedHard = false;
    }
  }
  // 同一句话 45 秒内只上屏一次：
  // 实测一局里「三个都没进榜，建议刷新换一批」重复 7 次、「推荐选 歌利亚巨人」重复 6 次，
  // 界面在刷屏，观众也会觉得啰嗦。这里做单点去重（显示、截图、语音都走这条）。
  // 每次出视图前按当前英雄刷新批注（节流 30 秒）。
  const validBroadcasts = (() => {
    const seen = new Map();
    const out = [];
    for (const row of state.broadcasts.filter(r => !r.revoked)) {
      const key = String(row.text ?? '').slice(0, 80);
      const previous = seen.get(key);
      if (previous != null && Number(row.at) - previous < 45_000) continue;
      seen.set(key, Number(row.at));
      out.push(row);
    }
    return out;
  })();
  const staleBroadcast = validBroadcasts.length ? null
    : [...state.broadcasts].reverse().find(r => !r.revokedHard && r?.text && (Date.now() - (Number(r.at)||0)) < 300000);
  const staleText = staleBroadcast ? staleBroadcast.text + '（稍早建议，局势已变化）' : '';
  // The battle page shows exactly one message: whatever matters for the situation the
  // player is in right now. Picking the newest broadcast regardless of context made a
  // stale purchase hint sit on screen while the player was dead and an ace window open.
  const live = reply => {
    switch (reply.key) {
      case 'death': return me.dead === true;
      case 'augment': return (state.offers?.length ?? 0) > 0;
      case 'purchase': return me.canShop === true;
      default: return true;
    }
  };
  // A message that answers the player's current state outranks a newer generic one.
  const situationBonus = reply => (reply.key === 'death' || reply.key === 'augment' || reply.key === 'purchase') ? 2 : 0;
  const score = reply => (Number(reply.priority) || 0) + situationBonus(reply);
  const byUrgency = (a, b) => score(b) - score(a) || (Number(b.at) || 0) - (Number(a.at) || 0);
  const fitting = validBroadcasts.filter(live).sort(byUrgency);
  const cloudAdvice = [...(state.broadcasts??[])].reverse().find(r => r.cloudAdvice && !r.revokedHard && r.text && Date.now() - (Number(r.at)||0) < 300000);
  const equipmentAdvice = [...(state.broadcasts??[])].reverse().find(r => r.equipmentAdvice && !r.revokedHard && r.text && Date.now() - (Number(r.at)||0) < 300000);
  // 登录失效必须压过一切建议：这时云端建议、装备和语音都不会再来，界面若只显示
  // “等待进入游戏/局势已变化”，玩家会以为是在正常等待，而不是账号掉了。
  const authMessage = state.authRequired === true ? '登录已失效，请在设置页重新登录；云端建议与语音已暂停。' : '';
  const current = authMessage || (cloudAdvice?.text) || (equipmentAdvice?.text) || (fitting[0] ?? [...validBroadcasts].sort(byUrgency)[0])?.text || staleText || state.agentError || state.coachStatus?.label || (state.broadcasts.length?'局势已变化，正在更新针对性建议…':'等待进入游戏，检测到对局后自动生成策略建议。');
  const playbook=!state.ended&&state.augmentPlaybook?.owned===JSON.stringify([...state.ownedAugments].sort())&&state.augmentPlaybook.text!==current?'\n\n强化方案参考 · '+clock(state.augmentPlaybook.gameSeconds)+'\n'+state.augmentPlaybook.text:'';
  // 大框只显示一条最新建议：云端连续播报时其余内容只剩声音。把最近 5 分钟内的
  // 播报按普通消息一样列在正文里（最多 5 条，去重、避免刷屏），不再用浮层遮盖。
  const recentBroadcasts=[];
  {
    const seenLines=new Set();const currentLine=String(current).replace(/\s+/g,' ').trim();
    const all=state.broadcasts??[];
    for(let i=all.length-1;i>=0&&recentBroadcasts.length<5;i--){
      const r=all[i];
      if(!r||r.revokedHard||!r.text)continue;
      const at=Number(r.at)||0;
      if(Date.now()-at>300000)continue;
      const line=String(r.text).replace(/\s+/g,' ').trim();
      if(!line||line===currentLine||seenLines.has(line))continue;
      seenLines.add(line);recentBroadcasts.unshift({at:at||Date.now(),line});
    }
  }
  const recentBroadcastText=recentBroadcasts.length
    ? '\n\n最近播报\n'+recentBroadcasts.map(r=>{
        let hm='';try{hm=new Date(r.at).toTimeString().slice(0,5);}catch{}
        return `· ${hm} ${r.line.length>140?r.line.slice(0,140)+'…':r.line}`;
      }).join('\n')
    : '';
  // Only for the opening window of a match: a greeting must not linger all game.
  const companionLine = state.companionLine && Date.now() - (Number(state.matchStartedAt) || 0) < 120000
    ? String(state.companionLine)
    : '';
  const augmentTitle='当前三选一 · '+(me.champion||'等待英雄')+(knowledge.loading?' · 刷新中…':'');
  const augmentBody=candidates.join('\n')+(offered.length<3?'\n已识别 '+offered.length+'/3 个位置，其余卡片继续识别中…':'');
  // 刷新次数：候选里最大的 rerollsUsed（同一轮三张一致），让玩家能回看是否刷过。
  const rerollCount=Math.max(0,...(Array.isArray(state.offers)?state.offers:[]).map(o=>Number(o?.rerollsUsed)||0));
  const rerollLine=rerollCount>0?'\n已刷新 '+rerollCount+' 次':'';
  const equipmentUpdates=state.events.filter(e=>e.topic==='equipment').slice(-12).map(e=>`${e.time} ${e.text}`).join('\n');
  const augmentUpdates=state.events.filter(e=>e.topic==='augment-selection').slice(-8).map(e=>`${e.time} ${e.text}`).join('\n');
  const captureHint=state.augmentCaptureAvailable===false
    ? state.augmentCaptureReason==='chinese_language_unavailable'?'系统未安装中文识别语言包，可在 Windows 设置添加简体中文文字识别；日志中的强化信息仍会同步。':'文字识别暂不可用，正在自动重试；日志中的强化信息仍会同步。'
    : state.augmentCaptureReason==='capture_failed'?'游戏画面暂未采集成功，正在自动重试；日志中的强化信息仍会同步。':'等待识别游戏内三选一面板';
  const heroStats = (state.game==='lol'?'大乱斗英雄样本胜率\n':'英雄样本胜率\n') + (hero ? `${hero.name??hero.champion} · ${hero.tier!=null?tierText(hero.tier):''} · ${percent(hero.winRate)}${hero.version ? ' · 版本 ' + hero.version : ''}` : friendlyKnowledgeMessage(knowledge.message) || '等待英雄知识检索');
  // 双方存活人数：教练要在被 busy/背压吞掉的 tick 里也能记住“配合窗口”，
  // 所以这里和云端的 aliveCounts 用同一套口径（先按英雄名去掉本人，再补自己一次）。
  const sideAlive=(()=>{
    if(typeof me.dead!=='boolean')return null;
    const self=String(me.champion??'');
    const alive=people=>list(people).filter(p=>p&&p.dead!==true&&String(p?.champion??'')!==self).length;
    return {alliesAlive:alive(state.allies)+(me.dead?0:1),enemiesAlive:alive(state.enemies)};
  })();
  return {
    game: state.game, mode:state.mode, match: state.match, matchStartedAt:state.matchStartedAt, matchWin: state.matchWin === true ? true : state.matchWin === false ? false : null, gameTime: state.game==='generic'?(state.phase==='CapturePaused'?'观察已停止':'观察中'):clock(state.gameSeconds), phase:state.phase, ended: state.ended,
    ...(sideAlive??{}),
    selfChampion: shortChampion(me.champion),
    viewerFacts:{items:items(state.game==='lol'?list(me.items).filter(isCompletedItem):me.items).split('、').filter(Boolean),
      augments:[...state.ownedAugments],enemies:state.enemies.map(p=>p.champion).filter(Boolean)},
    // The coach needs to know the player is dead before it decides whether it may spend a
    // turn: a death reminder is worth bypassing a busy voice queue, nothing else is.
    dead: me.dead===true, respawn: Number.isFinite(Number(me.respawn)) ? Number(me.respawn) : null,
    selfIdentityAt: state.selfIdentityAt,
    selfChampionAlias: typeof me.championAlias==='string' ? me.championAlias : '',
    // 窄条/收起态只显示一行：把内联信息的速览也排进播报队列（id 稳定，不会重复念）。
    playback:[...validBroadcasts.map(r=>{
       const voiceCategory=r.praiseChain?'praise':r.choiceReaction?'choice':r.humanMoment?(r.humanKind==='death'?'death':'human'):r.urgentSpeech?'confirm':r.equipmentAdvice?'equipment':r.cloudAdvice?'tactical':r.localAlert?'info':r.stage==='pregame'?'info':'';
       return {id:r.praiseChain?'praise:'+r.praiseChain:String(r.at)+':'+r.text,at:r.at,text:r.text,priority:r.priority??0,...(r.noSpeech?{noSpeech:true}:{}),...(r.urgentSpeech?{urgentSpeech:true}:{}),...(r.equipmentAdvice?{importantSpeech:true}:{}),...(voiceCategory?{voiceCategory}:{}),...(r.praise?{topic:'praise'}:{}),...(r.praiseChain?{praiseChain:r.praiseChain}:{}),expiresAt:r.expiresAt??r.validity?.expiresAt??null};}),
     ...(state.notices??[]).filter(n=>n.brief&&Date.now()-n.at<300000).map(n=>{
       const key=String(n.key??'');
       // 海克斯推荐/改选：当前条念完立即补播（不打断战术建议）；核对出装只是过渡状态，只上屏不出声。
       const importantSpeech=/^aug-offer:/.test(key)||/^aug-fix:/.test(key)||/^aug-picked:/.test(key);
       const noSpeech=/^equip-check:/.test(key);
       const noticeCategory=/^aug-picked:/.test(key)?'augment-picked':/^aug-offer:/.test(key)&&/排名靠后|都不推荐/.test(String(n.brief??''))?'augment-note':/^aug-offer:/.test(key)||/^aug-fix:/.test(key)?'augment':'info';
       return {id:'notice:'+n.key,at:n.at,text:n.brief,priority:2,expiresAt:n.at+180000,voiceCategory:noticeCategory,...(importantSpeech?{importantSpeech:true}:{}),...(noSpeech?{noSpeech:true}:{})};
     })].sort((a,b)=>a.at-b.at),
    // 已安静、但还没上屏的连杀链：云端教练据此生成一句话点评。
    // 超过宽限仍未填充时由 settlePraise 用本地兜底补上。
    pendingPraise:Object.values(state.praiseChains??{}).filter(chain=>chain&&!chain.settled&&!chain.cloudFilled).map(chain=>({chain:chain.key+'@'+chain.chainAt,streak:chain.streak,side:chain.side,hero:chain.hero??'',victims:Array.isArray(chain.victims)?chain.victims:[],revenge:Array.isArray(chain.revenge)?chain.revenge:[],at:Number.isFinite(chain.lastAt)?chain.lastAt:0})),
    revokedPlayback:state.broadcasts.filter(r=>r.revoked).map(r=>String(r.at)+':'+r.text),
    keywords:[...new Set([me.champion,...state.allies.map(p=>p.champion),...state.enemies.map(p=>p.champion),...list(me.items).map(i=>typeof i==='string'?i:i.name),...state.ownedAugments,...offerNames(state.offers)].filter(Boolean))].slice(0,64),
    // 关键词按类型分开，界面才能用同一套配色给正文高亮与左侧类别标签上色。
    championKeywords:[...new Set([me.champion,...state.allies.map(p=>p.champion),...state.enemies.map(p=>p.champion)].filter(Boolean))].slice(0,24),
    itemKeywords:[...new Set(list(me.items).map(i=>typeof i==='string'?i:i.name).filter(Boolean))].slice(0,24),
    augmentKeywords:[...new Set([...state.ownedAugments,...offerNames(state.offers)].filter(Boolean))].slice(0,24),
    title: '金宝 · ' + (state.game === 'lol' ? '英雄联盟' : state.game === 'wzry' ? '王者荣耀' : me.genericState?.gameName??'游戏教练'),
    summary: state.game==='generic'?'所选窗口 · '+(me.genericState?.windowTitle??'等待观察'):[shortChampion(me.champion), me.level != null ? 'Lv' + me.level : '', me.k != null ? `${me.k}/${me.d ?? 0}/${me.a ?? 0}` : '', me.gold != null ? '金币 ' + me.gold : ''].filter(Boolean).join(' · '),
    // Cheap confirmation signal for the coach's pre-flight guard: it must decide whether
    // a turn is worth a context read without reading the context.
    ownedAugmentCount: state.ownedAugments.length,
    advice: (state.game==='generic'?[me.genericState?.gameName||'游戏身份待核实',me.genericState?.gameMode,me.genericState?.roundState==='between'?'等待下一局':'当前窗口观察中']:['对局 '+clock(state.gameSeconds),shortChampion(me.champion),me.level!=null?'Lv'+me.level:'',me.k!=null?`${me.k}/${me.d??0}/${me.a??0}`:'',me.gold!=null?'金币 '+me.gold:'']).filter(Boolean).join(' · ')+'\n\n'+(companionLine?companionLine+'\n\n':'')+current+playbook+recentBroadcastText+(state.game==='lol'&&offered.length?'\n\n海克斯推荐 · 当前三选一\n'+candidates.join('\n'):'')+(state.game==='lol'&&state.ownedAugments.length?'\n\n本局已选海克斯\n'+state.ownedAugments.join('、'):'')+(partnerHint?'\n\n'+partnerHint:''),
    equipment: '当前装备\n' + (own || '等待装备日志') + '\n\n推荐出装\n' + (state.equipment || builds.join('\n\n') || friendlyKnowledgeMessage(knowledge.message) || '进入对局后自动检索并结合装备与海克斯更新建议。')+(!state.ended&&state.equipmentStatus?'\n'+state.equipmentStatus:'')+(state.equipmentAssumptions.length?'\n\n待确认的强化推测\n'+state.equipmentAssumptions.map(a=>`第${a.round}轮暂按 ${a.name} 考虑`).join('\n'):'')+(equipmentUpdates?'\n\n装备动态\n'+equipmentUpdates:''),
    augments: state.game==='wzry'?'王者荣耀常规对局没有海克斯强化。可在战况页查看建议，或通过聊天咨询当前局势。':
      (offered.length?augmentTitle+'\n按该英雄适配排名排序\n'+augmentBody+rerollLine+'\n\n':'')+(state.game==='lol'&&me.champion&&augmentRankingRows.length?'英雄 Top10 海克斯 · '+(shortChampion(me.champion)||'等待英雄')+'\n\n':'英雄 Top10 海克斯 · '+(shortChampion(me.champion)||'等待英雄')+'\n'+(ranked.slice(0,10).map(augmentLine).join('\n')||friendlyKnowledgeMessage(knowledge.message)||'正在查询英雄适配排名…')+'\n\n')+'资料库推荐组合 · '+(me.champion||'等待英雄')+'\n'+(combinations.join('\n')||'暂无该英雄的组合记录')+
      (offered.length?'\n\n本轮已见 '+state.offerHistory.length+'/6':'\n\n'+captureHint)+'\n\n本局已选\n'+(state.ownedAugments.join('、')||'尚未收到强化选择日志')+(augmentUpdates?'\n\n强化动态\n'+augmentUpdates:''),
    // 英雄专属排名用表格渲染（三列等宽），文本里不再重复这段列表。
    augmentsRankingRows: augmentRankingRows,
    augmentOfferKey: (state.offers?.length ? state.augmentOfferKey : '') ?? '',
    augmentOfferText: (state.offers?.length ? state.augmentOfferText : '') ?? '',
    augmentsIsRanking: augmentRankingRows.length>0,
    players: (teamWinRates?teamWinRates+'\n\n':'')+'英雄胜率 ↓\n'+(roster.join('\n') || '等待双方英雄数据。'),
    teamWinRates,
    knowledgeStatus:knowledge.failed?friendlyKnowledgeMessage(knowledge.message):'',
    leaderboard:knowledge.leaderboard??null,
    teamWinRatesNote:liveEstimate?LIVE_ESTIMATE_NOTE:TEAM_STRENGTH_NOTE,
    liveTeamEstimate:liveEstimate,
    // 供智能体动态顶部常驻显示：对局时间/等级/KDA/金币，随每次状态刷新跳动。
    liveStats: state.game==='generic'?null:{
     clock: clock(state.gameSeconds),
     champion: (me.champion??''),
     level: me.level??null,
     kda: (me.k!=null&&me.d!=null&&me.a!=null)?me.k+'/'+me.d+'/'+me.a:'',
     gold: me.gold??state.gold??null,
    },
    confirmation:augmentConfirmation(state,rows,Date.now(),{panelOpen:(state.offers??[]).length>0}),
    heroStats,
    playerRows,
    recommendedItemRows,
    stats: heroStats+'\n\n'+roster.join('\n'),
    teamfight: state.teamfight || '可在聊天中询问本局团战打法；建议会结合双方阵容和当前装备。',
    // The events page now mirrors exactly the window the Agent receives, so "why did it
    // ignore that event?" is answerable from the UI instead of from logs. Held-back rows
    // are called out rather than silently hidden.
    events: (()=>{const {rows,heldBack}=eventWindow(state.events);const body=rows.map(e=>`${e.time} ${e.text}`).join('\n');return (body||'等待关键事件：装备购买、海克斯选择、团灭和重要目标。')+(heldBack?`\n（更早 ${heldBack} 条未进入智能体上下文，可在聊天中要求查询）`:'');})(),
    chat: state.chat.filter(r => !r.hidden).slice(-12).map(r => `${r.origin==='viewer'?(r.role==='user'?'观众 · '+(r.nick||'观众'):'金宝 · 回应观众'):(r.role === 'user' ? '我' : '教练')}：${r.text}`).join('\n\n') || '输入问题，与教练讨论当前对局。',
   // The battle page is one conversation: advice the coach published and the turns the
   // player exchanged are merged into a single chronological stream, oldest first.
   thread: (() => {
    const turns = state.chat.filter(r => !r.hidden).map(r => ({ role: r.role, origin: r.origin ?? '', text: r.origin==='viewer'?(r.role==='user'?'观众 · '+(r.nick||'观众')+'：':'回应观众：')+r.text:r.text, failed: r.failed === true, at: Number(r.at) || 0, kind: 'chat' }));
    const spoken = state.broadcasts.filter(b=>!b.viewerReply).map(b => ({ role: 'assistant', origin: 'coach', text: b.text, at: Number(b.at) || 0, kind: b.topic === 'praise' ? 'praise' : 'advice', dimension: b.dimension ?? '', stage: b.stage ?? '', ...(b.equipment?{equipment:b.equipment}:{}) }));
    // 原海克斯页/胜率页的内容以同一条时间线出现，玩家不用切页就能看到。
    // table/footer 透传给渲染层：阵容这类内容排成四列表格，比拼一行文字整齐得多。
    const notices = (state.notices ?? []).map(n => ({ role: 'assistant', origin: 'coach', text: n.text, at: n.at, kind: 'notice', dimension: n.dimension ?? '', stage: n.stage ?? '', ...(n.table?{table:n.table}:{}) , ...(n.footer?{footer:n.footer}:{}) , ...(n.slots?{slots:n.slots}:{}) }));
    // 时间线渲染前统一去重：三选一的候选/排名由卡片呈现，建议里再列一遍只是噪音；
    // 「本局已选海克斯」整份名单同理（已选有逐条卡片，模型复述会过期）。
    const cleanAdvice=row=>{
      if(!row||typeof row.text!=='string')return row;
      if(row.kind!=='advice'&&row.kind!=='notice')return row;
      let lines=row.text.split(/\r?\n/);
      const hasRankLines=lines.some(line=>/^\s*No\.\d+\s*·/.test(line));
      if(hasRankLines){
        lines=lines.filter(line=>!/^\s*No\.\d+\s*·/.test(line)&&!/^\s*海克斯推荐\s*·\s*当前三选一/.test(line));
      }
      if(lines.some(line=>/^\s*本局已选海克斯\s*$/.test(line))){
        const out=[];let skip=false;
        for(const line of lines){
          if(/^\s*本局已选海克斯\s*$/.test(line)){skip=true;continue}
          if(skip){if(/^\s*$/.test(line)){skip=false;continue}
            if(/[、,，]/.test(line)||line.trim().length<=24){continue}
            skip=false;}
          out.push(line);
        }
        lines=out;
      }
      const text=lines.join('\n').replace(/\n{3,}/g,'\n\n').trim();
      return text===row.text?row:{...row,text};
    };
    return [...spoken, ...notices, ...turns].map(cleanAdvice).filter(r => r.text).sort((a, b) => a.at - b.at).slice(-40);
   })(),
   // Events are too long to list here; the page keeps only the newest line and updates it.
   eventTicker: (() => { const last = state.events.at(-1); return last ? `${last.time ?? ''} ${last.text ?? ''}`.trim() : ''; })(),
    chatRows: state.chat.filter(r => !r.hidden).slice(-40).map(r => ({role:r.role,origin:r.origin??'',text:r.origin==='viewer'?(r.role==='user'?'观众 · '+(r.nick||'观众')+'：':'回应观众：')+r.text:r.text,at:r.at,failed:r.failed===true})),
    suggestedQuestion: suggestOverlayQuestion(state),
    // 经验库给出的历史段落（已带标题与实际字节预算）；教练消息里包含整份 context，
    // 因此把它放进视图就等于放进提示词，无需再改消息构造。
    experience: typeof state.experienceSection==='string' ? state.experienceSection : '',
    status: state.agentStatus|| (knowledge.loading ? '正在检索推荐…' : ''), updatedAt: state.at,
    // 常驻给状态点/标题用：登录已失效时优先提示“请重新登录”，而不是“模型异常”。
    authRequired: state.authRequired === true, authError: authMessage,
  };
}

// 启动时是否该跳过这个日志的历史内容。
// 实测事故（2026-11-15 19:21）：应用重启后从 0 偏移重放了 11-14 23:12 那局 2.37MB 的
// 对局日志，旧对局被当成"正在打"，悬浮窗把开播语和结束语又播了一遍，游戏时钟永远停在 08:19。
// 规则：首次见到、且最后写入已经超过 5 分钟的文件，只跟新写入的内容，不重放历史。
export const STALE_LOG_MS = 5 * 60 * 1000;
export function skipStaleHistory({ size, mtimeMs, now = Date.now(), maxAgeMs = STALE_LOG_MS } = {}) {
  if (!Number.isFinite(size) || size <= 0) return false;
  if (!Number.isFinite(mtimeMs)) return false;
  return now - mtimeMs > maxAgeMs;
}
export async function createOverlayService({ stateDir, agentChat, agentImage, search, pollMs = 200, equipmentDebounceMs=2000, equipmentCooldownMs=30000, equipmentOpeningRetryMs=15000, knowledgeRetryMs=15000,activity,canAutoRequest,experience=null,praiseCloudGraceMs=0,preloadAramSnapshot=undefined }) {
  const rawSearch=search;
  search=createKnowledgeSearch(rawSearch);
  // 十人胜率是每日快照：空闲时一次预取整份榜单，对局中直接本地查表，不再按英雄检索。
  // 测试环境默认关闭（会多打约 170 条请求，干扰用例里的检索计数）；线上默认开启。
  const aramSnapshot = createAramSnapshot({ stateDir });
  const preloadAram = preloadAramSnapshot === undefined ? !process.env.NODE_TEST_CONTEXT : !!preloadAramSnapshot;
  const snapshotSearch = preloadAram ? createKnowledgeSearch(rawSearch, { spacingMs: 60, bulkSpacingMs: 25, bulkConcurrency: 3 }) : null;
  let aramPreloadTask = null;
  let aramPreloadRetryAt = 0;
  const logs = join(stateDir, 'logs'), output = join(stateDir, 'overlay-state.json');
  // 高光截图：关键事件（多杀/团灭/破水晶/大龙/首杀）各留一张，每局上限 6 张，本机存储。
  const highlights = createHighlights({ stateDir });
  const capturedHighlights = new Set();
  // 本地人味句/选择反馈也落盘，对局详情页才能完整回放当时说过的每句话。
  const momentsFile = join(stateDir, 'local-moments.jsonl');
  // 玩家写的批注：每 30 秒读一次，按当前英雄取最近三条，注入提示词让建议立刻变化。
  const annotationsFile = join(stateDir, 'annotations.jsonl');
  let annotationsAt = 0;
  const loadUserNotes = async champion => {
    if (!champion) return [];
    if (Date.now() - annotationsAt < 30000 && Array.isArray(state.userNotes)) return state.userNotes;
    annotationsAt = Date.now();
    let rows = [];
    try {
      rows = (await readFile(annotationsFile, 'utf8')).split(String.fromCharCode(10)).filter(Boolean)
        .map(line => { try { return JSON.parse(line); } catch { return null; } }).filter(Boolean);
    } catch { rows = []; }
    const cutoff = Date.now() - 30 * 24 * 60 * 60 * 1000;
    return rows
      .filter(row => row && row.champion === champion && Number(row.at) >= cutoff)
      .slice(-3)
      .map(row => ({ text: String(row.text ?? '').slice(0, 40), tags: Array.isArray(row.tags) ? row.tags.slice(0, 2) : [] }));
  };
  const loggedMoments = new Set();
  await mkdir(logs, { recursive: true });
  const router=createOverlayRouter(), offsets = new Map();
  const memory = createGameMemory(stateDir);
 // Relationship state survives between matches; it only moves on recorded facts.
 const companion = createCompanion({ stateDir });
  let state=router.state();
  // Praise tone follows the mentor the player actually picked. That setting lives in
  // the speech settings written by the same process tree, so it is read lazily and
  // cached briefly instead of threading a role callback through every caller.
  let praiseRole='jinbao', praiseRoleAt=0;
  const currentPraiseRole=async()=>{
    if(Date.now()-praiseRoleAt<5000)return praiseRole;
    praiseRoleAt=Date.now();
    try{const saved=JSON.parse(await readFile(join(stateDir,'speech-settings.json'),'utf8'));if(PRAISE_ROLES.includes(saved?.role))praiseRole=saved.role;}catch{}
    return praiseRole;
  };
  let restoredChat;
  try{const saved=JSON.parse(await readFile(join(stateDir,'overlay-chat.json'),'utf8'));if(saved&&Array.isArray(saved.chat))restoredChat=saved;}catch{}
  if(restoredChat&&!restoredChat.game&&!restoredChat.match){state.chat=restoredChat.chat.slice(-50);restoredChat=null;}
  let knowledge = {}, knowledgeKey = '', refreshTask = null, refreshQueued = false, scanning = false, closed = false, busy = false, askGeneration = 0;
  // 等待态总榜（performRefresh 里写入，视图直接读，避免被 knowledge 覆盖丢掉）
  let leaderboardData = null;
  let lastIdleLeaderboardAt = 0;
  // 启动后先给 5 秒宽限：状态可能是空的，此时不该立刻拉总榜（会白白多两次请求）
  const bootAt = Date.now();
  let forceRefresh = false, cached = { key: '', rows: [], candidates: new Map(), heroes: new Map() };
  // 十人胜率是每日快照，没必要每局重查：跨对局记住 10 分钟，
  // 同一晚再排到相同英雄时页面直接出数（新对局的 cached.heroes 从这份记忆里补）。
  const heroMemo = new Map(), HERO_MEMO_TTL_MS = 10 * 60 * 1000;
  let retryKnowledgeAt=Infinity;
  let lastForcedKnowledgeAt=0;
  const contextKey = () => state.game+':'+state.match+':'+state.matchStartedAt+':'+state.me.champion+':'+JSON.stringify([offerNames(state.offers).sort(),[...state.ownedAugments].sort(),rosterChampions(state).sort()]);
  const baseContextKey = () => state.game+':'+state.match+':'+state.matchStartedAt+':'+(state.phase==='ChampSelect'?'selection':state.me.champion);
  // 等待态（大厅空闲、没有当前英雄也没有备选席）用总榜填满两页，避免空着；
  // 有英雄或进入对局后立即回到原本的本局数据。
  // 什么算"没有对局"：结算/大厅/无对局都算。之前用"没有当前英雄"判断，
  // 打完一局后英雄名会一直留着，于是总榜永远不出现（实测结算态两页仍是本局数据）。
  const idleNoMatch=()=>state.game!=='wzry'&&(state.ended===true
   ||['EndOfGame','None','Lobby','WaitingForStats','Matchmaking','PreEndOfGame'].includes(String(state.phase??''))
   ||(!state.match&&!state.me.champion));
  const idleLeaderboard=()=>{
  const forceIdle=typeof staleForIdle!=='undefined'&&staleForIdle;
    const book=knowledge.leaderboard??leaderboardData;
    if(!(idleNoMatch()||forceIdle)||!book)return null;
    const hex=Array.isArray(book.hextech)?book.hextech:[];
    const heroes=Array.isArray(book.heroes)?book.heroes:[];
    if(!hex.length&&!heroes.length)return null;
    const names=new Map((knowledge.rows??[]).filter(row=>Number.isInteger(Number(row?.id))).map(row=>[Number(row.id),row.name]));
    const out={};
    if(hex.length){
     out.augments=hextechLeaderboardPage(hex);
     out.augmentsRows=leaderboardRowData(hex,{limit:10,withChampion:true});
     out.augmentsIsLeaderboard=true;
    }
    if(heroes.length){
     out.players=heroLeaderboardPage(heroes,{topRune:row=>{const id=topRuneId(row);return id===null?'':(names.get(id)??'');}});
     out.playersRows=leaderboardRowData(heroes,{limit:10});
     out.playersIsLeaderboard=true;
    }
    return out;
  };
  // 静止判定：日志停更（如对局结束时客户端退回大厅、或采集被打断）后，
  // 状态里的 phase 可能还残留在 InProgress，导致总榜不显示。用一个指纹判定“还在动”。
  let stateFingerprint='';let stateChangedAt=Date.now();
  let staleForIdle=false;
  // 日志总量与最后一次增长时间：日志不再变长才是真的“没在对局里”。
  let logBytes=-1;let logGrewAt=Date.now();
  // 智能体动态的展示行 + 单调修订号；快通道与整份状态共用同一份计算。
  const activityView=()=>{const line=withEventFallback(activity?.snapshot?.(state),state);return activity&&typeof activity.revision==='function'?{...line,rev:activity.revision()}:line;};
  const view=()=>{
   const fp=[state.phase,state.gameSeconds,state.match,state.me?.champion,state.me?.level,state.me?.k,state.me?.d,state.me?.a,state.me?.gold].join('|');
   if(fp!==stateFingerprint){stateFingerprint=fp;stateChangedAt=Date.now();}
   staleForIdle=Date.now()-stateChangedAt>150000;
   const idle=idleLeaderboard();
   // 胜率页默认渲染的是英雄表格；空闲总榜是文本，需要显式告诉渲染层改用文本。
   const built=stripViewSources({...overlayView(state,knowledge),...(idle??{}),playersIsLeaderboard:!!idle?.players,
    agentActivity:activityView()},state);
   // 正文开头的“对局 12:56 · 英雄 · Lv · KDA · 金币”这行已经并入智能体动态那条，
   // 再留在正文里就变成上下两行重复（实测被指出是重复占位）。
   if(built&&typeof built.advice==='string')built.advice=built.advice.replace(/^对局 [^\n]*\n+/,'');
   return built;
  };

  async function save() {
    if (closed) return;
    // 局结束时把这一局交给经验库（同一局只会提炼一次；未成交给胜负事实，因此只沉淀与胜负无关的教训）。
  if(experience && experience.pack){
   try{
    const tags=['game:'+(state.game||'lol')];
    if(state.me?.champion)tags.push('champ:'+state.me.champion);
    for(const name of state.ownedAugments??[])if(name)tags.push('aug:'+name);
    if(state.phase)tags.push('phase:'+String(state.phase).toLowerCase());
    if(state.me?.dead===true)tags.push('event:death');
    const packed=await experience.pack({tags});
    if(packed && packed.section!==state.experienceSection)state.experienceSection=packed.section;
   }catch{}
  }
  if(experience && state.ended){
   const facts={game:state.game,match:state.match,champion:state.me?.champion??'',ended:true,
    deaths:(state.events??[]).filter(e=>/阵亡|死亡|被击杀/.test(String(e?.text??''))).length,
    recognition:{blindFrames:Number(state.captureBlind)||0}};
   Promise.resolve().then(()=>experience.finish?.(facts)).catch(()=>{});
  }
  await writeFile(output + '.tmp', JSON.stringify(view()), { mode: 0o600 });
    await rename(output + '.tmp', output);
    await writeFile(join(stateDir,'overlay-chat.json'),JSON.stringify({game:state.game,match:state.match,matchStartedAt:state.matchStartedAt,chat:state.chat}),{mode:0o600});
    await memory.snapshot(personalMemoryState(state), knowledge.rows ?? []);
  }
  // Serialize disk snapshots: model requests and polling may finish concurrently.
  let writes = Promise.resolve();
  // 三选一无把握时悬浮窗会弹确认；以前只有画面没有声音，玩家经常说“没看到确认”。
  // 同一个确认只播报一次，播报后玩家至少知道要回来点一下。
  let lastConfirmedPromptId='';
  // 每局结束后异步归档一次：原始日志/抽样截图/可回放事件进入本机测试库。
  let archivedSessionMatch='';
  const flush = () => (writes = writes.catch(() => {}).then(save));
  // 出装任务诊断：记录每次触发/被拦截的原因与间隔，下一局用来验证风暴是否被压住。
  const equipmentTaskLog=join(logs,'equipment-task.jsonl');
  let equipmentLogWrites=Promise.resolve();
  const appendEquipmentTaskLog=entry=>{
   equipmentLogWrites=equipmentLogWrites.catch(()=>{}).then(async()=>{
    try{
     const line=JSON.stringify({schema:1,at:Date.now(),game:state.game??null,match:state.match??null,...entry})+'\n';
     try{const info=await stat(equipmentTaskLog);if(info.size>2*1024*1024)await rename(equipmentTaskLog,equipmentTaskLog+'.1');}catch{}
     await appendFile(equipmentTaskLog,line,{mode:0o600});
    }catch{}
   });
  };
  const equipmentCoach=createEquipmentCoach({getState:()=>state,canRequest:canAutoRequest,agentChat,save:flush,onLog:appendEquipmentTaskLog,onAdvice:async(current,answer,reason)=>{
     const stage=reason==='opening'?'opening':reason==='death'?'death':'purchase';
     // 六件顺序回写到图标层：只更新文字不让图标变，玩家会以为没听进去。
     const planMatch=String(answer??'').match(/六件顺序[：:][^\n]*/);
    const reasonText=sanitizeBroadcast(humanizeChampions(condenseAdvice(answer)))||'已按当前海克斯和装备更新六件顺序。';
    const event={game:current.game,match:current.match,at:Date.now(),kind:'equipment-advice',broadcast:reasonText,priority:2,validity:createAdviceValidity(stage,current),...(planMatch?{equipmentPlan:planMatch[0]}:{})};
    router.apply(event,'coach_broadcasts.jsonl');await appendFile(join(logs,'coach_broadcasts.jsonl'),JSON.stringify(event)+'\n',{mode:0o600});
    // 告诉装备教练这次回答有没有带六件顺序：没有就立刻重试，否则图标层会停在旧计划。
    return {hasPlan:Boolean(planMatch)};
  },debounceMs:equipmentDebounceMs,cooldownMs:equipmentCooldownMs,openingRetryMs:equipmentOpeningRetryMs,minGapMs:8000});
  function refresh(force = true) {
    if(closed)return Promise.resolve();
    if(force)search.clear();
    forceRefresh ||= force;
    if(refreshTask){refreshQueued=true;return refreshTask;}
    refreshTask=(async()=>{do{refreshQueued=false;await performRefresh();}while(refreshQueued&&!closed);})().finally(()=>{refreshTask=null;});
    return refreshTask;
  }
  async function enrichEnemyAugmentSelections(){
 const pending=(state.augmentSelections??[]).filter(row=>row&&row.side==='enemy'&&!row.rankChecked);
 for(const row of pending.slice(-2)){
  row.rankChecked=true;
  try{
   const result=await search({game:'lol',query:String(row.hero??''),filter:{_type:'augments'},limit:10});
   const hit=(result?.results??[]).map(item=>item?.data).find(data=>data&&data.name===row.augment);
   if(hit){row.rank=Number(hit.rank)>0?Number(hit.rank):null;row.tier=String(hit.tier??'');row.effect=row.effect||String(hit.desc??hit.effect??'').slice(0,160);}
  }catch{}
  if(row.alerted)continue;
  const high=HIGH_THREAT_AUGMENTS.has(row.augment);
  if(!high&&!(row.rank&&row.rank<=20))continue;
  row.alerted=true;
  const rankText=row.rank?('排名第'+row.rank):'排名靠前';
  const text='敌方'+String(row.hero||'敌人')+'选了'+row.augment+'，'+rankText+'，注意提防';
  if(!(state.broadcasts??[]).some(item=>item&&item.text===text))state.broadcasts=[...(state.broadcasts??[]),{at:Date.now(),text,priority:3,localAlert:true,expiresAt:Date.now()+15000}].slice(-12);
 }
}

async function performRefresh() {
 void enrichEnemyAugmentSelections();
    const selecting=state.phase==='ChampSelect';
    const champion = state.me.champion;
    const game = state.game;
    if (!champion&&!rosterChampions(state).length) throw Object.assign(Error('请先进入对局'), { status: 409 });
    const key = contextKey();
    const baseKey = baseContextKey();
    const force = forceRefresh; forceRefresh = false;
    if(force)search.clear();
    if(cached.key!==baseKey)cached={key:baseKey,rows:[],candidates:new Map(),heroes:new Map()};
    const cache = cached;
    const stillCurrent = () => !closed && key === contextKey();
    knowledge = { ...knowledge, loading: true }; await flush();
    // Record the attempt up front: if this line is missing afterwards the refresh never
    // started at all, which is a different bug from a lookup that returned nothing.
    try{await writeFile(join(stateDir,'knowledge-status.json'),JSON.stringify({at:Date.now(),phase:'started',game:state.game,match:state.match,champion:state.me.champion,rows:(knowledge.rows??[]).length}));}catch{}
    const errors=[];
    const failed=e=>errors.push(Number(e?.status)||503);
    // 渐进发布时也要带上失败状态：否则页面先看到胜率、状态栏却短暂空白，
    // 看起来像「数据到了却没加载成功」。最终记录复用同一句话。
    const knowledgeMessage=()=>errors.includes(429)?'检索请求受限，稍后重试':errors.some(s=>s===401||s===403)?'检索授权暂不可用，请查看设置':errors.length?'检索暂时失败，正在重试':([...cache.heroes.values()].flat().length?'':'未收录匹配的英雄数据');
    // 上一次刷新失败留下的状态：本轮的 base 查询可能因为 1.2 秒重试间隔被跳过，
    // 此时 errors 为空并不代表恢复，不能把「检索失败」悄悄清掉（测试与实际都会看到闪烁）。
    const previousFailure={failed:knowledge.failed===true,message:knowledge.message??''};
    try {
      const offered = offerNames(state.offers).slice(0,4);
      const base = async () => {
        if(selecting||!champion||(!force&&(cache.baseLoaded||Date.now()<(cache.baseRetryAt??0))))return;
        // 选完英雄后首次查询常常落空（名字还没解析好），15 秒的重试间隔让页面空着很久。
        // 未拿到数据时快速重试；拿到数据后 baseLoaded 会挡住后续重复查询。
        cache.baseRetryAt=Date.now()+1200;
        const results=await Promise.allSettled(game==='wzry'?[search({game,query:champion,limit:3})]:[
          search({game,query:champion,filter:{_type:'coreBuilds'},limit:3}),
          search({game,query:champion,filter:{_type:'augments'},limit:10}),
          search({game,query:champion,filter:{_type:'combos'},limit:5}),
        ]);
        for(const r of results)if(r.status==='rejected')failed(r.reason);
        const fresh=results.flatMap(r=>r.status==='fulfilled'?(r.value.results??[]).map(item=>item.data):[]);
        // An empty successful response can be a transient service/cache miss.
        // Keep useful rows and retry missing sections instead of marking the
        // whole hero lookup complete forever.
        const refreshedTypes=new Set(fresh.map(row=>row?._type));
        cache.rows=[...fresh,...cache.rows.filter(row=>!refreshedTypes.has(row?._type))];
        cache.baseLoaded=results.every(r=>r.status==='fulfilled'&&r.value.results?.length>0);
      };
      // 等待态（没有当前英雄）时取两份总榜，避免海克斯页/胜率页空着；
      // 数据是每日快照，缓存 10 分钟即可，进入对局后不再请求。
      // 只在真正空闲时取总榜：选人阶段（有备选席英雄）继续走既有的按英雄查询，
      // 否则会多打两次请求并和备选席数据重复。
      const idleWait=game==='lol'&&!champion&&!rosterChampions(state).length;
      if(idleWait&&(force||!cache.leaderboard||Date.now()-(cache.leaderboardAt??0)>600000)){
        const [hexRes,heroRes]=await Promise.allSettled([
          search({game,query:'大乱斗',dataset:'leaderboard',board:'hextech',limit:10}),
          search({game,query:'大乱斗',dataset:'leaderboard',board:'heroes',limit:20}),
        ]);
        const pick=res=>res.status==='fulfilled'?(res.value.results??[]).map(item=>item.data):[];
        const hexRows=pick(hexRes),heroRows=pick(heroRes);
        if(hexRows.length||heroRows.length){leaderboardData={hextech:hexRows,heroes:heroRows};cache.leaderboardAt=Date.now();}
        if(hexRes.status==='rejected')failed(hexRes.reason);
        if(heroRes.status==='rejected')failed(heroRes.reason);
      }
      // 面板刷新后会换出 Top10 里没有的强化名，排序/推荐就无从算起。
      // 这里按名字补查一次（最多 3 个，且按名字缓存），让确认面板能按真实排名排序。
      // 只有发生过刷新（reroll）才需要补查：首轮面板的候选已在 Top10 里，
      // 无条件补查会让首次查询多打请求（既有用例断言了检索次数）。
      const rerolled=(state.offers??[]).some(offer=>offer&&(offer.reroll===true||Number(offer.rerollsUsed??0)>0));
      if(game==='lol'&&champion&&rerolled){
        const offered=offerNames(state.offers).slice(0,4);
        const known=new Set(cache.rows.map(row=>row?.name).filter(Boolean));
        const need=offered.filter(name=>!known.has(name)&&!cache.optionRanked?.has(name));
        await Promise.all(need.map(async name=>{
          try{
            const result=await search({game,query:name,filter:{_type:'augments'},limit:10});
            const rows=(result.results??[]).map(item=>item.data).filter(row=>row&&row.name===name);
            if(rows.length){cache.rows=[...rows,...cache.rows];}
            cache.optionRanked=cache.optionRanked??new Set();cache.optionRanked.add(name);
          }catch{}
        }));
      }
      await Promise.all([base(),...rosterChampions(state).filter(name=>game==='lol'&&(force||!cache.heroes.has(name))).map(async name=>{
        try{
          // 先用本地快照：服务器每日榜单已在空闲时整份拉好，对局中查表不等网络；
          // 快照没有的英雄再回退到会话记忆/单条检索（新英雄或称号变体）。
          const snapshotRow=aramSnapshot.lookup(name);
          if(snapshotRow)cache.heroes.set(name,[snapshotRow]);
          else{
            // 跨对局记忆命中就不必再查（force 手动刷新也不重拉每日快照）。
            const memo=heroMemo.get(name);
            if(memo&&Date.now()-memo.at<HERO_MEMO_TTL_MS)cache.heroes.set(name,memo.rows);
            else{
              // 先用游戏里的称号查，查不到再用本名查一次：索引里的行以本名为主键，
              // 只按称号匹配会整批落空（实测一局里十个人全是「—」）。
              const localName=lolRoster[name]?.name;
              const terms=(typeof localName==='string'&&localName&&localName!==name)?[name,localName]:[name];
              for(const term of terms){
                const result=await search({game,query:term,dataset:'aram-ranking',limit:1});
                const found=(result.results??[]).map(item=>({...item.data,_viewKind:'hero'})).filter(row=>heroStatMatches(row,name)||heroStatMatches(row,term));
                if(found.length){
                  cache.heroes.set(name,found);
                  heroMemo.set(name,{at:Date.now(),rows:found});
                  if(heroMemo.size>200)heroMemo.delete(heroMemo.keys().next().value);
                  aramSnapshot.remember(name,found[0]);
                  break;
                }
              }
            }
          }
          // 每拿到一个英雄就先把已到的行推给界面：玩家不必等十个人全部查完才看到第一列胜率。
          // 已经有这行时（手动刷新/跨对局记忆命中）不重复写盘。
          if(stillCurrent()&&cache.heroes.has(name)&&!(knowledge.rows??[]).some(row=>row?._viewKind==='hero'&&heroStatMatches(row,name))){
            knowledge={...knowledge,rows:[...offered.flatMap(option=>cache.candidates.get(option)??[]),...cache.rows,...[...cache.heroes.values()].flat()],leaderboard:cache.leaderboard,message:errors.length?knowledgeMessage():(knowledge.message??''),failed:errors.length>0||knowledge.failed===true};
            await flush();
          }
        }catch(e){failed(e);}
      }),...offered.filter(name=>game==='lol'&&champion&&(force||!cache.candidates.has(name))).map(async name=>{
        try{
        const result=await search({game,query:champion,filter:{_type:'augments',name},limit:1});
        const rows=(result.results??[]).map(item=>item.data);if(rows.length)cache.candidates.set(name,rows);
        if(cache.candidates.size>100)cache.candidates.delete(cache.candidates.keys().next().value);
        if(stillCurrent()){
          knowledge={...knowledge,rows:[...offered.flatMap(option=>cache.candidates.get(option)??[]),...cache.rows,...[...cache.heroes.values()].flat()],leaderboard:cache.leaderboard};
          updateAugmentRecommendations(state,knowledge.rows);await flush();
        }
        }catch(e){failed(e); /* Keep successful candidates and retry this slot later. */ }
      })]);
      if (stillCurrent()) {
        const stillFailed = errors.length > 0 || (!cache.baseLoaded && previousFailure.failed);
        knowledge = { rows: [...offered.flatMap(name=>cache.candidates.get(name)??[]),...cache.rows,...[...cache.heroes.values()].flat()].filter(row => row?._viewKind==='hero'|| (typeof row?.champion === 'string' && row.champion.includes(champion))||row?.name===champion||row?.title===champion), message: errors.length ? knowledgeMessage() : (previousFailure.failed ? previousFailure.message : knowledgeMessage()), failed: stillFailed };
      }
    } catch (e) {
      if(stillCurrent())knowledge = { message: e.status === 401 || e.status === 403 ? '请在设置页登录并开通攻略检索权限；自带模型密钥与检索权限独立。' : '推荐检索暂时不可用，可在聊天中咨询。' };
    } finally {
      retryKnowledgeAt=Date.now()+(errors.includes(429)?Math.max(60000,knowledgeRetryMs):knowledgeRetryMs);
      // Retrieval failures were invisible: the page only ever said "正在查询" and the log
      // recorded nothing, so a broken lookup looked like a slow one. Persist one line per
      // attempt so the next real match can be explained instead of guessed at.
      try{await writeFile(join(stateDir,'knowledge-status.json'),JSON.stringify({at:Date.now(),game:state.game,match:state.match,champion:state.me.champion,rows:(knowledge.rows??[]).length,errors,message:friendlyKnowledgeMessage(knowledge.message)??'',failed:!!knowledge.failed}));}catch{}
      updateAugmentRecommendations(state,knowledge.rows??[]);
      await flush();
      if(!stillCurrent()&&rosterChampions(state).length&&Date.now()-state.at<30000)void refresh(false).catch(()=>{});
    }
  }
  // The pixel watcher refuses when it cannot isolate one changed card, and saves the
  // before/after frames instead. A vision model gets one look at those two frames; a
  // parsed slot is a real observation, so it is injected through the same broadcast
  // path as any other derived fact. Anything less than a clean answer stays a
  // question for the player rather than a guess.
  const tiebreaks=new Set();
  // Rolls that already produced a pick: a late timeout for the same round must not ask
  // the vision model again and append a second, possibly different augment.
  const decidedRolls=new Set();
  async function runTiebreak(event){
   if(typeof agentImage!=='function'||closed)return;
   if(event.roll!=null&&decidedRolls.has(String(event.roll)))return;
   if(typeof event?.baselineImage!=='string'||typeof event?.lastImage!=='string')return;
   const key=[state.game,state.match,event.roll??'',event.baselineImage,event.lastImage].join('|');
   if(tiebreaks.has(key))return;
   tiebreaks.add(key);
   if(tiebreaks.size>32)tiebreaks.delete(tiebreaks.values().next().value);
   const options=Array.isArray(event.options)&&event.options.length?event.options:state.offers;
   try{
const answer=await agentImage({question:TIEBREAK_QUESTION,images:[
     {path:event.baselineImage,mediaType:'image/png'},
     {path:event.lastImage,mediaType:'image/png'},
    ]});
    if(closed)return;
const pick=tiebreakPick({answer,options,roll:event.roll});
    if(!pick)return;
    const applied={game:state.game,match:state.match,at:Date.now(),...pick};
    router.apply(applied,'coach_broadcasts.jsonl');
    await appendFile(join(logs,'coach_broadcasts.jsonl'),JSON.stringify(applied)+'\n',{mode:0o600});
    state=router.state();
    await flush();
   }catch{}
  }
  async function scan() {
    if (scanning || closed) return;
    scanning = true;
    // 空闲态（无对局/无英雄）也要取一次总榜：这是唯一在空闲时仍会执行的循环，只靠 performRefresh 内部的看门狗永远不会触发。
    // 空闲态直接取两份总榜（不经过 refresh：那条链路在无英雄时会被多处条件挡住，
    // 实测断点式排查代价太高）。取到后写回状态文件，两页即可显示总榜。
    // 完全空闲时 state.game 可能是空串（没有任何对局日志），所以不能用 ==='lol' 判断。
    // 用“日志是否还在增长”判断是否真的在对局中：对局结束后日志停止增长，
    // 但状态里的 phase 可能长期残留在 InProgress（重放旧日志也会不断刷新状态文件）。
    try{
     let total=0;
     for(const f of (await readdir(logs)).filter(x=>x.endsWith('.jsonl')&&!x.includes('overlay-chat'))){
      try{total+=(await stat(join(logs,f))).size;}catch{}
     }
     if(total!==logBytes){logBytes=total;logGrewAt=Date.now();}
     else if(Date.now()-logGrewAt>120000){staleForIdle=true;}
    }catch{}
    if (state.game !== 'wzry' && (idleNoMatch()||staleForIdle) && (!leaderboardData || Date.now()-(leaderboardData.at??0)>600000)
        && Date.now() - bootAt > 5000 && Date.now() - lastIdleLeaderboardAt > 60000) {
      lastIdleLeaderboardAt = Date.now();
      void (async () => {
        try {
          const [hexRes, heroRes] = await Promise.allSettled([
            search({game:'lol',query:'大乱斗',dataset:'leaderboard',board:'hextech',limit:10}),
            search({game:'lol',query:'大乱斗',dataset:'leaderboard',board:'heroes',limit:20}),
          ]);
          const pick = res => res.status === 'fulfilled' ? (res.value.results ?? []).map(item => item.data) : [];
          const hex = pick(hexRes), heroes = pick(heroRes);
        if(hex.length||heroes.length){leaderboardData={hextech:hex,heroes,at:Date.now()};flush();}
        try{await writeFile(join(stateDir,'leaderboard-status.json'),JSON.stringify({at:Date.now(),
         idle:idleNoMatch()||staleForIdle,phase:state.phase,ended:state.ended,champion:state.me.champion,
         hex:hex.length,heroes:heroes.length,
         hexErr:hexRes.status==='rejected'?String(hexRes.reason?.status??hexRes.reason?.message??'x').slice(0,80):'',
         heroErr:heroRes.status==='rejected'?String(heroRes.reason?.status??heroRes.reason?.message??'x').slice(0,80):''}));}catch{}
        } catch {}
      })();
    }
    try {
      const pending = [];
      for (const file of (await readdir(logs)).filter(f => f.endsWith('.jsonl') && !f.includes('overlay-chat'))) {
        const path = join(logs, file), info = await stat(path);
        let offset = offsets.get(file) ?? 0;
        const first = !offsets.has(file);
        // 旧对局日志不重放：只跟启动之后的写入。
        if (first && skipStaleHistory({ size: info.size, mtimeMs: info.mtimeMs })) offset = info.size;
        if (info.size < offset) offset = 0;
        if (info.size <= offset) continue;
        const f = await open(path, 'r');
        try {
          const data = Buffer.alloc(Math.min(info.size - offset, 1024 * 1024));
          const { bytesRead } = await f.read(data, 0, data.length, offset);
          const buffer = data.subarray(0, bytesRead), end = buffer.lastIndexOf(10);
          if (end < 0) continue;
          const lines = buffer.subarray(0, end).toString('utf8').split('\n');
          if (first && offset > 0) lines.shift();
          let position = offset;
          for (const line of lines) {
            position += Buffer.byteLength(line, 'utf8') + 1;
            try { pending.push({ event: JSON.parse(line), file, position: { key: file + ':' + info.birthtimeMs, offset: position } }); } catch {}
          }
          offsets.set(file, offset + end + 1);
        } finally { await f.close(); }
      }
      pending.sort((a, b) => eventTimestamp(a.event)-eventTimestamp(b.event));
      const observedStates = new Set();
      const ambiguous=[];
      for (const { event, file, position } of pending) {
        updateAugmentRecommendations(state,knowledge.rows??[]);
        const observed = router.apply(event,file);
        // 关键事件留一张画面（同一事件只截一次；上限与间隔由模块控制）。
        if (event?.kind === 'event' && shouldCapture(event, { side: highlightSide(state, event), alive: state?.me?.dead !== true })) {
          const shotKey = String(event.t ?? '') + ':' + String(event.name ?? event.EventName ?? '');
          if (!capturedHighlights.has(shotKey)) {
            capturedHighlights.add(shotKey);
            void highlights.maybeCapture({ event, game: state?.game, match: state?.match, gameSeconds: state?.gameSeconds, side: highlightSide(state, event), alive: state?.me?.dead !== true }).catch(() => {});
          }
        }
        if(event?.kind==='augment_picked'&&event.roll!=null)decidedRolls.add(String(event.roll));
        if(event?.kind==='augment_vision_ambiguous')ambiguous.push(event);
        if (observed) { await memory.record(observed,event,file,position); observedStates.add(observed); }
      }
      for (const observed of observedStates) await memory.snapshot(personalMemoryState(observed));
 // One opening line per match, one result per finished match.
 const startedEvent = pending.map(entry => entry.event).find(e => e?.kind === 'game_start' || e?.kind === 'match_start');
 const endedEvent = pending.map(entry => entry.event).find(e => e?.kind === 'event' && e.name === 'GameEnd');
 // 结束语必须在结算那一刻就发：实测四局都没有「结束语」，
 // 因为结束标记可能只是一个 phase 事件（PreEndOfGame/EndOfGame），
 // 或者下一局的 game_start 在同一个批次里就把 state 重置了。
 const phaseEndedEvent = pending.map(entry => entry.event).find(e => e?.kind === 'phase' && String(e.phase) === 'EndOfGame');
 if (state?.match && (endedEvent || phaseEndedEvent)) {
   try {
     settleHumanMoments(state, Date.now(), { role: await currentPraiseRole(), clock: state.gameSeconds, ended: true, win: state.matchWin ?? (endedEvent?.Result === 'Win' ? true : endedEvent?.Result === 'Lose' ? false : null) });
     // 把这一轮新产生的人味句/选择反馈写进本地记录，供对局详情页回放（只落盘，不参与实时渲染）。
     for (const entry of state.broadcasts ?? []) {
       if (!(entry?.humanMoment || entry?.choiceReaction)) continue;
       const id = String(entry.at) + '|' + String(entry.text ?? '');
       if (loggedMoments.has(id)) continue;
       loggedMoments.add(id);
       void appendFile(momentsFile, JSON.stringify({
         at: Number(entry.at) || Date.now(), game: state.game, match: state.match,
         kind: 'local-moment', key: entry.humanKind ?? entry.choiceKind ?? 'moment',
         broadcast: String(entry.text ?? ''), local: true,
       }) + String.fromCharCode(10), { mode: 0o600 }).catch(() => {});
     }
     await flush();
   } catch {}
 }
 if (state?.match && startedEvent) state.companionLine = companion.touch({ game: state.game, match: state.match }) ?? null;
 if (state?.match && endedEvent) {
   companion.recordResult({ win: endedEvent.Result === 'Win', match: state.match });
   // 连胜里程碑：3 连胜起提一句（companion 里持久化）。
   const run = Number(companion.state()?.winRun) || 0;
   if (run >= 3) state.pendingMoments = [...(state.pendingMoments ?? []), { kind: 'winStreak', key: 'win:' + state.match, facts: { n: run } }];
 }
      await memory.flush();
      state=router.state();
      for(const event of ambiguous)void runTiebreak(event);
      try{const progress=JSON.parse(await readFile(join(stateDir,'coach-status.json'),'utf8'));state.coachStatus=progress.game===state.game&&progress.match===state.match&&Date.now()-progress.at<120000?progress:null;}catch{state.coachStatus=null;}
      try{const progress=JSON.parse(await readFile(join(stateDir,'agent-status.json'),'utf8'));const same=progress.game===state.game&&progress.match===state.match,age=Date.now()-Number(progress.at??0);state.agentStatus=same&&age<30000?String(progress.label??''):'';/* A failed model/auth round is worth showing far longer than a transient progress label; a successful turn rewrites this file with phase=complete and clears it. */state.agentError=same&&progress.phase==='error'&&age<120000?String(progress.label??''):'';}catch{state.agentStatus='';state.agentError='';}
      // 登录状态由设置服务落盘（cloud-renew.json），这里只做投影：state=invalid 表示
      // 服务端已拒绝这个 token（不是“还没到期”），悬浮窗要一直提示重新登录。
      try{const renew=JSON.parse(await readFile(join(stateDir,'cloud-renew.json'),'utf8'));state.authRequired=renew?.state==='invalid';}catch{state.authRequired=false;}
      if(state.match&&restoredChat){
        if(restoredChat.game===state.game&&restoredChat.match===state.match&&restoredChat.matchStartedAt===state.matchStartedAt){
          state.chat=restoredChat.chat.slice(-50);restoredChat=null;
        }
      }
      try {
        const coach = JSON.parse(await readFile(join(stateDir, 'coach_live_state.json'), 'utf8'));
        if (coach.lastReply?.text&&coach.lastReply.match)router.apply({...coach.lastReply,broadcast:coach.lastReply.text},'coach');
      } catch {}
      // 空闲/选人/加载阶段预取整份十人胜率快照：之后对局中直接本地查表，不再按英雄检索。
      // 对局进行中不预取，避免和局内检索抢带宽与额度。
      if(preloadAram&&!aramPreloadTask&&!aramSnapshot.fresh()&&!closed&&Date.now()>=aramPreloadRetryAt){
        const inLiveGame=state.phase==='InProgress'&&!state.ended&&Date.now()-state.at<30000;
        if(!inLiveGame&&Date.now()-bootAt>5000){
          aramPreloadTask=runAramPreload({snapshot:aramSnapshot,search:snapshotSearch,champions:Object.keys(lolRoster)})
            // 没拉成完整快照就隔 5 分钟再试：服务故障/未登录时不能在每个 poll 里重打 170 条请求。
            .then(()=>{if(!aramSnapshot.fresh())aramPreloadRetryAt=Date.now()+5*60*1000;})
            .catch(()=>{aramPreloadRetryAt=Date.now()+5*60*1000;})
            .finally(()=>{aramPreloadTask=null;});
        }
      }
      const key = contextKey();
      if(key!==knowledgeKey){
        knowledgeKey=key;knowledge=cached.key===baseContextKey()?{rows:knowledge.rows??[]}:{};
        if(rosterChampions(state).length&&!state.ended&&Date.now()-state.at<30000)void refresh(false).catch(()=>{});
      }
      else if(!refreshTask&&Date.now()>=retryKnowledgeAt&&rosterChampions(state).length&&!state.ended&&Date.now()-state.at<30000&&(!cached.baseLoaded||rosterChampions(state).some(name=>!cached.heroes.has(name))||offerNames(state.offers).some(name=>!cached.candidates.has(name)))){
        retryKnowledgeAt=Date.now()+knowledgeRetryMs;void refresh(false).catch(()=>{});
      }
      // The page showed "正在查询…" forever because the refresh only ran when the context key
      // changed. If a champion is known and the lookup still has no rows, force one attempt
      // instead of waiting for a change that may never come.
      if(!closed&&!refreshTask&&!state.ended&&state.me.champion&&!(knowledge.rows??[]).length&&Date.now()-state.at<30000&&Date.now()>=lastForcedKnowledgeAt+30000){
 // 空闲态（没有当前英雄、没有备选席）也需要取一次总榜，否则两页永远是空文案：
 // 上面那条看门狗要求 state.me.champion，空闲时永远不会触发。
 if(!closed&&!refreshTask&&!state.ended&&state.game==='lol'&&!state.me.champion&&!rosterChampions(state).length
    &&!leaderboardData&&Date.now()-state.at<120000&&Date.now()>=lastForcedKnowledgeAt+30000){
  lastForcedKnowledgeAt=Date.now();void refresh(true).catch(()=>{});
 }
       lastForcedKnowledgeAt=Date.now();void refresh(true).catch(()=>{});
      }
      // 多杀点评优先交给云端生成一句话；这里先等 7 秒宽限（云端建单+轮询+出句
      // 实测 3~6 秒），超时没等到才用本地兜底，保证玩家听不到两句重复的播报。
      // 按当前英雄刷新玩家批注（内部节流 30 秒），供提示词即时吸收。
      try { state.userNotes = await loadUserNotes(state.me?.champion); } catch {}
      // 多杀诊断落盘：下一局结束后直接看 logs/multikill.jsonl 就知道为什么没夸。
      if (Array.isArray(state.killDiagnostics) && state.killDiagnostics.length) {
        const drained = state.killDiagnostics.splice(0);
        try {
          await mkdir(join(stateDir, 'logs'), { recursive: true });
          await appendFile(join(stateDir, 'logs', 'multikill.jsonl'), drained.map(row => JSON.stringify(row)).join('\n') + '\n', { mode: 0o600 });
        } catch {}
      }
      settlePraise(state, Date.now(), { role: await currentPraiseRole(), cloudGraceMs: praiseCloudGraceMs });
      // 买装备 / 选海克斯之后的即时反馈：同一个角色，同一套语音通道。
      settleChoiceReactions(state, Date.now(), { role: await currentPraiseRole() });
      // 开局问候 / 阵亡反应 / 结束语 / 长时间沉默兜底：每局固定几句人味。
      settleHumanMoments(state, Date.now(), { role: await currentPraiseRole(), clock: state.gameSeconds, ended: state.ended === true, win: state.matchWin ?? null });
      observeAllyActivity(state, Date.now());
      void checkFirstChampion(state, memory);
      settleExtraMoments(state, Date.now(), { role: await currentPraiseRole() });
      // 对局结束后异步归档（日志/抽样截图/回放数据）；延迟几秒等日志落盘，失败不影响游戏。
      try{
       if(state.ended&&state.match&&archivedSessionMatch!==state.match&&/^lol-live-.+\.jsonl#/.test(String(state.match))){
        const matchFile=String(state.match).split('#')[0];
        archivedSessionMatch=state.match;
        void (async()=>{
         await new Promise(resolve=>setTimeout(resolve,8000));
         if(closed)return;
         try{const {archiveSession}=await import('../shared/session-archive.mjs');await archiveSession({stateDir,matchFile});}catch{}
        })();
       }
      }catch{}
      // 三选一确认：界面弹卡片的同时补一条语音播报，避免“确认弹了我没看见/没听见”。
      try{
       if(state.game==='lol'&&state.match&&!state.ended){
        const prompt=augmentConfirmation(state,knowledge.rows??[],Date.now());
        if(prompt&&prompt.id!==lastConfirmedPromptId){
         lastConfirmedPromptId=prompt.id;
         router.apply({game:state.game,match:state.match,at:Date.now(),kind:'confirmation-prompt',broadcast:'刚才选了哪个海克斯？在悬浮窗里点一下确认，这一轮才不会漏记哦。',priority:2},'coach_broadcasts.jsonl');
        }
       }
      }catch{}
      await flush();
      if(!knowledge.loading)equipmentCoach.tick();
    } catch {} finally { scanning = false; }
  }
  await scan();
  const timer = setInterval(scan, pollMs); timer.unref();
  // 智能体动态快通道：整份 overlay-state 要等扫描周期，一行动态不该等。
  // 单独写一个约 1KB 的 overlay-activity.json，悬浮窗用 50ms 定时器只读它；
  // 整份状态文件仍是权威数据，快通道文件缺失/过期时悬浮窗自动回退。
  const activityFastFile = join(stateDir, 'overlay-activity.json');
  const activityDisplayLog = join(stateDir, 'logs', 'activity-display.jsonl');
  let activityFastRevision = null, activityFastWrites = Promise.resolve();
  const writeActivityFast = () => {
    if (closed || !activity || typeof activity.snapshot !== 'function') return;
    let snapshot;
    try { snapshot = activityView(); } catch { return; }
    if (!snapshot || snapshot.revision === activityFastRevision) return;
    activityFastRevision = snapshot.revision;
    const viewed = Array.isArray(snapshot.rows) ? snapshot.rows[0] : null;
    const displayLine = viewed ? JSON.stringify({schema:1,at:Date.now(),game:state.game??null,match:state.match??null,
      id:viewed.id??null,task:viewed.task??null,label:viewed.label??null,phase:viewed.phase??null,clock:viewed.clock??null,
      startedAt:Number.isFinite(viewed.at)?viewed.at:null})+'\n' : '';
    const payload = JSON.stringify({ ...snapshot, game: state.game ?? null, match: state.match ?? null, at: Date.now() });
    activityFastWrites = activityFastWrites.catch(() => {}).then(async () => {
      try {
        const temp = activityFastFile + '.' + process.pid + '.tmp';
        await writeFile(temp, payload, { mode: 0o600 });
        await rename(temp, activityFastFile);
      } catch {}
      // 复盘用：记录实际发布到悬浮窗的那一行（只有过程标签，不含正文），
      // 下次打局后可以直接统计“每行停了多久、每秒换几次”。
      if(displayLine){
        try{
          try{const info=await stat(activityDisplayLog);if(info.size>4*1024*1024)await rename(activityDisplayLog,activityDisplayLog+'.1');}catch{}
          await appendFile(activityDisplayLog, displayLine, { mode: 0o600 });
        }catch{}
      }
    });
  };
  const activityFastTimer = setInterval(writeActivityFast, 50); activityFastTimer.unref();
  async function applyConfirmation({id,name,dismiss=false,timeoutDefault=false,historical=false}={},team=false){
    const accepted=team&&historical&&!dismiss&&!timeoutDefault?acceptedTeamRound(state,id,name):null;
    if(accepted?.confirmed?.length&&accepted.confirmationSource!=='countdown-default-confirmed'&&!accepted.confirmed.includes(name))throw Object.assign(Error('本轮已有不同的真实选择'),{status:409});
    if(accepted?.confirmed?.includes(name)&&accepted.confirmationSource!=='countdown-default-confirmed')return {confirmed:true};
    const prompt=accepted?{id,round:accepted.id,options:accepted.options.map(name=>({name}))}:augmentConfirmation(state,knowledge.rows??[],Date.now(),{allowAssumed:team});
    if(!prompt||id!==prompt.id||(!dismiss&&!prompt.options.some(o=>o.name===name)))throw Object.assign(Error('确认已过期或选项已变化'),{status:409});
    if(timeoutDefault&&(team||dismiss||prompt.options[0]?.name!==name))throw Object.assign(Error('默认选项已变化'),{status:409});
    const round=state.augmentRounds.find(row=>row.id===prompt.round);
    const event={game:state.game,match:state.match,t:Date.now(),roll:prompt.round,confirmationId:prompt.id,...(dismiss?{kind:'augment_confirmation_dismissed'}:{kind:'augment_picked',who:'self',augment:name,
      source:team?'team-user-confirmed':timeoutDefault?'countdown-default-confirmed':'user-confirmed',confidence:'high',time:state.gameSeconds,
      ...(team&&round?.confirmationSource==='countdown-default-confirmed'?{replaces:[...round.confirmed]}:{})})};
    await appendFile(join(logs,'lol-user-confirmations.jsonl'),JSON.stringify(event)+'\n',{mode:0o600});
    router.apply(event,'lol-user-confirmations.jsonl');equipmentCoach.invalidate();await flush();equipmentCoach.tick();return {confirmed:!dismiss};
  }
  return {
    view, refresh,
    async getTeamFacts(){return state.game&&state.match?{...(await memory.currentFacts(state.game,state.match)).current,confirmation:augmentConfirmation(state,knowledge.rows??[],Date.now(),{allowAssumed:true})}:null;},
    confirm:input=>applyConfirmation(input),
    confirmTeamSelection:input=>applyConfirmation(input,true),
    async ask(question, topic, metadata = {}) {
      // 玩家提问优先级最高：新问题直接抢占上一轮（上一轮会被 runtime-router 中断）。
      if (typeof question !== 'string' || !question.trim() || question.length > 1000) throw Object.assign(Error('问题格式不正确'), { status: 400 });
      const generation = ++askGeneration;
      busy = true;
      const game=state.game||'lol',match = state.match, started = state.matchStartedAt;
      const stillCurrent = () => state.match === match && state.matchStartedAt === started;
      const q = { role: 'user', text: question.trim(), origin: metadata.origin === 'phone' ? 'phone' : 'desktop', at: Date.now() }; state.chat.push(q);
      state.chat = capOverlayChat(state.chat);
      try {
        await memory.record(state, { kind: 'chat', ...q, gameSeconds: state.gameSeconds }, 'overlay-chat');
        await flush();
        if(!stillCurrent())throw Object.assign(Error('对局已切换，请在当前对局重新提问'),{status:409});
        if (!agentChat) throw Object.assign(Error('DSH Agent 聊天接口尚未就绪，请重新打开金宝'), { status: 503 });
        // 玩家手动发的消息不该「发一次就失败」：上游超时/不可用时自动重试一次。
        const withChatRetry = async (run) => {
          try { return await run(); }
          catch (error) {
            const status = Number(error?.status);
            // A timed-out turn may already have run tools. Do not silently submit
            // it again, nor replay a task that the server explicitly marked failed.
            const transient = error?.retryable !== false && status !== 504 &&
              (status === 503 || status === 401 || status === 403 || /unavailable|upstream/i.test(String(error?.code ?? '')));
            if (!transient || !stillCurrent()) throw error;
            await new Promise(resolve => setTimeout(resolve, status === 401 || status === 403 ? 1600 : 800));
            return run();
          }
        };
        const answer = await withChatRetry(() => agentChat({ game, match: match || 'waiting', question: q.text, topic:topic??'chat',priority:'manual',timeCritical:true }));
        if(!stillCurrent())throw Object.assign(Error('对局已切换，请在当前对局重新提问'),{status:409});
        if(typeof answer!=='string'||!answer.trim())throw Object.assign(Error('Empty Agent answer'),{status:502});
        const reply=answer.trim();
        if(generation!==askGeneration)return {};
        state.chat.push({ role: 'assistant', text: reply, at: Date.now() });
        state.chat = capOverlayChat(state.chat);
        state.chatUnreadAt = Date.now();
        await memory.record(state, { kind: 'chat', role: 'assistant', text: reply, gameSeconds: state.gameSeconds }, 'overlay-chat');
        if(topic==='teamfight')state.teamfight=text(answer);
        if(topic==='equipment')state.equipment=text(answer);
        if(topic==='augments')state.augmentAdvice=text(answer);
        return { answer: reply };
      } catch (e) {
        if(generation===askGeneration&&stillCurrent())state.chat.push({ role: 'assistant', text: chatFailureMessage(e), failed:true, at: Date.now() });
        throw e;
      } finally { if(generation===askGeneration)busy = false; await flush(); }
    },
    async close() { closed = true; search.close(); snapshotSearch?.close(); equipmentCoach.close(); clearInterval(timer); clearInterval(activityFastTimer); await activityFastWrites.catch(() => {}); await equipmentLogWrites.catch(() => {}); await writes.catch(() => {}); await memory.flush(); },
  };
}
