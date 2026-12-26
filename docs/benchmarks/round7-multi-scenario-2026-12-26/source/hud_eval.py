#!/usr/bin/env python3
# Round-7 HUD / scene-understanding seed pilot: 3 cases × 10 models × 2 passes.
import argparse
import base64
import datetime
import json
import os
import re
import sys
import threading
import time

import requests

ROOT = "/tmp/jev-eval/round7/hud"
CASES = "/tmp/jev-eval/round7/hud/hud_cases.json"
sys.path.insert(0, "/tmp/jev-eval/round4")
import r4_models as E

SYSTEM = "你是游戏画面读数器。只输出一个 JSON 对象，不要解释、不要 Markdown。看不清的字段给 null。"


def extract_json(content):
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


def flatten(gt):
    return {"clock": gt.get("clock"), "score.left": (gt.get("score") or {}).get("left"),
            "score.right": (gt.get("score") or {}).get("right"), "kda.k": (gt.get("kda") or {}).get("k"),
            "kda.d": (gt.get("kda") or {}).get("d"), "kda.a": (gt.get("kda") or {}).get("a"),
            "level": gt.get("level"), "gold": gt.get("gold")}


def score(obj, gt):
    f = flatten(gt) if False else flatten(gt)
    g = flatten(gt)
    ok = 0
    details = {}
    for k, v in g.items():
        if k.startswith("score."):
            got = (obj.get("score") or {}).get(k.split(".")[1]) if isinstance(obj.get("score"), dict) else None
        elif k.startswith("kda."):
            got = (obj.get("kda") or {}).get(k.split(".")[1]) if isinstance(obj.get("kda"), dict) else None
        else:
            got = obj.get(k)
        good = got == v
        details[k] = {"ok": good, "got": got}
        ok += int(good)
    return {"fields_ok": ok, "fields_n": len(g), "partial": ok / len(g), "exact": ok == len(g), "details": details}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--threads", type=int, default=10)
    ap.add_argument("--out", default=os.path.join(ROOT, "results.json"))
    args = ap.parse_args()
    cases = json.load(open(CASES, encoding="utf-8"))
    env = E.load_env(E.ENV_FILES)
    E.SESSION = "r7hud-" + str(E.uuid.uuid4())
    lock = threading.Lock()
    records = []
    t0 = time.time()

    def worker(key):
        cfg = E.MODELS[key]
        sess = requests.Session()
        for p in range(1, args.passes + 1):
            for c in cases:
                b64 = base64.b64encode(open(c["image"]["path"], "rb").read()).decode()
                r = E.call_model(sess, cfg, env, b64, c["prompt"], SYSTEM)
                obj = extract_json(r.get("content"))
                sc = score(obj, c["ground_truth"]) if obj is not None else {"fields_ok": 0, "fields_n": 8, "partial": 0.0, "exact": False}
                r.update({"kind": "call", "pass": p, "key": key, "id": c["id"], "pred_obj": obj,
                          "parsed": obj is not None, "valid_json": obj is not None, **sc})
                with lock:
                    records.append(r)
        print("=== %s done elapsed %ds ===" % (key, time.time() - t0), flush=True)

    threads = []
    for key in E.MODELS:
        th = threading.Thread(target=worker, args=(key,), name=key, daemon=True)
        th.start(); threads.append(th)
        while sum(1 for t in threads if t.is_alive()) >= max(1, args.threads):
            time.sleep(0.2)
    for th in threads:
        th.join()
    out = {"created_utc": datetime.datetime.utcnow().isoformat() + "Z", "round": "round7_hud_seed_pilot",
           "task": "scene-understanding", "cases": cases, "passes": args.passes,
           "models": E.MODELS, "system": SYSTEM, "records": records}
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE", args.out, "records", len(records), "elapsed", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
