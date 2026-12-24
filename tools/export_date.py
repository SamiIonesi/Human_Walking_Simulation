"""
Exportă mersul calculat de gait.py pentru documentație.

Scrie docs/data/mers.js, citit de exploratorul interactiv docs/index.html.
Fișierul conține fiecare cadru al mersului (pozițiile articulațiilor, unghiurile,
det J, starea) și mărimile intermediare (unghiul pendulului, ținta gleznei etc.),
calculate chiar de codul proiectului, deci documentația arată aceleași numere ca aplicația.

Rulare (din folderul proiectului):  python tools/export_date.py
"""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from gait import GaitParams, build_gait, G          # noqa: E402
from kinematics import EPS_SING, DZ_PRE, MAX_STEP   # noqa: E402

POINTS = ("hip", "shoulder", "head", "kneeR", "ankR", "heelR", "toeR", "elbR", "handR",
          "kneeL", "ankL", "heelL", "toeL", "elbL", "handL")


def r5(x):
    """Rotunjire la 5 zecimale (fișier mai mic, precizie de 0,01 mm)."""
    return round(float(x), 5)


def main():
    p = GaitParams()                                # valorile implicite ale aplicației
    d = build_gait(p)
    frames = []
    for i in range(len(d["t"])):
        f = {"t": r5(d["t"][i]), "s": int(d["state"][i])}
        for n in POINTS:
            f[n] = [r5(d[n][i][0]), r5(d[n][i][1])]
        for n in ("thR", "zeR", "thL", "zeL", "detR", "detL"):
            f[n] = r5(d[n][i])
        f["gR"], f["gL"] = bool(d["guardR"][i]), bool(d["guardL"][i])
        f["cam"] = r5(d["cam"][i])
        info = d["info"][i]
        if info["kind"] != "stand":
            f["i"] = {"kind": info["kind"], "st": info["stance"], "sw": info["swing"],
                      "a": r5(info["a"]), "target": r5(info["target"]),
                      "alpha": r5(info["alpha"]), "r": r5(info["r"]), "tau": r5(info["tau"]),
                      "beta": r5(info["beta"]), "dorit": [r5(v) for v in info["ank_dorit"]]}
        else:
            f["i"] = {"kind": "stand"}
        frames.append(f)

    data = {
        "params": {k: getattr(p, k) for k in p.__dataclass_fields__},
        "const": {"G": G, "EPS_SING": EPS_SING, "DZ_PRE": DZ_PRE, "MAX_STEP": MAX_STEP,
                  "R": r5(d["R"]), "Rs": r5(d["Rs"]), "R_swing": r5(d["R_swing"]),
                  "alpha_m": r5(d["alpha_m"]), "tau_h": d["tau_h"], "T": r5(d["beat"]),
                  "S": r5(d["S"]), "w0": {str(k): r5(v) for k, v in d["pend"].items()}},
        "frames": frames,
    }
    out_dir = os.path.join(ROOT, "docs", "data")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "mers.js")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("// Generat de tools/export_date.py din gait.py. Nu se editează manual.\n")
        fh.write("window.MERS = ")
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write(";\n")
    print(f"Scris: {path} ({len(frames)} cadre)")


if __name__ == "__main__":
    main()
