#!/usr/bin/env python3
# Round-7 equipment-recognition pilot: 5 LoL shop cases × 10 models × 2 passes.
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

ROOT = "/tmp/jev-eval/round7/equip"
CASES = "/tmp/jev-eval/round7/equip/equip_cases.json"
sys.path.insert(0, "/tmp/jev-eval/round4")
import r4_models as E

SYSTEM = "你是游戏画面识别器。只输出请求的 JSON，不要解释、不要 Markdown。"


def extract_json(content):
    if not content:
        return None
    s = content.strip()
    s = re.sub(r"^```(?:json)?\s*", "", s)
    s = re.sub(r"\s*```$", "", s)
    # prefer whole-object / array
    for pat in (r"\{.*\}", r"\[.*\]"):
        m = re.search(pat, s, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                pass
    return None


def norm_name(x):
    if x is None:
        return ""
    s = str(x).strip().lower()
    s = re.sub(r"[\s\u3000·•,，。.!！?？\"'“”‘’()（）\[\]【】]", "", s)
    return s


def score(case, obj):
    gt = case["ground_truth"]
    if gt["kind"] == "recommend3":
        arr = obj if isinstance(obj, list) else (obj.get("names") if isinstance(obj, dict) else None)
        if not isinstance(arr, list):
            return {"parsed": False, "partial": 0.0, "exact": False, "hits": 0}
        pred = [norm_name(x) for x in arr[:3]]
        while len(pred) < 3:
            pred.append("")
        truth = [norm_name(x) for x in gt["names"]]
        hits = sum(1 for i in range(3) if pred[i] == truth[i])
        return {"parsed": True, "partial": hits / 3, "exact": pred == truth, "hits": hits,
                "pred_names": arr[:3]}
    name = obj.get("name") if isinstance(obj, dict) else None
    price = obj.get("price") if isinstance(obj, dict) else None
    name_ok = norm_name(name) == norm_name(gt["name"])
    try:
        price_ok = int(price) == int(gt["price"])
    except Exception:
        price_ok = False
    return {"parsed": True, "partial": (int(name_ok) + int(price_ok)) / 2,
            "exact": bool(name_ok and price_ok), "name_ok": name_ok, "price_ok": price_ok,
            "pred": {"name": name, "price": price}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--threads", type=int, default=10)
    ap.add_argument("--out", default=os.path.join(ROOT, "results.json"))
    args = ap.parse_args()
    cases = json.load(open(CASES, encoding="utf-8"))
    env = E.load_env(E.ENV_FILES)
    E.SESSION = "r7eq-" + str(E.uuid.uuid4())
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
                sc = score(c, obj) if obj is not None else {"parsed": False, "partial": 0.0, "exact": False}
                r.update({"kind": "call", "pass": p, "key": key, "id": c["id"], "pred_obj": obj,
                          "parsed": obj is not None, "valid_json": obj is not None, **sc})
                with lock:
                    records.append(r)
                    if len(records) % 20 == 0:
                        print("[progress] records=%d elapsed=%ds last=%s %s partial=%.2f" % (
                            len(records), time.time() - t0, key, c["id"], sc["partial"]), flush=True)
        print("=== %s done elapsed %ds ===" % (key, time.time() - t0), flush=True)

    threads = []
    for key in E.MODELS:
        th = threading.Thread(target=worker, args=(key,), name=key, daemon=True)
        th.start(); threads.append(th)
        while sum(1 for t in threads if t.is_alive()) >= max(1, args.threads):
            time.sleep(0.2)
    for th in threads:
        th.join()
    out = {"created_utc": datetime.datetime.utcnow().isoformat() + "Z", "round": "round7_equipment_pilot",
           "task": "equipment-recognition", "cases": cases, "passes": args.passes,
           "models": E.MODELS, "system": SYSTEM, "records": records}
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE", args.out, "records", len(records), "elapsed", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
