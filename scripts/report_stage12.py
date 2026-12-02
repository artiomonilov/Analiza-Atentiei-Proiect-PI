"""Write the Stage12 report from completed, verified real experiment artifacts."""
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
from zoneinfo import ZoneInfo


def main():
    root=Path(__file__).resolve().parents[1];stage=root/'artifacts/stage12'
    def read(path):return json.loads((root/path).read_text(encoding='utf-8'))
    comparison=read('artifacts/stage12/mean-models-v1/comparison.json')
    preflight=read('artifacts/stage12/native-preflight.json')
    integrity=read('artifacts/stage12/preflight-integrity.json')
    verified=read('artifacts/stage12/model-verification.json')
    cache={}
    for split in ['train','validation']:
        directory=stage/('visual-'+split+'-v1');manifest=json.loads((directory/'manifest.json').read_text())
        counts=Counter(r['status'] for r in manifest['records'])
        if counts!={'OK':manifest['primary_expected']}:raise ValueError('Incomplete primary cohort')
        cache[split]={'clips':len(manifest['records']),'frames':10*len(manifest['records']),
                      'prior_excluded':len(manifest['prior_exclusions']),'extra_excluded':0,
                      'elapsed_seconds':manifest['elapsed_seconds_this_run'],'workers':manifest['workers'],
                      'npz_bytes':sum((directory/r['file']).stat().st_size for r in manifest['records'])}
    (stage/'cache-summary.json').write_text(json.dumps(cache,indent=2)+'\n',encoding='utf-8')
    lines=[]
    def add(text=''):lines.append(text)
    def score(s):return ' | '.join(f'{s[k]:.6f}' for k in ['accuracy','balanced_accuracy','macro_f1','ordinal_mae'])
    add('# Etapa 12: MobileNetV3 Small + mean pooling antrenat pe DAiSEE\n')
    report_date=datetime.now(ZoneInfo('Europe/Bucharest')).strftime('%Y-%m-%d')
    add(f'Experiment local real, început la 1 decembrie 2026, raport generat la {report_date} (Europe/Bucharest), branch `codex/video-engagement-ml`. '
        'Backbone-ul ImageNet este înghețat; două capete liniare au fost antrenate efectiv pe embeddingurile '
        'DAiSEE. Nu s-a făcut fine-tuning al backbone-ului. Nu există rulare GRU sau activare UI. '
        'Engagementul DAiSEE nu este o măsurare validată a atenției cognitive.\n')
    add('## Date și conservare\n')
    add(f"Arhiva reutilizată este `{integrity['archive_path']}`, {integrity['archive_bytes']:,} octeți; SHA256 "
        f"`{integrity['archive_sha256']}`. Nu s-a descărcat sau copiat integral datasetul în repository. "
        'Manifestul și etichetele oficiale de split sunt cele din Etapele 10/11, fără resplit sau completare din AllLabels.\n')
    add(f"Manifest SHA256: `{integrity['manifest_sha256']}`. Cohorta P2 SHA256: `{integrity['features_sha256']}`. "
        f"Snapshotul `source-before-stage12.zip` păstrează {integrity['source_snapshot_files']} fișiere sursă/config/test/documentație; "
        f"inventarul protejează {integrity['protected_files']} fișiere anterioare, inclusiv Stage11 și pachetele vechi. "
        'Nu s-a făcut commit automat, push, merge, reset, stash sau clean.\n')
    add('| Split | Clipuri etichetate anterioare | Cohortă procesată | Participanți | Clase 0,1,2,3 |')
    add('|---|---:|---:|---:|---|')
    add(f"| Train | 5358 | {comparison['train_n']} | {comparison['train_people']} | {comparison['train_class_counts']} |")
    add(f"| Validation | 1429 | {comparison['validation_n']} | {comparison['validation_people']} | {comparison['validation_class_counts']} |")
    add('| Test istoric | 1784 | 1728 eligibile anterior; 0 extrase aici | 21 | [3,73,861,791] eligibile anterior |\n')
    add('Sunt păstrate cele 103 excluderi train și 27 validation ale cohortei P2. **Zero excluderi suplimentare.** '
        'Toate clipurile selectate au trecut citirea ZIP/CRC, hashul video față de extracția anterioară, '
        'decodarea și verificarea timestampurilor. Cazul CRC invalid și timestampurile incompatibile '
        'din experimentul vechi nu au fost reparate sau reincluse. Diferența 9.068 video / 8.571 etichete '
        'și auditul AllLabels sunt explicate în [diagnosticul Etapei 11](daisee-failure-analysis.md).\n')
    add('ID-urile de participant și clip sunt disjuncte între splituri; loaderul verifică și duplicatele de conținut video. '
        'Verificarea folosește ID-urile anonime furnizate. Sesiunile nu sunt documentate, iar identitatea reală nu este '
        'verificată biometric. Nu folosim etichetele test pentru extracție, fit, early stopping sau selecție.\n')
    add('Mapping fix: 0 = very low engagement, 1 = low, 2 = high, 3 = very high. '
        'Eticheta aparține clipului întreg. Nu se combină cu targeturile binare Mendeley sau cu boredom/confusion/frustration.\n')
    support=read('artifacts/stage12/participant-class-support.json')
    add('Participanți care contribuie cu cel puțin un clip la fiecare clasă 0,1,2,3: '
        f"train {[support['train'][str(c)]['participants'] for c in range(4)]}, "
        f"validation {[support['validation'][str(c)]['participants'] for c in range(4)]}. "
        'Clipurile aceleiași persoane sunt corelate; numărul de clipuri nu înlocuiește numărul de participanți independenți.\n')
    add('## Checkpoint și mediu separat\n')
    add('Fișierul utilizat: `artifacts/pretrained/mobilenet_v3_small-047dcff4.pth`, copiat din fișierul local '
        'furnizat de utilizator. SHA256 complet '
        '`047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f`, 10.306.551 octeți. '
        '[Originea oficială](https://download.pytorch.org/models/mobilenet_v3_small-047dcff4.pth) este '
        '`MobileNet_V3_Small_Weights.IMAGENET1K_V1`. S-a verificat hashul, prefixul publicat, arhitectura și '
        'încărcarea strictă a întregului state_dict; acesta este checkpoint ImageNet, nu un model DAiSEE preantrenat.\n')
    add('Venv dedicat: `.venv-stage12`, fără legături de import către site-packages ale aplicației. '
        'Au fost consultate [instrucțiunile oficiale Windows/CPU PyTorch](https://pytorch.org/get-started/locally/). '
        'Instalarea din indexul oficial a eșuat la rezolvarea DNS în sandbox. Ca alternativă offline, '
        '`scripts/create_stage12_environment.py` a copiat fizic distribuțiile și dependențele deja instalate, '
        'conform RECORD-urilor, în venv-ul nou. Nu s-au modificat mediile desktop și nu s-au făcut instalări globale. '
        'Această combinație locală a fost verificată efectiv, fără a pretinde instalare online nouă.\n')
    r=preflight['resources']
    add(f"Python `{r['python'].split()[0]}`, torch `{r['torch_build']}`, torchvision `{r['libraries']['torchvision']}`, "
        f"NumPy `{r['libraries']['numpy']}`, pandas `{r['libraries']['pandas']}`, scikit-learn "
        f"`{r['libraries']['scikit-learn']}`, OpenCV contrib `{r['libraries']['opencv-contrib-python']}`. "
        '`pip check`: fără dependențe lipsă. Operațiile native torchvision și inferența pe un clip real au trecut.\n')
    add(f"Hardware: `{r['processor']}`, {r['logical_cpus']} procesoare logice, CPU, CUDA indisponibil. "
        f"RAM fizic {r['ram_total_bytes']/2**30:.2f} GiB; disponibil la preflight {r['ram_available_bytes']/2**30:.2f} GiB. "
        'Nu s-a măsurat vârful RAM al tuturor proceselor. Versiunile exacte și proveniența copiilor sunt în '
        '`environment-provenance.json`, `requirements.txt`, `requirements-portable.txt`; freeze-ul original păstrează '
        'și URL-ul local/hashul wheel-ului torchvision. Nu este un fișier portabil de descărcare.\n')
    add('## Preprocesare și cache\n')
    add('P2 deține ZIP/FileSource și decodarea. Fiecare clip primește exact zece cadre distincte, la 0…9 s, '
        'cu toleranță 0,1 s; lipsurile și timestampurile incompatibile sunt erori, fără padding/repetare. '
        'BGR uint8 → RGB → transformările oficiale ImageNet: bilinear antialias, latură scurtă 256, '
        'center-crop 224, /255, mean [0,485;0,456;0,406], std [0,229;0,224;0,225]. '
        '[Transformările ponderilor](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.mobilenet_v3_small.html) '
        'sunt aplicate exact o dată. `PreparedSequence` float32 [10,3,224,224] are ID '
        '`mnv3-imagenet-v1-6183ea6be51ba085`.\n')
    add('Encoderul este frozen/eval, fără gradient și fără actualizare BatchNorm. Se salvează [10,576] '
        'embeddinguri/cadru, apoi se calculează media temporală [576]. În total: 6.657 clipuri, '
        '66.570 cadre selectate. Cache-urile sunt `visual-train-v1` și `visual-validation-v1`, cu NPZ, '
        'jurnale per clip, manifest, hashuri video/NPZ/checkpoint/surse/biblioteci și etichete numai ale splitului respectiv. '
        'Nu persistă cadre/imagine/video suplimentare; copiile video temporare se șterg după clip. '
        'Resume validează identitatea cache-ului și hashurile înainte de reutilizare.\n')
    add('| Extracție | Clipuri | Cadre | Timp cache (s) | NPZ (MiB) |')
    add('|---|---:|---:|---:|---:|')
    for name,c in cache.items():add(f"| {name} | {c['clips']} | {c['frames']} | {c['elapsed_seconds']:.3f} | {c['npz_bytes']/2**20:.2f} |")
    add('\nTimpii includ lucrătorii și scrierea cache-ului, dar nu verificarea inițială a hashului arhivei. '
        'Patru procese CPU, fiecare cu torch/OpenCV la un fir. Timpii de perete includ pauze lungi ale '
        'mașinii peste noapte, vizibile ca salturi în jurnale; nu reprezintă timp CPU activ sau estimare '
        'a latenței modelului. Latența pe clip este măsurată separat mai jos.\n')
    add('## Antrenare, selecție și criterii fixate înainte de evaluare\n')
    add('Configurație `configs/stage12-training.json`: seed 42, linear 576→4, Adam lr=0,001, '
        'cross-entropy, full-batch, maximum 100 epoci, patience=10. Două variante predefinite: neponderat '
        'și balanced cu ponderi calculate exclusiv pe train: [41,0547;6,3774;0,5114;0,5367]. '
        'Early stopping: macro-F1 validation, apoi balanced accuracy, apoi MAE mai mic. '
        'Se preferă candidații care trec toate criteriile; în lipsa lor se păstrează cel mai bun doar offline.\n')
    add('Protocolul Etapei 11 rămâne neschimbat: macro-F1 ≥0,231364, balanced accuracy ≥0,30 și '
        'MAE ≤0,396505 simultan; minimum zece exemple/clasă și zece participanți validation. '
        'Nu se schimbă pragurile după rezultate. Nu se folosește test pentru reglaj.\n')
    add('## Metrici reale: numai validation, n=1402\n')
    add('| Model | Accuracy | Balanced accuracy | Macro-F1 | Ordinal MAE ↓ |')
    add('|---|---:|---:|---:|---:|')
    for name,s in comparison['baselines'].items():add('| '+name+' | '+score(s)+' |')
    for name,item in comparison['variants'].items():add('| MobileNet mean '+name+' | '+score(item['validation'])+' |')
    for name,item in comparison['variants'].items():
        s=item['validation'];add(f"\n### {name}\n")
        add(f"Epoch ales {item['best_epoch']}, {item['epochs']} epoci executate, fit {item['fit_seconds']:.3f} s. "
            f"Toate criteriile trecute: **{item['acceptance']['passes_validation_gates']}**.\n")
        add('| Clasă | Support | Precision | Recall | F1 |');add('|---|---:|---:|---:|---:|')
        for c,p in s['per_class'].items():add(f"| {c} | {p['support']} | {p['precision']:.6f} | {p['recall']:.6f} | {p['f1']:.6f} |")
        matrix=s['confusion_matrix'];add('\nConfuzie: adevăr pe rânduri, predicții pe coloane; ordine 0,1,2,3.\n')
        add('```text\n'+'\n'.join(' '.join(f'{n:5d}' for n in row) for row in matrix)+'\n```\n')
        add(f"Predicții per clasă: {np_sum_columns(matrix)}. Brier multiclasă (sumă) {s['multiclass_brier_sum']:.6f}, "
            f"log-loss {s['log_loss']:.6f}, ECE top-class/10 bins {s['ece_10']:.6f}. "
            'Probabilitățile sunt softmax necalibrat; aceste diagnostice nu reprezintă calibrare învățată sau certitudine cognitivă.\n')
    selected=comparison['selected_offline_variant'];passes=comparison['variants'][selected]['acceptance']['passes_validation_gates']
    add(f"Varianta aleasă pentru inspecție offline: **{selected}**; acceptare simultană pe validation: **{passes}**. "
        'Nici trecerea pragurilor nu ar constitui validare independentă sau aprobare pentru UI.\n')
    add('**Nu există metrici noi de test.** Testul oficial a fost deja consultat în experimentul geometric; '
        'politica preregistrată pentru această etapă îl exclude din extracție și evaluare. '
        'Valorile istorice și Dummy-ul test sunt în [raportul anterior](daisee-failure-analysis.md); '
        'MAE 0,44650 de mai sus este exclusiv validation și nu este comparat direct cu testul.\n')
    add('## Verificare, latență și pachet\n')
    add('Ambele capete au fost refitate determinist: state_dict și probabilități validation identice exact '
        'cu artefactele salvate. Encoderul exportat coincide tensor-cu-tensor cu checkpointul oficial. '
        'Încărcarea CPU, inferența pe trei clipuri validation reale și echivalența cu cache-ul au fost verificate. '
        '`model-verification.json` păstrează dovezile.\n')
    add('| Probă validation | Sampling + preprocessing (s) | Encoder + pool + head (s) | Total (s) |')
    add('|---|---:|---:|---:|')
    for t in verified['real_validation_video_checks']:add(f"| {t['clip_id']} | {t['sampling_preprocessing_s']:.4f} | {t['encoder_pool_head_s']:.4f} | {t['combined_s']:.4f} |")
    add('\nTrei probe pe fișier local, fără timpul citirii ZIP sau încărcării modelului, nu un benchmark reprezentativ de producție.\n')
    add('Pachetele efectiv antrenate sunt în `artifacts/stage12/mean-models-v1/{variant}/`: '
        '`weights.pt`, manifest `frozen-mnv3-mean-v1` versiunea 1.0.0, configurație, clase, proveniență, '
        'hashuri, istoric și predicții validation. Bundle-ul versionat este '
        '`artifacts/stage12/daisee-mobilenet-mean-1.0.0.zip`, cu manifest de hashuri, cod, teste, documentație '
        'și dovezi. Nu include media DAiSEE sau matricele NPZ ale cache-ului; acestea rămân separat local, ignorate de Git.\n')
    add('Testele rulate efectiv sunt în `tests-integrated.log` (selecția implicită a aplicației) și '
        '`tests-trained-native.log` (pipeline și pachetele reale, în venv-ul dedicat). '
        'Acoperă încărcare, integritate, RGB, embeddinguri, pooling, antrenare/determinism, '
        'cohortă/etichete, inferență, model absent, intrări invalide și refuzul RealPredictor. '
        'Testele istorice `tests/test_*.py` nu au fost executate. Testele software nu sunt metrici ML.\n')
    add('## Compatibilitate și decizia de integrare\n')
    add('**Nu poate fi utilizat direct de RealPredictor.** P1 poate construi și o arhitectură mean, '
        'deci mean pooling în sine nu este impedimentul. Sunt incompatibile manifestul/state_dict, '
        'ID-ul de preprocesare și transformarea actuală `rgb-chw-v1` nearest-neighbor fără center-crop. '
        'Baseline-ul a văzut cadre întregi; P2/P3 folosesc în mod obișnuit decupaje și trackuri faciale. '
        'Un rezultat global pe clip nu poate fi atribuit automat fiecărei persoane. '
        'RealPredictor refuză efectiv ambele pachete; nu a fost modificat pentru a ascunde diferențele.\n')
    add('Pachetul are adaptorul separat `VideoMeanPredictor`, numai offline. `live=True` întoarce '
        '`LIVE_DISABLED`; lipsa/coruperea pachetului produce indisponibilitate, fără FakePredictor. '
        'Nu este pregătit pentru un pilot live/UI. Poate fi inspectat ca experiment offline pe clipuri '
        'autorizate, cu limitările de mai sus. Nu a fost început GRU; orice propunere temporală trebuie '
        'să urmeze comparației mean și diagnosticului acestor rezultate.\n')
    add('Înaintea unui pilot: înghețarea modelului/protocolului, evaluare independentă pe participanți și '
        'sesiuni noi, suport suficient pentru clase rare, etichetare independentă de predicții, raportare '
        'macro-F1/balanced accuracy/MAE și intervale pe participanți. Pentru aplicație trebuie definit '
        'explicit dacă se clasifică întregul clip sau o persoană; apoi preprocesare P2 comună identică '
        'antrenare/inferență, format/adaptor verificat, integrare prin unicul worker AI existent, '
        'validarea source/run/track/epoch și aprobare explicită înainte de UI.\n')
    add('## Reproducere\n')
    add('Din worktree-ul integrat, cu checkpointul și arhiva locală păstrate la căile verificate:\n')
    add('```powershell\n$env:PYTHONPATH=(Join-Path $PWD \'src\')\n$env:OMP_NUM_THREADS=\'1\'\n$env:MKL_NUM_THREADS=\'1\'\n'
        '$py=\'.venv-stage12/Scripts/python.exe\'\n'
        '$sha=\'047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f\'\n'
        '$weights=\'artifacts/pretrained/mobilenet_v3_small-047dcff4.pth\'\n'
        '& $py -m audience_analysis.video.stage12_cache artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv C:/Users/artio/Downloads/DAiSEE.zip $weights $sha --split train --workers 4 --out artifacts/stage12/visual-train-v1\n'
        '& $py -m audience_analysis.video.stage12_cache artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv C:/Users/artio/Downloads/DAiSEE.zip $weights $sha --split validation --workers 4 --out artifacts/stage12/visual-validation-v1\n'
        '& $py -m audience_analysis.ai.stage12_training artifacts/stage12/visual-train-v1 artifacts/stage12/visual-validation-v1 artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv $weights configs/stage12-training.json configs/stage11-acceptance.json artifacts/daisee/engagement-model-v1 --out artifacts/stage12/mean-models-reproduction-NEW\n'
        '```\n')
    add('Cache-ul poate fi reluat doar cu aceeași identitate; antrenarea/exportul cer un director nou. '
        'Mediul poate fi reconstituit offline cu `create_stage12_environment.py` după crearea unui venv gol, '
        'din site-packages locale declarate în raportul de proveniență. Pentru instalare online se folosește '
        'indexul CPU oficial PyTorch și se verifică din nou importurile native; o schimbare de versiuni '
        'impune un cache nou. Documentele și pachetele Stage11 rămân neschimbate.\n')
    path=root/'docs/ml/daisee-mobilenet-trained.md'
    if path.exists():raise FileExistsError(path)
    path.write_text('\n'.join(lines),encoding='utf-8')
    print(path)


def np_sum_columns(matrix):return [sum(row[c] for row in matrix) for c in range(4)]


if __name__=='__main__':main()
