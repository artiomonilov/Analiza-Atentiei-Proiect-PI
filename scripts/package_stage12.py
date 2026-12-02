"""Versioned offline Stage12 package: actual models and reproducibility evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[1]
SOURCE=[
    'configs/stage12-training.json','docs/ml/daisee-mobilenet-trained.md',
    'src/audience_analysis/video/stage12_cache.py','src/audience_analysis/ai/stage12_training.py',
    'tests/video/test_stage12_cache.py','tests/ai/test_stage12_training.py',
    'scripts/create_stage12_environment.py','scripts/verify_stage12_model.py','scripts/package_stage12.py','scripts/report_stage12.py','scripts/run_stage12.ps1',
]
EVIDENCE=[
    'source-before-stage12.zip','preserved-hashes.json','git-before.json','preflight-integrity.json',
    'environment-provenance.json','requirements.txt','requirements-portable.txt','pip-check.log',
    'native-preflight.json','model-verification.json','cache-summary.json','participant-class-support.json',
    'tests-integrated.log','tests-trained-native.log','extract-train.log','extract-validation.log',
]


def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def bundle(models,output):
    stage=ROOT/'artifacts/stage12';models=Path(models).resolve();output=Path(output).resolve()
    if not models.is_relative_to(stage) or not output.is_relative_to(stage):raise ValueError('Stage12 artifact paths required')
    sidecar=output.with_suffix('.manifest.json')
    if output.exists() or sidecar.exists():raise FileExistsError(output)
    protected=json.loads((stage/'preserved-hashes.json').read_text())
    changed=[name for name,digest in protected.items() if not (ROOT/name).is_file() or sha(ROOT/name)!=digest]
    if changed:raise ValueError('Earlier experiment/source changed: '+repr(changed[:20]))
    verification=json.loads((stage/'model-verification.json').read_text())
    comparison=json.loads((models/'comparison.json').read_text())
    if set(verification['variants'])!=set(comparison['variants']):raise ValueError('Unverified model variants')
    for name,item in comparison['variants'].items():
        if sha(models/name/'manifest.json')!=item['package_manifest_sha256'] or sha(models/name/'weights.pt')!=item['weights_sha256']:
            raise ValueError('Trained package changed')
        flags=verification['variants'][name]
        if not all(flags[n] for n in ['deterministic_head_state_exact_match','validation_probabilities_exact_match','frozen_encoder_matches_official_checkpoint','cpu_package_load']):
            raise ValueError('Incomplete model verification')
    paths=[ROOT/name for name in SOURCE]+[stage/name for name in EVIDENCE]
    paths += [p for p in models.rglob('*') if p.is_file()]
    for split in ['train','validation']:
        paths += [stage/('visual-'+split+'-v1')/'manifest.json',stage/('visual-'+split+'-v1')/'identity.json']
    if not all(p.is_file() for p in paths):raise FileNotFoundError('Missing documentation/evidence')
    files={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}
    manifest={'format':'daisee-mobilenet-mean-offline-bundle-v1','version':'1.0.0',
              'base_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
              'branch':subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),
              'files_sha256':files,'protected_files_unchanged':len(protected),'actual_trained_heads':2,
              'frozen_official_imagenet_backbone':True,'selected_offline_variant':comparison['selected_offline_variant'],
              'test_evaluated':False,'gru_executed':False,'live_enabled':False,'real_predictor_compatible':False,
              'validated_for_attention':False,
              'reproduction_inputs':'Preserved repository, original local DAiSEE archive, original checkpoint, original P2 cohort; hashes in preflight-integrity.json',
              'raw_media_included':False,'embedding_arrays_included':False}
    with zipfile.ZipFile(output,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in paths:z.write(p,p.relative_to(ROOT).as_posix())
        z.writestr('stage12-bundle-manifest.json',json.dumps(manifest,indent=2,ensure_ascii=False))
    with zipfile.ZipFile(output) as z:
        if z.testzip() is not None:raise ValueError('ZIP CRC failure')
        for name,digest in files.items():
            if hashlib.sha256(z.read(name)).hexdigest()!=digest:raise ValueError('ZIP payload changed')
    final={**manifest,'bundle_sha256':sha(output),'bundle_bytes':output.stat().st_size}
    sidecar.write_text(json.dumps(final,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'bundle':str(output),'sha256':final['bundle_sha256'],'bytes':final['bundle_bytes'],'protected_files':len(protected)}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('models');p.add_argument('--out',required=True)
    a=p.parse_args();bundle(a.models,a.out)
