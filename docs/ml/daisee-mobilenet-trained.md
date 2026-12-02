# Etapa 12: MobileNetV3 Small + mean pooling antrenat pe DAiSEE

Experiment local real, început la 1 decembrie 2026, raport generat la 2026-12-02 (Europe/Bucharest), branch `codex/video-engagement-ml`. Backbone-ul ImageNet este înghețat; două capete liniare au fost antrenate efectiv pe embeddingurile DAiSEE. Nu s-a făcut fine-tuning al backbone-ului. Nu există rulare GRU sau activare UI. Engagementul DAiSEE nu este o măsurare validată a atenției cognitive.

## Date și conservare

Arhiva reutilizată este `C:\Users\artio\Downloads\DAiSEE.zip`, 15,325,839,041 octeți; SHA256 `e2b4db9c11625daa4a3969a403873e2853523da10fe44b147c573f744914b4b2`. Nu s-a descărcat sau copiat integral datasetul în repository. Manifestul și etichetele oficiale de split sunt cele din Etapele 10/11, fără resplit sau completare din AllLabels.

Manifest SHA256: `6b6450a5874238c71bb507bec051dc3068dd36b708648fd9b05dfea98621744a`. Cohorta P2 SHA256: `e0778fff457a7d459b70f00afa25c74d41b7e06de1f8d39bf5fe848c4f14725b`. Snapshotul `source-before-stage12.zip` păstrează 201 fișiere sursă/config/test/documentație; inventarul protejează 9040 fișiere anterioare, inclusiv Stage11 și pachetele vechi. Nu s-a făcut commit automat, push, merge, reset, stash sau clean.

| Split | Clipuri etichetate anterioare | Cohortă procesată | Participanți | Clase 0,1,2,3 |
|---|---:|---:|---:|---|
| Train | 5358 | 5255 | 69 | [32, 206, 2569, 2448] |
| Validation | 1429 | 1402 | 19 | [22, 136, 798, 446] |
| Test istoric | 1784 | 1728 eligibile anterior; 0 extrase aici | 21 | [3,73,861,791] eligibile anterior |

Sunt păstrate cele 103 excluderi train și 27 validation ale cohortei P2. **Zero excluderi suplimentare.** Toate clipurile selectate au trecut citirea ZIP/CRC, hashul video față de extracția anterioară, decodarea și verificarea timestampurilor. Cazul CRC invalid și timestampurile incompatibile din experimentul vechi nu au fost reparate sau reincluse. Diferența 9.068 video / 8.571 etichete și auditul AllLabels sunt explicate în [diagnosticul Etapei 11](daisee-failure-analysis.md).

ID-urile de participant și clip sunt disjuncte între splituri; loaderul verifică și duplicatele de conținut video. Verificarea folosește ID-urile anonime furnizate. Sesiunile nu sunt documentate, iar identitatea reală nu este verificată biometric. Nu folosim etichetele test pentru extracție, fit, early stopping sau selecție.

Mapping fix: 0 = very low engagement, 1 = low, 2 = high, 3 = very high. Eticheta aparține clipului întreg. Nu se combină cu targeturile binare Mendeley sau cu boredom/confusion/frustration.

Participanți care contribuie cu cel puțin un clip la fiecare clasă 0,1,2,3: train [15, 55, 69, 67], validation [10, 18, 19, 19]. Clipurile aceleiași persoane sunt corelate; numărul de clipuri nu înlocuiește numărul de participanți independenți.

## Checkpoint și mediu separat

Fișierul utilizat: `artifacts/pretrained/mobilenet_v3_small-047dcff4.pth`, copiat din fișierul local furnizat de utilizator. SHA256 complet `047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f`, 10.306.551 octeți. [Originea oficială](https://download.pytorch.org/models/mobilenet_v3_small-047dcff4.pth) este `MobileNet_V3_Small_Weights.IMAGENET1K_V1`. S-a verificat hashul, prefixul publicat, arhitectura și încărcarea strictă a întregului state_dict; acesta este checkpoint ImageNet, nu un model DAiSEE preantrenat.

Venv dedicat: `.venv-stage12`, fără legături de import către site-packages ale aplicației. Au fost consultate [instrucțiunile oficiale Windows/CPU PyTorch](https://pytorch.org/get-started/locally/). Instalarea din indexul oficial a eșuat la rezolvarea DNS în sandbox. Ca alternativă offline, `scripts/create_stage12_environment.py` a copiat fizic distribuțiile și dependențele deja instalate, conform RECORD-urilor, în venv-ul nou. Nu s-au modificat mediile desktop și nu s-au făcut instalări globale. Această combinație locală a fost verificată efectiv, fără a pretinde instalare online nouă.

Python `3.13.2`, torch `2.15.0+cpu`, torchvision `0.29.2`, NumPy `2.5.4`, pandas `2.3.3`, scikit-learn `1.9.1`, OpenCV contrib `5.0.0.93`. `pip check`: fără dependențe lipsă. Operațiile native torchvision și inferența pe un clip real au trecut.

Hardware: `AMD64 Family 23 Model 160 Stepping 0, AuthenticAMD`, 8 procesoare logice, CPU, CUDA indisponibil. RAM fizic 13.83 GiB; disponibil la preflight 3.48 GiB. Nu s-a măsurat vârful RAM al tuturor proceselor. Versiunile exacte și proveniența copiilor sunt în `environment-provenance.json`, `requirements.txt`, `requirements-portable.txt`; freeze-ul original păstrează și URL-ul local/hashul wheel-ului torchvision. Nu este un fișier portabil de descărcare.

## Preprocesare și cache

P2 deține ZIP/FileSource și decodarea. Fiecare clip primește exact zece cadre distincte, la 0…9 s, cu toleranță 0,1 s; lipsurile și timestampurile incompatibile sunt erori, fără padding/repetare. BGR uint8 → RGB → transformările oficiale ImageNet: bilinear antialias, latură scurtă 256, center-crop 224, /255, mean [0,485;0,456;0,406], std [0,229;0,224;0,225]. [Transformările ponderilor](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.mobilenet_v3_small.html) sunt aplicate exact o dată. `PreparedSequence` float32 [10,3,224,224] are ID `mnv3-imagenet-v1-6183ea6be51ba085`.

Encoderul este frozen/eval, fără gradient și fără actualizare BatchNorm. Se salvează [10,576] embeddinguri/cadru, apoi se calculează media temporală [576]. În total: 6.657 clipuri, 66.570 cadre selectate. Cache-urile sunt `visual-train-v1` și `visual-validation-v1`, cu NPZ, jurnale per clip, manifest, hashuri video/NPZ/checkpoint/surse/biblioteci și etichete numai ale splitului respectiv. Nu persistă cadre/imagine/video suplimentare; copiile video temporare se șterg după clip. Resume validează identitatea cache-ului și hashurile înainte de reutilizare.

| Extracție | Clipuri | Cadre | Timp cache (s) | NPZ (MiB) |
|---|---:|---:|---:|---:|
| train | 5255 | 52550 | 51380.195 | 112.06 |
| validation | 1402 | 14020 | 302.372 | 29.90 |

Timpii includ lucrătorii și scrierea cache-ului, dar nu verificarea inițială a hashului arhivei. Patru procese CPU, fiecare cu torch/OpenCV la un fir. Timpii de perete includ pauze lungi ale mașinii peste noapte, vizibile ca salturi în jurnale; nu reprezintă timp CPU activ sau estimare a latenței modelului. Latența pe clip este măsurată separat mai jos.

## Antrenare, selecție și criterii fixate înainte de evaluare

Configurație `configs/stage12-training.json`: seed 42, linear 576→4, Adam lr=0,001, cross-entropy, full-batch, maximum 100 epoci, patience=10. Două variante predefinite: neponderat și balanced cu ponderi calculate exclusiv pe train: [41,0547;6,3774;0,5114;0,5367]. Early stopping: macro-F1 validation, apoi balanced accuracy, apoi MAE mai mic. Se preferă candidații care trec toate criteriile; în lipsa lor se păstrează cel mai bun doar offline.

Protocolul Etapei 11 rămâne neschimbat: macro-F1 ≥0,231364, balanced accuracy ≥0,30 și MAE ≤0,396505 simultan; minimum zece exemple/clasă și zece participanți validation. Nu se schimbă pragurile după rezultate. Nu se folosește test pentru reglaj.

## Metrici reale: numai validation, n=1402

| Model | Accuracy | Balanced accuracy | Macro-F1 | Ordinal MAE ↓ |
|---|---:|---:|---:|---:|
| majority | 0.569187 | 0.250000 | 0.181364 | 0.446505 |
| ordinal_median | 0.569187 | 0.250000 | 0.181364 | 0.446505 |
| previous_geometry | 0.373039 | 0.406229 | 0.295585 | 0.815264 |
| MobileNet mean unweighted | 0.504280 | 0.257838 | 0.242103 | 0.542796 |
| MobileNet mean balanced_train_inverse_frequency | 0.233238 | 0.303904 | 0.175383 | 1.007133 |

### unweighted

Epoch ales 7, 17 epoci executate, fit 0.479 s. Toate criteriile trecute: **False**.

| Clasă | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| 0 | 22 | 0.000000 | 0.000000 | 0.000000 |
| 1 | 136 | 0.000000 | 0.000000 | 0.000000 |
| 2 | 798 | 0.575540 | 0.701754 | 0.632411 |
| 3 | 446 | 0.342657 | 0.329596 | 0.336000 |

Confuzie: adevăr pe rânduri, predicții pe coloane; ordine 0,1,2,3.

```text
    0     0    15     7
    0     0    99    37
    0     0   560   238
    0     0   299   147
```

Predicții per clasă: [0, 0, 973, 429]. Brier multiclasă (sumă) 0.607063, log-loss 1.073474, ECE top-class/10 bins 0.098733. Probabilitățile sunt softmax necalibrat; aceste diagnostice nu reprezintă calibrare învățată sau certitudine cognitivă.


### balanced_train_inverse_frequency

Epoch ales 12, 22 epoci executate, fit 0.617 s. Toate criteriile trecute: **False**.

| Clasă | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| 0 | 22 | 0.019048 | 0.090909 | 0.031496 |
| 1 | 136 | 0.133556 | 0.588235 | 0.217687 |
| 2 | 798 | 0.302326 | 0.016291 | 0.030916 |
| 3 | 446 | 0.354198 | 0.520179 | 0.421435 |

Confuzie: adevăr pe rânduri, predicții pe coloane; ordine 0,1,2,3.

```text
    2    17     0     3
    6    80     3    47
   55   357    13   373
   42   145    27   232
```

Predicții per clasă: [105, 599, 43, 655]. Brier multiclasă (sumă) 0.758918, log-loss 1.400058, ECE top-class/10 bins 0.090742. Probabilitățile sunt softmax necalibrat; aceste diagnostice nu reprezintă calibrare învățată sau certitudine cognitivă.

Varianta aleasă pentru inspecție offline: **unweighted**; acceptare simultană pe validation: **False**. Nici trecerea pragurilor nu ar constitui validare independentă sau aprobare pentru UI.

**Nu există metrici noi de test.** Testul oficial a fost deja consultat în experimentul geometric; politica preregistrată pentru această etapă îl exclude din extracție și evaluare. Valorile istorice și Dummy-ul test sunt în [raportul anterior](daisee-failure-analysis.md); MAE 0,44650 de mai sus este exclusiv validation și nu este comparat direct cu testul.

## Verificare, latență și pachet

Ambele capete au fost refitate determinist: state_dict și probabilități validation identice exact cu artefactele salvate. Encoderul exportat coincide tensor-cu-tensor cu checkpointul oficial. Încărcarea CPU, inferența pe trei clipuri validation reale și echivalența cu cache-ul au fost verificate. `model-verification.json` păstrează dovezile.

| Probă validation | Sampling + preprocessing (s) | Encoder + pool + head (s) | Total (s) |
|---|---:|---:|---:|
| 4000221001 | 0.1957 | 0.1231 | 0.3187 |
| 4000221002 | 0.1654 | 0.1062 | 0.2716 |
| 4000221006 | 0.1633 | 0.1044 | 0.2677 |

Trei probe pe fișier local, fără timpul citirii ZIP sau încărcării modelului, nu un benchmark reprezentativ de producție.

Pachetele efectiv antrenate sunt în `artifacts/stage12/mean-models-v1/{variant}/`: `weights.pt`, manifest `frozen-mnv3-mean-v1` versiunea 1.0.0, configurație, clase, proveniență, hashuri, istoric și predicții validation. Bundle-ul versionat este `artifacts/stage12/daisee-mobilenet-mean-1.0.0.zip`, cu manifest de hashuri, cod, teste, documentație și dovezi. Nu include media DAiSEE sau matricele NPZ ale cache-ului; acestea rămân separat local, ignorate de Git.

Testele rulate efectiv sunt în `tests-integrated.log` (selecția implicită a aplicației) și `tests-trained-native.log` (pipeline și pachetele reale, în venv-ul dedicat). Acoperă încărcare, integritate, RGB, embeddinguri, pooling, antrenare/determinism, cohortă/etichete, inferență, model absent, intrări invalide și refuzul RealPredictor. Testele istorice `tests/test_*.py` nu au fost executate. Testele software nu sunt metrici ML.

## Compatibilitate și decizia de integrare

**Nu poate fi utilizat direct de RealPredictor.** P1 poate construi și o arhitectură mean, deci mean pooling în sine nu este impedimentul. Sunt incompatibile manifestul/state_dict, ID-ul de preprocesare și transformarea actuală `rgb-chw-v1` nearest-neighbor fără center-crop. Baseline-ul a văzut cadre întregi; P2/P3 folosesc în mod obișnuit decupaje și trackuri faciale. Un rezultat global pe clip nu poate fi atribuit automat fiecărei persoane. RealPredictor refuză efectiv ambele pachete; nu a fost modificat pentru a ascunde diferențele.

Pachetul are adaptorul separat `VideoMeanPredictor`, numai offline. `live=True` întoarce `LIVE_DISABLED`; lipsa/coruperea pachetului produce indisponibilitate, fără FakePredictor. Nu este pregătit pentru un pilot live/UI. Poate fi inspectat ca experiment offline pe clipuri autorizate, cu limitările de mai sus. Nu a fost început GRU; orice propunere temporală trebuie să urmeze comparației mean și diagnosticului acestor rezultate.

Înaintea unui pilot: înghețarea modelului/protocolului, evaluare independentă pe participanți și sesiuni noi, suport suficient pentru clase rare, etichetare independentă de predicții, raportare macro-F1/balanced accuracy/MAE și intervale pe participanți. Pentru aplicație trebuie definit explicit dacă se clasifică întregul clip sau o persoană; apoi preprocesare P2 comună identică antrenare/inferență, format/adaptor verificat, integrare prin unicul worker AI existent, validarea source/run/track/epoch și aprobare explicită înainte de UI.

## Reproducere

Din worktree-ul integrat, cu checkpointul și arhiva locală păstrate la căile verificate:

```powershell
$env:PYTHONPATH=(Join-Path $PWD 'src')
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$py='.venv-stage12/Scripts/python.exe'
$sha='047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f'
$weights='artifacts/pretrained/mobilenet_v3_small-047dcff4.pth'
& $py -m audience_analysis.video.stage12_cache artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv C:/Users/artio/Downloads/DAiSEE.zip $weights $sha --split train --workers 4 --out artifacts/stage12/visual-train-v1
& $py -m audience_analysis.video.stage12_cache artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv C:/Users/artio/Downloads/DAiSEE.zip $weights $sha --split validation --workers 4 --out artifacts/stage12/visual-validation-v1
& $py -m audience_analysis.ai.stage12_training artifacts/stage12/visual-train-v1 artifacts/stage12/visual-validation-v1 artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv $weights configs/stage12-training.json configs/stage11-acceptance.json artifacts/daisee/engagement-model-v1 --out artifacts/stage12/mean-models-reproduction-NEW
```

Cache-ul poate fi reluat doar cu aceeași identitate; antrenarea/exportul cer un director nou. Mediul poate fi reconstituit offline cu `create_stage12_environment.py` după crearea unui venv gol, din site-packages locale declarate în raportul de proveniență. Pentru instalare online se folosește indexul CPU oficial PyTorch și se verifică din nou importurile native; o schimbare de versiuni impune un cache nou. Documentele și pachetele Stage11 rămân neschimbate.
