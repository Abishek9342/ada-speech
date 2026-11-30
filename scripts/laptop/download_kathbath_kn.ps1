# Downloads AI4Bharat Kathbath Kannada (HF ai4bharat/Kathbath, kannada/: 33 train + 2 valid parquet, 17.4 GB)
# into C:\ada-data\raw\kathbath\kannada. snapshot_download skips finished files, so a rerun resumes.
# Single instance via a lock; retries on network errors; writes kannada.ok when every file is present.
$ErrorActionPreference = 'Continue'
$raw  = 'C:\ada-data\raw\kathbath'
$log  = 'C:\ada-data\raw\kathbath_kn_download.log'
$lock = 'C:\ada-data\raw\kathbath_kn_download.lock'
$ok   = Join-Path $raw 'kannada.ok'
$py   = 'C:\Users\ai_en\Projects\ada-speech\.venv\Scripts\python.exe'
function Write-Log($m) { "$(Get-Date -Format s)  $m" | Out-File -Append -Encoding utf8 $log }
if (Test-Path $ok) { exit 0 }
if (Test-Path $lock) {
    $old = Get-Content $lock
    if (Get-Process -Id $old -ErrorAction SilentlyContinue) { exit 0 }
}
$PID | Out-File -Encoding ascii $lock

$code = @"
from huggingface_hub import snapshot_download
from pathlib import Path
p = snapshot_download('ai4bharat/Kathbath', repo_type='dataset', allow_patterns=['kannada/*'],
                      local_dir=r'$raw', max_workers=2)
files = sorted(Path(p, 'kannada').glob('*.parquet'))
print('FILES', len(files), round(sum(f.stat().st_size for f in files) / 1e9, 2), 'GB')
raise SystemExit(0 if len(files) == 35 else 3)
"@
$script = Join-Path $env:TEMP 'kathbath_kn_dl.py'
$code | Out-File -Encoding utf8 $script

for ($attempt = 1; $attempt -le 50; $attempt++) {
    Write-Log "attempt $attempt"
    & $py -I $script 2>&1 | Select-Object -Last 3 | ForEach-Object { Write-Log "py: $_" }
    if ($LASTEXITCODE -eq 0) {
        New-Item -ItemType File -Force $ok | Out-Null
        Write-Log "=== KATHBATH KANNADA DOWNLOAD OK"
        break
    }
    Write-Log "failed (exit $LASTEXITCODE); retry in 5 min"
    Start-Sleep -Seconds 300
}
Remove-Item $lock -Force -ErrorAction SilentlyContinue
