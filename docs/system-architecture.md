# Arhitectura sistemului AnalizaAtentiei

Inspecție a codului local din **24 noiembrie 2026**, în worktree-ul `AnalizaAtentiei-ui-integration`, branch `integration/artiom-ilie-ema-ui`. Documentul descrie inclusiv implementările locale necomise. Existența lor aici nu înseamnă că sunt publicate pe remote. Nu s-au schimbat branch-ul sau funcționalitățile aplicației pentru această documentare.

## 1. Overview

Aplicația desktop compune un motor video P2 cu analiza facială P1 și widgeturile P3. Utilizatorul selectează explicit sursele; lansarea REAL nu deschide automat camera. P2 capturează cadrele și păstrează identificatorii de sursă, rulare, cadru, epocă de captură și track. Geometria facială, predictorul ML și estimatorul experimental de orientare vizuală sunt canale distincte.

În acest document P1/P2/P3 desemnează responsabilitățile componentelor. Aceste etichete nu sunt o atribuire individuală a fiecărui rând de cod; modulele de adaptare aparțin și etapei de integrare. Contribuțiile istorice sunt analizate separat în [auditul contribuțiilor](presentation-contributions-audit.md).

| Flux | Intrare / compoziție | Ce rulează efectiv | Stare |
|---|---|---|---|
| Desktop REAL | [`__main__.py`](../src/audience_analysis/__main__.py), [`desktop.py`](../src/audience_analysis/desktop.py) | P3 + EngineController + SourceWorker + geometrie + indice vizual; predictor P1 opțional | Implementat local; necesită model MediaPipe local pentru Start |
| CLI P2 integrat | [`engine/cli.py`](../src/audience_analysis/engine/cli.py) | Același motor fără widgeturi; QCoreApplication | Implementat; C/D/V și plan înghețat disponibile |
| Geometrie standalone | [`run_video_analysis.py`](../run_video_analysis.py), [`video_processor.py`](../src/audience_analysis/video_processor.py) | Captură proprie sincronă, MediaPipe, temporal, export facial | Implementat; alternativ motorului P2 |
| CLI expresii | [`pipeline.py`](../src/audience_analysis/pipeline.py), [`vision.py`](../src/audience_analysis/vision.py), [`model_stats.py`](../src/audience_analysis/model_stats.py) | Imagine / video eșantionat, YuNet, geometrie opțională, clasificator HF de expresii | Implementat; cache HF necesar, separat de desktop |
| Compatibilitate terminal | [`terminal.py`](../src/audience_analysis/terminal.py) | Citire, progres, statistici de expresii opționale | Implementat prin `--terminal` |
| DEMO P2 / P3 | `--demo` / `--ui-demo` | FakePredictor cu motor real pe cadre sintetice / DemoEngine cu scenariu Qt | Simulare explicită, fără fallback din REAL |
| Prototip anterior | [`app.py`](../src/audience_analysis/app.py), [`legacy_ui.py`](../src/audience_analysis/legacy_ui.py), [`runtime.py`](../src/audience_analysis/runtime.py) | UI și captură/inferență istorice | Păstrat, accesibil explicit; nu este desktopul integrat |
| Cercetare ML offline | [`experiment.py`](../src/audience_analysis/experiment.py), [`ai/`](../src/audience_analysis/ai/README.md) | Audit de date, cache, arhitecturi, antrenare/evaluare explicită, pachet P1 | Infrastructură; nu dovadă de model antrenat/evaluat disponibil |

## 2. Complete Module Inventory

Inspecția recursivă identifică **65 de fișiere Python în pachet**: 34 la rădăcina pachetului, 9 în `ai`, 7 în `engine`, 5 în `video`, 7 în `ui`, 3 în `examples`. Cele șase `__init__.py` sunt incluse în total. Separat există **7 scripturi Python la rădăcina repository-ului** și **3 launchere PowerShell**: în total **75 de fișiere inventariate**, nu 75 de subsisteme independente.

[Inventarul complet](system-module-inventory.md) precizează pentru fiecare fișier calea, rolul, intrarea, ieșirea, modul de apelare/starea, simbolurile definite, dependențele interne și consumatorii confirmați prin importuri AST, inclusiv importurile din interiorul funcțiilor. Existența unei muchii de import nu dovedește că ramura este executată în toate modurile. Testele și resursele non-Python sunt descrise mai jos.

## 3. External Dependencies

Sursele autoritative pentru această versiune sunt [`pyproject.toml`](../pyproject.toml) și importurile efective. Nu toate dependențele sunt necesare fiecărui flux. Lista de mai jos este o inspecție locală, fără instalări și fără interogarea unui registru online.

| Tehnologie | Utilizare reală | Categoria / extra | Mediu inspectat: `.venv-completion` din directorul părinte |
|---|---|---|---|
| Python | CLI, dataclasses, threading, multiprocessing legacy, CSV/JSON/hashuri | `requires-python >=3.11`; referință locală 3.13.2 | 3.13.2; alte versiuni nu sunt verificate aici |
| NumPy | Contracte, imagini, SVD, geometrie, secvențe, metrici | Dependență de bază | 2.5.4 |
| PySide6 | QObject, QThread, Signal/Slot, QTimer, widgeturi | Dependență de bază declarată; CLI-urile pure nu folosesc toate modulele Qt | 6.12.0 |
| QtCharts | QChart / QLineSeries în `ui/experimental_dashboard.py` | Modul PySide6; nu pachet separat în pyproject | Importul se verifică separat de metadatele distribuției |
| OpenCV | `VideoCapture`, `imdecode`, YuNet `FaceDetectorYN`, adnotare, navigare video | `opencv-contrib-python`, extras `video` / `terminal` | 5.0.0.93; `opencv-python` absent în acest mediu |
| MediaPipe | Tasks Face Landmarker IMAGE / VIDEO | Extra `vision`; fișier `.task` separat | 1.2.0 |
| PyTorch | Încărcare state_dict, MobileNet / GRU, inferență și antrenare offline | Extras `ml`, `ai`, `model`; nu necesar scorului geometric | 2.15.0, versiunea metadatelor |
| Torchvision | MobileNetV3 Small în `models.py`, reutilizat de `ai/models.py`; compatibilitate model HF | Extras `ml`, `ai`, `model` | 0.29.2 |
| Transformers / Hugging Face | AutoImageProcessor și AutoModelForImageClassification în `model_stats.py` | Extra `model`; canal CLI de expresii | 5.20.2 |
| Pillow | Conversie RGB în imagine PIL pentru procesorul HF | Extra `model` | 12.3.0 |
| Matplotlib | `validation.save_report(..., plots=True)` poate produce `head_mae.png` | Opțional importat la cerere; **nu este declarat ca extra în pyproject** | 3.11.2 |
| scikit-learn | Apare în extra-ul istoric `ai`; metricile curente folosesc NumPy, fără import sklearn în pachet | Dependență declarată, neutilizată direct de implementările inspectate | **Absent**; nu împiedică geometria |
| pytest / pytest-qt | Teste unitare, fixtures Qt, integrare | Extra `dev` | 9.1.1 / 4.5.0 |
| PyQt5 | Fallback doar prin `qt.py` pentru prototipul legacy | Legacy; nu este backend alternativ al noului `ui/` | **Absent**; PySide6 este disponibil |
| setuptools / wheel / pip | Build, instalare și administrarea mediului | Build / instrumente, nu algoritmi runtime | Nu sunt modele AI |

Graficul mic `ui/orientation_trend.py` folosește **QPainter**, nu QtCharts. Dashboardul experimental folosește QtCharts. Lista Python standard (`argparse`, `csv`, `json`, `hashlib`, `pathlib`, `statistics`, `threading`, `time`, `uuid`, `importlib.metadata`, `subprocess`, `shutil` etc.) nu necesită instalare separată.

Detaliile mediului și ale constrângerilor sunt în [environment.md](environment.md). `requirements-lock.txt` descrie un snapshot istoric cu PyQt5 și nu este rețeta curentă. Metadatele instalate nu substituie o probă de inferență pe materiale reale. Nu se instalează mai multe distribuții OpenCV peste același modul `cv2`.

## 4. General Architecture

Diagrama principală este inclusă direct în [README](../README.md#arhitectura-generală-a-aplicației). Sursa editabilă: [`diagrams/system-architecture.mmd`](diagrams/system-architecture.mmd). Săgețile reprezintă date/comenzi sau apeluri cu răspuns, nu exclusiv dependențe de import. Returul `ModelOutput` din predictor către InferenceWorker este un apel normal, nu doi scheduleri.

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

## 5. Detailed Video Data Flow

Sursa editabilă: [`diagrams/video-data-flow.mmd`](diagrams/video-data-flow.mmd).

```mermaid
flowchart TB
    A["UI REAL: selectare fișier autorizat + model .task"] --> B["MainWindow.start_source -> configure_source -> EngineController.start_source"]
    B --> C["run_id nou; gate / scheduler / stores active; SourceWorker QThread"]
    C --> D["FacialAnalysisSession creată în worker; MediaPipe VIDEO o dată"]
    D --> E["FileSource.read -> FrameClock; BGR + frame_id + media_time_s"]
    E --> EOF{"EOF / Stop / eroare?"}
    EOF -->|"cadru disponibil"| F["FaceDetector YuNet -> FaceTracker IoU -> FramePacket"]
    F --> FACE{"Față YuNet?"}
    FACE -->|"nu"| NF["NO_FACE; golește builders; expiră trackuri"]
    FACE -->|"da"| CROPS["cropuri analizabile; SequenceBuilder per track"]
    F --> G["FacialAnalysisSession.process: MediaPipe pe cadrul complet, o singură dată"]
    NF --> G
    G --> MATCH{"Față MediaPipe și asociere unică?"}
    MATCH -->|"da"| H["HeadPoseEstimator + EyeFeaturesEstimator -> VideoMeasurement"]
    MATCH -->|"nu / ambiguă / eroare"| NA["Valori indisponibile + association_status; nu zero inventat"]
    H --> T["TemporalAnalyzer.update; blink events cu praguri individuale"]
    NA --> T
    H --> O["VisualOrientationEstimator.update; calibrare explicită și coverage"]
    NA --> O
    T --> R["FacialFeatureResult + AnalyzedPreview cu același frame / run / track"]
    O --> R
    R --> X["FacialCSVExport + OrientationExport; toate cadrele procesate"]
    R --> UI["FeatureStore / PreviewStore -> signals Qt -> MainWindow / SourceCard"]
    CROPS --> Q{"Fereastră completă și timpi acceptați?"}
    Q -->|"nu"| WAIT["INSUFFICIENT_DATA sau așteptare; continuă citirea"]
    Q -->|"da"| S["PreparedSequence -> InferenceRequest -> LatestScheduler"]
    S --> I["InferenceWorker unic; predictor construit la pornirea workerului"]
    I --> M{"Pachet P1 încărcat?"}
    M -->|"da"| P["RealPredictor: logits -> argmax -> ModelOutput"]
    M -->|"nu"| U["MODEL_UNAVAILABLE; geometria continuă; fără Fake implicit"]
    P --> PR["PredictionResult -> scheduler.complete + ResultGate -> istoric P1 UI"]
    U --> PR
    EOF -->|"EOF"| END["finally: închide captură / model / exporturi; summary și receipt dacă eligibil"]
    END --> FINAL["END_OF_SOURCE după livrarea ultimelor rezultate P1; run_finished confirmă închiderea"]
    EOF -->|"Stop / eroare"| STOP["Stop invalidează gate / stores / pending; Event cooperativ; export parțial"]
    STOP --> CLOSE["finally + run_finished; eroarea este semnalată"]
    CLOSE --> RESTART["Restart: start_source cu run_id nou; așteaptă vechiul worker al aceleiași surse"]
    RESTART --> C
    FINAL --> DASH["UI permite exportul directorului și încărcarea CSV în dashboard"]
    CLOSE --> DASH
    X --> DASH
```

1. `MainWindow.build_source` validează fișierul sau indexul camerei; `desktop.create_real_engine.configure` validează modelul `.task` și profilul individual. Modelul de angajament se selectează la lansare, nu în formular.
2. Controllerul generează `run_id`, activează gate-ul, schedulerul și mailboxurile. Restartul aceleiași surse așteaptă terminarea capturii vechi, fără să blocheze UI.
3. `SourceWorker.run` construiește sesiunea geometrică în propriul fir, apoi readerul și detectorul YuNet. `FileSource` citește incremental; `LiveSource` are un fir intern de captură care reține doar cel mai recent cadru.
4. YuNet găsește casete/cropuri, iar `FaceTracker` le asociază prin IoU. P2 limitează la opt fețe vizibile pentru acest flux. Aceste trackuri sunt identificatori temporari, fără recunoașterea persoanelor.
5. `FramePacket` păstrează cadrul complet și casetele. `FacialAnalysisSession.process` face **o singură inferență MediaPipe pe cadrul complet**, chiar dacă YuNet nu a găsit o față. Rezultatul MediaPipe se asociază unic cu trackurile YuNet; fără această asociere măsurătorile de cap/ochi nu devin disponibile. O eroare de inițializare poate închide sursa; nu există fallback automat Fake.
6. Head pose și ochii reutilizează aceeași ieșire MediaPipe. `measurement(...)` formează `VideoMeasurement`. `TemporalAnalyzer` calculează ferestre și evenimente; estimatorul de orientare citește yaw/pitch și irisurile deja calculate. Nu sunt a doua captură sau al doilea Face Landmarker pentru scor.
7. `FacialCSVExport` scrie toate măsurătorile procesate. `AnalyzedPreview` leagă imaginea și geometria aceluiași cadru. UI primește ultimele date prin mailboxuri și notificări Qt, astfel încât poate afișa mai puține cadre decât exportul.
8. În ramura ML, fiecare crop analizabil merge în `SequenceBuilder` al trackului. Acesta eșantionează după timpul media, refuză ferestre incomplete și pregătește exact o dată tensorul RGB float32. Secvențele ajung la scheduler și la singurul InferenceWorker.
9. `RealPredictor` întoarce `ModelOutput`. Workerul îl învelește în `PredictionResult`, iar controllerul verifică finalizarea cererii și `ResultGate` înainte să emită rezultatul către UI. O fereastră ML este afișată separat de geometria cadrului curent.
10. La EOF, workerul închide resursele și exporturile. Controllerul amână `END_OF_SOURCE` până se livrează cererile P1 încă valabile. `run_finished` indică terminarea workerului; UI permite exportul/deschiderea dashboardului după confirmarea închiderii.

## 6. P1 Architecture

### Geometrie facială

- [`face_landmarker.py`](../src/audience_analysis/face_landmarker.py): wrapper Tasks API, o instanță reutilizată, maximum o față, landmarks, blendshapes și matrice 4×4. IMAGE pentru fotografii și VIDEO cu timestampuri întregi strict crescătoare. BGR este convertit în RGB contiguu pentru MediaPipe. Blendshapes sunt extrase, dar nu sunt transformate în emoții sau atenție de fluxul desktop.
- [`head_pose.py`](../src/audience_analysis/head_pose.py): SVD / factor polar pentru separarea rotației de scară; translația se ignoră. Sistem drept, +X spre dreapta imaginii, +Y sus, +Z spre observator. `R = Rz(roll) @ Ry(yaw) @ Rx(pitch)`, grade; neutru: `R_neutru.T @ R_curent`. Matricele invalide, reflexiile și singularitățile sunt tratate explicit; gimbal lock este semnalat.
- [`eye_features.py`](../src/audience_analysis/eye_features.py): left/right sunt ale subiectului. Contururile LEFT_EYE / RIGHT_EYE și inelele LEFT_IRIS `(474,475,476,477)` / RIGHT_IRIS `(469,470,471,472)` sunt declarate în cod. EAR se calculează în pixeli după denormalizarea distinctă cu lățimea/înălțimea imaginii; irisul este raportat în reperul local al ochiului. Reperele parțiale, geometria degenerată, apertura mică și ocluziile declarate produc indisponibilitate. Nu există detector universal al tuturor ocluziilor.
- [`temporal_analysis.py`](../src/audience_analysis/temporal_analysis.py): `TemporalSample` din măsurători, ferestre 5/10/30 s implicit, diferențe unghiulare circulare, statistici ale mișcării, smoothing opțional, memorie limitată și clipiri cu histerezis. Fără `left_blink` / `right_blink` individuale, detecția clipirilor nu este configurată. Datele lipsă nu sunt completate artificial.
- [`vision.py`](../src/audience_analysis/vision.py): adaptor al CLI-ului de expresii, cu `YuNetFaceDetector` pentru fața cea mai mare și `MediaPipeHeadPose`. **Nu** este adaptorul activ al motorului P2, care folosește `engine/facial.py` și `video/preprocessing.py`. Tipul istoric `AttentionEstimate` întoarce `unknown` în estimatorul curent, inclusiv când există unghiuri.
- [`geometric_api.py`](../src/audience_analysis/geometric_api.py): mesaje serializabile pentru consumatori externi; API disponibil și testat, fără apel direct din noul desktop. În desktop contractul efectiv este `FacialFeatureResult`.

### Indice experimental de orientare vizuală

[`ai/visual_orientation.py`](../src/audience_analysis/ai/visual_orientation.py) conține `VisualOrientationEstimator`, `OrientationObservation`, `OrientationReference`, `OrientationConfig`, `OrientationResult`. NumPy/torch/MediaPipe nu sunt încărcate de acest estimator pentru o nouă inferență.

Pentru abateri unghiulare circulare Δ și referință fixată:

```text
head = max(0, 1 - hypot(Δyaw / yaw_tolerance, Δpitch / pitch_tolerance))
eye_i = max(0, 1 - hypot(Δiris_x_i / iris_x_tolerance, Δiris_y_i / iris_y_tolerance))
eyes = (eye_left + eye_right) / 2
score = 100 * (0.60 * head_alignment + 0.40 * eye_alignment)
```

Componentele ferestrei sunt medii ponderate în timp ale alinierilor pe intervale între observații consecutive valide. Integrarea trapezoidală se face numai pentru gapuri de cel mult `max_gap_ms`, nu peste date lipsă. Implicit: 10 s, acoperire minimă 0.60, minimum 2 s valide și 10 eșantioane utilizate. Referința cere minimum 12 eșantioane și 2 s valide, stabilitate geometrică și verificarea acoperirii; timeout 15 s. Toleranțele implicite de 30° yaw, 20° pitch și 0.20 pentru iris sunt **ipoteze experimentale**, nu praguri validate de atenție.

În UI, utilizatorul apasă „Calibrează referința vizuală”; cererea ajunge prin controller la un `threading.Event` al SourceWorker. Acesta o aplică pe același fir al estimatorului. Datele calibrării sunt excluse din fereastra scorului. Profilul geometric persistent și această referință pentru rularea curentă sunt două mecanisme diferite; un profil încărcat nu înlocuiește calibrarea explicită a indicelui.

Contextul include sursă, run, capture_epoch, track și reper camera/neutru. Schimbarea contextului invalidează referința. Datele invalide reduc acoperirea; lipsa feței sau clipirile nu primesc scor zero automat. Dacă sunt configurate praguri individuale ale clipirilor, închiderea/redeschiderea incompletă exclude observațiile respective din scor. Fără aceste praguri rămân numai verificările geometrice disponibile. Câmpul `validated_for_attention` este întotdeauna `false`. Detalii: [visual-orientation.md](visual-orientation.md).

## 7. P2 Architecture

[`engine/controller.py`](../src/audience_analysis/engine/controller.py) este QObject în firul aplicației Qt; primește comenzile UI/CLI. Deține `LatestScheduler`, `ResultGate`, stores, statistici, lista surselor și workerii. Nu execută inferența în firul UI.

| Componentă | Fir / resurse | Responsabilitate |
|---|---|---|
| `SourceWorker` | Un QThread per sursă activă | Citește cadre, YuNet, tracking, geometrie, SequenceBuilder, exporturi |
| `FileSource` | Apelat de SourceWorker | Fișier video incremental sau imagine statică; timestampuri prin FrameClock |
| `LiveSource` | Fir Python intern, suplimentar workerului sursei | O singură captură de cameră/rețea; latest frame; eliberare de către firul proprietar |
| `FaceDetector` | Instanță per SourceWorker | YuNet ONNX local, input 320×320 cu padding, casete reproiectate, cropuri |
| `FaceTracker` | În SourceWorker | Asociere greedy IoU, expirare trackuri; fără reidentificare biometrică |
| `FacialAnalysisSession` | În același SourceWorker | Integrează P1 din FramePacket; model .task reutilizat; nu citește sursa |
| `SequenceBuilder` | Câte unul per track | Istoric limitat, selectare temporală, `prepare_bgr` comun |
| `LatestScheduler` | Partajat cu Condition | Alternare surse; înlocuire cereri; implicit un pending/sursă, 16 pending total, 16 surse; un in-flight neconfirmat |
| `InferenceWorker` | Un QThread pentru întreg motorul | Construiește predictorul o dată; serializare cereri ML; rezultate și disponibilitate |
| `PreviewStore` / `FeatureStore` | Partajate cu Lock | Ultima valoare per sursă/rulare; notificări coalescente pentru caracteristici și stări |
| `EngineStats` | Contoare protejate | Timpi, cadre, lipsă față, cereri, înlocuiri și rezultate acceptate/respinse |

„Un singur worker AI” se referă la **InferenceWorker al predictorului P1**. Nu înseamnă că MediaPipe/YuNet rulează în acel QThread sau că bibliotecile native nu folosesc propriile fire interne.

`FrameClock` preferă `POS_MSEC` valid pentru fișier, apoi FPS declarat, apoi 30 FPS estimat. Ordinea în milisecunde este forțată strict și originea este etichetată. Live utilizează timpul monotonic al capturii. Schedulerul se bazează pe timpul media pentru ferestre; timpul monotonic măsoară latența, nu înlocuiește timestampul video.

`LiveSource` acceptă index cameră și fluxuri de rețea prin adaptor/CLI, cu lease pentru evitarea deschiderii aceleiași surse de două ori. La reconectare, workerul golește builderii, expiră trackurile și crește `capture_epoch`. Capacitatea backendului de a respecta timeouturile rămâne dependentă de OpenCV/dispozitiv. UI-ul REAL expune numai fișier și index cameră, chiar dacă P2 suportă și rețea.

## 8. P3 Architecture

[`ui/main_window.py`](../src/audience_analysis/ui/main_window.py) primește motorul prin constructor și configurează surse fără a captura sau a reface analiza. Formularul REAL cere ID anonim, nume afișat, fișier/index cameră, model .task și profil opțional. Până la patru carduri/taburi sunt acceptate de UI; limita controllerului este separată.

`SourceCard` afișează preview cu raport de aspect păstrat, casete/overlay, geometrie, progres și rezultat P1. `AnalyzedPreview` asigură perechea imagine-măsurători; UI respinge un overlay din alt cadru/rulare. Eticheta indicelui este „Indice experimental de orientare vizuală”, cu componente și acoperire; `OrientationTrend` păstrează cel mult 240 puncte și întrerupe curba pentru valori `None`.

Conexiuni principale confirmate în constructor: `result_ready -> on_result`, `status_changed -> on_status`, `geometry_ready -> on_geometry`, `model_status_changed -> on_model_status`, `run_finished -> on_run_finished`, `shutdown_finished -> finish_close`. `QTimer` de 50 ms consumă preview-ul disponibil, fără scheduler AI în widgeturi.

`ResultHistory` reține maximum 5.000 rezultate P1, deduplică după sursă/run/request și exportă CSV; nu este arhiva completă a măsurătorilor geometrice. UI are și deque geometric recent de 2.000 intrări și listă vizuală de 500 mesaje. Exportul complet geometric provine din SourceWorker, nu din aceste istorice limitate. Mesajele UI nu sunt automat un event-log complet persistent.

`MainWindow.open_dashboard` deschide un `ExperimentalDashboard` separat după închiderea exportului și încarcă `measurements.csv` ca sesiune D01. Nu conectează o nouă captură la motorul activ. Dacă utilizatorul deschide ulterior video pentru adnotare în dashboard, `VideoNavigator` are propriul reader offline, explicit, pentru navigare; aceasta nu este o a doua captură a pipeline-ului de analiză. Nu presupune că deschiderea din UI a importat automat toate evenimentele și referințele manuale: acestea se încarcă prin comenzile dashboardului.

## 9. Prediction Pipeline

### Pachetul ML P1

`ai/data.py` validează manifestul datelor (clip, participant, cale, split, clase 0–3), evită participanți sau conținut comun între splituri și citește cache NPZ cu `allow_pickle=False`. Nu decodează surse în predictor. `prepare_sequence` reutilizează `video.preprocessing.prepare_bgr`; inferența pe `PreparedSequence` nu repetă normalizarea.

`ai/package.py` cere `manifest.json` cu schema, arhitectura mean/GRU, hidden_size, dimensiuni, clase, SequenceConfig, SHA256 weights, versiune și metadate declarate de antrenare/evaluare. `weights.pt` este încărcat CPU prin `torch.load(..., weights_only=True)`, hash verificat, `load_state_dict(strict=True)`, apoi eval. Aceste verificări de format și integritate **nu certifică autenticitatea sau calitatea științifică a declarațiilor din manifest**.

`ai/models.py` reutilizează `models.EngagementModel`: encoder MobileNetV3 Small înghețat, agregare mean sau GRU și head cu patru clase; pot exista headuri pentru dimensiunile declarate `engagement`, `boredom`, `confusion`, `frustration`. La încărcarea pachetului nu se descarcă ponderi torchvision (`pretrained=False`). `RealPredictor.predict` verifică forma, preprocesarea și durata, validează patru logits finiți per dimensiune și întoarce argmax 0–3 în `ModelOutput(is_demo=False)`.

Dacă pachetul lipsește sau este incompatibil, factory-ul / loaderul produce `ModelUnavailableError`, iar InferenceWorker raportează `MODEL_UNAVAILABLE` cu `levels=None`. Geometria rămâne independentă. Nu există un model real de angajament evaluat livrat în Git; checkpointurile sintetice de test nu sunt modele pentru persoane reale.

`FakePredictor` este determinist și are `is_demo=True`; este folosit numai în exemple și moduri DEMO. `DemoEngine` este altă simulare: emite un scenariu Qt și nu reprezintă motorul de captură P2.

### Clasificatorul HF de expresii, alt flux

`model_stats.py` încarcă la cerere și cache-uiește modelul `jihedjabnoun/vit-face-emotion-recognition`, revizia `ec667156e4f9a2e329911a1da5c13572ae3d75d4`. Folosește procesor HF, PIL, PyTorch și softmax pentru șapte clase. Implicit `local_files_only=True`; descărcarea cere autorizarea explicită `--allow-model-download`. Acesta este utilizat de CLI-ul `image` / `video` / `--terminal`, **nu de RealPredictor și nu de desktopul REAL integrat**. `engagement.UnavailableEngagementPredictor` este placeholderul explicit de indisponibilitate al acestui CLI, nu înlocuitorul lui RealPredictor.

`experiment.py` conține calea istorică audit/prepare/train/evaluate. Antrenarea este o acțiune explicită, nu startup-ul aplicației. Calea sa de antrenare poate cere encoder torchvision pretrained și cache/descărcare; nu a fost executată la documentare. `metrics.py` și `ai/evaluation.py` calculează comparații R0/R1/R2 pe ieșiri furnizate; existența codului nu demonstrează rezultate experimentale reale.

## 10. Calibration & Validation

Sursa editabilă: [`diagrams/experimental-validation.mmd`](diagrams/experimental-validation.mmd).

```mermaid
flowchart LR
    AUTH["Materiale autorizate, identificatori anonimi<br/>protocol și timestampuri"] --> C["C01 - Calibration<br/>fotografii neutre / EAR deschis-închis"]
    C --> CAL["CalibrationManager<br/>profil JSON + hashuri materiale / model"]
    CAL --> D["D01 - Development<br/>procesare cu profil și parametri aleși"]
    D --> DEV["CSV + receipt + DashboardSession development<br/>ajustare manuală numai pe D; repetă D dacă schimbi parametrii"]
    DEV --> FREEZE["FrozenExperiment.create<br/>verifică C / D, cod, mediu, model, parametri<br/>plan JSON cu SHA256"]
    FREEZE --> V["V01 - Independent Validation<br/>material nou, plan fix, fără recalibrare / optimizare"]
    V --> RECEIPT["Măsurători + evenimente + processing receipt<br/>check_evaluation_data / check_receipt"]
    AUTH --> MAN["Adnotări manuale independente<br/>clipiri, face_absent, condiții; referințe geometrice opționale"]
    RECEIPT --> EVAL["validation.evaluate<br/>coverage și lipsuri; blink P / R / F1 și timpi<br/>MAE / RMSE numai cu referințe independente compatibile"]
    MAN --> EVAL
    FREEZE --> EVAL
    EVAL --> REPORT["save_report: report.json + metrics.csv<br/>grafice opționale; metrici indisponibile = null / N/A"]
    EVAL -->|"rezultatul evaluării în memorie"| DASH["ExperimentalDashboard / compare_sessions<br/>QtCharts, scenarii, goluri, comparație C / D / V"]
    RECEIPT -->|"CSV și sesiuni experimentale"| DASH
```

`CalibrationManager` produce un profil JSON fără fotografii/landmarks: sesiuni C, rotație neutră, baseline EAR/iris, praguri individuale și informații de calitate; opțional hashuri ale materialelor și modelului. Calibrarea neutră verifică consistența observațiilor; o singură fotografie nu probează stabilitatea temporală. `calibrate_ear` cere eșantioane deschis/închis cu distribuții separabile și stabilește pragurile close/reopen.

`DashboardSession` asociază măsurători, rol, dată, configurație, video opțional, adnotări, referințe și proveniență. `SessionStore` salvează datele gestionate în directoare noi, fără a duplica video; căile externe sunt opt-in. Se poate șterge numai un director gestionat valid; sursele originale externe nu sunt șterse prin eliminarea sesiunii.

Pe D se ajustează manual parametrii și se repetă procesarea cu configurația aleasă. `FrozenExperiment.create` acceptă sesiuni development cu receipt verificabil, verifică profil, configurație temporală, model, cod, mediu și parametrii P2. Planul include hashuri și versiune; `validate_target` și verificarea hashurilor împiedică refolosirea declarată a materialelor C/D ca V. Hashurile nu înlocuiesc consimțământul sau registrul procedural pentru surse fără fingerprint.

V trebuie procesat cu planul fix și sursă independentă. CLI-ul P2 refuză suprascrierea profilului/configurației temporale când se folosește planul; `GeometryConfig` cere plan pentru rolul validation și interzice autocalibrarea indicelui pe V. La finalul unui V P2 întrerupt înainte de EOF nu se scrie receipt de validare completă.

**Limita actuală a indicelui vizual:** referința acestuia este asociată unui run/track și nu este transferată de `FrozenExperiment` ca referință independentă C→V. Parametrii OrientationConfig și rezultatele sunt în sidecarurile proprii, nu în parametrii geometrici înghețați ai planului. Prin urmare fluxul V protejează evaluarea geometrică, dar nu reprezintă o validare independentă finală a scorului de orientare. Nu se calibrează scorul pe V pentru a ocoli această limită.

Ground truth este separat de predicții: manual.csv cu început/sfârșit clipiri, conditions.csv cu intervale `face_absent` / `condition`, referințe geometrice opționale. `VideoNavigator` sincronizează cu timestampuri și refuză asocierea live fără mapare verificabilă. Instrucțiunile verbale „privește stânga” nu devin referințe de 30°.

`validation.evaluate` calculează acoperire/date lipsă, variație cap, stabilitate iris, metrici de clipiri și erori de timp când sunt disponibile referințe și acoperire evaluabilă. `head_metrics` produce MAE/RMSE numai când referințele sunt independente, declarate verificate și compatibile ca reper/convenție. Metricile imposibile rămân `None` / JSON `null` și UI afișează N/A. `compare_sessions` și panoul dashboard compară C/D/V, scenarii și intervale lipsă; C nu este raportat ca validare.

Protocolul complet și comenzile C/D/V existente: [real-world-evaluation.md](real-world-evaluation.md), [calibration-validation.md](calibration-validation.md), [dashboard-validation.md](dashboard-validation.md). Testele automate verifică implementarea cu fixtures; nu constituie validare pe persoane reale.

## 11. Data Contracts

| Contract și cale | Date relevante | Producător → consumator |
|---|---|---|
| `SourceConfig`, `contracts.py` | ID, nume afișat, kind demo/file/camera/network, locație | UI / CLI → controller și surse |
| `FramePacket`, `contracts.py` | BGR uint8 `[H,W,3]`, copie read-only; frame_id, timp secunde, casete, track_ids, epoch, origine timestamp | SourceWorker → stores / geometrie / builders |
| `PreparedSequence`, `contracts.py` | Float32 `[T,3,H,W]`, timpi strict crescători, preprocessing_id | SequenceBuilder / cache → predictor |
| `InferenceRequest`, `contracts.py` | source/run/request/track, fereastră media, monotonic la enqueue, secvență | SourceWorker → scheduler → InferenceWorker |
| `ModelOutput`, `contracts.py` | Dicționar niveluri 0–3, versiune, is_demo | RealPredictor / FakePredictor → InferenceWorker |
| `PredictionResult`, `contracts.py` | Status, niveluri sau None, fereastră, latență/coadă, ID-uri și demo | InferenceWorker → gate → UI / ResultHistory |
| `SourceStatusEvent`, `contracts.py` | event_id, source_id, run_id, status, mesaj | controller / SourceWorker → UI / CLI |
| `VideoMeasurement`, `video_processor.py` | Timestamp ms, frame_index, unghiuri, EAR, iris, availability, motive, FPS procesare | Geometrie → temporal / export / dashboard |
| `TemporalUpdate`, `temporal_analysis.py` | Ferestre, evenimente noi, totaluri, motive de indisponibilitate | TemporalAnalyzer → rezultat geometric / CSV |
| `FacialFeatureResult`, `facial_features.py` | Măsurare + temporal + calibrare + asociere + overlay + OrientationResult | FacialAnalysisSession → stores → UI |
| `AnalyzedPreview`, `facial_features.py` | FramePacket și rezultat din exact același context; total cadre opțional | SourceWorker → SourceCard |
| `OrientationResult`, `ai/visual_orientation.py` | Score, componente, coverage, status, referință/config, versiune, validated_for_attention=false | Estimator → UI / OrientationExport |
| `legacy_contracts.py` | PipelineConfig, SequenceBatch, generație, rezultat istoric | Numai prototip / antrenare istorică; nu interschimbabil cu contractele actuale |

[`config.py`](../src/audience_analysis/config.py) definește `SequenceConfig`, iar `preprocessing_id` este derivat din configurație. Valorile implicite mini-template sunt 4 cadre, 24×32, fereastră 0.6 s, stride 0.2 s. Un pachet P1 valid își impune propriile dimensiuni/normalizare. Nu se confundă aceste valori cu configurațiile legacy 224×224 / 16 cadre / 10 s.

Nu s-au modificat `contracts.py`, `config.py` sau [docs/contracts.md](contracts.md) pentru acest task. API-urile existente sunt documentate, nu schimbate.

## 12. Storage & Export

| Producător real | Destinație / format | Când și cum este consumat |
|---|---|---|
| `FacialAnalysisSession` + `FacialCSVExport` | Implicit desktop: `artifacts/ui-runs/<source_id>/<run_id>/measurements.csv`, `temporal.csv`, `blinks.csv` | Scriere incrementală și flush; încarcă CSV în dashboard după închidere; metadate source/run/track/epoch/association |
| `OrientationExport.write` | `visual_orientation.csv`, `visual_orientation.jsonl` în același run | Fiecare rezultat cu configurație/referință; JSONL este fluxul complet, nu numai ultimul scor |
| `OrientationExport.close` | `visual_orientation.json` | Rezumat, formulă, versiune, parametri și ultimul rezultat; nu înlocuiește întregul JSONL |
| `FacialAnalysisSession.close` | `summary.json`, condițional `measurements.csv.experiment.json` | Motiv oprire, număr apeluri MP, proveniență; verifică schimbarea codului/mediului/modelului/sursei; receipt poate lipsi la eroare, zero cadre sau V incomplet |
| `MainWindow.export_geometry_to` | Copiază directorul run în destinația aleasă | Numai după `run_finished`; exportul nu copiază înregistrarea video |
| `ResultHistory.export_csv` | CSV ales de utilizator | Istoric P1 recent, cu niveluri pe dimensiuni și marcaj REAL/DEMO; fără calea/numele afișat al sursei |
| `VideoProcessor` + `FacialCSVExport` | Căi explicite `--output-csv`, `--output-temporal-csv`, `--output-blinks-csv` | Geometrie standalone; nu produce automat OrientationExport |
| `run_video_analysis.py` | Sidecar experiment pentru procesare cu plan, sau proveniență C/D când sunt date contextuale | Reutilizat de instrumentele experimentale; vezi condițiile din script |
| `pipeline._StreamingReports` / `export_reports` | `frames.csv`, `windows.csv`, `summary.json`, `errors.log` | CLI expresii, altă schemă decât measurements.csv; agregare incrementală pentru video |
| `CalibrationManager.save` / `FrozenExperiment.save` | Profil C JSON / plan înghețat JSON | Încărcate explicit, fără ponderi sau imagini în profil |
| `SessionStore.save` | Director sesiune cu `manifest.json`, copie `measurements.csv`, eventual `automatic.csv`, `manual.csv`, `references.csv`, `calibration.json` | Manifest și date gestionate; video rămâne referință externă opt-in |
| Adnotări dashboard | CSV manual și condiții la export explicit; intervale și în manifestul sesiunii | Ground truth separat de evenimentele automate |
| `validation.save_report` | Director nou: `report.json`, `metrics.csv`, opțional `head_mae.png` | Dashboard / CLI; grafice numai dacă există metrici justificabile |
| `experimental_session compare` | JSON comparație | Numai sesiuni furnizate; metrici N/A când lipsesc referințe |
| `ai/package.export_package` | `manifest.json` + `weights.pt` | Exportă model furnizat, nu îl antrenează; nu este executat la pornire |
| `experiment.py`, `reporting.py` | Cache NPZ / bundle .pt / rapoarte ML; loguri CSV/JSON legacy | Numai fluxurile explicite offline / legacy, nu istoricul noului desktop |

Configurațiile JSON reale sunt în [`configs/`](../configs/): `demo.json` pentru SequenceConfig simulat, `temporal.example.json`, `validation.example.json`, `experiment_V01.example.json`, `visual_orientation.example.json`. `default.json` și `no_margin.json` sunt pentru `PipelineConfig` legacy; nu se trimit la `load_demo_config` sau OrientationConfig. `manifest.example.csv` este un exemplu de metadate, nu un dataset livrat.

Resurse: [`assets/face_detection_yunet_2023mar.onnx`](../src/audience_analysis/assets/face_detection_yunet_2023mar.onnx) este package-data cu licență; `models/face_landmarker.task` este local și ignorat în Git. Cache-ul HF, ponderile de antrenare și video-urile nu sunt incluse automat într-un clone. [`models/README.md`](../models/README.md) descrie modelele locale. Nu s-au descărcat ponderi/date la această documentare.

## 13. Runtime Lifecycle

| Eveniment | Comportament observat |
|---|---|
| Lansare fără mod | `__main__.main` afișează ajutor și iese, fără surse sau FakePredictor |
| REAL startup | Creează QApplication/controller și InferenceWorker, fără captură; încearcă factory-ul P1 o dată |
| Add | Înregistrează SourceConfig; nu pornește sursa |
| Start | UUID run nou, reset stores/gate/scheduler, worker nou, STARTED |
| No face / low quality | Status NO_FACE / LOW_QUALITY, lipsuri geometrice, ferestre P1 insuficiente; nici atenție zero, nici rezultat Fake |
| Track pierdut | Expiră cererile relevante și builderii; analiza temporală se separă la schimbarea țintei; profilul calibrat poate fi invalidat conservator |
| Stop | Invalidează run și pending, semnal Event; nu întrerupe forțat o inferență nativă deja pornită; export parțial |
| Restart | Run nou; rezultatele vechi sunt respinse; nu reutilizează referința vizuală; workerul aceleiași surse este lansat după închiderea celui vechi |
| Reconectare live | Închide reader vechi, backoff limitat, epoch++, trackuri și builders resetate |
| EOF | Închide exporturile în finally; livrează ultimele rezultate P1 valide înainte de END_OF_SOURCE; semnalează run_finished |
| Remove | Stop + eliminarea configurației/statisticilor sursei; nu șterge automat exporturile |
| Close UI | Dezactivează controalele, shutdown cooperativ, închide schedulerul și așteaptă shutdown_finished fără blocarea firului UI |

Pornirea fără captură nu înseamnă lipsa firelor: InferenceWorker există deja și așteaptă schedulerul. MediaPipe și YuNet se construiesc abia în workerul sursei REAL.

### Comenzi / entry points verificate din surse

Din rădăcina worktree-ului integrat, după instalarea editable a acestui checkout în propriul venv:

```powershell
# Alternativ instalării editable, selectează explicit codul worktree-ului:
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
$env:PYTHONUTF8 = '1'

# REAL desktop; launcherul detectează un venv existent și nu instalează nimic
.\start-desktop.ps1
# Echivalent Python (necesită venv cu dependențe și model local)
python -m audience_analysis --ui --face-landmarker-model models/face_landmarker.task

# Moduri explicit simulate, fără modele reale
python -m audience_analysis --demo --config configs/demo.json
python -m audience_analysis --ui-demo
python -m audience_analysis.examples.p1_predictor_demo
python -m audience_analysis.examples.p2_engine_demo

# P2 + geometrie, fără widgeturi; sursa este explicită
python -m audience_analysis.engine.cli --source "C:\date\D01.mp4" --model models/face_landmarker.task --output-dir results/p2 --session-id D01 --role development

# Geometrie standalone, alternativă motorului
python run_video_analysis.py --source "C:\date\D01.mp4" --no-display --output-csv results/D01_frames.csv
python test_face_landmarker.py --input "C:\date\neutral.png" --output results/annotated.png

# Instrumente experimentale / P1: ajutor, fără captură sau antrenare
python calibrate_session.py --help
python experimental_session.py --help
python run_validation.py --help
python run_dashboard.py --help
python -m audience_analysis.ai.cli --help
python compare_blinks.py --help

# CLI separat pentru expresii; revizie locală HF necesară, fără download implicit
python -m audience_analysis image --input "C:\date\frame.png" --output-dir results/image
python -m audience_analysis video --input "C:\date\clip.mp4" --sample-interval 1 --output-dir results/video
python -m audience_analysis --terminal "C:\date\frame.png" --no-model
```

La instalarea acestui pyproject, aliasurile sunt: `audience-analysis` → `__main__:main`, `audience-p2-video` → `engine.cli:main`, `audience-video` → `run_video_analysis:main`, `audience-calibrate`, `audience-validate`, `audience-dashboard`, `audience-session`, `audience-ai`, `audience-experiment` → scripturile/modulele omonime din inventar. `audience-video` este geometria standalone, **nu** motorul P2. `run.ps1` lansează `audience_analysis.app` legacy; `start-analysis.ps1` lansează CLI-ul de expresii. Instrucțiunile istorice rămân în README, cu domeniul lor explicit.

## 14. Error Handling

- Contractele refuză forme, timpi, ID-uri, casete, marcaje demo sau niveluri invalide. Nu există convertire automată din toate contractele legacy în cele noi.
- `RealPredictor` normalizează erorile de încărcare în `ModelUnavailableError`. InferenceWorker fără predictor produce MODEL_UNAVAILABLE; un predictor încărcat care răspunde invalid produce ERROR.
- `FaceLandmarker` refuză modelul absent, modul greșit, frame invalid și timestampuri VIDEO neordonate. HeadPose/EyeFeatures returnează rezultate cu disponibilitate și motiv pentru observații invalide.
- `FacialAnalysisSession.process` tratează erori de procesare RuntimeError/ValueError ca `processing_error`, înregistrează lipsuri și continuă; erorile de construire/export pot termina sursa cu ERROR. Nu se pretinde recuperare universală din orice eroare nativă.
- `associated_track` poate produce `no_face`, `unmatched`, `ambiguous` sau `calibration_target_lost`. O față MediaPipe detectată poate avea `face_detected=True`, dar head/eye availability false dacă asocierea nu este sigură. Detection coverage nu este același lucru cu acoperirea geometrică validă.
- UI și gate verifică run_id; scorul și preview-ul verifică și cadrul/contextul. Mesajele vechi după Stop/Restart nu devin rezultate ale noii rulări.
- Exporturile faciale/planurile/rapoartele folosesc în general fișiere/directoare noi. Exportul ales de utilizator pentru istoricul P1 are comportamentul propriu de scriere; nu presupune protecție uniformă contra suprascrierii tuturor CSV-urilor.

## 15. Module Dependencies & Verification

Muchii importante confirmate din apeluri, nu numai din numele fișierelor:

| Apelant → țintă | Dovadă în cod |
|---|---|
| `__main__.main` → `desktop.launch` | Ramura `args.ui`; ramurile demo și CLI sunt separate |
| `desktop.create_real_engine` → `EngineController`, `FacialAnalysisSession`, `RealPredictor` | Factories injectate; fără captură în composition root |
| `EngineController.start_source` → `SourceWorker` | Run nou, stores, gate, conexiuni QueuedConnection |
| `SourceWorker.run` → reader, detector, tracker, geometry, builders | Singura buclă de procesare P2 per sursă |
| `FacialAnalysisSession.process` → `FaceLandmarker.process_video` | Un apel pe cadru complet; rezultatul este reutilizat de head/eye |
| `FacialAnalysisSession.process` → `TemporalAnalyzer.update`, `VisualOrientationEstimator.update` | Ambele primesc măsurători existente; nu decodează surse |
| `InferenceWorker.run` → factory → `predict(sequence)` | Predictor creat o dată în QThread; scheduler.take controlează cererile |
| `ai.models.build_model` → `models.EngagementModel` | Reutilizare reală de cod anterior, deși UI/runtime legacy nu sunt activate |
| `MainWindow.refresh_card` → `take_latest_analysis_preview` | Pachet sincronizat cadru/geometrie; QTimer consumă ultimul disponibil |
| `MainWindow.open_dashboard` → `DashboardSession.from_csv`, `ExperimentalDashboard` | Import offline după închiderea exporturilor |
| `DashboardSession.evaluate` → `validation.evaluate`, guards experimentale | Refuz C ca validare; D exploratoriu; plan/receipt verificate pentru final |
| `FrozenExperiment.create` → verificări D/profil/model/cod/mediu | Freeze verifică faptul că parametrii au fost utilizați în D |

Unele importuri sunt intenționat leneșe: `calibration` / `experimental` / `dashboard_data` / `validation`, precum și `video_processor` / `facial_export`. Inventarul le raportează ca relații reale la nivel de module; nu trebuie interpretate ca ordine de import top-level sau ca bucle de procesare.

### Teste existente și verificarea documentației

Arborele testelor are 31 fișiere Python, dintre care 30 `test_*.py` și un `conftest.py` la data inspecției. Selecția implicită pyproject cuprinde `tests/contracts`, `tests/ai`, `tests/video`, `tests/engine`, `tests/ui`, `tests/terminal`. Cele cinci fișiere istorice `tests/test_*.py` sunt în afara selecției implicite.

Exemple de dovezi: `test_facial_integration.py` verifică o captură/un model pe cadru, export/dashboard, restart, trackuri și freeze/validation; `test_visual_orientation_integration.py` verifică calibrare, scor/export/replay, izolarea contextelor și N/A la EOF; `test_real_integration.py` verifică formularul, limitele surselor, separarea REAL/DEMO și lifecycle-ul Qt. Testele terminal verifică algoritmi și raportare cu mocks/fixtures, fără download de model sau rețea.

Pentru acest task se verifică inventarul AST, existența fișierelor/linkurilor, CLI `--help`, diferențele Git și disponibilitatea locală a bibliotecilor. Rezultatele efectiv executate, inclusiv orice selecție pytest, sunt consemnate în [raportul verificării](system-architecture-verification.md). Nu se reutilizează numărul istoric de teste ca rezultat al unei noi execuții.

Mermaid folosește `flowchart`, subgraphs și etichete citate, cu surse `.mmd` locale. Nu a fost găsit `mmdc`, `mermaid` sau `@mermaid-js/mermaid-cli` rezolvabil din worktree; nu s-au instalat pachete și nu s-au folosit servicii externe de randare. Inspecția statică a nodurilor/muchiilor nu echivalează cu randarea sau verificarea vizuală pe GitHub. Nu este livrat un SVG neverificat.

## 16. Current Limitations

1. Nu există clasificator validat al atenției cognitive. Head pose, irisurile, clipirile și indicele vizual sunt observații geometrice, nu diagnostic sau evaluare a persoanei.
2. RealPredictor este implementat pentru pachete conforme; nu există ponderi reale de angajament evaluate livrate. MODEL_UNAVAILABLE este un rezultat justificat, nu motiv pentru activarea FakePredictor în REAL.
3. MediaPipe este configurat pentru maximum o față; P2 poate detecta/urmări mai multe, dar geometria cere asociere unică și selectare conservatoare. UI nu expune selecția explicită `track_id` disponibilă în CLI.
4. Desktopul configurează geometria ca D01 / development, fără wizard complet C/D/V și fără încărcare de plan înghețat în formular. CLI/dashboard au instrumentele experimentale dedicate. Nu se prezintă orice rulare desktop ca V independent.
5. Referința indicelui vizual este specifică rulării; evaluarea sa C→V și integrarea sa completă în freeze nu sunt implementate. Dashboardul existent citește CSV geometric și compară metrici geometrice; nu are import/grafic dedicat sidecarului indicelui vizual. Curba scorului este în UI desktop.
6. Lipsa `.task`, cache-ului HF sau pachetului P1 are efecte diferite în fluxuri diferite. Bibliotecile instalate nu furnizează automat aceste artefacte.
7. Scale/ocluzii/iluminare, unghiuri extreme, gimbal lock, repere greșite și timestampuri estimate pot limita rezultatele. Head pose nu este măsurare instrumentală precisă; poziția irisului nu este punct de privire pe ecran.
8. Preview și stores sunt latest-only; exporturile reprezintă cadrele efectiv procesate, nu toate cadrele capturate de o cameră live. Ferestrele și istoricele au bugete finite.
9. Consimțământul, proveniența reală, independența sesiunilor și corectitudinea adnotărilor cer verificare manuală. Hashurile și testele sintetice nu demonstrează validitate pe persoane reale.
10. Modificările locale de integrare trebuie publicate separat pentru a apărea într-un clone remote. Acest task nu face commit, merge sau push.

## 17. Extension Points

- Furnizarea unui pachet P1 autentic și evaluat prin interfața `Predictor` / `ai.package`, cu aceeași preprocesare; fără captură, scheduler sau widgeturi noi în P1.
- Extinderea surselor prin reader_factory / `open_real_source`, păstrând un singur proprietar al capturii și identificatorii de context.
- Extinderea widgeturilor P3 prin comenzile controllerului și DTO-urile existente, fără inferență în firul UI.
- Pentru o etapă ulterioară, definirea unei referințe independente și a unui plan de validare pentru indicele vizual înainte de a-l evalua pe V; nu este implementată în acest task.
- Adăugarea unor referințe instrumentale compatibile și experimente autorizate pentru evaluarea erorilor; nu antrenare sau clasificare automată a atenției ca parte a acestei documentări.

Procesarea rămâne locală. Nu sunt introduse identificare biometrică, monitorizare ascunsă, servicii cloud sau salvare automată de video. Documentația existentă și checklisturile echipei sunt păstrate.
