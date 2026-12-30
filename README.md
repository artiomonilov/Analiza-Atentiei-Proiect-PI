# Analiza atenției și angajamentului audienței

Aplicație desktop în Python pentru urmărirea **orientării vizuale pe durata unei lecții**. Profesorul vede până la patru canale, fiecare cu un reper calibrat separat, un scor recent și un istoric pe minute. Fiecare canal urmărește o singură persoană.

**Ce putem afirma din imagini?** Putem estima cât timp orientarea capului și a ochilor a fost apropiată de reperul ales. Un student care ia notițe poate privi în jos și totuși urmări explicația. Procentul nu măsoară atenția cognitivă, înțelegerea sau interesul. Experimentele de clasificare a angajamentului pe DAiSEE sunt prezentate separat.

## Pornire rapidă pe Windows

Din rădăcina proiectului, pe ramura `orientare-ui`, rulează în PowerShell următoarele comenzi dacă ai deja mediul configurat.

```powershell
.\start-lesson.ps1 -Check
.\start-lesson.ps1
```

1. Adaugă o cameră, un fișier video, un URL direct de flux sau regiuni dintr-o fereastră ori înregistrare. Pentru **Google Meet**, selectează fereastra și delimitează câte o zonă per participant. Menține grila fixă. Aplicația nu accesează fluxurile individuale prin API și nu identifică persoanele care schimbă locul.
2. Calibrează fiecare canal. La cameră, privește centrul ecranului. Pentru fișiere și regiuni, alege un moment în care persoana privește spre reper și apasă **Calibrează**. Redarea fișierelor începe imediat la conectare.
3. Apasă **Începe lecția**. De aici începe timpul comun. Folosește **Listă la minimizare** pentru urmărire compactă și **Istoric pe minute** pentru evoluție.
4. Apasă **Încheie lecția**. Raportul se salvează automat în `artifacts/ui-runs/lectii/<id>.csv`. **Oprește tot** și sfârșitul unui clip lasă cronometrul pornit.

Utilizează doar surse autorizate, cu acordul participanților. Înregistrarea video este opțională și dezactivată implicit. Păstrează local fișierele cu date individuale. Pentru poster folosește rezultate agregate și imagini aprobate. Nu utiliza scorurile la evaluarea studenților.

<details>
<summary>Instalare pe un laptop nou</summary>

Folosește Python 3.13 și un mediu virtual separat. Dacă ai deja un mediu funcțional, îl poți indica prin `-Python`.

```powershell
py -3.13 -m venv .venv-local
.\.venv-local\Scripts\python.exe -m pip install -c configs/constraints-windows-py313.txt -e ".[dev,vision,video]"
.\.venv-local\Scripts\python.exe -m pip check
```

Pune modelul [MediaPipe Face Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker/python) în `models/face_landmarker.task` sau indică fișierul prin `-Model`. Verifică și detectorul `src/audience_analysis/assets/face_detection_yunet_2023mar.onnx`. Modelul de angajament este opțional.

```powershell
.\start-lesson.ps1 -Python .\.venv-local\Scripts\python.exe -Model .\models\face_landmarker.task -Check
```

Verificarea inițializează componentele și caută fișierele necesare. Camera și sursele de rețea se probează separat. Vezi [mediul Python](docs/environment.md).

</details>

## Cum interpretăm raportul

Pentru o lecție de 60 s cu 40 s spre reper, 10 s în afara lui și 10 s fără date, rezultatele sunt următoarele.

| Indicator | Calcul | Rezultat |
|---|---|---:|
| Spre reper din lecție | 40 s / 60 s | **66,7%** |
| În afara reperului | 10 s / 60 s | 16,7% |
| Fără date | 10 s / 60 s | 16,7% |
| Acoperire | 50 s valide / 60 s | 83,3% |
| Aliniere din timpul valid, în „CSV pe rulări” | 40 s / 50 s | 80,0% |

În raportul lecției, `aligned_pct_of_period` folosește întreaga durată, iar `valid_pct` indică acoperirea. Fiecare canal are un rând total și rânduri pe minute. Folosește doar rândurile totale pentru comparația între canale. **Timpul fără date rămâne necunoscut.**

### Cum funcționează

```mermaid
flowchart TB
    A["Sursă video sau regiune"] --> B["Citire OpenCV · un fir per canal"]
    B --> C["Detecție YuNet și urmărire"]
    B --> D["Repere faciale MediaPipe"]
    C --> E{"Față asociată și reper valid?"}
    D --> E
    E -->|Da| F["Scor geometric al capului și ochilor"]
    F --> G{"Interval continuu și valid?"}
    G -->|Da| H["Durată spre reper sau în afara lui"]
    E -->|Nu| I["Fără date"]
    G -->|Nu| I
    H --> J["Totaluri comune și istoric pe minute"]
    I --> J
    J --> K["Interfață PySide6"]
    J --> L["Rapoarte CSV"]
```

Scorul brut este `100 × (0,60 × alinierea capului + 0,40 × alinierea ochilor)`. Pragul experimental este **70/100**. Aplicația estimează timpul deasupra pragului prin interpolare între observații consecutive valide ale aceleiași ținte, cu același reper. Folosește durate, astfel încât un canal rapid să nu cântărească mai mult prin simplul număr de cadre.

[Configurația rapidă](configs/orientation_quick.json) cere 1,25 s stabile și cel puțin 12 observații la calibrare. Scorul recent folosește o fereastră de 5 s. Pentru procentul lecției sunt necesare minimum 2 s valide și 10 observații. Dacă nu ajung datele, procentul rămâne gol. O pauză **peste 500 ms** pe ceasul lecției sau al sursei lasă întregul interval fără date. La fel se poate întâmpla când lipsesc reperele ochilor, se pierde fața sau se termină un clip.

## Probe cronometrate

**Protocol planificat.** Scriptul `start-proba.ps1` și pachetul `proba_video` lipsesc din această versiune. Comenzile, butoanele și exporturile din această secțiune descriu modul de test propus.

După integrarea modulului, pornește-l separat și lasă înregistrarea video oprită. Proba folosește analiza existentă și adaugă măsurători, fără o a doua inferență.

```powershell
.\start-proba.ps1 -Check
.\start-proba.ps1
```

### A. Orientare la cameră · 180 s

Conectează o singură cameră, așteaptă calibrarea și selectează **Webcam · 180 s**. Apasă **Începe proba**. Urmărește indicațiile afișate la fiecare 30 s.

| Interval | Acțiune | Ce verificăm |
|---|---|---|
| 0–30 s | Privește centrul ecranului | Stabilitatea reperului |
| 30–60 s | Privește lateral, în afara ecranului | Răspunsul la abatere |
| 60–90 s | Revino la centru | Revenirea scorului |
| 90–120 s | Privește în jos, spre caiet | Diferența dintre privirea în jos și pierderea reperelor |
| 120–150 s | Revino la centru | Repetabilitatea |
| 150–180 s | Ieși din cadru | Trecerea la „Fără date” |

În ultima etapă, scăderea acoperirii este de așteptat. Verifică dacă timpul necunoscut apare în intervalul corect. Indicațiile sunt acțiuni planificate. Pentru a raporta acuratețe este nevoie de o referință observată independent, cu momentele reale ale schimbărilor. Vezi [protocolul de evaluare](docs/real-world-evaluation.md).

### B. Performanță cu 1, 2 și 4 canale · 60 s per rulare

1. Folosește fișiere locale comparabile, de exemplu 720p și minimum 2 minute, cu o față vizibilă. Păstrează primul fișier în toate configurațiile. Pentru un control mai strict folosește copii ale aceluiași clip. Notează procesorul, memoria, rezoluția și FPS-ul sursei.
2. Alege **Performanță · 60 s**. Conectează un canal, calibrează-l și apasă **Începe proba**. Lasă proba să se încheie automat.
3. Repetă cu două și apoi cu patru canale calibrate. Păstrează aceleași setări și suficient timp de redare după calibrare. Dacă un clip se termină prea devreme, repetă proba. Pentru poster sunt utile trei repetări și mediana pe configurație.
4. Compară același canal între rulări. Testează separat fereastra Meet sau sursele de rețea, ca să poți separa efectul capturii de cel al procesării locale.

### Unde găsești rezultatele

La expirarea timpului sau la **Încheie proba**, aplicația oprește sursele și scrie raportul obișnuit plus patru fișiere în `artifacts/ui-runs/lectii/<id>/`. Butonul **Rezultate** deschide dosarul. Cu `-OutputDir`, caută subdosarul `lectii` în destinația aleasă. Așteaptă finalizarea exportului înainte să închizi programul.

| Fișier | Ce urmărești |
|---|---|
| `rezumat.csv` | Pe canal, FPS analizat pe toată proba, durata etapei geometrice la percentila 95, pauze lungi, cadre fără scor, acoperire și timp necunoscut. |
| `intervale.csv` | Secunde spre reper, în afara lui și fără date, pentru fiecare etapă planificată. |
| `cadre.csv` | Rezoluție, momentele sursei și ale lecției, scor brut, stare și intervalul față de cadrul anterior. |
| `resurse.csv` | Aproximativ la fiecare secundă, canale active, CPU al procesului ca procent din capacitatea logică totală și memorie rezidentă în MiB, când este disponibilă. |

**Dacă imaginea sacadează**, compară `fps_per_trial` și `long_gaps`. Când FPS-ul scade și pauzele cresc la patru canale, repetă la 480p. În `cadre.csv`, compară `delta_lesson_ms` cu `delta_source_ms`. O pauză doar pe ceasul lecției sugerează o întârziere locală. Un salt în sursă cere verificarea capturii sau a timpilor video.

**Dacă FPS-ul rămâne stabil**, verifică `missing_score_frames` și `frame_status`. Controlează iluminarea, decupajul, vizibilitatea ochilor și calibrarea. Un canal conectat târziu sau oprit devreme poate avea acoperire mică chiar fără pauze lungi între cadre.

`fps_per_trial` măsoară cadrele analizate pe secundă de probă, inclusiv timpul după o oprire prematură. `geometry_p95_ms` include etapa geometrică și operațiile asociate din acel apel. Nu măsoară latența completă până la afișare. Compară rezultatele între rulări făcute în același mod.

## Experimente de angajament pe DAiSEE

Am comparat clasificarea angajamentului pe patru niveluri folosind [DAiSEE](https://people.iith.ac.in/vineethnb/resources/daisee/index.html), PyTorch și MobileNetV3 Small. Cohorta comună cu regiuni faciale utilizabile cuprinde 5.080 de clipuri de antrenare de la 69 de persoane și **1.392 de clipuri de validare de la 19 persoane**.

| Variantă | Acuratețe | Acuratețe echilibrată | Macro-F1 | MAE |
|---|---:|---:|---:|---:|
| Clasa majoritară | 56,97% | 25,00% | 0,1815 | 0,4461 |
| Cadru complet, aceeași cohortă | 51,01% | 25,92% | 0,2432 | 0,5359 |
| A · față decupată, extractor înghețat | 47,20% | 26,37% | 0,2439 | 0,5826 |
| B · față decupată, ajustare parțială | 52,95% | 27,89% | **0,2627** | 0,5187 |

Varianta B are cel mai bun macro-F1 din comparație, dar variantele A și B au prezis exclusiv clasele 2 și 3. Cele două niveluri rare au rămas nedetectate. Aceste valori provin din validare. Predictorul de angajament rămâne inactiv în demonstrația standard. Vezi [experimentele din etapa 13](docs/ml/daisee-stage13-finetuning.md) și [decizia din etapa 14](docs/ml/stage14-research-decision.md).

## Lucrări relevante

Anii corespund versiunilor arXiv. Fiecare rezultat aparține protocolului lucrării respective. Sarcinile, etichetele și selecția datelor diferă între studii.

| Autori și an | Lucrare și aplicație | Tehnologie și metodă | Rezultat raportat | Limită și relevanță pentru proiect |
|---|---|---|---|---|
| Abdelrahman și colab., 2022 | [L2CS-Net](https://arxiv.org/abs/2203.03339) · direcția privirii | Rețea convoluțională cu estimare separată a unghiurilor | Eroare unghiulară de 3,92° pe MPIIGaze și 10,41° pe Gaze360 | Eroarea depinde de condițiile de captură. Pentru măsurarea în grade ar trebui să avem o referință externă. |
| Abedi și colab., 2023 | [Bag of States](https://arxiv.org/abs/2301.06730) · angajament video | Histograme de stări afective și comportamentale, clasificare ordinală | Acuratețe de 66,58% pe DAiSEE | Agregarea pierde ordinea evenimentelor. Păstrăm și evoluția pe minute. |
| Malekshahi și colab., 2024 | [A General Model for Detecting Learner Engagement](https://arxiv.org/abs/2405.04251) · participare la curs | Rețea convoluțională și clasificator KNN pe date echilibrate | Acuratețe de 67,64% pentru angajament | Echilibrarea schimbă distribuția. Raportăm și performanța pe clasele rare. |
| Mandia și colab., 2025 | [Transformer-Driven Modeling of Variable Frequency Features](https://arxiv.org/abs/2502.10813) · cursuri online | EngageFormer combină trei frecvențe temporale cu un Transformer | Acuratețe de 63,9% pe DAiSEE | Performanța pe clipuri nu stabilește viteza pe patru fluxuri. Măsurăm separat debitul. |
| Gothwal și colab., 2025 | [ViBED-Net](https://arxiv.org/abs/2510.18016) · angajament din video | EfficientNetV2 și LSTM folosesc fața și scena | Acuratețe de 73,43% pe DAiSEE | Clasa foarte scăzută rămâne dificilă. Verificăm câte exemple din fiecare clasă sunt recuperate. |

## Echipa și verificarea codului

| Membru | Contribuție principală |
|---|---|
| Artiom · P1 | Analiză facială, orientare vizuală și experimente ML |
| Ilie · P2 | Captură, procesarea imaginilor, urmărire și motor video |
| Ema · P3 | Interfață PySide6 și gestionarea surselor din aplicație |

Din mediul virtual activ, rulează testele disponibile pentru interfață, sesiune și lecție.

```powershell
$env:PYTHONPATH = Join-Path $PWD 'src'
python -m pytest -q lectie_video sesiune_video tests/ui/test_guided_studio.py
```

Testele sintetice verifică fluxul datelor și exporturile. Performanța pe laptop, camera fizică și întâlnirile reale se verifică separat.

**Documentație suplimentară** · [Ghidul lecției](START-LECTIE.md) · [Surse și captură](START-SESIUNE.md) · [Calculul orientării](docs/visual-orientation.md) · [README tehnic anterior, CLI și experimente](README-tehnic.md)
