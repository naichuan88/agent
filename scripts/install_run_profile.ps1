Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$markerStart = "# >>> voss-run >>>"
$markerEnd = "# <<< voss-run <<<"

$profilePath = $PROFILE
$profileDir = Split-Path -Parent $profilePath
if (-not (Test-Path $profileDir)) {
    New-Item -ItemType Directory -Path $profileDir -Force | Out-Null
}

$block = @"
$markerStart
function run {
    param(
        [Parameter(ValueFromRemainingArguments = `$true)]
        [string[]]`$Args
    )

    if (-not `$Args -or `$Args.Count -eq 0) {
        Write-Host "Usage: run voss [args]"
        return
    }

    if (`$Args[0] -ne "voss") {
        Write-Error "Unsupported target '`$(`$Args[0])'. Only 'voss' is supported."
        Write-Host "Usage: run voss [args]"
        return
    }

    `$forward = @()
    if (`$Args.Count -gt 1) {
        `$forward = `$Args[1..(`$Args.Count - 1)]
    }

    & voss @forward
}
$markerEnd
"@

$existing = ""
if (Test-Path $profilePath) {
    $existing = Get-Content -Raw -Encoding UTF8 $profilePath
}

$pattern = "(?s)$([regex]::Escape($markerStart)).*?$([regex]::Escape($markerEnd))"
if ([regex]::IsMatch($existing, $pattern)) {
    $updated = [regex]::Replace($existing, $pattern, $block)
} elseif ([string]::IsNullOrWhiteSpace($existing)) {
    $updated = $block
} else {
    $updated = $existing.TrimEnd() + "`r`n`r`n" + $block
}

Set-Content -LiteralPath $profilePath -Value $updated -Encoding UTF8

$policy = Get-ExecutionPolicy -Scope CurrentUser
if ($policy -in @("Undefined", "Restricted", "AllSigned")) {
    Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force
    Write-Host "ExecutionPolicy updated: CurrentUser => RemoteSigned"
}

Write-Host "Installed run() wrapper into profile:"
Write-Host "  $profilePath"
Write-Host "Open a new PowerShell session, then run: run voss"
