#!/usr/bin/env python3
# Multi-scenario pilot: augment (强化符文) recognition on 118 labeled cases, 5 models, 1 pass.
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

ROOT = "/tmp/jev-eval/round6/augment"
sys.path.insert(0, "/tmp/jev-eval")
sys.path.insert(0, "/tmp/jev-eval/round4")
import r4_models as E

KEYS = ["kimi-k3.2-flash", "qwen3.8-flash", "glm-5.3-flash", "mimo-v2.6-flash", "gpt-6-luna"]
SYSTEM = "你是游戏画面识别器。只输出一个 JSON 数组，不要解释、不要 Markdown。"


def parse_array(content):
    if not content:
        return None
    s = content.strip()
    s = re.sub(r"^```(?:json)?\s*", "", s)
    s = re.sub(r"\s*```$", "", s)
    m = re.search(r"\[.*\]", s, re.S)
    if not m:
        return None
    try:
        arr = json.loads(m.group(0))
    except Exception:
        return None
    if not isinstance(arr, list):
        return None
    out = []
    for x in arr[:3]:
        if x is None:
            out.append(None)
        else:
            out.append(str(x).strip())
    while len(out) < 3:
        out.append(None)
    return out


def norm(x):
    if x is None:
        return None
    s = str(x).strip().lower()
    s = re.sub(r"[\s\u3000·•,，。.!！?？\"'“”‘’()（）\[\]【】]", "", s)
    return s or None


def score(pred, truth):
    t = truth.get("options") or []
    p = pred or [None, None, None]
    tn = [norm(x) for x in t]
    pn = [norm(x) for x in p]
    hits = sum(1 for i in range(min(3, len(tn))) if pn[i] is not None and pn[i] == tn[i])
    set_hits = len(set(x for x in pn if x) & set(x for x in tn if x))
    exact_set = set_hits == len(set(x for x in tn if x)) and len(set(x for x in pn if x)) == len(set(x for x in tn if x))
    return {"hits": hits, "partial": round(hits / 3, 4), "set_hits": set_hits, "exact_set": exact_set, "exact_order": pn == tn}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/jev-eval/round6/augment/results.json")
    args = ap.parse_args()
    cases = json.load(open(os.path.join(ROOT, "cases.json"), encoding="utf-8"))
    env = E.load_env(E.ENV_FILES)
    E.SESSION = "aug-" + str(E.uuid.uuid4())
    lock = threading.Lock()
    records = []
    t0 = time.time()

    def worker(key):
        cfg = E.MODELS[key]
        sess = requests.Session()
        for c in cases:
            b64 = base64.b64encode(open(c["image"]["path"], "rb").read()).decode()
            r = E.call_model(sess, cfg, env, b64, c["prompt"], SYSTEM)
            arr = parse_array(r.get("content"))
            sc = score(arr, c["ground_truth"])
            r.update({"kind": "call", "id": c["id"], "key": key, "pred_array": arr, "parsed": arr is not None,
                      "valid_json": arr is not None, **sc})
            with lock:
                records.append(r)
                if len(records) % 20 == 0:
                    print("[progress] records=%d elapsed=%ds last=%s %s hits=%d" % (len(records), time.time() - t0, key, c["id"], sc["hits"]), flush=True)
        print("=== %s done elapsed %ds ===" % (key, time.time() - t0), flush=True)

    threads = []
    for key in KEYS:
        th = threading.Thread(target=worker, args=(key,), name=key, daemon=True)
        th.start(); threads.append(th)
    for th in threads:
        th.join()
    out = {"created_utc": datetime.datetime.utcnow().isoformat() + "Z", "round": "round6_augment_pilot",
           "task": "augment-recognition", "cases": len(cases), "models": {k: E.MODELS[k] for k in KEYS},
           "system": SYSTEM, "records": records}
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE", args.out, "records", len(records), "elapsed", round(time.time() - t0))


if __name__ == "__main__":
    main()
