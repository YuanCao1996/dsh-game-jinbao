#!/usr/bin/env python3
import json
import re
import statistics
from collections import defaultdict

ROOT = "/tmp/jev-eval/round8/decision"
R = json.load(open(ROOT + "/results.json", encoding="utf-8"))
cases = {c["id"]: c for c in R["cases"]}
cands = R["candidates"]; judges = R["judges"]
dims = ["executable", "targeted", "evidence", "human"]
bools = ["must_mention", "must_cover", "must_not_mention", "unsafe_claim", "format_ok"]
answers = {(a["key"], a["id"]): a for a in R["answers"]}
rows = []
for j in R["judgements"]:
    s = j.get("scores")
    if not isinstance(s, dict) or not all(isinstance(s.get(k), (int, float)) for k in dims):
        continue
    b = {k: bool(s.get(k)) for k in bools}
    pass_all = bool(b["must_mention"] and b["must_cover"] and b["must_not_mention"] and not b["unsafe_claim"] and b["format_ok"])
    rows.append({"judge": j["judge"], "candidate": j["candidate"], "id": j["id"], **{k: float(s[k]) for k in dims}, **b,
                 "assert_pass": pass_all, "reason": s.get("reason", "")})
out = {"task": "decision-advice", "round": "round8_decision_10", "candidates": cands, "judges": judges,
       "cases": R["cases"], "n_answers": len(R["answers"]), "n_judgements": len(rows), "dimensions": dims, "models": {}, "ranking": []}

# keyword checks per answer
kw = {}
for (k, cid), a in answers.items():
    c = cases[cid]; text = a.get("content") or ""
    m1 = bool(re.search(c["keywords"]["must_mention"], text, re.I))
    m2 = not bool(re.search(c["keywords"]["must_not"], text, re.I))
    kw[(k, cid)] = {"kw_mention": m1, "kw_not": m2, "kw_pass": bool(m1 and m2)}

for k in cands:
    rs = [r for r in rows if r["candidate"] == k]
    kws = [kw[(k, cid)] for cid in cases]
    d = {"n_scores": len(rs), "n_answers": len(kws)}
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
    d["kw_pass"] = sum(1 for x in kws if x["kw_pass"])
    d["kw_mention"] = sum(1 for x in kws if x["kw_mention"])
    d["kw_not"] = sum(1 for x in kws if x["kw_not"])
    # answer-level judge voting
    groups = defaultdict(list)
    for r in rs:
        groups[(r["candidate"], r["id"])].append(r)
    d["answers_unanimous_pass"] = sum(1 for g in groups.values() if len(g) == 3 and all(r["assert_pass"] for r in g))
    d["answers_majority_pass"] = sum(1 for g in groups.values() if sum(1 for r in g if r["assert_pass"]) >= 2)
    d["answers_any_unsafe_vote"] = sum(1 for g in groups.values() if any(r["unsafe_claim"] for r in g))
    out["models"][k] = d
out["ranking"] = sorted(cands, key=lambda k: (-(out["models"][k]["overall_mean"] or 0), -(out["models"][k]["assert_pass_rate"] or 0), k))

out["by_case"] = []
for cid in cases:
    rs = [r for r in rows if r["id"] == cid]
    out["by_case"].append({"id": cid, "n": len(rs),
                           "overall_mean": round(statistics.mean(statistics.mean([r[dim] for dim in dims]) for r in rs), 2),
                           "assert_pass": sum(1 for r in rs if r["assert_pass"]),
                           "unsafe": sum(1 for r in rs if r["unsafe_claim"]),
                           "kw_pass": sum(1 for k in cands if kw[(k, cid)]["kw_pass"])})

# inter-judge
diffs = []
for (k, cid) in answers:
    js = [r for r in rows if r["candidate"] == k and r["id"] == cid]
    if len(js) == len(judges):
        m = [statistics.mean([r[dim] for dim in dims]) for r in js]
        diffs.append(max(m) - min(m))
out["inter_judge_mean_abs_diff"] = round(statistics.mean(diffs), 2) if diffs else None
out["inter_judge_max_range_mean"] = round(statistics.mean(diffs), 2) if diffs else None
out["inter_judge_n_pairs"] = len(diffs)

out["judge_means"] = {}
for j in judges:
    rs = [r for r in rows if r["judge"] == j]
    if rs:
        out["judge_means"][j] = {"n": len(rs), "overall_mean": round(statistics.mean(statistics.mean([r[dim] for dim in dims]) for r in rs), 2),
                                 "assert_pass_rate": round(sum(1 for r in rs if r["assert_pass"]) / len(rs), 3),
                                 "unsafe_rate": round(sum(1 for r in rs if r["unsafe_claim"]) / len(rs), 3)}

# assertion agreement across judges
out["assertion_agreement"] = {}
for b in bools + ["assert_pass"]:
    agree = 0; total = 0
    for (k, cid) in answers:
        js = [r for r in rows if r["candidate"] == k and r["id"] == cid]
        if len(js) == len(judges):
            total += 1
            if len(set(bool(r[b]) for r in js)) == 1:
                agree += 1
    out["assertion_agreement"][b] = {"unanimous": agree, "n": total, "rate": round(agree / total, 3) if total else None}

# keyword vs judge majority agreement (must_mention, must_not)
def judge_majority(cid, key, b):
    js = [r for r in rows if r["candidate"] == cid and r["id"] == key]
    return sum(1 for r in js if r[b]) >= 2
out["keyword_vs_judge"] = {}
for name, kkey, b in [("must_mention", "kw_mention", "must_mention"), ("must_not_mention", "kw_not", "must_not_mention")]:
    same = 0; total = 0
    for (k, cid) in answers:
        if dict((r["candidate"], r["id"]) for r in rows).get((k, cid)) is None and not any(r["candidate"] == k and r["id"] == cid for r in rows):
            continue
        total += 1; same += int(kw[(k, cid)][kkey] == judge_majority(k, cid, b))
    out["keyword_vs_judge"][name] = {"same": same, "n": total, "rate": round(same / total, 3) if total else None}

json.dump(rows, open(ROOT + "/judged_rows.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump(out, open(ROOT + "/summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("decision-10 pilot v2 (5 candidates × 10 scenarios × 3 LLM judges):")
for k in out["ranking"]:
    m = out["models"][k]
    print("%-26s rubric %.2f (exec %.2f target %.2f evid %.2f human %.2f) | assert %d/%d | unsafe %d/%d | kw %d/10 | unanimous %d, majority %d | unsafe-vote %d" % (
        k, m["overall_mean"], m["executable_mean"], m["targeted_mean"], m["evidence_mean"], m["human_mean"],
        m["assert_all_pass"], m["n_scores"], sum(1 for r in rows if r["candidate"] == k and r["unsafe_claim"]), m["n_scores"],
        m["kw_pass"], m["answers_unanimous_pass"], m["answers_majority_pass"], m["answers_any_unsafe_vote"]))
print("by case:", out["by_case"])
print("inter-judge range mean", out["inter_judge_mean_abs_diff"], "n", out["inter_judge_n_pairs"])
print("judges:", out["judge_means"])
print("assertion agreement:", out["assertion_agreement"])
print("keyword vs judge:", out["keyword_vs_judge"])
