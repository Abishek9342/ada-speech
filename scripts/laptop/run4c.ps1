# Run 4c chain (2026-12-01): continue run 4b on Tamil + ~10% LibriSpeech English (tamen4c), 16,000 steps.
# Re-entrant: the logon Scheduled Task "ADA night2 resume" restarts it after a Windows restart; finished steps are
# skipped via markers in C:\ada-data\run4c_state, and training always resumes from its last checkpoint.
# Steps: wait for AC power -> train (heat pause, speed check, one crash retry) -> export -> wait for night2's
# evals to finish (no overlapping CPU evals) -> fixed-list evals -> results table.
$ErrorActionPreference = 'Continue'
$repo  = 'C:\Users\ai_en\Projects\ada-speech'
$py    = Join-Path $repo '.venv\Scripts\python.exe'
$log   = Join-Path $repo 'logs\run4c.log'
$runs  = Join-Path $repo 'runs'
$state = 'C:\ada-data\run4c_state'
$lock  = Join-Path $state 'run4c.pid'
$cfg   = 'configs/stt/whisper-base-tamen4c-8gb.yaml'
$total = 16000
Set-Location $repo
New-Item -ItemType Directory -Force $runs, $state | Out-Null
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'

function Write-Log($m) { "$(Get-Date -Format s)  $m" | Out-File -Append -Encoding utf8 $log }
if (Test-Path $lock) {
    $old = [int](Get-Content $lock -Raw)
    if (Get-Process -Id $old -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -eq 'powershell' }) { exit 0 }
}
"$PID" | Out-File -Encoding ascii $lock
function Test-Done([string]$step) { Test-Path (Join-Path $state "$step.done") }
function Set-Done([string]$step) { New-Item -ItemType File -Force (Join-Path $state "$step.done") | Out-Null }
function Invoke-Py([string]$name, [string[]]$pyArgs) {
    $out = Join-Path $runs "$name.txt"
    & $py -X utf8 @pyArgs *> $out
    $code = $LASTEXITCODE
    Write-Log "[$name] exit $code"
    Get-Content $out | Where-Object { $_.Trim() -and $_ -notmatch '\d+%\||it/s\]|s/it\]|examples/s\]' } |
        Select-Object -Last 25 | ForEach-Object { "    $_" } | Out-File -Append -Encoding utf8 $log
    return $code
}
function Get-GpuTemp { [int](nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits) }
function Test-OnAC { [bool]((Get-CimInstance -Namespace root\wmi -ClassName BatteryStatus -ErrorAction SilentlyContinue | Select-Object -First 1).PowerOnline) }
function Get-Step([string]$errFile) {
    try {
        $fs = [IO.File]::Open($errFile, 'Open', 'Read', 'ReadWrite')
        if ($fs.Length -gt 200000) { $null = $fs.Seek(-200000, 'End') }
        $c = (New-Object IO.StreamReader($fs)).ReadToEnd(); $fs.Close()
        $m = [regex]::Matches($c, "(\d+)/$total \[") | Select-Object -Last 1
        if ($m) { return [int]$m.Groups[1].Value }
    } catch { }
    return -1
}

function Invoke-Training([string]$name, [string]$config) {
    # Heat pause (>=87 C for 3 min: kill, cool below 65 C, resume). Speed check: under 100 steps in 30 min
    # (run 3 recipe does ~2,000) means a GPU memory spill: kill and resume from the last checkpoint.
    # A pause for heat or for battery power is not a crash; two real crashes stop the run.
    $crashes = 0
    while ($true) {
        while (-not (Test-OnAC)) { Write-Log "[$name] on battery: waiting for the charger"; Start-Sleep -Seconds 300 }
        $a = @('-X', 'utf8', 'scripts/stt/train.py', '--config', $config, '--resume')
        $stamp = Get-Date -Format 'HHmmss'
        $err = Join-Path $runs "$name-$stamp.err.txt"
        $p = Start-Process -FilePath $py -ArgumentList $a -WorkingDirectory $repo -NoNewWindow -PassThru `
            -RedirectStandardOutput (Join-Path $runs "$name-$stamp.out.txt") -RedirectStandardError $err
        $null = $p.Handle; Start-Sleep -Seconds 5; Get-CimInstance Win32_Process -Filter "ParentProcessId=$($p.Id)" | ForEach-Object { try { (Get-Process -Id $_.ProcessId).PriorityClass = 'AboveNormal' } catch {} }; try { $p.PriorityClass = 'AboveNormal' } catch {}
        Write-Log "[$name] training started PID $($p.Id) ($config)"
        $hot = 0; $paused = ''; $hist = New-Object System.Collections.ArrayList
        while (-not $p.HasExited) {
            Start-Sleep -Seconds 60
            $t = Get-GpuTemp
            "$(Get-Date -Format s),$name,$t" | Out-File -Append -Encoding utf8 (Join-Path $runs 'gpu_temp_run4c.csv')
            if ($t -ge 87) { $hot++ } else { $hot = 0 }
            if ($hot -ge 3) { $paused = 'heat'; break }
            if (-not (Test-OnAC)) { $paused = 'battery'; break }
            [void]$hist.Add((Get-Step $err))
            while ($hist.Count -gt 31) { $hist.RemoveAt(0) }
            if ($hist.Count -eq 31 -and $hist[0] -ge 0 -and $hist[30] -ge 0 -and ($hist[30] - $hist[0]) -lt 100) { $paused = 'slow'; break }
        }
        if ($paused) {
            Write-Log "[$name] pausing ($paused): kill, resume from last checkpoint"
            taskkill /T /F /PID $p.Id | Out-Null
            Start-Sleep -Seconds 20
            if ($paused -eq 'heat') { while ((Get-GpuTemp) -ge 65) { Start-Sleep -Seconds 60 } }
            if ($paused -eq 'slow') { $crashes++; if ($crashes -ge 3) { Write-Log "[$name] slow 3 times: STOPPING"; return $false } }
            continue
        }
        $p.WaitForExit()
        $code = $p.ExitCode
        Get-Content (Join-Path $runs "$name-$stamp.out.txt"), $err -ErrorAction SilentlyContinue |
            Select-String "WER before|per-source|Saved to|best checkpoint|Traceback|Error" | Select-Object -Last 20 |
            ForEach-Object { "    $($_.Line)" } | Out-File -Append -Encoding utf8 $log
        if ($code -eq 0) { Write-Log "[$name] training finished OK"; return $true }
        $crashes++
        Write-Log "[$name] training exited with code $code (crash $crashes); last error lines:"
        Get-Content $err -Tail 12 | ForEach-Object { "    $_" } | Out-File -Append -Encoding utf8 $log
        if ($crashes -ge 2) { Write-Log "[$name] failed twice: STOPPING"; return $false }
        Start-Sleep -Seconds 30
    }
}

Write-Log "=== RUN 4C START (PID $PID)"
$raw = 'C:\ada-data\raw\librispeech'
$tgz = Join-Path $raw 'train-clean-100.tar.gz'
$ok = $true
if (-not (Test-Done 'extract')) {
    # Full size 6,387,309,499 bytes. The internet drops in the evening, so resume until complete (one curl at a time).
    $full = 6387309499
    while ((Get-Item $tgz -ErrorAction SilentlyContinue).Length -lt $full) {
        while (Get-Process curl -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 120 }
        if ((Get-Item $tgz).Length -ge $full) { break }
        Write-Log "download incomplete ($((Get-Item $tgz).Length) bytes): resuming"
        curl.exe -s -L -C - --retry 20 --retry-delay 30 -o $tgz https://www.openslr.org/resources/12/train-clean-100.tar.gz
        if ((Get-Item $tgz).Length -lt $full) { Start-Sleep -Seconds 600 }
    }
    Write-Log "download finished: $((Get-Item $tgz).Length) bytes"
    tar.exe -xzf $tgz -C $raw 2>&1 | Out-File -Append -Encoding utf8 $log
    if ($LASTEXITCODE -eq 0 -and (Test-Path (Join-Path $raw 'LibriSpeech\train-clean-100'))) { Set-Done 'extract'; Write-Log 'extracted'; Remove-Item $tgz }
    else { Write-Log 'EXTRACT FAILED: STOPPING'; $ok = $false }
}
if ($ok -and -not (Test-Done 'prep')) {
    $c = Invoke-Py 'libri-prep' @('scripts/stt/prepare_data.py', '--format', 'librispeech', '--src', (Join-Path $raw 'LibriSpeech\train-clean-100'), '--out', 'data/stt/libri-en', '--punctuation', 'none')
    if ($c -eq 0) { $c = Invoke-Py 'libri-audit' @('scripts/stt/audit_data.py', '--data', 'data/stt/libri-en', '--language', 'en') }
    $tests = @('data/stt/cv2-ta/test', 'data/stt/kb2-ta/test', 'data/stt/kb2-ta/test-known', 'data/stt/mile2-ta/test',
               'data/stt/mile2-ta/test-known', 'data/stt/fleurs-ta/test', 'data/stt/svarah-en/test', 'data/stt/fleurs-en/test')
    if ($c -eq 0) { $c = Invoke-Py 'tamen4c-combine' (@('scripts/stt/combine_data.py', '--sources', 'data/stt/cv2-ta', 'data/stt/kb2-ta', 'data/stt/mile2-ta', 'data/stt/libri-en',
        '--out', 'data/stt/tamen4c', '--max-per-speaker', '5000', '--train-cap', 'libri-en=22000', '--exclude-sentences-of') + $tests) }
    if ($c -eq 0) { $c = Invoke-Py 'tamen4c-audit' (@('scripts/stt/audit_data.py', '--data', 'data/stt/tamen4c', '--test-dirs') + $tests) }
    if ($c -eq 0) { Set-Done 'prep' } else { Write-Log 'PREP OR AUDIT FAILED: STOPPING'; $ok = $false }
}
if ($ok -and -not (Test-Done 'train')) {
    while (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'train\.py' }) { Start-Sleep -Seconds 120 }
    $ok = Invoke-Training 'run4c' $cfg
    if ($ok) { Set-Done 'train' }
}
if ($ok -and -not (Test-Done 'export')) {
    $c = Invoke-Py 'run4c-export' @('scripts/stt/export_ct2.py', '--model', 'models/ada-stt-base-tamen4c/final', '--out', 'models/ada-stt-base-tamen4c-ct2')
    if ($c -eq 0) { Set-Done 'export' } else { $ok = $false }
}
if ($ok) {
    $results = Join-Path $repo 'logs\run4c_results.jsonl'
    $m = 'models/ada-stt-base-tamen4c-ct2'
    $jobs = [ordered]@{}
    foreach ($s in 'cv_test_500', 'kb_unseen_test_500', 'kb_known_300', 'mile_unseen_test_500', 'mile_known_300', 'fleurs_all_300', 'fleurs_nodigits_all') {
        $jobs["ta-$s"] = @('--list', "evals/$s.txt", '--language', 'ta', '--models', 'models/ada-stt-base-clean4b-ct2', $m) }
    $jobs['ta-fleurs-digitwords'] = @('--list', 'evals/fleurs_all_300.txt', '--language', 'ta', '--digits-to-words', '--models', 'models/ada-stt-base-clean4b-ct2', $m)
    $jobs['en-svarah'] = @('--list', 'evals/en_svarah_500.txt', '--language', 'en', '--models', 'models/ada-stt-base-clean4b-ct2', $m)
    $jobs['en-fleurs'] = @('--list', 'evals/en_fleurs_all_300.txt', '--language', 'en', '--models', 'models/ada-stt-base-clean4b-ct2', $m)
    $jobs['nonspeech-vad'] = @('--list', 'evals/nonspeech.txt', '--language', 'ta', '--models', $m)
    $jobs['nonspeech-novad'] = @('--list', 'evals/nonspeech.txt', '--language', 'ta', '--models', $m, '--no-vad')
    foreach ($k in $jobs.Keys) {
        if (Test-Done "eval-$k") { continue }
        $c = Invoke-Py "eval-4c-$k" (@('scripts/stt/evaluate.py') + $jobs[$k] + @('--json-out', $results, '--save-dir', "logs/run4c_transcripts/$k"))
        if ($c -eq 0) { Set-Done "eval-$k" }
    }
    if (-not (Test-Done 'speed')) {
        # Idle-machine speed + long-audio check for the release (4 threads = a modest laptop)
        while (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'evaluate\.py|train\.py' }) { Start-Sleep -Seconds 300 }
        $c = Invoke-Py 'speed-bench' @('scripts/stt/benchmark_speed.py', '--list', 'evals/kb_unseen_test_500.txt', '--models', 'models/ada-stt-base-clean4b-ct2', $m, '--threads', '4', '--limit', '200', '--long-minutes', '3', '--json-out', 'logs/speed.jsonl')
        if ($c -eq 0) { Set-Done 'speed' }
    }
    $null = Invoke-Py 'run4c-results-table' @('scripts/stt/results_table.py', '--in', $results, '--out', 'logs/run4c_results.md')
}
Write-Log "=== RUN 4C DONE (ok=$ok)"
Remove-Item $lock -Force -ErrorAction SilentlyContinue