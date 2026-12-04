# Run 4e chain (planned 2026-12-04): ADA strong in Indian English + Tamil. Continue run 4d with Common Voice
# English 'India and South Asia' (+ a smaller LibriSpeech anchor) at ~25-30% of training audio, 16,000 steps.
# Starts only when C:\ada-data\raw\cv-en-in holds validated.tsv or train/dev/test.tsv + clips (MDC accent subset).
# Re-entrant: markers in C:\ada-data\run4e_state; training resumes from its last checkpoint.
# Steps: prep cv-en-in -> audit -> combine tamen4e -> audit vs every test set -> train -> export ->
# paired evals 4d vs 4e (Tamil clean + phone/noise, English Svarah / FLEURS en / CV India test) -> table.
$ErrorActionPreference = 'Continue'
$repo  = 'C:\Users\ai_en\Projects\ada-speech'
$py    = Join-Path $repo '.venv\Scripts\python.exe'
$log   = Join-Path $repo 'logs\run4e.log'
$runs  = Join-Path $repo 'runs'
$state = 'C:\ada-data\run4e_state'
$lock  = Join-Path $state 'run4e.pid'
$cfg   = 'configs/stt/whisper-base-tamen4e-8gb.yaml'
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
            "$(Get-Date -Format s),$name,$t" | Out-File -Append -Encoding utf8 (Join-Path $runs 'gpu_temp_run4e.csv')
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


Write-Log "=== RUN 4E START (PID $PID)"
$raw = 'C:\ada-data\raw\cv-en-in'
while (-not (((Test-Path "$raw\validated.tsv") -or (Test-Path "$raw\train.tsv")) -and (Get-ChildItem "$raw\clips" -ErrorAction SilentlyContinue | Select-Object -First 1))) {
    Start-Sleep -Seconds 600 }
$tests = @('data/stt/cv2-ta/test', 'data/stt/kb2-ta/test', 'data/stt/kb2-ta/test-known', 'data/stt/mile2-ta/test',
           'data/stt/mile2-ta/test-known', 'data/stt/fleurs-ta/test', 'data/stt/svarah-en/test', 'data/stt/fleurs-en/test')
$ok = $true
if (-not (Test-Done 'prep')) {
    $c = Invoke-Py 'cv-en-in-prep' @('scripts/stt/prepare_data.py', '--format', 'commonvoice-accent', '--src', $raw,
        '--cv-accent', 'India and South Asia', '--cv-max-per-speaker', '400', '--out', 'data/stt/cv-en-in',
        '--punctuation', 'none', '--drop-digit-clips', '--min-seconds', '1.0', '--flac16k', '--workers', '6')
    if ($c -eq 0) { $c = Invoke-Py 'cv-en-in-audit' @('scripts/stt/audit_data.py', '--data', 'data/stt/cv-en-in', '--language', 'en') }
    $tests += 'data/stt/cv-en-in/test'
    # English share: about 70k CV India clips (~95 h) + 11k LibriSpeech (~39 h) next to ~354 h of Tamil = ~27% of audio.
    if ($c -eq 0) { $c = Invoke-Py 'tamen4e-combine' (@('scripts/stt/combine_data.py', '--sources', 'data/stt/cv2-ta', 'data/stt/kb2-ta',
        'data/stt/mile2-ta', 'data/stt/libri-en', 'data/stt/cv-en-in', '--out', 'data/stt/tamen4e', '--max-per-speaker', '5000',
        '--train-cap', 'libri-en=11000', 'cv-en-in=70000', '--exclude-sentences-of') + $tests) }
    if ($c -eq 0) { $c = Invoke-Py 'tamen4e-audit' (@('scripts/stt/audit_data.py', '--data', 'data/stt/tamen4e', '--test-dirs') + $tests) }
    if ($c -eq 0) { Set-Done 'prep' } else { Write-Log 'PREP OR AUDIT FAILED: STOPPING'; $ok = $false }
}
if ($ok -and -not (Test-Done 'train')) {
    while (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'train\.py' }) { Start-Sleep -Seconds 120 }
    $ok = Invoke-Training 'run4e' $cfg
    if ($ok) { Set-Done 'train' }
}
if ($ok -and -not (Test-Done 'export')) {
    $c = Invoke-Py 'run4e-export' @('scripts/stt/export_ct2.py', '--model', 'models/ada-stt-base-tamen4e/final', '--out', 'models/ada-stt-base-tamen4e-ct2')
    if ($c -eq 0) { Set-Done 'export' } else { $ok = $false }
}
if ($ok) {
    $results = Join-Path $repo 'logs\run4e_results.jsonl'
    $base = 'models/ada-stt-base-tamen4d-ct2'
    $m = 'models/ada-stt-base-tamen4e-ct2'
    $jobs = [ordered]@{}
    # English first: it is why 4e exists.
    $jobs['en-svarah'] = @('--list', 'evals/en_svarah_500.txt', '--language', 'en', '--models', $base, $m)
    $jobs['en-fleurs'] = @('--list', 'evals/en_fleurs_all_300.txt', '--language', 'en', '--models', $base, $m)
    $jobs['en-cv-india'] = @('--data', 'data/stt/cv-en-in/test', '--limit', '500', '--language', 'en', '--models', $base, $m)
    foreach ($s in 'cv_test_500', 'kb_unseen_test_500', 'kb_known_300', 'mile_unseen_test_500', 'mile_known_300', 'fleurs_all_300', 'fleurs_nodigits_all') {
        $jobs["ta-$s"] = @('--list', "evals/$s.txt", '--language', 'ta', '--models', $base, $m) }
    $jobs['ta-fleurs-digitwords'] = @('--list', 'evals/fleurs_all_300.txt', '--language', 'ta', '--digits-to-words', '--models', $base, $m)
    foreach ($d in 'telephone', 'noise10', 'telephone_noise') {
        $jobs["ta-kb_unseen-$d"] = @('--list', 'evals/kb_unseen_test_500.txt', '--language', 'ta', '--degrade', $d, '--models', $base, $m) }
    $jobs['ta-mile_unseen-telephone'] = @('--list', 'evals/mile_unseen_test_500.txt', '--language', 'ta', '--degrade', 'telephone', '--models', $base, $m)
    $jobs['nonspeech-vad'] = @('--list', 'evals/nonspeech.txt', '--language', 'ta', '--models', $m)
    foreach ($k in $jobs.Keys) {
        if (Test-Done "eval-$k") { continue }
        $c = Invoke-Py "eval-4e-$k" (@('scripts/stt/evaluate.py') + $jobs[$k] + @('--json-out', $results, '--save-dir', "logs/run4e_transcripts/$k"))
        if ($c -eq 0) { Set-Done "eval-$k" }
    }
    $null = Invoke-Py 'run4e-results-table' @('scripts/stt/results_table.py', '--in', $results, '--out', 'logs/run4e_results.md')
}
Write-Log "=== RUN 4E DONE (ok=$ok)"
Remove-Item $lock -Force -ErrorAction SilentlyContinue

