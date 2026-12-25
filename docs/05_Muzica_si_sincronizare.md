# 5. Muzica și sincronizarea

<div align="justify">

[← Stările 0-6](04_Stari_0-6.md) · [Exploratorul interactiv →](index.html)

## 5.1 Ideea

Tempoul muzicii este egal cu viteza de mers: **1 bătaie = 1 pas**. La 100 de pași/min, o bătaie durează
$T = 60/100 = 0{,}6$ s, exact cât un pas din `gait.py`. Fiecare contact al călcâiului cu solul cade pe
toba mare.

## 5.2 Generarea sunetului (`synth_track`)

Sunetul nu vine dintr-un fișier audio; este calculat numeric, la 22 050 de eșantioane pe secundă. Pentru
fiecare bătaie $k$, la momentul $`t_k = k\,T`$, se adună:

| Instrument | Când | Cum se obține |
|:---|:---|:---|
| Toba mare (kick) | la fiecare pas | sinusoidă cu frecvența care scade de la 220 Hz la 60 Hz, cu stingere exponențială |
| „Tap”-ul pasului | la fiecare pas | clic scurt (zgomot derivat) + bufnitură de 180 Hz |
| Bătaie din palme | timpii 2 și 4 ai fiecărei măsuri | zgomot cu stingere rapidă |
| Cinel (hi-hat) | între pași | zgomot foarte scurt, încet |
| Bas | la fiecare pas | nota de bază a acordului (La minor, Fa, Do, Sol) |
| Acord lung | o dată pe măsură (4 pași) | trei sinusoide ale acordului |
| Melodie | la fiecare pas, de la al 5-lea | o notă din secvența melodiei |

Stingerea fiecărui sunet este o anvelopă exponențială $e^{-t/\tau_s}$. La final, semnalul este normalizat
(vârful la 85 %) și salvat ca fișier WAV în `music_cache/`. Un fișier cu aceeași viteză și durată se
refolosește.

## 5.3 De ce pașii nu se pot desincroniza

**1. Fiecare pas durează exact o bătaie.** Cadrele sunt alese la momente globale exacte, $t_i = i/50$ s,
iar segmentele mersului încep la multipli exacți de $T$. Contactele călcâiului cad la
$t = 2T, 3T, \dots$, fără nicio abatere, oricâți pași ar fi.

**2. Ceasul animației urmează muzica** (`main.py`, funcția `clock`). Cu pygame, aplicația citește cât s-a
redat din piesă și ajustează ceasul animației:
- dacă sunetul pornește cu întârziere, animația îl așteaptă (cel mult 2 s);
- o diferență mare (peste 0,25 s) se corectează imediat;
- o diferență mică se corectează lin, cu 2 % la fiecare pas al buclei, pentru că pygame raportează poziția
  în salturi;
- timpul animației nu merge niciodată înapoi.

Fără pygame, pe Windows sunetul se redă prin `winsound`, iar animația merge după ceasul calculatorului.

**3. Cadrul desenat** se alege din ceas: $k = \lfloor t \cdot 50 \rfloor$. Dacă un cadru durează mai mult
de desenat, se sare la cadrul corect, deci întârzierile nu se acumulează.

[← Stările 0-6](04_Stari_0-6.md) · [Exploratorul interactiv →](index.html)

</div>
