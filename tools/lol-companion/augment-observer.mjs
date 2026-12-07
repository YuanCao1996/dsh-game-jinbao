import { readFile } from 'node:fs/promises';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
const exec = promisify(execFile);
// Punctuation is OCR noise, not part of the name: a real card read as "质变．棱彩阶" while
// the catalogue wrote "质变：棱彩阶", which silently dropped the card from the panel.
const normalize = value => String(value??'').replace(/[\s:：!！·•・．.。,，;；、—－-]/g,'').replaceAll('亻卜','仆');

export function createAugmentObserver(names, emit, {now=Date.now,maxFrameAgeMs=4000,maxBlindGapMs=15000}={}) {
  const catalog = new Map(names.map(name=>[normalize(name),name]));
  // OCR 偶尔把卡名读错一个字：只在编辑距离 1 且候选唯一时纠正，宁可不认也不猜错。
  const catalogEntries=[...catalog.entries()].filter(([norm])=>norm.length>=3);
  const oneEdit=(a,b)=>{
    if(a===b)return false;
    if(Math.abs(a.length-b.length)>1)return false;
    let i=0,j=0,edits=0;
    while(i<a.length&&j<b.length){
      if(a[i]===b[j]){i++;j++;continue;}
      if(++edits>1)return false;
      if(a.length>b.length){i++;}
      else if(a.length<b.length){j++;}
      else{i++;j++;}
    }
    if(i<a.length||j<b.length){if(++edits>1)return false;}
    return true;
  };
  const resolveName=(text)=>{
    const key=normalize(text);
    if(!key)return null;
    const exact=catalog.get(key);
    if(exact)return {name:exact,exact:true};
    if(key.length<3)return null;
    let hit=null;
    for(const [norm,name] of catalogEntries){
      if(!oneEdit(norm,key))continue;
      if(hit&&hit!==name)return null;
      hit=name;
    }
    return hit?{name:hit,exact:false}:null;
  };
  let cardCount=3;
  const blank=()=>Array.from({length:cardCount},()=>null);
  const blankSlots=()=>Array.from({length:cardCount},()=>[]);
  let current=blank(),history=[],round=0,misses=0,slots=blankSlots(),anchors=null;
  let pending=blank(),suspended=null;
  let zeroStreak=0;
  let firstPartialAt=null;
  let ignoreUntil=0;
  let postPick=false;
let prePickNames=[];
  let panelGap=false;
// Catalog gaps are reported once per match so the shipped list can be extended.
const unknownNames=new Set();
  let lastValidAt=null,lastCapturedAt=null;
  const clearPanel=()=>{current=blank();history=[];slots=blankSlots();anchors=null;pending=blank();misses=0;firstPartialAt=null;};
  const suspendPanel=at=>{suspended={current:[...current],history:[...history],round,slots:slots.map(s=>[...s]),anchors,at};clearPanel();};
  let diagnostic={recognized:0,method:'none'};
  return {
    status(){return {...diagnostic};},
    reset(){clearPanel();round=0;suspended=null;lastValidAt=null;lastCapturedAt=null;zeroStreak=0;unknownNames.clear();diagnostic={recognized:0,method:'none'};},
    // 选出强化后面板会关闭，但 HUD/提示里仍可能残留强化名；先静默 6 秒，
    // 否则残留文字会被当成同一轮的 reroll，污染排名与推荐。
    markPicked(){
      prePickNames=[...current].filter(Boolean);
      suspended=null;current=blank();history=[];slots=blankSlots();anchors=null;
      pending=blank();misses=0;firstPartialAt=null;ignoreUntil=now()+6000;
      postPick=true;panelGap=false;
    },
    observe(frame){
      if(!frame?.foreground || !frame.available || frame.panelOccluded===true){pending=blank();diagnostic={recognized:0,method:frame?.method??'none',...(frame?.panelOccluded?{reason:'scoreboard_visible'}:{})};return;}
      const frameSlots=[...new Set((frame.titleLines??[]).filter(line=>Number.isInteger(line.slot)&&line.slot>=0&&line.slot<=3).map(line=>line.slot))];
      const detectedCount=Number.isInteger(frame.cardCount)&&[3,4].includes(frame.cardCount)?frame.cardCount:(frameSlots.includes(3)?4:3);
      if(detectedCount!==cardCount&&!current.some(Boolean)){
        cardCount=detectedCount;current=blank();history=[];slots=blankSlots();pending=blank();anchors=null;misses=0;firstPartialAt=null;
      }
      const at=now();
      // 选完后必须看到面板真正消失（标题不足 2 行）才允许下一轮，否则同一面板
      // 会在 6 秒后又被当成新的一轮（实测连出两次“捐赠”）。
      if(postPick){
        // 选完强化后新面板可能 5 秒内就出现；旧逻辑会整轮漏掉。
        // 只要看清 3 张与刚选轮次不同的新卡，立即当作新一轮，不再等满 6 秒冷却。
        const early=[...(frame.titleLines??[])].map(line=>resolveName(line.text)).filter(Boolean);
        const earlyNames=[...new Set(early.map(hit=>hit.name))];
        const fresh=earlyNames.filter(name=>!prePickNames.includes(name));
        if(earlyNames.length>=3&&fresh.length>=2){postPick=false;panelGap=false;ignoreUntil=0;}
        else{
          if(((frame.titleLines??[]).length)<2)panelGap=true;
          if(!panelGap||at<ignoreUntil){pending=blank();diagnostic={recognized:0,method:frame?.method??'none',reason:'post_pick_cooldown'};return;}
          postPick=false;
        }
      }
      if(frame.capturedAt!==undefined){
        if(!Number.isFinite(frame.capturedAt)||at-frame.capturedAt>maxFrameAgeMs||frame.capturedAt>at+500){pending=blank();diagnostic={recognized:0,knownSlots:current.filter(Boolean).length,method:frame.method??'none',reason:'capture_stale'};return;}
        if(lastCapturedAt!==null&&frame.capturedAt<=lastCapturedAt){diagnostic={...diagnostic,reason:'duplicate_capture'};return;}
        lastCapturedAt=frame.capturedAt;
      }
      // Lost visibility is not a confirmed selection. Reacquire a fresh panel
      // without letting an old round's exhausted rerolls freeze every new slot.
      if(lastValidAt!==null&&at-lastValidAt>maxBlindGapMs&&current.some(Boolean))suspendPanel(at);
      lastValidAt=at;
      const lines=[...(frame.titleLines??[]).map(line=>({...line,source:'title'})),...(frame.lines??[]).map(line=>({...line,source:'full'}))];
      const found=lines.map(line=>{const hit=resolveName(line.text);return hit?{...line,name:hit.name,fuzzy:!hit.exact}:null;}).filter(Boolean);
      // Windows OCR can wrap a card title into two lines. Join only nearby
      // lines in the same card; never fuzzy-match an arbitrary description.
      for(const a of lines)for(const b of lines){
        if(a.source!==b.source||(a.source==='title'&&a.slot!==b.slot))continue;
        // OCR 可能把同一行标题拆成左右两段（例如「升级」+「风暴狂涌」），两段 y 完全相等；
        // 只要求横向顺序，不再要求 b.y 严格大于 a.y。
        if(b.x<=a.x||Math.abs(b.y-a.y)>frame.height*0.07)continue;
        const hit=resolveName(a.text+b.text);
        if(hit){for(let fi=found.length-1;fi>=0;fi--){const row=found[fi];if(row.source==='full'&&((Math.abs(row.x-a.x)<Math.max(2,frame.width*0.02)&&Math.abs(row.y-a.y)<frame.height*0.07)||(Math.abs(row.x-b.x)<Math.max(2,frame.width*0.02)&&Math.abs(row.y-b.y)<frame.height*0.07)))found.splice(fi,1);}}
        if(hit)found.push({...a,name:hit.name,fuzzy:!hit.exact});
      }
      // Full-frame OCR establishes geometry only from three aligned titles.
      // Once established, a missing neighbour cannot block a stable slot update.
      if(!anchors)for(const seed of found.filter(line=>line.source==='full')){
        const band=found.filter(line=>line.source==='full'&&Math.abs(line.y-seed.y)<frame.height*0.07).sort((a,b)=>a.x-b.x).filter((line,i,all)=>!all.slice(0,i).some(old=>old.name===line.name&&Math.abs(old.x-line.x)<frame.width*0.07));
        if(band.length===cardCount&&new Set(band.map(line=>line.name)).size===cardCount&&band.every((line,i)=>i===0||line.x-band[i-1].x>frame.width*0.12)){anchors=band.map(line=>({x:line.x/frame.width,y:line.y/frame.height}));break;}
      }
      // The catalog is hand-maintained, so an augment it has not learned yet used to vanish
      // from the panel: 屹立不倒 was on a real panel and missing from the list, which showed up
      // as "the left card was never read" and shifted the pick onto its neighbour. Keep title
      // text that looks like a card name as an unverified candidate and report the gap once.
      // Category labels sit under every card name and would otherwise pass as unverified names.
      const LABELS=new Set(['重型','力量','速度','功能','复原力','伤害','法术','生命','攻击','防御','综合','辅助','护盾','冷却','暴击','移动','韧性','鞭挞','护甲','魔抗','金币','治疗','减速','加速','持续','叠加',// 以下是被 OCR 从界面其他区域读到的通用词，曾把「装备」当成卡名塞进候选：
 '装备','物品','商店','属性','符文','天赋','技能','召唤师','回城','购买','出售','面板','详情','关闭','选择','强化','己方','敌方','我方','友方','己方伤害','任务']);
/** 名字能否被完整拆成两个以上已知标签（例如「伤害功能」= 伤害+功能，「速度复原力」= 速度+复原力）。
 *  这类字符串是卡面类别标签被 OCR 粘在一起，不是强化名。 */
/** 卡面标签被 OCR 截断/粘连（如「复原力伤」「己方伤害」）时不能再当卡名。
 *  只对未收录候选生效，已经命中的正式卡名不受影响。 */
function isLabelFragment(text){
 if(!text)return false;
 for(const label of LABELS){
  if(!text.startsWith(label))continue;
  const rest=text.slice(label.length);
  if(!rest)return true;
  if(rest.length<=2&&[...LABELS].some(other=>other.startsWith(rest[0])))return true;
 }
 for(const label of LABELS){
  if(!text.endsWith(label))continue;
  const before=text.slice(0,-label.length);
  if(!before||before.length<=2)return true;
 }
 return false;
}
function isLabelMerge(text){
 if(!text||text.length<4)return false;
 let reach=new Array(text.length+1).fill(0);reach[0]=1;
 for(let i=0;i<text.length;i+=1){
  if(!reach[i])continue;
  for(const label of LABELS){if(text.startsWith(label,i))reach[i+label.length]=Math.max(reach[i+label.length],reach[i]+1);}
 }
 return reach[text.length]>=3; // 2 个子串 => 计数 3（起始 1 + 两段）
}

      const unverified=[];
      for(const line of lines){
       if(line.source!=='title'||!Number.isInteger(line.slot)||line.slot<0||line.slot>2)continue;
       if(catalog.get(normalize(line.text)))continue;
       // 形近字已在 resolveName 里唯一纠正过的卡，不能再按原始 OCR 文本上报未收录：
       // 实测「可武器」被纠正成「可靠武器」后，词表缺口日志里仍记了一条「可武器」。
       if(resolveName(line.text))continue;
       // 两行标题被 OCR 拆开时（如「升级」+「风暴狂涌」= 升级：风暴狂涌），
       // 单行本身不在词表里，但已经作为拼接标题命中；不能再把两段当缺卡上报。
       if(found.some(hit=>hit.slot===line.slot&&normalize(hit.name)!==normalize(line.text)&&normalize(hit.name).includes(normalize(line.text))))continue;
       const text=normalize(line.text);
       // 实测候选里混进过玩家名（大乱斗李无敌、一一一恶犬许…）。未收录名字必须更短、
       // 且不含聊天/名号特征，否则宁可报缺卡。
       // 未收录的 2 字文本几乎都是界面标签/残字；正式 2 字强化名会走 catalog 精确命中。
       if(!/^[\u4e00-\u9fa5]{3,6}$/.test(text)||LABELS.has(text))continue;
       if(/大乱斗|无敌|恶犬|先生|小姐|哥哥|姐姐|爸爸|玩家|队友/.test(text))continue;
       if(isLabelMerge(text)||isLabelFragment(text))continue;
       if(!unverified.some(row=>row.slot===line.slot&&row.name===text))unverified.push({...line,name:text,unverified:true});
      }
      // 实测一局里冒出 85 个「未收录卡名」：面板带里还夹着界面文字，兜底太宽松会把它们
      // 当成卡名（「装备」就是这样混进三选一的）。只有在同帧至少已认出两张真卡的缺口上，
      // 才允许用未收录文字补那一个空槽。
      const verifiedCount=found.filter(line=>line.source==='title'&&Number.isInteger(line.slot)&&line.slot>=0&&line.slot<cardCount).length;
      const allowUnverified=verifiedCount>=2;
      const unverifiedAccepted=allowUnverified?unverified:[];
      for(const row of unverifiedAccepted){
       if(unknownNames.has(row.name))continue;
       unknownNames.add(row.name);
       emit({kind:'augment_name_unknown',t:at,name:row.name,slot:row.slot,method:frame.method??'full'});
      }
      const titles=[...found.filter(line=>line.source==='title'&&Number.isInteger(line.slot)&&line.slot>=0&&line.slot<cardCount),...unverifiedAccepted];
      const candidates=Array.from({length:cardCount},(_,slot)=>slot).map(slot=>{
        // A catalogue name always wins over an unverified guess: a merged label such as
        // "速度功能" used to sit next to the real name in the same slot, which made the slot
        // ambiguous and the whole panel unrecognisable. Unverified text only fills empty slots.
        const verified=[...new Set(titles.filter(line=>line.slot===slot&&!line.unverified).map(line=>line.name))];
        if(verified.length)return verified.length===1?verified[0]:null;
        const local=[...new Set(titles.filter(line=>line.slot===slot).map(line=>line.name))];
        if(local.length)return local.length===1?local[0]:null;
        if(!anchors)return null;
        const anchor=anchors[slot],names=[...new Set(found.filter(line=>line.source==='full'&&Math.abs(line.x/frame.width-anchor.x)<0.08&&Math.abs(line.y/frame.height-anchor.y)<0.07).map(line=>line.name))];
        return names.length===1?names[0]:null;
      });
      const recognized=candidates.filter(Boolean).length;
      // An animation/overlay may hide the same panel briefly. Recover its slot
      // history instead of inventing a new selection round and fresh rerolls.
      if(!current.some(Boolean)&&suspended&&at-suspended.at<90000&&candidates.filter((name,i)=>name&&name===suspended.current[i]).length>=2
          && candidates.every((name,i)=>!name||name===suspended.current[i]||suspended.slots[i].length<2)){
        ({current,history,round,slots,anchors}=suspended);suspended=null;misses=0;
        emit({kind:'augment_offer',roll:round,cardCount,reopened:true,options:current.map((name,slot)=>name?{name,slot,rerollsUsed:slots[slot].length-1}:null).filter(Boolean),seen:history});
      }
      diagnostic={recognized,method:frame.method??'full',knownSlots:current.filter(Boolean).length};
      // A panel that never resolves into cards is the one failure the status line cannot
      // explain: either the OCR saw nothing at all, or it read text outside the catalog.
      // Keep a small sample of what it did see so the next occurrence is diagnosable.
      if(recognized){zeroStreak=0;}else{zeroStreak+=1;}
      // Only a panel we were already tracking and then lost is a real blind spot. Eight
      // empty frames during normal play are expected and used to produce false alarms
      // (4 of them in one match, all while no panel was open).
      if(zeroStreak===8&&(current.some(Boolean)||(frame.titleLines??[]).length>0))emit({kind:'augment_capture_blind',t:at,method:frame.method??'full',
       size:[frame.width,frame.height],titleCount:(frame.titleLines??[]).length,
       // Only the panel band: chat lives at the bottom of the screen and its lines can carry
       // player names, which the diagnostics promise never to export.
       lines:lines.filter(line=>Number(line.y)<frame.height*0.7).slice(0,8)
        .map(line=>({text:String(line.text??'').slice(0,24),x:Math.round(Number(line.x)||0),y:Math.round(Number(line.y)||0),source:line.source}))});
      // A new, stable title in an exhausted slot cannot be another reroll of
      // that old round. Require a second observation before reacquiring it.
      const exhaustedChanges=candidates.map((name,i)=>name&&current[i]&&name!==current[i]&&slots[i].length>=2?i:null).filter(i=>i!==null);
      if(recognized===cardCount&&new Set(candidates).size===cardCount&&exhaustedChanges.length&&exhaustedChanges.every(i=>pending[i]?.name===candidates[i]&&pending[i].count>=1))suspendPanel(at);
      // A single tooltip elsewhere in the game can contain an augment name.
      // Establish a panel from at least two distinct card slots, then track
      // each slot independently while the other cards are obscured.
      const distinctCount=new Set(candidates.filter(Boolean)).size;
      if(!current.some(Boolean)&&distinctCount<2){pending=blank();return;}
      if(!recognized&&!titles.length){
        pending=blank();
        if(++misses>=5&&current.some(Boolean)){emit({kind:'augment_offer_closed',roll:round});suspendPanel(at);}
        return;
      }
      misses=0;
      const next=[...current],changed=[];
      const titleSlots=new Set((frame.titleLines??[]).filter(line=>Number.isInteger(line.slot)&&line.slot>=0&&line.slot<cardCount).map(line=>line.slot));
  // 精确命中（非形近字纠正）的标题槽位；卡条 OCR 的槽位归属可靠，可首帧直接认。
  const exactTitleSlots=new Set(found.filter(line=>line.source==='title'&&Number.isInteger(line.slot)&&line.slot>=0&&line.slot<cardCount&&!line.fuzzy).map(line=>line.slot));
  const strongFirstFrame=String(frame.method??'').includes('card-strip')&&exactTitleSlots.size>=2
   &&candidates.every((name,slot)=>!name||exactTitleSlots.has(slot));
  // 开局三选一常常只出现 1–2 帧就被点掉；2~3 张卡都精确命中时首帧直接发布。
  const stableFirstFrame=!current.some(Boolean)&&recognized>=2&&new Set(candidates.filter(Boolean)).size===recognized&&(frame.cardLayout==='stacked-title-regions'||strongFirstFrame);
      // A single-slot reroll can be accepted immediately when two independent
      // OCR passes (full frame and enlarged title crop) agree on its exact name,
      // and both unchanged neighbours are still visible. Otherwise require the
      // normal consecutive-frame confirmation.
      const changedSlots=candidates.map((name,slot)=>name&&current[slot]&&name!==current[slot]?slot:null).filter(slot=>slot!==null);
      const corroborated=frame.cardLayout==='stacked-title-regions'&&recognized===cardCount&&new Set(candidates).size===cardCount&&changedSlots.length===1&&current.every(Boolean)
        ? changedSlots.filter(slot=>titles.some(title=>title.slot===slot&&title.name===candidates[slot]&&found.some(full=>full.source==='full'&&full.name===title.name&&Math.abs(full.x-title.x)<frame.width*.07&&Math.abs(full.y-title.y)<frame.height*.05))) : [];
      candidates.forEach((name,slot)=>{
        if(!name||name===current[slot]){pending[slot]=null;return;}
        pending[slot]=pending[slot]?.name===name?{name,count:pending[slot].count+1}:{name,count:1};
        if(pending[slot].count>=(stableFirstFrame||corroborated.includes(slot)?1:2)&&slots[slot].length<2){next[slot]=name;changed.push(slot);}
      });
      // Ambiguous or duplicate titles must not consume a slot's only reroll.
      const accepted=changed.filter(slot=>next.filter(name=>name===next[slot]).length===1);
      if(!accepted.length)return;
      const reroll=accepted.some(slot=>!!current[slot]);
      if(!current.some(Boolean))round++;
      for(const slot of accepted){current[slot]=next[slot];slots[slot].push(next[slot]);pending[slot]=null;}
      history=[...new Set([...history,...current.filter(Boolean)])].slice(0,6);
      emit({kind:'augment_offer',roll:round,cardCount,reroll,options:current.map((name,slot)=>name?{name,slot,rerollsUsed:slots[slot].length-1}:null).filter(Boolean),seen:history,missingSlots:current.map((name,slot)=>name?null:slot).filter(slot=>slot!==null)});
    },
  };
}

export async function captureAugmentPanel(signal) {
  const ps=join(process.env.SystemRoot??'C:/Windows','System32/WindowsPowerShell/v1.0/powershell.exe');
  const script=fileURLToPath(new URL('./capture-augments.ps1',import.meta.url));
  const {stdout}=await exec(ps,['-NoProfile','-ExecutionPolicy','Bypass','-File',script],{windowsHide:true,timeout:10000,signal,maxBuffer:256*1024});
  return JSON.parse(stdout.replace(/^\uFEFF/,''));
}
export async function augmentNames(){return JSON.parse(await readFile(new URL('./augment-names.json',import.meta.url),'utf8'));}
