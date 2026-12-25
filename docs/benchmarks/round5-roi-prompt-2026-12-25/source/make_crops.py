#!/usr/bin/env python3
# Build targeted ROI crops for Round-5 (dead / carousel / preparation / champ_select).
import json, os
from PIL import Image

ROOT = r"D:\work\DSH\deliverables\flash-luna-game-understanding-eval-2026-12-25"
OUT = r"D:\work\DSH\.tmp\jev-eval\round5"
MAN = json.load(open(os.path.join(ROOT, "round4-dataset-manifest.json"), encoding="utf-8"))

# normalized crop boxes (left, top, right, bottom) per state/game.
# Each crop is resized to 512px wide so small UI text/timer is effectively enlarged.
SPECS = {
    "dead": {
        "lol": (0.12, 0.56, 0.88, 1.00),   # bottom-center respawn timer + HUD
        "lolm": (0.20, 0.00, 0.80, 0.34),  # top-center "查看死亡回放 27"
        "wzry": (0.18, 0.00, 0.82, 0.34),  # top-center respawn timer / scoreboard header
    },
    "carousel": {
        "jcc": (0.08, 0.06, 0.92, 0.94),   # central carousel ring
        "jcca": (0.08, 0.06, 0.92, 0.94),
    },
    "preparation": {
        "jcc": (0.00, 0.42, 1.00, 1.00),   # board + shop / XP / refresh
        "jcca": (0.00, 0.42, 1.00, 1.00),
    },
    "champ_select": {
        "lol": (0.00, 0.04, 1.00, 0.96),   # two rows of ARAM hero cards
        "lolm": (0.00, 0.04, 1.00, 0.96),  # hero lineup
        "wzry": (0.00, 0.04, 1.00, 0.96),  # hero grid
    },
}
ROI_STATES = ("dead", "carousel", "preparation", "champ_select")

def main():
    imgdir = os.path.join(OUT, "images_crop")
    os.makedirs(imgdir, exist_ok=True)
    manifest = []
    for m in MAN:
        if m["label"] not in ROI_STATES:
            continue
        spec = SPECS[m["label"]].get(m["game"])
        if not spec:
            continue
        src = os.path.join(ROOT, "images", "r3_" + m["id"] + ".jpg")
        im = Image.open(src).convert("RGB")
        w, h = im.size
        x1, y1, x2, y2 = int(round(spec[0] * w)), int(round(spec[1] * h)), int(round(spec[2] * w)), int(round(spec[3] * h))
        crop = im.crop((x1, y1, x2, y2))
        nh = max(1, round(crop.height * 512 / crop.width))
        crop = crop.resize((512, nh), Image.Resampling.LANCZOS)
        crop.save(os.path.join(imgdir, m["id"] + ".jpg"), quality=92)
        mm = dict(m)
        mm["roi"] = {"box_norm": list(spec), "box_px": [x1, y1, x2, y2], "out": [512, nh]}
        manifest.append(mm)
        print(m["id"], m["game"], m["label"], (w, h), "->", (x1, y1, x2, y2), "->", (512, nh))
    json.dump(manifest, open(os.path.join(OUT, "roi_manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("ROI frames", len(manifest))

if __name__ == "__main__":
    main()
