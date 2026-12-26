#!/usr/bin/env python3
import json, statistics
from collections import Counter, defaultdict
ROOT = "/tmp/jev-eval/round9/sr"
R = json.load(open(ROOT + "/results.json", encoding="utf-8"))
rows = [r for r in R["records"] if r.get("kind") == "call"]
cases = {c["id"]: c for c in json.load(open(ROOT + "/sr_cases.json", encoding="utf-8"))}; keys = list(R["models"])
for r in rows:
    r["ground_truth"] = cases[r["id"]]["ground_truth"]["state"]
    r["correct"] = bool(r.get("pred_state") == r["ground_truth"])
states = ["teamfight", "laning", "dead", "augment", "shop"]
out = {"task":"state-recognition-sr","round":"round9_sr_state_20","n_cases":len(cases),"cases":list(cases.values()),"labels":{"teamfight":14,"laning":2,"dead":1,"augment":2,"shop":1,"jungle_pure":0,"jungle_skirmish_frames":2},"models":{},"ranking":[],"by_state":{},"confusion":{},"zone_jungle":{},"invalid":[]}
for k in keys:
    rs = [r for r in rows if r["key"] == k]; n = len(rs)
    m = {"n": n, "acc": round(statistics.mean(1 if r.get("correct") else 0 for r in rs), 4),
         "correct": sum(1 for r in rs if r.get("correct")), "valid_json": sum(1 for r in rs if r.get("valid_json")),
         "valid_label": sum(1 for r in rs if r.get("valid_label")), "p50_ms": round(statistics.median([r["ms"] for r in rs if isinstance(r.get("ms"), (int,float))])),
         "cost": round(sum(r.get("computed_list_cost_usd") or 0 for r in rs), 5), "per_state": {}}
    for s in states:
        ss = [r for r in rs if r["ground_truth"] == s]
        m["per_state"][s] = {"n": len(ss), "acc": round(statistics.mean(1 if r.get("correct") else 0 for r in ss), 3) if ss else None}
    js = [r for r in rs if cases[r["id"]]["meta"].get("zone") == "jungle"]
    m["jungle_zone_acc"] = round(statistics.mean(1 if r.get("correct") else 0 for r in js), 3) if js else None
    out["models"][k] = m
out["ranking"] = sorted(keys, key=lambda k: (-out["models"][k]["acc"], k))
# by state macro/per-state across models
for s in states:
    ss = [r for r in rows if r["ground_truth"] == s]
    out["by_state"][s] = {"n": len(ss), "acc": round(statistics.mean(1 if r.get("correct") else 0 for r in ss), 4),
                           "pred_top": Counter(r["pred_state"] for r in ss).most_common(5)}
# confusion matrix truth -> pred (counts)
conf = defaultdict(Counter)
for r in rows: conf[r["ground_truth"]][str(r["pred_state"])] += 1
out["confusion"] = {k: dict(v) for k, v in conf.items()}
# zone jungle
js = [r for r in rows if cases[r["id"]]["meta"].get("zone") == "jungle"]
out["zone_jungle"] = {"n": len(js), "acc": round(statistics.mean(1 if r.get("correct") else 0 for r in js), 4),
                       "pred_top": Counter(r["pred_state"] for r in js).most_common(6)}
# invalid examples
out["invalid"] = [{"key":r["key"],"id":r["id"],"pred_state":r.get("pred_state"),"content":str(r.get("content"))[:160]} for r in rows if not r.get("valid_json") or not r.get("valid_label")][:15]
# per case
out["cases_stats"] = []
for cid, c in cases.items():
    rs = [r for r in rows if r["id"] == cid]
    out["cases_stats"].append({"id":cid,"truth":c["ground_truth"]["state"],"zone":c["meta"].get("zone"),"n":len(rs),"acc":round(statistics.mean(1 if r.get("correct") else 0 for r in rs),3),
                               "pred_top":Counter(str(r["pred_state"]) for r in rs).most_common(3)})
json.dump(out, open(ROOT + "/summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("SR state 20 ranking:")
for k in out["ranking"]:
    m = out["models"][k]; print("%-26s acc %.1f%% (%d/%d) | TF %.0f%% LAN %.0f%% AUG %.0f%% DEAD %.0f%% SHOP %.0f%% | jungle-zone %.0f%% | p50 %dms" % (k, m["acc"]*100, m["correct"], m["n"], m["per_state"]["teamfight"]["acc"]*100, m["per_state"]["laning"]["acc"]*100, m["per_state"]["augment"]["acc"]*100, m["per_state"]["dead"]["acc"]*100, m["per_state"]["shop"]["acc"]*100, (m.get("jungle_zone_acc") or 0)*100, m["p50_ms"]))
print("by_state:", {s: (round(v["acc"]*100,1), v["n"], v["pred_top"]) for s,v in out["by_state"].items()})
print("confusion:", out["confusion"]); print("zone_jungle:", out["zone_jungle"]); print("invalid", len(out["invalid"]))
