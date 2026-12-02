"""Bundle the offline experiment, after verifying preservation; never includes DAiSEE media."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[1]
NEW_FILES=[
    'configs/stage11-acceptance.json',
    'docs/ml/daisee-failure-analysis.md','docs/ml/daisee-video-baseline.md',
    'src/audience_analysis/ai/stage11_analysis.py','src/audience_analysis/ai/video_representation.py',
    'src/audience_analysis/ai/visual_experiment.py','src/audience_analysis/video/cache_embeddings.py',
    'src/audience_analysis/video/visual_sampling.py',
    'tests/ai/test_stage11_analysis.py','tests/ai/test_video_representation.py',
    'scripts/verify_stage11_reproduction.py','scripts/package_stage11.py',
]
EVIDENCE=[
    'preserved-hashes.json','source-before-stage11.zip','visual-resource-status.json',
    'quality-extra.json','real-video-preprocessing.json','timestamp-ffprobe.json',
    'tests-final-path.log','tests-native-final3.log','tests-target-final.log','blocked-visual-cache.log',
    'geometry-reproduction.json','runtime-and-run-summary.json','native-runtime.json',
]


def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def bundle(results,output):
    results=Path(results).resolve();output=Path(output).resolve()
    stage=ROOT/'artifacts/stage11'
    if not results.is_relative_to(stage) or not output.is_relative_to(stage):raise ValueError('Stage11 artifact paths required')
    if output.exists():raise FileExistsError(output)
    sidecar=output.with_suffix('.manifest.json')
    if sidecar.exists():raise FileExistsError(sidecar)
    preserved=json.loads((stage/'preserved-hashes.json').read_text())
    changed=[name for name,digest in preserved.items() if not (ROOT/name).is_file() or sha(ROOT/name)!=digest]
    if changed:raise ValueError('Protected earlier files changed: '+repr(changed[:20]))
    experiment=json.loads((results/'experiment-manifest.json').read_text())
    for name,digest in experiment['payload_sha256'].items():
        path=(results/name).resolve()
        if not path.is_relative_to(results) or sha(path)!=digest:raise ValueError('Changed model payload: '+name)
    reproduced=json.loads((stage/'geometry-reproduction.json').read_text())
    if len(reproduced['models_verified'])!=14 or reproduced['manifest_sha256']!=sha(results/'experiment-manifest.json'):
        raise ValueError('A verified model reproduction report is required')
    paths=[ROOT/name for name in NEW_FILES]+[stage/name for name in EVIDENCE]+[p for p in results.iterdir() if p.is_file()]
    for path in paths:
        if not path.is_file():raise FileNotFoundError(path)
    files={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}
    manifest={'format':'stage11-offline-bundle-v1','version':'1.0.0',
              'base_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
              'branch':subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),
              'protected_files_verified':len(preserved),'files_sha256':files,
              'real_trained_geometry_models':14,'real_trained_visual_model':False,'gru_executed':False,
              'live_enabled':False,'validated_for_attention':False,
              'prerequisites':'Original integrated repository/local feature dataset and old model package identified by SHA; no media redistribution',
              'visual_blocker':'Local official MobileNetV3 Small pretrained checkpoint unavailable',
              'test_role':'Previously consulted; no new test scoring'}
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for path in paths:archive.write(path,path.relative_to(ROOT).as_posix())
        archive.writestr('stage11-bundle-manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2))
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() is not None:raise ValueError('Bundle CRC failed')
        for name,digest in files.items():
            if hashlib.sha256(archive.read(name)).hexdigest()!=digest:raise ValueError('Bundle verification failed: '+name)
    sidecar.write_text(json.dumps({**manifest,'bundle_sha256':sha(output),'bundle_bytes':output.stat().st_size},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'bundle':str(output),'sha256':sha(output),'protected_files_verified':len(preserved),'payload_files':len(files)}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--results',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();bundle(a.results,a.out)
