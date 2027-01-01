param(
    [Parameter(Mandatory = $true)]
    [string]$ScriptPath,
    [switch]$ReadStdin,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ScriptArgs
)

$ErrorActionPreference = "Stop"

$repoRoot = (git rev-parse --show-toplevel).Trim()
$commonGitDir = (git rev-parse --git-common-dir).Trim()
if (-not [System.IO.Path]::IsPathRooted($commonGitDir)) {
    $commonGitDir = Join-Path $repoRoot $commonGitDir
}
$mainRoot = (Resolve-Path (Join-Path $commonGitDir "..")).Path

$candidates = @(
    (Join-Path $repoRoot ".venv\Scripts\python.exe"),
    (Join-Path $mainRoot ".venv\Scripts\python.exe")
)

$pythonExe = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $pythonExe) {
    Write-Error "No .venv\Scripts\python.exe found in $repoRoot or $mainRoot."
    exit 1
}

$env:PYTHONPATH = if ($env:PYTHONPATH) { "$repoRoot;$($env:PYTHONPATH)" } else { $repoRoot }
$fullScript = Join-Path $repoRoot $ScriptPath

if ($ReadStdin -and [Console]::IsInputRedirected) {
    $stdinPayload = [Console]::In.ReadToEnd()
    $stdinPayload | & $pythonExe $fullScript @ScriptArgs
} else {
    & $pythonExe $fullScript @ScriptArgs
}
exit $LASTEXITCODE
