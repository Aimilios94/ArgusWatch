# The check gate from PowerShell: scripts\gate.ps1 [options] [-- pytest args]. See scripts/gate.py.
$root = Split-Path -Parent $PSScriptRoot
& uv run --frozen --project $root python (Join-Path $PSScriptRoot 'gate.py') @args
exit $LASTEXITCODE
