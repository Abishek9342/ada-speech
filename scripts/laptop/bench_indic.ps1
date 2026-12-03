# Launch benchmark, IndicConformer stream (2026-12-03): AI4Bharat IndicConformer-600M (RNNT) vs ADA 4d, CPU, in
# .venv-indic. The HF repo is gated: retries every 20 min until the owner's access is approved (gives up at 19:00).
$log = 'C:\Users\ai_en\Projects\ada-speech\logs\bench_indic.log'
$state = 'C:\ada-data\bench_indic_state'; New-Item -ItemType Directory -Force $state | Out-Null
$ErrorActionPreference = 'Continue'
$repo = 'C:\Users\ai_en\Projects\ada-speech'
Set-Location $repo
$runs = Join-Path $repo 'runs'; New-Item -ItemType Directory -Force $runs | Out-Null
$results = Join-Path $repo 'logs\bench_results.jsonl'
$ours = 'models/ada-stt-base-tamen4d-ct2'
function Write-Log($m) { "$(Get-Date -Format s)  $m" | Out-File -Append -Encoding utf8 $log }
function Test-Done([string]$s) { Test-Path (Join-Path $state "$s.done") }
function Set-Done([string]$s) { New-Item -ItemType File -Force (Join-Path $state "$s.done") | Out-Null }
function Invoke-Eval([string]$py, [string]$name, [string[]]$a) {
    if (Test-Done $name) { return }
    $out = Join-Path $runs "bench-$name.txt"
    & $py -X utf8 scripts/stt/evaluate.py @a --json-out $results --save-dir "logs/bench_transcripts/$name" *> $out
    $code = $LASTEXITCODE; Write-Log "[$name] exit $code"
    Get-Content $out | Where-Object { $_ -match 'CER|vs models|Error|Traceback|^\S+\s+[\d.]+\s+[\d.]+' -and $_ -notmatch 'it/s' } | Select-Object -Last 16 | ForEach-Object { "    $_" } | Out-File -Append -Encoding utf8 $log
    if ($code -eq 0) { Set-Done $name }
}
$lists = [ordered]@{}
foreach ($s in 'kb_unseen_test_500', 'mile_unseen_test_500', 'cv_test_500', 'kb_known_300', 'mile_known_300', 'fleurs_all_300', 'fleurs_nodigits_all') { $lists["ta-$s"] = @('--list', "evals/$s.txt", '--language', 'ta') }
$lists['ta-fleurs-digitwords'] = @('--list', 'evals/fleurs_all_300.txt', '--language', 'ta', '--digits-to-words')
foreach ($d in 'telephone', 'noise10', 'telephone_noise') { $lists["ta-kb_unseen-$d"] = @('--list', 'evals/kb_unseen_test_500.txt', '--language', 'ta', '--degrade', $d) }
$lists['ta-mile_unseen-telephone'] = @('--list', 'evals/mile_unseen_test_500.txt', '--language', 'ta', '--degrade', 'telephone')
$py = Join-Path $repo '.venv-indic\Scripts\python.exe'
$env:PYTHONPATH = Join-Path $repo 'src'
Write-Log "=== BENCH INDIC START (PID $PID)"
while ($true) {
    & $py -c "from huggingface_hub import hf_hub_download as d; d('ai4bharat/indic-conformer-600m-multilingual','config.json')" *> $null
    if ($LASTEXITCODE -eq 0) { Write-Log 'gated access OK'; break }
    if ((Get-Date).Hour -ge 19) { Write-Log 'no access by 19:00: giving up'; exit 1 }
    Write-Log 'no access yet (owner must accept terms on HF): retry in 20 min'; Start-Sleep -Seconds 1200
}
foreach ($k in $lists.Keys) { Invoke-Eval $py "indic-$k" ($lists[$k] + @('--models', $ours, 'indicconformer')) }
Invoke-Eval $py 'indic-nonspeech' @('--list', 'evals/nonspeech.txt', '--language', 'ta', '--models', $ours, 'indicconformer')
Write-Log "=== BENCH INDIC DONE"