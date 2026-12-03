# Run 4d chain (2026-12-02): continue run 4c with phone-line + noise augmentation (phone-call robustness), 16,000 steps.
# Waits for the run 4c chain (its evals + speed benchmark) to finish first, so CPU timings stay clean.
# Re-entrant like run4c.ps1: markers in C:\ada-data\run4d_state; training resumes from its last checkpoint.
# Steps: wait for run 4c chain -> wait for AC -> train -> export -> paired evals 4c vs 4d (clean + phone/noise) -> table.
$ErrorActionPreference = 'Continue'
$repo  = 'C:\Users\ai_en\Projects\ada-speech'
$py    = Join-Path $repo '.venv\Scripts\python.exe'
$log   = Join-Path $repo 'logs\run4d.log'
$runs  = Join-Path $repo 'runs'
$state = 'C:\ada-data\run4d_state'
$lock  = Join-Path $state 'run4d.pid'
$cfg   = 'configs/stt/whisper-base-tamen4d-8gb.yaml'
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
            "$(Get-Date -Format s),$name,$t" | Out-File -Append -Encoding utf8 (Join-Path $runs 'gpu_temp_run4d.csv')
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


Write-Log "=== RUN 4D START (PID $PID)"
$c4 = 'C:\ada-data\run4c_state\run4c.pid'
while ((Test-Path $c4) -and (Get-Process -Id ([int](Get-Content $c4 -Raw)) -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -eq 'powershell' })) {
    Start-Sleep -Seconds 300 }
Write-Log "run 4c chain finished: starting 4d"
$ok = $true
if (-not (Test-Done 'train')) {
    while (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'train\.py' }) { Start-Sleep -Seconds 120 }
    $ok = Invoke-Training 'run4d' $cfg
    if ($ok) { Set-Done 'train' }
}
if ($ok -and -not (Test-Done 'export')) {
    $c = Invoke-Py 'run4d-export' @('scripts/stt/export_ct2.py', '--model', 'models/ada-stt-base-tamen4d/final', '--out', 'models/ada-stt-base-tamen4d-ct2')
    if ($c -eq 0) { Set-Done 'export' } else { $ok = $false }
}
if ($ok) {
    $results = Join-Path $repo 'logs\run4d_results.jsonl'
    $base = 'models/ada-stt-base-tamen4c-ct2'
    $m = 'models/ada-stt-base-tamen4d-ct2'
    $jobs = [ordered]@{}
    # Phone / noise conditions first: they are why 4d exists.
    foreach ($d in 'telephone', 'noise10', 'telephone_noise') {
        $jobs["ta-kb_unseen-$d"] = @('--list', 'evals/kb_unseen_test_500.txt', '--language', 'ta', '--degrade', $d, '--models', $base, $m) }
    $jobs['ta-mile_unseen-telephone'] = @('--list', 'evals/mile_unseen_test_500.txt', '--language', 'ta', '--degrade', 'telephone', '--models', $base, $m)
    foreach ($s in 'cv_test_500', 'kb_unseen_test_500', 'kb_known_300', 'mile_unseen_test_500', 'mile_known_300', 'fleurs_all_300', 'fleurs_nodigits_all') {
        $jobs["ta-$s"] = @('--list', "evals/$s.txt", '--language', 'ta', '--models', $base, $m) }
    $jobs['ta-fleurs-digitwords'] = @('--list', 'evals/fleurs_all_300.txt', '--language', 'ta', '--digits-to-words', '--models', $base, $m)
    $jobs['en-svarah'] = @('--list', 'evals/en_svarah_500.txt', '--language', 'en', '--models', $base, $m)
    $jobs['en-fleurs'] = @('--list', 'evals/en_fleurs_all_300.txt', '--language', 'en', '--models', $base, $m)
    $jobs['nonspeech-vad'] = @('--list', 'evals/nonspeech.txt', '--language', 'ta', '--models', $m)
    foreach ($k in $jobs.Keys) {
        if (Test-Done "eval-$k") { continue }
        $c = Invoke-Py "eval-4d-$k" (@('scripts/stt/evaluate.py') + $jobs[$k] + @('--json-out', $results, '--save-dir', "logs/run4d_transcripts/$k"))
        if ($c -eq 0) { Set-Done "eval-$k" }
    }
    $null = Invoke-Py 'run4d-results-table' @('scripts/stt/results_table.py', '--in', $results, '--out', 'logs/run4d_results.md')
}
Write-Log "=== RUN 4D DONE (ok=$ok)"
# Owner asked (2026-12-02): push the code to GitHub once 4d is finished. Code only: data, models and logs are gitignored or untracked.
git -C $repo push origin HEAD *>&1 | ForEach-Object { "    $_" } | Out-File -Append -Encoding utf8 $log
Write-Log "[git-push] exit $LASTEXITCODE"
Remove-Item $lock -Force -ErrorAction SilentlyContinue