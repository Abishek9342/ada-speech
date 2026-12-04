# Run 5 chain (planned 2026-12-04): a separate Indian-English ADA model, fine-tuned from stock Whisper base
# (run 4e showed one 74M model trades Tamil for English). Waits for the run 4e chain to finish, then:
# combine en5 (CV India train + all LibriSpeech) -> audit vs every English test set -> train 10,000 steps ->
# export int8 -> paired evals stock base vs en5 (Svarah, FLEURS en, CV India test, Svarah phone/noise) -> table.
# Re-entrant: markers in C:\ada-data\run5_state; training resumes from its last checkpoint.
$ErrorActionPreference = 'Continue'
$repo  = 'C:\Users\ai_en\Projects\ada-speech'
$py    = Join-Path $repo '.venv\Scripts\python.exe'
$log   = Join-Path $repo 'logs\run5.log'
$runs  = Join-Path $repo 'runs'
$state = 'C:\ada-data\run5_state'
$lock  = Join-Path $state 'run5.pid'
$cfg   = 'configs/stt/whisper-base-en5-8gb.yaml'
$total = 10000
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
            "$(Get-Date -Format s),$name,$t" | Out-File -Append -Encoding utf8 (Join-Path $runs 'gpu_temp_run5.csv')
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


Write-Log "=== RUN 5 START (PID $PID)"
while (-not (Select-String -Path (Join-Path $repo 'logs\run4e.log') -Pattern 'RUN 4E DONE' -Quiet)) { Start-Sleep -Seconds 300 }
$tests = @('data/stt/svarah-en/test', 'data/stt/fleurs-en/test', 'data/stt/cv-en-in/test')
$ok = $true
if (-not (Test-Done 'prep')) {
    $c = Invoke-Py 'en5-combine' (@('scripts/stt/combine_data.py', '--sources', 'data/stt/cv-en-in', 'data/stt/libri-en',
        '--out', 'data/stt/en5', '--max-per-speaker', '5000', '--exclude-sentences-of') + $tests)
    if ($c -eq 0) { $c = Invoke-Py 'en5-audit' (@('scripts/stt/audit_data.py', '--data', 'data/stt/en5', '--language', 'en', '--test-dirs') + $tests) }
    if ($c -eq 0) { Set-Done 'prep' } else { Write-Log 'PREP OR AUDIT FAILED: STOPPING'; $ok = $false }
}
if ($ok -and -not (Test-Done 'train')) {
    while (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'train\.py' }) { Start-Sleep -Seconds 120 }
    $ok = Invoke-Training 'run5' $cfg
    if ($ok) { Set-Done 'train' }
}
if ($ok -and -not (Test-Done 'export')) {
    $c = Invoke-Py 'run5-export' @('scripts/stt/export_ct2.py', '--model', 'models/ada-stt-base-en5/final', '--out', 'models/ada-stt-base-en5-ct2')
    if ($c -eq 0) { Set-Done 'export' } else { $ok = $false }
}
if ($ok) {
    $results = Join-Path $repo 'logs\run5_results.jsonl'
    $base = 'base'   # stock Whisper base (faster-whisper int8 on CPU), the model run 5 must beat
    $m = 'models/ada-stt-base-en5-ct2'
    $jobs = [ordered]@{}
    $jobs['en-svarah'] = @('--list', 'evals/en_svarah_500.txt', '--language', 'en', '--models', $base, $m)
    $jobs['en-fleurs'] = @('--list', 'evals/en_fleurs_all_300.txt', '--language', 'en', '--models', $base, $m)
    $jobs['en-cv-india'] = @('--data', 'data/stt/cv-en-in/test', '--limit', '500', '--language', 'en', '--models', $base, $m)
    foreach ($d in 'telephone', 'noise10', 'telephone_noise') {
        $jobs["en-svarah-$d"] = @('--list', 'evals/en_svarah_500.txt', '--language', 'en', '--degrade', $d, '--models', $base, $m) }
    $jobs['nonspeech-vad'] = @('--list', 'evals/nonspeech.txt', '--language', 'en', '--models', $m)
    foreach ($k in $jobs.Keys) {
        if (Test-Done "eval-$k") { continue }
        $c = Invoke-Py "eval-5-$k" (@('scripts/stt/evaluate.py') + $jobs[$k] + @('--json-out', $results, '--save-dir', "logs/run5_transcripts/$k"))
        if ($c -eq 0) { Set-Done "eval-$k" }
    }
    $null = Invoke-Py 'run5-results-table' @('scripts/stt/results_table.py', '--in', $results, '--out', 'logs/run5_results.md')
}
Write-Log "=== RUN 5 DONE (ok=$ok)"
Remove-Item $lock -Force -ErrorAction SilentlyContinue
