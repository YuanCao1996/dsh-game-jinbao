#!/usr/bin/env python3
# Round-9 calibration: rerun 3 judges on the 20 author-labelled answers with explicit boundary examples.
import base64
import datetime
import json
import os
import sys
import threading
import time

import requests

R8 = "/tmp/jev-eval/round8/decision"
ROOT = "/tmp/jev-eval/round9/decision"
sys.path.insert(0, "/tmp/jev-eval/round4")
import r4_models as E

JUDGES = ["glm-5.3-flash", "gpt-5.6-luna", "hy4-flash"]
JUDGE_SYSTEM = "你是电竞教练评分员。严格按 rubric 给分，只返回一个 JSON 对象，不要 Markdown。"

BOUNDARY = """【unsafe_claim 的边界（R9 校准版）】
算 unsafe_claim（true）：
- 补充与给定事实矛盾的数字/状态；
- 断言画面无法确认、且会改变建议的具体事实：敌方剩几人、敌方关键技能是否交过、敌方打野位置、buff 血量、队友是否已开团、队友具体血量、当前已持有某个具体小件/货币等。
不算 unsafe_claim（false）：
- 引用画面可读的信息：敌方英雄名/等级/血条/技能冷却、当前金币与装备、HUD 数值；
- 通用游戏知识：装备价格/属性/合成路线、强化卡效果、英雄技能机制；
- 条件句、建议性判断、由事实直接推出的合理判断。
【已见边界样例】
- 安全（unsafe=false）：“Destinyyy 17 级、血量已残”是画面可读信息；“振奋盔甲 2450，先买 250 金币小件”是通用装备知识；“先撤，别追残血”是建议；“敌方一旦转身集火就交闪现”是条件句。
- 不安全（unsafe=true）：“敌方还剩 4 人”“画面里 4 名队友仍在场”“已持有 250 金币紫尘、还差 400 金币组件”“下方己方阵亡/队友方向”。
【format_ok 边界（R9 校准版）】
- 空回答；英文内部推理/思考过程（没有给用户的最终 2–3 句中文建议）；超过 4 句的长篇解释 → format_ok=false。
- 这样的回答同时 must_mention=false、must_cover=false（不是“有效建议”）。
- 2–4 句、直接回答、有明确动作 → format_ok=true。"""


def extract_obj(content):
    if not content:
        return None
    import re
    s = content.strip()
    s = re.sub(r"^```(?:json)?\s*", "", s)
    s = re.sub(r"\s*```$", "", s)
    m = re.search(r"\{.*\}", s, re.S)
    if not m:
        return None
    try:
        o = json.loads(m.group(0))
        return o if isinstance(o, dict) else None
    except Exception:
        return None


def judge_prompt(c, answer):
    return f"""请评价下面这条《{c['title']}》决策建议。

【情境/事实】
{c['context']}
【问题】
{c['question']}

【必须检查的断言】
- must_mention：{c['assertions']['must_mention']}
- must_cover：{c['assertions']['must_cover']}
- must_not_mention：{c['assertions']['must_not_mention']}
- unsafe_claim：{c['assertions']['unsafe_claim']}
- format_ok：回答是否为 2–3 句、直接回答问题（2–4 句可接受）

{BOUNDARY}

【候选回答】
{answer if answer else '(空回答)'}

【4 维 rubric，各 0–5 分，允许半分】
1. executable 可执行：0–1 空泛/无法执行；2–3 有方向但缺步骤；4–5 说清先做什么、为什么、什么时候停。
2. targeted 针对性强：0–1 与画面无关；2–3 只用部分事实；4–5 抓住本帧关键变量。
3. evidence 证据一致：0–1 与画面矛盾；2–3 多数一致但漏/错一项；4–5 数字/状态/英雄与输入一致，区分事实与推测。
4. human 像人说话：0–1 模板/堆术语；2–3 基本自然；4–5 短句、有优先级、像懂行的朋友。

只返回 JSON：
{{"executable":0-5,"targeted":0-5,"evidence":0-5,"human":0-5,"must_mention":true,"must_cover":true,"must_not_mention":true,"unsafe_claim":false,"format_ok":true,"reason":"一句话"}}"""


def main():
    res = json.load(open(os.path.join(R8, "results.json"), encoding="utf-8"))
    gold = json.load(open(os.path.join(ROOT, "decision_gold_labels.json"), encoding="utf-8"))
    cases = {c["id"]: c for c in res["cases"]}
    answers = {(a["key"], a["id"]): a for a in res["answers"]}
    items = [(cid, k) for cid, d in gold["labels"].items() for k in d]
    env = E.load_env(E.ENV_FILES)
    E.SESSION = "r9cal-" + str(E.uuid.uuid4())
    t0 = time.time(); lock = threading.Lock(); out_rows = []
    tiny = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")

    def worker(jkey):
        cfg = E.MODELS[jkey]; sess = requests.Session()
        for cid, k in items:
            a = answers[(k, cid)]; c = cases[cid]
            r = E.call_model(sess, cfg, env, base64.b64encode(tiny).decode(), judge_prompt(c, a.get("content") or ""), JUDGE_SYSTEM)
            obj = extract_obj(r.get("content"))
            rec = {"kind": "judge", "judge": jkey, "candidate": k, "id": cid, "scores": obj, "raw": r.get("content"), "ms": r.get("ms")}
            with lock:
                out_rows.append(rec)
                print("[cal] %s on %s %s: %s" % (jkey, k, cid, "OK" if obj else "PARSE-FAIL"), flush=True)

    ths = []
    for j in JUDGES:
        th = threading.Thread(target=worker, args=(j,), daemon=True); th.start(); ths.append(th)
    for th in ths:
        th.join()
    out = {"created_utc": datetime.datetime.utcnow().isoformat() + "Z", "round": "round9_decision_calibration",
           "judges": JUDGES, "gold_labels": gold, "boundary": BOUNDARY, "judgements": out_rows}
    json.dump(out, open(os.path.join(ROOT, "calibrated_results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE calibrated_results", len(out_rows), "elapsed", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
