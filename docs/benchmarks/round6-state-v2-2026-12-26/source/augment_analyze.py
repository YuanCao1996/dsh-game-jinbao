#!/usr/bin/env python3
import collections
import json
import statistics

ROOT = "/tmp/jev-eval/round6/augment"
R = json.load(open(ROOT + "/results.json", encoding="utf-8"))
rows = [r for r in R["records"] if r.get("kind") == "call"]
keys = list(R["models"])
out = {"task": "augment-recognition", "cases": R["cases"], "models": {}, "ranking": []}
for k in keys:
    rs = [r for r in rows if r["key"] == k]
    n = len(rs)
    out["models"][k] = {
        "n": n,
        "exact_order": sum(1 for r in rs if r.get("exact_order")),
        "exact_set": sum(1 for r in rs if r.get("exact_set")),
        "partial": round(statistics.mean(r.get("partial", 0) for r in rs), 4),
        "all3": sum(1 for r in rs if r.get("hits") == 3),
        "hits": sum(r.get("hits", 0) for r in rs),
        "valid_json": sum(1 for r in rs if r.get("valid_json")),
        "p50_ms": round(statistics.median([r["ms"] for r in rs if isinstance(r.get("ms"), (int, float))])),
        "cost": round(sum(r.get("computed_list_cost_usd") or 0 for r in rs), 5),
    }
out["ranking"] = sorted(keys, key=lambda k: (-out["models"][k]["partial"], -out["models"][k]["exact_order"], k))
json.dump(out, open(ROOT + "/summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(out, ensure_ascii=False, indent=1))
