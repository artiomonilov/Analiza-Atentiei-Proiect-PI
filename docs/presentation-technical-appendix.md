# Anexa tehnică a prezentării de etapă

Audit intern, 19 noiembrie 2026. Completează [auditul contribuțiilor](presentation-contributions-audit.md),
[structura celor 7 slide-uri](presentation-stage-outline.md) și [notele orale](presentation-speaker-notes.md).
În acest task nu s-au modificat funcționalități și nu s-au executat merge, commit sau push.

## 1. Versiunea exactă și mediul

Worktree: `C:/Users/artio/Desktop/AnalizaAtentiei/AnalizaAtentiei-ui-integration`.
Branch: `integration/artiom-ilie-ema-ui`. HEAD: c69808ed7fb71a9972ff1a104f1b6a250301c4cb.
HEAD este baza Git, nu include singur modificările UI necomise.
Fingerprintul Python inspectat și testat este
`5b0334361e1c005cb799a8e90b28e812518d3988ecbddee15c06b3a525b573a7`.
Snapshotul UI anterior de 34 fișiere corespunde integral surselor. Detaliile
branchurilor, ale merge-ului nou 63cbf27 și ale gitlinkului sunt în audit.

Mediu verificat prin interpreter/metadate locale: Windows, CPython 3.13.2
AMD64, NumPy 2.5.4, PySide6 6.12.0, MediaPipe 1.2.0,
opencv-contrib-python 5.0.0.93, torch 2.15.0, torchvision 0.29.2,
pytest 9.1.1 și pytest-qt 4.5.0. Aceste versiuni descriu mediul disponibil,
nu o recomandare universală sau o matrice de compatibilitate completă.
Nu s-au instalat dependențe în audit. S-a folosit `.venv-completion` existent.

## 2. Arhitectura exactă

```mermaid
flowchart TB
 subgraph GUI[Thread principal Qt]
  U[Operator]
  ROOT[desktop.launch / create_real_engine]
  W[MainWindow: formular, comenzi, istoric]
  C[EngineController: gate, scheduler, lifecycle]
  CARD[SourceCard: QImage, overlay și valori]
  DASH[ExperimentalDashboard existent]
 end
 subgraph SOURCE[SourceWorker P2, câte unul per sursă explicit pornită]
  CAP[FileSource / LiveSource]
  CLK[FrameClock: timestamp și origine]
  Y[YuNet: boxes și crops]
  TRACK[FaceTracker]
  PACKET[FramePacket: source, run, frame, epoch, media time]
  MP[FacialAnalysisSession: o instanță MediaPipe VIDEO per run]
  ASSOC[Asociere geometrică unică MP/YuNet]
  HE[HeadPoseEstimator și EyeFeaturesEstimator]
  CAL[Profil individual și validitatea țintei]
  TEMP[TemporalAnalyzer]
  DTO[FacialFeatureResult]
  PAIR[AnalyzedPreview: același cadru și rezultat]
  SEQ[prepare_bgr / SequenceBuilder per track]
  CSV[FacialCSVExport: measurements, temporal, blinks]
 end
 subgraph AI[InferenceWorker P1 unic pentru controller]
  PRED[RealPredictor opțional, load-once]
  OUT[PredictionResult: levels sau MODEL_UNAVAILABLE]
 end
 STORE[Mailboxuri latest-only și notificări Qt limitate]
 QUEUE[LatestScheduler: cereri limitate]
 DISK[CSV, summary JSON și receipt cu proveniență]
 U --> W
 ROOT --> W
 ROOT --> C
 W -->|SourceConfig, Start, Stop| C
 C -->|creează/oprește worker| CAP
 CAP --> CLK --> Y --> TRACK --> PACKET
 PACKET --> MP --> ASSOC --> HE
 CAL --> HE
 CAL --> TEMP
 HE --> TEMP --> DTO
 PACKET --> PAIR
 DTO --> PAIR --> STORE
 DTO --> CSV --> DISK
 Y -->|crops| SEQ --> QUEUE --> PRED --> OUT
 OUT -->|queued signal și confirmare| C
 STORE -->|geometry_ready / polling| C
 C -->|status, model, result, geometry, run_finished| W
 W --> CARD
 DISK -->|numai după finalizare| DASH
```

Diagrama exprimă proprietatea funcțională, nu atribuirea exclusivă pe persoane.
`desktop.py` este composition root. P3 primește motorul prin constructor.
Codul UI nu construiește VideoCapture și nu execută procesarea video/AI.
Instanțele MediaPipe sunt per sursă/run, în SourceWorker. „Un worker AI” se
referă la predictorul P1 de angajament, nu la o singură instanță MediaPipe globală.
UI limitează la patru surse; costul a patru instanțe geometrice nu a fost validat pe hardware final.

PreviewStore brut există pentru consumatorii vechi/demo. Modul REAL consumă
AnalyzedPreview după analiza geometrică. Geometria și predictorul P1 sunt
canale separate, nu două capturi ale aceluiași videoclip.

`VideoProcessor` original, `pipeline.py`/`terminal.py`, `app.py`, `runtime.py`,
`preprocessing.py`, `models.py`, `legacy_ui.py` și `legacy_contracts.py` sunt
căi păstrate din etapele precedente. `ai.models` reutilizează arhitectura din
models.py. Existența acestor fișiere nu înseamnă că toate sunt active în --ui.
CLI de expresii și cache-ul HF nu reprezintă predictorul P1 de angajament.

## 3. Contracte și asociere

| Contract | Conținut / unități | Reguli importante |
|---|---|---|
| SourceConfig, contracts.py:51 | source_id, display_name, kind, location | UI folosește parametri numiți; ID anonim; file/camera validate |
| FramePacket, contracts.py:72 | source/run/frame, media_time_s în secunde, BGR uint8 H×W×3, boxes/track_ids, timestamp_source, capture_epoch | Copie imuabilă a cadrului, identificatori independenți |
| PreparedSequence, contracts.py:112 | float32 T×3×H×W, timpi în secunde, preprocessing_id | RGB CHW deja normalizat, finit și ordonat; fără normalizare duplicată |
| InferenceRequest, contracts.py:135 | source/run/request, interval media, queued monotonic, sequence și track opțional | Intervalul și identitatea tehnică nu se confundă cu cadrul curent |
| ModelOutput / PredictionResult, contracts.py:161/174 | niveluri ordinale 0–3, versiune, is_demo, status, timp coadă/inferență în ms | Erorile au levels=None, nu zero; rezultatul trebuie să corespundă runului |
| FacialFeatureResult, facial_features.py:25 | sursă/run/frame, timestamp_ms, track, epoch, VideoMeasurement, TemporalUpdate, calibrare și asociere | Geometrie separată de ModelOutput.levels; disponibilitate explicită |
| FaceOverlay, facial_features.py:11 | contur convex aproximativ, puncte ochi și centre iris în coordonate normalizate ale imaginii | Numai matched cu track disponibil; fără identificare biometrică |
| AnalyzedPreview, facial_features.py:67 | packet + features + total_frames opțional | Verifică source/run/frame/epoch/timestamp înainte de desenare |

`track_id` este o asociere temporară IoU, nu o persoană. Pentru geometrie,
MP este configurat la o singură față. Adaptorul cere o asociere unică:
centrul bounding boxului MP în boxul YuNet și suprapunere de minimum 50% din
aria MP. Fără track cerut explicit, este necesară o singură față YuNet.
Ambiguitatea, lipsa și erorile păstrează valorile indisponibile. UI nu oferă
încă selector explicit de track; CLI are --track-id. Nu se combină fețe arbitrare.

Schimbarea trackului/epochului resetează analiza temporală. Dacă profilul era
legat de o țintă anterioară, rezultatul poate deveni calibration_target_lost
până la o nouă rulare. Alegerea profilului individual rămâne responsabilitatea
operatorului. Modelul și profilul sunt păstrate separat pentru fiecare tab.

## 4. Algoritmi și convenții

**Head pose.** Matricea 4×4 conține blocul liniar A și translația t.
SVD/polar extrage rotația R din A și elimină scalarea/stretch-ul simetric
pozitiv. Translația nu intră în Euler. Se resping matrici nefinite,
degenerate sau cu reflexie. Pentru shear arbitrar, rotația polară nu este
o măsurare garantată a mișcării fizice.

Convenția implementată este `R = Rz(roll) @ Ry(yaw) @ Rx(pitch)`, vectori
coloană, grade, reper drept al camerei: X dreapta imaginii nemirorate,
Y sus, Z spre observator. Semnele urmează regula mâinii drepte. Yaw este
în [-90°,90°], pitch/roll în [-180°,180°]. La gimbal lock reprezentarea
nu este unică, flagul este explicit. Neutrul se aplică prin rotație relativă,
nu prin scădere naivă a trei unghiuri. Detalii: docs/head-pose.md.

**EAR.** `EAR = (||p2-p6|| + ||p3-p5||) / (2*||p1-p4||)`.
Punctele normalizate devin pixeli xW/yH înaintea distanțelor, pentru imagini
nesquare. Left/right sunt ale subiectului. Indici existenți:

| Grup | Stâng | Drept |
|---|---|---|
| EAR, p1…p6 | 362, 385, 387, 263, 373, 380 | 33, 160, 158, 133, 153, 144 |
| Iris, inel | 474, 475, 476, 477 | 469, 470, 471, 472 |

Centrul irisului este media inelului. Poziția irisului este în reperul local
al ochiului, nu în coordonate de ecran. `iris_center` în imagine și
`iris_position` în ochi sunt diferite. Degenerarea, lipsa punctelor, inelul
invalid sau deschiderea insuficientă pot elimina poziția irisului și păstra
EAR dacă acesta rămâne calculabil. Geometria nu detectează toate ocluziile.

**Temporal.** Ferestrele implicite sunt 5/10/30 s. Există praguri individuale
close/reopen, limite de durată a clipirii și de gap, smoothing configurabil,
statistici unghiulare circulare și indicatori de poziție a irisului.
Fără praguri și EAR observabil, numărul/rata clipirilor sunt N/A. UI afișează
ultima durată în fereastră separat pe ochi și nu inventează un total binocular.
Rata cere suficient timp valid observat. Evenimentele automate rămân nevalidate
până la referințe manuale independente. EAR=0 valid nu este același lucru cu None.

## 5. Timp, memorie și lifecycle

- Fișiere: POS_MSEC valid, apoi FPS sursă, apoi estimare 30 FPS, cu eticheta
  originii și corecție pentru ordine strict crescătoare în milisecunde.
- Live: monotonic, origine păstrată la reconectare și capture_epoch nou.
  Nu folosim timpul de calcul drept timpul videoclipului.
- Scheduler: implicit un pending per sursă, maximum 16 pending total și
  16 surse înregistrate. UI impune limita mai mică, patru surse.
- Workerul P1 așteaptă confirmarea rezultatului înaintea următoarei livrări.
  ResultGate păstrează istoric de identificatori limitat. Trackurile reținute
  au buget 32, detecțiile vizibile au buget 8.
- Mailboxurile păstrează ultimul cadru/rezultat, cu cel mult o notificare
  geometrică/status în așteptare per sursă. Contorul elementelor nu garantează
  un număr universal de bytes sau FPS.
- UI: 500 mesaje, 2000 măsurători compacte, 5000 rezultate P1 și 100 rulări
  încheiate per card. Exportul geometric persistent păstrează toate cadrele
  procesate, chiar dacă UI omite actualizări intermediare.
- Stop invalidează runul și cere oprire cooperativă. Restartul nu deschide
  captura nouă înaintea închiderii celei vechi. EOF livrează ultimul rezultat,
  închide resursele și permite exportul. Close așteaptă asincron workerii,
  închide dashboardurile și distruge obiectele Qt înaintea QApplication.

Un apel nativ care nu revine nu poate fi terminat arbitrar în siguranță.
Timeouturile depind de backend. Acesta este un motiv pentru testarea hardware
și de durată, nu o garanție că orice cameră se închide într-un termen universal.

## 6. Export, calibrare și evaluare

Workerul P2 reutilizează FacialCSVExport pentru measurements.csv, temporal.csv
și blinks.csv. Adaugă summary.json și receipt-ul experimentului când sunt
îndeplinite condițiile. None este celulă goală CSV sau null JSON. UI copiază
exporturile după închiderea workerului și nu copiază automat videoclipul.
PredictionResult rămâne în canalul și istoricul P1 separat, cu marcaj is_demo.

Calibrarea C01 oferă referințe neutre/praguri individuale. D01 permite alegerea
parametrilor. FrozenExperiment fixează configurația, proveniența cod/model/date
și parametrii înainte de V01. Guardurile interzic folosirea V pentru calibrare
sau alegerea parametrilor și verifică datele din receipt.
Hashurile verifică integritatea/concordanța, nu consimțământul sau independența
semantică a două înregistrări. C/D/V geometric nu substituie train/validation/test
pentru modelul DAiSEE.

UI principală operează D01/development. C/freeze/V și analiza aprofundată se
fac prin instrumentele experimentale existente. Nu există buton UI care să
transforme un run D în evaluare finală validă prin simpla schimbare a numelui.

Metrici justificate: coverage/lipsuri, variație/stabilitate geometrică și,
cu adnotări independente, matching temporal și precision/recall/F1 la clipiri.
MAE/RMSE pentru orientare cer referințe unghiulare independente compatibile.
Instrucțiunea verbală „întoarce capul la stânga” nu este un unghi real măsurat.
Pe clipul tehnic fără fețe, unghiuri/iris/clipiri și erorile lor sunt N/A.

## 7. Testele acestui audit

**Rezultatul reverificat:** `334 passed, 3 deselected in 83.51s`, exit code 0,
fără failures sau skips în rularea corect configurată. Sursa importată este
worktree-ul UI prin PYTHONPATH explicit, nu editable-ul din copia principală.

```powershell
$root = "C:\Users\artio\Desktop\AnalizaAtentiei\AnalizaAtentiei-ui-integration"
$py = "C:\Users\artio\Desktop\AnalizaAtentiei\.venv-completion\Scripts\python.exe"
Set-Location $root
$env:PYTHONPATH = "$root\src"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"
$env:QT_QPA_PLATFORM = "offscreen"
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
$auditTemp = "$root\artifacts\test-temp\presentation-audit"
New-Item -ItemType Directory -Force $auditTemp | Out-Null
$env:TEMP = $auditTemp
$env:TMP = $auditTemp
# Alege un basetemp nou dacă repeți verificarea.
& $py -m pytest -q -p no:cacheprovider tests -m "not training and not checkpoint_fixture" --basetemp "$auditTemp\pytest-full" --tb=short
```

Cele 3 deselectate sunt cazurile istorice de optimizare/antrenare și checkpoint
din test_models.py / test_experiment.py. Nu s-au descărcat modele/date și nu
s-au antrenat modele. Testele istorice care intră în această selecție au fost
executate efectiv acum. Rezultatul anterior de 15 teste izolate nu se adună la 334
și nu este revendicat ca o nouă rulare izolată a acestui audit.

Prima încercare de audit a folosit TEMP-ul lung al sandboxului și a raportat
5 failed, 192 passed, 137 errors, 3 deselected în 34.21 s, exit 1. Erorile de
fixture arată imposibilitatea creării directoarelor numerotate. Nu este o
rulare comparabilă cu mediul funcțional. Schimbând numai locația temporară
în spațiul local testabil, fără editări de cod, rezultatul corect este cel de mai sus.
Fișierele de fixture sunt temporare și ignorate, nu livrabile ale prezentării.

**Diagnostic persistent:** în rularea corectă, faulthandler a afișat
`Windows fatal exception: code 0xc0000008` în `preprocessing.py:14`, la
test_core.py::test_bgr_to_rgb_and_normalization, constructorul YuNet istoric.
Procesul a continuat până la 334 passed și cod 0. Mesajul este păstrat în
raport, nu este ascuns și nu primește o cauză neverificată. Rămâne de investigat
în mediul Windows înaintea unei afirmații de stabilitate completă.

Teste relevante: TA/TG/TT/TX/TP/TI/TU/TL din audit. Cele 24 de cazuri TI și
18 TU sunt incluse în total. Testele folosesc mocks, pixeli/rotații/landmarks
sintetice și fișiere video tehnice. Demonstrează compatibilitatea software,
nu o eroare unghiulară pe oameni, acuratețe de gaze sau evaluare cognitivă.

## 8. Demonstrațiile și capturile existente

Artefactele Windows `artifacts/native-ui-final/` există, au fost reîncărcate,
hashuite și inspectate vizual în audit. Fingerprintul lor este același 5b0334…
ca sursa curentă. Sunt dovezi ale unei execuții anterioare, nu un demo manual
nou realizat în acest task. `verified.json` declară explicit
TECHNICAL_SYNTHETIC_NO_HUMAN_EVALUATION.

| Run | Material | Cadre / apeluri MP | Fețe / erori | Finalizare |
|---|---|---|---|---|
| ee4e405310af455c951fab2640ff5c3e | mvp_blank.avi tehnic | 3 / 3 | 0 / 0 | stopped |
| ae3348f6b5994d9bb70b8c5a94ea3acc | același clip, restart | 20 / 20 | 0 / 0 | end_of_file |

Sunt două capturi pentru două rulări, fără captură suplimentară la deschiderea
dashboardului. Exportul copiat a fost verificat identic în scenariul anterior.
Receiptele au data_kind=unverified, nu o certificare automată a autorizării.
MODEL_UNAVAILABLE este explicit, iar geometria lipsește justificat pe no-face.

Protocolul C/D/V tehnic existent se află în worktree-ul vecin P1–P2,
`../AnalizaAtentiei-integration/artifacts/p2-accepted-protocol/`.
Acolo D are 20 cadre și V 10, cu zero referințe reale. Cele două rapoarte
au hash identic `182bc0d88a8256df8ce1784281e69d1506ee1f5e9067d6fd02609236950856ef`.
Fingerprintul lor este **7900f3…**, diferit de UI actuală 5b0334… . Le folosim
doar ca dovadă istorică a mecanismului, fără a le declara evaluare finală a
UI curente și fără a reutiliza planul înghețat ca valid pentru surse schimbate.

## 9. Pornirea demonstrației

Comanda unică pentru laptopul existent, documentată și cu scriptul inspectat:

```powershell
& "C:\Users\artio\Desktop\AnalizaAtentiei\AnalizaAtentiei-ui-integration\start-desktop.ps1"
```

Scriptul caută un venv existent și modelul .task local, fixează PYTHONPATH la
UI și elimină QT_QPA_PLATFORM=offscreen pentru fereastra vizibilă. Nu instalează,
nu descarcă și nu pornește o sursă. Dacă modelul lipsește, îl selectezi local
în formular înainte de Start. În acest audit launcherul/codul au fost citite;
testele actuale verifică entrypointul REAL offscreen. Execuția Windows vizibilă
este cea documentată anterior și revalidată prin artefacte, nu o nouă pornire manuală.

Alternativ, după configurarea root/py/PYTHONPATH de mai sus:

```powershell
Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
& $py -m audience_analysis --ui --face-landmarker-model "C:\Users\artio\Desktop\AnalizaAtentiei\models\face_landmarker.task"
```

Modurile --demo și --ui-demo rămân explicit SIMULARE. Nu se folosesc drept
predicții reale sau drept dovadă că a fost antrenat un model de angajament.

## 10. Întrebări tehnice și răspunsuri fundamentate

| Întrebare posibilă | Răspuns verificabil / dovadă |
|---|---|
| Ce a antrenat echipa? | Materialele inspectate nu demonstrează un model de angajament antrenat. Modelele MP/YuNet/HF existente sunt reutilizate. TA verifică infrastructura. |
| De ce sunt două detectoare? | YuNet deține crop/tracking P2, MP geometria. associated_track verifică o legătură geometrică unică și refuză combinațiile ambigue. |
| Head și eyes dublează inferența? | Nu. FacialAnalysisSession.process apelează o dată process_video pentru cadrul P2 și transmite același rezultat estimatoarelor. TI verifică numărul apelurilor. |
| De ce nu scădeți direct unghiurile neutre? | Rotările se compun matricial, iar Euler depinde de ordine și are discontinuități/gimbal lock. head_pose.py aplică referința în rotație. |
| Cum diferă centru iris de poziție iris? | Centrul este în imagine, poziția este în reperul geometric al ochiului. Niciuna nu este punct exact pe ecran. eye_features.py și TG. |
| Lipsa predictorului blochează aplicația? | Nu. ModelUnavailableError și model_status sunt separate de geometrie. TU verifică funcționarea acesteia cu MODEL_UNAVAILABLE. |
| Cum evitați overlay pe alt cadru? | AnalyzedPreview validează identificatorii/timpul, SourceCard.set_preview revalidează și desenează numai perechea primită. TU include mismatch. |
| Patru surse înseamnă patru predictori? | Există un InferenceWorker P1 pe controller, dar o sesiune MP per sursă/run. UI limitează la 4. Costul fizic nu a fost măsurat final. |
| De ce nu raportați acuratețe head/gaze? | Nu există aici referințe independente pe persoane. Testele cu rotații/landmarks sintetice verifică algoritmul pe intrări cunoscute. |
| De ce C/D/V dacă avem train/validation/test? | C/D/V e protocolul geometric individual, iar train/validation/test e separarea datelor pentru modelul învățat. Sunt scopuri diferite. |
| 334 passed elimină toate erorile? | Nu. Persistă un diagnostic nativ, nu există testare fizică completă sau validare cognitivă. Numărul este rezultat software, cu selecția explicită. |
| Cui aparțin corecțiile P2 și UI nouă? | Sunt delimitate în G6/G7 ca integrare comună. Autorul Git și rolul nu dovedesc singure autorat uman exclusiv. |

## 11. Ce rămâne înainte de evaluarea finală

Date/consimțământ și referințe independente, pachet de angajament evaluat,
paritate Colab/local pe acel pachet, pilot C/D/V real și hardware țintă,
investigarea diagnosticului nativ, sesiuni lungi și consum de memorie,
confirmarea contribuțiilor și un istoric UI publicabil. Articolul/posterul și
repetiția echipei nu sunt declarate finalizate de aceste documente.

Nu se introduce clasificator de atenție, recunoaștere a persoanelor sau
monitorizare ascunsă. Procesarea locală și codurile anonime nu înlocuiesc
verificarea autorizării înregistrărilor și gestionarea responsabilă a exporturilor.
