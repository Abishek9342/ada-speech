# Downloads IISc-MILE Kannada (OpenSLR 126, CC BY 2.0) with resume: test (6.1 GB) first, then train (22.6 GB).
# Only one copy may run (lock file); two resumers on one file corrupted the first Tamil download.
# Archives are only downloaded and checked here; extraction is a separate step (needs ~29 GB more disk).
$ErrorActionPreference = 'Continue'
$dir  = 'C:\ada-data\raw'
$log  = Join-Path $dir 'mile_kn_download.log'
$lock = Join-Path $dir 'mile_kn_download.lock'
$files = [ordered]@{ 'mile_kannada_test.tar.gz' = 6132250174; 'mile_kannada_train.tar.gz' = 22634956785 }

function Write-Log($m) { "$(Get-Date -Format s)  $m" | Out-File -Append -Encoding utf8 $log }
if (Test-Path $lock) {
    $old = Get-Content $lock
    if (Get-Process -Id $old -ErrorAction SilentlyContinue) { Write-Log "already running as PID $old, exiting"; exit 1 }
}
$PID | Out-File -Encoding ascii $lock
Write-Log "start PID $PID"

foreach ($name in $files.Keys) {
    $file = Join-Path $dir $name
    $expected = $files[$name]
    $url = "https://www.openslr.org/resources/126/$name"
    if (Test-Path "$file.ok") { Write-Log "$name already verified"; continue }
    for ($i = 1; $i -le 300; $i++) {
        $size = if (Test-Path $file) { (Get-Item $file).Length } else { 0 }
        if ($size -eq $expected) { break }
        if ($size -gt $expected) { Write-Log "ERROR: $name larger than expected ($size), stopping"; Remove-Item $lock; exit 2 }
        Write-Log "$name attempt $i from byte $size"
        curl.exe -sS -L -C - --retry 3 --speed-limit 10000 --speed-time 120 -o $file $url 2>&1 | ForEach-Object { Write-Log "curl: $_" }
        Start-Sleep -Seconds 10
    }
    $size = (Get-Item $file).Length
    Write-Log "$name final size $size (expected $expected)"
    tar -tzf $file > $null 2>&1
    if ($LASTEXITCODE -eq 0) { Write-Log "$name ARCHIVE OK"; New-Item -ItemType File -Force "$file.ok" | Out-Null }
    else { Write-Log "$name ARCHIVE BAD (tar exit $LASTEXITCODE)" }
}
Write-Log "=== KANNADA DOWNLOAD DONE"
Remove-Item $lock
