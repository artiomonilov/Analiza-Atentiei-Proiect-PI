# Etapa 13 — Face ROI și fine-tuning parțial MobileNetV3 Small

Raport generat la 2026-12-02T13:30:48+02:00. Două configurații ML noi, A și B, executate efectiv pe train/validation. Fără scoring pe test, GRU, modificări ale UI sau RealPredictor, push ori merge. Engagementul DAiSEE rămâne o etichetă comportamentală, fără validare ca măsurare a atenției cognitive.

## Ipoteze și control experimental

A testează dacă restrângerea intrării la fața urmărită ajută față de cadrul întreg. B testează rețeta de adaptare a ultimelor două blocuri pornind din A. Configurația, numărul de modele și criteriile au fost fixate înaintea evaluării în `configs/stage13-training.json`. Nu s-a căutat într-o grilă de modele/loss-uri.

A/B folosesc aceeași cohortă ROI, aceleași zece cadre, clase și normalizare. B diferă prin deblocarea blocurilor și prin optimizarea minibatch cu rate separate, conform cerinței; comparația estimează valoarea rețetei de fine-tuning, nu dovedește că fiecare diferență provine exclusiv din deblocarea convoluțiilor. Nu s-au adăugat augmentări, GRU sau pierderi noi.

Există o singură rulare experimentală pe configurație, seed 42. Refit-ul determinist al capului A și testul de resume verifică implementarea; nu sunt replicări statistice independente și nu demonstrează robustețe la alte seeduri.

## Date și conservare

Arhivă reutilizată: `C:\Users\artio\Downloads\DAiSEE.zip`, SHA256 `e2b4db9c11625daa4a3969a403873e2853523da10fe44b147c573f744914b4b2`. Manifest SHA256 `6b6450a5874238c71bb507bec051dc3068dd36b708648fd9b05dfea98621744a`. Checkpointul local oficial ImageNet are SHA256 `047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f`. Nu s-au descărcat date sau modele.

`source-before-stage13.zip` păstrează 212 fișiere de cod/documentație; `preserved-hashes.json` protejează 23089 fișiere anterioare, inclusiv cache-urile, modelele și bundle-urile Etapelor 11/12. Scriptul de împachetare verifică toate hashurile. Starea inițială Git este în `git-before.json`; nu au fost făcute commituri automate.

| Split | Cohortă P2 inițială | ROI eligibil | Excluse suplimentar, raportate | Participanți eligibili |
|---|---:|---:|---:|---:|
| train | 5255 | 5080 | 175 | 69 |
| validation | 1402 | 1392 | 10 | 19 |

Nu s-au mutat clipuri între splituri și nu s-au schimbat targeturile. Participanții și clipurile eligibile sunt disjuncte între train/validation și față de test conform ID-urilor anonime oficiale. Sesiunile și identitatea biometrică nu sunt verificate independent. Lista tuturor excluderilor noi este în comparison.json și în jurnalele per clip.

| Clasă | Train încercat / eligibil | Validation încercat / eligibil |
|---|---:|---:|
| 0 | 32 / 30 | 22 / 22 |
| 1 | 206 / 197 | 136 / 134 |
| 2 | 2569 / 2499 | 798 / 793 |
| 3 | 2448 / 2354 | 446 / 443 |

Mapping: 0 very low, 1 low, 2 high, 3 very high engagement; targetul aparține clipului. Se păstrează și excluderile originale CRC/timestamp/calitate ale P2, fără reparații sau înlocuiri.

## Audit vizual și contractul ROI v1

P2 reutilizează `FaceDetector` YuNet: input detector 320, score 0,8, min_face_pixels 40, margin 0,15 × max(lățime,înălțime), cu decupaj limitat la imagine. `FaceTracker` folosește IoU 0,3 și max_missed_s=1,5, resetat la fiecare clip/fereastră. Exact o față analizabilă și un singur track trebuie să existe în fiecare dintre cele zece cadre. Nu se alege fața cea mai mare, prima dintre mai multe persoane sau o altă identitate după un gol. Un singur cadru fără ROI sigur face întregul clip indisponibil, fără padding sau repetare.

Acesta este un criteriu conservator de disponibilitate. Un detector poate avea false pozitive/negative; un track IoU stabil nu este dovadă biometrică a identității. Se păstrează toate casetele și motivele pentru audit. Nu se fabrică decupaje și nu se schimbă pragurile după rezultate.

**train**: histogramă număr de fețe/cadru `{0: 1, 1: 52176, 2: 364, 3: 9}`; fără detecție 0.002%, mai multe fețe 0.710%. Statusuri cadru `{'OK': 52169, 'MULTIPLE_FACES': 373, 'TRACK_CHANGED': 7, 'NO_FACE': 1}`. Motive per clip exclus `{'MULTIPLE_FACES': 168, 'TRACK_CHANGED': 7, 'NO_FACE': 1}` (motivele se pot suprapune).

**validation**: histogramă număr de fețe/cadru `{1: 14011, 2: 9}`; fără detecție 0.000%, mai multe fețe 0.064%. Statusuri cadru `{'OK': 14008, 'MULTIPLE_FACES': 9, 'TRACK_CHANGED': 3}`. Motive per clip exclus `{'MULTIPLE_FACES': 7, 'TRACK_CHANGED': 3}` (motivele se pot suprapune).

Aspect ratio este păstrat la decupare și resize-ul ImageNet al laturii scurte la 256; abia apoi se face center-crop 224. BGR uint8 → RGB → bilinear antialias → /255 → mean [0,485;0,456;0,406], std [0,229;0,224;0,225], exact o dată. [Transformări torchvision](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.mobilenet_v3_small.html). Rezultatul reutilizabil este `PreparedSequence` float32 [10,3,224,224], timpi ordonați 0…9 s (±0,1 s), fără normalizare în model.

ID-ul concret de preprocesare: `p2-face-roi-imagenet-v1-cd20b849c754023b5e04fd1bbc6535c49b32ab15afee95a6`. Identitatea include codul P2, parametrii ROI/trackerului, assetul YuNet și transformările ImageNet; diferă de full-frame și de vechiul rgb-chw-v1. `RoiPreprocessor.prepare` primește cadre deja capturate și poate fi reutilizat de P2, fără un scheduler sau worker nou. `read_clip` este doar adaptorul offline FileSource.

Asset YuNet SHA256: `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4`; se reutilizează assetul P2 existent, fără descărcare.

Am inspectat local cadrele t=0 și t=9 din opt clipuri reprezentând clasele train/validation și imaginile normalizate efectiv introduse în MobileNet. Eșantionul determinist pe clasă verifică transformările; nu acoperă toată diversitatea participanților. Sunt vizibile iluminarea variabilă și diferența dintre ROI dreptunghiular și crop-ul central. O probă cu mai multe fețe a fost marcată indisponibilă. Exemplele sunt numai în `artifacts/stage13/local-qa/representative-roi-inputs.png`, pentru cercetarea locală autorizată. Nu sunt incluse în acest document, Git sau bundle și nu se redistribuie. Acoperirea și varianța Laplacian sunt diagnostice de disponibilitate/claritate, nu validare a expresiei sau atenției.

## Configurațiile executate

**A — frozen ROI:** backbone ImageNet înghețat/eval, embedding [10,576], mean pooling, Linear 576→4, cross-entropy neponderat, Adam 0,001, full batch, max. 100 epoci, patience 10, seed 42. Configurația capului este aceeași cu Stage12 neponderat.

**B — partial:** inițializare din cel mai bun A; se antrenează numai convoluțiile/SE din features[11:13] și clasificatorul. Prefixul features[:11], toate ponderile affine și statisticile BatchNorm rămân înghețate. Adam, backbone LR=1e-5, classifier LR=1e-4, batch 32, gradient clipping norm=1, max. 8 epoci, patience 3, seed 42, shuffle determinist seed+epoch. [Referință transfer learning PyTorch](https://docs.pytorch.org/tutorials/beginner/transfer_learning_tutorial.html).

B antrenează 349,204/929,316 parametri (37.58%). Prefixul și toate BatchNorm au fost verificate neschimbate, iar tail-ul a fost verificat schimbat efectiv.

Cache-ul float32 lossless [10,96,7,7] este exact limita stop-gradient a prefixului frozen/eval. Nu este o simulare a fine-tuningului: autograd traversează tail-ul, mean pooling și head-ul. Această optimizare este echivalentă cu prefixul recalculat cât timp prefixul, BatchNorm și preprocesarea sunt fixe; nu s-au folosit augmentări care ar invalida cache-ul. Paritatea pe clipuri reale este verificată separat.

Pentru controlul cohortei, configurația full-frame **existentă** Stage12 neponderată a fost repetată pe aceleași ID-uri train/validation ROI-eligibile, fără hiperparametri noi. Aceasta este replicarea referinței, nu o a treia configurație nouă. Se raportează separat și predicțiile originale Stage12 restrânse la validation comun și rezultatele publicate pe toate cele 1.402 clipuri.

## Metrici validation pe cohorta comună

n=1392, train n=5080. Aceeași cohortă pentru comparațiile următoare.

| Model | Accuracy | Balanced accuracy | Macro-F1 | MAE ↓ |
|---|---:|---:|---:|---:|
| Dummy comun | 0.569684 | 0.250000 | 0.181465 | 0.446121 |
| Mediană ordinală comună | 0.569684 | 0.250000 | 0.181465 | 0.446121 |
| Full-frame: configurația Stage12, train/val comun | 0.510057 | 0.259202 | 0.243243 | 0.535920 |
| Stage12 original unweighted; val comun | 0.505747 | 0.258556 | 0.242909 | 0.540948 |
| Stage12 original balanced_train_inverse_frequency; val comun | 0.233477 | 0.304575 | 0.175546 | 1.005747 |
| A_frozen | 0.471983 | 0.263665 | 0.243936 | 0.582615 |
| B_partial | 0.529454 | 0.278923 | 0.262671 | 0.518678 |

Early stopping urmărește macro-F1, balanced accuracy și MAE în ordinea preregistrată; promovarea cere simultan toate criteriile. Se cer și pragurile originale absolute macro-F1 ≥0,231364, balanced accuracy ≥0,30, MAE ≤0,396505, pe lângă comparația cu Dummy/mediană comune (+0,05/+0,05/−0,05) și suportul minim pe clase/persoane. Attrition nu poate relaxa criteriile. Niciun prag nu a fost schimbat după evaluare.

### A_frozen

Acceptare simultană: **False**. Best epoch=16; epoci executate=26.

| Clasă | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| 0 | 22 | 0.000000 | 0.000000 | 0.000000 |
| 1 | 134 | 0.000000 | 0.000000 | 0.000000 |
| 2 | 793 | 0.574866 | 0.542245 | 0.558079 |
| 3 | 443 | 0.352484 | 0.512415 | 0.417663 |

Confuzie: rânduri adevăr, coloane predicție, 0,1,2,3.

```text
    0     0    20     2
    0     0    82    52
    0     0   430   363
    0     0   216   227
```

Distribuția predicțiilor: [0, 0, 748, 644]. Brier-sum=0.595807, log-loss=1.049632, ECE top-class=0.042831. Softmax este necalibrat, fără interpretare drept certitudine cognitivă.

### B_partial

Acceptare simultană: **False**. Best epoch=5; epoci executate=8.

| Clasă | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| 0 | 22 | 0.000000 | 0.000000 | 0.000000 |
| 1 | 134 | 0.000000 | 0.000000 | 0.000000 |
| 2 | 793 | 0.599782 | 0.693569 | 0.643275 |
| 3 | 443 | 0.393684 | 0.422122 | 0.407407 |

Confuzie: rânduri adevăr, coloane predicție, 0,1,2,3.

```text
    0     0    15     7
    0     0    96    38
    0     0   550   243
    0     0   256   187
```

Distribuția predicțiilor: [0, 0, 917, 475]. Brier-sum=0.579385, log-loss=1.009872, ECE top-class=0.017063. Softmax este necalibrat, fără interpretare drept certitudine cognitivă.

### Referința originală Stage12, cohortă completă diferită

Aceste valori sunt context istoric pe n=1402 și nu substituie comparația pe cohorta comună.

| Model original | Accuracy | Balanced accuracy | Macro-F1 | MAE ↓ |
|---|---:|---:|---:|---:|
| unweighted | 0.504280 | 0.257838 | 0.242103 | 0.542796 |
| balanced_train_inverse_frequency | 0.233238 | 0.303904 | 0.175383 | 1.007133 |

Nu există metrici noi de test. Testul oficial a fost consultat anterior și nu poate fi prezentat ca o confirmare complet independentă a deciziilor curente.

## Valoare adăugată și overfitting

A − full-frame comun: Δaccuracy=-0.038075, Δbalanced=+0.004463, Δmacro-F1=+0.000692, ΔMAE=+0.046695. MAE mai mic este favorabil.

B − A: Δaccuracy=+0.057471, Δbalanced=+0.015258, Δmacro-F1=+0.018735, ΔMAE=-0.063937. MAE mai mic este favorabil.

Nu se declară un câștig general numai dintr-o metrică. Matricele arată explicit dacă se favorizează clasele dominante sau cele rare. Schimbarea cohortei este o limitare de acoperire, chiar dacă evaluarea comună este mai corectă decât compararea unor denominatori diferiți.

Recall clase rare 0/1: A=[0.0, 0.0], B=[0.0, 0.0]. Aceste valori sunt analizate separat de câștigurile pe clasele dominante.

| B epoch | Train CE în timpul actualizărilor | Validation CE | Val macro-F1 | Val MAE | Wall s | CPU s cumulativ |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 0.851603 | 1.047460 | 0.253696 | 0.548132 | 235.42 | 428.55 |
| 2 | 0.833506 | 1.038977 | 0.249734 | 0.602730 | 244.00 | 852.30 |
| 3 | 0.824263 | 1.017569 | 0.260983 | 0.521552 | 232.83 | 1243.56 |
| 4 | 0.816055 | 1.010916 | 0.247182 | 0.494971 | 204.91 | 1634.84 |
| 5 | 0.810805 | 1.009872 | 0.262671 | 0.518678 | 261.49 | 2054.27 |
| 6 | 0.805032 | 1.000553 | 0.234461 | 0.464799 | 229.95 | 2470.48 |
| 7 | 0.801064 | 1.008069 | 0.258058 | 0.509339 | 227.76 | 2881.91 |
| 8 | 0.797389 | 1.007380 | 0.243386 | 0.495690 | 219.47 | 3281.72 |

Epoci B care îndeplinesc simultan criteriile: `[]`. Lista este descriptivă și nu modifică regula de selecție a checkpointului după observarea rezultatelor.


B s-a oprit prin `early_stopping`. CE validation la best=1.009872, la ultima epocă=1.007380; macro-F1 best=0.262671, ultima=0.243386. Istoricul complet A/B păstrează și train loss. Train CE este media pierderilor în timpul actualizărilor, iar val CE este calculat după epocă; nu sunt două evaluări simultane ale unui model identic. O scădere train cu degradare validation este compatibilă cu supraînvățare, nu o demonstrație a unei cauze unice.

CE validation final nu este mai mare decât la checkpointul ales; această rulare nu arată o creștere susținută a pierderii validation care să demonstreze supraînvățare severă. Macro-F1 oscilează, iar decalajul train/validation și degradarea față de best rămân limitări.

## Hardware, buget și verificări

Python 3.13.2, torch 2.15.0+cpu, torchvision 0.29.2, CPU AMD64 Family 23 Model 160 Stepping 0, AuthenticAMD, 8 procesoare logice, CUDA indisponibil, RAM total 13.83 GiB, disponibil la antrenare 3.53 GiB. Se reutilizează venv-ul dedicat `.venv-stage12`; mediul desktop nu a fost modificat.

| Cache | Wall s | NPZ MiB |
|---|---:|---:|
| train | 1833.54 | 953.80 |
| validation | 439.45 | 261.30 |

A fit=0.784 s; B CPU=3306.92 s, B wall în această rulare=1869.16 s. B: două fire, batch32, buget 90 minute CPU, maximum opt epoci, verificat la limitele epocilor. Pauzele mașinii pot crește wall time fără să consume buget CPU. Nu s-a măsurat vârful RAM al tuturor proceselor.

Checkpointuri imuabile per epocă, cu optimizer, RNG, identitatea datelor și istoric; fișierele sunt publicate numai după scrierea completă. Resume refuză un protocol sau date schimbate. Cel mai bun checkpoint B a fost verificat identic cu pachetul exportat; A a fost refitat determinist cu head identic. Toți parametrii frozen și BatchNorm au fost verificați neschimbați.

| Clip validation | Model | ROI preprocessing s | Model s |
|---|---|---:|---:|
| 4000221001 | A_frozen | 0.5146 | 0.3227 |
| 4000221001 | B_partial | 0.5146 | 0.1136 |
| 4000221002 | A_frozen | 0.3430 | 0.1261 |
| 4000221002 | B_partial | 0.3430 | 0.1154 |
| 4000221006 | A_frozen | 0.2490 | 0.1115 |
| 4000221006 | B_partial | 0.2490 | 0.1087 |

Sunt probe CPU pe fișier local, fără încărcarea modelului sau citirea ZIP, nu un benchmark de producție. Paritatea cache/direct pentru probabilități și clase a trecut pe aceste clipuri. Logurile `tests-integrated.log` și `tests-trained-native.log` consemnează verificările efectiv rulate. Testele istorice `tests/test_*.py` nu sunt raportate ca executate.

`tests-integrated.log`: **392 passed, 11 skipped in 544.78s (0:09:04)**.

`tests-trained-native.log`: **9 passed, 1 warning in 16.09s**.

## Compatibilitate, GRU și validare independentă

ROI apropie intrarea de primitivele faciale P2, însă contractul complet rămâne diferit de RealPredictor: ImageNet bilinear/center-crop, ID și proveniență noi, zece cadre/10 s, selecție conservatoare a unei fețe și formatul state_dict/manifest `daisee-roi-mean-v1`. RealPredictor refuză efectiv pachetele A/B; nu a fost modificat. `RoiPredictor` este adaptorul P1 separat, fără video IO, numai offline; invalid input nu produce niveluri, model absent înseamnă MODEL_UNAVAILABLE, iar live=True întoarce LIVE_DISABLED.

Exportul geometric per cadru `measurements.csv` nu poate înlocui pixelii celor zece cadre ROI. Exporturile, contractele comune și widgeturile aplicației au rămas neatinse.

Cadrele cu mai multe fețe nu sunt acceptate de acest contract. Reutilizarea lui într-un stream cu mai multe persoane nu este demonstrată de antrenarea DAiSEE. O fereastră P2 live trebuie să respecte exact eșantionarea, resetul trackerului, disponibilitatea și proveniența; nu se pot redenumi arbitrar crop-uri deja normalizate sau reface normalizarea.

Varianta aleasă pentru inspecție offline este **B_partial**, acceptare simultană pe validation: **False**. Nu este un model promovat sau aprobat pentru UI.

Criteriile nu sunt îndeplinite: promovarea se oprește, iar un GRU nu este justificat ca pas automat. Întâi trebuie investigate erorile pe clase, disponibilitatea ROI și generalizarea, fără a căuta configurații noi pe testul deja consultat.

Înainte de orice pilot: model/protocol înghețate, lot autorizat suplimentar cu participanți și sesiuni noi, etichetare independentă, suport suficient pentru toate clasele, metrici și intervale pe participanți, evaluarea abstention/coverage și a hardware-ului țintă. Integrarea ar necesita contract P2/P1 comun versionat și teste de paritate, source/run/track/epoch prin unicul worker AI existent și aprobare explicită pentru UI. Nu se afirmă generalizare cognitivă sau validare finală din acest validation.

## Pachet, reproducere și propunere de commituri locale

Bundle: `artifacts/stage13/daisee-face-roi-finetuning-1.0.0.zip`. Conține A/B, manifestele și hashurile, comparațiile, istoricul, codul, testele și dovezile de paritate; fără imagini ale participanților, videoclipuri sau matricele cache-ului. Acestea din urmă rămân local în directorul ignorat artifacts. Rapoartele și rezultatele vechi nu sunt suprascrise.

```powershell
$env:PYTHONPATH=(Join-Path $PWD 'src')
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$py='.venv-stage12/Scripts/python.exe'
$weights='artifacts/pretrained/mobilenet_v3_small-047dcff4.pth'
& $py -m audience_analysis.video.stage13_cache artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv C:/Users/artio/Downloads/DAiSEE.zip $weights configs/stage13-training.json --split train --workers 4 --out artifacts/stage13/roi-train-v1
& $py -m audience_analysis.video.stage13_cache artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv C:/Users/artio/Downloads/DAiSEE.zip $weights configs/stage13-training.json --split validation --workers 4 --out artifacts/stage13/roi-validation-v1
& $py -m audience_analysis.ai.stage13_training artifacts/stage13/roi-train-v1 artifacts/stage13/roi-validation-v1 artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv $weights configs/stage13-training.json configs/stage11-acceptance.json artifacts/stage12 --out artifacts/stage13/models-reproduction-NEW
```

Nu au fost făcute commituri automate. Propunere pentru revizuire locală: (1) codul P1/P2, configurația, pipeline-urile și testele ROI/fine-tuning; (2) raportul și documentarea limitelor. Datele, QA și ponderile mari nu intră în commituri. Nu s-a executat push sau merge.
