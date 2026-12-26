#!/usr/bin/env python3
import collections
import datetime
import json
import statistics

ROOT = "/tmp/jev-eval/round7/augment"
R = json.load(open(ROOT + "/results.json", encoding="utf-8"))
rows = [r for r in R["records"] if r.get("kind") == "call"]
keys = list(R["models"])
out = {"task": "augment-recognition", "round": "round7_augment_full", "cases": R["cases"], "passes": 2,
       "models": {}, "ranking": []}
for k in keys:
    rs = [r for r in rows if r["key"] == k]
    n = len(rs)
    out["models"][k] = {
        "n": n,
        "exact_order": sum(1 for r in rs if r.get("exact_order")),
        "exact_order_rate": round(sum(1 for r in rs if r.get("exact_order")) / n, 4),
        "exact_set": sum(1 for r in rs if r.get("exact_set")),
        "partial": round(statistics.mean(r.get("partial", 0) for r in rs), 4),
        "all3": sum(1 for r in rs if r.get("hits") == 3),
        "hits": sum(r.get("hits", 0) for r in rs),
        "valid_json": sum(1 for r in rs if r.get("valid_json")),
        "invalid_json": sum(1 for r in rs if not r.get("valid_json")),
        "p50_ms": round(statistics.median([r["ms"] for r in rs if isinstance(r.get("ms"), (int, float))])),
        "cost": round(sum(r.get("computed_list_cost_usd") or 0 for r in rs), 5),
        "cost_per_1k": round(sum(r.get("computed_list_cost_usd") or 0 for r in rs) / n * 1000, 4),
    }
out["ranking"] = sorted(keys, key=lambda k: (-out["models"][k]["partial"], -out["models"][k]["exact_order"], k))
# per-case stats
by_case = collections.defaultdict(lambda: {"n": 0, "hits": 0, "exact": 0, "valid": 0})
for r in rows:
    d = by_case[r["id"]]; d["n"] += 1; d["hits"] += r.get("hits", 0); d["exact"] += int(bool(r.get("exact_order"))); d["valid"] += int(bool(r.get("valid_json")))
out["cases_stats"] = []
for cid, d in by_case.items():
    out["cases_stats"].append({"id": cid, "n": d["n"], "mean_partial": round(d["hits"] / d["n"] / 3, 4),
                               "exact_rate": round(d["exact"] / d["n"], 4), "valid_rate": round(d["valid"] / d["n"], 4)})
out["cases_stats"].sort(key=lambda x: (x["mean_partial"], x["id"]))
# invalid examples
out["invalid_examples"] = [{"key": r["key"], "id": r["id"], "pass": r.get("pass"), "content": str(r.get("content"))[:160]}
                           for r in rows if not r.get("valid_json")][:20]
json.dump(out, open(ROOT + "/summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("ranking:")
for k in out["ranking"]:
    m = out["models"][k]
    print("%-26s partial %.1f%% | exact %d/%d (%.1f%%) | valid %d/%d | p50 %dms | $%.4f/1k" % (
        k, m["partial"] * 100, m["exact_order"], m["n"], m["exact_order_rate"] * 100, m["valid_json"], m["n"], m["p50_ms"], m["cost_per_1k"]))
print("\nworst cases:")
for c in out["cases_stats"][:8]:
    print(c)
print("\ninvalid examples:", len(out["invalid_examples"]))
for e in out["invalid_examples"][:8]:
    print(e)
