// 播报开头去重：模型连续几条播报常以同一口头禅开头（别犹豫 / 先别急 / 先稳住…），
// 光靠提示词约束不稳定，这里再加一层本地纠偏。
const FILLERS=['别犹豫','先别急','先稳住','别慌','先撤','先补','稳住','记住','注意','别贪','先做'];
const stripLeadingFiller=(text)=>{
  for(const filler of FILLERS){
    if(!text.startsWith(filler))continue;
    const rest=text.slice(filler.length);
    if(/^[，,、\s]/.test(rest))return {text:rest.replace(/^[，,、\s]+/,'').trim(),filler};
  }
  return {text,filler:''};
};
const firstSentence=(text)=>String(text??'').split(/[。！？；\n]/)[0]??'';
const firstClause=(text)=>{
  const sentence=firstSentence(text);
  const match=sentence.match(/[^，,、]+[，,、]?/);
  return match?match[0]:sentence;
};
export function openingOf(text){
  return firstSentence(text).replace(/[，,、\s“”「」]/g,'').slice(0,8);
}

// recentTexts：最近几条已发布播报正文（旧→新，最多取 5 条）。
export function diversifyOpening(text,recentTexts=[]){
  let output=String(text??'').trim();
  if(!output)return '';
  const recent=recentTexts.map(openingOf).filter(Boolean);
  if(!recent.length)return output;
  const recentOpeningSet=new Set(recent);
  const recentText=recentTexts.slice(-5).join('\n');
  // 1) 口头禅在最近几句里出现过：本次直接去掉口头禅。
  const stripped=stripLeadingFiller(output);
  if(stripped.filler&&recentText.includes(stripped.filler)){output=stripped.text;}
  // 2) 开头 8 字仍与最近某条相同：删掉第一句（短句）或第一分句（长句），避免“像复读”。
  if(recentOpeningSet.has(openingOf(output))){
    const sentence=firstSentence(output);
    if(sentence.length<=12){
      const rest=output.slice(sentence.length).replace(/^[。！？；\n]+/,'').trim();
      if(rest)output=rest;
    }else{
      const clause=firstClause(output);
      const rest=output.slice(clause.length).replace(/^[，,、]+/,'').trim();
      if(rest&&rest.length>=8)output=rest;
    }
  }
  return output.trim();
}

// 给提示词用：告诉模型最近几条的开头分别是什么，要求换一种开头。
export function openingPromptHint(recentTexts=[]){
  const openings=[...new Set(recentTexts.map(openingOf).filter(Boolean))].slice(-4);
  if(openings.length<2)return '';
  return `\n最近几条播报的开头分别是：${openings.map(o=>'「'+o+'」').join('、')}；这次必须换一种开头，不要复用这些词，也不要再连着用“别犹豫/先别急/先稳住”。`;
}
