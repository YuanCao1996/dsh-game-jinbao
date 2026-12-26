#!/usr/bin/env python3
"""Recalculate R6/R7 state baselines after the 2026-12-26 label correction.

Two LOLM frames (lolm_e315, lolm_e434) were mislabelled ``jungle`` in Round 6.
They show the player walking out after respawn, not attacking a jungle monster.
The correction follows the agreed definition: 刷野 = 英雄在普通峡谷模式的野区攻击野怪.

This script:
  1. updates the labels in the raw result records and dataset manifests;
  2. re-scores existing predictions (no new model calls);
  3. recomputes the full state summaries (per-state, per-game, ranking,
     hard images, new frames, jungle slice, confusion/calibration, etc.).

Usage (from repo root):
  py -3.12 docs/benchmarks/tools/recalc_state_correction_20261226.py --check
  py -3.12 docs/benchmarks/tools/recalc_state_correction_20261226.py --apply

--check recomputes the current raw files and compares with the current summary
without changing anything (useful to confirm the analysis code reproduces the
published baseline). --apply performs the label correction and writes files.
"""
import argparse
import collections
import datetime
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(os.path.dirname(HERE))
BENCH = os.path.join(DOCS, "benchmarks")

GAMES = ["lol", "lolm", "wzry", "jcc", "jcca"]
STATES = ["lobby", "ready", "champ_select", "loading", "laning", "jungle",
          "teamfight", "shop", "dead", "augment", "carousel", "preparation",
          "combat", "ended"]

CORRECTIONS = {"lolm_e315": "laning", "lolm_e434": "laning"}
CORRECTION_TIME = "2026-12-26 21:35 CST"
CORRECTION_NOTE = (
    "2026-12-26 复核更正：lolm_e315 / lolm_e434 画面为复活出门，并非在野区攻击野怪；"
    "由 jungle 改回 laning（按「刷野 = 英雄在普通峡谷模式的野区攻击野怪」口径）。"
    "预测不变，correctness 与汇总指标全部重算。修正后 jungle 5 帧（王者 3、LOLM 2），laning 15 帧。"
)

ROUNDS = [
    {
        "dir": "round6-state-v2-2026-12-26",
        "raw": "raw/round6_results.json",
        "manifest": "round6-dataset-manifest.json",
        "summary": "round6-summary.json",
        "tag": "R6",
        "note": (
            "149 frames = 145 R3 high-res originals + 1 new ARAM champ_select + 3 new R6 frames "
            "(wzry jungle 1; LOLM 2 respawn walk-out frames, corrected to laning on 2026-12-26), "
            "with 4 existing laning frames reclassified as jungle after audit; 5 invalid/ambiguous "
            "jungle candidates removed. Final jungle 5 (wzry 3, lolm 2), laning 15. LoL PC current "
            "source is ARAM/Arena-like (no classic jungle). Legacy heavy-mosaic lol_cs03/cs04 "
            "removed; prompt adds jungle to MOBA."
        ),
    },
    {
        "dir": "round7-multi-scenario-2026-12-26",
        "raw": "raw/round7_state_results.json",
        "manifest": "round7-state-manifest.json",
        "summary": "round7-state-summary.json",
        "tag": "R7",
        "note": (
            "148 frames = 145 R3 high-res originals + 3 new R6 frames (wzry jungle 1; LOLM 2 "
            "respawn walk-out frames, corrected to laning on 2026-12-26), with 4 existing laning "
            "frames reclassified as jungle after audit; 5 invalid/ambiguous jungle candidates and "
            "1 duplicate champ_select frame (lol_cs05 = lol_cs02) removed. Final jungle 5 "
            "(wzry 3, lolm 2), laning 15. LoL PC current source is ARAM/Arena-like (no classic "
            "jungle). Legacy heavy-mosaic lol_cs03/cs04 removed; prompt adds jungle to MOBA."
        ),
    },
]


def pct(a, q):
    return a[min(len(a) - 1, int(math.ceil(len(a) * q)) - 1)] if a else None


def conf_ece(conf):
    bins = [(0, .6), (.6, .8), (.8, .9), (.9, .98), (.98, 1.01)]
    ece = 0.0
    for lo, hi in bins:
        b = [(c, o) for c, o in conf if lo <= c < hi]
        if b:
            ece += len(b) / len(conf) * abs(
                statistics.mean(c for c, o in b) - sum(o for c, o in b) / len(b))
    return round(ece, 4)


def summarize(rs):
    n = len(rs)
    ok = sum(1 for r in rs if r.get("correct"))
    per_game, per_state = {}, {}
    for g in GAMES:
        s = [r for r in rs if r.get("game") == g]
        if s:
            per_game[g] = {
                "n": len(s),
                "ok": sum(1 for r in s if r.get("correct")),
                "acc": round(sum(1 for r in s if r.get("correct")) / len(s), 4),
            }
    for st in STATES:
        s = [r for r in rs if r.get("label") == st]
        if s:
            per_state[st] = {
                "n": len(s),
                "ok": sum(1 for r in s if r.get("correct")),
                "acc": round(sum(1 for r in s if r.get("correct")) / len(s), 4),
            }
    lat = sorted(r["ms"] for r in rs
                 if r.get("http_status") == 200 and isinstance(r.get("ms"), (int, float)))
    cost = sum(r.get("computed_list_cost_usd") or 0 for r in rs)
    byid = collections.defaultdict(dict)
    for r in rs:
        byid[r["id"]][r["pass"]] = r
    agree = sum(1 for v in byid.values()
                if len(v) == 2 and v[1].get("pred") == v[2].get("pred"))
    both = sum(1 for v in byid.values()
               if len(v) == 2 and v[1].get("correct") and v[2].get("correct"))
    one = sum(1 for v in byid.values()
              if len(v) == 2 and bool(v[1].get("correct")) ^ bool(v[2].get("correct")))
    none = sum(1 for v in byid.values()
               if len(v) == 2 and not v[1].get("correct") and not v[2].get("correct"))
    cm = collections.Counter((r.get("label"), r.get("pred")) for r in rs if not r.get("correct"))
    conf = [(r.get("confidence"), bool(r.get("correct"))) for r in rs
            if isinstance(r.get("confidence"), (int, float))]
    return {
        "n": n,
        "ok": ok,
        "acc": round(ok / n, 4) if n else None,
        "macro_endpoint_acc": (
            round(statistics.mean(x["acc"] for x in per_game.values()), 4) if per_game else None),
        "per_game": per_game,
        "per_state": per_state,
        "p50_ms": round(statistics.median(lat)) if lat else None,
        "p90_ms": round(pct(lat, .90)) if lat else None,
        "p95_ms": round(pct(lat, .95)) if lat else None,
        "mean_ms": round(statistics.mean(lat)) if lat else None,
        "max_ms": round(max(lat)) if lat else None,
        "cost_total_usd": round(cost, 6),
        "cost_per_1k": round(cost / n * 1000 * 2, 4) if n else None,
        "cost_per_correct": round(cost / ok, 8) if ok else None,
        "avg_in_tokens": round(statistics.mean(r.get("prompt_tokens") or 0 for r in rs), 1),
        "avg_out_tokens": round(statistics.mean(r.get("completion_tokens") or 0 for r in rs), 1),
        "invalid_json": sum(1 for r in rs if not r.get("valid_json")),
        "http_errors": sum(1 for r in rs if r.get("http_status") != 200 or r.get("error")),
        "pass_agree": agree,
        "both_correct": both,
        "one_correct": one,
        "none_correct": none,
        "conf_mean": round(statistics.mean(c for c, o in conf), 3) if conf else None,
        "wrong_conf_mean": (
            round(statistics.mean(c for c, o in conf if not o), 3)
            if any(not o for c, o in conf) else None),
        "ece5": conf_ece(conf) if conf else None,
        "conf89_error": sum(1 for c, o in conf if c >= 0.9 and not o),
        "confusion": [
            {"gold": g, "pred": p, "n": c} for (g, p), c in cm.most_common(20)],
    }


def compute(R, MAN, R4, R4MAN, round_cfg, old_summary):
    KEYS = list(R["models"])
    R4_KEYS = [k for k in KEYS if k in R4.get("models", {})]
    rows = [r for r in R["records"] if r.get("kind") == "call"]
    r4rows = [r for r in R4["records"] if r.get("kind") == "call" and r["key"] in R4_KEYS]
    M = {k: summarize([r for r in rows if r["key"] == k]) for k in KEYS}
    ranked = sorted(KEYS, key=lambda k: (-M[k]["acc"], -M[k]["macro_endpoint_acc"], k))
    for i, k in enumerate(ranked, 1):
        M[k]["rank_acc"] = i
    ranked_macro = sorted(KEYS, key=lambda k: (-M[k]["macro_endpoint_acc"], -M[k]["acc"], k))
    for i, k in enumerate(ranked_macro, 1):
        M[k]["rank_macro"] = i
    best_by_game = {
        g: sorted(KEYS, key=lambda k: (-(M[k]["per_game"].get(g, {}).get("acc", -1)), k))
        for g in GAMES}
    best_by_state = {}
    for st in STATES:
        sub = [(k, M[k]["per_state"].get(st, {}).get("acc", -1))
               for k in KEYS if st in M[k]["per_state"]]
        if sub:
            best_by_state[st] = [list(x) for x in sorted(sub, key=lambda kv: (-kv[1], kv[0]))]
    coverage = {
        g: {st: sum(1 for m in MAN if m["game"] == g and m["label"] == st) for st in STATES}
        for g in GAMES}
    by_img = collections.defaultdict(lambda: {"n": 0, "ok": 0, "preds": []})
    for r in rows:
        d = by_img[r["id"]]
        d["n"] += 1
        d["ok"] += int(bool(r["correct"]))
        d["preds"].append(r.get("pred"))
    meta = {m["id"]: m for m in MAN}
    hard = []
    for iid, d in by_img.items():
        m = meta.get(iid, {})
        hard.append({
            "id": iid, "label": m.get("label"), "game": m.get("game"),
            "n": d["n"], "ok": d["ok"],
            "acc": round(d["ok"] / d["n"], 4) if d["n"] else None,
            "pred_counts": dict(collections.Counter(str(p) for p in d["preds"])),
        })
    hard.sort(key=lambda x: (x["acc"] if x["acc"] is not None else 1, -x["n"], x["id"]))
    common = [m["id"] for m in MAN
              if any(x["id"] == m["id"] for x in R4MAN) and not m.get("label_audit")]
    common_set = set(common)
    rc = [r for r in rows if r["id"] in common_set]
    r4c = [r for r in r4rows if r["id"] in common_set]
    common_by_model = {}
    for k in KEYS:
        a = [r for r in r4c if r["key"] == k]
        b = [r for r in rc if r["key"] == k]
        common_by_model[k] = {
            "r4_acc": round(sum(1 for r in a if r["correct"]) / len(a), 4) if a else None,
            "r6_acc": round(sum(1 for r in b if r["correct"]) / len(b), 4) if b else None,
            "r4_macro": None, "r6_macro": None,
        }
    new_ids = [m["id"] for m in MAN if m["id"] not in {x["id"] for x in R4MAN}]
    new_rows = [r for r in rows if r["id"] in new_ids]
    new_by_model = {}
    for k in KEYS:
        s = [r for r in new_rows if r["key"] == k]
        new_by_model[k] = {
            "n": len(s),
            "ok": sum(1 for r in s if r["correct"]),
            "acc": round(sum(1 for r in s if r["correct"]) / max(1, len(s)), 4),
        }
    jr = [r for r in rows if r.get("label") == "jungle"]
    jungle_by_model = {}
    for k in KEYS:
        s = [r for r in jr if r["key"] == k]
        jungle_by_model[k] = {
            "n": len(s),
            "ok": sum(1 for r in s if r["correct"]),
            "acc": round(sum(1 for r in s if r["correct"]) / max(1, len(s)), 4),
        }
    out = dict(old_summary)
    out["created_utc"] = (
        datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        .replace("+00:00", "Z"))
    out["round"] = old_summary.get("round")
    out["label_audit"] = R.get("label_audit")
    out["models"] = M
    out["ranking_acc"] = ranked
    out["ranking_macro"] = ranked_macro
    out["best_by_game"] = best_by_game
    out["best_by_state"] = best_by_state
    out["hard_images"] = hard[:40]
    out["common_excl_relabel_with_r4"] = {"n_frames": len(common), "by_model": common_by_model}
    out["new_frames_results"] = {"ids": new_ids, "by_model": new_by_model}
    out["jungle_results"] = {
        "ids": [m["id"] for m in MAN if m["label"] == "jungle"],
        "by_model": jungle_by_model,
        "pooled": {
            "n": len(jr),
            "ok": sum(1 for r in jr if r["correct"]),
            "acc": round(sum(1 for r in jr if r["correct"]) / len(jr), 4) if jr else None,
        },
    }
    out["model_configs"] = R.get("models")
    out["dataset"] = dict(old_summary["dataset"])
    out["dataset"].update({
        "frames": len(MAN),
        "passes": 2,
        "calls_per_model": 2 * len(MAN),
        "games": dict(collections.Counter(m["game"] for m in MAN)),
        "labels": dict(collections.Counter(m["label"] for m in MAN)),
        "coverage": coverage,
        "new_frames": new_ids,
    })
    out["dataset"]["note"] = round_cfg["note"]
    return out


def load_round(cfg):
    root = os.path.join(BENCH, cfg["dir"])
    R = json.load(open(os.path.join(root, cfg["raw"]), encoding="utf-8"))
    MAN = json.load(open(os.path.join(root, cfg["manifest"]), encoding="utf-8"))
    old = json.load(open(os.path.join(root, cfg["summary"]), encoding="utf-8"))
    return root, R, MAN, old


def load_r4():
    r4 = os.path.join(BENCH, "round4-flash-luna-2026-12-25")
    R4 = json.load(open(os.path.join(r4, "raw", "round4_results.json"), encoding="utf-8"))
    R4MAN = json.load(open(os.path.join(r4, "round4-dataset-manifest.json"), encoding="utf-8"))
    return R4, R4MAN


def diff_summaries(a, b, path=""):
    """Return paths/values that differ, ignoring volatile timestamps."""
    diffs = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k in ("created_utc", "timestamp"):
                continue
            if k not in a or k not in b:
                diffs.append((path + "/" + k, "missing", k in a, k in b))
            else:
                diffs.extend(diff_summaries(a[k], b[k], path + "/" + k))
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            diffs.append((path + "/len", a[:1], len(a), len(b)))
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                diffs.extend(diff_summaries(x, y, path + f"/{i}"))
    else:
        if a != b:
            diffs.append((path, a, b))
    return diffs


def apply_corrections(R, MAN):
    """Idempotently relabel the two LOLM frames in raw records + manifest."""
    notes = {}
    for m in MAN:
        iid = m.get("id")
        if iid in CORRECTIONS:
            if m.get("label") != CORRECTIONS[iid]:
                m["label"] = CORRECTIONS[iid]
            m["label_audit"] = (
                "2026-12-26 correction: jungle -> laning "
                "(respawn walk-out from base; no jungle monster attack)")
            m["label_corrected_from"] = "jungle"
            base_note = m.get("note", "")
            marker = "[2026-12-26 correction:"
            if marker not in base_note:
                # Drop the original mistaken descriptor from the quoted note.
                base_note = base_note.replace("blue-side jungle camp [round6]", "respawn walk-out from base")
                base_note = base_note.replace("; jungle camp [round6]", "; respawn walk-out from base")
                base_note = base_note.replace(" jungle camp [round6]", " respawn walk-out from base")
                m["note"] = base_note + (
                    " [2026-12-26 correction: jungle → laning；复活出门，不是刷野]")
            notes[iid] = m["note"]
    ra = R.setdefault("label_audit", {})
    if "corrected" not in ra:
        ra["corrected"] = dict(CORRECTIONS)
        ra["correction_note"] = CORRECTION_NOTE
        ra["note"] = (ra.get("note", "") + " | " + CORRECTION_NOTE).strip()
    for r in R.get("records", []):
        iid = r.get("id")
        if iid in CORRECTIONS:
            r["label"] = CORRECTIONS[iid]
            r["correct"] = bool(r.get("pred") == r["label"])
            r["label_corrected_from"] = "jungle"
            if iid in notes:
                r["note"] = notes[iid]
    return R, MAN


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if not (args.apply or args.check):
        ap.error("choose --check or --apply")
    R4, R4MAN = load_r4()
    for cfg in ROUNDS:
        root, R, MAN, old = load_round(cfg)
        if args.check:
            # Recompute current raw files, without applying corrections; compare to
            # published summary to confirm the formula reproduces it exactly.
            new = compute(R, MAN, R4, R4MAN, cfg, old)
            diffs = diff_summaries(old, new)
            print(f"[check] {cfg['tag']} {cfg['dir']}: {len(diffs)} differing paths")
            for d in diffs[:20]:
                print("  ", d)
            continue
        R, MAN = apply_corrections(R, MAN)
        new = compute(R, MAN, R4, R4MAN, cfg, old)
        json.dump(R, open(os.path.join(root, cfg["raw"]), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        json.dump(MAN, open(os.path.join(root, cfg["manifest"]), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        json.dump(new, open(os.path.join(root, cfg["summary"]), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        print(f"[apply] {cfg['tag']} written")
        r = new["ranking_acc"]
        print("  ranking_acc:", ", ".join(
            f"{k} {new['models'][k]['acc'] * 100:.1f}% ({new['models'][k]['ok']}/{new['models'][k]['n']})"
            for k in r))
        print("  jungle pooled:", new["jungle_results"]["pooled"],
              "| laning:", new["models"][r[0]]["per_state"].get("laning"))
        print("  jungle ids:", new["jungle_results"]["ids"])


if __name__ == "__main__":
    main()
