# 3. Modelul matematic

<div align="justify">

[← Structura codului](02_Structura_cod.md) · [Următorul: Stările 0-6 →](04_Stari_0-6.md)

Acest document descrie matematica unui picior (`kinematics.py`) și geometria tălpii și a corpului
(`gait.py`). Toate calculele pentru stări din [documentul 4](04_Stari_0-6.md) folosesc aceste formule.

Schema de mai jos adună într-un singur loc toate variabilele modelului: corpul întreg în coordonatele
lumii (A), un picior față de șold (B), lista variabilelor (C) și ordinea calculelor la fiecare cadru (D).
Valorile numerice pentru fiecare stare sunt în [documentul 4](04_Stari_0-6.md).

![Schema variabilelor modelului](img/schema_variabile.png)

## 3.1 Notații

| Simbol | Semnificație | Unitate | Valoare implicită |
|:---|:---|:---|:---|
| $u$ | lungimea coapsei (șold → genunchi) | m | 0,45 |
| $L$ | lungimea gambei (genunchi → gleznă) | m | 0,43 |
| $\theta$ | unghiul șoldului: unghiul coapsei față de verticală, pozitiv înainte | rad | |
| $\zeta$ | unghiul genunchiului: flexia gambei față de prelungirea coapsei, $\zeta = 0$ = picior drept | rad | |
| $(x, y)$ | poziția gleznei față de șold | m | |
| $h_a$ | înălțimea gleznei deasupra solului | m | 0,08 |
| $l_f$, $l_h$ | distanța gleznă → vârf, gleznă → călcâi (pe orizontală) | m | 0,15; 0,06 |
| $\beta$ | unghiul tălpii (pozitiv = călcâiul ridicat) | rad | |

Planul este cel sagital: $x$ înainte, $y$ în sus. Șoldul este originea, deci punctele piciorului au
$y < 0$. Gamba este orientată la unghiul $\theta - \zeta$ față de verticală.

## 3.2 Cinematica directă (`fk_leg`)

Din unghiuri se obține poziția genunchiului și a gleznei. Un segment de lungime $u$, rotit cu $\theta$
față de verticala în jos, se deplasează cu $u\sin\theta$ pe $x$ și cu $-u\cos\theta$ pe $y$:

```math
\text{genunchi} = \big(u\sin\theta,\ -u\cos\theta\big)
```

```math
x = u\sin\theta + L\sin(\theta-\zeta), \qquad y = -u\cos\theta - L\cos(\theta-\zeta)
```

**Exemplu** ($\theta = 20°$, $\zeta = 35°$, deci gamba la $\theta - \zeta = -15°$):

| | Calcul | Rezultat |
|:---|:---|:---|
| genunchi $x_k$ | $0{,}45 \cdot \sin 20°$ | 0,154 m |
| genunchi $y_k$ | $-0{,}45 \cdot \cos 20°$ | −0,423 m |
| gleznă $x$ | $0{,}154 + 0{,}43 \cdot \sin(-15°) = 0{,}154 - 0{,}111$ | 0,043 m |
| gleznă $y$ | $-0{,}423 - 0{,}43 \cdot \cos(-15°) = -0{,}423 - 0{,}415$ | −0,838 m |

Dacă originea se pune pe sol, sub șold (șoldul la înălțimea $u + L$), formula devine
$y = (u+L) - u\cos\theta - L\cos(\theta-\zeta)$: aceeași relație, deplasată pe verticală.

## 3.3 Jacobianul (`jacobian`, `det_jacobian`)

Jacobianul arată cât se mișcă glezna când unghiurile se modifică foarte puțin:

```math
\begin{bmatrix}\Delta x\\ \Delta y\end{bmatrix} = J \begin{bmatrix}\Delta\theta\\ \Delta\zeta\end{bmatrix},
\qquad
J = \begin{bmatrix}
\dfrac{\partial x}{\partial\theta} & \dfrac{\partial x}{\partial\zeta}\\[2mm]
\dfrac{\partial y}{\partial\theta} & \dfrac{\partial y}{\partial\zeta}
\end{bmatrix}
=
\begin{bmatrix}
u\cos\theta + L\cos(\theta-\zeta) & -L\cos(\theta-\zeta)\\
u\sin\theta + L\sin(\theta-\zeta) & -L\sin(\theta-\zeta)
\end{bmatrix}
```

- **Coloana lui θ:** modificarea lui θ rotește tot piciorul în jurul șoldului, deci contribuie ambele
  segmente.
- **Coloana lui ζ:** modificarea lui ζ rotește doar gamba în jurul genunchiului, deci contribuie doar
  $L$, cu semnul minus (o flexie mai mare duce gamba înapoi).

**Determinantul.** Cu $c_1 = \cos\theta$, $s_1 = \sin\theta$, $c_2 = \cos(\theta-\zeta)$,
$s_2 = \sin(\theta-\zeta)$:

```math
\det J = (u c_1 + L c_2)(-L s_2) - (-L c_2)(u s_1 + L s_2)
= uL\,(s_1 c_2 - c_1 s_2)
= uL\,\sin\big(\theta - (\theta-\zeta)\big)
```

```math
\boxed{\det J = u\,L\,\sin\zeta}
```

Termenii $L^2 c_2 s_2$ se anulează reciproc, iar paranteza este formula lui $\sin(A - B)$.

**Exemplu** ($\theta = 20°$, $\zeta = 35°$):

```math
J = \begin{bmatrix} 0{,}838 & -0{,}415\\ 0{,}043 & 0{,}111 \end{bmatrix},
\qquad
\det J = 0{,}45 \cdot 0{,}43 \cdot \sin 35° = 0{,}1110\ \text{m}^2
```

**Singularitatea.** Când $\zeta = 0$ (picior drept), $\det J = 0$ și $J$ nu are inversă. Fizic, un
picior întins nu își mai poate îndepărta glezna de șold în nicio direcție.

![Determinantul Jacobianului](img/det_j.png)

## 3.4 Cinematica inversă (`ik_track`)

Problema inversă: se cunoaște ținta gleznei $\mathbf{p}^*$ (față de șold) și se caută $\theta$ și
$\zeta$. Programul folosește o metodă incrementală, **pornind de la unghiurile cadrului
anterior**:

**Pasul A: ținta trebuie să poată fi atinsă.** Dacă $`|\mathbf{p}^*| > 0{,}9995\,(u+L)`$, ținta este
adusă pe cercul de rază $`0{,}9995\,(u+L)`$, în aceeași direcție.

**Pasul B: corecții repetate** (cel mult 40):
1. Eroarea: $\mathbf{e} = \mathbf{p}^* - \mathrm{fk}(\theta,\zeta)$. Dacă $|\mathbf{e}| < 10^{-5}$ m
   (0,01 mm), oprire.
2. **Dacă $|\sin\zeta| < \varepsilon = 0{,}06$ (zona singulară):** nu se folosește $J^{-1}$, ci
   incremente predeterminate:
   - $\Delta\zeta = +0{,}01$ rad dacă piciorul e prea lung pentru țintă, $-0{,}01$ rad dacă e prea scurt
     (cu $\zeta \ge 0$);
   - $\Delta\theta = \Delta\zeta / 2$, ca glezna să rămână sub șold;
   - apoi piciorul se rotește spre țintă cu diferența dintre direcția țintei și direcția gleznei.
3. **Altfel:** se rezolvă sistemul liniar

   ```math
   J \begin{bmatrix}\Delta\theta\\ \Delta\zeta\end{bmatrix} = \mathbf{e}
   \quad\Longleftrightarrow\quad
   \begin{bmatrix}\Delta\theta\\ \Delta\zeta\end{bmatrix} = J^{-1}\mathbf{e}
   ```

   Dacă $\sqrt{\Delta\theta^2 + \Delta\zeta^2} > 0{,}15$ rad, corecția se micșorează la 0,15 rad.
   Apoi $\theta \leftarrow \theta + \Delta\theta$ și $\zeta \leftarrow \max(\zeta + \Delta\zeta,\ 0)$.

$J$ este exact doar pentru mișcări mici, de aceea sunt necesari mai mulți pași. Pentru că fiecare cadru
pornește de la soluția cadrului anterior, aflată foarte aproape, de obicei sunt suficienți 1-3 pași.

**Exemplu: Starea 0.** Șoldul stă la $`h_a + 0{,}99999\,(u+L)`$ deasupra solului, iar glezna pe sol.
Distanța de $`0{,}99999\,(u+L)`$ este redusă de Pasul A la $`0{,}9995\,(u+L)`$. Pentru a scurta piciorul cu
atât, genunchiul se îndoaie la $\zeta = 2{,}86°$, iar $\theta = \zeta/2 = 1{,}40°$. Totul se face în
zona singulară, cu incremente predeterminate (punctele roșii de pe graficul det J, la început). La
sfârșit picioarele se îndreaptă prin Jacobian până la $\zeta \approx 3{,}6°$, chiar deasupra zonei
singulare.

## 3.5 Talpa

Talpa este un triunghi gleznă-călcâi-vârf. Pentru unghiul tălpii $\beta$ (pozitiv = călcâiul ridicat),
punctele se rotesc în sensul acelor de ceasornic cu matricea

```math
R_{cw}(\beta) = \begin{bmatrix}\cos\beta & \sin\beta\\ -\sin\beta & \cos\beta\end{bmatrix},
\qquad
\text{călcâi} = \text{gleznă} + R_{cw}(\beta)\begin{bmatrix}-l_h\\ -h_a\end{bmatrix},
\quad
\text{vârf} = \text{gleznă} + R_{cw}(\beta)\begin{bmatrix}l_f\\ -h_a\end{bmatrix}
```

Când călcâiul se ridică, vârful rămâne pe sol în punctul $\mathbf{v}$, iar glezna se calculează invers:
$`\text{gleznă} = \mathbf{v} - R_{cw}(\beta)\,[l_f,\ -h_a]^T`$ (folosit în stările 3 și 6, la desprinderea piciorului din spate).

## 3.6 Trunchiul, capul și brațele (`body_points`)

| Element | Formula |
|:---|:---|
| Înclinarea trunchiului | $`\lambda = 5° + 0{,}6\,(y_{șold} - h_a - R)/R`$ (puțin mai mult când șoldul e sus) |
| Umărul | $`\text{șold} + l_{trunchi}\,(\sin\lambda,\ \cos\lambda)`$, cu $l_{trunchi} = 0{,}52$ m |
| Capul | $`\text{umăr} + (l_{gât} + r_{cap})\,(\sin 0{,}6\lambda,\ \cos 0{,}6\lambda)`$ |
| Unghiul brațului | $`\psi = -0{,}8\,\theta_{același\ picior} + 0{,}5 \cdot 5°`$ (brațul se balansează opus piciorului) |
| Cotul | $`\text{umăr} + l_{braț}\,(\sin\psi,\ -\cos\psi)`$, cu $l_{braț} = 0{,}30$ m |
| Mâna | $`\text{cot} + l_{antebraț}\,(\sin\phi,\ -\cos\phi)`$, cu $\phi = \psi + 18° + 0{,}6\max(\psi, 0)$ și $l_{antebraț} = 0{,}27$ m |

[← Structura codului](02_Structura_cod.md) · [Următorul: Stările 0-6 →](04_Stari_0-6.md)

</div>
