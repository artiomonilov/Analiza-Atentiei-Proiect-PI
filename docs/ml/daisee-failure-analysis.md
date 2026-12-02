# Etapa 11: diagnosticul modelului geometric DAiSEE

Analiză locală din 1 decembrie 2026, pe `codex/video-engagement-ml`.
Rezultatele vechi sunt păstrate. Statisticile descriptive de mai jos includ
testul consultat anterior; experimentele noi folosesc numai train/validation.
Engagementul etichetat DAiSEE nu este o măsurare validată a atenției cognitive.

## Ce susțin datele

Dezechilibrul claselor, ponderarea invers proporțională cu frecvența și
compromisul dintre recall pentru clase rare și eroarea ordinală sunt demonstrate.
Nu am identificat o eroare de ordine a coloanelor, imputare sau standardizare.
Nu rezultă o cauză unică demonstrată a generalizării slabe. Informația limitată
a agregatelor oculare la 1 Hz și schimbarea distribuției între persoane sunt
explicații plauzibile, care trebuie testate prin experimente suplimentare.

Sursele numerice sunt `artifacts/stage11/geometry-train-validation-v2/diagnosis.json`,
`validation-comparison.json`, `artifacts/stage11/quality-extra.json` și evaluarea
anterioară, nemodificată, `artifacts/daisee/engagement-model-v1/evaluation.json`.

## Inventar și etichete

[Sursa oficială DAiSEE](https://people.iith.ac.in/vineethnb/resources/daisee/index.html)
anunță 9.068 clipuri și 112 utilizatori. Arhiva locală are 9.068 membri video,
8.232 AVI și 836 MP4, în 113 directoare cu ID-uri de participant. Diferența de
ID-uri nu justifică unirea presupuselor identități. Independența verificată este
pe ID-urile furnizate, nu biometrică. ID-urile de sesiune nu sunt documentate;
nu se deduc din cifrele numelor.

| Inventar | Train | Validation | Test | Total |
|---|---:|---:|---:|---:|
| Video în arhivă | 5482 | 1720 | 1866 | 9068 |
| Etichete din CSV-ul oficial al splitului | 5358 | 1429 | 1784 | 8571 |
| Ferestre P2 eligibile | 5255 | 1402 | 1728 | 8385 |
| Excluse după extracție | 103 | 27 | 56 | 186 |
| Participanți în cohorta etichetată/eligibilă | 69 | 19 | 21 | 109 |

Cele 497 de videoclipuri fără eticheta splitului nu sunt automat defecte.
`AllLabels.csv` are 8.925 rânduri: 61 de etichete de split nu apar în el,
iar 415 apar numai în AllLabels. Valorile etichetelor comune nu se contrazic.
Politica păstrată folosește numai CSV-urile oficiale de split; nu completează
targeturi din AllLabels. Asocierea folosește stem-ul video unic: o etichetă
`.avi` poate indica un video `.mp4` cu același ID.

| Engagement 0–3 | Train etichetat → eligibil | Validation etichetat → eligibil | Test etichetat → eligibil |
|---|---:|---:|---:|
| 0 — very low | 34 → 32 | 23 → 22 | 4 → 3 |
| 1 — low | 213 → 206 | 143 → 136 | 84 → 73 |
| 2 — high | 2617 → 2569 | 813 → 798 | 882 → 861 |
| 3 — very high | 2494 → 2448 | 450 → 446 | 814 → 791 |

Sunt targeturi ordinale pentru întregul clip. Nu replicăm eticheta la fiecare
cadru, nu amestecăm boredom/confusion/frustration și nu echivalăm 0–3 cu
etichetele binare Mendeley. Clasa 0 din test are doar trei exemple eligibile:
recall-ul ei nu susține estimări stabile ale performanței.

## Eșecuri și excluderi

186/8571 = 2,17% ferestre excluse: `TRACK_CHANGED` 102,
`INSUFFICIENT_DATA` 37, `NO_FACE` 15, `EXTRACTION_ERROR` 32.
Ultimele sunt 31 de incompatibilități de timestamp în test și un CRC invalid
în train. `NO_FACE` înseamnă lipsa suportului facial asociat utilizabil;
nu dovedește că niciun detector nu a văzut vreodată o față.

Membrul cu CRC invalid a fost verificat separat:
`DAiSEE/DataSet/Train/210055/2100552061/2100552061.avi`.
Nu a fost reparat sau înlocuit. Pentru proba `9877360168`, headerul anunță
30 fps, 300 cadre, 10 s; ffprobe decodează 294 cadre, cu primele timestampuri
0, 0,233333, 0,266667… Seek OpenCV la cadrul 30 întoarce 1,2 s pentru ținta
1 s. Headerul nominal nu demonstrează eșantionare corectă. Acesta este un caz
de incompatibilitate cu samplerul strict, distinct de dovada coruperii CRC.
Excluderile rămân în cohorta veche, fără rescrierea datelor sau a metricilor.

## Rezultatele istorice, testul deja consultat

| Model vechi, n=1728 | Accuracy | Balanced accuracy | Macro-F1 | Ordinal MAE ↓ |
|---|---:|---:|---:|---:|
| Eyes LogisticRegression selectat anterior | 0,344907 | 0,243989 | 0,216477 | 0,928241 |
| Dummy anterior | 0,498264 | 0,250000 | 0,166280 | 0,503472 |

Matricea veche de confuzie: rând = adevăr, coloană = predicție, ordine 0,1,2,3.

```text
          pred0 pred1 pred2 pred3
true0        0     2     1     0
true1       25    19    13    16
true2      131   226   134   370
true3       77   170   101   443
```

| Clasa, test istoric | Suport | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| 0 | 3 | 0,000000 | 0,000000 | 0,000000 |
| 1 | 73 | 0,045564 | 0,260274 | 0,077551 |
| 2 | 861 | 0,538153 | 0,155633 | 0,241441 |
| 3 | 791 | 0,534379 | 0,560051 | 0,546914 |

Predicțiile sunt [233,417,249,829], deci modelul nu este constant sau aproape
constant. Produce 650 predicții 0/1 pentru doar 76 etichete 0/1.
Histograma |predicție−target| este: eroare 0:596, 1:737, 2:318, 3:77.
395/1728 erori sunt de cel puțin două niveluri. Aceste rezultate sunt citite
din evaluarea veche; niciun candidat nou nu a fost evaluat pe test.

## Audit numeric, semantic și calitate

- Ordinea celor 16 caracteristici selectate coincide exact cu `feature_names_in_`.
  Cele 12 statistici oculare și cele patru acoperiri sunt aceleași în extracție
  și în model. Imputerul conține medianele train; media scalerului coincide
  cu train după imputare. Transformările sunt în pipeline și sunt fitate pe train.
- Agregatele eligibile nu au valori lipsă; niciuna dintre cele 33 de coloane
  nu are deviație standard train sub 1e-8. Absența valorilor lipsă agregate
  nu înseamnă că toate observațiile per cadru sunt disponibile sau corecte.
- `face_coverage`, `head_coverage`, `left_ear_coverage`, `right_ear_coverage`
  sunt duplicate exacte în train. Acoperirile au numai șase valori distincte
  în train, patru în validation/test; sunt semnale cu variabilitate redusă,
  nu șase măsurători independente ale calității.
- Media acoperirii faciale eligibile este 0,991608 train, 0,996434 validation,
  0,997280 test; mediana este 1 în toate. Iris stânga/dreapta: aproximativ
  0,99054/0,99031 train, 0,99558/0,99551 validation, 0,99647/0,99624 test.
  Aceasta măsoară disponibilitatea asociată la 1 Hz, nu precizia geometrică
  a irisului, verificată față de un ground truth. Filtrarea selectează clipuri
  ușor de urmărit; performanța pentru clipuri eliminate rămâne necunoscută.
- Unghiurile sunt grade camera-relative; EAR este adimensional; irisul este
  normalizat în reperul local al ochiului; vitezele sunt pe secundă, acoperirea
  în [0,1]. Agregarea folosește ferestre de 10 s și eșantionare la 1 Hz.
  Nu s-a identificat o conversie lipsă între această extracție P2 și modelul P2.
- `measurements.csv` este export per cadru, nu intrarea tabulară a acestor
  modele. Trebuie folosit `P2FeatureStream`/`FeatureWindowBuilder` cu aceeași
  proveniență, cadență, reset per fereastră și fără calibrare personală.
  `measurements.csv` nu conține pixeli și nu poate furniza embeddinguri video.
  Incompatibilitățile Mendeley descrise anterior rămân; nu convertim arbitrar
  unghiurile sau coordonatele pentru a uni cele două seturi.
- Există schimbare de distribuție: cea mai mare deplasare de medie validation,
  în unități de deviație standard train, este circa 0,350 (`left_iris_x_mean`),
  urmată de 0,337 (`right_ear_mean`) și 0,333 (`right_iris_x_std`). Proporția
  nivelului 3 diferă considerabil: 46,6% train, 31,8% validation, 45,8% test.
- Loaderul verifică lipsa duplicatelor de clip/conținut video și a suprapunerii
  participant_id între splituri. Nu există leakage demonstrat pe acești ID-uri.
  Absența metadatelor de sesiune și identitatea reală din spatele ID-urilor
  limitează verificarea; nu afirmăm independență verificată a tuturor sesiunilor.

## Sensibilitate și interpretare

Ponderile balanced train sunt [41,0547; 6,3774; 0,5114; 0,5367]. Clasa 0 are
o pondere de circa 80 ori mai mare decât clasa 2. Pe validation, eyes logistic
scaled balanced are balanced accuracy 0,40623 și MAE 0,81526; fără ponderare,
acestea devin 0,28634 și 0,55278. Intervenția susține existența compromisului
ponderării; nu demonstrează că eliminarea ponderării rezolvă problema.

RandomForest, standardizare activată/dezactivată, subset eyes/combined,
filtrare train cu acoperire ≥0,9 și regresie ordinală cumulativă au fost
antrenate în experimente noi. Tabelul complet și metricile per clasă sunt în
[raportul baseline-ului](daisee-video-baseline.md) și JSON-ul noii comparații.
Niciuna dintre cele 14 variante noi nu trece toate criteriile stabilite înaintea
evaluării; toate au MAE mai mare decât baseline-ul medianei train.

Corecții justificate: raportare pe clase și participanți, compararea obligatorie
cu baseline ordinal, tratarea explicită a calității și păstrarea excluderilor,
respectarea transformărilor ponderilor vizuale, validare externă înaintea
integrării. Nu este justificată schimbarea etichetelor, mutarea participanților,
completarea arbitrară a datelor, alegerea altui model pe testul vechi sau
afirmația că un encoder vizual va îmbunătăți sigur rezultatele.

## Conservare

Snapshotul surselor inițiale este `artifacts/stage11/source-before-stage11.zip`.
Inventarul `preserved-hashes.json` protejează sursele, testele, configurațiile,
rapoartele, pachetele Mendeley/DAiSEE, manifestele și extracția anterioară.
Scriptul `scripts/package_stage11.py` refuză pachetul dacă un hash protejat
diferă. Nu s-a făcut commit, push, merge, stash, reset sau clean. Datele și
pachetele binare noi rămân în directorul ignorat `artifacts/`.
