"""
Ritmul de fundal, generat în Python astfel încât tempoul să fie exact viteza de mers:
1 bătaie = 1 pas, iar fiecare contact al călcâiului cu solul cade pe toba mare.

Redarea se face cu pygame. Ceasul animației este luat din poziția muzicii
(pygame spune de cât timp se redă piesa), deci mersul și ritmul nu se pot
desincroniza. Fără pygame, pe Windows fișierul WAV este redat prin winsound.
"""
import os
import sys
import wave
import numpy as np

SR = 22050          # frecvența de eșantionare [eșantioane/s]
CHORDS = [  # nota de bază (bas) și notele acordului, în Hz
    (110.00, (220.00, 261.63, 329.63)),   # La minor
    (87.31, (174.61, 220.00, 261.63)),    # Fa
    (130.81, (261.63, 329.63, 392.00)),   # Do
    (98.00, (196.00, 246.94, 293.66)),    # Sol
]
MELODY = [440.00, 523.25, 659.25, 587.33, 523.25, 440.00, 392.00, 440.00]


def _env(n, decay):
    """Anvelopă exponențială: sunetul se stinge treptat (constanta de timp `decay` [s])."""
    t = np.arange(n) / SR
    return np.exp(-t / decay)


def synth_track(bpm, duration):
    """Întoarce o pistă mono float32 de `duration` secunde, la `bpm` bătăi pe minut."""
    beat = 60.0 / bpm
    n = int((duration + 1.0) * SR)
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(7)

    def add(sig, start):
        """Adaugă semnalul `sig` în pistă, începând de la momentul `start` [s]."""
        i = int(start * SR)
        if i >= n:
            return
        j = min(n, i + len(sig))
        out[i:j] += sig[: j - i]

    # instrumentele
    kn = int(0.30 * SR)
    tk = np.arange(kn) / SR
    # toba mare (kick), audibilă și în difuzoarele de laptop: pornește de la 220 Hz și coboară la 60 Hz
    kick = np.sin(2 * np.pi * (60 * tk + 160 * 0.03 * (1 - np.exp(-tk / 0.03)))) * _env(kn, 0.12)
    # „tap”-ul pasului, la fiecare pas: un clic scurt și clar + o bufnitură joasă
    tn = int(0.08 * SR)
    tt = np.arange(tn) / SR
    tap = (np.convolve(rng.standard_normal(tn), [1, -1], "same") * _env(tn, 0.008) * 0.5
           + np.sin(2 * np.pi * 180 * tt) * _env(tn, 0.03))
    cn = int(0.18 * SR)
    clap = rng.standard_normal(cn) * _env(cn, 0.05)
    clap = np.convolve(clap, [0.5, 0, -0.5], "same")            # zgomot mai strălucitor (bătaie din palme)
    hn = int(0.05 * SR)
    hat = np.diff(rng.standard_normal(hn + 1)) * _env(hn, 0.012)  # cinel scurt (hi-hat)

    n_beats = int(duration / beat) + 2
    for k in range(n_beats):
        t = k * beat
        bar, pos = divmod(k, 4)                                 # măsura și bătaia din măsură
        root, chord = CHORDS[bar % 4]
        add(0.9 * kick, t)                                      # toba mare la fiecare pas
        add(0.45 * tap, t)                                      # „tap”-ul la fiecare pas
        if pos in (1, 3):
            add(0.25 * clap, t)                                 # bătaie din palme pe timpii 2 și 4
        add(0.05 * hat, t + beat / 2)                           # cinel încet, între pași
        bl = int(beat * 0.9 * SR)                               # basul
        tb = np.arange(bl) / SR
        f = root * (2 if pos == 3 else 1)
        bass = (np.sign(np.sin(2 * np.pi * f * tb)) * 0.3 + np.sin(2 * np.pi * f * tb)) * _env(bl, beat * 0.5)
        add(0.22 * bass, t)
        if pos == 0:                                            # acord lung și încet, o dată pe măsură
            pl = int(4 * beat * SR)
            tp = np.arange(pl) / SR
            pad = sum(np.sin(2 * np.pi * fr * tp) for fr in chord) / 3
            pad *= np.minimum(1, tp / 0.3) * np.exp(-tp / (4 * beat))
            add(0.12 * pad, t)
        if k >= 4:                                              # o notă de melodie la fiecare pas
            ml = int(beat * 0.8 * SR)
            tm = np.arange(ml) / SR
            fm = MELODY[k % len(MELODY)]
            add(0.08 * np.sin(2 * np.pi * fm * tm) * _env(ml, beat * 0.35), t)

    fade = int(0.8 * SR)
    out[-fade:] *= np.linspace(1, 0, fade)                      # sunetul se stinge la final
    out /= max(1e-9, np.abs(out).max()) / 0.85                  # normalizare (vârful la 85 %)
    return out


def write_wav(path, signal):
    """Salvează semnalul ca fișier WAV mono pe 16 biți."""
    data = (np.clip(signal, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


class MusicPlayer:
    """Redă ritmul cu pygame; dacă pygame lipsește sau nu poate porni,
    pe Windows îl redă cu winsound (inclus în Python)."""

    def __init__(self, folder):
        self.folder = folder
        self.backend = None
        try:
            os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
            import pygame
            try:
                pygame.mixer.init(buffer=512)     # buffer mic -> poziția muzicii mai precisă
            except Exception:
                pygame.mixer.init()
            self.mixer = pygame.mixer
            self.backend = "pygame"
        except Exception:
            if sys.platform.startswith("win"):
                import winsound
                self.winsound = winsound
                self.backend = "winsound"

    def prepare(self, bpm, duration):
        """Generează ritmul ca fișier WAV (refolosit dacă există deja)."""
        os.makedirs(self.folder, exist_ok=True)
        path = os.path.join(self.folder, f"beat_{int(round(bpm))}bpm_{duration:.1f}s.wav")
        if not os.path.exists(path):
            write_wav(path, synth_track(bpm, duration))
        return path

    def play(self, path):
        """Pornește redarea fișierului."""
        if self.backend == "pygame":
            self.mixer.music.load(path)
            self.mixer.music.play()
        elif self.backend == "winsound":
            self.winsound.PlaySound(path, self.winsound.SND_FILENAME | self.winsound.SND_ASYNC)

    def position(self):
        """Câte secunde de muzică s-au redat (doar cu pygame), sau None dacă nu se știe."""
        if self.backend != "pygame":
            return None
        ms = self.mixer.music.get_pos()
        return ms / 1000.0 if ms > 0 else None

    def stop(self):
        """Oprește muzica."""
        try:
            if self.backend == "pygame":
                self.mixer.music.stop()
            elif self.backend == "winsound":
                self.winsound.PlaySound(None, self.winsound.SND_PURGE)
        except Exception:
            pass
