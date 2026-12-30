# Demo readiness — aplicația integrată P1/P2/P3

Audit: **13 decembrie 2026**, Windows, branch `codex/video-engagement-ml`.
Versiunea produsului verificată: `124d906d30c714dc834bb7393ca0a033372da8ca`.
Auditul de la 13 decembrie descrie versiunea de mai sus. Verificarea tehnică a
modificărilor ulterioare este consemnată separat mai jos.

## Verdict: NOT READY pentru repetiția completă solicitată

### Actualizare după mesajul operatorului

Utilizatorul a comunicat: **„Am terminat verificarea manuală a interfeței
Windows.”** Acest mesaj confirmă finalizarea verificării, fără să precizeze
rezultatul fiecărei operații. Nu îl echivalăm cu „toate operațiile au trecut”.
Am cerut rezultatele detaliate și folderul capturilor. Până la primirea lor,
verdictul rămâne NOT READY din perspectiva acceptării documentate, fără a
declara aplicația defectă sau operațiile manuale eșuate.

| Operație manuală | Rezultat comunicat de utilizator |
|---|---|
| Alegere videoclip și Start | Necomunicat |
| Preview și caracteristici faciale | Necomunicat |
| Stop în timpul procesării | Necomunicat |
| Restart și EOF | Necomunicat |
| Export CSV | Necomunicat |
| Deschidere dashboard | Necomunicat |
| Închidere normală | Necomunicat |
| Fără față / mai multe surse | Necomunicat separat |
| Erori observate / folder capturi | Necomunicat |

„Necomunicat” nu înseamnă „netestat”. Probe native/API/offscreen existente
rămân în secțiunile de mai jos, separat de declarația operatorului. Nicio
captură istorică sau offscreen nu devine dovadă a noii verificări manuale.

Regula pentru actualizarea verdictului, fără presupuneri:

- **READY:** toate operațiile scenariului ales sunt confirmate, materialele
  și căile sunt disponibile, fără problemă de stabilitate nerezolvată.
- **READY WITH LIMITATIONS:** scenariul de bază este confirmat integral,
  iar limite precum sursele suplimentare netestate sunt delimitate explicit.
  Limitele științifice și absența engagementului validat rămân vizibile.
- **NOT READY:** o operație esențială eșuează sau acceptarea ei rămâne
  nedocumentată. Se precizează dacă motivul este un defect ori lipsa rezultatului.

Materialele pregătite pentru prezentare sunt în
[presentation-image-processing.md](presentation-image-processing.md).
Scenariul de patru minute de acolo este o propunere de operare, nu o nouă
afirmație că pașii au trecut. Commiturile existente și versiunea produsului
rămân neschimbate. Nu s-au rulat noi teste sau modele în această actualizare
de documentație.

### Verificarea tehnică pe `orientare-ui`

- Scriptul `start-desktop.ps1` cu `configs/orientation_quick.json` a afișat
  fereastra nativă Windows; închiderea normală a returnat codul `0`.
- O probă automată în interfața Windows a procesat clipul DAiSEE local existent.
  A confirmat preview, afișarea caracteristicilor P1, EOF, `measurements.csv`
  cu 300 de rânduri (287 cu head pose disponibil), exportul de orientare și
  deschiderea dashboardului. Statusul de engagement a rămas `MODEL_UNAVAILABLE`.
- Selecția Windows pentru `tests/ui`, `tests/engine`, `tests/video` și
  `tests/contracts` a trecut cu 107 teste. Testul nou pentru importul mai
  multor canale și fereastra compactă folosește un motor de test.
- Calibrarea cu o cameră reală și fluxurile de rețea simultane rămân de
  verificat pe acest branch. Rezultatele automate completează auditul tehnic.
  Acceptarea manuală depinde de rezultatele operatorului din tabelul de mai sus.

### Contextul auditului automat anterior

Fluxul de bază este demonstrat: launcher Windows → videoclip real → motor P2
→ geometrie P1 afișată în P3 → EOF și CSV. Probele native P2 pentru Stop,
Restart și două surse trec, iar dashboardul citește și randează CSV-ul real.
Totuși, nu declarăm încă acceptată demonstrația completă cu toate acțiunile
din UI: controlul automat Windows a pierdut activarea ferestrei înaintea
verificării finale Stop/export/dashboard/închidere. A apărut și un timeout de
restart într-o rulare combinată de teste, nereprodus izolat sau la repetarea
completă. Aceste limite nu sunt ascunse prin rezultatele ulterioare bune.

**NOT READY nu înseamnă că aplicația s-a blocat demonstrabil.** Înseamnă că
nu există încă toate dovezile necesare unei repetiții stabile a întregului
scenariu. Pentru o demonstrație restrânsă, funcțiile confirmate sunt enumerate
mai jos. După închiderea punctelor de acceptare rămase, verdictul poate fi
revizuit; acest document nu anticipează rezultatul unei verificări viitoare.

## Conservarea Etapei 14

Reverificarea a confirmat exact cele 17 căi A și 5 căi B aprobate, blob-urile
din index, hashurile working tree, SHA-urile patchurilor și baza Git.
`git diff --cached --check` a trecut. Au fost create exclusiv:

| Grup | Commit local | Conținut |
|---|---|---|
| A | `bd1761d28f47fb829bc73dad6c0a9a6b53a90562` | 17 fișiere implementare/configurații/teste |
| B | `124d906d30c714dc834bb7393ca0a033372da8ca` | 5 fișiere documentație/rapoarte |

Listele din fiecare commit au fost verificate din nou prin `diff-tree`.
Imediat după conservare, working tree și indexul erau curate. Nicio arhivă,
imagine, filmare, pondere sau cache nu a fost inclusă. Nu s-au executat merge,
push sau modificări pe branchurile colegilor. [Planul Stage14](ml/stage14-commit-plan.md)
rămâne snapshotul propunerii aprobate, nu o declarație că aceste commituri
ar mai aștepta aprobarea.

Raportul curent este o modificare nouă, separată de cele două commituri.
Dovezile detaliate sunt numai în `artifacts/demo-readiness-20261213/`, ignorat
de Git. Înregistrarea commiturilor este în
`artifacts/stage14/review/commits-created.json`.

## Mediul și comanda exactă

S-a executat efectiv `start-desktop.ps1`, fără `--demo` sau `--ui-demo`.
Launcherul a selectat venv-ul desktop existent din folderul părinte și modelul
MediaPipe local comun. Nu a descărcat și nu a instalat nimic.

Versiuni observate: CPython 3.13.2, PySide6 6.12.0, MediaPipe 1.2.0,
NumPy 2.5.4, opencv-contrib-python 5.0.0.93, pytest 9.1.1, pytest-qt 4.5.0.
`opencv-python` este absent în acest mediu; nu există două distribuții cv2.
Venv-ul ML `.venv-stage12` nu este mediul demonstrației.

Comandă explicită reproductibilă, din PowerShell:

```powershell
Set-Location 'C:\Users\artio\Desktop\AnalizaAtentiei'
.\start-desktop.ps1 `
  -Python 'C:\Users\artio\Desktop\AnalizaAtentiei\.venv-completion\Scripts\python.exe' `
  -Model 'C:\Users\artio\Desktop\AnalizaAtentiei\models\face_landmarker.task' `
  -OutputDir 'C:\Users\artio\Desktop\AnalizaAtentiei\artifacts\demo-presentation-NEW'
```

`-Model` în acest launcher înseamnă **Face Landmarker geometric**, nu model de
engagement. Folosiți un director nou pentru fiecare repetiție. Launcherul
setează PYTHONPATH către `src` din acest worktree, UTF-8 și platforma Qt Windows.
Nu pornește surse automat. Căile locale/modelul nu vin automat din Git.

## Materialele folosite și ce demonstrează

1. Clipul real `1100011004`, extras byte cu byte din arhiva DAiSEE locală
   deja folosită în cercetarea autorizată. 300 cadre, 30 fps, 640×480, circa
   10 secunde. SHA256:
   `eb1a8ca2d682463baa0cde96fdac8e4629c36287ef311f89ec3a5bf79754ba19`.
   Copia de lucru este `artifacts/demo-readiness-20261213/daisee-1100011004.avi`.
2. Controale tehnice fără persoane: un AVI generat de 60 s și un derivat de
   3 s/30 cadre. Sunt declarate sintetice și testează disponibilitatea,
   lifecycle-ul și concurența, fără a valida geometrie sau atenție pe oameni.

Nu s-au utilizat etichetele de engagement ca referință pentru unghiuri, ochi
sau atenție și nu s-au schimbat etichetele/spliturile DAiSEE. Clipul real
demonstrează executarea integrării, nu corectitudinea fiziologică a valorilor.
Receiptele aplicației păstrează `data_kind=unverified`, conform implementării;
proveniența materialului este documentată separat, fără falsificarea unui
statut experimental validat.

## Funcționalități și rezultate efective

| Verificare | Dovadă din această etapă | Limită |
|---|---|---|
| Lansare prin script | Fereastra REAL P1/P2/P3 observată; fără sursă pornită automat | Ieșirea normală a acestei instanțe Windows nu a fost încă observată |
| Alegere fișier | Selectorul nativ s-a deschis; calea clipului a fost apoi setată explicit în câmpul aplicației | Finalizarea alegerii prin dialog nu a fost verificată: automatizarea modalului nu a introdus textul; nu este demonstrat un defect al dialogului |
| Video real prin P2 | Două rulări Windows complete, fiecare cu 300 cadre, 300 apeluri MP, zero erori, EOF | Nu este un benchmark de performanță sau o validare a atenției |
| P1 în P3 | Preview cu contur/ochi/irisuri; yaw/pitch/roll, EAR și iris numeric observate în UI | 287/300 cadre asociate sigur; cele 13 indisponibile nu devin măsurători zero |
| Fără engagement | `P1 REAL: MODEL_UNAVAILABLE — N/A; geometria continuă`, inclusiv pe clipul cu față | Nu există predicții de engagement acceptate pentru demonstrație |
| EOF | Ultimul cadru 299 / 9967 ms, Start reactivat, Stop dezactivat, export închis | Nu se pretinde redare în timp real pe orice laptop |
| Stop / Restart nativ | Proba P2 API: controlul fără față oprit după 9 cadre; run nou distinct cu 30 cadre până la EOF; toate capturile închise | Clickul Stop în fereastra vizibilă nu a fost acceptat ca dovadă: sursa reală ajunsese deja la EOF la încercare |
| Fără față | YuNet și MP native, zero fețe pentru ambele rulări de control, `NO_FACE`, zero erori | Afișarea N/A în P3 este acoperită de testele UI sintetice, nu de o captură Windows nouă a controlului |
| CSV | Rularea reală are 300 rânduri, context source/run/track și 287 valori geometrice disponibile; fișierele copiate au hashuri identice | Copierea a verificat semantica de fișiere, nu clickul butonului de export al instanței Windows |
| Dashboard | Widgeturile Qt reale au încărcat CSV-ul real: D01/development, 300 rânduri, șase grafice, date lipsă păstrate; randare inspectată | Verificare **offscreen**, nu deschiderea manuală prin butonul din fereastra Windows |
| Închidere P2 | Proba nativă încheiată cu cod 0, `engine_shutdown=true`, zero capturi rămase | Închiderea completă a launcherului Windows rămâne de repetat |

Exemplu observat la ultimul cadru al primei rulări Windows: yaw −3,717°,
pitch −6,157°, roll 5,117°, EAR stâng 0,301/drept 0,269. Acestea sunt ieșiri
ale algoritmului, fără referință externă pentru eroare. Indicele de orientare
rămâne N/A fără calibrare explicită; nu a fost produs un procent de atenție.

### Mai multe surse: ce este nativ și ce este mock

Proba `native_engine_probe_v2.py` a folosit chiar EngineController/P2,
FileSource/OpenCV, YuNet și Face Landmarker, fără înlocuitori de detecție sau
landmarkuri. Wrapperul cititorului doar numără deschiderile/închiderile.
A existat un maximum de **două capturi native simultane** și maximum una
per sursă, inclusiv în timpul restartului. Trei deschideri pentru trei run-uri,
zero capturi rămase, zero erori; durată totală 18,34 s.

| Sursă/run | Cadre | Fețe | Asociate | Final |
|---|---:|---:|---:|---|
| R01 real | 300 | 300 | 287 | EOF |
| N01 control inițial | 9 | 0 | 0 | Stop |
| N01 control repornit | 30 | 0 | 0 | EOF |

Aceasta depășește testarea exclusiv prin mocks a motorului. **Nu** dovedește
patru fluxuri video reale simultane în P3, două camere, surse de rețea sau
mai mulți participanți analizați independent în același cadru. Cele patru
taburi și separarea source/run din P3 rămân demonstrate prin StubEngine și
date sintetice în teste. Demonstrația vizibilă nouă a folosit o singură sursă.

## Testele reexecutate și problema nativă Windows/OpenCV

S-au rulat numai teste fără antrenare. Nu s-a executat întreaga selecție AI
care include optimizări/checkpointuri sintetice. Selecția combinată a inclus
contracts, video, engine, UI, dashboard, head pose, ochi, temporal,
video_processor și, explicit pentru regresia nativă, test_core/test_runtime.
Aceste două fișiere istorice au fost reexecutate, fără modificare.

| Execuție | Rezultat | Interpretare |
|---|---|---|
| Selecție relevantă inițială | 196 passed, 83,46 s | Integrare/unități/UI offscreen, inclusiv mocks declarate |
| Testele istorice, prima încercare | 10 passed, 5 failed | PermissionError la tempfile/cleanup în TEMP-ul sandboxului; log păstrat |
| Testele istorice cu TEMP/TMP local | 15 passed, 9,51 s | Nicio schimbare de produs/test și nici instalare |
| Selecție combinată, prima rulare | 233 passed, 1 failed, 134,43 s | Timeout de 10 s la `test_restart_waits_for_old_capture_and_rejects_old_geometry` |
| Același test de restart izolat | 1 passed, 1,94 s | Nu dovedește dispariția unei probleme intermitente |
| Aceeași selecție combinată, repetată | **234 passed, 64,06 s** | Fără creșterea timeoutului sau modificarea codului |
| P2 nativ, două surse și restart | trecut, exit 0 | Date și biblioteci native; separată de testele cu mocks |
| Dashboard pe CSV real | trecut, șase grafice | Qt/QtCharts offscreen; verificare vizuală a randării |

În cazul timeoutului, exporturile arată că noul run a procesat toate cele
opt cadre și a închis exportul, nu că a rămas fără captură pornită. Finalizarea
s-a încadrat diferit în timp față de rularea izolată. Încărcarea mașinii și
costurile native/I/O sunt ipoteze, nu o cauză demonstrată. Nu am relaxat
pragul pentru a obține un rezultat verde și nu declar problema rezolvată.

Proba nativă API inițială a eșuat din cauza unui `clock_origin` transmis
greșit de wrapperul de test către FileSource; zero cadre au fost procesate.
Aceasta este o eroare a utilitarului de audit, corectată în v2, fără schimbarea
produsului. Primul script/log și toate execuțiile eșuate sunt păstrate.

Mesajul istoric **Windows `0xc0000008`** din constructorul detectorului legacy,
documentat în [integrarea UI](p1-p2-p3-ui-integration.md), **nu a fost reprodus**
în logurile actuale, inclusiv selecția combinată și constructorii legacy.
Faulthandler a rămas activ în probele de regresie; mesajul nu a fost ascuns.
Nu avem dovada cauzei vechi și nu afirmăm că problema este definitiv reparată.
OpenCV emite avertismentul despre target nesuportat de noul graph engine,
iar MediaPipe emite avertismente despre feedback tensors; rulările native
complete se încheie totuși fără erori de procesare.

Controlul Windows a raportat ulterior **`failed to activate captured window`**;
reselectarea ferestrei și recuperarea au eșuat. Instrumentul nu a mai putut
confirma acțiunile vizibile rămase. Aceasta este separată de `0xc0000008` și
nu demonstrează singură un freeze al aplicației. A fost cerută confirmarea
operatorului că fereastra este vizibilă și răspunde; la redactare este încă
neconfirmată. Nu s-au fabricat capturi sau rezultate pentru pașii neexecutați.

## Pașii demonstrației și repetiția rămasă

1. Lansați comanda de mai sus, confirmați MOD REAL și MODEL_UNAVAILABLE.
   Nicio cameră sau sursă nu trebuie să pornească automat.
2. Introduceți ID anonim S01, alegeți fișierul autorizat sau lipiți calea
   completă în câmp. Confirmați modelul MediaPipe local și lăsați profilul
   geometric gol dacă nu există o calibrare validă pentru acea persoană.
3. Porniți sursa. Arătați preview-ul, conturul, ochii și irisurile. Derulați
   pagina până la yaw/pitch/roll, EAR, track/timestamp și disponibilitate.
   Pe ecranul folosit în audit, de 1050×864, derularea este necesară.
4. Apăsați Stop **în timpul rulării**, folosind un material suficient de lung.
   Confirmați răspunsul UI, exportul parțial închis și absența valorilor noi
   pentru run-ul vechi. Așteptați finalizarea exportului înainte de copiere.
5. Reporniți aceeași sursă: run_id și director noi, contor temporal resetat,
   apoi EOF. Nu prezentați o tentativă Stop după EOF ca dovadă de oprire activă.
6. Deschideți CSV-ul geometric: verificați identitatea source/run, lipsurile,
   timpii și gradele. Folosiți „Export măsurători și evenimente” către un
   director nou și comparați fișierele copiate.
7. Apăsați „Deschide în dashboard” după închiderea exportului. Arătați
   graficele, datele lipsă și rolul development. Fără referințe manuale noi,
   nu apăsați fluxul de validare pentru a revendica precizie pe persoane.
8. Rulați separat controlul fără persoane: NO_FACE și N/A pentru caracteristici,
   nu zero sau eticheta „neatent”. Pentru multi-sursă, demonstrați separat
   două taburi active și exporturile distincte; proba API nu înlocuiește acest pas.
9. Închideți dashboardul și aplicația. Confirmați terminarea launcherului cu
   cod 0 și absența mesajului `QThread: Destroyed while thread is still running`.

## Capturile reale recomandate

- Ecranul de pornire cu MOD REAL, MODEL_UNAVAILABLE și nicio sursă automată.
- Preview și aceleași cadre cu caracteristicile numerice vizibile, plus
  source/run/time/track; păstrați asocierea și marcajul geometric.
- Stop activ cu export parțial, apoi alt run_id și EOF la restart.
- NO_FACE cu câmpuri N/A; captura trebuie etichetată „control tehnic sintetic”.
- Dashboard cu intervalul 0…9967 ms și întreruperile reale ale curbelor.
- Două surse active în P3, numai după verificarea nativă a acelui scenariu.

Captura `artifacts/demo-readiness-20261213/dashboard-real-csv-offscreen.png`
a fost generată și inspectată, cu date reale, dar trebuie etichetată
**„randare Qt offscreen pe CSV real”**, nu captură a dashboardului deschis
manual în această sesiune Windows. Nu există capturi noi arhivate pentru
toți pașii recomandați. Pentru prezentarea imaginilor cu persoane folosiți
material cu drept de afișare verificat; copia DAiSEE folosită local nu este
o autorizare automată de publicare a cadrelor în Git sau în prezentare.

## De închis înainte de prezentare

1. Confirmați că fereastra Windows răspunde și executați pașii 4–9 într-o
   repetiție vizibilă completă, inclusiv închiderea normală. Pierderea activării
   instrumentului de automatizare trebuie separată de un eventual freeze.
2. Repetați restartul în condițiile laptopului de prezentare și investigați
   un nou timeout dacă reapare. Păstrați logul complet, outcome-urile și timpii;
   rezultatul izolat sau o singură rulare verde nu elimină intermitența.
3. Pregătiți din timp clipul autorizat suficient de lung, modelul local,
   directorul nou de export și accesul la controale prin derulare. Nu depindeți
   de descărcări, camere ori rețea neprobate în fața audienței.

Nu sunt demonstrate patru surse native în P3, camere/rețea, generalizarea
geometriei, blink-uri validate fiziologic sau atenția cognitivă. Acestea
trebuie delimitate în prezentare. Predictorii DAiSEE/Mendeley respinși rămân
separați și dezactivați; nu sunt o soluție pentru lipsurile demonstrației.

## Dovezi și reproducere

Toate logurile, XML-urile pytest, materialele tehnice și rapoartele per run sunt
în `artifacts/demo-readiness-20261213/`, excluse din Git:

- `environment-and-inputs.json`, `launcher.log`, `ui-runs/`.
- `relevant-tests.log`, `native-legacy-tests.log`, `native-legacy-retry.log`.
- `combined-tests.log`, `restart-isolated.log`, `combined-repeat.log` și XML-uri.
- `native_engine_probe_v2.py`, `native-engine-v2.log`, `native-engine-v2/results.json`.
- `dashboard-and-csv.json`, `dashboard-check.log`, randarea offscreen și copia CSV.

Comanda selecției finale, fără optimizare sau checkpointuri de test:

```powershell
$env:PYTHONPATH=(Join-Path $PWD 'src')
$env:PYTHONUTF8='1'
$env:QT_QPA_PLATFORM='offscreen'
$env:TEMP=(Join-Path $PWD 'artifacts/demo-readiness-20261213/tmp')
$env:TMP=$env:TEMP
& ./.venv-completion/Scripts/python.exe -X faulthandler -m pytest -q -p no:cacheprovider `
  tests/contracts tests/video tests/engine tests/ui `
  tests/terminal/test_dashboard.py tests/terminal/test_head_pose.py `
  tests/terminal/test_eye_features.py tests/terminal/test_temporal_analysis.py `
  tests/terminal/test_video_processor.py tests/test_core.py tests/test_runtime.py `
  --basetemp=artifacts/demo-readiness-20261213/pytest-REPETITIE-NOUA
```

Launcherul elimină variabila QT_QPA_PLATFORM pentru demonstrația Windows.
Nu folosiți captura offscreen ca substitut pentru repetiția vizibilă rămasă.
