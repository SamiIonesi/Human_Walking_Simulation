# Simulator de mers uman

<div align="justify">

Aplicație Python care simulează și animă mersul uman pe baza unui model biomecanic: cinematică, control pe stări și dinamica unui pendul inversat.

![Animația mersului](docs/img/demo.gif)

Un omuleț complet (picioare, tălpi, trunchi, brațe, cap) merge în planul sagital. Mersul este construit
dintr-o succesiune de **șapte stări (0-6)**: stat în picioare, apoi, pentru fiecare picior, ridicarea lui,
înclinarea înainte cu revenirea pe sol și îndreptarea lui, în timp ce celălalt picior pornește înainte. Unghiurile șoldului și genunchiului se obțin prin
**cinematică inversă cu Jacobianul**, cu evitarea singularităților, iar mișcarea șoldului urmează un
**pendul inversat**. Un ritm generat în Python are tempoul egal cu viteza de mers, astfel încât fiecare
pas cade pe o bătaie.

**[Exploratorul interactiv](https://samiionesi.github.io/Human_Walking_Simulation/)**: parcurgi mersul
cadru cu cadru, cu ambele picioare, și vezi toate calculele pentru fiecare stare.

## Documentație

Documentele se citesc în ordine; fiecare se bazează pe cel anterior. Pentru o privire de ansamblu,
[schema variabilelor](docs/img/schema_variabile.png) arată pe un singur desen toate variabilele modelului
și ordinea calculelor.

| # | Document | Conținut |
|:---|:---|:---|
| 1 | [Obiectivul proiectului](docs/01_Obiectiv.md) | Scopul proiectului, ce face aplicația, ipotezele de modelare |
| 2 | [Structura codului](docs/02_Structura_cod.md) | Fiecare fișier, funcțiile lui și cum circulă datele |
| 3 | [Modelul matematic](docs/03_Model_matematic.md) | Modelul piciorului, cinematica directă, Jacobianul, cinematica inversă, singularitatea |
| 4 | [Stările 0-6](docs/04_Stari_0-6.md) | Calculele pentru fiecare stare, cu figuri și exemple numerice |
| 5 | [Muzica și sincronizarea](docs/05_Muzica_si_sincronizare.md) | Cum se generează ritmul și cum rămân pașii pe bătaie |
| 6 | [Exploratorul interactiv](docs/index.html) | Pagina în care treci prin toate stările și vezi calculele |

## Pornire

Necesită Python 3.10 sau mai nou ([python.org](https://www.python.org/downloads/); la instalare pe Windows
se bifează **Add Python to PATH**).

**1. Descarcă proiectul.** Pe pagina repository-ului: **Code → Download ZIP**, apoi dezarhivează-l
(sau `git clone https://github.com/SamiIonesi/Human_Walking_Simulation.git`).

**2. Deschide un terminal în folderul proiectului**, adică folderul în care se află `main.py`:

- în VS Code: **File → Open Folder...**, alegi folderul proiectului, apoi **Terminal → New Terminal**;
- sau în Windows Explorer: intri în folderul proiectului, scrii `cmd` în bara de adresă și apeși Enter.

**3. Instalează bibliotecile și pornește aplicația** (comenzile se rulează în acel terminal):

```
pip install -r requirements.txt
python main.py
```

Pe Windows, dacă `python` nu este recunoscut, încearcă `py main.py` (și `py -m pip install -r requirements.txt`).

![Interfața aplicației](docs/img/interfata.png)

În fereastra aplicației se aleg viteza (pași/min), numărul de pași, lungimea pasului, lungimile coapsei
și gambei, fundalul, apoi se apasă **PORNEȘTE**. **Afișează graficele** arată unghiurile articulațiilor,
determinantul Jacobianului și bara stărilor. **Salvează ca GIF** scrie animația în `exports/`.

## Structura proiectului

```
Project_Human_Walking/
├── main.py              fereastra, comenzile, bucla animației
├── gait.py              stările 0-6, pendulul inversat, construcția mersului
├── kinematics.py        cinematica directă, Jacobianul, cinematica inversă
├── scene.py             desenarea omulețului, a fundalului și a graficelor
├── music.py             ritmul sincronizat cu pașii
├── requirements.txt
├── backgrounds/         fotografiile de fundal
├── tools/
│   ├── export_date.py       exportă mersul pentru exploratorul interactiv
│   └── genereaza_figuri.py  generează figurile documentației
└── docs/
    ├── 01_Obiectiv.md ... 05_Muzica_si_sincronizare.md
    ├── index.html           exploratorul interactiv
    ├── data/mers.js         datele mersului (generate)
    └── img/                 figurile, animația și captura interfeței
```

## Regenerarea documentației

Figurile și datele exploratorului sunt calculate chiar de codul proiectului, deci arată aceleași
numere ca aplicația. După orice modificare a codului, rulează în același terminal (deschis în folderul proiectului):

```
python tools/export_date.py
python tools/genereaza_figuri.py
```

## Publicarea exploratorului (GitHub Pages)

1. În repository: **Settings → Pages**.
2. La **Source** se alege **Deploy from a branch**, ramura `main` și folderul `/docs`.
3. După un minut, exploratorul este disponibil la `https://samiionesi.github.io/Human_Walking_Simulation/`.

GitHub Pages este gratuit pentru repository-urile publice. Local, exploratorul se deschide direct,
cu dublu-clic pe `docs/index.html`.

</div>
