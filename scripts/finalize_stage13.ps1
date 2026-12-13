param([int]$MaximumWaitMinutes=2160)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$deadlineFinalize13=(Get-Date).AddMinutes($MaximumWaitMinutes)
while (-not (Test-Path artifacts/stage13/workflow-models-complete.json)) {
    if ((Get-Date) -gt $deadlineFinalize13) { throw 'Models/native verification not complete; report/bundle not generated.' }
    Start-Sleep -Seconds 5
}
$pythonFinalize13=Join-Path $PWD '.venv-stage12/Scripts/python.exe'
& $pythonFinalize13 scripts/report_stage13.py *> artifacts/stage13/report-generation.log
if ($LASTEXITCODE -ne 0) { throw 'Stage13 report generation failed.' }
& $pythonFinalize13 scripts/package_stage13.py artifacts/stage13/models-v1 --out artifacts/stage13/daisee-face-roi-finetuning-1.0.0.zip *> artifacts/stage13/package-verification.log
if ($LASTEXITCODE -ne 0) { throw 'Stage13 preservation/package verification failed.' }
[ordered]@{status='complete';test_evaluated=$false;gru_executed=$false;live_enabled=$false;commit_executed=$false;push_executed=$false;merge_executed=$false} | ConvertTo-Json | Set-Content artifacts/stage13/workflow-complete.json
