#!/usr/bin/env python3
import json
import statistics

ROOT = "/tmp/jev-eval/round7/hero"
R = json.load(open(ROOT + "/results.json", encoding="utf-8"))
rows = [r for r in R["records"] if r.get("kind") == "call"]
keys = list(R["models"])
out = {"task": "hero-recognition", "round": "round7_hero_pilot", "cases": R["cases"], "passes": R["passes"], "models": {}, "ranking": []}
for k in keys:
    rs = [r for r in rows if r["key"] == k]
    n = len(rs)
    out["models"][k] = {
        "n": n,
        "mean_partial": round(statistics.mean(r.get("partial", 0) for r in rs), 4),
        "exact_order": sum(1 for r in rs if r.get("exact_order")),
        "exact_set": sum(1 for r in rs if r.get("exact_set")),
        "hits": sum(r.get("hits", 0) for r in rs),
        "truth_total": sum(r.get("n_truth", 0) for r in rs),
        "valid_json": sum(1 for r in rs if r.get("valid_json")),
        "invalid_json": sum(1 for r in rs if not r.get("valid_json")),
        "p50_ms": round(statistics.median([r["ms"] for r in rs if isinstance(r.get("ms"), (int, float))])),
        "cost": round(sum(r.get("computed_list_cost_usd") or 0 for r in rs), 5),
    }
out["ranking"] = sorted(keys, key=lambda k: (-out["models"][k]["mean_partial"], -out["models"][k]["exact_order"], k))
out["cases_stats"] = []
for c in R["cases"]:
    rs = [r for r in rows if r["id"] == c["id"]]
    out["cases_stats"].append({"id": c["id"], "n_truth": len(c["ground_truth"]["displayed"]), "n": len(rs),
                               "mean_partial": round(statistics.mean(r.get("partial", 0) for r in rs), 4),
                               "exact_order": sum(1 for r in rs if r.get("exact_order")),
                               "exact_set": sum(1 for r in rs if r.get("exact_set")),
                               "valid": sum(1 for r in rs if r.get("valid_json"))})
out["invalid_examples"] = [{"key": r["key"], "id": r["id"], "content": str(r.get("content"))[:160]} for r in rows if not r.get("valid_json")][:10]
json.dump(out, open(ROOT + "/summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("hero ranking:")
for k in out["ranking"]:
    m = out["models"][k]
    print("%-26s partial %.1f%% | exact_order %d/%d | exact_set %d/%d | valid %d/%d | p50 %dms" % (
        k, m["mean_partial"] * 100, m["exact_order"], m["n"], m["exact_set"], m["n"], m["valid_json"], m["n"], m["p50_ms"]))
print("cases:", out["cases_stats"])
print("invalid:", len(out["invalid_examples"]))
for e in out["invalid_examples"][:4]:
    print(e)
