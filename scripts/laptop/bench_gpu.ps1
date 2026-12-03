# Launch benchmark, GPU stream (2026-12-03): ADA 4d vs stock Whisper base/small/large-v3/large-v3-turbo and
# vasista22/whisper-tamil-medium, all through the same faster-whisper path (beam 5, VAD, 15 s chunks), fp16 on the
# laptop GPU so the big models finish in a day. ADA's CPU int8 numbers stay in the model card; these are for ranking.
$log = 'C:\Users\ai_en\Projects\ada-speech\logs\bench_gpu.log'
$state = 'C:\ada-data\bench_gpu_state'; New-Item -ItemType Directory -Force $state | Out-Null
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
$sp = Join-Path $repo '.venv\Lib\site-packages\nvidia'
$env:PATH = "$sp\cublas\bin;$sp\cudnn\bin;" + $env:PATH
$py = Join-Path $repo '.venv\Scripts\python.exe'
Write-Log "=== BENCH GPU START (PID $PID)"
$vas = 'models/vasista22-whisper-tamil-medium-ct2'
if (-not (Test-Path "$vas\model.bin")) {
    & (Join-Path $repo '.venv\Scripts\ct2-transformers-converter.exe') --model vasista22/whisper-tamil-medium --output_dir $vas --quantization float16 --copy_files tokenizer.json preprocessor_config.json *> (Join-Path $runs 'bench-vasista-convert.txt')
    Write-Log "[vasista22 convert] exit $LASTEXITCODE"
}
$models = @($ours, 'large-v3', 'large-v3-turbo', 'small', 'base')
if (Test-Path "$vas\model.bin") { $models += $vas }
foreach ($k in $lists.Keys) { Invoke-Eval $py "gpu-$k" ($lists[$k] + @('--device', 'cuda', '--models') + $models) }
Invoke-Eval $py 'gpu-en-svarah' @('--list', 'evals/en_svarah_500.txt', '--language', 'en', '--device', 'cuda', '--models', $ours, 'large-v3', 'large-v3-turbo', 'small', 'base')
Invoke-Eval $py 'gpu-en-fleurs' @('--list', 'evals/en_fleurs_all_300.txt', '--language', 'en', '--device', 'cuda', '--models', $ours, 'large-v3', 'large-v3-turbo', 'small', 'base')
Invoke-Eval $py 'gpu-nonspeech' (@('--list', 'evals/nonspeech.txt', '--language', 'ta', '--device', 'cuda', '--models') + $models)
Write-Log "=== BENCH GPU DONE"