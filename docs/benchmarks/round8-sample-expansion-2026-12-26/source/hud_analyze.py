#!/usr/bin/env python3
import json
import statistics

ROOT = "/tmp/jev-eval/round8/hud"
R = json.load(open(ROOT + "/results.json", encoding="utf-8"))
rows = [r for r in R["records"] if r.get("kind") == "call"]
cases = {c["id"]: c for c in R["cases"]}
keys = list(R["models"])
out = {"task": "hud-reading", "round": "round8_hud_20", "cases": R["cases"], "passes": R["passes"], "models": {}, "ranking": [], "field_breakdown": {}, "cases_stats": [], "level_mismatches": []}
for k in keys:
    rs = [r for r in rows if r["key"] == k]; n = len(rs)
    out["models"][k] = {
        "n": n,
        "mean_partial": round(statistics.mean(r.get("partial", 0) for r in rs), 4),
        "exact_all": sum(1 for r in rs if r.get("exact")),
        "fields_ok": sum(r.get("fields_ok", 0) for r in rs), "fields_n": sum(r.get("fields_n", 0) for r in rs),
        "valid_json": sum(1 for r in rs if r.get("valid_json")),
        "invalid_json": sum(1 for r in rs if not r.get("valid_json")),
        "schema_ok": sum(1 for r in rs if r.get("schema_ok")),
        "p50_ms": round(statistics.median([r["ms"] for r in rs if isinstance(r.get("ms"), (int, float))])),
        "cost": round(sum(r.get("computed_list_cost_usd") or 0 for r in rs), 5),
    }
out["ranking"] = sorted(keys, key=lambda k: (-out["models"][k]["mean_partial"], -out["models"][k]["exact_all"], k))
for key in ["clock", "score.left", "score.right", "kda.k", "kda.d", "kda.a", "level", "gold"]:
    ok = sum(1 for r in rows if r.get("details", {}).get(key, {}).get("ok"))
    out["field_breakdown"][key] = {"ok": ok, "n": len(rows), "acc": round(ok / len(rows), 4)}
for cid, c in cases.items():
    rs = [r for r in rows if r["id"] == cid]
    out["cases_stats"].append({"id": cid, "n": len(rs), "mean_partial": round(statistics.mean(r.get("partial", 0) for r in rs), 4),
                               "exact": sum(1 for r in rs if r.get("exact")),
                               "schema_ok": sum(1 for r in rs if r.get("schema_ok")),
                               "level": c["ground_truth"]["level"], "gold": c["ground_truth"]["gold"]})
out["cases_stats"].sort(key=lambda x: (x["mean_partial"], x["id"]))
# level mismatch details (valid schema predictions only)
lm = {}
for r in rows:
    d = r.get("details", {})
    if d.get("level") and not d["level"].get("ok") and r.get("schema_ok"):
        key = (r["id"], str(d["level"].get("got")), str(d["level"].get("truth")))
        lm[key] = lm.get(key, 0) + 1
out["level_mismatches"] = [{"id": k[0], "got": k[1], "truth": k[2], "n": v} for k, v in sorted(lm.items(), key=lambda x: -x[1])[:20]]
json.dump(out, open(ROOT + "/summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("HUD-20 ranking:")
for k in out["ranking"]:
    m = out["models"][k]
    print("%-26s partial %.1f%% | exact %d/%d | schema %d/%d | valid %d/%d | p50 %dms | $%.4f" % (
        k, m["mean_partial"] * 100, m["exact_all"], m["n"], m["schema_ok"], m["n"], m["valid_json"], m["n"], m["p50_ms"], m["cost"]))
print("fields:", out["field_breakdown"])
print("hardest cases:", [(c["id"], round(c["mean_partial"] * 100, 1), c["exact"], c["schema_ok"]) for c in out["cases_stats"][:8]])
print("level mismatches:", out["level_mismatches"][:8])
