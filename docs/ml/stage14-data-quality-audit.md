# Etapa 14 — audit DAiSEE și conservarea experimentelor

Audit local: 2 decembrie 2026, branch `codex/video-engagement-ml`, bază
`a1baaeca92aa83715b806a1a5e013d7d634ea161`. Fără antrenare, inferență nouă,
modificarea etichetelor, scoring nou pe test sau activare în UI.

**Concluzie:** exemplele 0/1 există, dar A/B nu le prezic; dezechilibrul și
concentrarea pe puțini participanți sunt demonstrate. Pierderile ROI nu explică
singure eșecul. Nu putem identifica din aceste rezultate o cauză unică și nici
declara etichetele greșite. Datele și validarea actuale nu justifică promovarea
unui model sau trecerea imediată la GRU. [Decizia de cercetare](stage14-research-decision.md).

## 1. Working tree, dependențe și conservare

La început: index gol, 228 fișiere urmărite, zero modificări ale fișierelor
urmărite și exact 15 fișiere neurmărite din Etapa 13. Nu exista altă modificare
P1/P2/P3 necomisă în acest worktree. Lista exactă, inclusiv fișierele adăugate
în acest audit, este în [planul celor două commituri](stage14-commit-plan.md).

| Dependență prezentă în HEAD | Ultimul commit relevant verificat |
|---|---|
| Mendeley tabular, DAiSEE geometric | `8504c95` |
| `contracts.py`, P2 workers, P3 main_window, pyproject | `8504c95` |
| Stage11 analysis și Stage12 training/cache | `a1baaec` |
| ROI și fine-tuning Stage13 | Numai în working tree inițial; intră în grupul A |

HEAD singur nu reproduce Etapa 13 până la includerea grupului A. Toate
dependențele locale ale experimentelor sunt prezente în working tree:
91 module Python de pachet, fără import intern static nerezolvat. Verificarea
AST nu dovedește importurile dinamice ori funcționarea tuturor căilor legacy.
`PyQt5` și `matplotlib` apar în căi legacy, nu în lanțul Stage13; nu declarăm
întregul proiect instalabil prin mediul ML dedicat.

Importurile celor patru module noi Stage13, torch, torchvision, OpenCV,
scikit-learn și pandas reușesc în `.venv-stage12`, fără construire/inferență
de model. `pip check`: fără cerințe rupte. Mediul aplicației nu a fost modificat.
Dependențele experimentelor sunt declarate prin extra-urile `ml`, `video`,
`tabular`; pentru repetare se păstrează și requirements/proveniența exacte din
`artifacts/stage12/`, nu numai intervalele largi din pyproject. Un checkout
nu include automat mediul, datele autorizate sau ponderile.

Cele 15 fișiere inițiale Stage13 sunt identice byte cu sursele din manifestul
bundle-ului Stage13; SHA256 al bundle-ului corespunde sidecarului. Snapshotul
`artifacts/stage14/source-before-stage14.zip` păstrează aceste fișiere și README
inițial; `initial-state.json` păstrează hashuri și starea Git. Cache-urile ROI
și full-frame utilizate în diagnosticul descriptiv au fost verificate integral
față de hashul fiecărui NPZ din manifest. Nu s-au rescris artefacte anterioare.
Nu pretindem reverificarea tuturor celor 23.089 hashuri istorice Stage13 în
această etapă; verificarea completă anterioară rămâne în bundle.

**Risc de checkout corectat fără schimbarea algoritmilor:** `core.autocrlf=true`
și hashurile pe bytes făceau sursele LF vulnerabile la conversia CRLF într-un
checkout nou. `.gitattributes` fixează terminatorii pentru 30 de fișiere:
surse/configurații implicate în identitatea experimentelor, fișierele Stage13
și utilitarul/testele auditului. Patru module P2 și raportul Stage13 își
păstrează CRLF; celelalte păstrează LF. Nu se recalculează versiuni de model
și nu se normalizează retroactiv codul. Proba de checkout din index verifică
identitatea surselor și ID-ul ROI, fără încărcarea ponderilor.

### Separarea surselor de artefacte

Codul, testele, configurațiile și rapoartele agregate intră în grupurile A/B.
Datele brute, NPZ, CSV-uri de participanți, cropuri/QA, checkpointuri, bundle-uri,
loguri, venv/cache și exporturile aplicației rămân excluse prin `.gitignore`.
Inventarul tuturor fișierelor ignorate este agregat în auditul Git local; la
inventariere, `artifacts/` avea 46.772 fișiere / 2.259.076.266 bytes și
`.venv-stage12/` 26.676 fișiere / 1.003.914.254 bytes. Acestea sunt snapshoturi,
nu dimensiuni contractuale, și cresc cu raportarea Stage14.

Singurii candidați date/binare deja urmăriți sunt `configs/manifest.example.csv`
(242 bytes, exemplu de contract) și detectorul P2 YuNet ONNX (232.589 bytes,
asset existent cu licență). Nu sunt date DAiSEE sau ponderi MobileNet noi.
Nu se elimină assetul necesar preprocesării. Niciun checkpoint, imagine,
clip, feature CSV real sau cache nu este propus pentru staging.

## 2. Proveniența și corespondența etichetelor

Sursa reutilizată este **externă repository-ului**:
`C:\Users\artio\Downloads\DAiSEE.zip`.

| Intrare | SHA256 verificat / proveniență |
|---|---|
| Arhiva DAiSEE | `e2b4db9c11625daa4a3969a403873e2853523da10fe44b147c573f744914b4b2` — hash complet verificat anterior |
| `artifacts/daisee/manifest.json` | `6b6450a5874238c71bb507bec051dc3068dd36b708648fd9b05dfea98621744a` |
| P2 `features.csv` | `e0778fff457a7d459b70f00afa25c74d41b7e06de1f8d39bf5fe848c4f14725b` |
| Checkpoint oficial local | `047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f` — proveniență Stage12/13 |
| Bundle Stage13 | `a6e673c5e9f57ab65f07129007c235914425e68d63b388b2a33c324b4f21d195` — reverificat |

Stage14 verifică directorul central ZIP, mărimea/CRC declarate pentru fiecare
clip, cele patru SHA256 ale CSV-urilor și listele oficiale de clipuri.
Nu recitește cei 15 GB pentru un nou SHA complet și nu rulează CRC/decode pe
toate videoclipurile; metadatele ZIP nu demonstrează integritatea payloadului.

Sunt 9.068 videoclipuri, 113 ID-uri anonime de directoare: train 70,
validation 22, test 21. README-ul arhivei definește directorul ca persoană,
nu sesiune. Publicația descrie 112 utilizatori; diferența față de cele 113
directoare locale rămâne nerezolvată, fără deduplicare biometrică sau fuziuni.

Există 8.571 clipuri cu etichete în CSV-ul splitului și 497 fără asemenea
etichetă. Aceste 497 sunt excluse, fără a le numi automat corupte.
`AllLabels.csv` are 8.925 ID-uri: 61 ID-uri din splituri lipsesc din AllLabels,
415 sunt numai în AllLabels; pe intersecție există **zero conflicte** între
cele patru etichete. Nu se completează spliturile din AllLabels.

Asocierea este unică pe stem exact, verificată cu splitul, directorul persoanei,
directorul clipului și membrul ZIP. În fișierele locale sunt 7.919 potriviri
`.avi→.avi` și 652 `.mp4→.mp4`, fără alias de extensie efectiv folosit.
Parserul poate accepta aceeași identitate unică cu altă extensie; aceasta este
o capabilitate, nu un defect observat aici. Zero ID-uri duplicate sau ținte
invalide; toate rândurile P2 și ROI păstrează persoana/splitul/engagementul.

Ținta este **Engagement la nivel de clip**, 0 very low, 1 low, 2 high,
3 very high. Boredom, Confusion și Frustration sunt coloane distincte și nu
înlocuiesc această țintă. Eticheta clipului nu este adnotare independentă
pentru fiecare cadru, clipire sau poziție a capului.

### Protocolul de adnotare și ce nu poate fi verificat local

[Publicația DAiSEE, versiunea 7, III-B–D](https://arxiv.org/html/1609.01885v7)
descrie zece voturi inițiale/clip, un subset expert de 1.157 clipuri și
filtrarea adnotatorilor prin Cohen κ ponderat față de experți, prag 0,5.
După filtrare se păstrează clipuri cu minimum patru voturi; agregarea folosește
Dawid–Skene. Autorii raportează 70% potrivire cu referința expertă și, separat,
84/100 clipuri acceptate de majoritatea unui mic studiu cu utilizatori.
Aceste rezultate nu reprezintă acordul recalculat pentru cohorta noastră și
nu sunt coeficienți globali κ ai spliturilor locale. Publicația folosește și
notația ordinală 1–4 în explicație; CSV-urile efective și modelele folosesc 0–3.

Arhiva locală are numai CSV-uri agregate, README, liste de split/gen și două
scripturi auxiliare; nu are voturi individuale, ID-uri de adnotatori, număr de
voturi/clip sau marcaje expert/gold. Deși publicația anunță și adnotări
individuale, acestea nu se află în această copie. **Nu putem calcula local
κ/α, entropia voturilor, ambiguitatea per clip/clasă sau verifica exact
execuția agregării.** Nu deducem o rată locală de etichete greșite din scorurile
modelelor. Pentru completare ar ajuta voturile și provenance de la deținători,
obținute separat cu autorizare; nu au fost solicitate/descărcate automat.

## 3. Distribuția claselor și suportul independent

| Cohortă | Split | n | Persoane | 0 | 1 | 2 | 3 |
|---|---|---:|---:|---:|---:|---:|---:|
| Etichete oficiale | train | 5358 | 69 | 34 | 213 | 2617 | 2494 |
| Etichete oficiale | validation | 1429 | 19 | 23 | 143 | 813 | 450 |
| Etichete oficiale | test | 1784 | 21 | 4 | 84 | 882 | 814 |
| P2 eligibil | train | 5255 | 69 | 32 | 206 | 2569 | 2448 |
| P2 eligibil | validation | 1402 | 19 | 22 | 136 | 798 | 446 |
| P2 eligibil | test | 1728 | 21 | 3 | 73 | 861 | 791 |
| ROI eligibil | train | 5080 | 69 | 30 | 197 | 2499 | 2354 |
| ROI eligibil | validation | 1392 | 19 | 22 | 134 | 793 | 443 |

**ROI test: neîncercat**, fără disponibilitate sau distribuție ROI estimată.
Train ROI: clasa 0 are 0,591%, clasa 1 are 3,878%; clasele 2/3 au împreună
95,531%. Cele 30 clipuri din clasa 0 provin din 15 persoane, maximum 7
(23,33%) de la una singură. În validation ROI, clasa 0 are 22 clipuri din
10 persoane, maximum 6 (27,27%) de la una; clasa 1 are 134 din 18 persoane,
maximum 21 (15,67%) de la una. Numărul de clipuri nu este numărul de observații
independente. În testul istoric P2 sunt doar trei clipuri clasa 0 din trei
persoane, insuficiente pentru o estimare stabilă a recall-ului acestei clase.

## 4. Disponibilitate și pierderi ROI

Filtrul P2 inițial elimină 186 clipuri etichetate: train 103, validation 27,
test 56. Motivele sunt TRACK_CHANGED 102, INSUFFICIENT_DATA 37, NO_FACE 15,
EXTRACTION_ERROR 32. Ultimele includ un CRC defect train și 31 erori timestamp
test, documentate anterior. Nu se modifică samplerul/testul pentru a le
recupera în această etapă.

ROI Stage13 cere exact o față suficient de mare și același track în toate cele
zece cadre reale 0…9 s; fără padding, schimbarea persoanei sau alegerea celei
mai mari fețe. Orice indisponibilitate respinge clipul. Detectorul poate avea
false pozitive/negative; stabilitatea IoU nu dovedește identitatea biometrică.

| Split/clasă | P2 încercat | ROI eligibil | Pierdut | Acoperire din P2 | Acoperire din etichetele oficiale |
|---|---:|---:|---:|---:|---:|
| train 0 | 32 | 30 | 2 | 93,75% | 88,24% |
| train 1 | 206 | 197 | 9 | 95,63% | 92,49% |
| train 2 | 2569 | 2499 | 70 | 97,28% | 95,49% |
| train 3 | 2448 | 2354 | 94 | 96,16% | 94,39% |
| validation 0 | 22 | 22 | 0 | 100,00% | 95,65% |
| validation 1 | 136 | 134 | 2 | 98,53% | 93,71% |
| validation 2 | 798 | 793 | 5 | 99,37% | 97,54% |
| validation 3 | 446 | 443 | 3 | 99,33% | 98,44% |

Total suplimentar pierdut: train 175/5255 (3,33%), validation 10/1402 (0,71%).
Acoperire din toate etichetele oficiale: 94,81% train și 97,41% validation.
Motive ROI per clip, cu suprapuneri: train MULTIPLE_FACES 168, TRACK_CHANGED 7,
NO_FACE 1; validation MULTIPLE_FACES 7 și TRACK_CHANGED 3. Acestea sunt
**ROI indisponibil**, separat de clipurile fără etichete și excluderile P2.
Nu sunt doar „fețe nedetectate”: domină ambiguitatea mai multor detecții.

Toate cele 69/19 persoane P2 rămân reprezentate. Acoperirea pe participant
variază între **58,54–100% train** și **97,65–100% validation**. Cele mai mici
trei acoperiri train sunt 24/41, 36/52 și 79/110. Prin urmare, retenția globală
ridicată ascunde bias de disponibilitate pe persoane. Detaliile pentru toate
cele 88 persoane și fiecare clasă sunt în CSV-uri locale, nu publicate în Git.
CSV-ul per persoană/clasă include combinațiile cu suport; absența unei clase
pentru o persoană nu este interpretată ca acoperire zero.

Pierderea a numai două exemple validation din clasa 1 și zero din clasa 0
după filtrul P2 nu poate explica dispariția tuturor predicțiilor 0/1.
Nu există predicții ROI pentru clipurile respinse: performanța lor este
necunoscută și nu se impută. Metricile A/B sunt condiționate de eligibilitate.
Comparațiile full-frame/ROI trebuie făcute pe cohorta comună, fără a afirma
că modelul acoperă toate persoanele/situațiile din aplicație.

## 5. Confuzie, bias și separabilitate

Metrici istorice verificate din JSON, validation comun n=1392:

| Model | Accuracy | Balanced accuracy | Macro-F1 | MAE ↓ |
|---|---:|---:|---:|---:|
| Dummy / mediană ordinală, nivel 2 | 0,569684 | 0,250000 | 0,181465 | 0,446121 |
| Full-frame Stage12 refit pe train/val comun | 0,510057 | 0,259202 | 0,243243 | 0,535920 |
| A frozen ROI | 0,471983 | 0,263665 | 0,243936 | 0,582615 |
| B partial fine-tuning ROI | 0,529454 | 0,278923 | 0,262671 | 0,518678 |
| Stage12 ponderat, predicții existente restrânse la val comun | 0,233477 | 0,304575 | 0,175546 | 1,005747 |

Ultima variantă păstrează train-ul original Stage12; nu este refit pe train
comun. Nu atribuim diferența exclusiv ponderării. Matrice: rânduri adevăr,
coloane predicție 0,1,2,3, toate pe același validation comun:

```text
Dummy / mediană      Full-frame comun     A frozen            B partial
0   0   22    0      0  0   15    7       0  0   20    2      0  0   15    7
0   0  134    0      0  0   99   35       0  0   82   52      0  0   96   38
0   0  793    0      0  0  568  225       0  0  430  363      0  0  550  243
0   0  443    0      0  0  301  142       0  0  216  227      0  0  256  187

Stage12 ponderat, val comun
 2   17    0    3
 6   79    3   46
54  355   13  371
42  143   27  231
```

Clasele rare pot fi prezise în această familie de pipeline-uri. Modelul
geometric anterior eyes/logistic, validation P2 n=1402, are matricea
`[[10,4,2,6],[20,44,28,44],[62,164,207,365],[35,74,75,262]]`, recall 0=45,45%,
1=32,35%, dar accuracy 37,30% și MAE 0,815264. Pe testul deja consultat,
accuracy 34,49%, macro-F1 0,216477, MAE 0,928241; matricea istorică este
`[[0,2,1,0],[25,19,13,16],[131,226,134,370],[77,170,101,443]]`.
Nu este un model acceptat și aceste date nu constituie un test nou Stage14.

### Probabilități salvate, fără inferență nouă

IDs și etichetele celor două NPZ de validation corespund exact cohortei ROI;
argmax-ul probabilităților reproduce matricele publicate. Distribuțiile sunt
A `[0,0,748,644]`, B `[0,0,917,475]`. Nu este o simplă rotunjire în raport.

| Model / clasă adevărată | n | Media probabilității clasei adevărate | Clasa adevărată în top 2 |
|---|---:|---:|---:|
| A / 0 | 22 | 0,026323 | 0 |
| A / 1 | 134 | 0,039020 | 0 |
| B / 0 | 22 | 0,005805 | 0 |
| B / 1 | 134 | 0,056761 | 0 |

Aceste probabilități sunt necalibrate. B îmbunătățește unele metrici față de A,
dar continuă să favorizeze clasele 2/3 și nu depășește simultan baseline-urile.

### Caracteristicile existente și preprocesarea

Am citit numai embeddingurile deja calculate: mean pe 10×576 float32,
toate finite, timpii 0…9 s în toleranța de 0,1 s. Pe train comun,
scatter între clase / scatter în clase este 0,004733 ROI și 0,007111 full-frame.
Distanțele dintre centroizi împărțite la RMS-ul dispersiei interne sunt
0,110–0,312 ROI și 0,154–0,275 full-frame. Pe validation sunt 0,149–0,453 ROI
și 0,162–0,569 full-frame. Sunt statistici descriptive în coordonatele brute
ImageNet; nu s-au antrenat clasificatori, scaleri, PCA sau clustere.

Centroizii apropiați comparativ cu dispersia sunt compatibili cu semnal slab
al acestor reprezentări pentru target. Nu demonstrează inseparabilitate
neliniară, lipsa informației temporale ori etichete incorecte. Estimările
claselor rare sunt instabile și dependente de participanți. Nu am extras noi
embeddinguri B; diagnosticul geometric al reprezentării B rămâne necunoscut.

Codul și verificarea istorică Stage13 păstrează cropul P2, BGR→RGB, resize
bilinear antialias al laturii scurte 256, center crop 224, /255 și normalizarea
ImageNet o singură dată. Cele două cache-uri au aceleași surse/checkpointuri.
Verificarea anterioară arată paritate cached/direct pe trei clipuri validation,
prefix și toate BatchNorm neschimbate, tail B modificat. Aceste verificări
nu au fost rerulate deoarece unele utilitare fac refit. Cele trei clipuri
nu sunt o validare reprezentativă a tuturor claselor; QA vizual anterior
acoperă numai opt clipuri. Nu avem un bug demonstrat de unități/RGB sau un
mapping greșit care să explice singur eșecul; nu excludem toate erorile subtile.

| Ipoteză | Evidență și verdict |
|---|---|
| Nu există exemple 0/1 | Respinsă: 30/197 train și 22/134 val ROI |
| ROI a eliminat clasele rare | Respinsă ca explicație suficientă; pierderi mici val, dar bias de disponibilitate demonstrat |
| Bias al regulii învățate și al loss-ului | Predicții numai 2/3 demonstrate; CE neponderat și prior dezechilibrat sunt explicații plauzibile, cauzalitate neizolată |
| Caracteristici slab separatoare | Susținut descriptiv pentru embeddingurile frozen; nu dovadă de imposibilitate |
| Etichete ambigue/greșite | Posibil, necuantificabil fără voturi/re-adnotare independentă |
| Preprocesare defectă | Nu există defect demonstrat în controalele existente; audit vizual și paritate au acoperire limitată |
| GRU ar remedia problema | Nedemonstrat; ordinea temporală relevantă și etichetele trebuie verificate înainte |

## 6. Integritatea evaluării și utilizarea validation/test

Zero suprapuneri de ID-uri anonime între train/validation/test, inclusiv
clipurile fără etichete. Zero duplicate exacte de conținut în 8.539 hashuri
video disponibile din extragerea P2. Cele 32 erori fără hash nu sunt acoperite;
nu s-au căutat near-duplicate, identități biometrice sau înregistrări sursă
împărțite sub ID-uri diferite. Toate `session_id` sunt necunoscute. Un ID de
clip numeric nu este tratat drept sesiune documentată. Independența sesiunilor
și a identităților reale rămâne o limitare, nu o proprietate demonstrată.

| Etapă / artefacte existente | Rolul validation | Test consultat |
|---|---|---|
| 9, Mendeley `tabular-v3-1.0.0` | 16 comparații A/B/C/D × patru modele; selecție numai A/B/C; D proxy neeligibil. Candidatul sigmoid cu 3 folduri în train respins după Brier validation | Toate comparațiile au `test_exploratory`; selecția a fost scrisă înainte de test. Splitul nu garantează persoane independente |
| 10, DAiSEE `engagement-model-v1` | 16 comparații: head/eyes/combined/temporal × Dummy/logistic/RF/HGB; ranking 12 candidați non-Dummy, ales eyes/logistic | **Da**, metrici test pentru toate cele 16 comparații, selected_test, bootstrap și scenarii de missingness; și replay ulterior |
| 11, geometry-train-validation și v2 | 14 configurații noi / 18 fit-uri de estimatori, plus două constante și modelul precedent înghețat; 17 rânduri. v1 și v2 raportate identice numeric; repetarea nu este confirmare independentă | Fără scoring nou; diagnoza citește rezultatele test vechi și probele tehnice timestamp |
| 11, reprezentări video | Oprire din lipsa checkpointului/torchvision atunci; fără antrenare video reală | Nu există evaluare video nouă |
| 12, mean-models-v1 | Două head-uri frozen; selecție epocă prin macro-F1/balanced/MAE și early stopping, epoci best 7/12 din 17/22 executate | Fără extragere sau scoring test nou |
| 13, models-v1 | A: best 16/26; B: best 5/8; referință full-frame refit pe cohortă comună best 7/17. Alegere offline B și comparații pe validation reutilizat | Fără extragere ROI/scoring test; istoricul test cunoscut |
| 14 | Descriere a acelorași date/predicții; nicio selecție/antrenare de model nou | Numai metadate/etichete și JSON cu metrici istorice; fără predicții noi |

Acesta este inventarul experimentelor reale pentru care există artefacte în
worktree, nu o afirmație despre rulări șterse ori externe necunoscute.
Testele sintetice și refit-urile de verificare sunt verificări software,
nu experimente independente. Mendeley are `metrics-independent.json` explicit
`not_performed`, fără metrici independente.

Validation este disjunct pe ID-uri de train, dar a devenit un **set de
dezvoltare reutilizat**, prin alegerea modelelor, epocilor și direcțiilor de
cercetare. Un singur seed, multe clipuri corelate și comparații adaptive nu
permit concluzii ferme de generalizare. Accuracy dominată de clasele 2/3 și
ECE agregat mic nu repară recall-ul zero 0/1. Nu avem CIs independente pentru
câștigul B−A sau replicări pe participanți noi.

Criteriile Stage11/12/13 rămân neschimbate: câștig macro-F1 ≥0,05 și balanced
accuracy ≥0,05 peste majoritate, reducere MAE ≥0,05 față de mediana din train,
suport minim și aceleași praguri absolute originale. Pentru B, balanced
0,278923 <0,30 și MAE 0,518678 >0,396505. Niciun model nu trece toate porțile.
Nu introducem retroactiv un prag de recall 0/1 ca să rescriem verdictul;
un asemenea prag trebuie preregistrat pentru un protocol viitor.

Testul oficial, consultat anterior pentru multe variante, **nu este o
confirmare neatinsă** pentru o decizie viitoare. Repetarea evaluării lui
verifică reproductibilitatea, fără a restabili independența. Protocolul
pentru persoane/înregistrări noi este în raportul de decizie.

## 7. Compatibilitatea cu aplicația

`RealPredictor` nu poate folosi direct A/B: formatul `daisee-roi-mean-v1`,
cheile state_dict și ID-ul de preprocesare diferă de pachetul P1 existent.
Inputul necesar este secvență ROI RGB normalizată ImageNet `[10,3,224,224]`,
cu selecție unică a feței și zece timpi valizi, nu secvența live existentă
`rgb-chw-v1`. P2 are primitivele de crop/tracking, dar politica offline
single-face/1 Hz/10 s nu este automat contractul aplicației multi-sursă.
Este nevoie de adaptor P2 versionat, paritate numerică pe cadre reale,
gestionarea indisponibilității și a source/run/track/time, fără worker/scheduler
nou în UI, plus validare externă și autorizare separată de integrare.

Exportul local `../results/pdf/S01/864f4fd406724ef78d7186fd3644c9fc/measurements.csv`
a fost recitit: 791 rânduri și SHA256
`b736a2d1111ba6d5057a99ee0ea465832d36c938d200f9cfa0e145a4006dd36a`, identic cu
auditul anterior. Conține geometrie/timpi/disponibilitate/context, fără pixeli
ROI sau embeddingurile modelului. Nu poate fi introdus în MobileNet.
Pentru Mendeley rămân incompatibilitățile documentate în
[compatibility.md](compatibility.md): unghiuri în grade versus unități V3
nedocumentate, iris local versus coordonate de imagine, lipsa mâinilor,
telefonului, privirii calibrate și a altor caracteristici. Nu se inventează
canale, nu se completează structural cu zero și nu se aplică o conversie
grade→V3 presupusă. Cele trei familii ML rămân separate.

Nicio predicție nu este activată în UI; nici nivelurile DAiSEE, nici indicii
geometrici nu sunt măsurători validate ale atenției cognitive.

## 8. Reproducerea auditului și verificări

Din rădăcina worktree-ului, folosind numai datele autorizate deja locale:

```powershell
$env:PYTHONPATH=(Join-Path $PWD 'src')
& .venv-stage12/Scripts/python.exe scripts/audit_stage14.py --archive C:/Users/artio/Downloads/DAiSEE.zip --out artifacts/stage14/audit-NEW
& .venv-stage12/Scripts/python.exe -m pytest -q -o addopts='' tests/video/test_stage14_audit.py --basetemp=artifacts/stage14/pytest-NEW
```

Utilitarul scrie numai sub `artifacts/stage14`, verifică hashurile cache-urilor
și descrie embeddinguri/predicții existente. Nu încarcă checkpointuri, nu
decodează clipuri, nu antrenează și nu face inferență. `--skip-features` omite
doar diagnosticul embeddingurilor, nu îl înlocuiește cu valori estimate.

Ieșiri finale locale în `artifacts/stage14/audit-final/` (rulările intermediare
din `audit-v1/` sunt de asemenea păstrate):

- `audit.json`: proveniență, verificări, distribuții, probabilități și scatter.
- `class-distribution.csv`, `class-participant-support.csv`.
- `roi-by-participant.csv`, `roi-by-participant-class.csv`: 88 persoane.
- `roi-unavailable.csv`: toate cele 185 excluderi ROI suplimentare.
- `p2-excluded.csv`: cele 186 excluderi anterioare, separat.
- `historical-metrics.json`: matrice și metrici existente, fără scoring nou.
- `git-inventory.json`: surse, importuri, candidați binari și fișiere ignorate.

Stage14: **6 teste de audit trecute**, fără antrenare. Un avertisment
`Unknown config option: qt_api` apare deoarece mediul ML nu include pluginul
pytest-qt; aceste teste nu folosesc Qt. Importurile ML și `pip check` trec.
Nu s-a executat suita implicită, deoarece include teste care optimizează
modele sintetice, și nu s-au rerulat testele istorice `tests/test_*.py`.
Cifrele de teste Stage13 din raportul anterior rămân rezultate istorice.

Commiturile locale așteaptă aprobarea utilizatorului, conform fazei 1.
Nu s-au executat merge, push sau operații destructive Git.
