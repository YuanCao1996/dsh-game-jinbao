// 玩家做选择后的即时反馈：买了什么、选了哪个海克斯，跟刚才推荐的比一比，
// 然后按当前导师的人设回一句 —— 及时、有人味，不额外调模型。
//
// 为什么本地生成：模型往返通常 3–6 秒，而"你刚按下购买"的反馈窗口只有一两秒；
// 多杀点评已经有"云端优先、等不到就本地兜底"的先例，这里直接走本地。
//
// 文案原则：
//  - 一句，不超过 30 字，能直接进语音（60 字上限内）
//  - 听话 → 肯定；不听话 → 调侃，但不人身攻击
//  - 同一个人设、同一种结果，用 pick 轮换，避免每次都同一句
//  - 连续两次以上"不听话"时，调侃升级一档（犟种 → 你今天是铁了心）

const VOICES = {
  jinbao: {
    agree: {
      item: ['买对了，这件正是我刚才说的。', '照这个出就对了，继续。', '听我的准没错，就是它。', '这件出得聪明，节奏接上了。', '对，就是这个思路，稳住。', '好选择，正好补上短板。', '跟我想的一样，继续压。', '这件一买伤害就到位了。', '不错，按这个顺序往下走。', '默契，这件你出对了。'],
      augment: ['这个强化选得明智。', '正是我推荐的那张，稳。', '选它没错，接下来围绕它打。', '这张配你的打法正合适。', '好眼光，围绕它做文章。', '选得好，这波节奏要起飞。', '对路，这张就是你要的。', '听劝，这张收益最大。'],
    },
    disagree: {
      item: ['行吧，随你。', '你还真是个犟种。', '好，我记下了，看你怎么赢。', '行，你开心就好。', '这手我有别的想法，先看效果。', '嗯，赌一把也行，别后悔。', '随你，反正你上场打。', '行，后果自己扛着点。', '好家伙，又换思路了。'],
      augment: ['行，你有你的想法。', '哼，不听我的？', '好，我倒要看看这张怎么玩。', '这张不是我首选，但看你的。', '行吧，你说了算。', '哟，赌这张？有点意思。', '你选我就配合，别翻车。', '嗯，我保留意见。'],
    },
    escalate: {
      item: ['第几次了，你今天铁了心。', '行，你是老板，我只是个跟班。', '又换？行，我摊手了。', '你这是跟我杠上了。', '行吧，我记小本本上了。', '再这么出，我可要念叨了。'],
      augment: ['又是你自己挑的，我不说了。', '你这脾气，我算是记住了。', '行，你专挑我不推荐的选。', '好，我开始怀疑自己的眼光了。', '行吧，你继续，我看结果。'],
    },
  },
  liurufeng: {
    agree: {
      item: ['很好，按计划执行。', '这件装备选得干净。', '顺着这条路走，别偏。', '正确，继续按顺序出。', '这一步没浪费，挺好。', '思路清楚，保持。', '对，装备和时间都踩准了。'],
      augment: ['判断正确。', '这张与你的路线一致。', '选它，收益最大。', '选择合理，围绕它展开。', '思路没错，继续。', '这张能补上你的短板。'],
    },
    disagree: {
      item: ['你的选择，我尊重，但我会记录下来。', '不按推荐走，风险你自己扛。', '可以，但代价会在后面。', '我有不同判断，先记下。', '这一步偏离计划了。', '你确定？回头复盘看。', '行，你有你的打法。'],
      augment: ['我持保留意见。', '你有自己的理由，说来听听。', '这一手我不认同，但随你。', '和推荐不一致，先观察。', '选择不同，后续再判断。', '行，按你的来。'],
    },
    escalate: {
      item: ['连续偏离计划，这种打法很吃操作。', '你在走一条更窄的路。', '继续保持这个选择，风险会累积。', '已经第二次不同判断了。', '我会按你的路线重新评估。'],
      augment: ['又一次不同判断，我会按你的路线重算。', '你的选择我记下了，后面别怪没人提醒。', '连续偏离，我会调整模型。', '行，我按你的思路来。'],
    },
  },
  wangbatian: {
    agree: {
      item: ['这就对了，跟我走不会错！', '痛快，就该这么出！', '听我的，压上去！', '好！这件出得有气势。', '对，就这么打！', '爽快，按这个节奏推！', '够果断，我喜欢！'],
      augment: ['好眼力！这张就是最好的。', '选它，见谁打谁！', '够果断，我喜欢！', '漂亮，这张够劲！', '就选它，气势拉满！', '好，这张配你，冲！'],
    },
    disagree: {
      item: ['你非要这么出？行啊。', '犟！我服了。', '不听是吧，那你可别输。', '行，胆子够大。', '我不同意，但我看你打。', '有想法，别翻车就行。', '行，出了就别后悔。'],
      augment: ['你选这个？我不同意，但随你。', '哼，看你怎么打。', '好，有种，输了别哭。', '行，我等着看效果。', '你就是要跟推荐反着来？', '够倔，我喜欢一半。'],
    },
    escalate: {
      item: ['你这是跟推荐杠上了！', '第几次了？我记住你了。', '再这么选，我可要发火了。', '行，你比我还犟！', '我不管了，你开心就好。'],
      augment: ['又跟我对着干，真行。', '你这是要把我气死啊。', '行，你专挑我不推荐的，够胆。', '好，我服你的倔。'],
    },
  },
  tiezhi: {
    agree: {
      item: ['行啊，这件出得对。', '听劝，挺难得。', '这个选择挺聪明。', '可以，这件没毛病。', '对，这样出顺。', '不错，脑子在线。', '行，照这个来。'],
      augment: ['选得不错，这张挺顺手。', '有眼光，就要这张。', '听我的，准没错。', '行，这张配你。', '可以，围它打。', '这回听劝了，挺好。'],
    },
    disagree: {
      item: ['随你吧，反正你上场。', '你还真是个犟种。', '行，等着看效果。', '行吧，你开心就好。', '我保留意见，别翻车。', '这手有点冒险，随你。', '行，你说了算。'],
      augment: ['行吧，你开心就好。', '这张？我持保留意见。', '不听劝，我又能怎么办呢。', '行，我看看你能玩成啥样。', '有点想法，先看吧。'],
    },
    escalate: {
      item: ['第三次了，你是真不听。', '行，我摊手了。', '你这脾气，我服。', '行，别怪我没提醒。', '我记本子上了。'],
      augment: ['你这是专挑我不推荐的选啊。', '算了，你继续。', '行，我闭嘴看你打。', '这几次都这样，我适应了。'],
    },
  },
};

export const CHOICE_ROLES = Object.freeze(Object.keys(VOICES));
const RECOMMEND_HINT = /出装|成装|下一件|先买|优先做|合成|推荐选|首选|核心装/;

const pickOf = (list, pick) => {
  const index = Number.isInteger(pick) ? ((pick % list.length) + list.length) % list.length : 0;
  return list[index] ?? '';
};
// 每次反馈用不同种子取词：同一个人设/结果也不再按固定顺序轮，避免"隔几次必重复"。
const hashPick = value => {
  let hash = 2166136261;
  for (const char of String(value ?? '')) {
    hash ^= char.charCodeAt(0);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
};

export function choiceReaction({ role = 'jinbao', kind = 'item', agreed = false, repeat = 0, pick = 0, name = '' } = {}) {
  const voice = VOICES[role] ?? VOICES.jinbao;
  const table = agreed ? voice.agree : (repeat >= 2 ? voice.escalate : voice.disagree);
  const list = table?.[kind === 'augment' ? 'augment' : 'item'];
  if (!list?.length) return '';
  const text = pickOf(list, pick);
  // 不听话时先点名选了什么，避免玩家误以为在评价别的选择。
  return !agreed && name ? `选了${name}，${text}` : text;
}

// 他到底听没听：从最近一条建议里解析出「明确推荐的装备/海克斯」，再和实际选择比。
// 关键区别：以前只要建议里没出现买的东西就算「不听」，导致每次选海克斯都喷一句
// 「哼，不听我的？」。没有明确推荐时应当保持安静。
function recommendedName(broadcasts, kind) {
  const recent = (Array.isArray(broadcasts) ? broadcasts : [])
    .filter(b => b && !b.revoked && Number.isFinite(Number(b.at)))
    .sort((a, b) => Number(b.at) - Number(a.at))
    .slice(0, 5);
  for (const b of recent) {
    // 教练播报落库用的是 broadcast 字段（state.broadcasts），只看 text 会永远取不到推荐。
    const text = String(b.text ?? b.broadcast ?? '');
    if (kind === 'augment') {
      const named = /推荐选\s*([^\s，。；、（）()]{2,12})/.exec(text)
        ?? /(?:首选|优先选|建议选)\s*([^\s，。；、（）()]{2,12})/.exec(text);
      if (named) return named[1];
      continue;
    }
    // 「补」是模型最常用的说法（"先补十字镐合暴风之剑"、"下次能买时直接补狂热"）。
    // 只认「下一件/先买」会漏掉绝大多数建议，选择反馈因此从来不触发（2026-11-19 实测 0 条）。
    const next = /(?:下一件|下件目标|优先做|优先买|先买|先做|合成|(?:下次|回城|复活后)?(?:能买时|可购买时)?(?:直接|先)?补(?:一件|个|把)?)\s*[：:]?\s*([^\s，。；、（）()]{2,12})/.exec(text);
    if (next) return next[1];
    const order = /^[^→]{0,12}?([^\s，。；、→]{2,12})\s*→/.exec(text);
    if (order) return order[1];
  }
  return '';
}

// 名字可能一个说成装、一个说部件（反曲之弓 vs 破败王者之刃），用包含关系放宽。
function sameChoice(a, b) {
  const left = String(a ?? '').trim();
  const right = String(b ?? '').trim();
  if (!left || !right) return false;
  return left === right || left.includes(right) || right.includes(left);
}

export function recordChoice(state, { kind, name, at = Date.now() }) {
  if (!state || !name) return;
  const key = `${kind}:${name}`;
  const pending = state.pendingChoices ?? (state.pendingChoices = []);
  if (pending.some(item => item.key === key && Math.abs(at - item.at) < 20_000)) return;  // 重复读同一件事
  pending.push({ key, kind, name, at });
  if (pending.length > 4) pending.splice(0, pending.length - 4);
}

export function settleChoiceReactions(state, now = Date.now(), { role = 'jinbao', maxAgeMs = 8_000 } = {}) {
  const pending = state?.pendingChoices;
  if (!Array.isArray(pending) || !pending.length) return false;
  let emitted = false;
  const spread = state.choiceStreak ?? (state.choiceStreak = { agree: 0, disagree: 0 });
  for (const item of pending.splice(0)) {
    if (!item || now - Number(item.at) > maxAgeMs) continue;      // 过期的不再补话，避免马后炮

    const target = recommendedName(state.broadcasts, item.kind);
    if (!target) continue;                                          // 没有明确推荐 → 不评价
    const agreed = sameChoice(item.name, target);
    if (agreed) { spread.agree += 1; spread.disagree = 0; }
    else { spread.disagree += 1; spread.agree = 0; }
    // 随机取词 + 防重复：用事件键和递增序号做种子，连续两次反馈尽量不说同一句。
    state.choiceVariantSeq = (Number(state.choiceVariantSeq) || 0) + 1;
    const basePick = hashPick(`${item.key}|${role}|${item.at}|${state.choiceVariantSeq}`);
    let text = '';
    for (let attempt = 0; attempt < 6; attempt += 1) {
      const candidate = choiceReaction({
        role, kind: item.kind, agreed, repeat: Math.max(0, spread.disagree - 1),
        pick: basePick + attempt * 7, name: item.name,
      });
      if (candidate && candidate !== state.choiceLastText) { text = candidate; break; }
    }
    if (!text) continue;
    state.choiceLastText = text;
    state.broadcasts = (state.broadcasts ?? []).filter(b => b.choiceKey !== item.key);
    state.broadcasts.push({
      at: item.at, text, priority: 2, praise: true, choiceReaction: true, choiceKey: item.key,
      choiceKind: item.kind, agreed, expiresAt: now + 12_000,
    });
    state.broadcasts = state.broadcasts.slice(-12);
    emitted = true;
  }
  return emitted;
}

export function resetChoiceReactions(state) {
  if (!state) return;
  state.pendingChoices = [];
  state.choiceStreak = { agree: 0, disagree: 0 };
  state.choiceVariantSeq = 0;
  state.choiceLastText = '';
}
