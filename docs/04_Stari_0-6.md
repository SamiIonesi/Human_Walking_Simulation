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
5. [Starea 1: ridicarea piciorului drept](#45-starea-1-ridicarea-piciorului-drept)
6. [Starea 2: înclinare înainte, revenirea pe sol a piciorului drept](#46-starea-2-înclinare-înainte-revenirea-pe-sol-a-piciorului-drept)
7. [Starea 3: îndreptarea piciorului drept, piciorul stâng pornește înainte](#47-starea-3-îndreptarea-piciorului-drept-piciorul-stâng-pornește-înainte)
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

Fiecare pas este împărțit, după progresul $\tau \in [0, 1)$, în trei părți, fiecare cu starea ei:

| Partea pasului | Progresul $\tau$ | Pas cu piciorul drept (stângul e sprijin) | Pas cu piciorul stâng (dreptul e sprijin) |
|:---|:---|:---|:---|
| desprinderea: piciorul din spate își ridică călcâiul, celălalt tocmai a aterizat și se îndreaptă | $0 \le \tau < 0{,}18$ | Starea 6 | Starea 3 |
| ridicarea: talpa părăsește solul, genunchiul urcă înainte, corpul ajunge deasupra piciorului de sprijin ($\alpha = 0$) | $0{,}18 \le \tau < 0{,}5$ | Starea 1 | Starea 4 |
| înclinarea înainte ($\alpha > 0$) și revenirea pe sol a piciorului | $0{,}5 \le \tau < 1$ | Starea 2 | Starea 5 |

Cu 50 de cadre pe secundă, un pas are 30 de cadre: 6 de desprindere, 9 de ridicare și 15 de înclinare
cu aterizare. Mersul de 8 pași are $(8 + 2) \cdot 0{,}6 = 6$ s, adică 300 de cadre, iar stările urmează
ciclul (pentru 8 pași)

```
0, 1, 2, 3, 4, 5, 6, 1, 2, 3, 4, 5, 6, ..., 3, 4, 5, 0
```

Primul pas pornește din Starea 0, cu picioarele alături, deci nu are desprindere: începe direct cu
Starea 1 ($0 \le \tau < 0{,}5$).

Cadrele sunt alese după **timpul global** $t_i = i/50$ s (funcția `frame_times`), nu după un număr de
cadre pe segment. Așa nu apare nicio deriva, iar fiecare contact al călcâiului cade exact pe o bătaie a
muzicii.

> **De ce Starea 3 este la începutul pasului următor.** Starea 3 înseamnă îndreptarea piciorului drept,
> care tocmai a aterizat, și pornirea înainte a piciorului stâng. Aceste două lucruri se întâmplă imediat
> după contactul călcâiului drept, adică în primele momente ale pasului făcut cu stângul. La fel, Starea 6
> este începutul fiecărui pas făcut cu dreptul. Mersul este continuu, fără opriri între stări.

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

## 4.5 Starea 1: ridicarea piciorului drept

![Starea 1](img/stare_1.png)

**Ce se întâmplă:** piciorul stâng este de sprijin (glezna la $a = 1{,}2$ m). Șoldul urcă pe partea din
spate a arcului pendulului ($\alpha < 0$), până ajunge exact deasupra gleznei stângi ($\alpha = 0$).
Piciorul drept a terminat desprinderea (Starea 6), talpa lui părăsește solul, iar genunchiul se ridică
înainte. La sfârșitul stării, piciorul stâng este vertical, iar coapsa dreaptă este dusă în față, cu
genunchiul îndoit.

**Calculul gleznei drepte** ($0{,}18 \le \tau < 0{,}5$). Glezna pleacă din poziția de la sfârșitul
desprinderii, $\mathbf{P}_1$, spre ținta $a + S = 1{,}8$ m, pe un arc. Cu progresul arcului
$\sigma = (\tau - \tau_h)/(1 - \tau_h)$:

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
  (aterizare lină, în Starea 2).
- Termenul $h\sin^{1{,}5}(\pi\sigma)$ ridică piciorul cu cel mult 7 cm la mijlocul arcului.
- Talpa trece de la călcâiul ridicat ($\beta_1 = 24{,}9°$) la vârful ușor ridicat, apoi la talpa plată.

Același arc continuă în Starea 2; granița dintre cele două stări este momentul $\alpha = 0$.

**Exemplu: cadrul 100** ($t$ = 2,00 s, $\tau$ = 0,333), cu $\mathbf{P}_1$ = (0,648; 0,136) m:

| Pas | Calcul | Rezultat |
|:---|:---|:---|
| Unghiul pendulului | integrarea numerică | $\alpha = -5{,}8°$ |
| Șoldul | $(1{,}2 + 0{,}8734\sin(-5{,}8°),\ 0{,}08 + 0{,}8734\cos(-5{,}8°))$ | (1,112; 0,949) m |
| Progresul arcului | $\sigma = (0{,}333 - 0{,}18)/0{,}82$ | 0,187 |
| Factorii | hermite = 0,290; smooth = 0,048; ridicare = 0,029 m | |
| Glezna dreaptă | $x = 0{,}648 + 1{,}152 \cdot 0{,}290$; $y = 0{,}136 - 0{,}056 \cdot 0{,}048 + 0{,}029$ | (0,981; 0,162) m |
| Cinematica inversă, dreptul | ținta față de șold: (−0,131; −0,787) | $\theta_R = 15{,}0°$, $\zeta_R = 49{,}9°$, $\det J = 0{,}148$ |
| Cinematica inversă, stângul | glezna fixă la (1,2; 0,08) | $\theta_L = 12{,}6°$, $\zeta_L = 14{,}0°$ |

**Sfârșitul Stării 1: cadrul 105** ($t$ = 2,10 s, $\tau$ = 0,50). Pendulul este în vârf, piciorul stâng
este vertical, iar coapsa dreaptă este aproape de unghiul ei maxim ($\theta_{max}$):

| Pas | Calcul | Rezultat |
|:---|:---|:---|
| Pendulul în vârf | $\alpha = 0$ | șoldul la (1,200; 0,953) m |
| Progresul arcului | $\sigma = (0{,}5 - 0{,}18)/0{,}82$ | 0,390 |
| Factorii | hermite = 0,570; smooth = 0,301; ridicare = 0,064 m | |
| Glezna dreaptă | $x = 0{,}648 + 1{,}152 \cdot 0{,}570$; $y = 0{,}136 - 0{,}056 \cdot 0{,}301 + 0{,}064$ | (1,305; 0,183) m |
| Cinematica inversă, dreptul | ținta față de șold: (0,105; −0,770) | $\theta_R = 35{,}0°$, $\zeta_R = 55{,}8°$, $\det J = 0{,}160$ |
| Verificare (cinematica directă) | genunchi $= 0{,}45(\sin 35°, -\cos 35°)$, gamba la $35{,}0° - 55{,}8° = -20{,}9°$ | glezna (0,105; −0,770) ✓ |
| Cinematica inversă, stângul | | $\theta_L = 6{,}8°$, $\zeta_L = 14{,}0°$ |

Genunchiul drept este aproape de flexia maximă (aproximativ 57°, atinsă puțin mai târziu), iar
determinantul este aproape de valoarea maximă: piciorul este departe de singularitate.

## 4.6 Starea 2: înclinare înainte, revenirea pe sol a piciorului drept

![Starea 2](img/stare_2.png)

**Ce se întâmplă:** piciorul stâng se înclină înainte ($\alpha > 0$): șoldul coboară pe partea din față a
arcului pendulului, cu glezna stângă drept pivot. Piciorul drept își continuă arcul, se întinde
înainte și **revine pe sol** la $x = a + S = 1{,}8$ m, la sfârșitul pasului ($\tau = 1$).

Glezna dreaptă folosește aceleași formule ca în Starea 1 ($0{,}5 \le \tau < 1$), plus o **corecție de
accesibilitate**: dacă glezna ar fi mai departe de șold decât $R_{sw}$, se mută pe orizontală până la
distanța $R_{sw}$:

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
este la ținta (1,8; 0,08), la distanța $R$ de șold, deci $\zeta_R = 14°$: piciorul drept a revenit pe sol
și devine piciorul de sprijin.

## 4.7 Starea 3: îndreptarea piciorului drept, piciorul stâng pornește înainte

![Starea 3](img/stare_3.png)

**Ce se întâmplă:** a început pasul cu stângul. Piciorul drept, care tocmai a aterizat, este acum
piciorul de sprijin (glezna la $a = 0{,}6$ m în acest exemplu), iar șoldul pornește pe arcul pendulului
din spate. Piciorul stâng, aflat în urmă (glezna la $b = 0$), **pornește înainte**: își ridică
călcâiul, rotindu-se în jurul vârfului, care rămâne pe sol.

**Calculul gleznei stângi** ($0 \le \tau < 0{,}18$):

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

**Exemplu: cadrul 63** ($t$ = 1,26 s, $\tau$ = 0,10):

| Pas | Calcul | Rezultat |
|:---|:---|:---|
| Unghiul pendulului | integrarea numerică | $\alpha = -15{,}2°$ |
| Șoldul | $(0{,}6 + 0{,}8734\sin(-15{,}2°),\ 0{,}08 + 0{,}8734\cos(-15{,}2°))$ | (0,371; 0,923) m |
| Unghiul tălpii | $25° \cdot \text{smooth}(0{,}10/0{,}18) = 25° \cdot 0{,}603$ | $\beta = 15{,}1°$ |
| Vârful | $(0 + 0{,}15,\ 0)$ | (0,150; 0) m |
| Glezna stângă | $`\mathbf{v} - R_{cw}(15{,}1°)\,[0{,}15;\ -0{,}08]`$ | (0,026; 0,116) m |
| Cinematica inversă, stângul | ținta față de șold: (−0,345; −0,807) | $\theta_L = -18{,}9°$, $\zeta_L = 8{,}7°$, $\det J = 0{,}029$ |
| Cinematica inversă, dreptul | glezna fixă la (0,6; 0,08) | $\theta_R = 22{,}0°$, $\zeta_R = 14{,}0°$, $\det J = 0{,}047$ |

## 4.8 Stările 4-6: piciorul stâng

Stările 4, 5 și 6 sunt **imaginile în oglindă** ale stărilor 1, 2 și 3: piciorul stâng se ridică și
revine pe sol, apoi se îndreaptă, iar dreptul pornește înainte. Formulele sunt aceleași, cu indicii R și
L schimbați între ei.

| | Starea 4 | Starea 5 | Starea 6 |
|:---|:---|:---|:---|
| Figura | ![Starea 4](img/stare_4.png) | ![Starea 5](img/stare_5.png) | ![Starea 6](img/stare_6.png) |
| Ce se întâmplă | ridicarea piciorului stâng | înclinare înainte, revenirea pe sol a piciorului stâng | îndreptarea piciorului stâng, dreptul pornește înainte |
| Cadrul (exemplu) | 70 ($\tau$ = 0,33) | 87 ($\tau$ = 0,90) | 93 ($\tau$ = 0,10) |
| Sprijin / în mișcare | dreptul / stângul | dreptul / stângul | stângul / dreptul |
| $\alpha$ | −5,8° | 15,2° | −15,2° |
| Piciorul în mișcare (θ, ζ) | (15,0°; 49,9°) | (22,9°; 6,0°) | (−18,9°; 8,7°) |
| Piciorul de sprijin (θ, ζ) | (12,6°; 14,0°) | (−8,3°; 14,0°) | (22,0°; 14,0°) |

Valorile sunt identice cu cele din stările 1-3: mersul este perfect simetric.

## 4.9 Primul și ultimul pas

**Primul pas** pornește din repaus (Starea 0), deci nu poate folosi pendulul cu viteza $\omega_0$. Se
folosește o lege pătratică:

```math
\alpha = \alpha_m\,\tau^2, \qquad r = R + (R_s - R)\big(1 - \text{smooth}(\tau/0{,}4)\big)
```

Corpul pornește cu viteza zero și accelerează, iar picioarele trec de la drepte ($R_s$) la ușor îndoite
($R$) în primele 40 % din pas. Piciorul drept face un pas de la 0 la $S$ = 0,6 m: Starea 1 pentru
$\tau < 0{,}5$, apoi Starea 2.

**Ultimul pas** aduce picioarele unul lângă altul:

```math
\alpha = -\alpha_m\,(1 - \tau)^2, \qquad r = R + (R_s - R)\,\text{smooth}\big((\tau - 0{,}55)/0{,}45\big)
```

Corpul încetinește până la oprire deasupra piciorului de sprijin, iar picioarele se întind la loc.
Stările lui sunt cele ale piciorului care pășește (3, 4 și 5 dacă pășește stângul, ca la 8 pași). Urmează Starea 0 finală.

**Camera** urmărește media poziției șoldului pe durata unui pas, ca imaginea să se miște cu viteză
constantă (aproximativ 1,0 m/s), deși șoldul accelerează și încetinește la fiecare pas.

## 4.10 Rezultatul: unghiurile în timp

![Unghiurile articulațiilor](img/unghiuri.png)

- **Genunchiul de sprijin** rămâne la 14° (palierele de pe grafic).
- **Genunchiul piciorului în mișcare** urcă până la aproximativ 57° la granița dintre stările 1 și 2
  (respectiv 4 și 5), apoi coboară la 6° înainte de aterizare.
- **Șoldul** oscilează între aproximativ −21° (piciorul în spate, la desprindere) și +39° (piciorul în
  față); la primul pas ajunge până la 42°.

[← Modelul matematic](03_Model_matematic.md) · [Următorul: Muzica și sincronizarea →](05_Muzica_si_sincronizare.md)

</div>
