# Waits for download_mile_kn.ps1 to verify both IISc-MILE Kannada archives, extracts them into
# C:\ada-data\raw\mile_kn, checks the extraction, then deletes each archive (owner OK'd freeing disk, 2026-11-30).
# Re-entrant: an archive already extracted (marker file) is skipped; single instance via a lock.
$ErrorActionPreference = 'Continue'
$dir  = 'C:\ada-data\raw'
$out  = Join-Path $dir 'mile_kn'
$log  = Join-Path $dir 'mile_kn_download.log'
$lock = Join-Path $dir 'mile_kn_extract.lock'
function Write-Log($m) { "$(Get-Date -Format s)  [extract] $m" | Out-File -Append -Encoding utf8 $log }
if (Test-Path $lock) {
    $old = Get-Content $lock
    if (Get-Process -Id $old -ErrorAction SilentlyContinue) { exit 0 }
}
$PID | Out-File -Encoding ascii $lock
New-Item -ItemType Directory -Force $out | Out-Null

foreach ($name in 'mile_kannada_test.tar.gz', 'mile_kannada_train.tar.gz') {
    $file = Join-Path $dir $name
    $done = Join-Path $out "$name.extracted"
    if (Test-Path $done) { continue }
    while (-not (Test-Path "$file.ok")) { Start-Sleep -Seconds 300 }
    Write-Log "extracting $name"
    tar -xzf $file -C $out 2>&1 | Select-Object -First 5 | ForEach-Object { Write-Log "tar: $_" }
    if ($LASTEXITCODE -eq 0) {
        $n = @(Get-ChildItem $out -Recurse -File -ErrorAction SilentlyContinue).Count
        Write-Log "$name extracted OK ($n files now under mile_kn); deleting archive"
        New-Item -ItemType File -Force $done | Out-Null
        Remove-Item -Force $file, "$file.ok"
    } else { Write-Log "$name EXTRACT FAILED (tar exit $LASTEXITCODE); archive kept" }
}
Write-Log "=== KANNADA EXTRACT DONE"
Remove-Item $lock -Force -ErrorAction SilentlyContinue
