# Install the clip-to-2d runtime on Windows 10 or 11. Start it with install.cmd (or install.sh from Git Bash). Safe to run again.
# install.cmd: clips into animation. install.cmd --films: films from a script too (Vietnamese voices and Blender).
# Nothing has to be there already, and nothing of the machine is changed: all of it goes into %CLIP2D_WORKSPACE%\tools.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'     # Windows PowerShell downloads many times slower with the bar
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$env:PYTHONUTF8 = '1'
$env:PYTHONHOME = $null; $env:PYTHONPATH = $null
$skill = $PSScriptRoot
Set-Location -LiteralPath $skill

# the same place scripts/clip2d/workspace.py works out
$base = $skill
$skills = Split-Path $skill -Parent
$agent = Split-Path $skills -Parent
if ((Split-Path $skills -Leaf) -eq 'skills' -and $agent -and (Split-Path $agent -Leaf) -in '.claude', '.agents') { $base = Split-Path $agent -Parent }
$root = if ($env:CLIP2D_WORKSPACE) { $env:CLIP2D_WORKSPACE } else { Join-Path $base 'workspace\clip2d' }
$tools = Join-Path $root 'tools'
$python = Join-Path $tools 'python\python.exe'

$ready = $false
if (Test-Path -LiteralPath $python) { & $python -c ''; $ready = $LASTEXITCODE -eq 0 }
if (-not $ready) {
  $arch = if (($env:PROCESSOR_ARCHITEW6432, $env:PROCESSOR_ARCHITECTURE) -contains 'ARM64') { 'win32-arm64' } else { 'win32-x64' }
  $line = Get-Content -LiteralPath (Join-Path $skill 'toolchain.lock') | Where-Object { $_ -match "^python \S+ $arch " }
  $null, $version, $null, $sha, $url = $line -split ' '
  Write-Host "0/5 Python $version (21 MB)..."
  New-Item -ItemType Directory -Force -Path $tools | Out-Null
  $pack = Join-Path $tools 'python.tar.gz'
  foreach ($try in 1..5) {
    try { Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $pack; break }
    catch { if ($try -eq 5) { Write-Host "Could not download Python: $_"; exit 30 }; Start-Sleep 2 }
  }
  if ((Get-FileHash -LiteralPath $pack -Algorithm SHA256).Hash -ne $sha) {
    Remove-Item -LiteralPath $pack
    Write-Host 'Python: sha256 mismatch after download; refusing to install it.'; exit 30
  }
  if (Test-Path -LiteralPath (Join-Path $tools 'python')) { Remove-Item -Recurse -Force -LiteralPath (Join-Path $tools 'python') }
  Push-Location -LiteralPath $tools      # a relative name: tar takes the drive letter of a full one for a host
  & "$env:SystemRoot\System32\tar.exe" -xzf python.tar.gz
  $code = $LASTEXITCODE
  Pop-Location
  Remove-Item -LiteralPath $pack
  if ($code -ne 0) { Write-Host 'Could not unpack Python. Check the free disk space, then run install again.'; exit 30 }
}

& $python (Join-Path $skill 'scripts\setup.py') @args
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host ''
& (Join-Path $skill 'scripts\clip-to-2d.cmd') doctor --net
$code = $LASTEXITCODE
if ($code -eq 0 -or $code -eq 10) { Write-Host 'Ready. Ask your agent to turn a clip into animation: <link>'; $code = 0 }
exit $code
