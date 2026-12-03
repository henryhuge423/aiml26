param([int]$Port = 8000)
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
& "$PSScriptRoot/training_python.cmd" -m uvicorn app.server:app --host 127.0.0.1 --port $Port
exit $LASTEXITCODE
