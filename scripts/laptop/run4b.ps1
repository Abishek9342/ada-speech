# Run 4b chain (2026-11-30): clean data (combo4-ta) + run 3's recipe (batch 16, 20,000 steps).
# Re-entrant: the logon Scheduled Task "ADA night2 resume" restarts it after a Windows restart; finished steps are
# skipped via markers in C:\ada-data\run4b_state, and training always resumes from its last checkpoint.
# Steps: wait for AC power -> train (heat pause, speed check, one crash retry) -> export -> wait for night2's
# evals to finish (no overlapping CPU evals) -> fixed-list evals -> results table.
$ErrorActionPreference = 'Continue'
$repo  = 'C:\Users\ai_en\Projects\ada-speech'
$py    = Join-Path $repo '.venv\Scripts\python.exe'
$log   = Join-Path $repo 'logs\run4b.log'
$runs  = Join-Path $repo 'runs'
$state = 'C:\ada-data\run4b_state'
$lock  = Join-Path $state 'run4b.pid'
$cfg   = 'configs/stt/whisper-base-clean4b-8gb.yaml'
$total = 20000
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
        $null = $p.Handle
        Write-Log "[$name] training started PID $($p.Id) ($config)"
        $hot = 0; $paused = ''; $hist = New-Object System.Collections.ArrayList
        while (-not $p.HasExited) {
            Start-Sleep -Seconds 60
            $t = Get-GpuTemp
            "$(Get-Date -Format s),$name,$t" | Out-File -Append -Encoding utf8 (Join-Path $runs 'gpu_temp_run4b.csv')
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

Write-Log "=== RUN 4B START (PID $PID)"
$ok = Test-Done 'train'
if (-not $ok) {
    while (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'train\.py' }) { Start-Sleep -Seconds 120 }
    $ok = Invoke-Training 'run4b' $cfg
    if ($ok) { Set-Done 'train' }
}
if ($ok -and -not (Test-Done 'export')) {
    $c = Invoke-Py 'run4b-export' @('scripts/stt/export_ct2.py', '--model', 'models/ada-stt-base-clean4b/final', '--out', 'models/ada-stt-base-clean4b-ct2')
    if ($c -eq 0) { Set-Done 'export' } else { $ok = $false }
}
if ($ok) {
    # No two CPU evals at once (RTF): wait for night2 (and anything else) to finish evaluating.
    while (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'evaluate\.py' }) { Start-Sleep -Seconds 120 }
    $results = Join-Path $repo 'logs\day2_results.jsonl'
    $m = 'models/ada-stt-base-clean4b-ct2'
    foreach ($s in 'cv_test_500', 'kb_unseen_test_500', 'kb_known_300', 'mile_unseen_test_500', 'mile_known_300', 'fleurs_all_300', 'fleurs_nodigits_all') {
        if (Test-Done "eval-$s") { continue }
        $c = Invoke-Py "eval-clean4b-$s" @('scripts/stt/evaluate.py', '--list', "evals/$s.txt", '--language', 'ta', '--models', $m, '--json-out', $results)
        if ($c -eq 0) { Set-Done "eval-$s" }
    }
    foreach ($vad in 'vad', 'novad') {
        if (Test-Done "eval-nonspeech-$vad") { continue }
        $a = @('scripts/stt/evaluate.py', '--list', 'evals/nonspeech.txt', '--language', 'ta', '--models', $m, '--json-out', $results)
        if ($vad -eq 'novad') { $a += '--no-vad' }
        $c = Invoke-Py "eval-clean4b-nonspeech-$vad" $a
        if ($c -eq 0) { Set-Done "eval-nonspeech-$vad" }
    }
    $null = Invoke-Py 'run4b-results-table' @('scripts/stt/results_table.py', '--in', $results, '--out', 'logs/day2_results.md')
}
Write-Log "=== RUN 4B DONE (ok=$ok)"
Remove-Item $lock -Force -ErrorAction SilentlyContinue
