# 4. Stările 0-6: calculele pas cu pas

<div align="justify">

[← Modelul matematic](03_Model_matematic.md) · [Următorul: Muzica și sincronizarea →](05_Muzica_si_sincronizare.md)

Toate numerele din acest document sunt calculate de cod (`gait.py`) cu valorile implicite ale aplicației:
100 de pași/min, 8 pași, pasul de 0,60 m, $u$ = 0,45 m, $L$ = 0,43 m. Figurile sunt generate de
`tools/genereaza_figuri.py`. În **[exploratorul interactiv](index.html)** se pot parcurge toate
cadrele, cu aceleași calcule pentru oricare moment.

## Cuprins

1. [Mărimile de bază](#41-mărimile-de-bază)
2. [Linia timpului](#42-linia-timpului)
3. [Starea 0: stă în picioare](#43-starea-0-stă-în-picioare)
4. [Șoldul: pendulul inversat](#44-șoldul-pendulul-inversat-stările-1-6)
5. [Starea 1: se ridică piciorul drept](#45-starea-1-se-ridică-piciorul-drept)
6. [Starea 2: piciorul drept în balans](#46-starea-2-înclinare-înainte-piciorul-drept-în-balans)
7. [Starea 3: piciorul drept aterizează](#47-starea-3-piciorul-drept-aterizează)
8. [Stările 4-6: piciorul stâng](#48-stările-4-6-piciorul-stâng)
9. [Primul și ultimul pas](#49-primul-și-ultimul-pas)
10. [Rezultatul: unghiurile în timp](#410-rezultatul-unghiurile-în-timp)

## 4.1 Mărimile de bază

Se calculează o singură dată, la începutul funcției `build_gait()`:

| Mărime | Formula | Valoare |
|:---|:---|:---|
| Durata unui pas (= o bătaie) | $T = 60 / \text{bpm}$ | 0,600 s |
| Lungimea pasului | $S$ (distanța dintre glezne la contactul călcâiului) | 0,600 m |
| Distanța șold-gleznă a piciorului de sprijin (genunchi îndoit 14°) | $R = \sqrt{u^2 + L^2 + 2uL\cos 14°}$ | 0,8734 m |
| Picior drept | $`R_s = 0{,}99999\,(u+L)`$ | 0,8800 m |
| Distanța maximă a piciorului în balans (genunchi la 6°) | $R_{sw} = \sqrt{u^2 + L^2 + 2uL\cos 6°}$ | 0,8788 m |
| Unghiul maxim al piciorului de sprijin | $\alpha_m = \arcsin\big(\tfrac{S/2}{R}\big)$ | 0,3506 rad = 20,09° |
| Partea din pas cu ridicarea călcâiului | $\tau_h$ | 0,18 |

$R$ vine din teorema cosinusului în triunghiul șold-genunchi-gleznă. La contactul călcâiului, ambele
glezne sunt la distanța $R$ de șold, iar șoldul este exact la mijloc, deci $\sin\alpha_m = (S/2)/R$.

## 4.2 Linia timpului

Mersul este o listă de segmente, **fiecare lung de exact o bătaie** $T$:

```
[Starea 0] [pas 1: dreptul] [pas 2: stângul] ... [pas 8: stângul] [Starea 0]
```

Fiecare pas este împărțit, după progresul $\tau \in [0, 1)$, în trei stări:

| Progresul pasului $\tau$ | Piciorul drept în balans | Piciorul stâng în balans |
|:---|:---|:---|
| $0 \le \tau < 0{,}18$ | Starea 1 | Starea 4 |
| $0{,}18 \le \tau < 0{,}8$ | Starea 2 | Starea 5 |
| $0{,}8 \le \tau < 1$ | Starea 3 | Starea 6 |

Cu 50 de cadre pe secundă, un pas are 30 de cadre: 6 în Starea 1, 18 în Starea 2, 6 în Starea 3.
Mersul de 8 pași are $(8 + 2) \cdot 0{,}6 = 6$ s, adică 300 de cadre.

Cadrele sunt alese după **timpul global** $t_i = i/50$ s (funcția `frame_times`), nu după un număr de
cadre pe segment. Așa nu apare nicio deriva, iar fiecare contact al călcâiului cade exact pe o bătaie a
muzicii.

> **Mers continuu.** Stările pot descrie și un mers „pas cu pas”, cu opriri. Aici mersul este
> continuu: piciorul care aterizează în Starea 3 devine piciorul de sprijin în Starea 4. Ordinea și
> sensul stărilor rămân aceleași: ridicare, balans cu înclinarea corpului, aterizare, apoi oglinda
> pentru celălalt picior.

## 4.3 Starea 0: stă în picioare

![Starea 0](img/stare_0.png)

**Ce se dă:** ambele glezne pe sol, la $(0,\ h_a)$; șoldul deasupra lor, la înălțimea $h_a + R_s$.

**Calcul:** ținta fiecărei glezne față de șold este $(0,\ -R_s)$, adică un picior complet întins.
Cinematica inversă o aduce întâi pe cercul de atingere $`0{,}9995\,(u+L)`$ (Pasul A din 3.4), apoi
îndoaie genunchiul cât să scurteze piciorul exact atât:

| Mărime | Valoare |
|:---|:---|
| $\zeta$ | 2,86° |
| $\theta = \zeta/2$ | 1,40° |
| $\det J = uL\sin\zeta$ | 0,0097 m² |
| metoda | **incremente predeterminate** ($\vert\sin\zeta\vert = 0{,}05 < 0{,}06$) |

Aceasta este singularitatea modelului: piciorul aproape drept nu poate folosi $J^{-1}$.

## 4.4 Șoldul: pendulul inversat (stările 1-6)

În timpul unui pas, piciorul de sprijin stă cu glezna fixă în punctul $a$ (pe $x$), iar șoldul se mișcă pe
un arc de cerc în jurul ei:

```math
\text{șold} = \big(a + r\sin\alpha,\ \ h_a + r\cos\alpha\big)
```

unde $\alpha$ este unghiul piciorului de sprijin față de verticală (negativ = șoldul în spatele gleznei),
iar $r = R$ în pașii din mijloc.

**Pașii din mijloc: dinamica pendulului.** Corpul este un pendul inversat de lungime $R$:

```math
\ddot\alpha = \frac{g}{R}\sin\alpha, \qquad \alpha(0) = -\alpha_m, \qquad \alpha(T) = +\alpha_m
```

Ecuația se integrează numeric cu **pas de 1 ms** (Euler semi-implicit):

```math
\omega_{k+1} = \omega_k + \frac{g}{R}\sin\alpha_k\,\Delta t, \qquad \alpha_{k+1} = \alpha_k + \omega_{k+1}\,\Delta t
```

Viteza unghiulară inițială $\omega_0$ nu se cunoaște. Din conservarea energiei,
$\omega^2 = \omega_0^2 - \frac{2g}{R}(\cos\alpha - \cos\alpha_m)$, iar pendulul trece de vârf doar dacă

```math
\omega_0 > \omega_{crit} = \sqrt{\frac{2g}{R}\,(1 - \cos\alpha_m)} = 1{,}169\ \text{rad/s}
```

Funcția `pendulum_alpha()` caută prin **bisecție** (50 de iterații) valoarea $\omega_0$ pentru care
pendulul ajunge de la $-\alpha_m$ la $+\alpha_m$ în exact $T = 0{,}6$ s. Rezultatul:

| Mărime | Valoare |
|:---|:---|
| $\omega_0$ (la contactul călcâiului) | 1,538 rad/s |
| $\omega$ în vârf ($\alpha = 0$) | 0,999 rad/s |
| Înălțimea șoldului la contactul călcâiului, $h_a + R\cos\alpha_m$ | 0,900 m |
| Înălțimea șoldului în vârf, $h_a + R$ | 0,953 m |

Pendulul încetinește până în vârf și accelerează la coborâre, iar șoldul urcă și coboară cu 5,3 cm la
fiecare pas, ca în mersul real.

![Pendulul inversat](img/pendul.png)

## 4.5 Starea 1: se ridică piciorul drept

![Starea 1](img/stare_1.png)

**Ce se întâmplă:** piciorul stâng este de sprijin (glezna la $a = 1{,}2$ m), iar șoldul începe arcul
pendulului din spate. Piciorul drept, aflat în urmă (glezna la $b = 0{,}6$ m), **își ridică călcâiul**,
rotindu-se în jurul vârfului, care rămâne pe sol.

**Calculul gleznei drepte** ($0 \le \tau \le 0{,}18$):

```math
\beta = \beta_0 \cdot \text{smooth}\!\left(\frac{\tau}{\tau_h}\right), \qquad \beta_0 = 25°,
\qquad \text{smooth}(s) = s^3(10 - 15s + 6s^2)
```

```math
\mathbf{v} = (b + l_f,\ 0), \qquad \text{gleznă} = \mathbf{v} - R_{cw}(\beta)\begin{bmatrix} l_f\\ -h_a\end{bmatrix}
```

Funcția „smooth” pornește și se oprește lin (viteză și accelerație zero la capete). Dacă șoldul se
îndepărtează prea repede și distanța șold-gleznă ar depăși $R_{sw}$, talpa se rotește suplimentar cu câte
1° (până la cel mult 70°).

**Exemplu: cadrul 93** ($t$ = 1,86 s, $\tau$ = 0,10):

| Pas | Calcul | Rezultat |
|:---|:---|:---|
| Unghiul pendulului | integrarea numerică | $\alpha = -15{,}2°$ |
| Șoldul | $(1{,}2 + 0{,}8734\sin(-15{,}2°),\ 0{,}08 + 0{,}8734\cos(-15{,}2°))$ | (0,971; 0,923) m |
| Unghiul tălpii | $25° \cdot \text{smooth}(0{,}10/0{,}18) = 25° \cdot 0{,}603$ | $\beta = 15{,}1°$ |
| Vârful | $(0{,}6 + 0{,}15,\ 0)$ | (0,750; 0) m |
| Glezna dreaptă | $`\mathbf{v} - R_{cw}(15{,}1°)\,[0{,}15;\ -0{,}08]`$ | (0,626; 0,116) m |
| Cinematica inversă, dreptul | ținta față de șold: (−0,345; −0,807) | $\theta_R = -18{,}9°$, $\zeta_R = 8{,}7°$, $\det J = 0{,}029$ |
| Cinematica inversă, stângul | glezna fixă la (1,2; 0,08) | $\theta_L = 22{,}0°$, $\zeta_L = 14{,}0°$, $\det J = 0{,}047$ |

## 4.6 Starea 2: înclinare înainte, piciorul drept în balans

![Starea 2](img/stare_2.png)

**Ce se întâmplă:** corpul trece peste piciorul stâng (pendulul ajunge în vârf la $\tau = 0{,}5$), iar
piciorul drept se duce înainte pe un arc, de la poziția de la sfârșitul Stării 1, $\mathbf{P}_1$, până la
ținta $a + S = 1{,}8$ m.

**Calculul gleznei drepte** ($0{,}18 \le \tau < 1$), cu progresul arcului $\sigma = (\tau - \tau_h)/(1 - \tau_h)$:

```math
x = P_{1x} + (x_{țintă} - P_{1x})\cdot \text{hermite}(\sigma,\ 1{,}6)
```

```math
y = P_{1y} + (h_a - P_{1y})\cdot \text{smooth}(\sigma) + h\,\sin^{1{,}5}(\pi\sigma), \qquad h = 0{,}07\ \text{m}
```

```math
\text{hermite}(s, v_0) = v_0\,(s^3 - 2s^2 + s) + (3s^2 - 2s^3), \qquad
\beta = \beta_1\,\big(1 - \text{smooth}(\sigma)\big) - 12°\,\sin^2(\pi\sigma)\,\sigma
```

- `hermite` pornește cu panta 1,6 (piciorul are deja viteză după desprindere) și ajunge cu panta 0
  (aterizare lină).
- Termenul $h\sin^{1{,}5}(\pi\sigma)$ ridică piciorul cu cel mult 7 cm la mijlocul arcului.
- Talpa trece de la călcâiul ridicat ($\beta_1 = 24{,}9°$) la vârful ușor ridicat, apoi la talpa plată.

**Exemplu: cadrul 105** ($t$ = 2,10 s, $\tau$ = 0,50), cu $\mathbf{P}_1$ = (0,648; 0,136) m:

| Pas | Calcul | Rezultat |
|:---|:---|:---|
| Pendulul în vârf | $\alpha = 0$ | șoldul la (1,200; 0,953) m |
| Progresul arcului | $\sigma = (0{,}5 - 0{,}18)/0{,}82$ | 0,390 |
| Factorii | hermite = 0,570; smooth = 0,301; ridicare = 0,064 m | |
| Glezna dreaptă | $x = 0{,}648 + 1{,}152 \cdot 0{,}570$; $y = 0{,}136 - 0{,}056 \cdot 0{,}301 + 0{,}064$ | (1,305; 0,183) m |
| Cinematica inversă, dreptul | ținta față de șold: (0,105; −0,770) | $\theta_R = 35{,}0°$, $\zeta_R = 55{,}8°$, $\det J = 0{,}160$ |
| Verificare (cinematica directă) | genunchi $= 0{,}45(\sin 35°, -\cos 35°)$, gamba la $35{,}0° - 55{,}8° = -20{,}9°$ | glezna (0,105; −0,770) ✓ |
| Cinematica inversă, stângul | | $\theta_L = 6{,}8°$, $\zeta_L = 14{,}0°$ |

Aici genunchiul drept este aproape de flexia maximă (aproximativ 57°, atinsă puțin mai târziu), iar
determinantul este aproape de valoarea maximă: piciorul este departe de singularitate.

## 4.7 Starea 3: piciorul drept aterizează

![Starea 3](img/stare_3.png)

**Ce se întâmplă:** șoldul coboară pe partea din față a arcului, iar piciorul drept se întinde înainte și
aterizează la $x = 1{,}8$ m. Se folosesc aceleași formule ca în Starea 2 (σ aproape de 1), plus o
**corecție de accesibilitate**: dacă glezna ar fi mai departe de șold decât $R_{sw}$, se mută pe orizontală
până la distanța $R_{sw}$:

```math
\text{dacă } |\text{gleznă} - \text{șold}| > R_{sw}: \quad
x_{gleznă} = x_{șold} + \text{sign}(\Delta x)\sqrt{R_{sw}^2 - \Delta y^2}
```

**Exemplu: cadrul 117** ($t$ = 2,34 s, $\tau$ = 0,90):

| Pas | Calcul | Rezultat |
|:---|:---|:---|
| Pendulul | | $\alpha = 15{,}2°$, șoldul la (1,429; 0,923) m |
| Arcul | $\sigma$ = 0,878; hermite = 0,980 | glezna (1,777; 0,097) m |
| Distanța șold-gleznă | 0,896 m > $R_{sw}$ = 0,879 m | **corecție necesară** |
| Glezna corectată | $1{,}429 + \sqrt{0{,}879^2 - 0{,}826^2}$ | (1,728; 0,097) m |
| Cinematica inversă, dreptul | | $\theta_R = 22{,}9°$, $\zeta_R = 6{,}0°$, $\det J = 0{,}020$ |
| Cinematica inversă, stângul | | $\theta_L = -8{,}3°$, $\zeta_L = 14{,}0°$ |

Genunchiul drept ajunge la 6° (chiar deasupra zonei singulare de 3,4°). La $\tau = 1$, glezna dreaptă
este la ținta (1,8; 0,08), la distanța $R$ de șold, deci $\zeta_R = 14°$. Din acest moment piciorul drept
devine piciorul de sprijin.

## 4.8 Stările 4-6: piciorul stâng

Stările 4, 5 și 6 sunt **imaginile în oglindă** ale stărilor 1, 2 și 3: piciorul drept devine piciorul de
sprijin, iar stângul face pasul. Formulele sunt aceleași, cu indicii R și L schimbați între ei.

| | Starea 4 | Starea 5 | Starea 6 |
|:---|:---|:---|:---|
| Figura | ![Starea 4](img/stare_4.png) | ![Starea 5](img/stare_5.png) | ![Starea 6](img/stare_6.png) |
| Cadrul (exemplu) | 63 ($\tau$ = 0,10) | 75 ($\tau$ = 0,50) | 87 ($\tau$ = 0,90) |
| Sprijin / balans | dreptul / stângul | dreptul / stângul | dreptul / stângul |
| $\alpha$ | −15,2° | 0° | 15,2° |
| Piciorul în balans (θ, ζ) | (−18,9°; 8,7°) | (35,0°; 55,8°) | (22,9°; 6,0°) |
| Piciorul de sprijin (θ, ζ) | (22,0°; 14,0°) | (6,8°; 14,0°) | (−8,3°; 14,0°) |

Valorile sunt identice cu cele din stările 1-3: mersul este perfect simetric.

## 4.9 Primul și ultimul pas

**Primul pas** pornește din repaus (Starea 0), deci nu poate folosi pendulul cu viteza $\omega_0$. Se
folosește o lege pătratică:

```math
\alpha = \alpha_m\,\tau^2, \qquad r = R + (R_s - R)\big(1 - \text{smooth}(\tau/0{,}4)\big)
```

Corpul pornește cu viteza zero și accelerează, iar picioarele trec de la drepte ($R_s$) la ușor îndoite
($R$) în primele 40 % din pas. Piciorul drept face un pas de la 0 la $S$ = 0,6 m.

**Ultimul pas** aduce picioarele unul lângă altul:

```math
\alpha = -\alpha_m\,(1 - \tau)^2, \qquad r = R + (R_s - R)\,\text{smooth}\big((\tau - 0{,}55)/0{,}45\big)
```

Corpul încetinește până la oprire deasupra piciorului de sprijin, iar picioarele se întind la loc.
Urmează Starea 0 finală.

**Camera** urmărește media poziției șoldului pe durata unui pas, ca imaginea să se miște cu viteză
constantă (aproximativ 1,0 m/s), deși șoldul accelerează și încetinește la fiecare pas.

## 4.10 Rezultatul: unghiurile în timp

![Unghiurile articulațiilor](img/unghiuri.png)

- **Genunchiul de sprijin** rămâne la 14° (palierele de pe grafic).
- **Genunchiul în balans** urcă până la aproximativ 57° în Starea 2 (respectiv 5), apoi coboară la 6°
  înainte de aterizare.
- **Șoldul** oscilează între aproximativ −21° (piciorul în spate, la desprindere) și +39° (piciorul în
  față); la primul pas ajunge până la 42°.

[← Modelul matematic](03_Model_matematic.md) · [Următorul: Muzica și sincronizarea →](05_Muzica_si_sincronizare.md)

</div>
