#!/usr/bin/env python3
# Label-audit finalization for Round 6:
# - Remove 3 LoL PC frames that are not jungle (they are skirmishes/death) and 2 ambiguous
#   WZ river frames.  LoL PC current source is ARAM/Arena-like, which has no classic jungle.
# - Reclassify 4 existing laning frames that are clearly neutral-camp clears as jungle:
#   wz_f124 (red buff), wz_f148 (blue buff), lolm_e610 (red buff), lolm_e544 (blue camp).
# No new model calls: re-score the existing Round-6 predictions against the audited labels.
import collections
import json
import os
import shutil

ROOT = r"D:\work\DSH\.tmp\jev-eval\round6"
OUT = os.path.join(ROOT, "final")
os.makedirs(OUT, exist_ok=True)
R = json.load(open(os.path.join(ROOT, "results.json"), encoding="utf-8"))
MAN = json.load(open(os.path.join(ROOT, "manifest.json"), encoding="utf-8"))
DROP = {"lol_jg01", "lol_jg02", "lol_jg03", "wz_f097", "wz_f120"}
RELABEL = {"wz_f124": "jungle", "wz_f148": "jungle", "lolm_e610": "jungle", "lolm_e544": "jungle"}
man = []
for m in MAN:
    if m["id"] in DROP:
        continue
    mm = dict(m)
    if m["id"] in RELABEL:
        old = mm["label"]
        mm["label"] = "jungle"
        mm["label_audit"] = "R6 audit: %s -> jungle (neutral camp clear visible)" % old
        mm["note"] = (mm.get("note", "") + " [R6 label audit: relabeled from %s to jungle]" % old).strip()
    man.append(mm)
final_ids = {m["id"] for m in man}
recs = []
for r in R["records"]:
    if r.get("kind") != "call":
        continue
    if r["id"] not in final_ids:
        continue
    rr = dict(r)
    mm = next(m for m in man if m["id"] == r["id"])
    rr["label"] = mm["label"]
    rr["correct"] = bool(rr.get("pred") == mm["label"])
    recs.append(rr)
# preserve warmup records too (not scored), filtered to final ids
warm = [r for r in R["records"] if r.get("kind") == "warmup" and r.get("id") in final_ids]
R2 = dict(R)
R2["records"] = warm + recs
R2["label_audit"] = {
    "dropped": sorted(DROP),
    "relabeled": RELABEL,
    "note": "R6 label audit after first pass: LoL PC source is ARAM/Arena-like (no classic jungle); 3 attempted LoL jungle frames were actually skirmish/death and were removed. 2 ambiguous WZ river frames removed. 4 laning frames clearly showing neutral-camp clears were reclassified as jungle. Predictions unchanged; correctness re-scored.",
}
json.dump(man, open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(R2, open(os.path.join(OUT, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("frames", len(man), "calls", len(recs), "by game", collections.Counter(m["game"] for m in man), "labels", collections.Counter(m["label"] for m in man))
