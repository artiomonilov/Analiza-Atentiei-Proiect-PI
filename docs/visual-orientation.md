# Indice experimental de orientare vizuală

Implementare în `integration/artiom-ilie-ema-ui`. Este un indicator numeric al
alinierii geometrice față de o referință aleasă explicit. Nu este probabilitate,
procent, măsurătoare sau clasificare validată de atenție cognitivă. Nu identifică
persoane. Nu s-au antrenat modele și nu se folosesc ponderi de angajament pentru indice.

## Formula și unitățile

Versiune: `visual_orientation_v1`.

```text
dyaw   = diferența unghiulară circulară(yaw, yaw_ref), în grade
dpitch = diferența unghiulară circulară(pitch, pitch_ref), în grade

head_distance  = sqrt((dyaw / yaw_tolerance_deg)^2
                    + (dpitch / pitch_tolerance_deg)^2)
head_alignment = max(0, 1 - head_distance)

pentru fiecare ochi:
  iris_distance = sqrt(((iris_x - ref_x) / iris_x_tolerance)^2
                     + ((iris_y - ref_y) / iris_y_tolerance)^2)
  eye_side_alignment = max(0, 1 - iris_distance)

eye_alignment = (left_alignment + right_alignment) / 2
score = 100 * (0.60 * head_alignment + 0.40 * eye_alignment)
```

Yaw/pitch provin din HeadPoseEstimator, în convenția Rz(roll)Ry(yaw)Rx(pitch).
Abaterea circulară este în [-180°,180°). Roll nu primește o penalizare separată.
Irisurile sunt în reperul normalizat al fiecărui ochi, nu în coordonate de ecran.
Sunt necesare head pose și **ambii** ochi pe același suport temporal valid.
O componentă lipsă nu este înlocuită cu zero și greutățile nu se renormalizează.

În ieșirea temporală, head_alignment și eye_alignment sunt mediile ponderate
în timp ale componentelor valide. Formula de mai sus se aplică acestor medii,
cu aceleași ponderi fixe. Limitarea numerică la 0–1 elimină numai erori de
rotunjire. Formula nu este ajustată pentru a produce valori mai mari.

Exemple sintetice, nu rezultate pe oameni:

| Cap | Ochi | Indice |
|---|---|---|
| 1 | 1 | 100 |
| 0 | 1 | 40 |
| 1 | 0 | 60 |
| 1 | 0.5 | 80 |
| 0.5 | 0.5 | 50 |
| 0 | 0 | 0, valoare numerică validă, distinctă de N/A |

Indice 100 înseamnă concordanță cu referința calibrată. Referința poate fi
orientată în orice direcție aleasă de operator. Valoarea nu demonstrează că
persoana privește ecranul sau înțelege conținutul.

## Ipotezele configurabile

`configs/visual_orientation.example.json` este configurația exemplu completă.
Valorile sunt ipoteze experimentale, fără validare psihometrică sau clinică.

| Parametru | Implicit | Semnificație |
|---|---|---|
| yaw_tolerance_deg | 30° | Scara abaterii yaw, nu prag de atenție |
| pitch_tolerance_deg | 20° | Scara abaterii pitch |
| iris_x_tolerance / iris_y_tolerance | 0.20 / 0.20 | Scări în reperul normalizat al ochiului |
| window_seconds | 10 s | Fereastra glisantă a indicelui |
| max_gap_ms | 500 ms | Distanță maximă între două observații pentru integrare |
| min_valid_seconds | 2 s | Durată minimă validă integrată |
| min_coverage | 0.60 | Proporție minimă validă din întreaga fereastră de 10 s |
| min_samples | 10 | Număr minim de timestampuri care contribuie la intervale valide |
| max_samples | 4096 | Bugetul istoricului scorului |
| calibration_seconds | 2 s | Durată validă minimă pentru referință |
| calibration_min_samples | 12 | Număr minim de eșantioane valide de referință |
| calibration_timeout_seconds | 15 s | Limită temporală a unei cereri interactive |
| calibration_head_spread_deg | 5° | Abatere maximă pe yaw/pitch față de mediana neutră |
| calibration_iris_spread | 0.04 | Abatere maximă pe fiecare coordonată a irisului |

La setările implicite, acoperirea cere cel puțin 6 s valide în fereastra de
10 s, chiar dacă min_valid_seconds este 2 s. La început nu se micșorează
denominatorul pentru a obține artificial acoperire mare. Calibrarea folosește
separat maximum 512 observații și nu selectează ulterior doar pozițiile care
ar produce scor mare. Dacă bugetele nu ajung, rezultatul este N/A.

Acest timp se adaugă calibrării. Un clip foarte scurt poate ajunge la EOF
înaintea unui scor disponibil, chiar dacă referința a fost obținută.

Parametrii se fixează la construirea sesiunii și sunt salvați în exporturi.
Pentru a modifica ipotezele în UI, repornește aplicația cu alt fișier de
configurație. Nu există slider care să modifice în tăcere toleranțele unui run.

## Referința și calibrarea

Butonul UI trimite o cerere explicită către SourceWorker. Calibrarea primește
numai valorile existente ale yaw/pitch și irisurilor, cu timestamp/context.
Nu cheamă Face Landmarker și nu deschide camera.

Sunt necesare suficiente observații valide, timp valid, acoperire și stabilitate.
Referința folosește mediane, cu tratarea circulară a unghiurilor, și păstrează
numărul eșantioanelor, începutul, sfârșitul și durata validă a calibrării.
Întreruperile scurte pot prelungi colectarea. Instabilitatea, insuficiența,
timeoutul sau depășirea bugetului sunt raportate explicit, fără un scor numeric.

După READY, istoricul se golește. Cadrele folosite pentru calibrare nu sunt
reutilizate pentru a afișa imediat 100. Se colectează o fereastră nouă.
Recalibrarea explicită începe o generație nouă și șterge referința/istoricul
vechi. UI nu lasă un rezultat vechi încă în tranzit să restaureze scorul după click.

Referința este legată de source_id, run_id, capture_epoch, track_id și reperul
head pose (camera sau neutral). Stop/Restart creează o sesiune nouă, fără
transfer automat. Schimbarea trackului, sursei, reperului ori reconectarea
invalidează referința. Trackul nu garantează identitatea unei persoane.
La o pierdere de detecție, P2 poate atribui un track nou la revenire; atunci
este necesară recalibrarea, nu atribuirea vechii referințe unei ținte nesigure.

Profilul geometric C01 existent continuă să calibreze head/eyes când este
încărcat. Referința acestui indice este o calibrare suplimentară explicită a
măsurătorilor deja rezultate, pentru runul curent. Un profil geometric parțial
nu este considerat automat referință suficientă pentru indice.

Într-o sesiune V de validare, comenzile de calibrare a indicelui sunt refuzate.
Această versiune nu transferă automat o referință C într-un run V și nu oferă
o evaluare finală a indicelui pe C/D/V. Metricile și planurile geometrice existente
rămân separate. Sunt necesare ulterior un protocol și o referință fixată
independent pentru evaluarea între sesiuni, fără optimizare pe V.

## Fereastra temporală și datele lipsă

Pentru fereastra [t-W,t], componentele se integrează trapezoidal numai între
două observații consecutive valide, din același context, cu gap cel mult
max_gap_ms. La marginea ferestrei se decupează segmentul prin interpolare
liniară. Un punct invalid întrerupe segmentul. Nu se interpolează peste el
sau peste un gap prea mare.

```text
coverage = durata intervalelor valide / (window_seconds * 1000)
H = integrala head_alignment / durata validă
E = integrala eye_alignment / durata validă
indice = 100 * (0.60 * H + 0.40 * E)
```

Această medie evită dominarea scorului de porțiunile cu FPS mai mare. Nu
reprezintă media simplă pe cadre. Timestampurile provin din ceasul P2; fallbackul
estimativ al timpului media rămâne vizibil în CSV-ul geometric și limitează
interpretarea exactității temporale.

O clipire sau o față absentă nu introduce un termen de penalizare și nu
devine scor zero. Când există praguri EAR individuale în profilul temporal,
irisurile cu EAR sub/până la pragul de redeschidere sunt excluse. Fără aceste
praguri se folosesc flagurile geometrice de disponibilitate; acestea nu
detectează toate clipirile/ocluziile sau estimările eronate ale modelului.

În lipsa momentană a feței poate rămâne un indice PARTIAL al intervalelor
anterioare valide, cu acoperirea redusă și timestampul ferestrei. Nu pretinde
o măsurătoare instantanee a persoanei absente. La acoperire insuficientă
apare N/A. Mișcările naturale nu au penalizare suplimentară, dar abaterile
geometrice observabile modifică alinierea prin formula declarată.

## Structura rezultatului și integrarea

`ai/visual_orientation.py` este modul P1 pur, fără captură, UI, model sau scheduler.
Primește OrientationObservation și oferă calibrate, request_calibration și update.
FacialAnalysisSession P2 creează o instanță per source/run și o alimentează din
VideoMeasurement, după inferența unică MP/head/eyes deja existentă.

`FacialFeatureResult.visual_orientation` păstrează identificatorii și este
verificat față de cadrul geometric. Nu conține ModelOutput.levels și nu schimbă
RealPredictor. Workerul P1 de angajament poate rămâne MODEL_UNAVAILABLE.

Comanda de calibrare folosește un Event thread-safe, cu maximum o cerere
pending per worker, fără un scheduler nou. UI nu accesează obiectul estimatorului
din alt thread. Controllerul respinge runurile vechi, iar widgeturile verifică
source/run/frame ca înainte.

Rezultatul conține indice/componente sau None, fereastră, coverage, valid_seconds,
valid_samples, calibration_status, status/reason, parameters și reference.
`validated_for_attention` este fix false, iar algorithm_version este versionat.
Stări principale: CALIBRATION_REQUIRED, CALIBRATING, CALIBRATION_REJECTED,
CONTEXT_CHANGED, INSUFFICIENT_DATA, INVALID_TIMESTAMP, CAPACITY_LIMIT, PARTIAL, OK.
Timestampul/cadrul neordonat nu modifică istoricul; intrarea este ignorată cu N/A.

## UI și pornire

```powershell
Set-Location 'C:\Users\artio\Desktop\AnalizaAtentiei'
.\start-desktop.ps1 -OrientationConfig .\configs\orientation_quick.json
```

1. Introdu un ID anonim, alege **Cameră — index explicit** și introdu indexul,
   de exemplu `0`. Verifică modelul MediaPipe local și apasă **Pornește**.
2. Cu **Calibrare la pornire** activată, privește centrul ecranului. Prima
   poziție stabilă devine reper. Pentru fișiere și fluxuri de rețea, apasă
   **Calibrează** când ajungi la poziția aleasă. Activează calibrarea automată
   pentru aceste surse numai dacă începutul este un reper cunoscut.
3. Profilul rapid caută un reper timp de cel mult 15 s. Reperul cere 1,25 s
   valide și 12 observații. Prima estimare cere 3 s valide din fereastra de 5 s
   și minimum 10 observații. Pornirea fără configurarea rapidă folosește praguri
   de 2 s pentru reper și 6 s valide din fereastra de 10 s pentru estimare.
4. Cardul afișează **Orientare vizuală** pe scara 0–100 față de reper. Datele
   absente apar cu `—`. Pentru EAR, head pose și celelalte măsurători, bifează
   **Detalii tehnice și predicții**. Graficul întrerupe curba la date absente sau
   la un reper nou.
5. **Listă la minimizare** păstrează vizibile ID-urile și orientarea surselor.
   Ascunde lista înainte de a partaja ecranul. Folosește **Revino la sesiune**
   pentru a redeschide fereastra principală.
6. După **Oprește** sau finalul fișierului, așteaptă închiderea rulării, apoi
   folosește **Exportă istoricul CSV** sau **Deschide raportul**. Recalibrează
   când schimbi participantul ori poziția de referință.

**Importă lista JSON** citește până la patru surse în total, inclusiv cele
existente. Pornește de la `configs/surse.exemplu.json`, păstrează sursele
autorizate și verifică lista afișată înainte de confirmare. Căile relative sunt
raportate la directorul fișierului JSON. Sunt acceptate `file`, `camera` și
URL-uri video directe RTSP(S) sau HTTP(S), fără credențiale, query sau fragment.
Fiecare canal are propriul reper. Importul folosește modelul din formular, fără
profil geometric individual comun.

Cu parametri expliciți:

```powershell
.\start-desktop.ps1 -OrientationConfig .\configs\visual_orientation.example.json
```

Alternativ, cu venv/PYTHONPATH configurate către acest worktree:

```powershell
python -m audience_analysis --ui --face-landmarker-model "C:\cale\face_landmarker.task" --orientation-config configs/visual_orientation.example.json
python -m audience_analysis.engine.cli --source "C:\Date\clip-autorizat.mp4" --model "C:\cale\face_landmarker.task" --output-dir artifacts/orientation-run --orientation-config configs/visual_orientation.example.json --calibrate-orientation
```

CLI-ul calibrează explicit pe primele cadre stabile numai dacă este dat
--calibrate-orientation. Acest flag este refuzat pe V. DemoEngine/FakePredictor
nu produc automat un indice prezentat drept real.

## Export și reproducibilitate

În fiecare director output/source_id/run_id se păstrează exporturile geometrice
existente, plus:

- visual_orientation.csv: un rând per cadru, cu score/componente, availability
  prin status, coverage, metadate, parameters_json/reference_json și flagul false.
- visual_orientation.jsonl: fiecare rezultat complet, inclusiv referința,
  parametrii și generația/momentul calibrării executate.
- visual_orientation.json: versiune, formulă, parametri, număr cadre și ultimul
  rezultat, cu trimitere la receipt-ul geometric.

None rămâne celulă goală CSV/null JSON. Algoritmul nu folosește timpul de
procesare, FPS-ul calculatorului sau ieșiri ale predictorului P1.
Replay-ul aceluiași stream de măsurători, cu aceiași parametri, context și
momente de calibrare, produce aceleași rezultate. Referința, generația și
timestampurile sunt salvate pentru reconstruirea acestor intrări.
CSV-ul geometric păstrează observațiile folosite la calibrare, inclusiv lipsurile.

Importă **measurements.csv** în dashboardul experimental existent. Schema sa
nu s-a schimbat. Sidecarul indicelui nu este un CSV geometric de importat direct
în locul lui. Dashboardul continuă să afișeze geometria/adnotările; evoluția
indicelui este în UI principală. Această livrare nu adaugă metrici de validare
a atenției sau o nouă pagină de dashboard. Exportul UI copiază și sidecarurile.

## Fișiere ale livrării

Noi: ai/visual_orientation.py, orientation_export.py, ui/orientation_trend.py,
configs/visual_orientation.example.json, tests/ai/test_visual_orientation.py,
tests/engine/test_visual_orientation_integration.py și acest document.

Actualizate: engine/facial.py, engine/workers.py, engine/controller.py,
engine/cli.py, facial_features.py, desktop.py, __main__.py, ui/main_window.py,
ui/source_card.py, start-desktop.ps1, README.md și docs/contracts.md.
Testul UI istoric de închidere verifică acum atât dashboard ascuns, cât și
obiect deja distrus de Qt, fără a dereferenția un wrapper C++ eliminat.

## Verificări și limitări

Testele noi verifică formula fixă, ambele componente, zero valid vs N/A,
calibrare/stabilitate, gapuri și timestampuri neregulate, medie temporală,
date nefinite/lipsă, față absentă/ochi închiși, limite de memorie, schimbarea
source/run/track/epoch/reper, replay și separarea de atenție.
Integrarea folosește un fișier video sintetic prin captura P2 reală și landmarks
mock declarate, o singură instanță MP mock per run, calibrare din UI, scor 80,
export/import dashboard, două surse și Stop/Restart fără transferul referinței.

Rezultatul final al suitei și verificarea nativă sunt consemnate după execuție
în secțiunea de acceptare de mai jos. Testele de training/checkpoint rămân
excluse conform cerinței de a nu antrena modele. Nu sunt revendicate rezultate
pe persoane reale în lipsa materialului autorizat și referințelor independente.

Limite: toleranțe arbitrate experimental, sensibilitate la perspectivă și
oglindire, erori MediaPipe, ocluzii, ochelari, unghiuri Euler, calibrare aleasă
necorespunzător și date temporale estimate de backend. Un scor mic poate
descrie o mișcare normală în afara referinței. Un scor mare nu dovedește
atenție, înțelegere, angajament sau prezența privirii pe ecran.
Validarea umană autorizată și analiza erorilor sunt necesare înainte de
orice utilizare evaluativă. Nu se atribuie automat etichete persoanelor.

## Acceptare executată

Pe versiunea Python finală cu fingerprint
`3b432e98d4c6fcb6a584354d3a37dd88283f7c31f4e6c76eb77ed1d0be7281a4`:

| Verificare | Rezultat real |
|---|---|
| Suita completă, fără training/checkpoint | **366 passed, 3 deselected**, 96.29 s, exit 0 |
| Teste noi incluse în total | 27 cazuri unitare P1 și 5 cazuri de integrare/Qt |
| Replay al întregului stream sintetic exportat | Aceleași rezultate JSON după recitirea CSV-ului, inclusiv referința și generația calibrării |
| UI/P2 cu detecție și landmarks sintetice declarate | 40 cadre, o instanță mock și 40 apeluri, scor final 80, cap 1 și ochi 0.5, coverage 1, P1 MODEL_UNAVAILABLE |
| UI Windows și MediaPipe/YuNet reale, clip tehnic fără persoane | 3 cadre până la Stop și 20 după restart, 23 apeluri MP, două capturi pentru două runuri, zero fețe/erori și toate scorurile N/A |
| UI EOF fără referință | N/A, componente N/A, acoperire 0% și mesaj de rulare încheiată; fără prompt activ de calibrare |
| Dashboard existent | Importul measurements.csv și copierea exporturilor cu sidecaruri trec, fără captură video suplimentară |

Comanda suitei, cu PYTHONPATH către src al acestui worktree și TEMP/TMP locale:

```powershell
python -m pytest -q -p no:cacheprovider tests -m "not training and not checkpoint_fixture" --basetemp artifacts/pytest-orientation-release --tb=short
```

Logul final este `artifacts/orientation-release.log`. Cele trei teste excluse
sunt păstrate și nu sunt declarate executate. Un test UI istoric a eșuat
intermediar deoarece încerca isVisible() pe un obiect C++ deja distrus prin
WA_DeleteOnClose; aserțiunea verifică acum corect „distrus sau ascuns”. Nu s-a
dezactivat testul și nu se acceptă o fereastră încă vizibilă.

În ultima rulare completă nu apare diagnosticul nativ Windows/OpenCV
0xc0000008 observat în rulări anterioare. Acest task nu îi stabilește cauza
și nu îl declară remediat. Rulările intermediare sunt păstrate în artifacts.

Dovezi finale:

- `artifacts/native-orientation-release/verified.json`, summary-urile, CSV/JSONL
  și `completed.png`: MediaPipe real, fără fețe, N/A verificat.
- `artifacts/orientation-synthetic-release/verified.json` și `score-80.png`:
  fereastră Windows reală cu landmarks/detecție sintetice, banner explicit,
  scor 80. Aceasta nu este analiză pe o persoană și nu este captură generată AI.
- Ambele scenarii au exit 0, au același fingerprint ca sursele finale și au
  fost inspectate vizual pentru etichetă, componente, acoperire și explicație.

Nu s-a validat acuratețea pe un participant real autorizat. Testarea unei
calibrări reale și repetate, ocluziilor, iluminării și stabilității pe hardware
țintă rămâne necesară. Compatibilitatea statistică între persoane și sesiuni
nu este demonstrată de testele sintetice sau de aceste capturi.

Stare Git: implementarea rămâne necomisă pe integration/artiom-ilie-ema-ui.
Nu s-au făcut merge în main, commit/push automat sau modificări ale branchurilor
originale. Pentru conservare există snapshotul text local
`artifacts/integration-preservation/visual-orientation-2026-11-19.zip`, cu
inventar SHA256. Modelele, cache-urile și videoclipurile nu intră în snapshot/Git.
