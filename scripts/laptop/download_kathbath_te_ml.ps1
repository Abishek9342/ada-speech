# Downloads AI4Bharat Kathbath Telugu and Malayalam (HF ai4bharat/Kathbath, 35 parquet each, 17.1 + 16.5 GB)
# into C:\ada-data\raw\kathbath\<language>. Parallel language plan step 1 (2026-11-30).
# snapshot_download skips finished files, so a rerun resumes. Single instance (lock); retries; <language>.ok per language.
$ErrorActionPreference = 'Continue'
$raw  = 'C:\ada-data\raw\kathbath'
$log  = 'C:\ada-data\raw\kathbath_te_ml_download.log'
$lock = 'C:\ada-data\raw\kathbath_te_ml_download.lock'
$py   = 'C:\Users\ai_en\Projects\ada-speech\.venv\Scripts\python.exe'
function Write-Log($m) { "$(Get-Date -Format s)  $m" | Out-File -Append -Encoding utf8 $log }
if (Test-Path $lock) { if (Get-Process -Id (Get-Content $lock) -ErrorAction SilentlyContinue) { exit 0 } }
$PID | Out-File -Encoding ascii $lock
foreach ($lang in 'telugu', 'malayalam') {
    $ok = Join-Path $raw "$lang.ok"
    if (Test-Path $ok) { continue }
    $script = Join-Path $env:TEMP "kathbath_${lang}_dl.py"
    @"
from huggingface_hub import snapshot_download
from pathlib import Path
p = snapshot_download('ai4bharat/Kathbath', repo_type='dataset', allow_patterns=['$lang/*'],
                      local_dir=r'$raw', max_workers=2)
files = sorted(Path(p, '$lang').glob('*.parquet'))
print('FILES', len(files), round(sum(f.stat().st_size for f in files) / 1e9, 2), 'GB')
raise SystemExit(0 if len(files) == 35 else 3)
"@ | Out-File -Encoding utf8 $script
    for ($attempt = 1; $attempt -le 50; $attempt++) {
        Write-Log "$lang attempt $attempt"
        & $py -I $script 2>&1 | Select-Object -Last 2 | ForEach-Object { Write-Log "py: $_" }
        if ($LASTEXITCODE -eq 0) { New-Item -ItemType File -Force $ok | Out-Null; Write-Log "=== KATHBATH $lang DOWNLOAD OK"; break }
        Write-Log "$lang failed (exit $LASTEXITCODE); retry in 5 min"
        Start-Sleep -Seconds 300
    }
}
Remove-Item $lock -Force -ErrorAction SilentlyContinue
