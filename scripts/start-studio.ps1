param(
    [int]$Port = 8000,
    [string]$BindHost = "127.0.0.1"
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Get-Item $PSScriptRoot).Parent.FullName
Push-Location $RepoRoot

try {
    $venvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
    if (-not (Test-Path $venvPython)) {
        throw "Ambiente .venv não encontrado. Consulte o README.md para criar o ambiente."
    }

    $distIndex = Join-Path $RepoRoot "frontend\dist\index.html"
    if (-not (Test-Path $distIndex)) {
        Write-Host "[GFZ Studio] Compilando frontend..." -ForegroundColor Cyan
        cmd /c "cd /d `"$RepoRoot\frontend`" && pnpm build"
    }

    $sampleVideo = Join-Path $RepoRoot "data\outputs\real_broadcast_sample_annotated.mp4"
    if (-not (Test-Path $sampleVideo)) {
        Write-Host "[GFZ Studio] Preparando clipe real de demonstração..." -ForegroundColor Cyan
        & $venvPython scripts/fetch_sample_match.py
    }

    Write-Host "==========================================================" -ForegroundColor Green
    Write-Host " GFZ Scout Studio pronto em http://${BindHost}:${Port}" -ForegroundColor Green
    Write-Host "==========================================================" -ForegroundColor Green
    & $venvPython -m uvicorn gfz_scout.web:app --host $BindHost --port $Port
}
finally {
    Pop-Location
}
