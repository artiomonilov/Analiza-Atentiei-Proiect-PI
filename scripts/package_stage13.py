"""Verify preservation and bundle two real ROI models, without participant images."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[1]
SOURCE=['configs/stage13-training.json','docs/ml/daisee-stage13-finetuning.md',
        'src/audience_analysis/video/face_roi.py','src/audience_analysis/video/stage13_cache.py',
        'src/audience_analysis/ai/roi_model.py','src/audience_analysis/ai/stage13_training.py',
        'tests/video/test_face_roi.py','tests/ai/test_roi_model.py','tests/ai/test_stage13_training.py',
        'scripts/stage13_inspect.py','scripts/run_stage13.ps1','scripts/verify_stage13.py',
        'scripts/report_stage13.py','scripts/package_stage13.py','scripts/finalize_stage13.ps1']
EVIDENCE=['integrity.json','preserved-hashes.json','source-before-stage13.zip','git-before.json','visual-preflight.json',
          'roi-audit-summary.json','model-verification.json','tests-integrated.log','tests-trained-native.log',
          'tests-preflight-v2.log','tests-training-preflight.log','training.log','extract-train.log','extract-validation.log']


def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def bundle(models,output):
    stage=ROOT/'artifacts/stage13';models=Path(models).resolve();output=Path(output).resolve()
    if not models.is_relative_to(stage) or not output.is_relative_to(stage):raise ValueError('Stage13 paths required')
    sidecar=output.with_suffix('.manifest.json')
    if output.exists() or sidecar.exists():raise FileExistsError(output)
    protected=json.loads((stage/'preserved-hashes.json').read_text())
    changes=[name for name,digest in protected.items() if not (ROOT/name).is_file() or sha(ROOT/name)!=digest]
    if changes:raise ValueError('Prior experiment/source changed: '+repr(changes[:20]))
    comparison=json.loads((models/'comparison.json').read_text());verified=json.loads((stage/'model-verification.json').read_text())
    if set(comparison['variants'])!={'A_frozen','B_partial'} or set(verified['variants'])!={'A_frozen','B_partial'}:
        raise ValueError('Expected exactly two new verified configurations')
    if not verified['A_encoder_matches_official'] or not verified['B_frozen_parameters_and_all_BN_unchanged_from_A']:
        raise ValueError('Frozen state verification missing')
    for name,item in comparison['variants'].items():
        if sha(models/name/'manifest.json')!=item['manifest_sha256'] or sha(models/name/'weights.pt')!=item['weights_sha256']:
            raise ValueError('Model package changed')
        if not verified['variants'][name]['validation_classification_exact_match']:raise ValueError('Inference parity missing')
    paths=[ROOT/name for name in SOURCE]+[stage/name for name in EVIDENCE]
    paths += [p for p in models.rglob('*') if p.is_file() and 'B-epochs' not in p.parts]
    epoch_files=sorted((models/'B-epochs').glob('epoch-*.pt'))
    best_epoch=comparison['variants']['B_partial']['training']['best_epoch']
    paths += sorted({models/'B-epochs'/f'epoch-{best_epoch:03d}.pt',epoch_files[-1]})
    paths += list((models/'B-epochs').glob('epoch-*.json'))
    for split in ['train','validation']:
        paths += [stage/f'roi-{split}-v1/manifest.json',stage/f'roi-{split}-v1/identity.json']
    for name in ['requirements.txt','requirements-portable.txt','environment-provenance.json']:
        paths.append(ROOT/'artifacts/stage12'/name)
    if not all(p.is_file() for p in paths):raise FileNotFoundError('Required source/report/evidence missing')
    files={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(set(paths))}
    manifest={'format':'daisee-face-roi-finetuning-offline-v1','version':'1.0.0',
              'base_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
              'branch':subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),
              'protected_files_unchanged':len(protected),'files_sha256':files,
              'new_configurations':['A_frozen','B_partial'],'existing_reference_replication':'unchanged Stage12 unweighted head on common cohort',
              'selected_offline_variant':comparison['selected_offline_variant'],'live_enabled':False,
              'roi_detector_asset':verified['roi_detector_asset'],
              'real_predictor_compatible':False,'validated_for_attention':False,'test_evaluated':False,'gru_executed':False,
              'participant_images_included':False,'raw_video_included':False,'prefix_arrays_included':False,
              'other_epoch_checkpoint_sha256':{p.name:sha(p) for p in epoch_files}}
    with zipfile.ZipFile(output,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path in sorted(set(paths)):z.write(path,path.relative_to(ROOT).as_posix())
        z.writestr('stage13-bundle-manifest.json',json.dumps(manifest,indent=2,ensure_ascii=False))
    with zipfile.ZipFile(output) as z:
        if z.testzip() is not None:raise ValueError('Bundle CRC failed')
        for name,digest in files.items():
            if hashlib.sha256(z.read(name)).hexdigest()!=digest:raise ValueError('Payload hash failed')
    final={**manifest,'bundle_sha256':sha(output),'bundle_bytes':output.stat().st_size}
    sidecar.write_text(json.dumps(final,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'bundle':str(output),'sha256':final['bundle_sha256'],'bytes':final['bundle_bytes'],'protected_files':len(protected)}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('models');p.add_argument('--out',required=True)
    a=p.parse_args();bundle(a.models,a.out)
