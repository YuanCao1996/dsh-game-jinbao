// 播报文案后置清洗：所有云端/装备播报在"发布 → 上屏 → TTS"之前统一过一遍。
//
// 真实事故（2026-12-05）：
//   「夜色终结者买不起，先出花晓之剑嘛」——夜色终结者在任何名录里都不存在（编造），
//   花晓之剑是海克斯强化却被当成可购买装备推荐；另有散件推荐、六件顺序行泄漏、
//   「下一件 成装」空词、「敌方海克斯未知…待确认」占位词、顿号拼接错位等。
//
// 原则：只删可疑句子，不改写、不补全；清洗后为空则由调用方丢弃这条播报。
import {readFileSync} from 'node:fs';

const readJson=(rel)=>{try{return JSON.parse(readFileSync(new URL(rel,import.meta.url),'utf8'))}catch{return[]}};
let catalogues=null;
function load(){
  if(catalogues)return catalogues;
  const flatten=(value)=>Array.isArray(value)?value.filter(x=>typeof x==='string'):(value&&typeof value==='object'?Object.values(value).filter(x=>typeof x==='string'):[]);
  const items=new Set(flatten(readJson('../lol-companion/item-names.json')).map(norm));
  const components=new Set(flatten(readJson('../lol-companion/item-components.json')).map(norm));
  const augments=new Set(flatten(readJson('../lol-companion/augment-names.json')).map(norm));
  catalogues={items,components,augments};
  return catalogues;
}
function norm(value){return String(value??'').replace(/\s+/g,'').replace(/[·・：:，,。.!！?？\-—]/g,'').trim()}
function hasSetWord(text,set){
  for(const word of set){if(word && word.length>=2 && text.includes(word))return true}
  return false;
}
const BUY_VERB=/(买|出|补|合成|合|做|攒|换|卖|购)/;
// 只看“买的那个东西”，不要把整句里顺带提到的海克斯当成购买对象（否则
// 「下次能买时补卢登，配超凡邪恶」这种正常联动会被误删）。
const PURCHASE_TARGET=/(?:先出|再出|直接出|买|出|补|合成|换成|换|做|购)(?:个|件|一把|把)?\s*([^，。；！？、\s]{2,12}?)(?=[吧呢嘛呀哦啊，。；！？、\s]|$)/g;
// 「夜色终结者买不起」这类“买不起/出不起”的主语，先抓出来核对名录。
const UNBUYABLE_SUBJECT=/([\u4e00-\u9fa5·]{2,10})(?:买不起|买得起|出不起|做不起)/g;
function purchaseTargets(text){
  const out=[];PURCHASE_TARGET.lastIndex=0;let m;
  while((m=PURCHASE_TARGET.exec(text))){const target=norm(m[1]);if(target)out.push(target)}
  UNBUYABLE_SUBJECT.lastIndex=0;
  while((m=UNBUYABLE_SUBJECT.exec(text))){const subject=norm(m[1]);if(subject)out.push(subject)}
  return out;
}
function looksGenericName(value){
  if(!value)return true;
  if(value.length<3)return true;
  if(ALLOW_GENERIC.test(value))return true;
  // 抓取到的“目标”常常是半句话（买时补卢登 / 补满节奏），不是名字。
  if(/^[不没未能想再买出补做合个件把时后前完好到了的够起满上下来去说叫让和与跟将被]/.test(value))return true;
  if(/[买出补做合时后前完好到了的够起满上下来去说叫让把被]/.test(value))return true;
  return false;
}
function isKnownName(value,cat){return cat.items.has(value)||cat.components.has(value)||cat.augments.has(value)}
// 「灭世者死帽」这类简称：按“字符顺序是否完整出现于某个正式名”判断，避免误杀简称。
function subsequenceOf(needle,haystack){
  let index=0;
  for(const char of haystack){if(char===needle[index])index++;if(index===needle.length)return true}
  return false;
}
function isAliasOfKnown(value,cat){
  if(value.length<3)return true;
  for(const set of [cat.items,cat.components,cat.augments]){
    for(const name of set){if(name.length>=value.length&&subsequenceOf(value,name))return true}
  }
  return false;
}
// 「补水银弯刀解控」这种粘连句：先在候选里找最长已知前缀，认出“水银弯刀”。
function resolveKnownPrefix(value,cat){
  let best=null;
  for(const set of [cat.items,cat.components,cat.augments]){
    for(const name of set){if(name.length>=2&&value.startsWith(name)&&(!best||name.length>best.length))best=name}
  }
  return best;
}
const COMPONENT_RECOMMEND_BEFORE=/(先|再|直接|准备|规划|留着|留|攒|补|买|出|做|合|合成|对应|换成|拿|选|第一件|第二件)/;
const COMPONENT_RECOMMEND_AFTER=/(搭配|合成|可合成|铺路|留着|对应|之后|再|最后|第一件|第二件|垫一下|过渡|凑)/;
// 散件只拦“推荐语境”。敌方装备里的散件（“布兰德带了幽魂面具”）是正常分析，不能删。
function recommendsComponent(text,cat){
  for(const component of cat.components){
    if(!component||component.length<2)continue;
    let index=text.indexOf(component);
    while(index>=0){
      const before=text.slice(Math.max(0,index-6),index);
      const after=text.slice(index+component.length,index+component.length+8);
      if(COMPONENT_RECOMMEND_BEFORE.test(before)||COMPONENT_RECOMMEND_AFTER.test(after))return true;
      index=text.indexOf(component,index+component.length);
    }
  }
  return false;
}
const PLACEHOLDER=/(待确认|待统计|未查到|待核实|待补充)/;
const ENEMY_UNKNOWN=/(敌方|对面).{0,10}(海克斯|强化).{0,10}(未知|未记录|没有记录|没记录)/;
const REDUNDANT=/(^|[。！？；\n])局势\s*我方(高于|低于)敌方[。！？]?$/;
const EMPTY_NEXT=/(^|[。！？；\n])下一件\s*(成装|装备)[呢吧呀哦嘛]*[。！？]?$/;
const PLAN_LINE=/(六件顺序|六件出装顺序)[：:]/;
const QUOTED=/[「“《]([^」”》]{2,12})[」”》]/g;
const ALLOW_GENERIC=/(装|成装|装备|散件|鞋|鞋类|法穿|魔抗|输出|保命|穿透|大件|小件|核心|防装|攻击|法术|推荐)/;

function dropSegment(segment){
  const text=segment.trim();
  if(!text)return false;
  if(PLAN_LINE.test(text))return true;
  if(PLACEHOLDER.test(text))return true;
  if(ENEMY_UNKNOWN.test(text))return true;
  if(REDUNDANT.test(text)||/^局势\s*我方(高于|低于)敌方[。！？]?$/.test(text))return true;
  if(EMPTY_NEXT.test(text)||/^下一件\s*(成装|装备)[呢吧呀哦嘛]*[。！？]?$/.test(text))return true;
  const cat=load();
  const normalized=norm(text);
  // 散件只拦推荐语境：先买无用大棒 / 考尔菲德的战锤可合成 / 锯齿短匕搭配…
  if(recommendsComponent(text,cat))return true;
  // 海克斯被当成可购买物 / 编造装备名：核对购买目标与“买不起”的主语。
  if(BUY_VERB.test(text)){
    for(const target of purchaseTargets(text)){
      const resolved=resolveKnownPrefix(target,cat);
      if(resolved){
        if(cat.augments.has(resolved))return true;
        if(cat.components.has(resolved))return true;
        continue;
      }
      if(looksGenericName(target))continue;
      if(isAliasOfKnown(target,cat))continue;
      return true;
    }
  }
  // 购买动词后带引号的名字必须能在名录里找到（编造名）。
  if(BUY_VERB.test(text)){
    let match;
    QUOTED.lastIndex=0;
    while((match=QUOTED.exec(text))){
      const quoted=norm(match[1]);
      if(!quoted||quoted.length<2||ALLOW_GENERIC.test(quoted))continue;
      if(cat.items.has(quoted)||cat.components.has(quoted)||cat.augments.has(quoted))continue;
      return true;
    }
  }
  return false;
}

function cleanupFiller(text){
  return String(text)
    // 「下一件 等窗口补破败」这类把等待词塞进“下一件”后面的句式，去掉多余前缀。
    .replace(/(^|[。！？；\n])\s*下一件\s*(?=等|先等|攒|留|看|补)/g,'$1')
    // 「出装 啊这、亡者板甲、振奋盔甲」：规整冒号并去掉无意义的“啊这、”。
    .replace(/(^|[。！？；\n])\s*出装\s+(?=[\u4e00-\u9fa5])/g,'$1出装：')
    .replace(/啊这、/g,'');
}

function normalizePunctuation(text){
  return cleanupFiller(String(text))
    .replace(/[ \t]+/g,' ')
    .replace(/\s+([，。；！？、：])/g,'$1')
    .replace(/([，。；！？])\s*[、，]\s*/g,'$1')
    .replace(/、{2,}/g,'、')
    .replace(/，{2,}/g,'，')
    .replace(/。{2,}/g,'。')
    .replace(/^[、，；：\s]+/,'')
    .replace(/\s*·\s*/g,' · ')
    .replace(/\n{3,}/g,'\n\n')
    .trim();
}

export function sanitizeBroadcast(text){
  const raw=String(text??'').trim();
  if(!raw)return '';
  const segments=raw.match(/[^。！？；\n]+[。！？；]?/g)||[];
  const kept=[];
  for(const segment of segments){
    if(dropSegment(segment))continue;
    kept.push(segment);
  }
  let output=kept.join('').replace(/\n{2,}/g,'\n').trim();
  output=normalizePunctuation(output);
  // 只剩标点/空壳就视为无效播报。
  if(!norm(output)&&!/[A-Za-z0-9]/.test(output))return '';
  return output;
}

export function inspectBroadcast(text){
  const original=String(text??'');
  const cleaned=sanitizeBroadcast(original);
  return {original,cleaned,changed:cleaned!==original,empty:!cleaned};
}
