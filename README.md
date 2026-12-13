# Analiza atenției și angajamentului — laborator video

## Arhitectura generală a aplicației

### 1. Introducere

Aplicația integrată separă **P1 — analiză facială și modele**, **P2 — captură și motor video** și **P3 — interfață PySide6**. Desktopul REAL folosește o singură captură per sursă, reutilizează rezultatele MediaPipe pentru geometrie și indicele experimental de orientare vizuală și păstrează separat predictorul ML de angajament. Nu măsoară atenția cognitivă. Integrarea este prezentă în istoricul branch-ului `codex/video-engagement-ml`; schema descrie arhitectura desktop, iar experimentele ML offline sunt documentate separat mai jos. Auditul Etapei 14 nu a executat push sau merge.

### 2. Schema principală

Săgețile arată comenzi/date și apeluri cu răspuns. Geometria rulează în workerul sursei; **InferenceWorker este unic numai pentru predictorul ML**, nu pentru toate operațiile MediaPipe/YuNet. Fluxurile alternative de jos se pornesc separat, explicit.

```mermaid
flowchart TB
    USER["Utilizator / materiale autorizate"] --> ENTRY["__main__.py / desktop.py / start-desktop.ps1"]
    COMMON["Comun: contracts.py + config.py<br/>SourceConfig, FramePacket, PreparedSequence, rezultate"]
    subgraph P3["P3 - Interfață, firul Qt principal"]
        UI["ui/main_window.py<br/>Surse explicite, Start / Stop / Restart"]
        CARD["ui/source_card.py + orientation_trend.py<br/>Preview asociat cadrului, geometrie, indice 0-100 sau N/A"]
        HIST["ui/history.py<br/>Istoric P1 limitat și export CSV"]
    end
    ENTRY --> UI
    UI -->|"comenzi + SourceConfig"| CTRL
    COMMON -.-> CTRL
    COMMON -.-> ML
    subgraph P2["P2 - Motor și video"]
        CTRL["engine/controller.py<br/>EngineController + ResultGate"]
        SW["engine/workers.py: SourceWorker<br/>un QThread per sursă / rulare"]
        SRC["video/sources.py + video_processor.FrameClock<br/>FileSource / LiveSource; o captură per sursă"]
        DET["video/preprocessing.py + video/tracking.py<br/>YuNet, casete / cropuri, tracking IoU"]
        PREP["video/sequences.py + video/preprocessing.prepare_bgr<br/>SequenceBuilder per track; RGB float32 TCHW"]
        SCHED["engine/scheduler.py: LatestScheduler<br/>cozi limitate; alternare surse; înlocuire pending"]
        IW["engine/workers.py: InferenceWorker<br/>un singur QThread pentru predictorul ML"]
        STORE["PreviewStore / FeatureStore + engine/stats.py<br/>ultimele date, notificări limitate, statistici"]
        BRIDGE["engine/facial.py: FacialAnalysisSession<br/>adaptor geometric executat în SourceWorker"]
        CTRL -->|"creează / oprește"| SW
        SW -->|"read"| SRC
        SRC -->|"BGR + frame_id + timp"| DET
        DET -->|"FramePacket + track_ids"| BRIDGE
        DET -->|"crop BGR per track"| PREP
        PREP -->|"InferenceRequest / PreparedSequence"| SCHED
        SCHED -->|"o cerere la un moment dat"| IW
        DET -->|"preview"| STORE
        STORE -->|"poll + signals Qt; source_id / run_id"| CTRL
        IW -->|"PredictionResult / MODEL_UNAVAILABLE"| CTRL
    end
    subgraph P1G["P1 - Geometrie și analiză temporală reutilizabile"]
        LM["face_landmarker.py: MediaPipe Tasks VIDEO<br/>o instanță per sursă / rulare, maximum o față"]
        GEOM["head_pose.py + eye_features.py<br/>matrice 4x4, yaw / pitch / roll, EAR și iris"]
        TEMP["temporal_analysis.py<br/>ferestre 5 / 10 / 30 s, clipiri cu praguri individuale"]
        ORIENT["ai/visual_orientation.py<br/>VisualOrientationEstimator, referință explicită, fereastră 10 s<br/>100 * (0.60 * head + 0.40 * eyes); nu atenție validată"]
        DTO["facial_features.py + video_processor.measurement<br/>FacialFeatureResult / VideoMeasurement / availability"]
        BRIDGE -->|"cadrul deja capturat"| LM
        LM -->|"landmarks + matrice; asociere YuNet verificată"| GEOM
        GEOM -->|"VideoMeasurement"| TEMP
        GEOM -->|"yaw / pitch + irisuri existente"| ORIENT
        TEMP --> DTO
        ORIENT --> DTO
        DTO -->|"AnalyzedPreview + rezultat același cadru"| STORE
    end
    subgraph P1ML["P1 - Predictor ML opțional, separat de geometrie"]
        PKG["ai/package.py + ai/models.py + models.EngagementModel<br/>manifest.json + weights.pt; MobileNetV3 + mean / GRU"]
        ML["ai/predictor.py: RealPredictor<br/>PreparedSequence -> ModelOutput, niveluri 0-3"]
        DATA["ai/data.py + ai/evaluation.py + metrics.py<br/>manifest / cache NPZ / comparații offline"]
        PKG -->|"pachet local compatibil, încărcat o dată"| ML
        DATA -.->|"cache NPZ / validare offline prin CLI"| ML
        IW -->|"predict, fără altă preprocesare"| ML
        ML -->|"ModelOutput către worker"| IW
    end
    CTRL -->|"geometrie + preview sincronizat"| CARD
    CTRL -->|"rezultate P1 separate"| HIST
    subgraph EXP["Sistem experimental local, separat de controlul desktop D01"]
        CAL["calibration.py / calibrate_session.py<br/>profil C01: neutru, EAR, irisuri"]
        PLAN["experimental.py / experimental_session.py<br/>C01 -> D01 -> Freeze -> V01; hashuri și proveniență"]
        DASH["ui/experimental_dashboard.py + dashboard_data.py<br/>PySide6 QtCharts; sesiuni, video pentru adnotare manuală"]
        VAL["validation.py / run_validation.py<br/>coverage, clipiri, stabilitate; erori numai cu referințe"]
        CAL --> PLAN
        CAL -->|"profil opțional"| BRIDGE
        PLAN -->|"plan înghețat: CLI D / V"| BRIDGE
        DASH -->|"CSV + marcaje independente + configurație"| VAL
        PLAN --> VAL
    end
    subgraph FILES["Stocare locală și exporturi"]
        GEOOUT["facial_export.py + orientation_export.py<br/>measurements / temporal / blinks CSV<br/>visual_orientation CSV / JSONL / JSON + summary / receipt JSON"]
        MLCSV["CSV istoric P1; separat de CSV geometric"]
        REPORT["SessionStore, profils / plan JSON, conditions / manual CSV<br/>report.json + metrics.csv + comparații"]
    end
    BRIDGE -->|"scriere incrementală, independentă de UI"| GEOOUT
    GEOOUT -->|"încărcare după Stop / EOF"| DASH
    UI -->|"deschide dashboard după închiderea exportului"| DASH
    HIST --> MLCSV
    VAL --> REPORT
    DASH --> REPORT
    subgraph OTHER["Fluxuri alternative explicite, nu rulează în paralel automat"]
        ALT["pipeline.py / vision.py / model_stats.py / terminal.py<br/>CLI imagine / video; expresii HF opționale"]
        SOLO["run_video_analysis.py + video_processor.VideoProcessor<br/>geometrie standalone, fără motor P2"]
        DEMO["--demo: FakePredictor + motor P2<br/>--ui-demo: DemoEngine; SIMULARE"]
        LEGACY["app.py / legacy_ui.py / runtime.py<br/>prototip păstrat; run.ps1"]
    end
    ENTRY -.->|"image / video / --terminal"| ALT
    ALT -->|"frames / windows CSV, summary JSON, errors.log"| REPORT
    SOLO -->|"numai CSV-urile faciale"| GEOOUT
    ENTRY -.->|"numai flag explicit"| DEMO
    USER -.->|"run_video_analysis.py explicit"| SOLO
    USER -.->|"run.ps1 / app.py explicit"| LEGACY
```

Sursă editabilă: [system-architecture.mmd](docs/diagrams/system-architecture.mmd). Diagrame separate: [traseu video](docs/system-architecture.md#5-detailed-video-data-flow) și [C01 → D01 → Freeze → V01](docs/system-architecture.md#10-calibration--validation).

### 3. Module principale

| Modul | Responsabilitate | Tehnologii | Intrare | Ieșire |
|---|---|---|---|---|
| `desktop.py`, `__main__.py` | Compunere REAL / alegerea modului | Python, PySide6 | Argumente, căi locale | Motor injectat în UI |
| `ui/main_window.py`, `source_card.py`, `orientation_trend.py`, `history.py` | P3: surse explicite, control, preview, istoric/export | PySide6, QPainter, Signal/Slot | Rezultate și stări P2 | Widgeturi, comenzi, CSV P1 |
| `engine/controller.py`, `workers.py`, `scheduler.py`, `stats.py` | P2: lifecycle, QThread per sursă, worker ML unic, cozi limitate | QtCore, threading | SourceConfig / cadre / cereri | Preview, features, PredictionResult, status |
| `video/sources.py`, `tracking.py`, `preprocessing.py`, `sequences.py` | P2: captură, timestampuri, YuNet, IoU, secvențe | OpenCV, NumPy | Video / cameră / rețea explicită | FramePacket, cropuri, PreparedSequence |
| `engine/facial.py`, `facial_features.py` | Adaptor integrare P2/P1 și asociere sigură cadru-track | Python, NumPy | FramePacket deja capturat | FacialFeatureResult, AnalyzedPreview |
| `face_landmarker.py`, `head_pose.py`, `eye_features.py` | P1: landmarks, rotație SVD, EAR și iris | MediaPipe, NumPy | BGR, model .task | Unghiuri / ochi cu availability |
| `temporal_analysis.py`, `ai/visual_orientation.py` | P1: ferestre, clipiri individuale, aliniere experimentală | Python, NumPy pentru temporal | Măsurători și referință | TemporalUpdate, indice 0–100 / N/A |
| `ai/data.py`, `models.py`, `package.py`, `predictor.py`, `evaluation.py` din `ai/` | P1: cache/manifest, model local, inferență și comparații | NumPy; PyTorch/Torchvision opționale | PreparedSequence și pachet valid | ModelOutput sau MODEL_UNAVAILABLE |
| `contracts.py`, `config.py` | Contractul comun P1/P2/P3 | Python, NumPy | Date și configurație | Tipuri validate, preprocessing_id |
| `facial_export.py`, `orientation_export.py` | Export incremental geometric și sidecar indice | CSV, JSON, JSONL | Măsurători / evenimente / scor | Fișiere per sursă/rulare |
| `calibration.py`, `experimental.py`, `validation.py`, `dashboard_data.py`, `ui/experimental_dashboard.py` | Profile C, dezvoltare D, freeze, V, adnotări/rapoarte | NumPy, PySide6 QtCharts | CSV, referințe independente, plan | Metrici justificate, sesiuni și rapoarte |
| `pipeline.py`, `vision.py`, `model_stats.py`, `video_processor.py`, `legacy_*` | Fluxuri CLI / standalone / legacy separate | OpenCV, HF opțional, Qt legacy | Surse/argumente explicite | Rapoarte sau UI alternativă |

Inventarul arhitectural istoric, anterior modulelor ML noi, cu **65 fișiere Python de pachet + 7 scripturi root + 3 launchere**, simboluri, intrări/ieșiri și **188 muchii de import interne** este în [system-module-inventory.md](docs/system-module-inventory.md).

### 4. Traseul unui videoclip

Utilizatorul alege sursa → `MainWindow` trimite Start → `EngineController` creează un run → `SourceWorker` citește cadrele → YuNet și tracking → `FacialAnalysisSession` reutilizează cadrul pentru o singură inferență MediaPipe → cap/ochi → temporal și indice vizual → export incremental și preview sincronizat în UI. Separat, cropurile formează secvențe pentru scheduler și RealPredictor, dacă există pachet valid. După Stop/EOF și închiderea exporturilor, dashboardul poate încărca măsurătorile. Video-ul pentru adnotare se deschide separat, explicit, fără a reporni analiza.

### 5. Tehnologii folosite

Python, NumPy și PySide6 sunt baza declarată. **OpenCV** asigură captură/YuNet, **MediaPipe Tasks** furnizează reperele, **QtCharts** este folosit de dashboard, iar curba indicelui din card folosește QPainter. **PyTorch/Torchvision** sunt opționale pentru modelul ML și cercetarea offline. **Transformers/Hugging Face + Pillow** aparțin CLI-ului separat de expresii. pytest/pytest-qt sunt pentru testare; Matplotlib este opțional pentru rapoarte cu grafice. PyQt5 este numai fallback legacy. Extra-ul istoric scikit-learn este declarat, dar metricile curente folosesc NumPy. [Utilizări, versiuni și dependențe absente](docs/system-architecture.md#3-external-dependencies).

### 6. Pornire și instrumente

Din rădăcina checkout-ului integrat, într-un venv pregătit pentru acel checkout. În worktree, selectează explicit codul acestuia pentru a evita importul unei instalări de pe alt branch:

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
$env:PYTHONUTF8 = '1'

# REAL: folosește un venv existent; nu pornește surse automat
.\start-desktop.ps1
# Echivalent Python, cu modelul local disponibil
python -m audience_analysis --ui --face-landmarker-model models/face_landmarker.task

# DEMO: simulări explicite
python -m audience_analysis --demo --config configs/demo.json
python -m audience_analysis --ui-demo

# P2 integrat, fără widgeturi; înlocuiește calea cu un video autorizat
python -m audience_analysis.engine.cli --source "C:\date\D01.mp4" --model models/face_landmarker.task --output-dir results/p2 --session-id D01 --role development

# Dashboard și ajutor pentru calibrare / sesiuni / validare / pachet P1
python run_dashboard.py
python calibrate_session.py --help
python experimental_session.py --help
python run_validation.py --help
python -m audience_analysis.ai.cli --help
```

Pentru indice: în REAL pornește videoclipul, apasă **Calibrează referința vizuală** și menține poziția până la READY; scorul se calculează din date noi după calibrare. Formula este `100 * (0.60 * head_alignment + 0.40 * eye_alignment)`, cu toleranțe experimentale configurabile. Nu necesită ponderi de angajament. Inițial și la acoperire insuficientă apare N/A.

Instalarea și CLI-urile alternative sunt păstrate mai jos; lista completă de entry points și aliasuri este în [lifecycle și comenzi](docs/system-architecture.md#13-runtime-lifecycle). Modelul `.task` și ponderile/cache-urile nu se obțin automat din Git sau prin instalarea pachetelor.

### 7. Arhitectura detaliată

[Documentație completă](docs/system-architecture.md) · [Inventar pe fișiere](docs/system-module-inventory.md) · [Raportul verificării](docs/system-architecture-verification.md). Include fluxuri P1/P2/P3, contracte, fire, surse, lifecycle, exporturi, moduri legacy și protocolul C/D/V. Diagramele Mermaid sunt editabile în [docs/diagrams/](docs/diagrams/).

### 8. Limite actuale

RealPredictor este implementat. Există modele DAiSEE antrenate și evaluate offline, dar niciunul nu a trecut toate criteriile de acceptare și pachetele ROI nu sunt direct compatibile cu RealPredictor; canalul desktop poate raporta MODEL_UNAVAILABLE în timp ce geometria continuă. MediaPipe procesează maximum o față și cere asociere sigură cu trackingul P2. Indicele vizual reprezintă aliniere față de o referință, cu `validated_for_attention=false`; nu este procent de atenție.

Desktopul REAL configurează sesiuni D01; evaluarea V01 cu plan înghețat se face prin instrumentele experimentale dedicate. Referința indicelui este specifică rulării și nu este transferată prin planul C→V; nici scorul nu are încă validare independentă. Dashboardul analizează CSV-ul geometric; sidecarurile scorului nu au un panou propriu acolo. Testele sintetice nu sunt validare pe persoane. [Limitări complete](docs/system-architecture.md#16-current-limitations).


## Pipeline integrat P2 + geometrie Artiom

Pe `integration/artiom-ilie-video`, `python -m audience_analysis.engine.cli`
folosește efectiv EngineController/SourceWorker: o captură P2, YuNet/tracking,
MediaPipe reutilizat, head pose/ochi și analiză temporală, cu export incremental
pentru dashboard. P1 rămâne separat; fără pachet real apare MODEL_UNAVAILABLE.
Nu este implementat un scor de atenție. Comenzile verificate, contractele,
testele și limitările sunt în [raportul integrării](docs/artiom-ilie-integration.md).
În worktree setează PYTHONPATH la propriul director `src`, ca să nu imporți
versiunea instalată a altui branch. Demo-ul UI existent nu activează implicit
geometria și nu reprezintă această comandă integrată.

Prototip Python pentru **experimente pe materiale autorizate**, cu aplicație desktop, preprocesare comună și comparație R0/R1/R2. Etichetele estimate nu sunt măsurători ale atenției și nu sunt destinate evaluării sau monitorizării operaționale a studenților.

Bilanțul istoric al ramurii și taskurilor P1: [bilanțul de finalizare](docs/artiom-branch-completion.md). Mediul separat verificat și versiunile: [docs/environment.md](docs/environment.md). Predictorul P1, manifestele și comparațiile sunt documentate în [docs/p1-data-model.md](docs/p1-data-model.md). Starea ML actuală, inclusiv evaluările DAiSEE offline și limitele lor, este în [auditul Etapei 14](docs/ml/stage14-data-quality-audit.md).

## Interfață de terminal pentru cadre și videoclipuri

Acest flux CLI rulează în terminal, primește o imagine sau un videoclip local, citește videoclipul incremental și exportă rapoarte. Nu salvează imagini cu fețe și nu identifică persoane.

```powershell
py -3.13 -m venv .venv-local
$env:PYTHONUTF8 = "1"
.\.venv-local\Scripts\python.exe -m pip install -c configs/constraints-windows-py313.txt -e ".[terminal,model,vision,dev]"

# imagine
.\.venv-local\Scripts\python.exe -m audience_analysis image --input C:\cale\către\frame.png --output-dir results\image

# video, cu un cadru selectat pe secundă
.\.venv-local\Scripts\python.exe -m audience_analysis video --input C:\cale\către\video.mp4 --sample-interval 1 --device auto --output-dir results\video
```

Pentru pornire simplă pe Windows există și launcherul `start-analysis.ps1`. Fără argumente, cere calea fișierului; detectează automat dacă este imagine sau videoclip și creează un director de rezultate cu dată/oră.

```powershell
.\start-analysis.ps1
.\start-analysis.ps1 -InputPath "C:\cale\către\video.mp4" -SampleInterval 1
.\start-analysis.ps1 -InputPath "C:\cale\către\video.mp4" -PythonPath ".\.venv-completion\Scripts\python.exe"
```

Modelul [jihedjabnoun/vit-face-emotion-recognition](https://huggingface.co/jihedjabnoun/vit-face-emotion-recognition) folosește revizia fixată `ec667156e4f9a2e329911a1da5c13572ae3d75d4`, din cache-ul local implicit. Pentru descărcare este necesar `--allow-model-download`. Este încărcat o dată pe proces pentru fața principală (cea mai mare casetă YuNet). CLI-ul video agregă fără a reține toate rezultatele; CSV-urile se scriu incremental în directorul nou cerut, inclusiv un raport parțial la Ctrl+C. Rapoartele nu includ implicit calea absolută a sursei. API-ul păstrează opțiunea istorică `retain_frames=True`; pentru sesiuni lungi folosește `retain_frames=False` și `report_dir` de la început.

Exemplele directe folosesc un mediu nou `.venv-local`; păstrează `.venv` original și orice mediu asociat unui V înghețat. Mediul verificat în această livrare este `.venv-completion`. Launcherul îl preferă dacă există și permite alegerea explicită prin `-PythonPath`; nu modifică mediile. `-AllowModelDownload` transmite autorizarea explicită de descărcare către CLI. Launcherul pornește Python cu UTF-8; pentru comenzile directe păstrează `$env:PYTHONUTF8="1"` în PowerShell.

Modelul are șapte clase (`Anger`, `Disgust`, `Fear`, `Happiness`, `Neutral`, `Sadness`, `Surprise`) și se așteaptă la o față clară, proeminentă în imagine. MediaPipe Face Landmarker este opțional și necesită un fișier local `.task`: `--face-landmarker-model C:\cale\face_landmarker.task`. Adaptorul furnizează unghiurile geometrice ale capului și păstrează `unknown` pentru atenție. Acest flux nu încarcă automat modelele DAiSEE offline; fără pachet P1 compatibil, rezultatul rămâne explicit „Model de angajament indisponibil”.

## MediaPipe Face Landmarker pe o fotografie

Modulul reutilizabil `audience_analysis.face_landmarker` este folosit atât de scriptul foto, cât și de adaptorul existent `MediaPipeHeadPose` din `vision.py`. Utilizează Tasks API în modul IMAGE, maximum o față, cu blendshapes și matricea facială activate. Modelul local se află în `models/face_landmarker.task`; fișierele `.task` sunt ignorate de Git și nu se descarcă automat. Un alt laptop trebuie să primească separat modelul compatibil, din sursa oficială [MediaPipe](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker/python).

```powershell
.\.venv-local\Scripts\python.exe -m pip install -e ".[vision,dev]"
.\.venv-local\Scripts\python.exe test_face_landmarker.py --input "data/test/img1.jpg"

# căi configurabile, relative la directorul curent
.\.venv-local\Scripts\python.exe test_face_landmarker.py --input "data/test/img1.jpg" --model "models/face_landmarker.task" --output "results/face_landmarker_result.png"
```

La o față detectată, consola afișează numărul de fețe procesate (maximum 1), numărul de landmarks (în mod normal 478), primele 10 blendshapes în ordinea scorurilor și matricea 4×4. Imaginea cu punctele verzi se salvează explicit la executarea scriptului; directorul de ieșire este creat automat. Dacă nu se detectează față, consola spune acest lucru și se salvează o copie fără puncte. O imagine lipsă/invalidă sau un model lipsă produce mesaj de eroare și cod de ieșire nenul. Fotografia originală nu poate fi aleasă ca ieșire.

API: `with FaceLandmarker(model_path) as detector: result = detector.process(frame_bgr)`. `result.faces` conține landmarks `(x,y,z)`, blendshapes `(name,score)` și `transformation_matrix` sau `None`. Randarea este separată prin `draw_landmarks`. Importul modulului nu pornește MediaPipe; modelul se încarcă la construirea detectorului și se eliberează la ieșirea din `with`.

Etapa 2 adaugă `head_pose.py`: rotația este separată prin SVD de scalare și translație, apoi convertită în yaw/pitch/roll în grade. Scriptul afișează unghiurile în consolă și peste fotografie. Pentru calibrare neutră:

```powershell
.\.venv-local\Scripts\python.exe test_face_landmarker.py --input "data/test/img1.jpg" --neutral-image "data/test/neutral.jpg" --output "results/head_pose.png"
```

Convențiile axelor, ordinea rotațiilor, semnele, calibrarea și limitele sunt în [docs/head-pose.md](docs/head-pose.md). Fără o matrice validă, unghiurile rămân indisponibile. Scriptul foto nu calculează atenția. IMAGE este pentru fotografie; VIDEO cu timestampuri strict crescătoare este implementat în etapa 4. Verificarea inițială MediaPipe: [docs/face-landmarker-verification.md](docs/face-landmarker-verification.md).

## Etapa 3 — ochi, EAR și poziția aproximativă a irisului

`eye_features.py` reutilizează reperele deja extrase. Returnează separat pentru fiecare ochi EAR, centrul și poziția relativă a irisului, plus abaterile față de o referință neutră. Etichetele left/right sunt ale subiectului. Scriptul foto afișează aceste valori, head pose și contururile ochilor peste imagine:

```powershell
.\.venv-local\Scripts\python.exe test_face_landmarker.py --input "data/test/img1.jpg" --output "results/eyes.png"
.\.venv-local\Scripts\python.exe test_face_landmarker.py --input "data/test/img1.jpg" --neutral-image "data/test/neutral.jpg" --output "results/eyes_calibrated.png"
```

`--min-open-ratio` permite o limită individuală opțională EAR/EAR_neutru pentru disponibilitatea irisului; nu există prag universal de clipire. Geometria insuficientă sau lipsa feței produce valori indisponibile. API-ul `vision.MediaPipeHeadPose.geometry` returnează head pose și ochi dintr-o singură inferență. Formule, indicii oficiali, calibrare și limitări: [docs/eye-features.md](docs/eye-features.md).

## Etapa 4 — fișiere video și webcam, geometrie facială

`run_video_analysis.py` procesează sincron fiecare cadru cu o singură instanță MediaPipe VIDEO. Afișează head pose, ochi/irisuri, EAR, FPS de procesare și starea detecției. Q oprește sesiunea. Exemple:

```powershell
.\.venv-local\Scripts\python.exe run_video_analysis.py --source 0
.\.venv-local\Scripts\python.exe run_video_analysis.py --source "data/test/video.mp4" --show-landmarks
.\.venv-local\Scripts\python.exe run_video_analysis.py --source "data/test/video.mp4" --no-display --output-csv "results/measurements.csv"
```

Modelul implicit este `models/face_landmarker.task`; `--neutral-image` calibrează orientarea și ochii cu aceeași instanță. CSV-ul este opțional și trebuie să fie un fișier nou. Nu se înregistrează automat imagini sau video. Timestampuri, structură CSV, performanța măsurată și limite: [docs/video-processing.md](docs/video-processing.md).

## Etapa 5 — ferestre temporale și evenimente geometrice

`temporal_analysis.py` adaugă ferestre glisante de 5/10/30 secunde, mișcarea capului și irisurilor, clipiri cu histerezis și filtrare geometrică opțională. Istoricul este limitat, duratele folosesc timestampurile și datele lipsă nu sunt interpolate. Clipirile necesită praguri EAR individuale; exemplul de configurare le păstrează dezactivate.

```powershell
.\.venv-local\Scripts\python.exe run_video_analysis.py --source 0 --show-temporal --temporal-config configs/temporal.example.json
.\.venv-local\Scripts\python.exe run_video_analysis.py --source "data/test/video.mp4" --no-display --output-temporal-csv "results/temporal.csv" --output-blinks-csv "results/blinks.csv"
```

Exportul temporal și exportul clipirilor sunt independente de CSV-ul brut `--output-csv`. Evenimentele automate sunt etichetate ca nevalidate experimental. Configurare, formule, calibrare și comparare cu referințe manuale: [docs/temporal-analysis.md](docs/temporal-analysis.md).

## Etapa 6 — calibrare și evaluare cantitativă

`calibrate_session.py` creează profile locale pentru head pose neutru, EAR și iris. `run_video_analysis.py --calibration profil.json` reutilizează profilul. `run_validation.py` evaluează CSV-urile față de referințe compatibile și exportă JSON/CSV, cu grafice opționale:

```powershell
.\.venv-local\Scripts\python.exe calibrate_session.py --neutral-image "data/test/neutral.png" --session-id C01 --output "results/calibration_C01.json"
.\.venv-local\Scripts\python.exe run_validation.py --measurements "results/V01_frames.csv" --config "configs/validation.example.json" --output-dir "results/V01_report"
```

Fără referințe independente nu se raportează precizie în grade. Sesiunile declarate pentru calibrare și evaluarea finală sunt verificate separat. Protocolul, formulele, scenariile și comenzile complete sunt în [docs/calibration-validation.md](docs/calibration-validation.md); structura datelor locale este în [validation_dataset/README.md](validation_dataset/README.md).

## Etapa 7 — dashboard experimental local

Dashboardul folosește PySide6 și QtCharts, deja compatibile cu proiectul. Încarcă CSV-uri, afișează curbe cu goluri pentru măsurători indisponibile, permite adnotarea manuală pe cadre video și reutilizează motorul de validare.

```powershell
.\.venv-local\Scripts\python.exe run_dashboard.py
.\.venv-local\Scripts\python.exe run_dashboard.py --measurements "results/V01_frames.csv" --session-id V01
```

Video este opțional. Sesiunile și rapoartele sunt salvate numai la cerere; marcajele manuale sunt separate de predicții. Instalare, sincronizare, export și protocolul practic: [docs/dashboard-validation.md](docs/dashboard-validation.md).

## Etapa 8 — evaluare experimentală C01 / D01 / V01

Fluxul local separă calibrarea de dezvoltare și validarea independentă. Configurația finală include profilul, parametrii temporali, modelul și versiunea codului; V01 necesită pachetul înghețat și verificarea provenienței CSV. Dashboardul permite adnotarea independentă a condițiilor/absenței feței și compararea sesiunilor, cu N/A pentru metricile fără referințe suficiente. Nu este implementat un clasificator de atenție.

```powershell
.\.venv-local\Scripts\python.exe experimental_session.py --help
.\.venv-local\Scripts\python.exe run_dashboard.py
```

Protocolul complet, comenzile C01 → D01 → V01, exportul rapoartelor, reproducibilitatea și eliminarea datelor: [docs/real-world-evaluation.md](docs/real-world-evaluation.md). Datele tehnice sintetice nu constituie validare experimentală pe persoane.

## Task 04 — mini-template comun P1/P2/P3

Livrarea din 15 octombrie 2026 este un **schelet executabil cu simulări explicite**, nu MVP-ul cu model antrenat. Demo-urile nu folosesc oameni, camere, rețea, dataset sau ponderi. Nu se face antrenare. Datele simulate nu sunt rezultate experimentale.

Codul anterior a fost păstrat în același pachet. Contractele lui sunt în `legacy_contracts.py`, fereastra în `legacy_ui.py`, iar vechea intrare `audience_analysis.app` rămâne disponibilă separat și nu este activată de noile demo-uri. Nu există un al doilea proiect instalabil. Modulele reale anterioare sunt material de adaptat, nu o implementare validată a noului contract.

### Instalare locală

Țintă de compatibilitate a sursei: Python 3.11/3.12. Calculatorul disponibil are Python **3.13.2**, pe care au fost executate verificările curente; 3.11/3.12 necesită verificare separată. Nu este necesară instalarea pachetelor AI/video pentru mini-template.

```powershell
python -m venv .venv-local
.\.venv-local\Scripts\python.exe -m pip install -e ".[dev]"
```

Mediul `.venv` existent este păstrat. Verificările de consolidare folosesc `.venv-completion`, instalat separat din wheel. Dependențe de bază: NumPy și PySide6. `[terminal]`/`[video]` folosesc opencv-contrib-python, `[model]` include torch/torchvision, Transformers și Pillow, `[dev]` include pytest/pytest-qt. Folosește o singură distribuție OpenCV într-un mediu nou. Rețeta și limitele exacte sunt în [docs/environment.md](docs/environment.md); nu modifica mediul unui V înghețat.

`requirements-lock.txt` este snapshotul istoric al prototipului anterior, nu un lock al mini-template-ului. Versiunile verificate acum sunt consemnate în `docs/task04-verification.md`; nu pretindem verificarea tuturor combinațiilor permise de pyproject.

### Exemple independente și integrare

```powershell
# P1: NumPy + predictor fix, fără Qt/cv2/torch/GPU
.\.venv-local\Scripts\python.exe -m audience_analysis.examples.p1_predictor_demo

# P2: QCoreApplication, două surse sintetice, patru rezultate, oprire controlată
.\.venv-local\Scripts\python.exe -m audience_analysis.examples.p2_engine_demo

# P3: scenariu independent, fără motorul P2
.\.venv-local\Scripts\python.exe -m audience_analysis --ui-demo

# Mini-template P1/P2/P3, numai simulare (pentru REAL vezi --ui de mai sus)
.\.venv-local\Scripts\python.exe -m audience_analysis --demo --config configs/demo.json

# Fără flag: afișează ajutorul, fără pornirea surselor
.\.venv-local\Scripts\python.exe -m audience_analysis
```

În fereastră, apasă **Pornește**. `--ui-demo` emite un scenariu scurt cu rezultat fix, eroare și stop. `--demo` formează secvențe din dreptunghiuri animate și le trece prin scheduler și FakePredictor. Ambele au banner permanent **SIMULARE — fără analiză AI reală**. Butonul Oprește invalidează rularea; închiderea ferestrei așteaptă asincron finalizarea cooperativă a lucrătorilor.

`run.ps1` este păstrat ca launcher al aplicației anterioare; pentru taskul 04 folosește comenzile de mai sus.

### Structură și primii pași

| Responsabil | Primul fișier de citit | Primul TODO |
|---|---|---|
| P1 — date și AI | [ai/README.md](src/audience_analysis/ai/README.md), apoi `ai/predictor.py` | Date autorizate, ponderi reale și evaluare/paritate Colab; infrastructura software este implementată |
| P2 — motor și video | [engine/README.md](src/audience_analysis/engine/README.md), apoi `engine/controller.py` | Validarea pe surse autorizate; adaptorul real, trackingul și FramePacket sunt implementate în integrare |
| P3 — interfață | [ui/README.md](src/audience_analysis/ui/README.md), apoi `ui/main_window.py` | Verificare manuală UI pe surse autorizate; formularul și cardurile utilizează motorul injectat |

Contractul comun este descris în [docs/contracts.md](docs/contracts.md). Fișele originale și promptul sunt păstrate în [docs/planning/](docs/planning/00_START_AICI.md), fără bifarea taskurilor. Cele trei notebookuri minimale sunt în `notebooks/template/`; notebookurile anterioare sunt păstrate și nu sunt rulate de taskul 04.

Template-ul implementează contracte validate, FakePredictor determinist, sursă sintetică, pregătire comună, cozi limitate, QThread AI unic, invalidare run_id, UI injectată și helper CSV. RealPredictor P1 este acum funcțional pentru pachete locale validate și raportează MODEL_UNAVAILABLE la lipsa lor. Citirea/detecția reală și UI-ul multi-sursă sunt implementate în fluxul integrat `--ui`; modurile simulate ale mini-template-ului nu le activează implicit.

### Testare

```powershell
.\.venv-local\Scripts\python.exe -m pytest
```

Selecția implicită acoperă `tests/contracts`, `tests/ai`, `tests/video`, `tests/engine`, `tests/ui` și `tests/terminal`. Testele terminalului nu necesită dataset, cameră, rețea sau model. Testele anterioare `tests/test_*.py` sunt păstrate separat și pot necesita opționale. Verificarea arhitecturală din 24 noiembrie 2026 le-a inclus explicit: **366 passed, 3 deselected**, fără markerii de antrenare/checkpoint; comanda și limitele sunt în [raportul actual](docs/system-architecture-verification.md).

Testele Qt folosesc implicit offscreen; aceasta nu echivalează cu verificarea vizuală manuală pe Windows. Vezi raportul verificării pentru comenzile executate și limite. Dacă folderul temporar al mediului restricționat nu permite scrierea, setează TEMP/TMP într-un subfolder `artifacts/tmp` și rulează pytest cu `--basetemp artifacts/pytest-task04`.
# Aplicația desktop integrată P1 / P2 / P3

Din worktree-ul UI, în PowerShell: `.\start-desktop.ps1`.
Scriptul folosește un venv existent și modelul
MediaPipe local; nu instalează și nu descarcă nimic. Alternativ, cu mediul și
PYTHONPATH configurate: `python -m audience_analysis --ui
--face-landmarker-model "C:\cale\face_landmarker.task"`.

Modul REAL deschide formularul fără surse pornite. Alege video sau indexul
camerei, modelul local și opțional profilul individual, apoi Pornește. Până la
patru surse explicite folosesc același controller P2; fiecare are preview și
rezultate separate. Head Pose, EAR, irisuri și temporal rămân geometrie; lipsa
ponderilor P1 apare MODEL_UNAVAILABLE și nu oprește geometria. După Stop/EOF,
exportă măsurătorile și evenimentele sau deschide dashboardul existent din UI.
`--demo` și `--ui-demo` rămân SIMULARE. Raport: [integrarea UI](docs/p1-p2-p3-ui-integration.md).
# Indice experimental de orientare vizuală

Aplicația REAL afișează acum **Indice experimental de orientare vizuală**,
0–100, calculat din geometria existentă. Este aliniere față de o referință,
nu procent sau probabilitate de atenție. Nu necesită ponderile de angajament P1.

Pornește `.\start-desktop.ps1`, alege un video autorizat și apasă Pornește,
apoi **Calibrează referința vizuală**. Menține poziția de referință cu ambii
ochi observabili până la READY. După calibrare se colectează date noi pentru
fereastra de 10 s. Inițial și la date insuficiente apare N/A. Pentru alte
ipoteze configurabile: `.\start-desktop.ps1 -OrientationConfig configs/visual_orientation.example.json`.

Referința se reface după restart sau schimbarea trackului. Fără față nu se
inventează scor zero. Exporturile existente includ sidecaruri CSV/JSONL/JSON
ale indicelui. [Formula, testele și limitările](docs/visual-orientation.md).

# Clasificator tabular Mendeley V3 (offline)

Model ML antrenat efectiv și separat de MobileNetV3/GRU, fără activare în UI.
Clasifică etichetele datasetului, nu măsoară atenția cognitivă. Pachetul local
este în `artifacts/tabular-v3-1.0.0`, ignorat de Git împreună cu datele brute.
Raportul măsurat: [experiment V3](docs/ml/experiment-v3.md).
[Matricea P1/P2 și corecțiile necesare](docs/ml/compatibility.md).
[Dataseturi candidate și strategia DAiSEE](docs/ml/datasets.md).

Instalare într-un venv activ: `python -m pip install -e ".[tabular,dev]"`.
Pentru reproducerea exactă folosește Python și lock-ul din pachet, fără
înlocuirea lock-ului istoric al proiectului. Comenzile nu descarcă date sau
modele; datasetul se indică explicit.

```powershell
python -m audience_analysis.ai.tabular audit "C:\cale\Students Attention Detection Dataset.zip" --out artifacts/v3-audit.json
python -m audience_analysis.ai.tabular train "C:\cale\Students Attention Detection Dataset.zip" --out artifacts/v3-experiment-nou --seed 42
python -m audience_analysis.ai.tabular inspect artifacts/v3-experiment-nou
python -m audience_analysis.ai.tabular evaluate artifacts/v3-experiment-nou "C:\cale\Students Attention Detection Dataset.zip" --trusted-local --out artifacts/v3-test-replay.json
python -m audience_analysis.ai.tabular predict artifacts/v3-experiment-nou "C:\cale\attention_detection_dataset_v3.csv" --trusted-local --input-kind mendeley-v3 --row 0 --out artifacts/v3-prediction.json
python -m audience_analysis.ai.tabular predict artifacts/v3-experiment-nou "C:\cale\measurements.csv" --trusted-local --input-kind p2-measurements --out artifacts/v3-p2-compatibility.json
```

`--row` este indexul rândului de date de la zero; fără el se procesează batch-ul.
`--limit` limitează un batch. Intrările P2 sunt blocate până la validarea
unităților și a caracteristicilor. Ieșirile includ status, schema, versiune,
calibrare și `p_dataset_attentive`, cu None la incompatibilitate.
`evaluate` reexecută strict testul exploratoriu înghețat; nu îl prezintă drept
validare independentă. Modelul nu este antrenat/încărcat la import.

Joblib poate executa cod la încărcare. `inspect` verifică JSON/hashuri fără
deserializare; `--trusted-local` este permis numai pentru pachete generate
local de tine. Hashurile nu autentifică un autor necunoscut.

# DAiSEE pe schema video P2

Flux separat: arhivă locală autorizată → manifest oficial → geometrie P2
și agregate per clip de 10s → clasificare engagement 0–3. Se reutilizează
YuNet, MediaPipe și estimatorii existenți, fără conversii Mendeley sau formule
manuale de engagement. Importul nu descarcă date/modele și nu antrenează.

```powershell
python -m audience_analysis.video.daisee manifest "C:\cale\DAiSEE.zip" --research-authorized --out artifacts/daisee/manifest.json
python -m audience_analysis.video.daisee extract artifacts/daisee/manifest.json "C:\cale\DAiSEE.zip" "C:\cale\face_landmarker.task" --out artifacts/daisee/features --workers 4
python -m audience_analysis.ai.feature_engagement train artifacts/daisee/features/features.csv artifacts/daisee/features/extraction.json artifacts/daisee/manifest.json --out artifacts/daisee/model --seed 42
```

Sunt necesare opționalele `[tabular,video,vision]` într-un venv. Datasetul,
rezultatele/cache-urile și ponderile rămân locale în artifacts, fără Git.
`FeatureEngagementPredictor` este distinct de P1 MobileNetV3/GRU și de Mendeley;
**UI/live rămân dezactivate**. [Experimentul și comenzile complete](docs/ml/daisee-p2-feature-experiment.md),
[contractul/adaptorul](docs/ml/engagement-predictor-integration.md).

Experimentul complet din 1 decembrie 2026: 8.571 clipuri etichetate încercate,
8.385 ferestre eligibile, 16 fit-uri reale. Selecția pe validation a ales
LogisticRegression pe eye features. Pe test: accuracy 34,49%, macro-F1 0,2165,
față de Dummy accuracy 49,83%, macro-F1 0,1663. Balanced accuracy și MAE sunt
mai slabe decât baseline-ul: **modelul nu este acceptabil pentru live/UI**.
Raportul documentează separat un membru ZIP cu CRC invalid și 31 de erori
de timestamp. Pachetul este exclusiv un rezultat de cercetare reproductibil.

## Etapele 12–14 — modele video și auditul datelor

MobileNetV3 Small ImageNet + mean pooling a fost antrenat efectiv, apoi
comparat cu Face ROI frozen (A) și Face ROI cu fine-tuning parțial (B).
Pe aceeași cohortă validation ROI, n=1392:

| Model | Accuracy | Balanced accuracy | Macro-F1 | MAE ↓ |
|---|---:|---:|---:|---:|
| Baseline majoritate / mediană ordinală | 56,97% | 25,00% | 0,181465 | 0,446121 |
| Full-frame, configurație Stage12 refit pe cohorta comună | 51,01% | 25,92% | 0,243243 | 0,535920 |
| A — Face ROI frozen | 47,20% | 26,37% | 0,243936 | 0,582615 |
| B — Face ROI fine-tuned | 52,95% | 27,89% | 0,262671 | 0,518678 |

A și B au recall zero pentru clasele 0/1, deși validation conține 22/134
exemple. Niciun model nu a trecut toate criteriile. Testul oficial fusese
consultat anterior; aceste comparații pe validation reutilizat nu sunt
confirmări independente. Pachetele ROI necesită alt format și altă
preprocesare decât RealPredictor; UI/live rămân dezactivate.

Etapa 14 a verificat etichetele și cohortele existente fără antrenare sau
inferență nouă. ROI păstrează 5080/5255 clipuri train și 1392/1402 validation,
dar acoperirea train pe participant poate coborî la 58,54%. Nu există voturi
individuale ale adnotatorilor în arhiva locală. GRU nu a fost pornit;
recomandarea este definirea unor etichete independente pentru comportamente
vizuale observabile și un protocol pe persoane/înregistrări noi.

[Stage12](docs/ml/daisee-mobilenet-trained.md) ·
[Stage13](docs/ml/daisee-stage13-finetuning.md) ·
[Auditul datelor, spliturilor și validării](docs/ml/stage14-data-quality-audit.md) ·
[Decizia de cercetare](docs/ml/stage14-research-decision.md) ·
[Fișierele propuse pentru două commituri locale](docs/ml/stage14-commit-plan.md).

Datele, imaginile, cache-urile și ponderile rămân locale și excluse din Git.
Etichetele de engagement nu sunt măsurători validate ale atenției cognitive.
