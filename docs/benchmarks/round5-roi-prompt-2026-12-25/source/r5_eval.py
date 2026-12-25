#!/usr/bin/env python3
# Round-5 focused A/B: prompt checklist on full frames, then ROI crop + checklist.
import argparse
import base64
import datetime
import json
import os
import random
import sys
import threading
import time

import requests

ROOT = "/tmp/jev-eval/round5"
sys.path.insert(0, "/tmp/jev-eval")
sys.path.insert(0, "/tmp/jev-eval/round4")
import round3_eval as R3
import r4_models as E

DEFAULT_KEYS = ["kimi-k3.2-flash", "qwen3.8-flash", "glm-5.3-flash", "mimo-v2.6-flash", "gpt-6-luna"]

MOBA_CHECK = """

【判定清单 · 请先逐项核对，再给结论】
- dead：先找画面中央偏下/底部的“返回于 N 秒”、复活倒计时、灰屏、死亡回放或“查看死亡回放”按钮。即使同时出现击杀/团灭/二连击破横幅、存活队友或计分板，只要确认自己阵亡，选 dead；但若同时打开了装备商店，仍按原优先级选 shop。
- loading：暗色/蓝色原画、无完整 HUD、无英雄卡/强化/商店/复活倒计时 = loading；不要选 champ_select / unknown。
- champ_select：英雄卡、候选栏、禁用栏、选人倒计时 = champ_select；ARAM 选人舞台要看候选英雄卡与选人 UI，不是 loading / lobby / ready。
- 其余状态仍按原定义。若整体氛围与明确 UI 线索冲突，以明确 UI 线索为准。
"""

JCC_CHECK = """

【判定清单 · 请先逐项核对，再给结论】
- carousel：共享选秀：圆形选秀台/轮盘、玩家化身围绕选秀圈、英雄或装备环形排列、可出现“轮到你了”；不是自动战斗。
- preparation：备战/布阵：棋盘可操作、商店/购买经验/刷新按钮可见、没有大规模自动交战/密集伤害数字；与 combat 互斥。
- combat：多枚棋子正在自动交战、技能/伤害数字密集；若只是棋子站在棋盘上且商店/购买按钮可见，选 preparation。
- 其余状态仍按原定义。若整体氛围与明确 UI 线索冲突，以明确 UI 线索为准。
"""

JCCA_CHECK = JCC_CHECK.replace("- 其余状态仍按原定义。", "- loading：插画/提示文案/进度条、尚无完整棋盘 HUD；不要选 champ_select / unknown。\n- 其余状态仍按原定义。")

ROI_PREFIX = "注意：这是一张按目标状态区域裁剪并放大的局部截图，可能看不到完整 HUD 或边缘；请按可见 UI 结构判断，不要仅因缺少完整 HUD 选 unknown；若局部线索不足以区分，选最可能的状态。\n\n"


def checklist_for(game):
    if game == "jcc":
        return JCC_CHECK
    if game == "jcca":
        return JCCA_CHECK
    return MOBA_CHECK


def prompt_for(item, condition):
    base = R3.prompt_for(item)
    text = base + checklist_for(item["game"])
    if condition == "roi_checklist":
        text = ROI_PREFIX + text
    return text


def call_with_retry(sess, cfg, env, b64, user_text, attempts=3):
    last = None
    n = 0
    for k in range(attempts):
        n += 1
        r = E.call_model(sess, cfg, env, b64, user_text, R3.E.SYSTEM)
        last = r
        pred, conf, obj = E.parse_prediction(r.get("content"))
        if r.get("error") is None and r.get("http_status") == 200 and obj is not None:
            r["attempts"] = n
            return r
        if r.get("http_status") in (400, 401, 403, 404):
            break
        if k + 1 < attempts:
            time.sleep(1.5 * (k + 1))
    if last is not None:
        last["attempts"] = n
    return last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", choices=["full_checklist", "roi_checklist"], required=True)
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--threads", type=int, default=5)
    ap.add_argument("--keys", default=",".join(DEFAULT_KEYS))
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    if not args.out:
        args.out = os.path.join(ROOT, "results_" + args.condition + ".json")
    is_roi = args.condition == "roi_checklist"
    manifest = json.load(open(os.path.join(ROOT, "roi_manifest.json" if is_roi else "manifest.json"), encoding="utf-8"))
    keys = args.keys.split(",")
    env = E.load_env(E.ENV_FILES)
    E.SESSION = "r5-" + str(E.uuid.uuid4())
    lock = threading.Lock()
    records = []
    t0 = time.time()

    def worker(key):
        cfg = E.MODELS[key]
        sess = requests.Session()
        warm_item = manifest[0]
        warm_name = (warm_item["id"] + ".jpg") if is_roi else ("r3_" + warm_item["id"] + ".jpg")
        warm_path = os.path.join(ROOT, "images_crop" if is_roi else "images", warm_name)
        b64 = base64.b64encode(open(warm_path, "rb").read()).decode()
        w = call_with_retry(sess, cfg, env, b64, prompt_for(warm_item, args.condition))
        w.update({"kind": "warmup", "pass": 0, "id": warm_item["id"], "label": warm_item["label"],
                  "game": warm_item["game"], "game_cn": warm_item.get("game_cn"), "condition": args.condition})
        with lock:
            records.append(w)
        print("WARM", key, w.get("http_status"), w.get("ms"), w.get("attempts"), str(w.get("error"))[:80],
              "content=" + str(w.get("content"))[:80], flush=True)
        for p in range(1, args.passes + 1):
            order = list(manifest)
            random.Random(7000 + p).shuffle(order)
            for item in order:
                iname = (item["id"] + ".jpg") if is_roi else ("r3_" + item["id"] + ".jpg")
                ipath = os.path.join(ROOT, "images_crop" if is_roi else "images", iname)
                b64 = base64.b64encode(open(ipath, "rb").read()).decode()
                r = call_with_retry(sess, cfg, env, b64, prompt_for(item, args.condition))
                pred, conf, obj = E.parse_prediction(r.get("content"))
                r.update({"kind": "call", "pass": p, "id": item["id"], "label": item["label"],
                          "game": item["game"], "game_cn": item.get("game_cn"), "note": item.get("note", ""),
                          "pred": pred, "confidence": conf, "valid_json": obj is not None,
                          "correct": bool(pred == item["label"]), "condition": args.condition})
                if is_roi and item.get("roi"):
                    r["roi"] = item["roi"]
                with lock:
                    records.append(r)
                    if len(records) % 20 == 0:
                        print("[progress] records=%d elapsed=%ds last=%s %s pred=%s gold=%s %sms" % (
                            len(records), time.time() - t0, key, item["id"], pred, item["label"], r.get("ms")), flush=True)
            print("=== %s pass %d done elapsed %ds ===" % (key, p, time.time() - t0), flush=True)

    threads = []
    for key in keys:
        th = threading.Thread(target=worker, args=(key,), name=key, daemon=True)
        th.start()
        threads.append(th)
        while sum(1 for t in threads if t.is_alive()) >= max(1, args.threads):
            time.sleep(0.2)
    for th in threads:
        th.join()
    out = {
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "round": "round5_roi_prompt_ab",
        "condition": args.condition,
        "dataset": "R3 147-frame corrected labels" + ("; ROI subset: dead/carousel/preparation/champ_select = 35 frames" if is_roi else ""),
        "execution": {"mode": "per-model serial, concurrent model threads", "threads": args.threads, "passes": args.passes,
                      "note": "latency under concurrent multi-model load; not isolated baseline"},
        "prompt_versions": {"base_moba": R3.MOBA_PROMPT, "base_jcc": R3.JCC_PROMPT, "base_jcca": R3.JCCA_PROMPT,
                            "moba_checklist": MOBA_CHECK, "jcc_checklist": JCC_CHECK, "jcca_checklist": JCCA_CHECK,
                            "roi_prefix": ROI_PREFIX, "system": R3.E.SYSTEM},
        "models": {k: E.MODELS[k] for k in keys},
        "records": records,
    }
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE", args.out, "records", len(records), "elapsed", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
