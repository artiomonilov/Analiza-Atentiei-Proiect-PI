"""Generate the report from completed Stage13 artifacts; never embeds participant images."""
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np


def main():
    root=Path(__file__).resolve().parents[1];stage=root/'artifacts/stage13'
    def read(path):return json.loads((root/path).read_text(encoding='utf-8'))
    r=read('artifacts/stage13/models-v1/comparison.json');verified=read('artifacts/stage13/model-verification.json')
    integrity=read('artifacts/stage13/integrity.json');qa=read('artifacts/stage13/visual-preflight.json')
    old=read('artifacts/stage12/mean-models-v1/comparison.json');summaries={}
    for split in ['train','validation']:
        m=read(f'artifacts/stage13/roi-{split}-v1/manifest.json');faces=Counter();reasons=Counter();aspects=[];blur=[];classes={}
        for row in m['records']:
            c=str(row['engagement']);classes.setdefault(c,{'attempted':0,'eligible':0,'excluded':0})
            classes[c]['attempted']+=1;classes[c]['eligible' if row['status']=='OK' else 'excluded']+=1
            reasons.update({o['status'] for o in row.get('observations',[]) if o['status']!='OK'})
            for o in row.get('observations',[]):
                faces[o['face_count']]+=1
                if 'crop_aspect_ratio' in o:aspects.append(o['crop_aspect_ratio']);blur.append(o['laplacian_variance'])
        summaries[split]={'attempted':len(m['records']),'statuses':m['status_counts'],'frame_status_counts':m['frame_status_counts'],
                          'face_count_histogram':dict(sorted(faces.items())),'excluded_clip_reasons_overlapping':dict(reasons),
                          'classes':classes,'elapsed_seconds':m['elapsed_seconds'],
                          'crop_aspect_quantiles':np.quantile(aspects,[0,.1,.5,.9,1]).tolist(),
                          'laplacian_variance_quantiles':np.quantile(blur,[0,.1,.5,.9,1]).tolist(),
                          'npz_bytes':sum((stage/f'roi-{split}-v1'/row['file']).stat().st_size for row in m['records'] if row['status']=='OK')}
    (stage/'roi-audit-summary.json').write_text(json.dumps(summaries,indent=2)+'\n',encoding='utf-8')
    lines=[]
    def add(text=''):lines.append(text)
    def row(name,s):return '| '+name+' | '+' | '.join(f'{s[k]:.6f}' for k in ['accuracy','balanced_accuracy','macro_f1','ordinal_mae'])+' |'
    add('# Etapa 13 — Face ROI și fine-tuning parțial MobileNetV3 Small\n')
    add(f"Raport generat la {datetime.now(ZoneInfo('Europe/Bucharest')).isoformat(timespec='seconds')}. "
        'Două configurații ML noi, A și B, executate efectiv pe train/validation. '
        'Fără scoring pe test, GRU, modificări ale UI sau RealPredictor, push ori merge. '
        'Engagementul DAiSEE rămâne o etichetă comportamentală, fără validare ca măsurare a atenției cognitive.\n')
    add('## Ipoteze și control experimental\n')
    add('A testează dacă restrângerea intrării la fața urmărită ajută față de cadrul întreg. '
        'B testează rețeta de adaptare a ultimelor două blocuri pornind din A. '
        'Configurația, numărul de modele și criteriile au fost fixate înaintea evaluării în '
        '`configs/stage13-training.json`. Nu s-a căutat într-o grilă de modele/loss-uri.\n')
    add('A/B folosesc aceeași cohortă ROI, aceleași zece cadre, clase și normalizare. '
        'B diferă prin deblocarea blocurilor și prin optimizarea minibatch cu rate separate, conform cerinței; '
        'comparația estimează valoarea rețetei de fine-tuning, nu dovedește că fiecare diferență provine '
        'exclusiv din deblocarea convoluțiilor. Nu s-au adăugat augmentări, GRU sau pierderi noi.\n')
    add('Există o singură rulare experimentală pe configurație, seed 42. Refit-ul determinist al '
        'capului A și testul de resume verifică implementarea; nu sunt replicări statistice independente '
        'și nu demonstrează robustețe la alte seeduri.\n')
    add('## Date și conservare\n')
    add(f"Arhivă reutilizată: `{integrity['archive']}`, SHA256 `{integrity['archive_sha256']}`. "
        f"Manifest SHA256 `{integrity['manifest_sha256']}`. Checkpointul local oficial ImageNet are SHA256 "
        f"`{integrity['checkpoint_sha256']}`. Nu s-au descărcat date sau modele.\n")
    add(f"`source-before-stage13.zip` păstrează {integrity['source_snapshot_files']} fișiere de cod/documentație; "
        f"`preserved-hashes.json` protejează {integrity['protected_files']} fișiere anterioare, inclusiv cache-urile, "
        'modelele și bundle-urile Etapelor 11/12. Scriptul de împachetare verifică toate hashurile. '
        'Starea inițială Git este în `git-before.json`; nu au fost făcute commituri automate.\n')
    add('| Split | Cohortă P2 inițială | ROI eligibil | Excluse suplimentar, raportate | Participanți eligibili |')
    add('|---|---:|---:|---:|---:|')
    for split,n,people in [('train',r['train_n'],r['train_people']),('validation',r['validation_n'],r['validation_people'])]:
        s=summaries[split];add(f"| {split} | {s['attempted']} | {n} | {s['attempted']-n} | {people} |")
    add('\nNu s-au mutat clipuri între splituri și nu s-au schimbat targeturile. '
        'Participanții și clipurile eligibile sunt disjuncte între train/validation și față de test conform '
        'ID-urilor anonime oficiale. Sesiunile și identitatea biometrică nu sunt verificate independent. '
        'Lista tuturor excluderilor noi este în comparison.json și în jurnalele per clip.\n')
    add('| Clasă | Train încercat / eligibil | Validation încercat / eligibil |')
    add('|---|---:|---:|')
    for c in range(4):
        tr=summaries['train']['classes'][str(c)];va=summaries['validation']['classes'][str(c)]
        add(f"| {c} | {tr['attempted']} / {tr['eligible']} | {va['attempted']} / {va['eligible']} |")
    add('\nMapping: 0 very low, 1 low, 2 high, 3 very high engagement; targetul aparține clipului. '
        'Se păstrează și excluderile originale CRC/timestamp/calitate ale P2, fără reparații sau înlocuiri.\n')
    add('## Audit vizual și contractul ROI v1\n')
    add('P2 reutilizează `FaceDetector` YuNet: input detector 320, score 0,8, min_face_pixels 40, '
        'margin 0,15 × max(lățime,înălțime), cu decupaj limitat la imagine. '
        '`FaceTracker` folosește IoU 0,3 și max_missed_s=1,5, resetat la fiecare clip/fereastră. '
        'Exact o față analizabilă și un singur track trebuie să existe în fiecare dintre cele zece cadre. '
        'Nu se alege fața cea mai mare, prima dintre mai multe persoane sau o altă identitate după un gol. '
        'Un singur cadru fără ROI sigur face întregul clip indisponibil, fără padding sau repetare.\n')
    add('Acesta este un criteriu conservator de disponibilitate. Un detector poate avea false pozitive/negative; '
        'un track IoU stabil nu este dovadă biometrică a identității. Se păstrează toate casetele și motivele '
        'pentru audit. Nu se fabrică decupaje și nu se schimbă pragurile după rezultate.\n')
    for split,s in summaries.items():
        total_frames=sum(s['face_count_histogram'].values())
        absent=s['face_count_histogram'].get(0,0);multiple=sum(n for k,n in s['face_count_histogram'].items() if k>1)
        add(f"**{split}**: histogramă număr de fețe/cadru `{s['face_count_histogram']}`; "
            f"fără detecție {100*absent/total_frames:.3f}%, mai multe fețe {100*multiple/total_frames:.3f}%. "
            f"Statusuri cadru `{s['frame_status_counts']}`. Motive per clip exclus `{s['excluded_clip_reasons_overlapping']}` "
            '(motivele se pot suprapune).\n')
    add('Aspect ratio este păstrat la decupare și resize-ul ImageNet al laturii scurte la 256; '
        'abia apoi se face center-crop 224. BGR uint8 → RGB → bilinear antialias → /255 → '
        'mean [0,485;0,456;0,406], std [0,229;0,224;0,225], exact o dată. '
        '[Transformări torchvision](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.mobilenet_v3_small.html). '
        'Rezultatul reutilizabil este `PreparedSequence` float32 [10,3,224,224], timpi ordonați 0…9 s '
        '(±0,1 s), fără normalizare în model.\n')
    add(f"ID-ul concret de preprocesare: `{r['roi_preprocessing_id']}`. Identitatea include codul P2, "
        'parametrii ROI/trackerului, assetul YuNet și transformările ImageNet; diferă de full-frame și '
        'de vechiul rgb-chw-v1. `RoiPreprocessor.prepare` primește cadre deja capturate și poate fi '
        'reutilizat de P2, fără un scheduler sau worker nou. `read_clip` este doar adaptorul offline FileSource.\n')
    add(f"Asset YuNet SHA256: `{verified['roi_detector_asset']['sha256']}`; se reutilizează assetul P2 existent, fără descărcare.\n")
    add('Am inspectat local cadrele t=0 și t=9 din opt clipuri reprezentând clasele train/validation și imaginile normalizate '
        'efectiv introduse în MobileNet. Eșantionul determinist pe clasă verifică transformările; '
        'nu acoperă toată diversitatea participanților. Sunt vizibile iluminarea variabilă și diferența dintre ROI '
        'dreptunghiular și crop-ul central. O probă cu mai multe fețe a fost marcată indisponibilă. '
        'Exemplele sunt numai în `artifacts/stage13/local-qa/representative-roi-inputs.png`, '
        'pentru cercetarea locală autorizată. Nu sunt incluse în acest document, Git sau bundle și nu '
        'se redistribuie. Acoperirea și varianța Laplacian sunt diagnostice de disponibilitate/claritate, '
        'nu validare a expresiei sau atenției.\n')
    add('## Configurațiile executate\n')
    add('**A — frozen ROI:** backbone ImageNet înghețat/eval, embedding [10,576], mean pooling, '
        'Linear 576→4, cross-entropy neponderat, Adam 0,001, full batch, max. 100 epoci, '
        'patience 10, seed 42. Configurația capului este aceeași cu Stage12 neponderat.\n')
    add('**B — partial:** inițializare din cel mai bun A; se antrenează numai convoluțiile/SE '
        'din features[11:13] și clasificatorul. Prefixul features[:11], toate ponderile affine și '
        'statisticile BatchNorm rămân înghețate. Adam, backbone LR=1e-5, classifier LR=1e-4, '
        'batch 32, gradient clipping norm=1, max. 8 epoci, patience 3, seed 42, shuffle determinist '
        'seed+epoch. [Referință transfer learning PyTorch](https://docs.pytorch.org/tutorials/beginner/transfer_learning_tutorial.html).\n')
    b=r['variants']['B_partial']['training']
    add(f"B antrenează {b['trainable_parameters']:,}/{b['total_parameters']:,} parametri "
        f"({100*b['trainable_parameters']/b['total_parameters']:.2f}%). Prefixul și toate BatchNorm au fost "
        'verificate neschimbate, iar tail-ul a fost verificat schimbat efectiv.\n')
    add('Cache-ul float32 lossless [10,96,7,7] este exact limita stop-gradient a prefixului frozen/eval. '
        'Nu este o simulare a fine-tuningului: autograd traversează tail-ul, mean pooling și head-ul. '
        'Această optimizare este echivalentă cu prefixul recalculat cât timp prefixul, BatchNorm și '
        'preprocesarea sunt fixe; nu s-au folosit augmentări care ar invalida cache-ul. '
        'Paritatea pe clipuri reale este verificată separat.\n')
    add('Pentru controlul cohortei, configurația full-frame **existentă** Stage12 neponderată a fost '
        'repetată pe aceleași ID-uri train/validation ROI-eligibile, fără hiperparametri noi. '
        'Aceasta este replicarea referinței, nu o a treia configurație nouă. Se raportează separat '
        'și predicțiile originale Stage12 restrânse la validation comun și rezultatele publicate pe toate cele 1.402 clipuri.\n')
    add('## Metrici validation pe cohorta comună\n')
    add(f"n={r['validation_n']}, train n={r['train_n']}. Aceeași cohortă pentru comparațiile următoare.\n")
    add('| Model | Accuracy | Balanced accuracy | Macro-F1 | MAE ↓ |');add('|---|---:|---:|---:|---:|')
    add(row('Dummy comun',r['baseline_majority_common']));add(row('Mediană ordinală comună',r['baseline_ordinal_common']))
    add(row('Full-frame: configurația Stage12, train/val comun',r['matched_fullframe_reference']))
    for name,s in r['original_stage12_on_common_validation'].items():add(row('Stage12 original '+name+'; val comun',s))
    for name,v in r['variants'].items():add(row(name,v['validation']))
    add('\nEarly stopping urmărește macro-F1, balanced accuracy și MAE în ordinea preregistrată; '
        'promovarea cere simultan toate criteriile. Se cer și pragurile originale absolute '
        'macro-F1 ≥0,231364, balanced accuracy ≥0,30, MAE ≤0,396505, pe lângă comparația cu '
        'Dummy/mediană comune (+0,05/+0,05/−0,05) și suportul minim pe clase/persoane. '
        'Attrition nu poate relaxa criteriile. Niciun prag nu a fost schimbat după evaluare.\n')
    for name,item in r['variants'].items():
        s=item['validation'];training=item['training'];add(f'### {name}\n')
        add(f"Acceptare simultană: **{item['acceptance']['passes_validation_gates']}**. "
            f"Best epoch={training.get('best_epoch')}; epoci executate={training.get('epochs')}.\n")
        add('| Clasă | Support | Precision | Recall | F1 |');add('|---|---:|---:|---:|---:|')
        for c,p in s['per_class'].items():add(f"| {c} | {p['support']} | {p['precision']:.6f} | {p['recall']:.6f} | {p['f1']:.6f} |")
        matrix=s['confusion_matrix'];add('\nConfuzie: rânduri adevăr, coloane predicție, 0,1,2,3.\n')
        add('```text\n'+'\n'.join(' '.join(f'{n:5d}' for n in row) for row in matrix)+'\n```\n')
        add(f"Distribuția predicțiilor: {[sum(row[c] for row in matrix) for c in range(4)]}. "
            f"Brier-sum={s['multiclass_brier_sum']:.6f}, log-loss={s['log_loss']:.6f}, ECE top-class={s['ece_10']:.6f}. "
            'Softmax este necalibrat, fără interpretare drept certitudine cognitivă.\n')
    add('### Referința originală Stage12, cohortă completă diferită\n')
    add('Aceste valori sunt context istoric pe n=1402 și nu substituie comparația pe cohorta comună.\n')
    add('| Model original | Accuracy | Balanced accuracy | Macro-F1 | MAE ↓ |');add('|---|---:|---:|---:|---:|')
    for name,item in old['variants'].items():add(row(name,item['validation']))
    add('\nNu există metrici noi de test. Testul oficial a fost consultat anterior și nu poate fi '
        'prezentat ca o confirmare complet independentă a deciziilor curente.\n')
    add('## Valoare adăugată și overfitting\n')
    a_score=r['variants']['A_frozen']['validation'];b_score=r['variants']['B_partial']['validation'];ref=r['matched_fullframe_reference']
    for label,current,previous in [('A − full-frame comun',a_score,ref),('B − A',b_score,a_score)]:
        add(f"{label}: Δaccuracy={current['accuracy']-previous['accuracy']:+.6f}, "
            f"Δbalanced={current['balanced_accuracy']-previous['balanced_accuracy']:+.6f}, "
            f"Δmacro-F1={current['macro_f1']-previous['macro_f1']:+.6f}, ΔMAE={current['ordinal_mae']-previous['ordinal_mae']:+.6f}. "
            'MAE mai mic este favorabil.\n')
    add('Nu se declară un câștig general numai dintr-o metrică. Matricele arată explicit dacă se '
        'favorizează clasele dominante sau cele rare. Schimbarea cohortei este o limitare de acoperire, '
        'chiar dacă evaluarea comună este mai corectă decât compararea unor denominatori diferiți.\n')
    add(f"Recall clase rare 0/1: A={[a_score['per_class'][str(c)]['recall'] for c in [0,1]]}, "
        f"B={[b_score['per_class'][str(c)]['recall'] for c in [0,1]]}. "
        'Aceste valori sunt analizate separat de câștigurile pe clasele dominante.\n')
    add('| B epoch | Train CE în timpul actualizărilor | Validation CE | Val macro-F1 | Val MAE | Wall s | CPU s cumulativ |');add('|---|---:|---:|---:|---:|---:|---:|')
    for h in b['history']:add(f"| {h['epoch']} | {h['train_loss_during_updates']:.6f} | {h['validation_loss']:.6f} | {h['validation']['macro_f1']:.6f} | {h['validation']['ordinal_mae']:.6f} | {h['wall_seconds']:.2f} | {h['cpu_seconds']:.2f} |")
    best=b['history'][b['best_epoch']-1];last=b['history'][-1]
    protocol=read('configs/stage11-acceptance.json');original_dummy=old['baselines']['majority']
    def all_gates(s):
        return (s['macro_f1']>=r['baseline_majority_common']['macro_f1']+protocol['minimum_macro_f1_gain_over_majority']
                and s['balanced_accuracy']>=r['baseline_majority_common']['balanced_accuracy']+protocol['minimum_balanced_accuracy_gain_over_majority']
                and s['ordinal_mae']<=r['baseline_ordinal_common']['ordinal_mae']-protocol['minimum_ordinal_mae_reduction_over_median']
                and s['macro_f1']>=original_dummy['macro_f1']+protocol['minimum_macro_f1_gain_over_majority']
                and s['balanced_accuracy']>=original_dummy['balanced_accuracy']+protocol['minimum_balanced_accuracy_gain_over_majority']
                and s['ordinal_mae']<=original_dummy['ordinal_mae']-protocol['minimum_ordinal_mae_reduction_over_median']
                and min(r['validation_class_counts'])>=protocol['minimum_validation_samples_per_class']
                and r['validation_people']>=protocol['minimum_validation_participants'])
    passing_epochs=[h['epoch'] for h in b['history'] if all_gates(h['validation'])]
    add(f"\nEpoci B care îndeplinesc simultan criteriile: `{passing_epochs}`. "
        'Lista este descriptivă și nu modifică regula de selecție a checkpointului după observarea rezultatelor.\n')
    add(f"\nB s-a oprit prin `{b['stop_reason']}`. CE validation la best={best['validation_loss']:.6f}, "
        f"la ultima epocă={last['validation_loss']:.6f}; macro-F1 best={best['validation']['macro_f1']:.6f}, "
        f"ultima={last['validation']['macro_f1']:.6f}. Istoricul complet A/B păstrează și train loss. "
        'Train CE este media pierderilor în timpul actualizărilor, iar val CE este calculat după epocă; '
        'nu sunt două evaluări simultane ale unui model identic. O scădere train cu degradare validation '
        'este compatibilă cu supraînvățare, nu o demonstrație a unei cauze unice.\n')
    if last['validation_loss']<=best['validation_loss']:
        add('CE validation final nu este mai mare decât la checkpointul ales; această rulare nu arată '
            'o creștere susținută a pierderii validation care să demonstreze supraînvățare severă. '
            'Macro-F1 oscilează, iar decalajul train/validation și degradarea față de best rămân limitări.\n')
    add('## Hardware, buget și verificări\n')
    hw=r['runtime'];add(f"Python {hw['python'].split()[0]}, torch {hw['torch_build']}, torchvision {hw['libraries']['torchvision']}, "
        f"CPU {hw['processor']}, {hw['logical_cpus']} procesoare logice, CUDA indisponibil, RAM total "
        f"{hw['ram_total_bytes']/2**30:.2f} GiB, disponibil la antrenare {hw['ram_available_bytes']/2**30:.2f} GiB. "
        'Se reutilizează venv-ul dedicat `.venv-stage12`; mediul desktop nu a fost modificat.\n')
    add('| Cache | Wall s | NPZ MiB |');add('|---|---:|---:|')
    for name,s in summaries.items():add(f"| {name} | {s['elapsed_seconds']:.2f} | {s['npz_bytes']/2**20:.2f} |")
    add(f"\nA fit={r['variants']['A_frozen']['training']['fit_seconds']:.3f} s; B CPU={b['cpu_seconds']:.2f} s, "
        f"B wall în această rulare={b['wall_seconds_this_run']:.2f} s. B: două fire, batch32, buget 90 minute CPU, "
        'maximum opt epoci, verificat la limitele epocilor. Pauzele mașinii pot crește wall time fără să '
        'consume buget CPU. Nu s-a măsurat vârful RAM al tuturor proceselor.\n')
    add('Checkpointuri imuabile per epocă, cu optimizer, RNG, identitatea datelor și istoric; fișierele '
        'sunt publicate numai după scrierea completă. Resume refuză un protocol sau date schimbate. '
        'Cel mai bun checkpoint B a fost verificat identic cu pachetul exportat; A a fost refitat '
        'determinist cu head identic. Toți parametrii frozen și BatchNorm au fost verificați neschimbați.\n')
    add('| Clip validation | Model | ROI preprocessing s | Model s |');add('|---|---|---:|---:|')
    for item in verified['real_validation_parity']:add(f"| {item['clip_id']} | {item['variant']} | {item['ROI_preprocessing_seconds']:.4f} | {item['model_seconds']:.4f} |")
    add('\nSunt probe CPU pe fișier local, fără încărcarea modelului sau citirea ZIP, nu un benchmark de producție. '
        'Paritatea cache/direct pentru probabilități și clase a trecut pe aceste clipuri. '
        'Logurile `tests-integrated.log` și `tests-trained-native.log` consemnează verificările efectiv rulate. '
        'Testele istorice `tests/test_*.py` nu sunt raportate ca executate.\n')
    for filename in ['tests-integrated.log','tests-trained-native.log']:
        summaries_test=[line for line in (stage/filename).read_text(encoding='utf-8',errors='replace').splitlines() if ' passed' in line and ' in ' in line]
        if summaries_test:add(f"`{filename}`: **{summaries_test[-1]}**.\n")
    add('## Compatibilitate, GRU și validare independentă\n')
    add('ROI apropie intrarea de primitivele faciale P2, însă contractul complet rămâne diferit de '
        'RealPredictor: ImageNet bilinear/center-crop, ID și proveniență noi, zece cadre/10 s, selecție '
        'conservatoare a unei fețe și formatul state_dict/manifest `daisee-roi-mean-v1`. '
        'RealPredictor refuză efectiv pachetele A/B; nu a fost modificat. `RoiPredictor` este adaptorul '
        'P1 separat, fără video IO, numai offline; invalid input nu produce niveluri, model absent '
        'înseamnă MODEL_UNAVAILABLE, iar live=True întoarce LIVE_DISABLED.\n')
    add('Exportul geometric per cadru `measurements.csv` nu poate înlocui pixelii celor zece cadre ROI. '
        'Exporturile, contractele comune și widgeturile aplicației au rămas neatinse.\n')
    add('Cadrele cu mai multe fețe nu sunt acceptate de acest contract. Reutilizarea lui într-un '
        'stream cu mai multe persoane nu este demonstrată de antrenarea DAiSEE. O fereastră P2 live '
        'trebuie să respecte exact eșantionarea, resetul trackerului, disponibilitatea și proveniența; '
        'nu se pot redenumi arbitrar crop-uri deja normalizate sau reface normalizarea.\n')
    chosen=r['selected_offline_variant'];accepted=r['variants'][chosen]['acceptance']['passes_validation_gates']
    add(f"Varianta aleasă pentru inspecție offline este **{chosen}**, acceptare simultană pe validation: **{accepted}**. "
        'Nu este un model promovat sau aprobat pentru UI.\n')
    if accepted:add('Rezultatul justifică pregătirea evaluării independente; un GRU poate fi propus separat, cu același ROI/cohortă și buget preregistrat, după raportarea acestui baseline. Nu a fost executat aici.\n')
    else:add('Criteriile nu sunt îndeplinite: promovarea se oprește, iar un GRU nu este justificat ca pas automat. Întâi trebuie investigate erorile pe clase, disponibilitatea ROI și generalizarea, fără a căuta configurații noi pe testul deja consultat.\n')
    add('Înainte de orice pilot: model/protocol înghețate, lot autorizat suplimentar cu participanți '
        'și sesiuni noi, etichetare independentă, suport suficient pentru toate clasele, metrici și '
        'intervale pe participanți, evaluarea abstention/coverage și a hardware-ului țintă. '
        'Integrarea ar necesita contract P2/P1 comun versionat și teste de paritate, source/run/track/epoch '
        'prin unicul worker AI existent și aprobare explicită pentru UI. Nu se afirmă generalizare '
        'cognitivă sau validare finală din acest validation.\n')
    add('## Pachet, reproducere și propunere de commituri locale\n')
    add('Bundle: `artifacts/stage13/daisee-face-roi-finetuning-1.0.0.zip`. Conține A/B, manifestele '
        'și hashurile, comparațiile, istoricul, codul, testele și dovezile de paritate; fără imagini '
        'ale participanților, videoclipuri sau matricele cache-ului. Acestea din urmă rămân local în '
        'directorul ignorat artifacts. Rapoartele și rezultatele vechi nu sunt suprascrise.\n')
    add('```powershell\n$env:PYTHONPATH=(Join-Path $PWD \'src\')\n$env:OMP_NUM_THREADS=\'1\'\n$env:MKL_NUM_THREADS=\'1\'\n'
        '$py=\'.venv-stage12/Scripts/python.exe\'\n'
        '$weights=\'artifacts/pretrained/mobilenet_v3_small-047dcff4.pth\'\n'
        '& $py -m audience_analysis.video.stage13_cache artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv C:/Users/artio/Downloads/DAiSEE.zip $weights configs/stage13-training.json --split train --workers 4 --out artifacts/stage13/roi-train-v1\n'
        '& $py -m audience_analysis.video.stage13_cache artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv C:/Users/artio/Downloads/DAiSEE.zip $weights configs/stage13-training.json --split validation --workers 4 --out artifacts/stage13/roi-validation-v1\n'
        '& $py -m audience_analysis.ai.stage13_training artifacts/stage13/roi-train-v1 artifacts/stage13/roi-validation-v1 artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv $weights configs/stage13-training.json configs/stage11-acceptance.json artifacts/stage12 --out artifacts/stage13/models-reproduction-NEW\n'
        '```\n')
    add('Nu au fost făcute commituri automate. Propunere pentru revizuire locală: '
        '(1) codul P1/P2, configurația, pipeline-urile și testele ROI/fine-tuning; '
        '(2) raportul și documentarea limitelor. Datele, QA și ponderile mari nu intră în commituri. '
        'Nu s-a executat push sau merge.\n')
    path=root/'docs/ml/daisee-stage13-finetuning.md'
    if path.exists():raise FileExistsError(path)
    path.write_text('\n'.join(lines),encoding='utf-8');print(path)


if __name__=='__main__':main()
