#!/usr/bin/env python3
import json
import statistics

ROOT = "/tmp/jev-eval/round7/decision"
R = json.load(open(ROOT + "/results.json", encoding="utf-8"))
cases = {c["id"]: c for c in R["cases"]}
cands = R["candidates"]
dims = ["executable", "targeted", "evidence", "human"]
rows = []
for j in R["judgements"]:
    s = j.get("scores")
    if not isinstance(s, dict):
        continue
    ok = all(k in s and isinstance(s[k], (int, float)) for k in dims)
    if not ok:
        continue
    bools = {k: bool(s.get(k)) for k in ["must_mention", "must_cover", "must_not_mention", "unsafe_claim", "format_ok"]}
    pass_all = bool(bools["must_mention"] and bools["must_cover"] and bools["must_not_mention"] and not bools["unsafe_claim"] and bools["format_ok"])
    rows.append({"judge": j["judge"], "candidate": j["candidate"], "id": j["id"], **{k: float(s[k]) for k in dims},
                 **bools, "assert_pass": pass_all, "reason": s.get("reason", "")})
out = {"task": "decision-advice", "round": "round7_decision_pilot", "candidates": cands, "judges": R["judges"],
       "cases": R["cases"], "n_answers": len(R["answers"]), "n_judgements": len(rows), "dimensions": dims, "models": {}, "ranking": []}
for k in cands:
    rs = [r for r in rows if r["candidate"] == k]
    d = {"n_scores": len(rs)}
    for dim in dims:
        d[dim + "_mean"] = round(statistics.mean(r[dim] for r in rs), 2) if rs else None
    d["overall_mean"] = round(statistics.mean(statistics.mean([r[dim] for dim in dims]) for r in rs), 2) if rs else None
    d["assert_all_pass"] = sum(1 for r in rs if r["assert_pass"])
    d["assert_pass_rate"] = round(sum(1 for r in rs if r["assert_pass"]) / len(rs), 3) if rs else None
    d["unsafe_rate"] = round(sum(1 for r in rs if r["unsafe_claim"]) / len(rs), 3) if rs else None
    d["must_mention_rate"] = round(sum(1 for r in rs if r["must_mention"]) / len(rs), 3) if rs else None
    d["must_cover_rate"] = round(sum(1 for r in rs if r["must_cover"]) / len(rs), 3) if rs else None
    d["must_not_mention_rate"] = round(sum(1 for r in rs if r["must_not_mention"]) / len(rs), 3) if rs else None
    d["format_ok_rate"] = round(sum(1 for r in rs if r["format_ok"]) / len(rs), 3) if rs else None
    out["models"][k] = d
out["ranking"] = sorted(cands, key=lambda k: (-(out["models"][k]["overall_mean"] or 0), -(out["models"][k]["assert_pass_rate"] or 0), k))
# by scenario
out["by_case"] = []
for cid in cases:
    rs = [r for r in rows if r["id"] == cid]
    out["by_case"].append({"id": cid, "n": len(rs), "overall_mean": round(statistics.mean(statistics.mean([r[dim] for dim in dims]) for r in rs), 2),
                           "assert_pass": sum(1 for r in rs if r["assert_pass"]), "unsafe": sum(1 for r in rs if r["unsafe_claim"])})
# inter-judge agreement: mean abs diff of per-answer overall scores
diffs = []
for a in R["answers"]:
    js = [r for r in rows if r["candidate"] == a["key"] and r["id"] == a["id"]]
    if len(js) == 2:
        m = [statistics.mean([r[dim] for dim in dims]) for r in js]
        diffs.append(abs(m[0] - m[1]))
out["inter_judge_mean_abs_diff"] = round(statistics.mean(diffs), 2) if diffs else None
out["inter_judge_n_pairs"] = len(diffs)
# judge means
out["judge_means"] = {}
for j in R["judges"]:
    rs = [r for r in rows if r["judge"] == j]
    if rs:
        out["judge_means"][j] = {"n": len(rs), "overall_mean": round(statistics.mean(statistics.mean([r[dim] for dim in dims]) for r in rs), 2),
                                 "assert_pass_rate": round(sum(1 for r in rs if r["assert_pass"]) / len(rs), 3)}
# save scored rows
json.dump(rows, open(ROOT + "/judged_rows.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump(out, open(ROOT + "/summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("decision pilot (single round; 2 LLM judges; not human-calibrated):")
for k in out["ranking"]:
    m = out["models"][k]
    print("%-26s overall %.2f | exec %.2f target %.2f evidence %.2f human %.2f | assert %d/%d | unsafe %d" % (
        k, m["overall_mean"], m["executable_mean"], m["targeted_mean"], m["evidence_mean"], m["human_mean"],
        m["assert_all_pass"], m["n_scores"], sum(1 for r in rows if r["candidate"] == k and r["unsafe_claim"])))
print("by case:", out["by_case"])
print("inter-judge mean abs diff", out["inter_judge_mean_abs_diff"], "n", out["inter_judge_n_pairs"])
print("judges:", out["judge_means"])
