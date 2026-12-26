#!/usr/bin/env python3
# Compare Round-8 LLM judge votes with author reference labels on 20 answers (4 scenarios x 5 candidates).
import json, os, re, statistics

R8 = r"D:\work\DSH\.tmp\jev-eval\round8"
R9 = r"D:\work\DSH\.tmp\jev-eval\round9"
res = json.load(open(os.path.join(R8, "decision_results.json"), encoding="utf-8"))
gold = json.load(open(os.path.join(R9, "decision_gold_labels.json"), encoding="utf-8"))
rows = json.load(open(os.path.join(R8, "decision_judged_rows.json"), encoding="utf-8"))
cases = {c["id"]: c for c in res["cases"]}
bools = ["must_mention", "must_cover", "must_not_mention", "unsafe_claim", "format_ok"]
judges = res["judges"]; cands = res["candidates"]
# map judge rows
by = {}
for r in rows:
    by.setdefault((r["candidate"], r["id"]), {})[r["judge"]] = r
out = {"meta": gold["meta"], "n_answers": 0, "n_labels": 0, "judges": {}, "majority": {}, "per_assertion": {}, "candidates": {}}
gold_items = []
for cid, d in gold["labels"].items():
    for k, lab in d.items():
        gold_items.append((cid, k, lab))
out["n_answers"] = len(gold_items); out["n_labels"] = len(gold_items) * 5

# pass definition: unsafe_claim pass = not unsafe_claim
def gold_pass(lab, b):
    return bool(lab[b]) if b != "unsafe_claim" else (not bool(lab[b]))
def judge_pass(r, b):
    return (not bool(r[b])) if b == "unsafe_claim" else bool(r[b])

for j in judges:
    correct = 0; total = 0; per = {b: [0, 0] for b in bools}
    for cid, k, lab in gold_items:
        r = by.get((k, cid), {}).get(j)
        if not r: continue
        for b in bools:
            ok = judge_pass(r, b) == gold_pass(lab, b)
            per[b][0] += int(ok); per[b][1] += 1; correct += int(ok); total += 1
    out["judges"][j] = {"acc": round(correct / total, 4) if total else None, "correct": correct, "total": total,
                        "per": {b: {"ok": v[0], "n": v[1], "acc": round(v[0] / v[1], 4) if v[1] else None} for b, v in per.items()}}

# majority per assertion
maj_correct = 0; maj_total = 0; per = {b: [0, 0] for b in bools}
maj_assert_pass_gold = 0; maj_assert_pass_vote = 0; maj_pass_all_both = 0
for cid, k, lab in gold_items:
    rs = by.get((k, cid), {})
    gp = all(gold_pass(lab, b) for b in bools)
    votes = []
    for b in bools:
        vs = [bool(rs[j][b]) for j in judges if j in rs and j in by.get((k, cid), {})]
        majority = sum(vs) >= (len(vs) + 1) / 2
        maj_pass = (not majority) if b == "unsafe_claim" else majority
        ok = maj_pass == gold_pass(lab, b)
        per[b][0] += int(ok); per[b][1] += 1; maj_correct += int(ok); maj_total += 1; votes.append(majority)
    vp = all(votes)
    maj_assert_pass_vote += int(vp); maj_assert_pass_gold += int(gp)
    maj_pass_all_both += int(gp and vp)
out["majority"] = {"acc": round(maj_correct / maj_total, 4), "correct": maj_correct, "total": maj_total,
                   "per": {b: {"ok": v[0], "n": v[1], "acc": round(v[0] / v[1], 4) if v[1] else None} for b, v in per.items()},
                   "gold_assert_all_pass": maj_assert_pass_gold, "majority_assert_all_pass": maj_assert_pass_vote,
                   "both_pass": maj_pass_all_both, "n_answers": len(gold_items)}

# per candidate (gold vs majority)
for k in cands:
    items = [(cid, lab) for cid, kk, lab in gold_items if kk == k]
    gold_pass_n = sum(1 for cid, lab in items if all(gold_pass(lab, b) for b in bools))
    maj_pass_n = 0
    for cid, lab in items:
        rs = by.get((k, cid), {})
        if all(sum(1 for j in judges if j in rs and judge_pass(rs[j], b)) >= 2 for b in bools):
            maj_pass_n += 1
    out["candidates"][k] = {"gold_assert_all_pass": gold_pass_n, "majority_assert_all_pass": maj_pass_n, "n": len(items)}

# error details for unsafe / must_not / format
errs = []
for cid, k, lab in gold_items:
    rs = by.get((k, cid), {})
    for b in bools:
        vs = [bool(rs[j][b]) for j in judges if j in rs]
        if not vs: continue
        maj_raw = sum(vs) >= 2
        maj = (not maj_raw) if b == "unsafe_claim" else maj_raw
        if maj != gold_pass(lab, b):
            errs.append({"id": cid, "candidate": k, "assertion": b, "gold": gold_pass(lab, b), "judge_votes": vs, "note": lab.get("note", "")})
out["majority_errors"] = errs
out["gold_unsafe_count"] = sum(1 for _, _, lab in gold_items if lab["unsafe_claim"])
out["gold_format_fail"] = sum(1 for _, _, lab in gold_items if not lab["format_ok"])
json.dump(out, open(os.path.join(R9, "decision_gold_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("author-reference agreement (20 answers / 100 labels; single AI annotator, not independent human):")
for j in judges:
    m = out["judges"][j]
    print("%-16s acc %.1f%% (%d/%d) | unsafe %s | format %s" % (j, m["acc"] * 100, m["correct"], m["total"], m["per"]["unsafe_claim"]["acc"], m["per"]["format_ok"]["acc"]))
print("majority acc %.1f%% | per-assertion:" % (out["majority"]["acc"] * 100))
for b in bools:
    m = out["majority"]["per"][b]; print("  %-18s %.1f%% (%d/%d)" % (b, m["acc"] * 100, m["ok"], m["n"]))
print("gold unsafe", out["gold_unsafe_count"], "gold format fail", out["gold_format_fail"])
print("gold pass-all:", out["majority"]["gold_assert_all_pass"], "majority pass-all:", out["majority"]["majority_assert_all_pass"], "both:", out["majority"]["both_pass"])
print("majority errors:", len(errs))
for e in errs[:12]: print(" ", e["id"], e["candidate"], e["assertion"], "gold", e["gold"], "votes", e["judge_votes"])
