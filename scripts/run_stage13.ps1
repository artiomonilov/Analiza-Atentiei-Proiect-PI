param([int]$MaximumWaitMinutes=2160)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:PYTHONPATH=Join-Path $PWD 'src'
$env:OMP_NUM_THREADS='2'
$env:MKL_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='1'
$env:TEMP=Join-Path $PWD 'artifacts/stage12/tmp'
$env:TMP=$env:TEMP
$pythonStage13=Join-Path $PWD '.venv-stage12/Scripts/python.exe'
$weightsStage13='artifacts/pretrained/mobilenet_v3_small-047dcff4.pth'
$deadlineStage13=(Get-Date).AddMinutes($MaximumWaitMinutes)
while (-not ((Test-Path artifacts/stage13/roi-train-v1/manifest.json) -and (Test-Path artifacts/stage13/roi-validation-v1/manifest.json))) {
    if ((Get-Date) -gt $deadlineStage13) { throw 'Completed ROI caches not available; no training started.' }
    Start-Sleep -Seconds 5
}
& $pythonStage13 -u -m audience_analysis.ai.stage13_training artifacts/stage13/roi-train-v1 artifacts/stage13/roi-validation-v1 artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv $weightsStage13 configs/stage13-training.json configs/stage11-acceptance.json artifacts/stage12 --out artifacts/stage13/models-v1 *> artifacts/stage13/training.log
if ($LASTEXITCODE -ne 0) { throw 'Stage13 training failed; inspect training.log.' }
& $pythonStage13 scripts/verify_stage13.py artifacts/stage13/models-v1 artifacts/stage13/roi-train-v1 artifacts/stage13/roi-validation-v1 artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv $weightsStage13 configs/stage13-training.json C:/Users/artio/Downloads/DAiSEE.zip --out artifacts/stage13/model-verification.json *> artifacts/stage13/model-verification.log
if ($LASTEXITCODE -ne 0) { throw 'Actual ROI package verification failed.' }
$env:STAGE13_CHECKPOINT=Join-Path $PWD $weightsStage13
$comparisonStage13=Get-Content artifacts/stage13/models-v1/comparison.json -Raw | ConvertFrom-Json
$env:STAGE13_MODEL=Join-Path $PWD ('artifacts/stage13/models-v1/'+$comparisonStage13.selected_offline_variant)
& $pythonStage13 -m pytest -q -rs tests/video/test_face_roi.py tests/ai/test_roi_model.py tests/ai/test_stage13_training.py --basetemp=artifacts/stage13/pytest-trained-native *> artifacts/stage13/tests-trained-native.log
if ($LASTEXITCODE -ne 0) { throw 'Native ROI tests failed.' }
[ordered]@{status='models_verified';selected_offline_variant=$comparisonStage13.selected_offline_variant;test_evaluated=$false;gru_executed=$false;live_enabled=$false} | ConvertTo-Json | Set-Content artifacts/stage13/workflow-models-complete.json
