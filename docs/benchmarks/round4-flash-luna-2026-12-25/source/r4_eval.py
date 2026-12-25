#!/usr/bin/env python3
# Round-4 game-understanding eval: all OpenCode Go flash models + GPT-Luna.
# Dataset/prompt/scoring copied from Round-3 (147 frames, 5 endpoints, 2 passes).
import argparse
import base64
import datetime
import json
import os
import random
import statistics
import sys
import threading
import time

import requests

ROOT = "/tmp/jev-eval/round4_flash_luna"
sys.path.insert(0, "/tmp/jev-eval")
sys.path.insert(0, "/tmp/jev-eval/round4")
import round3_eval as R3
import r4_models as E

LABELS = {
    "moba": list(R3.MOBA_LABELS),
    "jcc": list(R3.JCC_LABELS),
    "jcca": list(R3.JCCA_LABELS),
}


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
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--out", default="/tmp/jev-eval/round4_flash_luna/results.json")
    ap.add_argument("--threads", type=int, default=10)
    ap.add_argument("--keys", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--ids", default="")
    ap.add_argument("--no-warmup", action="store_true")
    args = ap.parse_args()

    manifest = json.load(open(os.path.join(ROOT, "manifest.json"), encoding="utf-8"))
    if args.ids:
        wanted = set(args.ids.split(","))
        manifest = [m for m in manifest if m["id"] in wanted]
    if args.limit:
        manifest = manifest[:args.limit]
    keys = args.keys.split(",") if args.keys else list(E.MODELS)
    env = E.load_env(E.ENV_FILES)
    E.SESSION = "r4-" + str(E.uuid.uuid4())
    lock = threading.Lock()
    records = []
    t0 = time.time()
    stop = threading.Event()

    def worker(key):
        cfg = E.MODELS[key]
        sess = requests.Session()
        if not args.no_warmup:
            warm_item = manifest[0]
            b64 = base64.b64encode(open(os.path.join(ROOT, "images", "r3_" + warm_item["id"] + ".jpg"), "rb").read()).decode()
            w = call_with_retry(sess, cfg, env, b64, R3.prompt_for(warm_item))
            w.update({"kind": "warmup", "pass": 0, "id": warm_item["id"], "label": warm_item["label"],
                      "game": warm_item["game"], "game_cn": warm_item.get("game_cn")})
            with lock:
                records.append(w)
            print("WARM", key, w.get("http_status"), w.get("ms"), w.get("attempts"), str(w.get("error"))[:100],
                  "content=" + str(w.get("content"))[:80], flush=True)
        for p in range(1, args.passes + 1):
            order = list(manifest)
            random.Random(7000 + p).shuffle(order)
            for idx, item in enumerate(order):
                if stop.is_set():
                    return
                b64 = base64.b64encode(open(os.path.join(ROOT, "images", "r3_" + item["id"] + ".jpg"), "rb").read()).decode()
                r = call_with_retry(sess, cfg, env, b64, R3.prompt_for(item))
                pred, conf, obj = E.parse_prediction(r.get("content"))
                r.update({"kind": "call", "pass": p, "id": item["id"], "label": item["label"],
                          "game": item["game"], "game_cn": item.get("game_cn"), "note": item.get("note", ""),
                          "pred": pred, "confidence": conf, "valid_json": obj is not None,
                          "correct": bool(pred == item["label"])})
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
        "round": "round4_flash_luna",
        "dataset": "round3 expanded 147 frames (LoL 34, LOLM 42, 王者荣耀 30, JCC PC 21, JCC App 20); corrected labels",
        "execution": {"mode": "per-model serial, concurrent model threads", "threads": args.threads,
                      "passes": args.passes, "note": "latency under concurrent multi-model load; not isolated baseline"},
        "prompt_versions": {"moba": R3.MOBA_PROMPT, "jcc": R3.JCC_PROMPT, "jcca": R3.JCCA_PROMPT,
                            "system": R3.E.SYSTEM},
        "labels": LABELS,
        "models": {k: E.MODELS[k] for k in keys},
        "r3_reference": E.R3_REFERENCE,
        "records": records,
    }
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE", args.out, "records", len(records), "elapsed", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
