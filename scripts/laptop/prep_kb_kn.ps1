# Kathbath Kannada prep + audit (same options as Tamil kb2-ta), output data/stt/kb-kn.
# Runs below-normal priority so run 4b's evals keep the CPU. Re-entrant: converted audio is skipped on rerun;
# writes logs/kn_prep.done on success. Log: logs/kn_prep.log
$ErrorActionPreference = 'Continue'
$repo = 'C:\Users\ai_en\Projects\ada-speech'
$py   = Join-Path $repo '.venv\Scripts\python.exe'
$log  = Join-Path $repo 'logs\kn_prep.log'
$done = Join-Path $repo 'logs\kn_prep.done'
$lock = 'C:\ada-data\prep_kb_kn.lock'
function Write-Log($m) { "$(Get-Date -Format s)  $m" | Out-File -Append -Encoding utf8 $log }
if (Test-Path $done) { exit 0 }
if (Test-Path $lock) { if (Get-Process -Id (Get-Content $lock) -ErrorAction SilentlyContinue) { exit 0 } }
$PID | Out-File -Encoding ascii $lock
(Get-Process -Id $PID).PriorityClass = 'BelowNormal'
Set-Location $repo
$env:PYTHONIOENCODING = 'utf-8'

function Invoke-Py($name, $argList) {
    Write-Log "[$name] start: $($argList -join ' ')"
    & $py @argList 2>&1 | ForEach-Object { "$_" } | Out-File -Append -Encoding utf8 $log
    Write-Log "[$name] exit $LASTEXITCODE"
    return $LASTEXITCODE
}

Write-Log "=== KATHBATH KANNADA PREP START (PID $PID)"
$rc = Invoke-Py 'kb-kn-prep' @('scripts/stt/prepare_data.py', '--format', 'kathbath', '--src', 'C:\ada-data\raw\kathbath\kannada',
    '--out', 'data/stt/kb-kn', '--holdout-speakers', '16',
    '--drop-digit-clips', '--dedupe-test-sentences', '--min-seconds', '1', '--punctuation', 'none')
if ($rc -eq 0) {
    $rc = Invoke-Py 'kb-kn-audit' @('scripts/stt/audit_data.py', '--data', 'data/stt/kb-kn', '--language', 'kn')
    if ($rc -eq 0) { New-Item -ItemType File -Force $done | Out-Null; Write-Log "=== KATHBATH KANNADA PREP DONE" }
}
if ($rc -ne 0) { Write-Log "=== KATHBATH KANNADA PREP FAILED (exit $rc)" }
Remove-Item $lock -Force -ErrorAction SilentlyContinue
