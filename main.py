"""
Simulator de mers uman
Proiect pentru disciplina „Controlul mișcării biomecanice” (TUIASI).

Pornire:  python main.py
Se aleg viteza, numărul de pași și dimensiunile corpului, apoi se apasă PORNEȘTE.
"""
import os
import shutil
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.backends.backend_agg import FigureCanvasAgg

from gait import GaitParams, build_gait
from scene import Scene
from music import MusicPlayer

PLAIN = "Fără fotografie (fundal simplu)"
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp")

HERE = os.path.dirname(os.path.abspath(__file__))     # folderul proiectului


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Simulator de mers uman")
        self.geometry("1450x800")
        self.minsize(900, 500)
        self.player = MusicPlayer(os.path.join(HERE, "music_cache"))
        self.bg_dir = os.path.join(HERE, "backgrounds")
        os.makedirs(self.bg_dir, exist_ok=True)
        self.job = None            # bucla animației (None = oprită)
        self.data = None           # mersul calculat de build_gait()
        self.scene = None          # desenul (scene.py)
        self.last_k = 0            # ultimul cadru desenat
        self._build_controls()
        self._build_figure()
        self.preview()

    # --------------------------------------------------------------- meniul
    def _build_controls(self):
        """Meniul din stânga, cu bară de derulare dacă ecranul e prea mic."""
        # meniul derulabil: un canvas cu bară de derulare care conține panoul
        holder = ttk.Frame(self)
        holder.pack(side=tk.LEFT, fill=tk.Y)
        self.menu_canvas = tk.Canvas(holder, highlightthickness=0, borderwidth=0)
        bar = ttk.Scrollbar(holder, orient=tk.VERTICAL, command=self.menu_canvas.yview)
        self.menu_canvas.configure(yscrollcommand=bar.set)
        bar.pack(side=tk.RIGHT, fill=tk.Y)
        self.menu_canvas.pack(side=tk.LEFT, fill=tk.Y)
        panel = ttk.Frame(self.menu_canvas, padding=12)
        self.menu_canvas.create_window((0, 0), window=panel, anchor="nw")

        def fit(_e=None):
            self.menu_canvas.configure(scrollregion=self.menu_canvas.bbox("all"),
                                       width=panel.winfo_reqwidth())
        panel.bind("<Configure>", fit)

        def wheel(e):                         # rotița mouse-ului derulează meniul
            if e.num == 4:
                step = -1
            elif e.num == 5:
                step = 1
            else:
                step = -1 if e.delta > 0 else 1
            self.menu_canvas.yview_scroll(step * 2, "units")

        def on_enter(_e):
            self.menu_canvas.bind_all("<MouseWheel>", wheel)
            self.menu_canvas.bind_all("<Button-4>", wheel)
            self.menu_canvas.bind_all("<Button-5>", wheel)

        def on_leave(_e):
            for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                self.menu_canvas.unbind_all(ev)
        holder.bind("<Enter>", on_enter)
        holder.bind("<Leave>", on_leave)

        self.v_bpm = tk.DoubleVar(value=100)
        self.v_steps = tk.IntVar(value=8)
        self.v_len = tk.DoubleVar(value=0.60)
        self.v_u = tk.DoubleVar(value=0.45)
        self.v_L = tk.DoubleVar(value=0.43)
        self.v_music = tk.BooleanVar(value=True)
        self.v_plots = tk.BooleanVar(value=False)
        photos = self._photos()
        self.v_bg = tk.StringVar(value=photos[0] if photos else PLAIN)

        self._slider(panel, "Viteză (pași/min)", self.v_bpm, 60, 150, 1, "{:.0f}")
        self._slider(panel, "Număr de pași", self.v_steps, 2, 50, 1, "{:.0f}")
        self._slider(panel, "Lungimea pasului [m]", self.v_len, 0.30, 0.80, 0.01, "{:.2f}")
        self._slider(panel, "Coapsa u [m]", self.v_u, 0.35, 0.55, 0.01, "{:.2f}")
        self._slider(panel, "Gamba L [m]", self.v_L, 0.35, 0.55, 0.01, "{:.2f}")

        ttk.Label(panel, text="Fundal").pack(anchor="w", pady=(12, 0))
        # listă derulantă: întâi „+ Adaugă fotografie...”, apoi fiecare fotografie cu ✕ (ștergere)
        self.bg_btn = ttk.Button(panel, command=self.open_bg_list)
        self.bg_btn.pack(fill=tk.X)
        self.bg_popup = None
        self._refresh_bgs()

        ttk.Checkbutton(panel, text="Muzică (bătaie = pas)", variable=self.v_music).pack(anchor="w", pady=(12, 0))
        ttk.Checkbutton(panel, text="Afișează graficele", variable=self.v_plots,
                        command=self.rebuild_scene).pack(anchor="w", pady=(4, 0))

        style = ttk.Style(self)
        style.configure("Run.TButton", font=("Segoe UI", 13, "bold"), padding=8)
        ttk.Button(panel, text="▶  PORNEȘTE", style="Run.TButton", command=self.run).pack(fill=tk.X, pady=(14, 4))
        ttk.Button(panel, text="■  Oprește", command=self.stop).pack(fill=tk.X, pady=2)
        ttk.Button(panel, text="Salvează ca GIF", command=self.save_gif).pack(fill=tk.X, pady=(12, 2))

    def _slider(self, parent, text, var, lo, hi, res, fmt):
        """Un glisor cu eticheta și valoarea curentă; la eliberare recalculează mersul."""
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=(8, 0))
        ttk.Label(row, text=text).pack(side=tk.LEFT)
        val = ttk.Label(row, text=fmt.format(var.get()), width=5, anchor="e")
        val.pack(side=tk.RIGHT)

        def changed(_):
            x = round(float(var.get()) / res) * res
            var.set(int(x) if isinstance(var, tk.IntVar) else x)
            val.config(text=fmt.format(var.get()))

        s = ttk.Scale(parent, from_=lo, to=hi, variable=var, command=changed, length=230)
        s.pack(fill=tk.X)
        s.bind("<ButtonRelease-1>", lambda e: self.preview())

    # -------------------------------------------------------------- fundalul
    def _photos(self):
        """Fotografiile din folderul backgrounds."""
        return sorted(f for f in os.listdir(self.bg_dir) if f.lower().endswith(IMG_EXT))

    def _refresh_bgs(self):
        """Afișează fundalul ales pe butonul listei."""
        name = self.v_bg.get()
        short = name if len(name) <= 30 else name[:27] + "..."
        self.bg_btn.config(text=f"{short}   ▾")

    def open_bg_list(self):
        """Deschide lista fundalurilor sub buton."""
        self.close_bg_list()
        pop = tk.Toplevel(self)
        pop.overrideredirect(True)                     # fără bară de titlu: arată ca o listă derulantă
        pop.configure(bg="#b0b0b0")
        box = tk.Frame(pop, bg="white")
        box.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
        self.bg_popup = pop
        font = ("Segoe UI", 10)

        def row(text, on_click, bold=False, deletable=False, selected=False):
            """Un rând din listă; opțional cu ✕ pentru ștergere."""
            base = "#dbe8fb" if selected else "white"
            r = tk.Frame(box, bg=base)
            r.pack(fill=tk.X)
            lab = tk.Label(r, text=text, bg=base, anchor="w", padx=8, pady=5,
                           font=(font[0], font[1], "bold") if bold else font)
            lab.pack(side=tk.LEFT, fill=tk.X, expand=True)
            parts = [r, lab]
            if deletable:
                x = tk.Label(r, text="✕", bg=base, fg="#888888", padx=10, cursor="hand2", font=font)
                x.pack(side=tk.RIGHT)
                x.bind("<Enter>", lambda e: x.config(fg="#d62d20"))
                x.bind("<Leave>", lambda e: x.config(fg="#888888"))
                x.bind("<Button-1>", lambda e: (self.close_bg_list(), self.delete_bg(text)) and "break")
                parts.append(x)
            for w in (r, lab):
                w.bind("<Button-1>", lambda e: (self.close_bg_list(), on_click()) and "break")

            def hover(on):
                for w in parts:
                    w.config(bg="#eef3fb" if on and not selected else base)
            r.bind("<Enter>", lambda e: hover(True))
            r.bind("<Leave>", lambda e: hover(False))

        row("+  Adaugă fotografie...", self.add_bg, bold=True)
        tk.Frame(box, height=1, bg="#dddddd").pack(fill=tk.X)
        current = self.v_bg.get()
        for name in self._photos() + [PLAIN]:
            row(name, lambda n=name: self.select_bg(n), deletable=(name != PLAIN),
                selected=(name == current))

        pop.update_idletasks()
        x = self.bg_btn.winfo_rootx()
        y = self.bg_btn.winfo_rooty() + self.bg_btn.winfo_height()
        w = max(self.bg_btn.winfo_width(), pop.winfo_reqwidth())
        pop.geometry(f"{w}x{pop.winfo_reqheight()}+{x}+{y}")
        pop.lift()
        pop.focus_force()
        pop.grab_set()                                 # un clic în altă parte închide lista

        def outside(e):
            if self.bg_popup is None:
                return
            px, py = pop.winfo_rootx(), pop.winfo_rooty()
            if not (px <= e.x_root < px + pop.winfo_width() and py <= e.y_root < py + pop.winfo_height()):
                self.close_bg_list()
        pop.bind("<Button-1>", outside, add="+")
        pop.bind("<Escape>", lambda e: self.close_bg_list())

    def close_bg_list(self):
        """Închide lista fundalurilor."""
        if self.bg_popup is not None:
            try:
                self.bg_popup.grab_release()
                self.bg_popup.destroy()
            except tk.TclError:
                pass
            self.bg_popup = None

    def select_bg(self, name):
        """Alege fundalul `name` și redesenează."""
        self.v_bg.set(name)
        self._refresh_bgs()
        self.rebuild_scene()

    def background(self):
        """Calea fotografiei alese, sau None pentru fundalul simplu."""
        b = self.v_bg.get()
        return None if b == PLAIN else os.path.join(self.bg_dir, b)

    def add_bg(self):
        """Adaugă o fotografie: o copiază în folderul backgrounds și o selectează."""
        path = filedialog.askopenfilename(title="Alege o fotografie de peisaj",
                                          filetypes=[("Imagini", "*.jpg *.jpeg *.png *.webp *.bmp"),
                                                     ("Toate fișierele", "*.*")])
        if not path:
            return
        dest = os.path.join(self.bg_dir, os.path.basename(path))
        if os.path.abspath(path) != os.path.abspath(dest):
            shutil.copy2(path, dest)          # păstrăm o copie în proiect
        self.v_bg.set(os.path.basename(path))
        self._refresh_bgs()
        self.rebuild_scene()

    def delete_bg(self, name):
        """Șterge o fotografie (✕ de lângă ea în listă)."""
        if name == PLAIN:
            return
        if not messagebox.askyesno("Ștergere fundal",
                                   f'Ștergi „{name}” din folderul backgrounds?\nAcțiunea nu poate fi anulată.'):
            return
        try:
            os.remove(os.path.join(self.bg_dir, name))
        except OSError as exc:
            messagebox.showerror("Ștergere fundal", f"Fișierul nu a putut fi șters:\n{exc}")
            return
        if self.v_bg.get() == name:                    # s-a șters chiar fotografia afișată
            photos = self._photos()
            self.v_bg.set(photos[0] if photos else PLAIN)
            self._refresh_bgs()
            self.rebuild_scene()

    # -------------------------------------------------------------- figura
    def _build_figure(self):
        """Zona de desen matplotlib din dreapta ferestrei."""
        self.fig = Figure(figsize=(12, 7), dpi=90)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        # la fiecare redesenare completă (prima afișare, redimensionare...) se desenează și omulețul
        self.canvas.mpl_connect("draw_event", self._on_draw)

    def _on_draw(self, _event):
        if self.scene is not None and self.scene.fast:
            self.scene.after_full_draw(self.canvas)

    def _new_scene(self):
        self.scene = Scene(self.fig, self.data, fast=True, background=self.background(),
                           show_plots=self.v_plots.get())

    def rebuild_scene(self):
        """Fundal nou sau grafice pornite/oprite: redesenează, chiar și în timpul rulării."""
        if self.data is None or self.job is None:
            self.preview()
            return
        self._new_scene()
        self.scene.update(min(self.last_k, len(self.data["t"]) - 1))
        self.scene.capture(self.canvas)

    # ------------------------------------------------------------- acțiuni
    def params(self):
        """Parametrii mersului, citiți din glisoare."""
        return GaitParams(bpm=self.v_bpm.get(), n_steps=int(self.v_steps.get()),
                          step_len=self.v_len.get(), u=self.v_u.get(), L=self.v_L.get())

    def preview(self):
        """Calculează mersul și afișează primul cadru."""
        if self.job is not None:
            return
        self.data = build_gait(self.params())
        self._new_scene()
        self.scene.update(0)
        self.scene.capture(self.canvas)

    def run(self):
        """PORNEȘTE: calculează mersul, pornește muzica și bucla animației."""
        self.stop()
        self.preview()
        self.audio_sync = False
        if self.v_music.get() and self.player.backend:
            path = self.player.prepare(self.data["params"].bpm, self.data["duration"])
            self.player.play(path)
            self.audio_sync = self.player.backend == "pygame"
        self.t0 = time.perf_counter()
        self.last_now = 0.0
        self.last_k = -1
        self.tick()

    def clock(self):
        """Timpul animației. Cu muzică, urmează poziția muzicii, astfel încât
        pașii și ritmul rămân împreună chiar dacă sunetul pornește cu întârziere."""
        now = time.perf_counter() - self.t0
        if self.audio_sync:
            pos = self.player.position()
            if pos is None:                       # sunetul nu a pornit încă
                if now < 2.0:
                    self.t0 = time.perf_counter()
                    return 0.0
                self.audio_sync = False           # poziția nu e disponibilă -> timp real
            else:
                err = pos - now
                if abs(err) > 0.25:               # diferență mare (de ex. la pornire): salt direct
                    self.t0 -= err
                else:                             # diferență mică: corecție lentă, fără sacadări
                    self.t0 -= 0.02 * err         # (poziția muzicii se actualizează în salturi)
                now = time.perf_counter() - self.t0
        now = max(now, self.last_now)             # timpul nu merge niciodată înapoi
        self.last_now = now
        return now

    def tick(self):
        """Un pas al buclei animației: alege cadrul după ceas și îl desenează."""
        d = self.data
        now = self.clock()
        fps = d["params"].fps
        n = len(d["t"])
        k = min(int(now * fps + 1e-6), n - 1)
        if k != self.last_k:            # cadrul ales după ceas -> rămâne pe ritm
            self.scene.update(k)
            self.scene.blit(self.canvas)
            self.last_k = k
        if now * fps >= n:              # sfârșitul mersului
            self.job = None
            self.player.stop()
            return
        self.job = self.after(2, self.tick)

    def stop(self):
        """Oprește animația și muzica."""
        if self.job is not None:
            self.after_cancel(self.job)
            self.job = None
        self.player.stop()

    def save_gif(self):
        """Salvează animația ca GIF în folderul exports (fără sunet)."""
        self.stop()
        from PIL import Image
        self.config(cursor="watch")
        self.update_idletasks()
        data = self.data
        fig = Figure(figsize=(12, 7), dpi=70)
        FigureCanvasAgg(fig)
        sc = Scene(fig, data, fast=True, background=self.background(), show_plots=self.v_plots.get())
        frames = []
        for k in range(0, len(data["t"]), 2):          # 25 de cadre pe secundă
            sc.update(k)
            sc.draw_frame(fig.canvas)
            w, h = fig.canvas.get_width_height()
            img = Image.frombuffer("RGBA", (w, h), fig.canvas.buffer_rgba()).convert("RGB")
            frames.append(img.convert("P", palette=Image.ADAPTIVE, colors=128))
        os.makedirs(os.path.join(HERE, "exports"), exist_ok=True)
        p = data["params"]
        name = f"mers_{int(p.bpm)}bpm_{p.n_steps}pasi.gif"
        path = os.path.join(HERE, "exports", name)
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=40, loop=0)
        self.config(cursor="")
        messagebox.showinfo("Salvează ca GIF", f"Salvat: exports/{name}")

    def destroy(self):
        self.stop()
        super().destroy()


if __name__ == "__main__":
    App().mainloop()
