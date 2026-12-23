Set-Location $PSScriptRoot
$python = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
if (!(Test-Path $python)) { $python = "python" }
if ($args.Count -eq 0) { & $python -m repomind demo }
else { & $python -m repomind @args }
