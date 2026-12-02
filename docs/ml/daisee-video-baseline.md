# Etapa 11: baseline video reproductibil, starea reală

La 1 decembrie 2026 au fost antrenate efectiv 14 variante geometrice noi,
numai pe train, și evaluate pe validation. Pipeline-ul vizual MobileNetV3 Small
înghețat + temporal mean + cap liniar este implementat și testat software,
dar **nu a fost antrenat/evaluat pe DAiSEE**: ponderile ImageNet lipsesc local.
Nu există metrici vizuale inventate sau pachet vizual antrenat. GRU nu a fost
rulat: condiția unui baseline mean promițător nu poate fi verificată.
Inferența live/UI rămâne dezactivată.

## Protocol și comparația măsurată

`configs/stage11-acceptance.json` a fost stabilit înaintea noilor evaluări;
SHA256 `dc1e33e8f56bf39fef6d21c9930be2187ce1f4ff6986be5c362eed81297ba9b2`.
Seed 42. Cohorta primară: 5.255 train/69 participanți, 1.402 validation/19.
Toți candidații trebuie să îndeplinească simultan macro-F1 ≥ dummy+0,05,
balanced accuracy ≥ dummy+0,05 și MAE ≤ mediana train−0,05, cu minimum zece
exemple pentru fiecare clasă și zece participanți în validation. Pragurile
rezultate sunt macro-F1 ≥0,231364, balanced accuracy ≥0,30, MAE ≤0,396505.
Trecerea lor nu autorizează live: este necesară confirmare independentă.

Tabelul următor este **validation**, nu test. LR: C=1, max_iter=3000; RF:
200 arbori, min_samples_leaf=2, un singur fir. Scalerul și imputarea sunt
fitate numai pe train. Ordinal: trei LR pentru P(y>k), k=0,1,2, cu proiecție
monotonă minimum-accumulate, apoi argmax. Nu presupune model proportional-odds.
Filtrarea de calitate afectează numai train, nu schimbă validation.

| Model | Accuracy | Balanced acc. | Macro-F1 | MAE ↓ |
|---|---:|---:|---:|---:|
| Majority train=2 | 0,56919 | 0,25000 | 0,18136 | 0,44650 |
| Mediană ordinală train=2 | 0,56919 | 0,25000 | 0,18136 | 0,44650 |
| Geometric anterior, înghețat | 0,37304 | 0,40623 | 0,29558 | 0,81526 |
| Eyes LR fără ponderare, fără scaler | 0,51498 | 0,27910 | 0,26148 | 0,52853 |
| Eyes LR fără ponderare, cu scaler | 0,50499 | 0,28634 | 0,26332 | 0,55278 |
| Eyes LR balanced, fără scaler | 0,36519 | 0,39026 | 0,28369 | 0,85592 |
| Eyes LR balanced, cu scaler | 0,37304 | 0,40623 | 0,29558 | 0,81526 |
| Eyes RF, tot train | 0,50642 | 0,27609 | 0,25814 | 0,53709 |
| Eyes RF, train coverage≥0,9 | 0,50571 | 0,27231 | 0,25540 | 0,53923 |
| Eyes ordinal cumulativ | 0,51070 | 0,28934 | 0,26622 | 0,54708 |
| Combined LR fără ponderare, fără scaler | 0,51783 | 0,28563 | 0,27105 | 0,52710 |
| Combined LR fără ponderare, cu scaler | 0,49287 | 0,27607 | 0,25575 | 0,55706 |
| Combined LR balanced, fără scaler | 0,33666 | 0,36407 | 0,27032 | 0,88017 |
| Combined LR balanced, cu scaler | 0,32739 | 0,35381 | 0,26071 | 0,88374 |
| Combined RF, tot train | 0,52710 | 0,27998 | 0,26351 | 0,51498 |
| Combined RF, train coverage≥0,9 | 0,51213 | 0,27167 | 0,25561 | 0,52782 |
| Combined ordinal cumulativ | 0,49429 | 0,27546 | 0,25589 | 0,55563 |
| MobileNetV3 pretrained + mean + linear | indisponibil | indisponibil | indisponibil | indisponibil |
| MobileNetV3 + GRU | nerulat | nerulat | nerulat | nerulat |

Niciun candidat nu trece toate pragurile. Clasele validation sunt
[22,136,798,446]. Pentru modelul geometric anterior, F1 validation per clasă
este [0,13423;0,20853;0,37297;0,46661], iar recall
[0,45455;0,32353;0,25940;0,58744]. Dummy are F1
[0;0;0,72545;0]. JSON-ul păstrează precision/recall/F1/support și matricea
pentru **fiecare** model, plus timpii individuali de fit și calibrarea descriptivă.
Baseline-urile constante noi au probabilități one-hot; Brier/log-loss-ul lor
nu trebuie confundat cu DummyClassifier(strategy=prior) din experimentul vechi.

**Test istoric, fără evaluări noi:** modelul anterior are accuracy 0,344907,
balanced accuracy 0,243989, macro-F1 0,216477, MAE 0,928241; Dummy anterior
0,498264 / 0,250000 / 0,166280 / 0,503472. Detalii per clasă în
[diagnostic](daisee-failure-analysis.md). Testul oficial a fost deja consultat;
niciun rezultat ulterior pe el nu poate fi prezentat drept confirmare finală
neatinsă de deciziile de cercetare.

## Implementarea vizuală și resursa lipsă

Resursa necesară este
[`mobilenet_v3_small-047dcff4.pth`](https://download.pytorch.org/models/mobilenet_v3_small-047dcff4.pth),
`MobileNet_V3_Small_Weights.IMAGENET1K_V1`. Inventarul cache-ului torch,
directoarelor locale de modele, Downloads și Desktop nu a găsit checkpointul.
Cache-urile Hugging Face găsite conțin alte arhitecturi și nu sunt substituenți.
Loaderul cere fișierul local, SHA256 complet verificat dintr-o sursă de încredere
cu prefixul oficial `047dcff4`, și încărcare strictă compatibilă cu torchvision.
Nu au fost instalate dependențe și nu s-au descărcat ponderi.

Conform [documentației torchvision](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.mobilenet_v3_small.html),
preprocesarea ponderilor este RGB, resize bilinear la latura scurtă 256,
center-crop 224, valori [0,1], mean [0,485;0,456;0,406],
std [0,229;0,224;0,225]. Implementarea folosește transformarea enumului
oficial pe Tensor uint8, antialias explicit, exact o singură dată.

P2 (`video.visual_sampling`) deține citirea `FileSource` și preprocesarea.
Selectează zece cadre ordonate la 0…9 s din clipuri nominale de 10 s,
verifică timestampurile ±0,1 s, nu umple goluri și nu repetă cadre.
Este un baseline **full-frame**, fără pretenția că reproduce crop-ul facial P1.
Rezultatul este `PreparedSequence` float32 [10,3,224,224], cu un ID distinct
`mnv3-imagenet-v1-6183ea6be51ba085`. P1 (`ai.video_representation`) primește
numai această secvență: encoder frozen/eval, fără gradient sau actualizări BN,
embeddinguri [10,576], medie temporală [576], cap liniar 576→4.
P1 nu deschide surse și nu gestionează UI/cozi/workeri.

Cache-ul P2 păstrează split, clip, participant, etichetă, timpi, SHA video,
SHA checkpoint, SHA manifest, hashul fiecărui NPZ și versiunile bibliotecilor.
Trainerul verifică apartenența fiecărui rând la splitul cache-ului,
participant leakage, proveniența, aceeași preprocesare și biblioteci, etichetele
originale și cohorta primară completă. Orice pierdere suplimentară de clipuri
blochează comparația primară și cere documentarea attrition într-un protocol
separat; nu compară tacit cohorte diferite. Testul este dezactivat implicit.

Capul pregătit folosește Adam lr=0,001, cross-entropy neponderat, maximum
100 epoci, patience=10, seed 42, CPU determinist. Early stopping se bazează
lexicografic pe macro-F1 validation, balanced accuracy, apoi MAE mai mic.
Niciun cap real DAiSEE nu a fost fitat în lipsa encoderului autentic.

## Compatibilitate și resurse

Preprocesarea comună P1 existentă face resize nearest-neighbor fără center-crop;
nu reproduce transformarea ImageNet de mai sus. Containerul `PreparedSequence`
comun nu garantează echivalența numerică. Formatul nou `frozen-mnv3-mean-v1`
este separat; `RealPredictor` îl refuză, iar `VideoMeanPredictor` îl poate
folosi numai offline după antrenare autentică și verificarea hashurilor.
Nu s-a modificat RealPredictor, contractul comun, engine-ul sau UI.
La lipsa modelului: `MODEL_UNAVAILABLE`, fără nivel; live: `LIVE_DISABLED`.
Nu există fallback ascuns. `validated_for_attention=False` rămâne explicit.

Mediul tabular existent: Python 3.13.2, torch 2.15.0+cpu, numpy 2.5.4,
pandas 2.3.3, scikit-learn 1.9.1. Mediul nativ separat are torch 2.15.0+cpu,
torchvision 0.29.2+cpu, fără pandas/sklearn. Niciun mediu existent nu întrunește
singur toate dependențele vizual+tabular; pachetul înregistrează versiunile
efective, nu pretinde un mediu complet deja instalat. Nu există CUDA.
Pentru rularea viitoare, un venv local trebuie să aibă extrasurile existente
`.[dev,tabular,ml,video]` și checkpointul autorizat local.

Fit-urile geometrice au timpi individuali în `validation-comparison.json`,
cu un total de 22,143 s în rularea v2 (fără încărcarea datelor/evaluare).
În proba efectivă de sampling/preprocesare a unui clip DAiSEE real,
zece cadre au produs forma corectă în 9,508 s pe CPU; timpul include startup
și transformări și nu este un benchmark repetat. Nu include encoderul/head-ul.
Nu există latență end-to-end sau consum RAM/GPU măsurat pentru un model vizual
autentic și nu extrapolăm costul întregului dataset din această probă.

## Reproducere și pachet

Comenzile se rulează din worktree-ul integrat, cu sursa acestuia explicită:

```powershell
$env:PYTHONPATH=(Join-Path $PWD 'src')
python -m audience_analysis.ai.stage11_analysis artifacts/daisee/p2-features-final-v1/features.csv artifacts/daisee/engagement-model-v1 configs/stage11-acceptance.json --out artifacts/stage11/geometry-reproduction-NEW
python -m pytest -q -rs
python scripts/verify_stage11_reproduction.py artifacts/stage11/geometry-train-validation-v2 artifacts/daisee/p2-features-final-v1/features.csv --trusted-local --out artifacts/stage11/geometry-reproduction-NEW.json
python scripts/package_stage11.py --results artifacts/stage11/geometry-train-validation-v2 --out artifacts/stage11/daisee-stage11-offline-1.0.0.zip
```

Rezultatele v1 rămân intacte. Rularea v2 adaugă serializarea celor două variante
ordinale și manifestul pachetului, cu aceleași metrici validation. Pachetul nou
conține cele 14 modele geometrice reale, rezultate/protocol, hashuri,
versiuni, codul nou, teste și documentație, plus snapshotul surselor inițiale.
Modelele joblib sunt artefacte locale de încredere, pentru inspecție offline;
formatul nu este acceptat automat de RealPredictor/FeatureEngagementPredictor.
Nu există model selectat pentru producție, videoclipuri/cadre sau ponderi
vizuale în acest pachet. Artefactele rămân ignorate de Git.

După furnizarea checkpointului și reunirea dependențelor în venv local,
comenzile următoare sunt **procedura viitoare**, nu rulări finalizate aici:

```powershell
$weights='C:/cale/autorizata/mobilenet_v3_small-047dcff4.pth'
$digest='<SHA256 complet verificat>'
python -m audience_analysis.video.cache_embeddings artifacts/daisee/manifest.json C:/Users/artio/Downloads/DAiSEE.zip $weights $digest --split train --out artifacts/stage11/visual-train-NEW
python -m audience_analysis.video.cache_embeddings artifacts/daisee/manifest.json C:/Users/artio/Downloads/DAiSEE.zip $weights $digest --split validation --out artifacts/stage11/visual-validation-NEW
python -m audience_analysis.ai.visual_experiment artifacts/stage11/visual-train-NEW artifacts/stage11/visual-validation-NEW artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv $weights $digest configs/stage11-acceptance.json --out artifacts/stage11/visual-model-NEW
```

Comanda reală de cache a fost încercată cu checkpointul absent și s-a oprit
înainte de citirea video/scrierea cache-ului (`blocked-visual-cache.log`).
Testul trainerului confirmă aceeași oprire înainte de accesarea datelor.
`visual-resource-status.json` consemnează `MODEL_UNAVAILABLE`, downloaded=false.

## Verificări și validarea rămasă

Testele noi acoperă baseline-uri, criterii simultane de acceptare, mapping,
split/participant leakage, hashuri/cache, serializarea ordinală, RGB/transformări,
lipsă de cadre, timp/ID, encoder frozen/determinism/CPU, cap sintetic determinist,
model indisponibil, refuzul exportului neantrenat și incompatibilitatea P1.
Testele native folosesc deliberat ponderi aleatoare ca **fixture software**;
acestea nu sunt encoder preantrenat sau rezultate ML DAiSEE.
Suita implicită a trecut cu **386 passed, 3 skipped** (`tests-final-path.log`).
Verificarea nativă: **6 passed, 1 skipped**, sklearn lipsește în acel venv
(`tests-native-final3.log`); verifică și inferența adaptorului cu un fixture
în memorie, fără export ca model real. Testele istorice `tests/test_*.py`
nu au fost rulate. Cele 14 modele serializate au reprodus exact toate metricile
validation salvate (`geometry-reproduction.json`), fără reevaluarea testului.

Pentru validare independentă: protocolul și modelul trebuie înghețate înaintea
colectării unui lot autorizat cu participanți și sesiuni noi, ID-uri separate,
fără duplicate video și cu aceleași patru etichete, atribuite independent de
predicții. Trebuie stabilite în avans suportul claselor, procedura de etichetare,
criteriile de calitate și gestionarea dezacordului dintre evaluatori. Se vor
raporta macro-F1/balanced accuracy/MAE, per clasă, acoperirea și excluderile,
cu intervale bootstrap pe participanți, apoi latența și memoria pe hardware-ul
țintă. Lotul nu se folosește pentru early stopping sau alegerea modelului.
Până atunci, rezultatele rămân experimente offline despre etichete DAiSEE.
