param(
    [string]$Root = ".",
    [int]$Port = 8780,
    [switch]$Gemini,
    [switch]$Neural,
    [switch]$Hybrid,
    [switch]$Build
)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
$oldKey = $env:GEMINI_API_KEY
$oldModel = $env:GEMINI_MODEL
try {
    $runtime = Join-Path $PSScriptRoot '.cache/studio/Scripts/python.exe'
    if (!(Test-Path $runtime)) {
        $python = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
        if (!(Test-Path $python)) { $python = 'python' }
        & $python -m venv .cache/studio
        if ($LASTEXITCODE) { throw 'Install Python 3.12 and try again.' }
        $Build = $true
    }
    if ($Build -or $Neural) {
        $requirements = if ($Neural) { 'requirements-services.txt' } else { 'requirements-studio.txt' }
        if (Get-Command uv -ErrorAction SilentlyContinue) {
            uv pip install --link-mode=copy --python $runtime -r $requirements
        } else {
            & $runtime -m pip install -r $requirements
        }
        if ($LASTEXITCODE) { throw 'Dependency installation failed.' }
    }
    if ($Build -or !(Test-Path 'web/out/index.html')) {
        Push-Location web
        try {
            npm.cmd ci
            if ($LASTEXITCODE) { throw 'npm ci failed.' }
            npm.cmd run build
            if ($LASTEXITCODE) { throw 'Next.js build failed.' }
        } finally { Pop-Location }
    }
    if ($Gemini) {
        $env:GEMINI_MODEL = Read-Host 'Gemini model ID'
        $secret = Read-Host 'Replacement Gemini key' -AsSecureString
        $env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
    }
    $options = @('-m','repomind.studio',$Root,'--port',"$Port")
    if ($Neural) { $options += '--neural' }
    if ($Hybrid) { $options += '--hybrid' }
    & $runtime @options
} finally {
    $env:GEMINI_API_KEY = $oldKey
    $env:GEMINI_MODEL = $oldModel
    Pop-Location
}
