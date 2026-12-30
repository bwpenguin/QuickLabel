#requires -Version 7.0
param([string]$Python="$PSScriptRoot\..\.venv\Scripts\python.exe",[switch]$Smoke)
$ErrorActionPreference='Stop'
if (!(Test-Path -LiteralPath $Python)) {throw 'Install the editable package first. See README.md.'}
$arguments=@('-m','quicklabel')
if ($Smoke) {$arguments+='--smoke'}
& $Python @arguments
if ($LASTEXITCODE) {throw 'QuickLabel exited with an error'}
