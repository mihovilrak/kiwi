# setup.ps1 — creates venv via uv, installs deps, writes .cmd shims to C:\bin\
#
# Usage:
#   cd C:\bin\kiwi
#   .\setup.ps1
#
# After setup, set your API key:
#   $env:MOONSHOT_API_KEY = "sk-..."
# Or add it to your PowerShell profile for persistence.

$ErrorActionPreference = "Stop"

$scriptDir = $PSScriptRoot
$venvDir = Join-Path $scriptDir ".venv"
$shimDir = "C:\bin"

# Require uv
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Error "uv not found. Install it: winget install --id=astral-sh.uv"
    exit 1
}

# 1. Create virtualenv
if (-not (Test-Path $venvDir)) {
    Write-Host "Creating virtual environment at $venvDir ..."
    uv venv $venvDir
} else {
    Write-Host "Virtual environment already exists at $venvDir"
}

# 2. Install dependencies declared in pyproject.toml
Write-Host "Installing dependencies..."
uv sync --directory $scriptDir --no-install-project

# 3. Write .cmd shims into C:\bin\ so tools are available on PATH
$python = Join-Path $venvDir "Scripts\python.exe"
$tools = @(
    @{ Cmd = "ask-kiwi"; Script = "ask-kiwi.py" }
    @{ Cmd = "kiwi-write"; Script = "kiwi-write.py" }
    @{ Cmd = "extract-chat"; Script = "extract-chat.py" }
)

foreach ($t in $tools) {
    $shimPath = Join-Path $shimDir "$($t.Cmd).cmd"
    $scriptPath = Join-Path $scriptDir $t.Script
    $content = "@echo off`r`n`"$python`" `"$scriptPath`" %*`r`n"
    Set-Content -Path $shimPath -Value $content -Encoding ASCII
    Write-Host "  Created shim: $shimPath"
}

Write-Host ""
Write-Host "Setup complete."
Write-Host ""
Write-Host "Next step — set your Moonshot API key:"
Write-Host '  $env:MOONSHOT_API_KEY = "sk-..."'
Write-Host ""
Write-Host "To make it permanent, add that line to your PowerShell profile:"
Write-Host "  notepad $PROFILE"
Write-Host ""
Write-Host "Test it:"
Write-Host "  ask-kiwi --paths C:\bin\kiwi\ask-kiwi.py --question 'What does this script do?'"
