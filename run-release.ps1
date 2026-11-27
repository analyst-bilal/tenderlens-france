param(
    [string]$Source = (Join-Path $PSScriptRoot '../../Datasets/decp-2025-official.csv'),
    [string]$Python = (Join-Path $PSScriptRoot '.venv/Scripts/python.exe'),
    [string]$Output = (Join-Path $PSScriptRoot 'output/annual'),
    [switch]$Resume
)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    if (!(Test-Path -LiteralPath $Python)) {
        $base = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python313/python.exe'
        if (!(Test-Path -LiteralPath $base)) { $base = 'python' }
        & $base -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed' }
    }
    & $Python verify.py
    if ($LASTEXITCODE -ne 0) { throw 'Pilot verification failed' }
    & $Python -m unittest -v test_annual test_release
    if ($LASTEXITCODE -ne 0) { throw 'Annual tests failed' }
    $arguments = @('annual.py', $Source, '--output', $Output)
    if ($Resume) { $arguments += '--resume' }
    & $Python @arguments
    if ($LASTEXITCODE -ne 0) { throw 'Annual release build or checkpoint validation failed' }
    & $Python verify_release.py $Output
    if ($LASTEXITCODE -ne 0) { throw 'Independent release reconciliation failed' }
} finally {
    Pop-Location
}
