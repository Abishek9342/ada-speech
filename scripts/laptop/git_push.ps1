# Hourly git push for ada-speech (owner asked 2026-12-02: pushes at 19:30, 20:30, 21:00, then every hour).
# Refreshes the run 4c/4d log snapshots in docs/logs/run4c_4d, commits tracked changes + docs/ + handoff.md
# (never data, audio or models: those are gitignored / untracked), and pushes. Log: logs/git_push.log.
$repo = 'C:\Users\ai_en\Projects\ada-speech'
$log = Join-Path $repo 'logs\git_push.log'
Set-Location $repo
function Write-Log($m) { "$(Get-Date -Format s)  $m" | Out-File -Append -Encoding utf8 $log }
$snap = Join-Path $repo 'docs\logs\run4c_4d'
foreach ($f in 'run4c.log', 'run4d.log', 'run4c_results.md', 'run4d_results.md', 'run4c_results.jsonl', 'run4d_results.jsonl', 'speed.jsonl', 'quant_check.log') {
    $p = Join-Path $repo "logs\$f"; if (Test-Path $p) { Copy-Item $p $snap -Force } }
git add -u 2>&1 | Out-Null
git add docs handoff.md 2>&1 | Out-Null
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
    git commit -q -m "Auto: hourly log snapshot and docs push ($(Get-Date -Format 'yyyy-MM-dd HH:mm'))`n`nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" 2>&1 | Out-Null
    Write-Log "committed $(git log --oneline -1)"
}
$out = git push origin HEAD 2>&1 | Out-String
Write-Log "push exit $LASTEXITCODE  $($out.Trim() -replace '\s+', ' ')"