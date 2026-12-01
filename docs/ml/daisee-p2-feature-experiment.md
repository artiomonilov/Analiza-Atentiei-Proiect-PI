# DAiSEE → caracteristici P2 → engagement ML

Experiment finalizat la 1 decembrie 2026, pe ramura locală
`codex/video-engagement-ml`: extracție completă a clipurilor etichetate,
antrenare reală și evaluare pe spliturile oficiale. **Modelul ales nu este
acceptabil pentru activare live/UI**, conform rezultatelor de mai jos.

## Conservarea stării anterioare

Modificările necomise și fișierele sursă/documentație neînregistrate au fost
salvate local în `artifacts/pre-daisee-worktree-backup.zip`, împreună cu statusul
Git și patchurile. Nu s-a făcut stash/reset/clean și nu s-a comis munca altora.
Ramura dedicată pornește din baza integrării, cu modificările locale păstrate.
Nu există push sau merge. Videoclipurile, caracteristicile extrase și pachetele
ML rămân în `artifacts/`, ignorat de Git.

Pachetul Mendeley `artifacts/tabular-v3-1.0.0` a trecut verificarea manifestului
și a tuturor hashurilor. Rămâne LogisticRegression cu 37 features, 6.241 rânduri
curate, split exploratoriu 3.744/1.248/1.249, accuracy 0,920737, macro-F1
0,920655 și ROC-AUC 0,925804. Semnificația 0/1 și limitările sale nu se schimbă.
Nici `TabularPredictor`, nici `RealPredictor` MobileNetV3/GRU nu sunt înlocuite.

## Sursa locală și condițiile

Utilizatorul a furnizat `C:\Users\artio\Downloads\DAiSEE.zip`,
15.325.839.041 octeți. Arhiva se citește fără executarea scripturilor incluse.
Se extrage temporar câte un videoclip per proces; nu este copiat întregul
dataset pe disc și nu se descarcă nimic.

[Pagina oficială DAiSEE](https://people.iith.ac.in/vineethnb/resources/daisee/index.html)
solicită formular și acceptarea condițiilor: cercetare, citarea autorilor,
fără transmiterea imaginilor către terți și condiții suplimentare pentru
publicarea imaginilor. Folosim materialul furnizat numai în experimentul local
de cercetare cerut. Nu redistribuim videoclipuri sau cadre în pachetul modelului.
CLI cere `--research-authorized` ca declarație explicită a operatorului.

## Audit efectiv al arhivei

| Element | Rezultat |
|---|---:|
| Videoclipuri | 9.068 |
| AVI / MP4 | 8.232 / 836 |
| Train / validation / test, videoclipuri | 5.482 / 1.720 / 1.866 |
| Train / validation / test, etichete oficiale de split | 5.358 / 1.429 / 1.784 |
| Clipuri folosite pentru extracție | 8.571 |
| Fără etichetă în CSV-ul splitului | 497; excluse, fără completare automată |
| AllLabels.csv | 8.925 etichete |
| Etichete oficiale de split absente din AllLabels | 61 |
| Conflicte de valori între etichetele comune | 0 |
| Identificatori de participant în directoare | 113 |
| Participanți cu etichete de split, train / validation / test | 69 / 19 / 21 |
| Suprapunere de ID-uri între splituri | 0 |

Numărul 113 din directoarele arhivei diferă de cifra 112 anunțată pe pagina
oficială. Nu comasăm ID-uri presupunând identitatea persoanelor. Verificarea
independenței este pe identificatorii anonimi furnizați, conform README-ului
arhivei; nu reprezintă verificare biometrică a identității.

Manifestul păstrează folderul oficial de split și ID-ul participantului din
structura `DAiSEE/DataSet/{Train|Validation|Test}/{participant}/{clip}/{clip}.avi|mp4`.
Sesiunea nu se deduce din cifre nedocumentate. Asocierile folosesc stem-ul unic:
o etichetă cu extensia `.avi` poate corespunde videoclipului `.mp4` cu același
ID. Listele Train/Validation/Test.txt au fost confruntate cu inventarul video.
Nu se aplică split aleator pe cadre și nu se mută persoane între splituri.

`manifest.json` conține hashul SHA256 al arhivei complete și al celor patru
CSV-uri, numele membrului ZIP, dimensiunea și CRC-ul pentru fiecare videoclip.
Extracția calculează și SHA256 pentru conținutul fiecărui videoclip procesat.
Antrenarea refuză conținut video duplicat și asocieri clip/persoană/split/label
modificate. `AllLabels.csv` este auditat, fără a fi unit automat cu CSV-urile
oficiale de split.

| Engagement DAiSEE | Train | Validation | Test |
|---|---:|---:|---:|
| 0 — very low | 34 | 23 | 4 |
| 1 — low | 213 | 143 | 84 |
| 2 — high | 2.617 | 813 | 882 |
| 3 — very high | 2.494 | 450 | 814 |

Nivelurile rămân exact 0–3, numai pentru engagement. Boredom/confusion/frustration
sunt păstrate în manifest, fără a fi predictori sau taskuri antrenate aici.
DAiSEE 0 nu este echivalent cu Mendeley 0; nu există combinare de targeturi.

## Extragerea comună P2

`video.daisee` deține citirea ZIP/video. `FileSource.read_at_frame` folosește
același decoder și `FrameClock`, cu seek strict înainte și verificarea poziției.
Testul pe un clip DAiSEE real a comparat zece cadre cu citirea secvențială:
pixelii și timestampurile au fost identice (`native-sparse-equivalence.json`).
Metoda nu produce cadre repetate sau fabricate când seek/decode eșuează.
Durata nominală acceptată este 9,5–10,5s; se cer timestampuri la maximum 0,1s
de pozițiile nominale. Alte durate/timestampuri sunt erori explicite.

`engine.engagement_extraction.P2FeatureStream` primește cadre deja capturate,
fără să deschidă surse. Pentru fiecare fereastră de 10s:

1. Selectează cauzal cel mult un cadru pe secundă, înainte de calculul geometriei.
2. Reutilizează YuNet `FaceDetector`, `FaceTracker` și `FacialAnalysisSession`.
3. Reutilizează exact `HeadPoseEstimator`, `EyeFeaturesEstimator`, asocierile,
   disponibilitățile și `VideoMeasurement` din aplicație.
4. Creează o instanță MediaPipe VIDEO nouă per clip/fereastră, fără istoric
   de la alt participant. Trackerul sparse are max_missed_s=1,5; o fereastră
   cu track schimbat nu este eligibilă. Nu se aplică profil neutru sau calibrare.
5. `FeatureWindowBuilder` agregă o singură înregistrare pentru eticheta clipului,
   nu replică targetul la nivel de cadru.

Schema `p2-engagement-window-v1` are **33 de caracteristici numerice**:

- Head: media circulară și dispersia reziduurilor unghiulare pentru yaw/pitch/roll (6).
- Eye: medie și deviație standard EAR stânga/dreapta și iris x/y stânga/dreapta (12).
- Temporal: viteza absolută medie pentru fiecare dintre cele nouă canale (9),
  numai între observații valide separate cu maximum 1,5s; diferențele unghiulare
  folosesc arcul scurt, fără salt de 358° la trecerea ±180°.
- Calitate: acoperire pentru față, cap, EAR și iris bilateral (6).

Unghiurile sunt în grade, camera-relative în convenția P2. Irisul este în reperul
local normalizat al ochiului, EAR este adimensional; vitezele sunt pe secundă.
Acoperirea reprezintă **suportul eșantioanelor**, nu observație fiziologică
continuă: fiecare eșantion susține maximum perioada nominală până la următorul,
limitată de sfârșitul ferestrei. Statisticile de poziție au ponderare egală
pentru eșantionarea aproximativ uniformă. Ferestrele sunt `[start_ms,end_ms)`.

Calitatea minimă fixată înaintea antrenării: cel puțin cinci eșantioane,
≥50% suport facial asociat, un singur track și cel puțin șase statistici
head/eye disponibile. Acestea sunt criterii de disponibilitate, fără formulă
manuală de engagement. `NO_FACE`, `TRACK_CHANGED`, `INSUFFICIENT_DATA` și
`EXTRACTION_ERROR` sunt păstrate și raportate, fără a fabrica valori de geometrie.
În această schemă, `NO_FACE` înseamnă că nu există suport facial asociat
utilizabil în fereastră; poate include detecții fără asociere unică, nu dovedește
absența tuturor fețelor din imagine. Acoperirea facială este tot a asocierii utile.

Nu se antrenează pe rate de clipire: lipsesc pragurile individuale calibrate,
iar 1 Hz nu rezolvă clipirile rapide. `blink_status` declară explicit această
indisponibilitate. Nici profilurile individuale, nici unghiurile neutru-relative
nu sunt transferate între participanți. Ferestrele calibrate sunt respinse.

Versiunea de preprocesare include hashuri ale codului P2 relevant, modelelor
YuNet și MediaPipe, parametrilor de eșantionare și versiunilor native instalate.
Resume refuză amestecarea versiunilor. La inferență același `P2FeatureStream`
verifică implementarea/assets/bibliotecile înainte de procesare. Folosirea
directă a rezultatelor MediaPipe calculate la altă cadență nu este echivalență
demonstrată cu această cale; integrarea live trebuie să respecte resetul și
eșantionarea înainte de MediaPipe.

Datasetul final se scrie în `artifacts/daisee/p2-features-final-v1/features.csv`,
cu clip_id, participant_id, split, engagement, schema/preprocessing, status,
acoperire, sample_count, track_id, video_sha256, durata și cele 33 de features.
Fișierele JSON per clip permit reluarea. Videoclipurile temporare se șterg la
terminarea procesării lor; datele brute nu intră în Git.

## Planul de antrenare și evaluare implementat

Patru ablații — head, eyes, temporal, combined — compară Dummy(prior),
LogisticRegression(C=1, class_weight=balanced), RandomForest(200 arbori,
min_samples_leaf=2, balanced_subsample) și HistGradientBoosting(150 iterații,
15 frunze, learning_rate=0,08, l2=1, balanced, fără early stopping).
Seed=42, CPU/thread pools limitate. Nu există căutare pe test.

Pipeline numeric: mediana exclusiv din train + indicatori de lipsă +
StandardScaler ajustat exclusiv pe train + clasificator. Nu sunt predictori
clip_id/participant_id/split/status/target. Sunt acceptate celule explicit
lipsă; schema incompletă sau preprocesarea diferită sunt refuzate.
Se păstrează spliturile oficiale. Filtrarea calității este declarată separat
și poate induce selection bias; rezultatele pe clipurile eligibile nu sunt
prezentate drept performanță pe toate clipurile.

Selecție numai pe validation: macro-F1, apoi balanced accuracy și MAE ordinal
mai mic. `selection.json` este scris înainte de evaluarea testului. Sunt
raportate accuracy, balanced accuracy, macro-F1, precision/recall/F1/support
per nivel, matrice 4×4, MAE ordinal, Brier multiclasă, log-loss și reliability
bins/ECE. Probabilitățile sunt declarate necalibrate: rarețea nivelurilor
joase nu justifică o afirmație de calibrare independentă în acest experiment.

Intervalele percentile 95% folosesc 300 de bootstrapuri pe participanții de
test, nu pe cadre; unele re-eșantionări pot omite clase rare. Scenariile de
missingness și numărul abținerilor sunt raportate separat. Cele patru exemple
brute de nivel 0 din test limitează sever estimarea performanței acelei clase.

## Comenzi reproductibile

Din worktree-ul integrat, PowerShell, venv local existent:

```powershell
$env:PYTHONPATH=(Resolve-Path src).Path
$py='..\.venv\Scripts\python.exe'
$zip='C:\Users\artio\Downloads\DAiSEE.zip'
& $py -m audience_analysis.video.daisee manifest $zip --research-authorized --out artifacts/daisee/manifest.json
& $py -m audience_analysis.video.daisee extract artifacts/daisee/manifest.json $zip '..\models\face_landmarker.task' --out artifacts/daisee/p2-features-final-v1 --workers 4
& $py -m audience_analysis.ai.feature_engagement train artifacts/daisee/p2-features-final-v1/features.csv artifacts/daisee/p2-features-final-v1/extraction.json artifacts/daisee/manifest.json --out artifacts/daisee/engagement-model-v1 --seed 42
& $py -m audience_analysis.ai.feature_engagement inspect artifacts/daisee/engagement-model-v1
& $py -m audience_analysis.ai.feature_engagement evaluate artifacts/daisee/engagement-model-v1 artifacts/daisee/p2-features-final-v1/features.csv --trusted-local --out artifacts/daisee/evaluation-replay.json
& $py -m audience_analysis.ai.feature_engagement predict artifacts/daisee/engagement-model-v1 artifacts/daisee/p2-features-final-v1/features.csv --trusted-local --clip-id 5000441001 --out artifacts/daisee/example-prediction.json
```

După finalizarea unei rulări, folosește alt director pentru reantrenare.
Extracția este reluabilă numai cu aceeași proveniență/preprocesare. Pentru un
mediu nou instalează opționalele `[tabular,video,vision,dev]` într-un venv;
nu instala global și nu combina alte distribuții OpenCV peste cea existentă.

## Rezultate măsurate și limite

Au fost încercate toate cele **8.571 de clipuri etichetate**: **8.385 eligibile**, 186 abțineri/excluderi. Modelul a fost antrenat efectiv, nu doar implementat. Pachet: `artifacts/daisee/engagement-model-v1`; versiune `daisee-p2-1.0.0-2fc9d5e61d0d`.

| Partiție oficială | Rânduri brute | Eligibile | Participanți eligibili | Clase eligibile 0 / 1 / 2 / 3 |
|---|---:|---:|---:|---|
| train | 5358 | 5255 | 69 | 32 / 206 / 2569 / 2448 |
| validation | 1429 | 1402 | 19 | 22 / 136 / 798 / 446 |
| test | 1784 | 1728 | 21 | 3 / 73 / 861 / 791 |

Distribuția după calitate este distinctă de distribuția brută. Cele 186 excluderi sunt 102 TRACK_CHANGED, 37 INSUFFICIENT_DATA, 15 NO_FACE (fără asociere utilă) și 32 EXTRACTION_ERROR. În test sunt 56 abțineri din 1.784, adică acoperire de răspuns **96,86%**. Metricile de mai jos sunt condiționate pe cele 1.728 de ferestre eligibile.

Integritatea sursei: **31 clipuri de test au timestampuri incompatibile cu protocolul sparse**, iar membrul `DAiSEE/DataSet/Train/210055/2100552061/2100552061.avi` are **CRC invalid**, confirmat prin două citiri independente. Nu s-a modificat arhiva și nu s-a reparat/fabricat acel videoclip. Importul a fost reluat din cache după adăugarea tratării explicite a erorii. Pentru un corpus fără această problemă este necesară o copie verificată a sursei și un nou manifest/experiment. Celelalte clipuri folosite au trecut citirea ZIP și au SHA256 individual.

SHA256 arhivă, reconfirmat după extracție: `e2b4db9c11625daa4a3969a403873e2853523da10fe44b147c573f744914b4b2`. SHA256 features.csv: `e0778fff457a7d459b70f00afa25c74d41b7e06de1f8d39bf5fe848c4f14725b`.

**Selecția înghețată:** `eyes__logistic`, macro-F1 validation **0.295585**. Sunt folosite 16 trăsături: mediile/deviațiile standard EAR și iris bilateral (12), plus acoperirile EAR/iris bilaterale (4). Ordinea și unitățile exacte sunt în manifest. Niciun feature head pose nu intră în acest model selectat.

### Toate cele 16 fit-uri reale

| Ablație | Model | Val macro-F1 | Test accuracy | Test balanced acc. | Test macro-F1 | MAE ordinal | Brier multiclasă (sumă) |
|---|---|---:|---:|---:|---:|---:|---:|
| head | dummy | 0.181364 | 0.498264 | 0.250000 | 0.166280 | 0.503472 | 0.540588 |
| head | logistic | 0.177771 | 0.274884 | 0.309600 | 0.177575 | 1.159722 | 0.766039 |
| head | random_forest | 0.241177 | 0.476273 | 0.250889 | 0.248314 | 0.532986 | 0.570570 |
| head | hist_gradient_boosting | 0.279611 | 0.453704 | 0.271344 | 0.264706 | 0.599537 | 0.637556 |
| eyes | dummy | 0.181364 | 0.498264 | 0.250000 | 0.166280 | 0.503472 | 0.540588 |
| eyes | logistic | 0.295585 | 0.344907 | 0.243989 | 0.216477 | 0.928241 | 0.715466 |
| eyes | random_forest | 0.257665 | 0.532986 | 0.279190 | 0.273104 | 0.480903 | 0.536692 |
| eyes | hist_gradient_boosting | 0.272641 | 0.502315 | 0.279961 | 0.277687 | 0.532986 | 0.589733 |
| temporal | dummy | 0.181364 | 0.498264 | 0.250000 | 0.166280 | 0.503472 | 0.540588 |
| temporal | logistic | 0.237340 | 0.325810 | 0.198902 | 0.199813 | 0.966435 | 0.742141 |
| temporal | random_forest | 0.248644 | 0.502894 | 0.261214 | 0.255147 | 0.510417 | 0.552650 |
| temporal | hist_gradient_boosting | 0.246681 | 0.451389 | 0.267357 | 0.262071 | 0.600116 | 0.608340 |
| combined | dummy | 0.181364 | 0.498264 | 0.250000 | 0.166280 | 0.503472 | 0.540588 |
| combined | logistic | 0.260708 | 0.333912 | 0.259590 | 0.219065 | 0.965278 | 0.745604 |
| combined | random_forest | 0.261753 | 0.534722 | 0.278905 | 0.272967 | 0.474537 | 0.538296 |
| combined | hist_gradient_boosting | 0.270966 | 0.495949 | 0.275713 | 0.275410 | 0.530093 | 0.592663 |

Random Forest sau HistGradientBoosting au unele scoruri de test mai bune, dar **nu au fost promovate după citirea testului**. Alegerea rămâne cea făcută pe validation. Diferența validation–test arată instabilitatea selecției/generalizării pe participanți; nu justifică ajustări pe test și raportarea lui ulterior drept neatins.

### Modelul ales față de baseline

| Metrică test | Eyes LogisticRegression selectat | Dummy prior/majoritar |
|---|---:|---:|
| Accuracy | 0.344907 | 0.498264 |
| Balanced accuracy | 0.243989 | 0.250000 |
| Macro-F1 | 0.216477 | 0.166280 |
| MAE ordinal | 0.928241 | 0.503472 |
| Brier multiclasă, sumă | 0.715466 | 0.540588 |
| Log-loss | 1.277807 | 0.851963 |
| ECE, 10 intervale | 0.072960 | 0.009396 |

**Concluzie experimentală negativă pentru integrare:** macro-F1 este mai mare decât Dummy, însă accuracy, balanced accuracy, MAE ordinal și scorurile probabilistice sunt mai slabe. Nu este demonstrat un avantaj general util. Predictorul rămâne offline, cu live_enabled=false. Nu se utilizează pentru notare, sancțiuni sau monitorizare ascunsă. MAE folosește distanța dintre codurile ordinale 0–3, nu o scară psihologică de atenție.

| Nivel adevărat | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| 0 | 3 | 0.000000 | 0.000000 | 0.000000 |
| 1 | 73 | 0.045564 | 0.260274 | 0.077551 |
| 2 | 861 | 0.538153 | 0.155633 | 0.241441 |
| 3 | 791 | 0.534379 | 0.560051 | 0.546914 |

Nivelul 0 are doar trei exemple eligibile și recall zero. Nivelul 1 are precision aproximativ 4,56%. Aceste rezultate nu susțin etichetarea fiabilă a unui student.

Matrice de confuzie: rânduri = adevăr, coloane = predicție, ordine [0,1,2,3].

| | Pred 0 | Pred 1 | Pred 2 | Pred 3 |
|---|---:|---:|---:|---:|
| Adevăr 0 | 0 | 2 | 1 | 0 |
| Adevăr 1 | 25 | 19 | 13 | 16 |
| Adevăr 2 | 131 | 226 | 134 | 370 |
| Adevăr 3 | 77 | 170 | 101 | 443 |

### Incertitudine și calibrare

Bootstrap pe cei 21 de participanți de test, 300 repetări, seed=42, intervale percentile 95%:

- accuracy: [0.267836, 0.418517].
- macro_f1: [0.182274, 0.252540].
- ordinal_mae: [0.794543, 1.070961].

Intervalele nu sunt un test statistic pereche împotriva Dummy. Unele re-eșantionări omit clase rare; independența este pe ID-urile anonime furnizate, nu verificată biometric. Nu există validare clinică sau psihologică.

Probabilitățile sunt **necalibrate**. Reliability bins sunt în evaluation.json. Cele 33 de predicții cu scor maxim de clasă ≥0,7 sunt greșite în acest test. ECE agregat nu este suficient pentru a susține calibrarea; Brier/log-loss sunt mai slabe decât Dummy. Nu raportăm procent de atenție.

### Date lipsă și stres controlat

Scenarii naturale în test: suport facial 0,5–0,8: n=7, accuracy 0,285714, macro-F1 0,200000; suport ≥0,8: n=1.721, accuracy 0,345148, macro-F1 0,215923. Nu există ferestre eligibile cu agregate eye complet lipsă, deci robustețea pentru acel caz nu este demonstrată de testul natural.

Am executat separat un **stres post-selecție prin eliminarea artificială a canalelor măsurate**, fără inventarea de măsurători sau targeturi. Nu este validare pe missingness natural și nu a schimbat selecția sau ponderile. Acoperirile canalelor eliminate devin zero; valorile lor devin NaN/None.

| Stres pe testul înghețat | Abțineri | Accuracy pe răspunsuri | Macro-F1 pe răspunsuri |
|---|---:|---:|---:|
| left_eye_removed | 0 | 0.484375 | 0.183066 |
| both_iris_removed | 0 | 0.042245 | 0.020267 |
| both_eyes_removed | 1728 | — | — |

Degradarea la dropout este un motiv suplimentar de neactivare. Adaptorul refuză explicit cazul în care toate măsurătorile folosite de modelul selectat lipsesc, chiar dacă head pose ar rămâne disponibil. Această protecție a adaptorului nu modifică estimatorul sau metricile testului natural, unde acel caz are n=0. Dovezi: missingness-stress.json și testele de disponibilitate.

### CPU, reproducere și pachet

Latență măsurată după warmup: mediană **1.804ms**, p95 **2.822ms**, 30 apeluri ale pipeline-ului pe același rând, un thread. Exclude captura, extragerea P2 și așteptarea ferestrei de 10s.

Refit train-only al modelului selectat, cu aceiași parametri/seed: probabilități identice bit cu bit = **True**, model joblib identic bit cu bit = **True**. SHA256 model selectat: `2fc9d5e61d0df3f12f1f2fc7a021467121aa16342e2d0da72d4806f0274423f9`. Nu s-a repetat selecția după test.

Comenzile inspect/evaluate/predict și predict-window au fost executate pe pachetul real. Reexecutarea evaluării reproduce JSON-ul testului; inferența pe un JSON FeatureWindow fără label/participant/split funcționează. Exemplul 5000441001 întoarce nivel 3, deși eticheta clipului este 2; este o predicție, nu adevăr sau măsurare a atenției. Cererea live întoarce LIVE_DISABLED fără nivel/probabilități.

Pachet local: `artifacts/daisee/engagement-model-v1/`; bundle transportabil fără media/CSV: `artifacts/daisee/daisee-p2-engagement-1.0.0.zip`. Include 16 pipelines, modelul selectat, preprocesarea train-only, manifest, ordine/unități, clase, parametri/versiuni, metrici, split/ID-uri, limitări, hashuri și snapshot de surse. Adaptorul final include protecția all-missing, documentată în manifest; estimatorul și selecția înghețată sunt neschimbate.

Comenzi suplimentare executate:

```powershell
& $py scripts/verify_feature_engagement_reproduction.py artifacts/daisee/engagement-model-v1 artifacts/daisee/p2-features-final-v1/features.csv --trusted-local --out artifacts/daisee/model-reproducibility.json
& $py scripts/evaluate_feature_missingness.py artifacts/daisee/engagement-model-v1 artifacts/daisee/p2-features-final-v1/features.csv --trusted-local --out artifacts/daisee/missingness-stress.json
& $py -m audience_analysis.ai.feature_engagement predict-window artifacts/daisee/engagement-model-v1 artifacts/daisee/example-window-unlabeled.json --trusted-local --out artifacts/daisee/example-window-prediction.json
```

### Verificare software și diagnostic nativ

**375 passed, 1 skipped**, selecția implicită P1/P2/P3, integrated-tests-final.log, 292,42s. Sunt 17 teste noi față de etapa Mendeley; testele istorice tests/test_*.py nu au fost reexecutate. Unicul skip este backendul torchvision opțional absent. După protecția finală all-missing au trecut încă **7 teste țintite reexecutate**, availability-tests.log; nu sunt adăugate la numărul de cazuri unice.

O rulare anterioară a avut un timeout P2; rerularea țintită și suitele complete ulterioare au trecut fără eliminarea/relaxarea verificărilor. Logurile sunt păstrate. native-feature-repeat.json confirmă 33 de caracteristici identice la repetarea unui clip real; native-sparse-equivalence.json confirmă pixelii/timestampurile aceluiași clip la seek vs citire secvențială. Aceasta nu afirmă că orice codec/timestamp a fost valid — cele 31 de erori sunt raportate.

Diagnosticul separat a construit de zece ori detectorul legacy cu faulthandler activ: exit 0, fără 0xc0000008. Rămân avertismente OpenCV despre targetul DNN; nu s-a identificat/reparat cauza vechiului diagnostic intermitent. Mediul .venv existent conține ambele distribuții OpenCV în metadate; nu s-a reinstalat nimic peste el. Lock-ul inferenței include numai bibliotecile tabulare, iar mediul nativ este consemnat separat în extraction.json. Un mediu nou folosește o singură distribuție OpenCV și o nouă extracție/versiune de preprocesare, fără a presupune identitate numerică automată.

### Ce urmează

Nu s-a antrenat un nou MobileNetV3 mean sau GRU. Un baseline video separat poate fi un experiment următor explicit, cu resurse aprobate. Înainte de orice activare: selecție stabilă prin validare grupată pe participanții de train, investigarea clasei rare și a dropout-ului, corectarea sursei CRC și test extern/local nou. Testul DAiSEE folosit aici este deja văzut; după ajustări motivate de aceste rezultate nu mai poate fi prezentat drept holdout neatins.

Integrarea P2/P3 rămâne dezactivată: performanță insuficientă, probabilități necalibrate, lipsa unei verificări pe sesiuni locale și necesitatea rutării exacte la 1Hz/reset per fereastră cu corelarea trackurilor locale cu cele P2. Nu înlocuim modelul ales cu un câștigător post-hoc al testului, nu revenim la formule geometrice manuale și nu activăm Mendeley incompatibil.
