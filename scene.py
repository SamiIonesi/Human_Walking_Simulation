"""
Desenarea omulețului care merge și a graficelor în timp real (matplotlib).
Aceeași clasă Scene este folosită de fereastra aplicației și de salvarea GIF.
"""
import numpy as np
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Circle, Rectangle

from kinematics import EPS_SING

NEAR = "#1f6fd1"        # partea dreaptă (mai aproape de cameră)
FAR = "#8f99a6"         # partea stângă (în spate)
BODY = "#2b2d42"        # trunchiul și contururile
SKIN = "#f2c9a0"        # pielea (capul și gâtul)
STATE_COLORS = ["#cfd8e3", "#4c8ee8", "#2d6fd6", "#1b4fa6", "#f0a24a", "#e8862a", "#c2661b"]


class Scene:
    def __init__(self, fig, data, fast=False, background=None, show_plots=False):
        self.d = d = data
        self.fast = fast
        self.background = background      # calea către fotografia de fundal, sau None
        self.show_plots = show_plots      # graficele de lângă animație (oprit = doar animația)
        self.p = d["params"]
        self.fig = fig
        fig.clf()
        fig.set_facecolor("white")
        if show_plots:
            gs = GridSpec(3, 2, figure=fig, width_ratios=[1.9, 1], height_ratios=[1, 1, 0.12],
                          left=0.05, right=0.97, bottom=0.07, top=0.93, wspace=0.18, hspace=0.45)
            self.ax = fig.add_subplot(gs[0:2, 0])
            self.ax_bar = fig.add_subplot(gs[2, 0])
            self.ax_ang = fig.add_subplot(gs[0, 1])
            self.ax_det = fig.add_subplot(gs[1, 1])
            self.ax_info = fig.add_subplot(gs[2, 1])
        else:
            m = self.MARGIN                               # o margine albă îngustă în jurul animației
            self.ax = fig.add_axes([m, m * 1.6, 1 - 2 * m, 1 - 3.2 * m])
        self._build_main()
        if show_plots:
            self._build_bar()
            self._build_plots()
        else:
            for sp in self.ax.spines.values():
                sp.set_visible(False)
            self.info.set_visible(False)
        self.bg = None
        self.dynamic = []
        if fast:
            # „blitting”: graficele din dreapta se desenează o singură dată,
            # iar la fiecare cadru se redesenează doar părțile care se mișcă
            if show_plots:
                self.dynamic = [self.bar_cursor, self.ang_cursor, self.det_cursor, self.ang_dots]
            self.ax.set_animated(True)
            for a in self.dynamic:
                a.set_animated(True)

    # ------------------------------------------------------------ blitting
    def capture(self, canvas):
        """Redesenare completă a părților fixe; se apelează după o redimensionare sau o scenă nouă."""
        canvas.draw()                      # -> after_full_draw() rulează la evenimentul de desenare

    def after_full_draw(self, canvas):
        """Se apelează la fiecare redesenare completă (prima afișare, redimensionare,
        fereastra readusă pe ecran): păstrează fundalul fix și desenează deasupra
        părțile care se mișcă, ca figura să nu rămână niciodată goală."""
        self.bg = canvas.copy_from_bbox(self.fig.bbox)
        self._apply_view(getattr(self, "_hx", 0.0))      # dimensiunea ferestrei s-ar putea să se fi schimbat
        self._paste_photo(canvas)
        self.fig.draw_artist(self.ax)
        for a in self.dynamic:
            a.axes.draw_artist(a)

    def draw_frame(self, canvas):
        """Desenează cadrul curent: refolosește fundalul salvat și redesenează doar ce se mișcă."""
        if self.bg is None:
            canvas.draw()
            self.after_full_draw(canvas)
            return
        canvas.restore_region(self.bg)
        self._paste_photo(canvas)
        self.fig.draw_artist(self.ax)
        for a in self.dynamic:
            a.axes.draw_artist(a)

    def blit(self, canvas):
        """Desenează cadrul curent și îl trimite pe ecran."""
        self.draw_frame(canvas)
        canvas.blit(self.fig.bbox)

    # ---------------------------------------------------------- animația
    def _build_main(self):
        """Fundalul și elementele omulețului (linii și cerc), încă fără coordonate."""
        ax, d, p = self.ax, self.d, self.p
        ax.set_xticks([])
        ax.set_yticks([])
        x_end = d["hip"][:, 0].max() + 6
        self.photo = False
        if self.background:
            try:
                self._build_photo(self.background)
            except Exception as exc:                       # fișier ilizibil -> fundal simplu
                print("Fotografia de fundal nu a putut fi încărcată:", exc)
        if not self.photo:
            # fundal simplu: cer deschis și un sol simplu sub y = 0
            ax.set_facecolor("#e9f1fa")
            ax.add_patch(Rectangle((-6.0, -0.5), x_end + 6.0, 0.5, fc="#cfc6b8", ec="none", zorder=1))
            ax.plot([-6.0, x_end], [0, 0], color="#8a7f70", lw=1.5, zorder=1.2)
            for gx in np.arange(-6.0, x_end, 0.5):          # semnele de pe sol arată că omulețul înaintează
                ax.plot([gx, gx - 0.06], [0, -0.1], color="#a89c8c", lw=1, zorder=1.1)
        ax.set_aspect("equal", adjustable="box")
        ax.set_ylim(*self.VIEW)
        # membrele din partea stângă (în spate), în spatele trunchiului
        self.legL, = ax.plot([], [], "-", color=FAR, lw=7, solid_capstyle="round", zorder=4)
        self.footL, = ax.plot([], [], "-", color=FAR, lw=5, solid_joinstyle="round", zorder=4)
        self.armL, = ax.plot([], [], "-", color=FAR, lw=6, solid_capstyle="round", zorder=4)
        # trunchiul și capul
        self.trunk, = ax.plot([], [], "-", color=BODY, lw=14, solid_capstyle="round", zorder=5)
        self.neck, = ax.plot([], [], "-", color=SKIN, lw=7, zorder=5)
        self.head = Circle((0, 0), p.head_r, fc=SKIN, ec=BODY, lw=2, zorder=6)
        ax.add_patch(self.head)
        self.eye, = ax.plot([], [], "o", color=BODY, ms=3.5, zorder=7)
        # membrele din partea dreaptă (în față)
        self.legR, = ax.plot([], [], "-", color=NEAR, lw=8, solid_capstyle="round", zorder=8)
        self.footR, = ax.plot([], [], "-", color=NEAR, lw=6, solid_joinstyle="round", zorder=8)
        self.armR, = ax.plot([], [], "-", color=NEAR, lw=7, solid_capstyle="round", zorder=9)
        self.joints, = ax.plot([], [], "o", ms=6, mfc="white", mec=BODY, zorder=10)
        self.info = ax.text(0.98, 0.97, "", transform=ax.transAxes, fontsize=10, ha="right", va="top",
                            family="monospace", color=BODY)

    # ------------------------------------------------------------ fotografia
    PHOTO_PARALLAX = 0.75      # fotografia se mișcă cu 25 % din viteza de mers (pare departe)
    VIEW = (-0.12, 2.0)        # intervalul vertical vizibil [m]

    def _build_photo(self, path):
        """Fotografie reală ca fundal. Este repetată (normal + copie în oglindă),
        ca să poată derula fără o îmbinare vizibilă. Pixelii fotografiei se copiază
        direct în imaginea de pe ecran (fără redimensionare la fiecare cadru),
        ca animația să fie fluidă."""
        from PIL import Image, ImageOps
        im = Image.open(path).convert("RGB")
        w = Image.new("RGB", (im.width * 2, im.height))
        w.paste(im, (0, 0))
        w.paste(ImageOps.mirror(im), (im.width, 0))
        self.src = w                          # fotografia + oglinda ei, la rezoluția originală
        self._scaled = None
        self.photo = True
        self.ax.patch.set_visible(False)      # zona de desen e transparentă: se vede fotografia

    def _scale_photo(self, h, w):
        """Pregătește fotografia la înălțimea zonei de desen (h pixeli); se refac doar la redimensionare."""
        from PIL import Image
        if self._scaled == (h, w):
            return
        sw = max(1, int(round(self.src.width * h / self.src.height)))
        strip = np.asarray(self.src.resize((sw, h), Image.BILINEAR).convert("RGBA"))
        reps = int(np.ceil((w + 2) / sw)) + 1
        self.strip = np.ascontiguousarray(np.hstack([strip] * (reps + 1)))
        self.strip_px = sw                    # lățimea unei perioade (fotografie + oglindă) [pixeli]
        self._scaled = (h, w)

    def _paste_photo(self, canvas):
        """Copiază bucata vizibilă a fotografiei în imaginea figurii, sub omuleț."""
        if not self.photo:
            return
        buf = np.asarray(canvas.get_renderer().buffer_rgba())
        H, W = buf.shape[:2]
        self.ax.apply_aspect()                # poziția zonei de desen pentru limitele actuale
        box = self.ax.bbox                    # zona de desen, în pixeli (y măsurat de jos)
        x0, top = int(round(box.x0)), int(round(H - box.y1))
        h, w = int(round(box.height)), int(round(box.width))
        x0, top = max(0, x0), max(0, top)
        h, w = min(h, H - top), min(w, W - x0)
        if h <= 0 or w <= 0:
            return
        self._scale_photo(h, w)
        px_per_m = h / (self.VIEW[1] - self.VIEW[0])
        off = int(round((self._hx * (1 - self.PHOTO_PARALLAX) * px_per_m) % self.strip_px))
        buf[top:top + h, x0:x0 + w] = self.strip[:, off:off + w]

    def _apply_view(self, hx):
        """Camera centrată pe șold, lățimea imaginii potrivită ferestrei, fotografia derulată încet."""
        self._hx = hx
        hw = self.half_width()
        self.ax.set_xlim(hx - hw, hx + hw)

    MARGIN = 0.025             # marginea din jurul animației când graficele sunt ascunse
    MAX_HALF_W = 4.0           # cea mai mare lățime vizibilă [m] de fiecare parte a șoldului

    def half_width(self):
        """Jumătate din lățimea vizibilă [m], astfel încât imaginea să umple exact zona de desen."""
        pos = self.ax.get_position(original=True)
        w = pos.width * self.fig.get_figwidth()
        h = pos.height * self.fig.get_figheight()
        return float(np.clip(0.5 * (self.VIEW[1] - self.VIEW[0]) * w / max(h, 1e-6), 0.5, self.MAX_HALF_W))

    # ---------------------------------------------------- bara stărilor
    def _build_bar(self):
        """Bara de timp cu stările 0-6 din cursul C3 și bătăile muzicii."""
        ax, d = self.ax_bar, self.d
        t, s = d["t"], d["state"]
        start = 0
        for i in range(1, len(s) + 1):
            if i == len(s) or s[i] != s[start]:
                ax.axvspan(t[start], t[i - 1] + 1 / self.p.fps, color=STATE_COLORS[s[start]], lw=0)
                ax.text((t[start] + t[i - 1]) / 2, 0.5, str(s[start]), ha="center", va="center",
                        fontsize=7, color="white" if s[start] else BODY, fontweight="bold")
                start = i
        for k in range(1, int(d["duration"] / d["beat"]) + 1):    # bătăile muzicii
            ax.axvline(k * d["beat"], color="white", lw=0.6, alpha=0.7)
        ax.set_xlim(0, d["duration"])
        ax.set_ylim(0, 1)
        ax.set_yticks([])
        ax.set_xlabel("timp [s]   (numerele = stările din C3, liniile albe = bătăile muzicii)", fontsize=8)
        ax.tick_params(labelsize=7)
        self.bar_cursor = ax.axvline(0, color="#c0392b", lw=2.5)

    # ------------------------------------------------------------ graficele
    def _build_plots(self):
        """Graficele unghiurilor articulațiilor și al determinantului Jacobianului."""
        d, p = self.d, self.p
        t = d["t"]
        a = self.ax_ang
        a.plot(t, np.degrees(d["thR"]), color=NEAR, lw=1.6, label="șold θ (dreapta)")
        a.plot(t, np.degrees(d["zeR"]), color="#e67e22", lw=1.6, label="genunchi ζ (dreapta)")
        a.plot(t, np.degrees(d["thL"]), color=FAR, lw=1, ls="--", label="șold θ (stânga)")
        a.set_title("Unghiurile articulațiilor din cinematica inversă", fontsize=10)
        a.set_ylabel("grade", fontsize=8)
        a.legend(fontsize=7, loc="upper right", ncol=3, frameon=False)
        a.grid(alpha=0.3)
        a.tick_params(labelsize=7)
        a.set_xlim(0, d["duration"])
        self.ang_cursor = a.axvline(0, color="#c0392b", lw=1.5)
        self.ang_dots, = a.plot([], [], "o", color="#c0392b", ms=5)

        b = self.ax_det
        uL = p.u * p.L
        b.axhspan(-uL * EPS_SING, uL * EPS_SING, color="#e74c3c", alpha=0.15, lw=0,
                  label="zona singulară |sin ζ| < ε")
        b.plot(t, d["detR"], color=NEAR, lw=1.6, label="det J dreapta = uL·sin ζ")
        b.plot(t, d["detL"], color=FAR, lw=1, ls="--", label="det J stânga")
        g = d["guardR"]
        b.plot(t[g], d["detR"][g], ".", color="#c0392b", ms=4, label="s-au folosit Δθ, Δζ predeterminate")
        b.set_title("Determinantul Jacobianului (verificarea singularității)", fontsize=10)
        b.set_ylabel("m²", fontsize=8)
        b.legend(fontsize=6.5, loc="upper right", frameon=False)
        b.grid(alpha=0.3)
        b.tick_params(labelsize=7)
        b.set_xlim(0, d["duration"])
        b.set_ylim(-0.01, uL * 1.15)
        self.det_cursor = b.axvline(0, color="#c0392b", lw=1.5)

        c = self.ax_info
        c.axis("off")
        c.text(0, 0.5, f"u = {p.u:.2f} m   L = {p.L:.2f} m   pas = {d['S']:.2f} m\n"
                       f"{p.bpm:.0f} pași/min   {p.n_steps} pași",
               fontsize=8, va="center", family="monospace", color=BODY)

    # --------------------------------------------------------- actualizare
    def update(self, k):
        """Desenează cadrul k al mersului."""
        d = self.d
        k = int(np.clip(k, 0, len(d["t"]) - 1))
        t = d["t"][k]
        hip, sh, hd = d["hip"][k], d["shoulder"][k], d["head"][k]

        def pts(*names):                    # lista x și lista y ale punctelor numite
            arr = np.array([d[n][k] for n in names])
            return arr[:, 0], arr[:, 1]

        self.legR.set_data(*pts("hip", "kneeR", "ankR"))
        self.legL.set_data(*pts("hip", "kneeL", "ankL"))
        self.footR.set_data(*pts("ankR", "heelR", "toeR", "ankR"))
        self.footL.set_data(*pts("ankL", "heelL", "toeL", "ankL"))
        self.armR.set_data(*pts("shoulder", "elbR", "handR"))
        self.armL.set_data(*pts("shoulder", "elbL", "handL"))
        self.trunk.set_data([hip[0], sh[0]], [hip[1], sh[1]])
        self.neck.set_data([sh[0], hd[0]], [sh[1], hd[1]])
        self.head.center = (hd[0], hd[1])
        self.eye.set_data([hd[0] + 0.05], [hd[1] + 0.02])
        jx, jy = pts("hip", "kneeR", "ankR", "kneeL", "ankL", "shoulder", "elbR")
        self.joints.set_data(jx, jy)

        # camera urmărește șoldul (mediat); fotografia se mișcă mai încet (parallax)
        self._apply_view(d["cam"][k])

        if not self.show_plots:
            return
        thR, zeR = np.degrees(d["thR"][k]), np.degrees(d["zeR"][k])
        self.info.set_text(f"t = {t:5.2f} s\nθR = {thR:5.1f}°\nζR = {zeR:5.1f}°")
        self.bar_cursor.set_xdata([t, t])
        self.ang_cursor.set_xdata([t, t])
        self.det_cursor.set_xdata([t, t])
        self.ang_dots.set_data([t, t], [thR, zeR])
