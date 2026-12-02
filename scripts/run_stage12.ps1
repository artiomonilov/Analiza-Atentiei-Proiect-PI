param([int]$MaximumWaitMinutes = 240)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:PYTHONPATH = Join-Path $PWD 'src'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:TEMP = Join-Path $PWD 'artifacts/stage12/tmp'
$env:TMP = $env:TEMP
$pythonStage12 = Join-Path $PWD '.venv-stage12/Scripts/python.exe'
$checkpointStage12 = 'artifacts/pretrained/mobilenet_v3_small-047dcff4.pth'
$deadlineStage12 = (Get-Date).AddMinutes($MaximumWaitMinutes)
while (-not ((Test-Path 'artifacts/stage12/visual-train-v1/manifest.json') -and (Test-Path 'artifacts/stage12/visual-validation-v1/manifest.json'))) {
    if ((Get-Date) -gt $deadlineStage12) { throw 'Timed out waiting for the completed primary caches; no training started.' }
    Start-Sleep -Seconds 5
}
& $pythonStage12 -m audience_analysis.ai.stage12_training artifacts/stage12/visual-train-v1 artifacts/stage12/visual-validation-v1 artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv $checkpointStage12 configs/stage12-training.json configs/stage11-acceptance.json artifacts/daisee/engagement-model-v1 --out artifacts/stage12/mean-models-v1 *> artifacts/stage12/train-heads.log
if ($LASTEXITCODE -ne 0) { throw 'Real head training failed; inspect train-heads.log.' }
& $pythonStage12 scripts/verify_stage12_model.py artifacts/stage12/mean-models-v1 artifacts/stage12/visual-train-v1 artifacts/stage12/visual-validation-v1 artifacts/daisee/manifest.json artifacts/daisee/p2-features-final-v1/features.csv $checkpointStage12 C:/Users/artio/Downloads/DAiSEE.zip --out artifacts/stage12/model-verification.json *> artifacts/stage12/model-verification.log
if ($LASTEXITCODE -ne 0) { throw 'Model reproduction/inference verification failed.' }
$comparisonStage12 = Get-Content artifacts/stage12/mean-models-v1/comparison.json -Raw | ConvertFrom-Json
$env:STAGE12_CHECKPOINT = Join-Path $PWD $checkpointStage12
$env:STAGE12_MODEL = Join-Path $PWD ('artifacts/stage12/mean-models-v1/' + $comparisonStage12.selected_offline_variant)
& $pythonStage12 -m pytest -q -rs tests/ai/test_stage11_analysis.py tests/ai/test_video_representation.py tests/ai/test_stage12_training.py tests/video/test_stage12_cache.py --basetemp=artifacts/stage12/pytest-trained-native *> artifacts/stage12/tests-trained-native.log
if ($LASTEXITCODE -ne 0) { throw 'Trained native tests failed.' }
& $pythonStage12 scripts/report_stage12.py *> artifacts/stage12/report-generation.log
if ($LASTEXITCODE -ne 0) { throw 'Report generation failed.' }
& $pythonStage12 scripts/package_stage12.py artifacts/stage12/mean-models-v1 --out artifacts/stage12/daisee-mobilenet-mean-1.0.0.zip *> artifacts/stage12/package-verification.log
if ($LASTEXITCODE -ne 0) { throw 'Preservation/package verification failed.' }
[ordered]@{ status='complete'; selected_offline_variant=$comparisonStage12.selected_offline_variant; test_evaluated=$false; gru_executed=$false; live_enabled=$false } | ConvertTo-Json | Set-Content artifacts/stage12/workflow-complete.json
