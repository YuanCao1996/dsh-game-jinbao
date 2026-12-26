#!/usr/bin/env python3
# Re-score HUD pilot with schema-tolerant normalization (score: "44 vs 43" or {left,right};
# kda: "0/6/22" or {k,d,a} / {kills,deaths,assists}).
import json
import re
import statistics

ROOT = "/tmp/jev-eval/round7/hud"
R = json.load(open(ROOT + "/results.json", encoding="utf-8"))
cases = {c["id"]: c for c in R["cases"]}
keys = list(R["models"])


def nums(x):
    if isinstance(x, (int, float)):
        return [int(x)]
    if isinstance(x, str):
        return [int(v) for v in re.findall(r"-?\d+", x)]
    if isinstance(x, list):
        return [int(v) for v in x if isinstance(v, (int, float, str)) and str(v).strip().lstrip("-").isdigit()]
    return []


def norm_score(x):
    if isinstance(x, dict):
        for lk, rk in (("left", "right"), ("ally", "enemy"), ("blue", "red"), ("blue_score", "red_score"), ("left_score", "right_score")):
            if lk in x and rk in x:
                return (int(x[lk]), int(x[rk]))
        vals = [v for v in x.values() if isinstance(v, (int, float, str))]
        ns = []
        for v in vals:
            z = nums(v)
            if z:
                ns.append(z[0])
        if len(ns) >= 2:
            return (ns[0], ns[1])
        return None
    z = nums(x)
    return (z[0], z[1]) if len(z) >= 2 else None


def norm_kda(x):
    if isinstance(x, dict):
        for keyset in (("k", "d", "a"), ("kills", "deaths", "assists"), ("kill", "death", "assist"), ("kills", "deaths", "assist"), ("k", "d", "assist")):
            if all(k in x for k in keyset):
                return tuple(int(x[k]) for k in keyset)
        vals = []
        for v in x.values():
            z = nums(v)
            if z:
                vals.append(z[0])
        return tuple(vals[:3]) if len(vals) >= 3 else None
    z = nums(x)
    return tuple(z[:3]) if len(z) >= 3 else None


def score(pred, gt):
    def get(path, default=None):
        if not isinstance(pred, dict):
            return default
        if path.startswith("score."):
            s = pred.get("score", {})
            return s if False else None
        if path.startswith("kda."):
            return None
        return pred.get(path, default)
    sc = norm_score(pred.get("score")) if isinstance(pred, dict) else None
    kd = norm_kda(pred.get("kda")) if isinstance(pred, dict) else None
    gs = (int(gt["score"]["left"]), int(gt["score"]["right"]))
    gk = (int(gt["kda"]["k"]), int(gt["kda"]["d"]), int(gt["kda"]["a"]))
    clock = str(pred.get("clock", "")).strip() if isinstance(pred, dict) else ""
    got = {
        "clock": clock.replace(" ", ""),
        "score.left": sc[0] if sc else None, "score.right": sc[1] if sc else None,
        "kda.k": kd[0] if kd else None, "kda.d": kd[1] if kd else None, "kda.a": kd[2] if kd else None,
        "level": pred.get("level") if isinstance(pred, dict) else None,
        "gold": pred.get("gold") if isinstance(pred, dict) else None,
    }
    truth = {"clock": str(gt["clock"]).strip(), "score.left": gs[0], "score.right": gs[1],
             "kda.k": gk[0], "kda.d": gk[1], "kda.a": gk[2], "level": int(gt["level"]), "gold": int(gt["gold"])}
    details = {}
    ok = 0
    for k, v in truth.items():
        good = got[k] == v
        details[k] = {"ok": bool(good), "got": got[k], "truth": v}
        ok += int(good)
    return {"fields_ok": ok, "fields_n": 8, "partial": ok / 8, "exact": ok == 8, "details": details}


rows = []
for r in R["records"]:
    if r.get("kind") != "call":
        continue
    rr = dict(r)
    # warm success / no parsed object => 0
    if isinstance(r.get("pred_obj"), dict):
        rr.update(score(r["pred_obj"], cases[r["id"]]["ground_truth"]))
    else:
        rr.update({"fields_ok": 0, "fields_n": 8, "partial": 0.0, "exact": False, "details": {}})
    rows.append(rr)

out = {"task": "scene-understanding", "round": "round7_hud_seed_pilot", "cases": R["cases"], "passes": R["passes"],
       "models": {}, "ranking": [], "normalization": "score and kda accept string or dict forms; clock exact; level/gold int"}
for k in keys:
    rs = [r for r in rows if r["key"] == k]
    n = len(rs)
    out["models"][k] = {"n": n, "mean_partial": round(statistics.mean(r["partial"] for r in rs), 4),
                        "exact_all": sum(1 for r in rs if r["exact"]), "fields_ok": sum(r["fields_ok"] for r in rs),
                        "fields_n": sum(r["fields_n"] for r in rs), "valid_json": sum(1 for r in rs if r.get("valid_json")),
                        "invalid_json": sum(1 for r in rs if not r.get("valid_json"))}
out["ranking"] = sorted(keys, key=lambda k: (-out["models"][k]["mean_partial"], -out["models"][k]["exact_all"], k))
out["field_breakdown"] = {}
for key in ["clock", "score.left", "score.right", "kda.k", "kda.d", "kda.a", "level", "gold"]:
    ok = sum(1 for r in rows if r.get("details", {}).get(key, {}).get("ok"))
    out["field_breakdown"][key] = {"ok": ok, "n": len(rows), "acc": round(ok / len(rows), 4)}
out["cases_stats"] = []
for c in R["cases"]:
    rs = [r for r in rows if r["id"] == c["id"]]
    out["cases_stats"].append({"id": c["id"], "n": len(rs), "mean_partial": round(statistics.mean(r["partial"] for r in rs), 4),
                               "exact": sum(1 for r in rs if r["exact"])})
json.dump(out, open(ROOT + "/summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump(rows, open(ROOT + "/records_scored.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("HUD ranking (normalized):")
for k in out["ranking"]:
    m = out["models"][k]
    print("%-26s partial %.1f%% | exact %d/%d | fields %d/%d | valid %d/%d" % (
        k, m["mean_partial"] * 100, m["exact_all"], m["n"], m["fields_ok"], m["fields_n"], m["valid_json"], m["n"]))
print("fields:", out["field_breakdown"])
print("cases:", out["cases_stats"])
