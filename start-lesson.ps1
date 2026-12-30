param(
    [string]$Python = "",
    [string]$Model = "",
    [string]$OutputDir = "artifacts\ui-runs",
    [string]$OrientationConfig = "configs\orientation_quick.json",
    [string]$EngagementModel = "",
    [switch]$Check
)
$ErrorActionPreference = "Stop"
$oldPath = $env:PYTHONPATH
$oldUtf = $env:PYTHONUTF8
$oldQt = $env:QT_QPA_PLATFORM
Push-Location -LiteralPath $PSScriptRoot
try {
    if (-not (Test-Path -LiteralPath "sesiune_video\stats.py" -PathType Leaf)) { throw "Lipseste modulul sesiune_video. Extrage extensia langa start-session.ps1." }
    if (-not (Test-Path -LiteralPath 'src\audience_analysis\ui\studio.py' -PathType Leaf)) {
        throw 'Extrage extensia langa start-desktop.ps1, in proiectul cu Orientare_UI deja aplicat.'
    }
    if (-not $Python) {
        $candidates = @(
            (Join-Path $PSScriptRoot '.venv-local\Scripts\python.exe'),
            (Join-Path $PSScriptRoot '.venv\Scripts\python.exe'),
            (Join-Path $PSScriptRoot '.venv-completion\Scripts\python.exe'),
            (Join-Path (Split-Path $PSScriptRoot -Parent) '.venv-completion\Scripts\python.exe')
        )
        $Python = $candidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
    }
    if (-not $Python) { throw 'Alege mediul existent cu -Python <calea python.exe>.' }
    if (-not $Model) {
        $Model = Join-Path $PSScriptRoot 'models\face_landmarker.task'
        $shared = Join-Path (Split-Path $PSScriptRoot -Parent) 'models\face_landmarker.task'
        if (-not (Test-Path -LiteralPath $Model -PathType Leaf) -and (Test-Path -LiteralPath $shared -PathType Leaf)) {
            $Model = $shared
        }
    }
    $env:PYTHONPATH = Join-Path $PSScriptRoot 'src'
    $env:PYTHONUTF8 = '1'
    Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
    $launch = @('-m','lectie_video','--model',$Model,'--output-dir',$OutputDir,'--orientation-config',$OrientationConfig)
    if ($EngagementModel) { $launch += @('--engagement-model',$EngagementModel) }
    if ($Check) { $launch += '--check' }
    & $Python @launch
    $code = $LASTEXITCODE
} finally {
    Pop-Location
    $env:PYTHONPATH = $oldPath
    $env:PYTHONUTF8 = $oldUtf
    $env:QT_QPA_PLATFORM = $oldQt
}
exit $code
