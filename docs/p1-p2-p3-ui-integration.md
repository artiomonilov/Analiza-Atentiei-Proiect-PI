# Integrare Ema P3 / Ilie P2 / Artiom P1

19 noiembrie 2026. Implementarea este în worktree-ul
`C:/Users/artio/Desktop/AnalizaAtentiei/AnalizaAtentiei-ui-integration`, branch
`integration/artiom-ilie-ema-ui`. Nu s-a făcut push sau merge în main.

## Git și conservarea lucrărilor

Referințele locale inspectate, fără fetch în această etapă:

| Sursă | SHA |
|---|---|
| Artiom / baza UI | c69808ed7fb71a9972ff1a104f1b6a250301c4cb |
| origin/ilie-p2 | 58d8a91a518c06e2585847b3cf2828fde53def5b |
| origin/ema | 3072d653f2557339d41b895a24a679554fcb8c25 |
| main, nemodificat | 4379f098fd0c5e728436dacd22fa835e22b37c0a |

Ema la `86e5a90138b311580e5df76c1f7d7c0de181fa72` este strămoș al Ilie.
Ultimul origin/ema nu este: include actualizările P3 `1141705` și `3072d65`.
Acestea schimbă MainWindow: formular, alegere media, banner și rezultate reale.
Nu se repetă merge-ul Ema vechi. Nu se suprascriu modulele P1 cu versiunile
anterioare aduse în istoricul Ema prin merge-urile sale.

La început, worktree-ul UI era curat, la c69808e. Integrarea P1–P2 precedentă
era încă necomisă în worktree-ul său, cu merge Ilie în curs. Cele 28 de fișiere
verificate au fost preluate din snapshotul existent, după verificarea SHA256
arhivă `a38bf6b185fbe94dd9787284181bddd5ff2adf9ec61b9ef4708f39e02d6fa8bb`
și a fiecărui fișier. Snapshotul și worktree-ul precedent au fost păstrate.

Actualizările Ema suplimentare sunt integrate funcțional prin adaptarea
MainWindow și păstrarea formularului, titlului, controalelor, preview-ului și
istoricului. Nu există un commit/merge Git nou în această etapă. Conținutul
integrat se află în working tree UI; origin/ema și origin/ilie-p2 nu sunt astfel
declarate strămoși ai HEAD. Înainte de main trebuie finalizat și revizuit
istoricul Git cu aprobarea necesară. Nu s-au modificat branchurile originale
sau modificarea .gitignore din copia principală.

Starea finală UI: HEAD rămâne c69808e, index fără modificări staged,
MERGE_HEAD absent și zero conflicte. Fișierele integrării sunt modificate/noi
necomise în acest worktree. Merge-ul pending din worktree-ul P1–P2 precedent
rămâne separat și nu a fost finalizat sau abandonat aici. Nu există SHA nou
de merge/integrări de raportat și nu a fost încercat un commit automat nou.

## Arhitectură

```text
python -m audience_analysis --ui
  -> desktop.launch (composition root, QApplication)
  -> MainWindow(engine injectat, mode=real)
     -> SourceConfig explicit -> EngineController -> SourceWorker
        -> un reader/captură P2 per sursă/run
        -> YuNet + tracking
        -> FacialAnalysisSession / un MediaPipe VIDEO per sursă/run
           -> head / eyes / calibrare / temporal din aceeași inferență
           -> writer CSV existent + summary + receipt
           -> AnalyzedPreview(imagine, rezultat din același cadru)
        -> separat: SequenceBuilder -> scheduler -> un worker predictor P1
     <- Qt geometry_ready / result_ready / status_changed / run_finished
     -> exporturile existente -> dashboard experimental existent
```

UI nu deschide VideoCapture, nu rulează VideoProcessor și nu face inferență.
QTimer consumă mailboxurile bounded. P1 de angajament păstrează workerul unic;
geometria are instanță MediaPipe reutilizată per sursă explicit pornită, conform
arhitecturii P2 integrate. UI limitează la patru surse și nu pornește dispozitive
la deschidere. Camerele sunt verificate numai la Start, fără probe automate.

## Fișiere ale etapei UI

| Fișier | Schimbare |
|---|---|
| src/audience_analysis/ui/main_window.py | Formular Ema corectat, REAL/DEMO, până la 4 taburi, rutare per run, export/dashboard și close cooperativ |
| src/audience_analysis/ui/source_card.py | Preview BGR, overlay, progres și câmpuri geometrice/temporale |
| src/audience_analysis/ui/history.py | Buget istoric P1; păstrează schema/exportul existent |
| src/audience_analysis/desktop.py | Creează motorul real și configurația geometrică per sursă în composition root |
| src/audience_analysis/__main__.py | --ui, --calibration-profile, --engagement-model |
| src/audience_analysis/facial_features.py | FaceOverlay și AnalyzedPreview cu validarea cadrului |
| src/audience_analysis/engine/facial.py | Overlay din landmarks deja calculate și asociate |
| src/audience_analysis/engine/workers.py | Publică perechea sincronizată după inferență |
| src/audience_analysis/engine/controller.py | Mailbox latest-only și flush înainte de EOF |
| start-desktop.ps1 | Comandă unică locală, fără instalări/descărcări |
| tests/ui/test_real_integration.py | Regresii Qt, mocks și fișier video sintetic |
| README.md, docs/contracts.md, acest raport | Pornire, contract și limitări |

Celelalte modificări față de HEAD provin din snapshotul P1–P2 și sunt descrise
în docs/artiom-ilie-integration.md. Lista exactă finală este inventariată în
snapshotul UI de conservare; fișierele video/modelele/mediile nu intră în Git.

## R01 / R02 și date afișate

R01: formularul construiește SourceConfig cu source_id/display_name/kind/location
numite. Validează ID, nume, tip file/camera, existența fișierului și indexul
camerei 0–255. Erorile sunt inline și în istoric. Erorile motorului nu sunt
tratate arbitrar drept duplicate. Modelul și profilul sunt restaurate per tab;
restartul sursei A nu folosește accidental profilul sursei B.

R02: PredictionResult real is_demo=False este acceptat în modul REAL.
SIMULARE este vizibilă în demo, iar un rezultat cu marcaj incompatibil modului
este respins. Angajamentul P1 este distinct de geometrie. Fără pachet valid,
MODEL_UNAVAILABLE / N/A apare explicit și geometria continuă.

Cardurile afișează yaw/pitch/roll în grade, EAR separat stânga/dreapta
subiectului, irisul în reperul normalizat al ochiului, clipiri pe ochi, ultima
durată în fereastra temporală pe fiecare ochi, rata dacă e calculabilă,
eșantioanele ferestrei și variația circulară a unghiurilor (adimensională).
Nu există un prag universal de clipire: fără calibrare/praguri individuale,
clipirile sunt N/A. N/A rămâne N/A inclusiv la față absentă/asociere incertă.

Calitatea include disponibilitate, asociere și track temporar, timestamp și
originea lui, profilul aplicat/invalid pentru țintă și FPS de procesare măsurat.
Progresul fișierului folosește totalul estimat din metadatele readerului P2;
EOF confirmă 100%. Live are progres nedeterminat. FPS procesare nu este FPS
nominal al camerei. Modul REAL nu implică validare științifică pe persoane.

## Preview, istoric și export

AnalyzedPreview verifică source/run/frame/epoch/timestamp. Overlay-ul provine
numai din asocierea matched: contur convex aproximativ al landmarks, punctele
ochilor și centrele valide ale irisurilor. Nu este contur semantic sau mască.
Pictarea se face pe copia QImage a aceluiași cadru, cu BGR888 și aspect ratio
păstrat. Toggle-urile nu modifică bufferul capturii. Fără față rămâne imaginea,
fără puncte fabricate. După EOF rămâne ultimul cadru; Stop șterge preview-ul,
iar măsurătorile sunt identificate drept ultimul cadru analizat.

Interfața afișează stările, erorile, geometria și P1 în istoricul recent.
Dublu clic pe o înregistrare deschide măsurătorile numerice și metadatele
acelei înregistrări; null în detaliile JSON reprezintă date indisponibile.
Bugete: 500 mesaje, 2000 măsurători compacte, 5000 rezultate P1, 100 rulări
încheiate per card, un preview sincronizat per sursă. Preview-ul/istoricul UI
pot omite actualizări intermediare; exportul workerului păstrează toate cadrele
procesate și evenimentele, independent de ritmul UI.

După închiderea workerului, Export măsurători și evenimente copiază directorul
de rezultate existent (measurements/temporal/blinks/summary/receipt), fără
recaptură, recalcul sau copie video. Destinația existentă nu este suprascrisă.
Export CSV P1 include istoricul recent cu is_demo și celule goale la eroare.
Rezultatele rulărilor anterioare rămân pe disc în output/source_id/run_id;
pot fi deschise prin Import CSV în dashboardul existent. UI nu recreează
adnotarea, graficele experimentale sau motorul de validare.

Butonul Deschide în dashboard deschide ExperimentalDashboard în același
proces cu CSV-ul ultimei rulări finalizate. Nu atașează video automat și nu
deschide o captură suplimentară. Închiderea aplicației închide dashboardurile
sale și așteaptă cooperativ workerii/exporturile, fără wait blocant în UI.

## Pornire exactă

Comanda unică pentru mediul existent de pe acest laptop:

```powershell
& "C:\Users\artio\Desktop\AnalizaAtentiei\AnalizaAtentiei-ui-integration\start-desktop.ps1"
```

Scriptul caută un venv local existent sau .venv-completion din proiectul părinte,
setează PYTHONPATH spre worktree-ul UI și folosește modelul local din worktree
sau proiectul părinte. Nu modifică mediul instalat. Se pot da -Python, -Model,
-OutputDir. Deschide modul REAL fără pornire automată a fișierului/webcamului.

Alternativ, comanda Python verificată:

```powershell
$root = "C:\Users\artio\Desktop\AnalizaAtentiei\AnalizaAtentiei-ui-integration"
$py = "C:\Users\artio\Desktop\AnalizaAtentiei\.venv-completion\Scripts\python.exe"
Set-Location $root
$env:PYTHONPATH = "$root\src"
$env:PYTHONUTF8 = "1"
Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
& $py -m audience_analysis --ui --face-landmarker-model "C:\Users\artio\Desktop\AnalizaAtentiei\models\face_landmarker.task"
```

Selectează video și eventual profilul C01 JSON, verifică ID/nume anonim, apoi
Pornește. Oprește invalidează run_id; Pornește din nou creează altul. Pentru
încă o sursă, introduce alt ID în formular și pornește-o; taburile sunt separate.
Modelul și profilul selectate se aplică numai următoarei porniri a acelei surse.
Pachetul opțional P1 poate fi dat la lansare cu --engagement-model <director>.
Demo separat: python -m audience_analysis --demo sau --ui-demo, ambele marcate
SIMULARE. În --ui nu este folosit FakePredictor implicit.

## Testare și rezultate

Testele automate folosesc Qt offscreen, mocks și video sintetic generat local.
Nu descarcă modele/date și nu antrenează modele. Comanda completă:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
New-Item -ItemType Directory -Force "$root\artifacts\test-temp" | Out-Null
$env:TEMP = "$root\artifacts\test-temp"
$env:TMP = $env:TEMP
& $py -m pytest -q -p no:cacheprovider tests -m "not training and not checkpoint_fixture" --basetemp "$root\artifacts\pytest-ui-acceptance-new"
```

Rezultate executate pe sursele finale:

| Verificare | Rezultat |
|---|---|
| Întreg directorul tests, selecția de mai sus | **334 passed, 3 deselected, 0 failed, 0 skipped; 86.54 s; exit 0** |
| Teste UI noi incluse în total | 18 cazuri, inclusiv parametrizări |
| tests/test_core.py + tests/test_runtime.py, separat | 15 passed, 7.71 s, exit 0; sunt subset, nu se adună la 334 |
| Comanda REAL fără surse, cu importuri cv2/MP/torch interzise înainte de Start | trecut; fereastra și controllerul sunt distruse înainte de finalizarea Python |
| Sintetic: UI -> P2 -> MP mock -> export -> dashboard -> restart | trecut; 6 + 6 cadre, două capturi pentru două rulări, două instanțe închise, zero capturi suplimentare în dashboard |
| Native: fereastră Windows + YuNet/MediaPipe reale | trecut; 3 cadre/3 apeluri MP până la Stop, apoi 20/20 până la EOF, zero fețe și zero erori |
| Native: export/copiere, istoric detaliat și dashboard în același proces | trecut; CSV identic după copiere, date N/A, închidere cod 0 inclusiv finalizarea Python |
| Wheel fără rețea/dependențe, import din target separat | trecut; fingerprint identic cu sursele testate și opțiunea --ui prezentă |
| Launcher PowerShell | sintaxă verificată; invocă aceeași comandă Python testată |

Log final: artifacts/ui-acceptance.log. **Acest log conține și mesajul nativ
Windows `0xc0000008` în constructorul detectorului istoric
src/audience_analysis/preprocessing.py:14, în test_core.** Procesul continuă,
pytest raportează toate cele 334 trecute și returnează 0. Mesajul a apărut în
două rulări complete, nu în alta; cele 15 teste istorice izolate trec fără el.
Nu se declară o execuție completă fără diagnostic nativ și nu se atribuie o
cauză neverificată. Mesajul rămâne de investigat pe mediul Windows înainte de
acceptarea stabilității. Nu a fost ascuns prin dezactivarea faulthandler.

Testele de antrenare/checkpoint rămân explicit excluse; nu sunt declarate
reexecutate. Primele 29 de teste UI/P2 existente au trecut înaintea extinderii.
Un test nou de subproces a avut inițial timeout deoarece testul părinte bloca
event loop-ul Qt; a fost corectat să aștepte procesul prin qtbot. Testarea Qt
și selecția programatică a fișierului nu sunt acceptare manuală pe persoane.

Scenariul nativ final este în artifacts/native-ui-final/verified.json și
native-ui-final.log, cu imaginile startup.png, processing.png, completed.png,
dashboard.png. Imaginile ferestrei Windows și dashboardului au fost inspectate:
text lizibil, sursă corectă, ultimul cadru, EOF, MODEL_UNAVAILABLE și N/A.
Mediul offscreen nu încărca fonturi de sistem, deci capturile offscreen cu
caractere pătrate nu sunt revendicate drept verificare de lizibilitate.
Verificarea vizuală finală folosește platforma Windows normală, nu offscreen.

Nu a fost folosit video personal. Clipul existent mvp_blank.avi este tehnic
fără persoane. Valorile numerice head/eye/temporal și overlay-ul cu față sunt
verificate cu landmarks sintetice în teste, nu prin evaluare umană reală.
Receiptele UI rămân data_kind=unverified; raportul de verificare declară separat
materialul tehnic sintetic, fără a fabrica statut experimental autorizat.

SHA256 surse Python finale:
`5b0334361e1c005cb799a8e90b28e812518d3988ecbddee15c06b3a525b573a7`.
HEAD c69808e este baza, nu un commit care conține deja integrarea.
Wheel: artifacts/ui-wheel/audience_analysis-0.1.0-py3-none-any.whl,
361420 bytes, SHA256
`cd396ef9cf1519907a90cc45e07fa4a02261000c150847807cd7c58a36708bec`.
Instalarea de verificare a fost numai în artifacts/ui-wheel-check, cu
--no-index --no-deps, fără modificarea mediului original. Importul din alt cwd
a confirmat că rulează acel target și are fingerprintul de mai sus.

Snapshot de conservare UI: artifacts/integration-preservation/
artiom-ilie-ema-ui-2026-11-19.zip, cu inventar SHA256 și diff față de HEAD.
Conține numai fișierele text modificate/noi, fără modele, clipuri sau medii.

## Limitări și condiții înainte de main

- Nu există ponderi P1 de angajament validate în această livrare. Backendul și
  afișarea sunt pregătite; testele numerice sunt sintetice, nu predicții umane.
- Camere fizice și fluxuri de rețea reale nu au fost validate. Formularul REAL
  expune file/camera; network rămâne disponibil prin motor/CLI, fără formular nou.
- Trackingul geometric nu identifică persoane. Ocluziile, schimbarea țintei și
  mai multe fețe pot produce N/A; calibrarea nu se transferă la alt track.
- Testele multi-sursă UI folosesc mocks; costul a patru modele MediaPipe
  simultane și memoria pe laptopul final cer verificare manuală autorizată.
- UI operează dezvoltare D01; protocolul C01/freeze/V01 și evaluarea finală
  independentă rămân în instrumentele experimentale existente. Nu se optimizează
  praguri pe V01 din UI și nu se prezintă sesiunea UI drept validare finală.
- Testarea pe video cu persoane autorizate, calibrarea individuală, iluminarea,
  Stop/Restart repetat și stabilitatea pe sesiuni lungi sunt încă necesare.
- Înainte de main: review P1/P2/P3, finalizarea istoricului Git, verificări pe
  echipamentele țintă și pilot C/D/V autorizat. Nu se introduce scor de atenție.
