#!/usr/bin/env python3
# Round-8 HUD reading: 20 LoL frames x 10 models x 2 passes, fixed JSON schema.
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

ROOT = "/tmp/jev-eval/round8/hud"
CASES = "/tmp/jev-eval/round8/hud/hud_cases.json"
sys.path.insert(0, "/tmp/jev-eval/round4")
import r4_models as E

SYSTEM = "你是游戏画面读数器。只输出严格符合给定结构的 JSON 对象，不要解释、不要 Markdown。"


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


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def schema_ok(o):
    if not isinstance(o, dict):
        return False, "not object"
    probs = []
    if set(o.keys()) != {"clock", "score", "kda", "level", "gold"}:
        probs.append("keys=" + ",".join(sorted(o.keys())))
    if not isinstance(o.get("clock"), str):
        probs.append("clock not str")
    for k in ("score", "kda"):
        if not isinstance(o.get(k), dict):
            probs.append(k + " not object")
    if isinstance(o.get("score"), dict):
        if not is_int(o["score"].get("left")) or not is_int(o["score"].get("right")):
            probs.append("score fields not int")
    if isinstance(o.get("kda"), dict):
        if not all(is_int(o["kda"].get(x)) for x in ("k", "d", "a")):
            probs.append("kda fields not int")
    if not is_int(o.get("level")):
        probs.append("level not int")
    if not is_int(o.get("gold")):
        probs.append("gold not int")
    return len(probs) == 0, ";".join(probs)


def norm_clock(x, gt):
    if not isinstance(x, str):
        return False
    a = re.findall(r"\d+", x); b = re.findall(r"\d+", gt)
    if len(a) < 2 or len(b) < 2:
        return False
    try:
        return int(a[0]) * 60 + int(a[1]) == int(b[0]) * 60 + int(b[1])
    except Exception:
        return False


def score(o, case):
    gt = case["ground_truth"]
    ok, probs = schema_ok(o)
    got = {
        "clock": o.get("clock") if isinstance(o, dict) else None,
        "score.left": (o.get("score") or {}).get("left") if isinstance(o, dict) and isinstance(o.get("score"), dict) else None,
        "score.right": (o.get("score") or {}).get("right") if isinstance(o, dict) and isinstance(o.get("score"), dict) else None,
        "kda.k": (o.get("kda") or {}).get("k") if isinstance(o, dict) and isinstance(o.get("kda"), dict) else None,
        "kda.d": (o.get("kda") or {}).get("d") if isinstance(o, dict) and isinstance(o.get("kda"), dict) else None,
        "kda.a": (o.get("kda") or {}).get("a") if isinstance(o, dict) and isinstance(o.get("kda"), dict) else None,
        "level": o.get("level") if isinstance(o, dict) else None,
        "gold": o.get("gold") if isinstance(o, dict) else None,
    }
    truth = {"clock": gt["clock"], "score.left": gt["score"]["left"], "score.right": gt["score"]["right"],
             "kda.k": gt["kda"]["k"], "kda.d": gt["kda"]["d"], "kda.a": gt["kda"]["a"],
             "level": gt["level"], "gold": gt["gold"]}
    details = {}
    hits = 0
    for k, v in truth.items():
        if k == "clock":
            good = norm_clock(got[k], v)
            gv = got[k]
        else:
            good = (got[k] == v) if is_int(got[k]) else False
            gv = got[k]
        details[k] = {"ok": bool(good), "got": gv, "truth": v}
        hits += int(good)
    return {"schema_ok": ok, "schema_problems": probs, "fields_ok": hits, "fields_n": 8,
            "partial": hits / 8, "exact": hits == 8, "details": details}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--threads", type=int, default=10)
    ap.add_argument("--out", default=os.path.join(ROOT, "results.json"))
    args = ap.parse_args()
    cases = json.load(open(CASES, encoding="utf-8"))
    env = E.load_env(E.ENV_FILES)
    E.SESSION = "r8hud-" + str(E.uuid.uuid4())
    lock = threading.Lock(); records = []; t0 = time.time()

    def worker(key):
        cfg = E.MODELS[key]; sess = requests.Session()
        for p in range(1, args.passes + 1):
            for c in cases:
                b64 = base64.b64encode(open(c["image"]["path"], "rb").read()).decode()
                r = E.call_model(sess, cfg, env, b64, c["prompt"], SYSTEM)
                obj = extract_json(r.get("content"))
                sc = score(obj, c) if obj is not None else {"schema_ok": False, "schema_problems": "parse", "fields_ok": 0, "fields_n": 8, "partial": 0.0, "exact": False}
                r.update({"kind": "call", "pass": p, "key": key, "id": c["id"], "pred_obj": obj,
                          "parsed": obj is not None, "valid_json": obj is not None, **sc})
                with lock:
                    records.append(r)
                    if len(records) % 40 == 0:
                        print("[progress] records=%d elapsed=%ds last=%s %s partial=%.2f" % (len(records), time.time() - t0, key, c["id"], sc["partial"]), flush=True)
        print("=== %s done elapsed %ds ===" % (key, time.time() - t0), flush=True)

    threads = []
    for key in E.MODELS:
        th = threading.Thread(target=worker, args=(key,), name=key, daemon=True); th.start(); threads.append(th)
        while sum(1 for t in threads if t.is_alive()) >= max(1, args.threads):
            time.sleep(0.2)
    for th in threads:
        th.join()
    out = {"created_utc": datetime.datetime.utcnow().isoformat() + "Z", "round": "round8_hud_20", "task": "hud-reading",
           "cases": cases, "passes": args.passes, "models": E.MODELS, "system": SYSTEM, "records": records}
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE", args.out, "records", len(records), "elapsed", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
