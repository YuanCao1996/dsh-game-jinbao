#!/usr/bin/env python3
# Round-6 dataset build: high-res (1024px) frames with light Gaussian-blur redaction,
# replace heavy-mosaic legacy LoL champ_select with a clean high-res frame, add jungle frames.
import glob
import json
import os
from PIL import Image, ImageFilter

BASE = r"D:\work\DSH\deliverables\flash-luna-game-understanding-eval-2026-12-25"
ROOT = r"D:\work\DSH\.tmp\jev-eval\round6"
IMGDIR = os.path.join(ROOT, "images")
os.makedirs(IMGDIR, exist_ok=True)

OLD = json.load(open(os.path.join(BASE, "round4-dataset-manifest.json"), encoding="utf-8"))
W = 1024
BLUR = 11  # light Gaussian blur radius at 1024px wide


def blur_boxes(im, boxes, radius=BLUR):
    w, h = im.size
    for (x1, y1, x2, y2) in boxes:
        px = (max(0, int(x1 * w)), max(0, int(y1 * h)), min(w, int(x2 * w)), min(h, int(y2 * h)))
        if px[2] - px[0] < 2 or px[3] - px[1] < 2:
            continue
        reg = im.crop(px).filter(ImageFilter.GaussianBlur(radius))
        im.paste(reg, (px[0], px[1]))
    return im


# Light masks: only where old R3 redaction was applied (or narrow PII zones), using Gaussian blur
# instead of block pixelation. Large UI panels are kept unless they contained names/chat.
LOLM = {
    "lobby": [(0.0, 0.0, 0.16, 0.11), (0.86, 0.0, 1.0, 0.38), (0.0, 0.78, 0.12, 0.92)],
    "ready": [(0.86, 0.0, 1.0, 0.38), (0.0, 0.0, 0.10, 0.09)],
    "select": [(0.0, 0.695, 1.0, 0.755), (0.0, 0.55, 0.055, 0.99), (0.945, 0.55, 1.0, 0.99)],
    "ended": [(0.03, 0.60, 0.97, 0.86)],
    "ended_sb": [(0.0, 0.085, 1.0, 0.90)],
    "laning": [], "teamfight": [], "augment": [], "loading": [], "dead": [],
}
WZ = {
    "lobby": [(0.0, 0.0, 0.18, 0.13)],
    "ready": [(0.07, 0.39, 0.37, 0.50), (0.62, 0.39, 0.84, 0.50)],
    "select": [(0.095, 0.06, 0.24, 0.93)],
    "loading": [(0.03, 0.39, 0.97, 0.46), (0.03, 0.885, 0.97, 0.965)],
    "laning": [(0.0, 0.82, 0.23, 1.0)],
    "teamfight": [(0.0, 0.82, 0.23, 1.0)],
    "dead": [(0.0, 0.82, 0.23, 1.0)],
    "shop": [(0.0, 0.82, 0.23, 1.0)],
    "ended": [(0.10, 0.64, 0.92, 0.93)],
    "jungle": [(0.0, 0.82, 0.23, 1.0)],
}
JCC = {
    "lobby": [(0.443, 0.422, 0.510, 0.465)],
    "preparation": [(0.845, 0.05, 1.0, 0.72), (0.0, 0.84, 0.17, 1.0), (0.212, 0.425, 0.322, 0.570)],
    "combat": [(0.845, 0.05, 1.0, 0.72), (0.0, 0.84, 0.17, 1.0), (0.212, 0.425, 0.322, 0.570)],
    "carousel": [(0.845, 0.05, 1.0, 0.80), (0.0, 0.84, 0.17, 1.0),
                 (0.326, 0.128, 0.386, 0.156), (0.246, 0.309, 0.304, 0.336), (0.690, 0.321, 0.757, 0.348),
                 (0.352, 0.318, 0.432, 0.345), (0.587, 0.360, 0.633, 0.383), (0.656, 0.423, 0.712, 0.448),
                 (0.590, 0.518, 0.630, 0.540), (0.659, 0.516, 0.719, 0.541)],
    "augment": [(0.845, 0.05, 1.0, 0.72), (0.0, 0.84, 0.17, 1.0)],
    "ended": [(0.845, 0.05, 1.0, 0.72), (0.0, 0.84, 0.17, 1.0)],
}
JCCA = {
    "lobby_menu": [(0.13, 0.84, 0.56, 0.94), (0.035, 0.81, 0.10, 0.96)],
    "lobby_room": [(0.48, 0.23, 0.66, 0.44)],
    "ingame": [(0.87, 0.05, 1.0, 0.80), (0.0, 0.84, 0.20, 1.0)],
    "carousel": [(0.87, 0.05, 1.0, 0.80), (0.0, 0.84, 0.20, 1.0)],
    "ended": [(0.0, 0.0, 0.16, 0.10), (0.0, 0.80, 0.24, 1.0)],
}
APP_EXTRA = {
    "jcca_prep_01": [(0.224, 0.534, 0.297, 0.559)], "jcca_prep_02": [(0.575, 0.219, 0.649, 0.245)],
    "jcca_prep_03": [(0.212, 0.551, 0.286, 0.577)], "jcca_combat_01": [(0.472, 0.513, 0.546, 0.537)],
    "jcca_combat_02": [(0.208, 0.524, 0.282, 0.549)], "jcca_combat_03": [(0.499, 0.501, 0.572, 0.525)],
    "jcca_carousel_01": [(0.462, 0.808, 0.535, 0.832), (0.270, 0.547, 0.318, 0.575), (0.605, 0.511, 0.649, 0.537),
                         (0.735, 0.576, 0.767, 0.603), (0.561, 0.267, 0.603, 0.293), (0.292, 0.093, 0.365, 0.119),
                         (0.635, 0.060, 0.735, 0.090), (0.605, 0.060, 0.690, 0.105)],
    "jcca_carousel_02": [(0.461, 0.756, 0.534, 0.780), (0.262, 0.633, 0.307, 0.661), (0.465, 0.496, 0.509, 0.525),
                         (0.575, 0.451, 0.624, 0.479), (0.253, 0.321, 0.330, 0.343), (0.641, 0.310, 0.672, 0.338),
                         (0.386, 0.150, 0.456, 0.192)],
    "jcca_carousel_03": [(0.462, 0.784, 0.535, 0.806), (0.701, 0.590, 0.763, 0.612), (0.323, 0.395, 0.347, 0.422),
                         (0.505, 0.255, 0.573, 0.278), (0.682, 0.201, 0.707, 0.231), (0.593, 0.065, 0.666, 0.092),
                         (0.152, 0.060, 0.240, 0.112)],
}
LOL_GENERIC = [(0.0, 0.12, 0.115, 0.56), (0.035, 0.56, 0.37, 0.89), (0.86, 0.04, 1.0, 0.38)]
LOL_CS = [(0.12, 0.39, 0.88, 0.475), (0.12, 0.82, 0.88, 0.915)]


def mask_for(m):
    g, cid, label = m["game"], m["id"], m["label"]
    if g == "lolm":
        # map old mkind via id/known notes
        if label == "lobby": return LOLM["lobby"]
        if label == "ready": return LOLM["ready"]
        if label == "champ_select": return LOLM["select"]
        if label == "ended":
            return LOLM["ended_sb"] if cid == "lolm_e239" else LOLM["ended"]
        return []
    if g == "wzry":
        return WZ.get(label, [])
    if g == "jcc":
        return JCC.get(label, [])
    if g == "jcca":
        if cid == "jcca_lobby_menu": return JCCA["lobby_menu"]
        if cid == "jcca_lobby_room": return JCCA["lobby_room"]
        if label == "ended": return JCCA["ended"]
        return JCCA["ingame"] + APP_EXTRA.get(cid, [])
    if g == "lol":
        return LOL_CS if label == "champ_select" else LOL_GENERIC
    return []


def make_item(m, out_id=None):
    cid = out_id or m["id"]
    src = m["source"]
    im = Image.open(src).convert("RGB")
    h = round(im.height * W / im.width)
    im = im.resize((W, h), Image.Resampling.LANCZOS)
    im = blur_boxes(im, mask_for(m))
    dst = os.path.join(IMGDIR, "r6_" + cid + ".jpg")
    im.save(dst, quality=86, optimize=True)
    mm = dict(m)
    mm["id"] = cid
    mm["image"] = dst
    mm["display_size"] = [W, h]
    mm["orig_size"] = list(Image.open(src).size)
    mm["redaction"] = "light Gaussian blur (old mask zones; no block mosaic)"
    return mm


def main():
    rows = []
    for m in OLD:
        if m["id"] in ("lol_cs03", "lol_cs04"):
            continue
        rows.append(make_item(m))
    # high-res ARAM champ select replacement (replaces legacy cs03/cs04)
    rows.append(make_item({
        "id": "lol_cs05", "game": "lol", "game_cn": "英雄联盟（LoL PC）", "label": "champ_select",
        "source": r"D:\JinbaoData\overlay-shots\20261218\shot-215504.jpg",
        "note": "ARAM champ select, high-res clean capture (R6 replacement for legacy heavy-mosaic cs03/cs04) [round6]",
    }))
    # LoL jungle
    for cid, src, note in [
        ("lol_jg01", r"D:\JinbaoData\overlay-shots\20261218\shot-224155.jpg", "blue-buff jungle clear, high-res capture [round6]"),
        ("lol_jg02", r"D:\JinbaoData\overlay-shots\20261218\shot-224900.jpg", "red-side jungle clear, high-res capture [round6]"),
        ("lol_jg03", r"D:\JinbaoData\overlay-shots\20261218\shot-224558.jpg", "krugs/red-side jungle clear, high-res capture [round6]"),
    ]:
        rows.append(make_item({"id": cid, "game": "lol", "game_cn": "英雄联盟（LoL PC）", "label": "jungle", "source": src, "note": note}))
    # 王者 jungle
    wz_root = r"D:\work\Ubuntu\training\OCR\手机复盘截图和ocr文件\备份_20260718_125210\手机复盘截图\sessions\m_20260715_205751"
    wz_files = sorted(f for f in os.listdir(wz_root) if f.lower().endswith(".jpg"))
    for n, note in [(97, "red-side jungle camp"), (116, "blue-side jungle camp"), (120, "river/jungle camp")]:
        rows.append(make_item({"id": f"wz_f{n:03d}", "game": "wzry", "game_cn": "王者荣耀", "label": "jungle",
                               "source": os.path.join(wz_root, wz_files[n - 1]),
                               "note": f"王者荣耀 2026-07-15 205751, frame {n}; {note} [round6]"}))
    # LOLM jungle
    lr = r"D:\work\DSH\.tmp\lolm-materials\session-20261215-213254"
    idx = [json.loads(l) for l in open(os.path.join(lr, "index", "frames-index.jsonl"), encoding="utf-8") if l.strip()]
    for n, note in [(315, "blue-side jungle camp"), (434, "jungle camp")]:
        rows.append(make_item({"id": f"lolm_e{n:03d}", "game": "lolm", "game_cn": "英雄联盟手游（LOLM）", "label": "jungle",
                               "source": os.path.join(lr, "frames", idx[n]["file"]),
                               "note": f"LOLM 2026-12-15 session, frame idx {n}; {note} [round6]"}))
    json.dump(rows, open(os.path.join(ROOT, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    from collections import Counter
    print("rows", len(rows))
    print("by game", Counter(r["game"] for r in rows))
    print("by game/state", {g: dict(Counter(r["label"] for r in rows if r["game"] == g)) for g in ["lol", "lolm", "wzry", "jcc", "jcca"]})


if __name__ == "__main__":
    main()
