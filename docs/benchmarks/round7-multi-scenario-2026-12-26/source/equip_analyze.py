#!/usr/bin/env python3
import collections
import json
import statistics

ROOT = "/tmp/jev-eval/round7/equip"
R = json.load(open(ROOT + "/results.json", encoding="utf-8"))
rows = [r for r in R["records"] if r.get("kind") == "call"]
cases = {c["id"]: c for c in R["cases"]}
keys = list(R["models"])
out = {"task": "equipment-recognition", "round": "round7_equipment_pilot", "cases": R["cases"], "passes": R["passes"], "models": {}, "ranking": []}
for k in keys:
    rs = [r for r in rows if r["key"] == k]
    n = len(rs)
    rec = [r for r in rs if cases[r["id"]]["ground_truth"]["kind"] == "recommend3"]
    hov = [r for r in rs if cases[r["id"]]["ground_truth"]["kind"] == "hover"]
    out["models"][k] = {
        "n": n,
        "mean_partial": round(statistics.mean(r.get("partial", 0) for r in rs), 4),
        "exact_all": sum(1 for r in rs if r.get("exact")),
        "rec3_exact": sum(1 for r in rec if r.get("exact")), "rec3_n": len(rec),
        "hover_exact": sum(1 for r in hov if r.get("exact")), "hover_n": len(hov),
        "valid_json": sum(1 for r in rs if r.get("valid_json")),
        "invalid_json": sum(1 for r in rs if not r.get("valid_json")),
        "p50_ms": round(statistics.median([r["ms"] for r in rs if isinstance(r.get("ms"), (int, float))])),
        "cost": round(sum(r.get("computed_list_cost_usd") or 0 for r in rs), 5),
    }
out["ranking"] = sorted(keys, key=lambda k: (-out["models"][k]["mean_partial"], -out["models"][k]["exact_all"], k))
out["cases_stats"] = []
for cid in cases:
    rs = [r for r in rows if r["id"] == cid]
    out["cases_stats"].append({"id": cid, "kind": cases[cid]["ground_truth"]["kind"], "n": len(rs),
                               "mean_partial": round(statistics.mean(r.get("partial", 0) for r in rs), 4),
                               "exact": sum(1 for r in rs if r.get("exact")),
                               "valid": sum(1 for r in rs if r.get("valid_json"))})
json.dump(out, open(ROOT + "/summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("equipment ranking:")
for k in out["ranking"]:
    m = out["models"][k]
    print("%-26s mean_partial %.1f%% | exact %d/%d | rec3 %d/%d | hover %d/%d | valid %d/%d | p50 %dms" % (
        k, m["mean_partial"] * 100, m["exact_all"], m["n"], m["rec3_exact"], m["rec3_n"], m["hover_exact"], m["hover_n"], m["valid_json"], m["n"], m["p50_ms"]))
print("cases:", out["cases_stats"])
