# 1. Obiectivul proiectului

[← Înapoi la README](../README.md) · [Următorul: Structura codului →](02_Structura_cod.md)

## Ce cere cursul

Cursul C3 al disciplinei *Controlul mișcării biomecanice* propune ca proiect **animarea mersului uman pe
o suprafață plană**, folosind în principal **modelul cinematic invers** și câteva calcule de dinamică
(slide-urile 35-57). Mersul este împărțit în stări:

| Stare | Descriere (C3) |
|---|---|
| 0 | Stă pe ambele picioare |
| 1 | Ridicarea piciorului drept |
| 2 | Înclinare către înainte; revenirea pe sol a piciorului drept |
| 3 | Mișcarea către înainte a piciorului stâng |
| 4 | Ridicarea piciorului stâng |
| 5 | Înclinare către înainte; revenirea pe sol a piciorului stâng |
| 6 | Mișcarea către înainte a piciorului drept |

Elementele matematice cerute sunt:
- cinematica inversă cu Jacobianul, $[\Delta\theta,\ \Delta\zeta]^T = J^{-1}[\Delta x,\ \Delta y]^T$;
- evitarea singularităților: când $\sin\zeta = 0$, $J^{-1}$ nu există și se folosesc valori
  predeterminate pentru $\Delta\theta$ și $\Delta\zeta$;
- în Starea 2, vârful piciorului de sprijin este pivotul unui **pendul inversat**, cu o lege de forma
  $\alpha = A_2 t^2 + A_1 t + A_0$ sau prin integrare numerică (pas de 1 ms);
- după animarea picioarelor se adaugă trunchiul, capul și brațele.

## Ce face proiectul

1. **Construiește tot mersul înainte de animație**, cadru cu cadru (50 de cadre pe secundă), trecând prin
   stările 0-6 pentru un număr ales de pași (`gait.py`).
2. **Calculează unghiurile picioarelor prin cinematică inversă** cu Jacobianul, pornind la fiecare cadru
   de la unghiurile cadrului anterior, cu metoda din curs pentru singularități (`kinematics.py`).
3. **Mișcă șoldul ca un pendul inversat**:
   - primul pas: legea pătratică $\alpha = \alpha_m \tau^2$;
   - pașii din mijloc: ecuația $\ddot\alpha = (g/R)\sin\alpha$, integrată cu pas de 1 ms;
   - ultimul pas: revenirea la poziția în picioare.
4. **Adaugă tălpile, trunchiul, capul și brațele**. Brațele se balansează opus picioarelor.
5. **Afișează animația** într-o fereastră cu fotografie de fundal care se derulează mai încet (efect de
   adâncime), plus graficele unghiurilor, al determinantului Jacobianului și bara stărilor (`scene.py`).
6. **Generează un ritm** cu tempoul egal cu viteza de mers, iar ceasul animației urmează muzica
   (`music.py`).

## Ipotezele modelului

- Mișcarea are loc în **planul sagital** (2D): x înainte, y în sus.
- Segmentele sunt **corpuri rigide**: coapsa $u$, gamba $L$, talpa, trunchiul, brațul, antebrațul.
- Articulațiile sunt **ideale** (fără frecare și fără limite elastice). Singura limită impusă este că
  genunchiul nu se îndoaie înapoi ($\zeta \ge 0$).
- Modelul este **cinematic**: se impun traiectoriile gleznelor și ale șoldului, iar unghiurile rezultă
  din cinematica inversă. Singura parte dinamică este **pendulul inversat** al șoldului.
- Ambele picioare sunt atașate în același punct (șoldul), iar piciorul stâng este desenat în spatele
  celui drept.

## Ce aduce în plus față de cerințe

| Element | Unde |
|---|---|
| Ritm sincronizat cu pașii (1 bătaie = 1 pas) | `music.py`, [document 5](05_Muzica_si_sincronizare.md) |
| Fotografie de fundal cu efect de adâncime (parallax) | `scene.py` |
| Grafice în timp real: θ, ζ, det J, stările | `scene.py` |
| Salvarea animației ca GIF | `main.py` |
| Exploratorul interactiv cu toate calculele | [docs/index.html](index.html) |

[← Înapoi la README](../README.md) · [Următorul: Structura codului →](02_Structura_cod.md)
