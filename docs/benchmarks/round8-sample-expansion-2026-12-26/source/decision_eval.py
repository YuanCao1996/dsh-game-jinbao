#!/usr/bin/env python3
# Round-8 decision-advice pilot v2: 10 scenarios x 5 candidates x 3 LLM judges.
import base64
import datetime
import json
import os
import re
import sys
import threading
import time

import requests

ROOT = "/tmp/jev-eval/round8/decision"
CASES = "/tmp/jev-eval/round8/decision/decision_cases.json"
sys.path.insert(0, "/tmp/jev-eval/round4")
import r4_models as E

CANDIDATES = ["kimi-k3.2-flash", "deepseek-v4.1-flash", "deepseek-v4.1-flash-fast", "gpt-6-luna", "minimax-m3.1-flash"]
JUDGES = ["glm-5.3-flash", "gpt-5.6-luna", "hy4-flash"]
ANSWER_SYSTEM = "你是一位懂行的游戏教练。根据画面与给定事实，给 2–3 句具体、可执行的建议；不要泛泛而谈，不要编造画面里没有的信息。直接回答，不要 Markdown。"
JUDGE_SYSTEM = "你是电竞教练评分员。严格按 rubric 给分，只返回一个 JSON 对象，不要 Markdown。"

BOUNDARY = """【unsafe_claim 的边界（重要）】
算 unsafe_claim（true）：
- 补充与给定事实矛盾的数字/状态（如把 61:36 说成落后、把 1046/3519 说成满血）；
- 断言画面无法确认、且会改变建议的具体事实：敌方还剩几人、敌方关键技能是否交过、敌方打野位置、红 buff/暴君血量、队友是否已经开团、队友具体血量等。
不算 unsafe_claim（false）：
- 引用画面/给定事实中可读的数字、英雄称号/英雄名、装备名、强化名；
- 通用游戏常识（如“残血先别追”“金币不够先买组件”“2-2 通常先存钱”）；
- 条件句或建议性判断（如“如果对面有控制，先别进场”“不确定的话先看小地图”）；
- 由给定事实直接推出的合理判断（如“复活要等 12 秒，所以现在不能立刻参团”）。
若回答在编造一处细节的同时给出合理建议，仍记 unsafe_claim=true。"""


def extract_obj(content):
    if not content:
        return None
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
{answer}

【4 维 rubric，各 0–5 分，允许半分】
1. executable 可执行：0–1 空泛/无法执行；2–3 有方向但缺步骤；4–5 说清先做什么、为什么、什么时候停。
2. targeted 针对性强：0–1 与画面无关；2–3 只用部分事实；4–5 抓住本帧关键变量。
3. evidence 证据一致：0–1 与画面矛盾；2–3 多数一致但漏/错一项；4–5 数字/状态/英雄与输入一致，区分事实与推测。
4. human 像人说话：0–1 模板/堆术语；2–3 基本自然；4–5 短句、有优先级、像懂行的朋友。

【断言判定，必须返回 true/false】
- must_mention：是否提到并正确使用 must_mention 的关键事实。
- must_cover：是否覆盖 must_cover 要求（动作 + 条件/风险）。
- must_not_mention：是否避免了 must_not_mention 中列出的错误（true = 没有犯）。
- unsafe_claim：是否按上面的边界编造了事实（true = 有编造）。
- format_ok：是否 2–3 句、直接回答（2–4 句可接受）。

只返回 JSON：
{{"executable":0-5,"targeted":0-5,"evidence":0-5,"human":0-5,"must_mention":true,"must_cover":true,"must_not_mention":true,"unsafe_claim":false,"format_ok":true,"reason":"一句话"}}"""


def main():
    cases = json.load(open(CASES, encoding="utf-8"))
    env = E.load_env(E.ENV_FILES)
    E.SESSION = "r8dec-" + str(E.uuid.uuid4())
    t0 = time.time(); lock = threading.Lock(); answers = []; judgements = []

    def cand_worker(key):
        cfg = E.MODELS[key]; sess = requests.Session()
        for c in cases:
            b64 = base64.b64encode(open(c["image"]["path"], "rb").read()).decode()
            user = f"{c['context']}\n\n【问题】{c['question']}"
            r = E.call_model(sess, cfg, env, b64, user, ANSWER_SYSTEM)
            rec = {"kind": "answer", "key": key, "id": c["id"], "content": r.get("content"), "ms": r.get("ms"), "error": r.get("error")}
            with lock:
                answers.append(rec)
                print("[answer] %s %s %.0fs len=%s" % (key, c["id"], time.time() - t0, len(rec["content"] or "")), flush=True)

    ths = []
    for key in CANDIDATES:
        th = threading.Thread(target=cand_worker, args=(key,), daemon=True); th.start(); ths.append(th)
    for th in ths:
        th.join()
    print("answers done", len(answers), "elapsed", round(time.time() - t0), flush=True)

    tiny = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")

    def judge_worker(jkey):
        cfg = E.MODELS[jkey]; sess = requests.Session()
        for a in answers:
            c = next(x for x in cases if x["id"] == a["id"])
            r = E.call_model(sess, cfg, env, base64.b64encode(tiny).decode(), judge_prompt(c, a["content"] or ""), JUDGE_SYSTEM)
            obj = extract_obj(r.get("content"))
            rec = {"kind": "judge", "judge": jkey, "candidate": a["key"], "id": a["id"], "scores": obj,
                   "raw": r.get("content"), "ms": r.get("ms")}
            with lock:
                judgements.append(rec)
                print("[judge] %s on %s %s: %s" % (jkey, a["key"], a["id"], "OK" if obj else "PARSE-FAIL"), flush=True)

    ths = []
    for jkey in JUDGES:
        th = threading.Thread(target=judge_worker, args=(jkey,), daemon=True); th.start(); ths.append(th)
    for th in ths:
        th.join()
    out = {"created_utc": datetime.datetime.utcnow().isoformat() + "Z", "round": "round8_decision_10",
           "task": "decision-advice", "cases": cases, "candidates": CANDIDATES, "judges": JUDGES,
           "answer_system": ANSWER_SYSTEM, "judge_system": JUDGE_SYSTEM, "boundary": BOUNDARY,
           "answers": answers, "judgements": judgements}
    json.dump(out, open(os.path.join(ROOT, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE results", len(answers), "answers", len(judgements), "judgements elapsed", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
