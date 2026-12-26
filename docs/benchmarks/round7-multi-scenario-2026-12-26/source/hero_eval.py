#!/usr/bin/env python3
# Round-7 hero-recognition pilot: 4 cases (3 LoL + 1 LOLM? actually 2 LoL + 2 LOLM) x 10 models x 2 passes.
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

ROOT = "/tmp/jev-eval/round7/hero"
CASES = "/tmp/jev-eval/round7/hero/hero_cases.json"
sys.path.insert(0, "/tmp/jev-eval/round4")
import r4_models as E

SYSTEM = "你是游戏画面识别器。只输出请求的 JSON 数组，不要解释、不要 Markdown。"


def extract_json(content):
    if not content:
        return None
    s = content.strip()
    s = re.sub(r"^```(?:json)?\s*", "", s)
    s = re.sub(r"\s*```$", "", s)
    m = re.search(r"\[.*\]", s, re.S)
    if not m:
        return None
    try:
        o = json.loads(m.group(0))
        return o if isinstance(o, list) else None
    except Exception:
        return None


def norm(x):
    return re.sub(r"[\s\u3000·•,，。.!！?？\"'“”‘’()（）\[\]【】\-—/]", "", str(x or "").strip().lower())


def accepted(gt, i):
    """accepted normalized answers for truth item i: displayed title, champion alias."""
    vals = []
    disp = gt["displayed"][i]
    vals.append(norm(disp))
    ch = gt["champions"][i]
    vals.append(norm(ch))
    # strip leading skin prefix (anything before final span) for displayed
    parts = re.split(r"\s+", disp.strip())
    if len(parts) > 1:
        vals.append(norm(parts[-1]))
    return [v for v in vals if v]


def match_idx(pred, gt, i):
    p = norm(pred)
    if not p:
        return False
    for a in accepted(gt, i):
        if p == a:
            return True
        if len(a) >= 2 and (a in p or p in a):
            return True
    return False


def score(case, arr):
    gt = case["ground_truth"]; N = len(gt["displayed"])
    if not isinstance(arr, list):
        return {"parsed": False, "partial": 0.0, "exact_set": False, "exact_order": False, "hits": 0}
    pred = [str(x) if x is not None else "" for x in arr]
    used = set(); hits = 0; order_ok = len(pred) == N
    for i in range(N):
        if order_ok and not match_idx(pred[i], gt, i):
            order_ok = False
        found = False
        for j, p in enumerate(pred):
            if j in used:
                continue
            if match_idx(p, gt, i):
                found = True; used.add(j); break
        if found:
            hits += 1
    exact_set = hits == N and len(pred) == N
    return {"parsed": True, "partial": hits / N, "hits": hits, "n_truth": N,
            "pred_n": len(pred), "exact_set": bool(exact_set),
            "exact_order": bool(order_ok and hits == N), "pred": pred}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--threads", type=int, default=10)
    ap.add_argument("--out", default=os.path.join(ROOT, "results.json"))
    args = ap.parse_args()
    cases = json.load(open(CASES, encoding="utf-8"))
    env = E.load_env(E.ENV_FILES)
    E.SESSION = "r7hero-" + str(E.uuid.uuid4())
    lock = threading.Lock(); records = []; t0 = time.time()

    def worker(key):
        cfg = E.MODELS[key]; sess = requests.Session()
        for p in range(1, args.passes + 1):
            for c in cases:
                b64 = base64.b64encode(open(c["image"]["path"], "rb").read()).decode()
                r = E.call_model(sess, cfg, env, b64, c["prompt"], SYSTEM)
                arr = extract_json(r.get("content"))
                sc = score(c, arr) if arr is not None else {"parsed": False, "partial": 0.0, "exact_set": False, "exact_order": False, "hits": 0}
                r.update({"kind": "call", "pass": p, "key": key, "id": c["id"], "pred_arr": arr,
                          "parsed": arr is not None, "valid_json": arr is not None, **sc})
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
    out = {"created_utc": datetime.datetime.utcnow().isoformat() + "Z", "round": "round7_hero_pilot",
           "task": "hero-recognition", "cases": cases, "passes": args.passes,
           "models": E.MODELS, "system": SYSTEM, "records": records}
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE", args.out, "records", len(records), "elapsed", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
