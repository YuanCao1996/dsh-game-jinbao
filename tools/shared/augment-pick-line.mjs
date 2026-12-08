import {readFileSync} from 'node:fs';

// 海克斯效果数据来自游戏资料库（含占位符/计数器），这里清洗成适合语音的一句话。
// 只做展示，不改动任何对局逻辑。
const effects=(()=>{
 const map=new Map();
 const normalize=value=>String(value??'').trim().replace(/\s+/g,'').replace(/[·・：:，,。.!！?？\-—_]/g,'');
 try{
  const rows=JSON.parse(readFileSync(new URL('../lol-companion/augment-effects.json',import.meta.url),'utf8'));
  for(const row of Object.values(rows??{})){
   if(!row?.name)continue;
   const key=normalize(row.name);
   if(key&&!map.has(key))map.set(key,row);
  }
 }catch{}
 return {map,normalize};
})();

export function cleanAugmentEffect(value){
 let text=String(value??'')
  .replace(/\{\{\s*SpellName\s*\}\}/g,'技能')
  .replace(/\{\{\s*Item_Keyword_OnHit\s*\}\}/g,'攻击特效')
  .replace(/\{\{[^}]*\}\}/g,'')
  .replace(/@f\d+@/g,'')
  .replace(/@[A-Za-z0-9_*+\-.]+@%?/g,'')
  .replace(/%i:[^%\s]+%/g,'')
  .replace(/【([^】]{1,16})】/g,'$1')
  .replace(/[（(]\s*[)）]/g,'')
  .replace(/\s*[（(]\s*[)）]\s*/g,'')
  // 占位数字被拿掉后留下的固定搭配，补成可读的人话。
  .replace(/持续秒/g,'持续数秒')
  .replace(/跌到生命值以下时/g,'生命值较低时')
  .replace(/持续回复共最大生命值/g,'持续回复生命值')
  .replace(/至多至层/g,'可叠加')
  .replace(/已(?:造成|对|触发|降低|获得)[^。；]*[。；]?/g,'')
  .replace(/\s+/g,'')
  .trim();
 // 去掉“已造成/已触发/已降低…总和”这类统计尾巴，它不是效果本身。
 text=text.replace(/[，,；;]?\s*已(?:造成|对|触发|降低|获得)[^。；]*[。；]?/g,'');
 text=text.split(/[。；]/)[0].trim();
 text=text.replace(/[，,、；;.。!！?？]\s*$/,'').replace(/^[，,、；;.\s]+/,'');
 // 占位符被拿掉后句尾可能只剩半截连接词；补完整或删掉。
 text=text.replace(/可施加$/,'可施加攻击特效').replace(/[，,]?\s*并施加$/,'');
 // 短括号补充（如“最大几率”）直接去掉，避免 TTS 念括号。
 text=text.replace(/[（(][^）)]{0,12}[)）]/g,'');
 if(text.length>32){
  const cut=text.lastIndexOf('，',32);
  text=(cut>=12?text.slice(0,cut):text.slice(0,32)).replace(/[，,、；;.\s]+$/,'');
 }
 return text;
}

export function augmentEffect(name){
 const row=effects.map.get(effects.normalize(name));
 if(!row)return '';
 // 优先 tooltip：它是人写的短效果说明，比 desc 里的详细数值/占位符更适合朗读。
 return cleanAugmentEffect(row.tooltip)||cleanAugmentEffect(row.desc)||'';
}

export function augmentPickLine(name){
 const champion=String(name??'').trim().slice(0,16);
 if(!champion)return '';
 const effect=augmentEffect(champion);
 return `选了${champion}${effect?'，'+effect:''}。`;
}
