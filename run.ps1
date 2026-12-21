$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot 'backend')

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    throw 'uv is required. Install it from https://docs.astral.sh/uv/getting-started/installation/.'
}

uv sync --locked
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uv run uvicorn app.main:app --reload
exit $LASTEXITCODE
