"""
Generatorul mersului: construiește tot mersul, cadru cu cadru, folosind stările
din cursul C3 (slide-urile 45-57):

    Starea 0 - stă în picioare, pe ambele picioare
    Starea 1 - ridicarea piciorului drept: talpa se desprinde, genunchiul se ridică înainte,
               corpul urcă peste piciorul stâng până ajunge deasupra lui (alpha = 0)
    Starea 2 - înclinare înainte (piciorul stâng se înclină, alpha > 0, pendul inversat);
               revenirea pe sol a piciorului drept
    Starea 3 - îndreptarea piciorului drept (devine picior de sprijin);
               piciorul stâng pornește înainte (călcâiul se ridică în jurul vârfului)
    Stările 4-6 - imaginile în oglindă ale stărilor 1-3 (piciorul stâng)

Mersul este continuu, deci ciclul se repetă: 0, 1, 2, 3, 4, 5, 6, 1, 2, ... , 0.
Un pas (o bătaie) conține: desprinderea (Starea 3 sau 6, tau < tau_h), ridicarea (Starea 1 sau 4,
până la mijlocul pasului, alpha = 0) și înclinarea cu aterizarea (Starea 2 sau 5).

Mișcarea șoldului:
    - primul pas    : alpha = alpha_m * tau^2           (legea pătratică din curs)
    - pașii din mijloc: pendul inversat, integrat cu pas de 1 ms
                        alpha'' = (g / R) * sin(alpha)
    - ultimul pas   : alpha = -alpha_m * (1 - tau)^2    (revine la poziția în picioare)
Unghiurile articulațiilor piciorului vin din cinematica inversă cu Jacobianul (kinematics.py).
"""
from dataclasses import dataclass
import numpy as np

from kinematics import fk_leg, ik_track, det_jacobian

G = 9.81            # accelerația gravitațională [m/s^2]

# stilul mersului: înălțimea de ridicare a piciorului [m], înclinarea trunchiului [grade],
# amplitudinea balansului brațelor, flexia genunchiului de sprijin [grade],
# unghiul de ridicare a călcâiului [grade]
STYLE = dict(clear=0.070, lean=5, arm=0.80, knee=14, heel=25)


@dataclass
class GaitParams:
    bpm: float = 100.0          # pași pe minut = tempoul muzicii
    n_steps: int = 8            # numărul de pași
    step_len: float = 0.60      # distanța dintre glezne la contactul călcâiului [m]
    u: float = 0.45             # coapsa [m]
    L: float = 0.43             # gamba [m]
    fps: int = 50               # cadre pe secundă
    # antropometrie (dimensiunile corpului) [m]
    ha: float = 0.08            # înălțimea gleznei
    lf: float = 0.15            # gleznă -> vârful piciorului (pe orizontală)
    lh: float = 0.06            # gleznă -> călcâi (pe orizontală)
    trunk: float = 0.52         # trunchiul
    neck: float = 0.07          # gâtul
    head_r: float = 0.11        # raza capului
    upper_arm: float = 0.30     # brațul
    forearm: float = 0.27       # antebrațul


def smooth(s):
    """Profil de tip „minimum jerk” de la 0 la 1 (pornește și se oprește lin)."""
    s = np.clip(s, 0.0, 1.0)
    return s ** 3 * (10 - 15 * s + 6 * s ** 2)


def hermite(s, v0):
    """Polinom cubic de la 0 la 1, cu panta de pornire v0 și panta de sosire 0."""
    s = np.clip(s, 0.0, 1.0)
    return (s ** 3 - 2 * s ** 2 + s) * v0 + (-2 * s ** 3 + 3 * s ** 2)


def rot_cw(beta, v):
    """Rotește vectorul v în sensul acelor de ceasornic cu unghiul beta (călcâi ridicat = beta pozitiv)."""
    c, s = np.cos(beta), np.sin(beta)
    return np.array([v[0] * c + v[1] * s, -v[0] * s + v[1] * c])


def pendulum_alpha(R, alpha_m, duration, dt=1e-3):
    """
    Pendul inversat în jurul gleznei de sprijin, alpha'' = (g/R) sin(alpha),
    de la -alpha_m la +alpha_m. Viteza unghiulară inițială se găsește prin
    bisecție, astfel încât pasul să dureze exact `duration`.
    Întoarce (timpi, unghiuri, viteza unghiulară inițială w0).
    """
    w_crit = np.sqrt(2 * G / R * (1 - np.cos(alpha_m)))   # viteza minimă pentru a trece de vârf

    def simulate(w0, keep=False):
        a, w, t = -alpha_m, w0, 0.0
        ts, al = [0.0], [a]
        while a < alpha_m and t < 5 * duration + 1:
            w += G / R * np.sin(a) * dt         # Euler semi-implicit, pas de 1 ms
            a += w * dt
            t += dt
            if keep:
                ts.append(t)
                al.append(a)
        return t, np.array(ts), np.array(al)

    lo, hi = w_crit * 1.0001, w_crit + 20.0
    for _ in range(50):                         # bisecție pe viteza inițială
        mid = 0.5 * (lo + hi)
        t, _, _ = simulate(mid)
        if t > duration:
            lo = mid
        else:
            hi = mid
    w0 = 0.5 * (lo + hi)
    _, ts, al = simulate(w0, keep=True)
    ts = ts * (duration / ts[-1])              # elimină ultima diferență sub 1 ms
    al[-1] = alpha_m
    return ts, al, w0


def leg_pose(p, hip, ank, beta, q):
    """Cinematica inversă a unui picior pentru o poziție dorită a gleznei și un unghi al tălpii.
    q = (theta, zeta) din cadrul anterior. Întoarce un dicționar cu puncte și unghiuri."""
    th, ze, guard = ik_track(q[0], q[1], ank - hip, p.u, p.L)
    knee, ank_fk = fk_leg(th, ze, p.u, p.L)
    ank_w = hip + ank_fk
    return dict(knee=hip + knee, ank=ank_w,
                heel=ank_w + rot_cw(beta, np.array([-p.lh, -p.ha])),
                toe=ank_w + rot_cw(beta, np.array([p.lf, -p.ha])),
                th=th, ze=ze, det=det_jacobian(ze, p.u, p.L), guard=guard)


def body_points(p, hip, lam, psiR, psiL):
    """Trunchiul, capul și brațele. lam = înclinarea trunchiului, psi = unghiul brațului față de verticală."""
    sh = hip + p.trunk * np.array([np.sin(lam), np.cos(lam)])
    out = dict(shoulder=sh, head=sh + (p.neck + p.head_r) * np.array([np.sin(lam * 0.6), np.cos(lam * 0.6)]))
    for sd, psi in (("R", psiR), ("L", psiL)):
        elb = sh + p.upper_arm * np.array([np.sin(psi), -np.cos(psi)])
        fo = psi + np.radians(18) + 0.6 * max(psi, 0.0)      # flexia cotului
        out["elb" + sd] = elb
        out["hand" + sd] = elb + p.forearm * np.array([np.sin(fo), -np.cos(fo)])
    return out


def build_gait(p: GaitParams):
    """Calculează fiecare cadru al mersului. Întoarce un dicționar de tablouri numpy."""
    m = STYLE
    T = 60.0 / p.bpm                                         # durata unui pas = o bătaie [s]
    S = p.step_len
    u, L, ha = p.u, p.L, p.ha
    knee0 = np.radians(m["knee"])
    R = np.sqrt(u * u + L * L + 2 * u * L * np.cos(knee0))   # distanța șold-gleznă a piciorului de sprijin
    Rs = (u + L) * 0.99999                                   # picior drept
    alpha_m = np.arcsin(min(S / 2 / R, 0.95))                # unghiul maxim al piciorului de sprijin
    beta0 = np.radians(m["heel"])
    clear = m["clear"]
    lean = np.radians(m["lean"])
    tau_h = 0.18                                             # partea din pas în care se ridică călcâiul
    R_swing = np.sqrt(u * u + L * L + 2 * u * L * np.cos(np.radians(6)))  # distanța maximă a piciorului în balans

    # ---- linia timpului -----------------------------------------------------
    segs = [("stand0", T)]
    for i in range(p.n_steps):
        side = "R" if i % 2 == 0 else "L"
        kind = "first" if i == 0 else ("last" if i == p.n_steps - 1 else "mid")
        segs.append((kind, side, T))            # fiecare pas durează exact o bătaie
    segs.append(("stand1", T))

    pend_cache = {}
    foot = {"R": 0.0, "L": 0.0}          # poziția x a gleznei fiecărui picior pe sol
    frames = []                           # lista cadrelor (pozițiile dorite, înainte de cinematica inversă)
    t0 = 0.0

    def flat_foot(ax_):
        """Gleznă cu talpa pe sol, la poziția x = ax_."""
        return np.array([ax_, ha]), 0.0

    def frame_times(start, dur):
        """Cadrele al căror timp global i/fps se află în [start, start + dur).
        Folosind timpul global (nu un număr de cadre pe segment) nu apare nicio
        deriva, deci fiecare contact al călcâiului rămâne exact pe bătaia muzicii."""
        i0 = int(np.ceil(start * p.fps - 1e-9))
        i1 = int(np.ceil((start + dur) * p.fps - 1e-9))
        return [(i / p.fps, (i / p.fps - start) / dur) for i in range(i0, i1)]

    for seg in segs:
        if seg[0] in ("stand0", "stand1"):
            dur = seg[1]
            for t, _ in frame_times(t0, dur):
                xc = 0.5 * (foot["R"] + foot["L"])
                frames.append(dict(t=t,
                                   hip=np.array([xc, ha + Rs]),
                                   ank={"R": flat_foot(foot["R"]), "L": flat_foot(foot["L"])},
                                   state=0, info=dict(kind="stand")))
            t0 += dur
            continue

        kind, side, dur = seg
        st = "L" if side == "R" else "R"            # piciorul de sprijin
        a = foot[st]
        b = foot[side]
        target = a if kind == "last" else a + S     # ultimul pas aduce picioarele unul lângă altul

        if kind == "mid":
            key = round(dur, 6)
            if key not in pend_cache:
                pend_cache[key] = pendulum_alpha(R, alpha_m, dur)
            pts, pal, _ = pend_cache[key]

        base = 0 if side == "R" else 3              # stările 1-2 (dreptul) sau 4-5 (stângul)
        push = 6 if side == "R" else 3              # desprinderea = starea 6 (dreptul) sau 3 (stângul)
        P1, B1, beta_end = None, beta0, 0.0
        for t, tau in frame_times(t0, dur):         # tau = progresul pasului, de la 0 la 1
            # ---- șoldul (pendul inversat în jurul gleznei de sprijin) ----
            if kind == "first":
                alpha = alpha_m * tau ** 2
                r = R + (Rs - R) * (1 - smooth(tau / 0.4))
            elif kind == "mid":
                alpha = np.interp(tau * dur, pts, pal)
                r = R
            else:
                alpha = -alpha_m * (1 - tau) ** 2
                r = R + (Rs - R) * smooth((tau - 0.55) / 0.45)
            hip = np.array([a + r * np.sin(alpha), ha + r * np.cos(alpha)])

            # ---- piciorul în balans: călcâiul se ridică în jurul vârfului, apoi un arc lin ----
            if tau <= tau_h:
                beta = beta0 * smooth(tau / tau_h)
                toe = np.array([b + p.lf, 0.0])
                ank = toe - rot_cw(beta, np.array([p.lf, -ha]))
                # la desprindere șoldul se îndepărtează repede: rotim mai mult în jurul vârfului dacă trebuie
                while np.hypot(*(ank - hip)) > R_swing and beta < np.radians(70):
                    beta += np.radians(1)
                    ank = toe - rot_cw(beta, np.array([p.lf, -ha]))
                beta_end = max(beta_end, beta)
                P1, B1 = ank, beta_end
            else:
                sg = (tau - tau_h) / (1 - tau_h)
                ms = hermite(sg, 1.6)          # pleacă cu o viteză inițială, aterizează lin
                h = clear if kind != "last" else clear * 0.7
                ank = np.array([P1[0] + (target - P1[0]) * ms,
                                P1[1] + (ha - P1[1]) * smooth(sg) + h * np.sin(np.pi * sg) ** 1.5])
                beta = B1 * (1 - smooth(sg)) - np.radians(12) * np.sin(np.pi * sg) ** 2 * sg
                # glezna în balans trebuie să rămână accesibilă (genunchiul puțin îndoit)
                d = ank - hip
                if np.hypot(*d) > R_swing:
                    dy = d[1]
                    dx = np.sign(d[0]) * np.sqrt(max(R_swing ** 2 - dy ** 2, 0.0))
                    ank = np.array([hip[0] + dx, ank[1]])

            if kind != "first" and tau < tau_h:
                state = push                        # celălalt picior se îndreaptă, acesta pornește înainte
            else:
                state = base + (1 if tau < 0.5 - 1e-9 else 2)   # ridicare, apoi înclinare + revenire pe sol
            ankles = {st: flat_foot(a), side: (ank, beta)}
            frames.append(dict(t=t, hip=hip, ank=ankles, state=state,
                               # mărimile intermediare, păstrate pentru documentație (tools/export_date.py)
                               info=dict(kind=kind, stance=st, swing=side, a=a, target=target,
                                         alpha=alpha, r=r, tau=tau, beta=beta,
                                         ank_dorit=ank.tolist())))
        t0 += dur
        foot[side] = target

    # ---- cinematica inversă + corpul, cadru cu cadru ------------------------
    N = len(frames)
    out = {k: np.zeros((N, 2)) for k in
           ("hip", "shoulder", "head",
            "kneeR", "ankR", "heelR", "toeR", "elbR", "handR",
            "kneeL", "ankL", "heelL", "toeL", "elbL", "handL")}
    for k in ("thR", "zeR", "detR", "thL", "zeL", "detL", "t"):
        out[k] = np.zeros(N)
    out["guardR"] = np.zeros(N, bool)
    out["guardL"] = np.zeros(N, bool)
    out["state"] = np.zeros(N, int)

    q = {"R": (0.0, 0.0), "L": (0.0, 0.0)}           # (theta, zeta) la început: picioare drepte
    for i, f in enumerate(frames):
        hip = f["hip"]
        out["t"][i] = f["t"]
        out["hip"][i] = hip
        out["state"][i] = f["state"]
        for sd in ("R", "L"):
            ank, beta = f["ank"][sd]
            lp = leg_pose(p, hip, ank, beta, q[sd])
            q[sd] = (lp["th"], lp["ze"])
            for key in ("knee", "ank", "heel", "toe", "th", "ze", "det", "guard"):
                out[key + sd][i] = lp[key]

        # trunchiul, capul și brațele (fiecare braț se balansează opus piciorului de pe aceeași parte)
        lam = lean + 0.6 * (hip[1] - (ha + R)) / max(R, 1e-6)
        psiR = -m["arm"] * out["thR"][i] + 0.5 * lean
        psiL = -m["arm"] * out["thL"][i] + 0.5 * lean
        for key, v in body_points(p, hip, lam, psiR, psiL).items():
            out[key][i] = v

    # camera: poziția șoldului mediată pe durata unui pas, astfel încât imaginea
    # (și fotografia de fundal) să se miște cu viteză constantă, fără să „pompeze” la fiecare pas
    w = max(1, int(round(T * p.fps)))
    padded = np.pad(out["hip"][:, 0], (w // 2, w - 1 - w // 2), mode="edge")
    out["cam"] = np.convolve(padded, np.ones(w) / w, mode="valid")
    out["beat"] = T
    out["duration"] = t0                      # exact: (n_steps + 2) bătăi
    out["params"] = p
    out["S"] = S
    # pentru documentație (tools/export_date.py)
    out["info"] = [f["info"] for f in frames]
    out["R"], out["Rs"], out["R_swing"], out["alpha_m"], out["tau_h"] = R, Rs, R_swing, alpha_m, tau_h
    out["pend"] = {k: v[2] for k, v in pend_cache.items()}   # viteza inițială w0 pentru fiecare durată
    return out
