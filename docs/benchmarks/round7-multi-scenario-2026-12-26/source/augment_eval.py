#!/usr/bin/env python3
# Round-7 augment recognition: 118 cases × 10 models × 2 passes, 10 concurrent model threads.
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

ROOT = "/tmp/jev-eval/round6/augment"  # existing cases + images
OUTDIR = "/tmp/jev-eval/round7/augment"
sys.path.insert(0, "/tmp/jev-eval/round4")
import r4_models as E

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
        out.append(None if x is None else str(x).strip())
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
    return {"hits": hits, "partial": round(hits / 3, 4), "set_hits": set_hits,
            "exact_set": exact_set, "exact_order": pn == tn}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--threads", type=int, default=10)
    ap.add_argument("--out", default=os.path.join(OUTDIR, "results.json"))
    ap.add_argument("--keys", default="")
    args = ap.parse_args()
    os.makedirs(OUTDIR, exist_ok=True)
    cases = json.load(open(os.path.join(ROOT, "cases.json"), encoding="utf-8"))
    keys = args.keys.split(",") if args.keys else list(E.MODELS)
    env = E.load_env(E.ENV_FILES)
    E.SESSION = "r7aug-" + str(E.uuid.uuid4())
    lock = threading.Lock()
    records = []
    t0 = time.time()

    def worker(key):
        cfg = E.MODELS[key]
        sess = requests.Session()
        wc = cases[0]
        b64 = base64.b64encode(open(wc["image"]["path"], "rb").read()).decode()
        w = E.call_model(sess, cfg, env, b64, wc["prompt"], SYSTEM)
        w.update({"kind": "warmup", "pass": 0, "key": key, "id": wc["id"]})
        with lock:
            records.append(w)
        print("WARM", key, w.get("http_status"), w.get("ms"), str(w.get("error"))[:60], flush=True)
        for p in range(1, args.passes + 1):
            for c in cases:
                b64 = base64.b64encode(open(c["image"]["path"], "rb").read()).decode()
                r = E.call_model(sess, cfg, env, b64, c["prompt"], SYSTEM)
                arr = parse_array(r.get("content"))
                sc = score(arr, c["ground_truth"])
                r.update({"kind": "call", "pass": p, "key": key, "id": c["id"], "case_pass": p,
                          "pred_array": arr, "parsed": arr is not None, "valid_json": arr is not None, **sc})
                with lock:
                    records.append(r)
                    if len(records) % 40 == 0:
                        print("[progress] records=%d elapsed=%ds last=%s %s hits=%d" % (
                            len(records), time.time() - t0, key, c["id"], sc["hits"]), flush=True)
            print("=== %s pass %d done elapsed %ds ===" % (key, p, time.time() - t0), flush=True)

    threads = []
    for key in keys:
        th = threading.Thread(target=worker, args=(key,), name=key, daemon=True)
        th.start(); threads.append(th)
        while sum(1 for t in threads if t.is_alive()) >= max(1, args.threads):
            time.sleep(0.2)
    for th in threads:
        th.join()
    out = {"created_utc": datetime.datetime.utcnow().isoformat() + "Z", "round": "round7_augment_full",
           "task": "augment-recognition", "cases": len(cases), "passes": args.passes,
           "models": {k: E.MODELS[k] for k in keys}, "system": SYSTEM, "records": records}
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE", args.out, "records", len(records), "elapsed", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
