#!/usr/bin/env python3
# Analyze Round-6 state v2 (154 frames, +jungle, high-res light redaction).
import collections
import datetime
import json
import math
import statistics

ROOT = r"D:\work\DSH\.tmp\jev-eval\round6\final"
R = json.load(open(ROOT + "/results.json", encoding="utf-8"))
MAN = json.load(open(ROOT + "/manifest.json", encoding="utf-8"))
R4 = json.load(open(r"D:\work\DSH\deliverables\flash-luna-game-understanding-eval-2026-12-25\raw\round4_results.json", encoding="utf-8"))
R4MAN = json.load(open(r"D:\work\DSH\deliverables\flash-luna-game-understanding-eval-2026-12-25\round4-dataset-manifest.json", encoding="utf-8"))
GAMES = ["lol", "lolm", "wzry", "jcc", "jcca"]
STATES = ["lobby", "ready", "champ_select", "loading", "laning", "jungle", "teamfight", "shop", "dead", "augment", "carousel", "preparation", "combat", "ended"]
KEYS = list(R["models"])
R4_KEYS = [k for k in KEYS if k in R4.get("models", {})]


def pct(a, q):
    return a[min(len(a) - 1, int(math.ceil(len(a) * q)) - 1)] if a else None


def conf_ece(conf):
    bins = [(0, .6), (.6, .8), (.8, .9), (.9, .98), (.98, 1.01)]
    ece = 0.0
    for lo, hi in bins:
        b = [(c, o) for c, o in conf if lo <= c < hi]
        if b:
            ece += len(b) / len(conf) * abs(statistics.mean(c for c, o in b) - sum(o for c, o in b) / len(b))
    return round(ece, 4)


def summarize(rs):
    n = len(rs)
    ok = sum(1 for r in rs if r.get("correct"))
    per_game, per_state = {}, {}
    for g in GAMES:
        s = [r for r in rs if r.get("game") == g]
        if s:
            per_game[g] = {"n": len(s), "ok": sum(1 for r in s if r.get("correct")), "acc": round(sum(1 for r in s if r.get("correct")) / len(s), 4)}
    for st in STATES:
        s = [r for r in rs if r.get("label") == st]
        if s:
            per_state[st] = {"n": len(s), "ok": sum(1 for r in s if r.get("correct")), "acc": round(sum(1 for r in s if r.get("correct")) / len(s), 4)}
    lat = sorted(r["ms"] for r in rs if r.get("http_status") == 200 and isinstance(r.get("ms"), (int, float)))
    cost = sum(r.get("computed_list_cost_usd") or 0 for r in rs)
    byid = collections.defaultdict(dict)
    for r in rs:
        byid[r["id"]][r["pass"]] = r
    agree = sum(1 for v in byid.values() if len(v) == 2 and v[1].get("pred") == v[2].get("pred"))
    both = sum(1 for v in byid.values() if len(v) == 2 and v[1].get("correct") and v[2].get("correct"))
    one = sum(1 for v in byid.values() if len(v) == 2 and bool(v[1].get("correct")) ^ bool(v[2].get("correct")))
    none = sum(1 for v in byid.values() if len(v) == 2 and not v[1].get("correct") and not v[2].get("correct"))
    cm = collections.Counter((r.get("label"), r.get("pred")) for r in rs if not r.get("correct"))
    conf = [(r.get("confidence"), bool(r.get("correct"))) for r in rs if isinstance(r.get("confidence"), (int, float))]
    return {
        "n": n, "ok": ok, "acc": round(ok / n, 4) if n else None,
        "macro_endpoint_acc": round(statistics.mean(x["acc"] for x in per_game.values()), 4) if per_game else None,
        "per_game": per_game, "per_state": per_state,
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
        "pass_agree": agree, "both_correct": both, "one_correct": one, "none_correct": none,
        "conf_mean": round(statistics.mean(c for c, o in conf), 3) if conf else None,
        "wrong_conf_mean": round(statistics.mean(c for c, o in conf if not o), 3) if any(not o for c, o in conf) else None,
        "ece5": conf_ece(conf) if conf else None,
        "conf89_error": sum(1 for c, o in conf if c >= 0.9 and not o),
        "confusion": [{"gold": g, "pred": p, "n": c} for (g, p), c in cm.most_common(20)],
    }


def main():
    rows = [r for r in R["records"] if r.get("kind") == "call"]
    r4rows = [r for r in R4["records"] if r.get("kind") == "call" and r["key"] in R4_KEYS]
    M = {k: summarize([r for r in rows if r["key"] == k]) for k in KEYS}
    ranked = sorted(KEYS, key=lambda k: (-M[k]["acc"], -M[k]["macro_endpoint_acc"], k))
    for i, k in enumerate(ranked, 1):
        M[k]["rank_acc"] = i
    ranked_macro = sorted(KEYS, key=lambda k: (-M[k]["macro_endpoint_acc"], -M[k]["acc"], k))
    for i, k in enumerate(ranked_macro, 1):
        M[k]["rank_macro"] = i
    # per game best / per state best
    best_by_game = {g: sorted(KEYS, key=lambda k: (-(M[k]["per_game"].get(g, {}).get("acc", -1)), k)) for g in GAMES}
    best_by_state = {}
    for st in STATES:
        sub = [(k, M[k]["per_state"].get(st, {}).get("acc", -1)) for k in KEYS if st in M[k]["per_state"]]
        if sub:
            best_by_state[st] = sorted(sub, key=lambda kv: (-kv[1], kv[0]))
    # coverage
    coverage = {g: {st: sum(1 for m in MAN if m["game"] == g and m["label"] == st) for st in STATES} for g in GAMES}
    # hard images
    by_img = collections.defaultdict(lambda: {"n": 0, "ok": 0, "preds": []})
    for r in rows:
        d = by_img[r["id"]]; d["n"] += 1; d["ok"] += int(bool(r["correct"])); d["preds"].append(r.get("pred"))
    meta = {m["id"]: m for m in MAN}
    hard = []
    for iid, d in by_img.items():
        m = meta.get(iid, {})
        hard.append({"id": iid, "label": m.get("label"), "game": m.get("game"), "n": d["n"], "ok": d["ok"],
                     "acc": round(d["ok"] / d["n"], 4) if d["n"] else None,
                     "pred_counts": dict(collections.Counter(str(p) for p in d["preds"]))})
    hard.sort(key=lambda x: (x["acc"] if x["acc"] is not None else 1, -x["n"], x["id"]))
    # common 145 comparison with R4
    common = [m["id"] for m in MAN if any(x["id"] == m["id"] for x in R4MAN) and not m.get("label_audit")]
    common_set = set(common)
    r6_common = [r for r in rows if r["id"] in common_set]
    r4_common = [r for r in r4rows if r["id"] in common_set]
    common_by_model = {}
    for k in KEYS:
        a = [r for r in r4_common if r["key"] == k]; b = [r for r in r6_common if r["key"] == k]
        common_by_model[k] = {
            "r4_acc": round(sum(1 for r in a if r["correct"]) / len(a), 4) if a else None,
            "r6_acc": round(sum(1 for r in b if r["correct"]) / len(b), 4) if b else None,
            "r4_macro": None, "r6_macro": None,
        }
    # new frames (cs05 + 8 jungle)
    new_ids = [m["id"] for m in MAN if m["id"] not in {x["id"] for x in R4MAN}]
    new_rows = [r for r in rows if r["id"] in new_ids]
    new_by_model = {k: {"n": len([r for r in new_rows if r["key"] == k]),
                        "ok": sum(1 for r in new_rows if r["key"] == k and r["correct"]),
                        "acc": round(sum(1 for r in new_rows if r["key"] == k and r["correct"]) / max(1, len([r for r in new_rows if r["key"] == k])), 4)}
                   for k in KEYS}
    jungle_rows = [r for r in rows if r["label"] == "jungle"]
    jungle_by_model = {k: {"n": len([r for r in jungle_rows if r["key"] == k]),
                           "ok": sum(1 for r in jungle_rows if r["key"] == k and r["correct"]),
                           "acc": round(sum(1 for r in jungle_rows if r["key"] == k and r["correct"]) / max(1, len([r for r in jungle_rows if r["key"] == k])), 4)}
                      for k in KEYS}
    out = {
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "round": "round6_state_v2",
        "label_audit": R.get("label_audit"), "dataset": {"frames": len(MAN), "passes": 2, "calls_per_model": 2 * len(MAN),
                    "games": dict(collections.Counter(m["game"] for m in MAN)),
                    "labels": dict(collections.Counter(m["label"] for m in MAN)),
                    "coverage": coverage,
                    "new_frames": new_ids,
                    "image_width": 1024,
                    "redaction": "light Gaussian blur on old PII zones; no block mosaic",
                    "note": "149 frames = 145 R3 high-res originals + 1 new ARAM champ_select + 3 new jungle frames (lolm 2, wzry 1), with 4 existing laning frames reclassified as jungle after audit; 5 invalid/ambiguous jungle candidates removed. LoL PC current source is ARAM/Arena-like (no classic jungle). Legacy heavy-mosaic lol_cs03/cs04 removed; prompt adds jungle to MOBA."},
        "execution": R.get("execution"),
        "models": M,
        "ranking_acc": ranked,
        "ranking_macro": ranked_macro,
        "best_by_game": best_by_game,
        "best_by_state": best_by_state,
        "hard_images": hard[:40],
        "common_excl_relabel_with_r4": {"n_frames": len(common), "by_model": common_by_model},
        "new_frames_results": {"ids": new_ids, "by_model": new_by_model},
        "jungle_results": {"ids": [m["id"] for m in MAN if m["label"] == "jungle"], "by_model": jungle_by_model,
                           "pooled": {"n": len(jungle_rows), "ok": sum(1 for r in jungle_rows if r["correct"]), "acc": round(sum(1 for r in jungle_rows if r["correct"]) / len(jungle_rows), 4)}},
        "model_configs": R.get("models"),
    }
    json.dump(out, open(ROOT + "/summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE summary.json")
    print("\nOVERALL")
    for k in ranked:
        m = M[k]
        print("%-26s %6.1f%% (%d/%d) | macro %5.1f%% | %s | p50/p90/p95 %d/%d/%d | $%.4f/1k" % (
            k, 100 * m["acc"], m["ok"], m["n"], 100 * m["macro_endpoint_acc"],
            " ".join("%s %.1f" % (g, 100 * m["per_game"][g]["acc"]) for g in GAMES),
            m["p50_ms"], m["p90_ms"], m["p95_ms"], m["cost_per_1k"]))
    print("\nSTATES")
    for st in STATES:
        sub = [(k, M[k]["per_state"].get(st, {}).get("acc", -1)) for k in KEYS if st in M[k]["per_state"]]
        if sub:
            n = M[KEYS[0]]["per_state"][st]["n"]
            print("%-14s n=%3d  best %s %.1f%% | %s" % (st, n, best_by_state[st][0][0], 100 * best_by_state[st][0][1],
                  " ".join("%s %.0f" % (k.split('-')[0], 100 * v) for k, v in sub)))
    print("\nJUNGLE", out["jungle_results"]["pooled"])
    for k in KEYS:
        print(" ", k, out["jungle_results"]["by_model"][k])
    print("\nNEW FRAMES", out["new_frames_results"]["ids"])
    for k in KEYS:
        print(" ", k, out["new_frames_results"]["by_model"][k])
    print("\nCOMMON (excl relabel) R4->R6")
    for k in KEYS:
        v = common_by_model[k]
        print(" ", k, v["r4_acc"], "->", v["r6_acc"])
    print("\nHARD")
    for h in hard[:15]:
        print(h)


if __name__ == "__main__":
    main()
