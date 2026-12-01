# Experiment tabular Mendeley V3 — 1 decembrie 2026

Model antrenat efectiv: **LogisticRegression, toate cele 37 de caracteristici
V3**, cu pipeline scikit-learn. Testul exploratoriu rezervat: **accuracy
0,920737; balanced accuracy 0,920898; macro-F1 0,920655**. Nu există evaluare
independentă pe participanți noi. Nu este măsurare validată a atenției cognitive.

Pachet: `artifacts/tabular-v3-1.0.0/`; arhivă transportabilă:
`artifacts/mendeley-v3-tabular-1.0.0.zip`. Cod:
`src/audience_analysis/ai/tabular/`; teste: `tests/ai/test_tabular.py`.
Totul a fost realizat în worktree-ul integrat `AnalizaAtentiei-ui-integration`,
branch `integration/artiom-ilie-ema-ui`, baza Git
`c69808ed7fb71a9972ff1a104f1b6a250301c4cb`. Modificările locale anterioare
sunt păstrate. Nu s-au executat commit, push sau merge.

## Date și raportul de calitate anterior antrenării

Arhiva locală indicată explicit de utilizator:
`C:\Users\artio\Downloads\Students Attention Detection Dataset.zip`.
S-a citit exclusiv membrul `Students Attention Detection Dataset/attention_detection_dataset_v3.csv`,
fără extragerea sau combinarea V1/V2. [Sursa V3](https://data.mendeley.com/datasets/smzggbnkd2/3)
confirmă DOI `10.17632/smzggbnkd2.3`, CC BY 4.0 și clasele
**0=Attentive, 1=Inattentive**. Arhiva nu conține codul extractorului sau
protocolul detaliat al extensiei V3.

| Verificare efectivă | Rezultat |
|---|---|
| Rânduri / coloane | 6.244 / 38; 37 features + label |
| Tipuri | 2 caracteristici categorice, 35 numerice; target binar întreg |
| Clase brute | 0: 3.244; 1: 3.000 |
| Celule lipsă / valori numerice nefinite | 0 / 0 |
| Text literal None | head_pose: 259; gaze_direction: 1.179; păstrat drept categorie |
| Duplicate complete | 1 rând suplimentar |
| Duplicate pe toate caracteristicile | 2 rânduri suplimentare într-un grup de 3 |
| Caracteristici identice, target diferit | 1 grup de 3; etichete 1,0,1 |
| Politică de curățare | Eliminat integral grupul contradictoriu; duplicatele consistente ar păstra prima apariție |
| Rânduri eliminate | Indici de date de la zero: 6053, 6061, 6166 |
| După curățare | 6.241; clasa 0: 3.243; clasa 1: 2.998 |
| Participant/session/video IDs | Niciun identificator disponibil |

Raportul JSON `artifacts/tabular-v3-audit.json` a fost generat înainte de
antrenare; `audit.json` din fiecare pachet este scris înaintea primului fit.
Conține tipurile, toate distribuțiile, missing, literal None, duplicate,
contradicții, min/max, percentile 1/25/50/75/99, deviații și outlieri 3×IQR.
Outlierii sunt raportați, fără eliminare sau clipping pe întregul dataset.
De exemplu, `hand_count=3` apare o dată, iar `no_of_face=2` de 8 ori.
Zero-urile structurale ale absenței sunt păstrate; 3×IQR poate marca toate
telefoanele prezente când majoritatea valorilor este zero, fără a demonstra erori.

Unitățile/coordonatele sunt analizate în [matricea P1/P2](compatibility.md).
Valorile V3 head_pitch/yaw/roll sunt foarte mici, în timp ce pupil_left/right
au valori de ordinul sutelor de pixeli. Originea, semnele, oglindirea,
rezoluția și scalarea V3 nu sunt stabilite. Nu le-am redenumit drept grade
sau iris normalizat.

SHA256 arhivă:
`c59d9014016d711700ed98c321adc19a05bcfa797f6bd4abc2630e686f710f6e`.
SHA256 CSV V3:
`b577cb262d35f8b4b31db3bcb4132e82ed09aca0514f430178f3d3959154e685`.

## Ce reprezintă targetul

[Lucrarea originală V1](https://pmc.ncbi.nlm.nih.gov/articles/PMC10694051/)
descrie alocarea claselor prin criterii legate de față, cap, mâini și telefon.
Aceste indicii se regăsesc printre intrările modelului. Metodologia V1 nu
documentează convențiile adăugate în V3 și nu demonstrează o adnotare cognitivă
independentă pentru V3. Performanța poate reflecta învățarea criteriilor vizuale
de etichetare și a contextului înregistrării. Nu o interpretăm ca validare
a atenției unei persoane.

În date, regula diagnostică gaze_off_screen→1 coincide cu targetul în 82,14%
din cazurile brute; nu este implementată drept fallback. Există 982 de exemple
gaze_on_screen=1 cu label=1 și 39 de exemple cu telefon prezent și label=0.
Etichetele nu sunt echivalente cu un singur flag. Categoriile, lipsa feței,
coordonatele de imagine și mediul de înregistrare pot oferi shortcut-uri.

## Split, preprocesare și selecție

După curățare, split stratificat exploratoriu 60/20/20, seed=42:

| Partiție | Total | label=0 | label=1 |
|---|---:|---:|---:|
| Train | 3.744 | 1.945 | 1.799 |
| Validation | 1.248 | 649 | 599 |
| Test final rezervat | 1.249 | 649 | 600 |

Indicii originali și hashurile vectorilor sunt în `split.json`. Nu există
vectori compleți identici între partiții. Nu se pot verifica persoane sau
sesiuni distincte; nici vecinătatea temporală și near-duplicates nu sunt
eliminate. Subseturile reduse pot conține intrări identice între splituri
(mai ales D are doar două valori), ceea ce se declară explicit; acestea nu
devin participanți independenți.

Preprocesarea face parte din fiecare `Pipeline`: numerice → imputare cu
mediana din train, indicatori de lipsă, StandardScaler din train;
categorice → imputare explicită doar pentru blank/null și one-hot dens.
Textul None rămâne categorie. În V3 nu există null-uri, deci imputarea este
o politică documentată pentru celule lipsă ulterioare, fără statistici
învățate din validation/test. O coloană absentă dintr-o aplicație nu este
un null acceptabil: adaptorul refuză intrarea. Targetul nu intră în features.

Modele, cu hiperparametri fixați, nu căutați pe test:

- DummyClassifier(strategy=prior).
- LogisticRegression(C=1, max_iter=3000).
- RandomForestClassifier(200 arbori, min_samples_leaf=2, max_features=sqrt, n_jobs=1).
- HistGradientBoostingClassifier(150 iterații, 15 frunze, learning_rate=0,08,
  l2_regularization=1, early_stopping=False). Nu a fost necesar XGBoost.

Toate modelele stocastice folosesc seed=42. Selecția între A/B/C folosește
macro-F1 pe validation, apoi balanced accuracy și Brier mai mic. D nu este
eligibil: e doar un proxy nevalidat de prezență. LogisticRegression A câștigă
cu macro-F1 validation 0,914893, față de RF A 0,91408. `selection.json`
este scris înainte de orice metrică de test.

S-a antrenat și evaluat un candidat de calibrare sigmoid cu predicții
out-of-fold în trei folduri exclusiv în train. Brier validation s-a
înrăutățit de la 0,080508 la 0,089749; candidatul a fost respins după regula
declarată. Pachetul ales este **uncalibrated**. Nu pretindem că probabilitățile
sunt deja calibrate sau validate extern. Nu am reantrenat pe train+validation.

## Comparația tuturor celor 16 fit-uri

A: toate 37; B: 19 face/landmarks/head, fără gaze/pupil/telefon/mâini;
C: 6 prezență/count/head; D: 1, face_present.
C este o definiție conservatoare a caracteristicilor faciale/head pose.
D este antrenat doar ca proxy pentru face_detected; **subsetul cu echivalență
P2 demonstrată este gol**, deci un D validat pentru aplicație nu este posibil.

| Variantă | Model | Val macro-F1 | Test accuracy | Test balanced acc. | Test macro-F1 | ROC-AUC | Brier |
|---|---|---:|---:|---:|---:|---:|---:|
| A | Dummy | 0,34212 | 0,51962 | 0,50000 | 0,34194 | 0,50000 | 0,24962 |
| A | Logistic | 0,91489 | 0,92074 | 0,92090 | 0,92066 | 0,92580 | 0,07500 |
| A | Random Forest | 0,91408 | 0,91833 | 0,91852 | 0,91825 | 0,91758 | 0,08056 |
| A | Hist Gradient Boosting | 0,91165 | 0,91914 | 0,91917 | 0,91903 | 0,91966 | 0,07790 |
| B | Dummy | 0,34212 | 0,51962 | 0,50000 | 0,34194 | 0,50000 | 0,24962 |
| B | Logistic | 0,70730 | 0,68615 | 0,68038 | 0,67638 | 0,75707 | 0,19845 |
| B | Random Forest | 0,82688 | 0,82226 | 0,82186 | 0,82194 | 0,87821 | 0,13595 |
| B | Hist Gradient Boosting | 0,80764 | 0,81345 | 0,81263 | 0,81293 | 0,87701 | 0,13969 |
| C | Dummy | 0,34212 | 0,51962 | 0,50000 | 0,34194 | 0,50000 | 0,24962 |
| C | Logistic | 0,63889 | 0,67814 | 0,66745 | 0,64663 | 0,72588 | 0,20472 |
| C | Random Forest | 0,73637 | 0,75020 | 0,74705 | 0,74716 | 0,82132 | 0,17152 |
| C | Hist Gradient Boosting | 0,73260 | 0,75180 | 0,74846 | 0,74850 | 0,82085 | 0,17124 |
| D proxy | Dummy | 0,34212 | 0,51962 | 0,50000 | 0,34194 | 0,50000 | 0,24962 |
| D proxy | Logistic | 0,34948 | 0,52202 | 0,50250 | 0,34746 | 0,50250 | 0,24906 |
| D proxy | Random Forest | 0,34948 | 0,52202 | 0,50250 | 0,34746 | 0,50250 | 0,24907 |
| D proxy | Hist Gradient Boosting | 0,34948 | 0,52202 | 0,50250 | 0,34746 | 0,50250 | 0,24906 |

Comparațiile pe test sunt diagnostice după înghețarea selecției; nu schimbă
alegerea. B și C câștigă cu RF pe validation, chiar dacă HGB C are test
puțin mai bun. Scăderea macro-F1 A→B→C arată sensibilitate la eliminarea
grupurilor de indicii, nu stabilitate demonstrată la persoane sau setup-uri noi.
Inclusiv B/C păstrează capul/prezența folosite în metodologia etichetării.
Coordonatele faciale pot identifica indirect setup-ul camerei. D învață doar
asocierea prezență/label și nu susține utilitatea unei inferențe de atenție.

## Metricile modelului ales

Precision label=1: **0,911330**; recall: **0,925000**; F1: **0,918114**.
Pentru label=0: precision 0,929688; recall 0,916795; F1 0,923196.
ROC-AUC 0,925804; Brier 0,075005; log-loss 0,300255;
ECE descriptiv, zece intervale egale: 0,036363.
Curba de calibrare este stocată numeric în JSON, inclusiv numărul din fiecare
interval; ECE nu dovedește calibrarea și poate varia cu binning-ul.

Matrice de confuzie, rânduri adevăr, coloane predicție, ordine [0,1]:

| | Pred 0 | Pred 1 |
|---|---:|---:|
| Adevăr 0 | 595 | 54 |
| Adevăr 1 | 45 | 555 |

99 erori din 1.249. Scenarii observate, fără etichete de scenariu independente:

| Scenariu | n | Erori |
|---|---:|---:|
| head_pose forward | 997 | 80 |
| head_pose left | 67 | 9 |
| head_pose right | 118 | 7 |
| head_pose None | 61 | 3 |
| head_pose down | 6 | 0 |
| telefon prezent | 103 | 10 |
| gaze top_right | 84 | 11 |

Grupurile se suprapun. Cazurile fără față au doar 3 exemple de test după
curățare; nu justifică afirmații de robustețe. JSON-ul conține accuracy,
balanced accuracy unde ambele clase există, precision/recall/F1 per clasă,
macro-F1, ROC-AUC când e definit, Brier și confuzie pentru toate scenariile.
`metrics-independent.json` are explicit `status=not_performed`, metrics=None.

Latență CPU măsurată: mediană **6,355ms**, p95 **9,238ms**, 50 inferențe
individuale după warmup, un thread. Exclude citirea CSV, construirea rândului,
captura, MediaPipe și UI. Nu este un benchmark al aplicației complete.

## Reproductibilitate și pachet

Python 3.13.2, Windows; numpy 2.5.4, pandas 2.3.3, scikit-learn 1.9.1,
scipy 1.18.1, joblib 1.6.0, threadpoolctl 3.8.0. Versiunile tranzitive
instalate sunt fixate în `requirements-lock.txt` din pachet; lock-ul istoric
al repository-ului rămâne separat.

Experimentul a fost repetat integral, cu aceeași sursă și seed, în
`artifacts/tabular-v3-reproduced-1.0.0`. Toate modelele joblib au SHA256
identic între cele două rulări. Splitul, selecția și toate metricile
validation/test sunt identice. Fit time și latența nu sunt deterministe.
Dovadă: `artifacts/tabular-v3-reproducibility.json`.

Pachetul include 16 pipelines comparate, selected.joblib, manifest versionat,
schema și ordinea exactă, clasele, sursa/hashurile, parametrii tuturor
modelelor, versiunile bibliotecilor, metrici, split, calibrare/limitări și
snapshotul codului. `manifest.sha256` și hashurile fișierelor verifică
integritatea. Nu autentifică un pickle necunoscut; încărcarea cere
`trusted_local=True`/`--trusted-local`. Inspecția nu deserializează.
Nu există download sau antrenare la import. Datele brute și ponderile
rămân în zone ignorate de Git, fără informații personale noi în cod.

## Comenzi executate și reproducere

Din `C:\Users\artio\Desktop\AnalizaAtentiei\AnalizaAtentiei-ui-integration`,
mediul local existent `..\.venv` a primit numai dependențe tabulare, fără
instalări globale. Variabilele următoare sunt abrevieri ale căilor folosite:

```powershell
$env:PYTHONPATH=(Resolve-Path src).Path
$py='..\.venv\Scripts\python.exe'
$dataset='C:\Users\artio\Downloads\Students Attention Detection Dataset.zip'
$model='artifacts/tabular-v3-1.0.0'
$measurements='..\results\pdf\S01\864f4fd406724ef78d7186fd3644c9fc\measurements.csv'
& $py -m audience_analysis.ai.tabular audit $dataset --out artifacts/tabular-v3-audit.json --measurements $measurements
& $py -m audience_analysis.ai.tabular train $dataset --out $model --seed 42
& $py -m audience_analysis.ai.tabular inspect $model
& $py -m audience_analysis.ai.tabular evaluate $model $dataset --trusted-local --out artifacts/tabular-v3-evaluation-replay.json
& $py -m audience_analysis.ai.tabular predict $model artifacts/tabular-v3-sample.csv --trusted-local --input-kind mendeley-v3 --row 0 --out artifacts/tabular-v3-prediction-row.json
& $py -m audience_analysis.ai.tabular predict $model artifacts/tabular-v3-sample.csv --trusted-local --input-kind mendeley-v3 --out artifacts/tabular-v3-prediction-batch.json
& $py -m audience_analysis.ai.tabular predict $model $measurements --trusted-local --input-kind p2-measurements --limit 5 --out artifacts/tabular-v3-p2-blocked.json
& $py -m audience_analysis.ai.tabular train $dataset --out artifacts/tabular-v3-reproduced-1.0.0 --seed 42
& $py scripts/verify_tabular_reproduction.py $model artifacts/tabular-v3-reproduced-1.0.0 --out artifacts/tabular-v3-reproducibility.json
```

`tabular-v3-sample.csv` conține primele 12 rânduri V3, create local din arhivă
pentru probele CLI; rămâne în artifacts și nu este inclus în bundle/Git.
Pentru alt experiment folosește **un director de ieșire nou**. Refuzul unui
director existent previne suprascrierea dovezilor de test.

Reproducere numai din arhivă, după dezarhivare într-un director nou:

```powershell
python -m venv .venv-tabular
.\.venv-tabular\Scripts\python.exe -m pip install -r model/requirements-lock.txt
$env:PYTHONPATH=(Resolve-Path model/source).Path
.\.venv-tabular\Scripts\python.exe -m audience_analysis.ai.tabular train "C:\cale\Students Attention Detection Dataset.zip" --out rerun --seed 42
```

Aceleași versiuni și platformă sunt necesare pentru comparația binară strictă.
`source` din pachet are implementarea exactă a rulării, independent de checkout.

## Verificare și utilizare

Testele noi verifică schema, literal None, missing, ținta absentă din features,
splitul/disjuncția duplicatelor, contradicțiile, imputarea exclusiv pe train,
reproductibilitatea estimatorilor, roundtripul pachetului, integritatea,
refuzul încărcării necunoscute, indisponibilitatea și asocierea/gate-ul P2.

```powershell
$env:QT_QPA_PLATFORM='offscreen'
& $py -m pytest tests/ai/test_tabular.py -q --basetemp=artifacts/pytest-tabular-v2
# 10 passed
& $py -m pytest -q --basetemp=artifacts/pytest-integrated-tabular
# 358 passed, 1 skipped; selecția implicită integrată
```

La suita integrată TEMP/TMP au fost setate într-un subdirector local artifacts.
Testele istorice `tests/test_*.py` nu au fost reexecutate. Primele probe au
identificat restricția de scriere în TEMP și o eroare în fixture-ul de test;
au fost corectate, fără schimbarea modelelor sau a regulii de selecție.

Un rând V3 a întors label=0, `p_dataset_attentive=0,9197767672`, schema și
versiunea. Batch-ul de 12 a întors OK. Cinci rânduri din exportul real au
întors `INCOMPATIBLE_INPUT`, fără label sau probabilități. Proba no-face a
întors `NO_FACE`, fără probabilități. Nu s-au inventat caracteristici pentru P2.

Integrarea directă este blocată de unitățile/axele head pose, reperele iris vs
pupil și coloanele lipsă. [Matricea](compatibility.md) enumeră corecțiile și
verificarea pe cadre pereche. Recomandarea următoare este un experiment
**DAiSEE separat, cu MobileNetV3/GRU**, pentru dimensiunile sale proprii,
după obținerea accesului și verificarea spliturilor pe participanți;
[planul și celelalte dataseturi](datasets.md) precizează limitele.
Predicțiile nu sunt destinate notării, sancționării sau monitorizării ascunse.
