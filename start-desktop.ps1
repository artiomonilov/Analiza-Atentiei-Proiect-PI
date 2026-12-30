param(
    [string]$Python = "",
    [string]$Model = "",
    [string]$OutputDir = "",
    [string]$OrientationConfig = ""
)
$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
if (-not $Python) {
    $candidates = @(
        (Join-Path $projectRoot '.venv-local\Scripts\python.exe'),
        (Join-Path $projectRoot '.venv\Scripts\python.exe'),
        (Join-Path $projectRoot '.venv-completion\Scripts\python.exe'),
        (Join-Path (Split-Path $projectRoot -Parent) '.venv-completion\Scripts\python.exe')
    )
    $Python = $candidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
}
if (-not $Python) { throw 'Alege un venv existent cu -Python <calea python.exe>. Nu s-au instalat dependente.' }
if (-not $Model) {
    $Model = Join-Path $projectRoot 'models\face_landmarker.task'
    $sharedModel = Join-Path (Split-Path $projectRoot -Parent) 'models\face_landmarker.task'
    if (-not (Test-Path -LiteralPath $Model -PathType Leaf) -and (Test-Path -LiteralPath $sharedModel -PathType Leaf)) { $Model = $sharedModel }
}
if (-not $OutputDir) { $OutputDir = Join-Path $projectRoot 'artifacts\ui-runs' }
$env:PYTHONPATH = Join-Path $projectRoot 'src'
$env:PYTHONUTF8 = '1'
Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
Push-Location $projectRoot
try {
    $desktopArgs = @('-m', 'audience_analysis', '--ui', '--face-landmarker-model', $Model, '--output-dir', $OutputDir)
    if ($OrientationConfig) { $desktopArgs += @('--orientation-config', $OrientationConfig) }
    & $Python @desktopArgs
    $programExitCode = $LASTEXITCODE
} finally { Pop-Location }
exit $programExitCode
