# 2. Structura codului

<div align="justify">

[← Obiectivul](01_Obiectiv.md) · [Următorul: Modelul matematic →](03_Model_matematic.md)

## Ideea principală

Mersul este **calculat complet înainte de animație**. Când se apasă PORNEȘTE, `gait.py` produce
tablouri cu poziția fiecărei articulații pentru fiecare cadru (50 pe secundă). În timpul animației,
programul doar alege cadrul corespunzător timpului curent și îl desenează.

```mermaid
flowchart TD
    A["main.py<br/>glisoare: viteză, pași, u, L"] -->|GaitParams| B["gait.py<br/>build_gait()"]
    B -->|"pentru fiecare cadru: ținta gleznei"| C["kinematics.py<br/>ik_track()"]
    C -->|"θ, ζ"| B
    B -->|"tablouri: poziții, unghiuri, det J, stări"| A
    A -->|"bpm, durata"| D["music.py<br/>ritmul + ceasul"]
    D -->|"timpul muzicii"| A
    A -->|"cadrul k"| E["scene.py<br/>desenul"]
```

## Fișierele

| Fișier | Rol | Depinde de |
|:---|:---|:---|
| `kinematics.py` | Matematica unui picior: cinematica directă, Jacobianul, cinematica inversă | numpy |
| `gait.py` | Construiește tot mersul: stările 0-6, pendulul inversat, tălpile, corpul | `kinematics.py` |
| `scene.py` | Desenează omulețul, fundalul și graficele | `kinematics.py` (doar constanta ε) |
| `music.py` | Generează ritmul, îl redă și dă ceasul animației | numpy, pygame / winsound |
| `main.py` | Fereastra, comenzile, bucla animației, salvarea GIF | toate celelalte |
| `tools/export_date.py` | Exportă mersul în `docs/data/mers.js` pentru explorator | `gait.py` |
| `tools/genereaza_figuri.py` | Generează figurile din `docs/img/` | `gait.py`, `scene.py` |

## `kinematics.py`: cinematica piciorului

| Funcție | Intrare | Ieșire | Ce face |
|:---|:---|:---|:---|
| `fk_leg(θ, ζ, u, L)` | unghiurile | genunchiul, glezna | Cinematica directă |
| `jacobian(θ, ζ, u, L)` | unghiurile | matricea J (2×2) | Derivatele poziției gleznei |
| `det_jacobian(ζ, u, L)` | ζ | $u L \sin\zeta$ | Determinantul |
| `ik_track(θ, ζ, țintă, u, L)` | unghiurile curente, ținta | unghiurile noi, `guard` | Cinematica inversă iterativă, cu evitarea singularităților |

Constante: `EPS_SING = 0.06` (pragul pentru $|\sin\zeta|$), `DZ_PRE = 0.01` rad (incrementul
predeterminat), `MAX_STEP = 0.15` rad (corecția maximă). Detalii în [documentul 3](03_Model_matematic.md).

## `gait.py`: construcția mersului

| Element | Ce face |
|:---|:---|
| `GaitParams` | Parametrii: viteza (bpm), numărul de pași, lungimea pasului, u, L, dimensiunile corpului |
| `STYLE` | Stilul mersului: ridicarea piciorului 7 cm, înclinarea trunchiului 5°, balansul brațelor 0,8, genunchiul de sprijin 14°, ridicarea călcâiului 25° |
| `pendulum_alpha()` | Integrează pendulul inversat cu pas de 1 ms și găsește prin bisecție viteza inițială pentru care pasul durează exact o bătaie |
| `leg_pose()` | Apelează `ik_track` pentru un picior și calculează genunchiul, glezna, călcâiul și vârful |
| `body_points()` | Calculează umărul, capul, coatele și mâinile |
| `build_gait()` | Construiește linia timpului, traiectoriile șoldului și gleznelor, apoi cinematica inversă pentru fiecare cadru |

`build_gait()` lucrează în două etape:
1. **Traiectoriile dorite.** Pentru fiecare cadru se calculează unde trebuie să fie șoldul și fiecare
   gleznă (plus unghiul tălpii), în funcție de stare.
2. **Cinematica inversă și corpul.** Pentru fiecare cadru și fiecare picior se rezolvă unghiurile θ și ζ,
   pornind de la unghiurile cadrului anterior. Apoi se adaugă trunchiul, capul și brațele.

Rezultatul este un dicționar de tablouri numpy: pozițiile (`hip`, `kneeR`, `ankR`, ...), unghiurile
(`thR`, `zeR`, ...), determinanții (`detR`, `detL`), starea fiecărui cadru (`state`), poziția camerei
(`cam`) și mărimile intermediare (`info`) folosite de documentație.

## `scene.py`: desenul

| Metodă | Ce face |
|:---|:---|
| `Scene(...)` | Creează zona de desen; cu graficele afișate, adaugă unghiurile, det J și bara stărilor |
| `_build_main()` | Fundalul și elementele omulețului (linii pentru membre, cerc pentru cap) |
| `_build_photo()` / `_paste_photo()` | Fotografia de fundal: pregătită o dată la mărimea ferestrei, apoi copiată direct la fiecare cadru |
| `_apply_view()` | Camera urmărește șoldul (mediat pe un pas); fotografia se derulează cu 25 % din viteză |
| `update(k)` | Pune coordonatele cadrului k pe elementele desenului |
| `draw_frame()` / `blit()` | Redesenează doar ce se mișcă (tehnica „blitting”) |

Partea dreaptă a corpului este albastră și în față, partea stângă gri și în spate.

## `music.py`: ritmul

| Element | Ce face |
|:---|:---|
| `synth_track(bpm, durata)` | Generează sunetul numeric: tobă și „tap” la fiecare pas, plus bas, acorduri și melodie |
| `write_wav()` | Salvează sunetul ca fișier WAV în `music_cache/` |
| `MusicPlayer` | Redă fișierul (pygame, sau winsound pe Windows) și raportează poziția muzicii |

Detalii în [documentul 5](05_Muzica_si_sincronizare.md).

## `main.py`: fereastra și bucla animației

| Metodă | Ce face |
|:---|:---|
| `_build_controls()` | Meniul din stânga: glisoarele, lista fundalurilor, casetele, butoanele |
| `open_bg_list()` | Lista fundalurilor: „+ Adaugă fotografie...”, fotografiile cu ✕ pentru ștergere |
| `preview()` | Calculează mersul și afișează primul cadru |
| `run()` | Pornește muzica și bucla animației |
| `clock()` | Timpul animației, aliniat cu poziția muzicii |
| `tick()` | La câteva milisecunde: cadrul $k = \lfloor t \cdot 50 \rfloor$ se desenează dacă s-a schimbat |
| `save_gif()` | Desenează cadrele fără fereastră și le salvează în `exports/` |

[← Obiectivul](01_Obiectiv.md) · [Următorul: Modelul matematic →](03_Model_matematic.md)

</div>
