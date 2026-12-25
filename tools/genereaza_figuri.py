"""
Generează figurile documentației din codul proiectului (docs/img/):

    stare_0.png ... stare_6.png  - fiecare stare a mersului, cu ambele picioare
    unghiuri.png                 - unghiurile șoldului și genunchiului în timp
    det_j.png                    - determinantul Jacobianului și zona singulară
    pendul.png                   - unghiul pendulului inversat și înălțimea șoldului
    demo.gif                     - animația mersului

Rulare (din folderul proiectului):  python tools/genereaza_figuri.py
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.patches import Circle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from gait import GaitParams, build_gait          # noqa: E402
from scene import Scene, NEAR, FAR, BODY, SKIN, STATE_COLORS   # noqa: E402
from kinematics import EPS_SING                  # noqa: E402

OUT = os.path.join(ROOT, "docs", "img")
TITLES = {
    0: "Starea 0: stă în picioare",
    1: "Starea 1: ridicarea piciorului drept",
    2: "Starea 2: înclinare înainte, revenirea pe sol a piciorului drept",
    3: "Starea 3: îndreptarea piciorului drept, piciorul stâng pornește înainte",
    4: "Starea 4: ridicarea piciorului stâng",
    5: "Starea 5: înclinare înainte, revenirea pe sol a piciorului stâng",
    6: "Starea 6: îndreptarea piciorului stâng, piciorul drept pornește înainte",
}


def frames_of_state(d, state):
    """Cadrele unei stări, dintr-un pas „din mijloc” (pendul inversat), nu primul sau ultimul pas."""
    idx = [i for i in range(len(d["t"])) if d["state"][i] == state
           and (state == 0 or d["info"][i]["kind"] == "mid")]
    if state == 0:
        return idx[:1]
    first, out = idx[0], []
    for i in idx:                     # prima apariție continuă
        if out and i != out[-1] + 1:
            break
        out.append(i)
    return out or [first]


def draw_body(ax, d, k, alpha_body=1.0, ghost=False):
    """Desenează omulețul în cadrul k (sau o „fantomă” a piciorului în balans)."""
    def line(names, **kw):
        a = np.array([d[n][k] for n in names])
        ax.plot(a[:, 0], a[:, 1], solid_capstyle="round", **kw)
    if ghost:
        sw = d["info"][k].get("swing", "R")
        line(("hip", "knee" + sw, "ank" + sw, "heel" + sw, "toe" + sw, "ank" + sw),
             color=NEAR if sw == "R" else FAR, lw=1.5, alpha=0.35, zorder=2)
        return
    line(("hip", "kneeL", "ankL"), color=FAR, lw=6, zorder=4)
    line(("ankL", "heelL", "toeL", "ankL"), color=FAR, lw=4, zorder=4)
    line(("shoulder", "elbL", "handL"), color=FAR, lw=5, zorder=4)
    line(("hip", "shoulder"), color=BODY, lw=11, zorder=5)
    line(("shoulder", "head"), color=SKIN, lw=6, zorder=5)
    hd = d["head"][k]
    ax.add_patch(Circle(hd, d["params"].head_r, fc=SKIN, ec=BODY, lw=1.5, zorder=6))
    line(("hip", "kneeR", "ankR"), color=NEAR, lw=7, zorder=8)
    line(("ankR", "heelR", "toeR", "ankR"), color=NEAR, lw=5, zorder=8)
    line(("shoulder", "elbR", "handR"), color=NEAR, lw=6, zorder=9)
    j = np.array([d[n][k] for n in ("hip", "kneeR", "ankR", "kneeL", "ankL")])
    ax.plot(j[:, 0], j[:, 1], "o", ms=5, mfc="white", mec=BODY, zorder=10)


def figure_state(d, state):
    """Figura unei stări: poza la mijlocul stării, fantomele piciorului în balans și calculele cheie."""
    idx = frames_of_state(d, state)
    k = idx[len(idx) // 2]
    info = d["info"][k]
    fig, ax = plt.subplots(figsize=(7.2, 5.4), dpi=110)
    cx = d["hip"][k][0]
    ax.set_xlim(cx - 1.05, cx + 1.05)
    ax.set_ylim(-0.1, 1.95)
    ax.set_aspect("equal")
    ax.axhline(0, color="#8a7f70", lw=1.5)
    ax.fill_between([cx - 2, cx + 2], -0.2, 0, color="#e6e0d6")
    if state != 0:
        for g in idx[::3]:
            draw_body(ax, d, g, ghost=True)
        a, R = info["a"], d["R"]
        th = np.linspace(-d["alpha_m"], d["alpha_m"], 60)
        ax.plot(a + R * np.sin(th), d["params"].ha + R * np.cos(th), ":", color="#c0392b", lw=1.5, zorder=3)
        ax.plot([a, d["hip"][k][0]], [d["params"].ha, d["hip"][k][1]], "--", color="#c0392b", lw=1, zorder=3)
        ax.plot([a], [d["params"].ha], "s", color="#c0392b", ms=6, zorder=11)
        ax.plot(info["target"], d["params"].ha, "x", color="#e67e22", ms=10, mew=3, zorder=11)
        txt = (f"α = {np.degrees(info['alpha']):5.1f}°   r = {info['r']:.3f} m   τ = {info['tau']:.2f}\n"
               f"θR = {np.degrees(d['thR'][k]):5.1f}°  ζR = {np.degrees(d['zeR'][k]):5.1f}°   "
               f"θL = {np.degrees(d['thL'][k]):5.1f}°  ζL = {np.degrees(d['zeL'][k]):5.1f}°")
    else:
        txt = (f"θ = {np.degrees(d['thR'][k]):.1f}°   ζ = {np.degrees(d['zeR'][k]):.1f}° (picioare aproape drepte)\n"
               f"det J = {d['detR'][k]:.4f} m² → zona singulară, se folosesc incremente predeterminate")
    draw_body(ax, d, k)
    ax.set_title(TITLES[state], fontsize=12, loc="left")
    ax.text(0.01, 0.98, txt, transform=ax.transAxes, va="top", family="monospace", fontsize=8.5,
            bbox=dict(fc="white", ec="#dddddd"))
    if state != 0:
        ax.text(0.01, 0.02, "■ glezna de sprijin (pivotul pendulului)   ✕ ținta piciorului în balans   ··· arcul șoldului",
                transform=ax.transAxes, fontsize=7.5, color="#555555")
    ax.set_xticks([])
    ax.set_yticks([0, 0.5, 1.0, 1.5])
    ax.set_ylabel("y [m]")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"stare_{state}.png"))
    plt.close(fig)


def state_bands(ax, d):
    t, s = d["t"], d["state"]
    start = 0
    for i in range(1, len(s) + 1):
        if i == len(s) or s[i] != s[start]:
            ax.axvspan(t[start], t[i - 1] + 1 / d["params"].fps, color=STATE_COLORS[s[start]], alpha=0.18, lw=0)
            start = i


def plots(d):
    t = d["t"]
    fig, ax = plt.subplots(figsize=(8, 3.6), dpi=110)
    state_bands(ax, d)
    ax.plot(t, np.degrees(d["thR"]), color=NEAR, label="șold θ dreapta")
    ax.plot(t, np.degrees(d["zeR"]), color="#e67e22", label="genunchi ζ dreapta")
    ax.plot(t, np.degrees(d["thL"]), color=FAR, ls="--", label="șold θ stânga")
    ax.plot(t, np.degrees(d["zeL"]), color="#b9770e", ls="--", label="genunchi ζ stânga")
    ax.set_xlabel("timp [s]")
    ax.set_ylabel("grade")
    ax.set_title("Unghiurile articulațiilor din cinematica inversă (fundal: stările 0-6)", fontsize=11, loc="left")
    ax.legend(fontsize=8, ncol=2)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "unghiuri.png"))
    plt.close(fig)

    p = d["params"]
    uL = p.u * p.L
    fig, ax = plt.subplots(figsize=(8, 3.2), dpi=110)
    ax.axhspan(0, uL * EPS_SING, color="#e74c3c", alpha=0.15, label="zona singulară |sin ζ| < 0,06")
    ax.plot(t, d["detR"], color=NEAR, label="det J dreapta = u·L·sin ζ")
    ax.plot(t, d["detL"], color=FAR, ls="--", label="det J stânga")
    g = d["guardR"] | d["guardL"]
    ax.plot(t[g], np.minimum(d["detR"], d["detL"])[g], ".", color="#c0392b", label="incremente predeterminate")
    ax.set_xlabel("timp [s]")
    ax.set_ylabel("m²")
    ax.set_title("Determinantul Jacobianului", fontsize=11, loc="left")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "det_j.png"))
    plt.close(fig)

    i0 = next(i for i in range(len(t)) if d["info"][i].get("kind") == "mid")   # primul pas din mijloc
    idx = list(range(i0, i0 + int(round(d["beat"] * p.fps))))
    tt = np.array([d["info"][i]["tau"] for i in idx]) * d["beat"]
    al = np.degrees([d["info"][i]["alpha"] for i in idx])
    hy = np.array([d["hip"][i][1] for i in idx])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(8, 3.2), dpi=110)
    a1.plot(tt, al, color="#c0392b")
    a1.axhline(0, color="#999999", lw=0.8)
    a1.set_title("Unghiul pendulului α într-un pas", fontsize=10, loc="left")
    a1.set_xlabel("timp în pas [s]")
    a1.set_ylabel("α [grade]")
    a1.grid(alpha=0.3)
    a2.plot(tt, hy, color=BODY)
    a2.set_title("Înălțimea șoldului", fontsize=10, loc="left")
    a2.set_xlabel("timp în pas [s]")
    a2.set_ylabel("y șold [m]")
    a2.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "pendul.png"))
    plt.close(fig)


def demo_gif(d):
    from PIL import Image
    bg = os.path.join(ROOT, "backgrounds", "Landscape_Meadow_Mountains.jpg")
    fig = Figure(figsize=(8, 4.6), dpi=60)
    FigureCanvasAgg(fig)
    sc = Scene(fig, d, fast=True, background=bg if os.path.exists(bg) else None)
    frames = []
    for k in range(0, len(d["t"]), 3):              # aprox. 17 cadre pe secundă
        sc.update(k)
        sc.draw_frame(fig.canvas)
        w, h = fig.canvas.get_width_height()
        img = Image.frombuffer("RGBA", (w, h), fig.canvas.buffer_rgba()).convert("RGB")
        frames.append(img.convert("P", palette=Image.ADAPTIVE, colors=64))
    frames[0].save(os.path.join(OUT, "demo.gif"), save_all=True, append_images=frames[1:], duration=60, loop=0)


def main():
    os.makedirs(OUT, exist_ok=True)
    d = build_gait(GaitParams())
    for s in range(7):
        figure_state(d, s)
    plots(d)
    demo_gif(d)
    print("Figuri salvate în", OUT)


if __name__ == "__main__":
    main()
