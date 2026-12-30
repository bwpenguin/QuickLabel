#requires -Version 7.0
param([string]$Python="", [string]$Destination="$PSScriptRoot\..\dist", [string]$Work="$PSScriptRoot\..\build")
$ErrorActionPreference='Stop'
$Destination=[IO.Path]::GetFullPath($Destination,$PWD.Path)
$Work=[IO.Path]::GetFullPath($Work,$PWD.Path)
if ($Python) { $Python=(Resolve-Path -LiteralPath $Python).Path }
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    if (!$Python) {
        if (!(Test-Path .venv/Scripts/python.exe)) {
            py -3.11 -m venv .venv
            if ($LASTEXITCODE) {throw 'Python 3.11 required'}
        }
        $Python="$PWD\.venv\Scripts\python.exe"
        & $Python -m pip install -r requirements-dev.txt -e .
        if ($LASTEXITCODE) {throw 'Dependency installation failed'}
    }
    $version=& $Python -c "from quicklabel import DISPLAY_VERSION; print(DISPLAY_VERSION)"
    if ($LASTEXITCODE) {throw 'Version unavailable'}
    $name="QuickLabel-v$version-Windows-x64"
    $app="$Destination\QuickLabel"
    if ((Test-Path -LiteralPath $app) -or (Test-Path -LiteralPath "$Destination\$name.zip")) {throw 'Choose a new -Destination directory'}
    & $Python -m PyInstaller --distpath $Destination --workpath $Work scripts/QuickLabel.spec
    if ($LASTEXITCODE) {throw 'Build failed'}
    Copy-Item docs/user-guide.md "$app\使用说明.md"
    Copy-Item examples/hand_classes.txt "$app\手套类别.txt"
    Copy-Item THIRD_PARTY.md,LICENSE $app
    Compress-Archive -LiteralPath $app -DestinationPath "$Destination\$name.zip"
    $hash=(Get-FileHash -LiteralPath "$Destination\$name.zip" -Algorithm SHA256).Hash
    "$hash  $name.zip" | Set-Content "$Destination\$name.sha256" -Encoding ascii
} finally { Pop-Location }
