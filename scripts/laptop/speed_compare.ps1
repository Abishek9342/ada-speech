# CPU speed + size of the comparison models, same protocol as ADA's speed line (4 threads, 200 Kathbath
# unseen clips, int8 where the runtime allows, plus a 3-minute joined recording). One process per model so
# peak memory is per model. Results append to logs/speed_compare.jsonl. Run on an otherwise idle laptop.
$ErrorActionPreference = 'Continue'
$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $repo
$env:PYTHONPATH = Join-Path $repo 'src'
$out = 'logs\speed_compare.jsonl'
$log = 'logs\speed_compare.log'
$args0 = @('scripts/stt/benchmark_speed.py', '--list', 'evals/kb_unseen_test_500.txt', '--threads', '4',
           '--limit', '200', '--json-out', $out)
function Run([string]$py, [string]$model) {
    "$(Get-Date -Format s)  start $model" | Add-Content $log
    & $py @args0 --models $model *>> $log
    "$(Get-Date -Format s)  exit $LASTEXITCODE $model" | Add-Content $log
}
Run '.venv\Scripts\python.exe' 'models/ada-stt-base-tamen4d-ct2'
Run '.venv\Scripts\python.exe' 'models/vasista22-whisper-tamil-medium-ct2'
Run '.venv-indic\Scripts\python.exe' 'indicconformer'
Run '.venv\Scripts\python.exe' 'large-v3-turbo'
Run '.venv\Scripts\python.exe' 'large-v3'
"$(Get-Date -Format s)  === SPEED COMPARE DONE" | Add-Content $log
