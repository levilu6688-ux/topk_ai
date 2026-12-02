# Dot-source this file: . .\scripts\setup_topk.ps1
$topkRoot = Split-Path -Parent $PSScriptRoot
$env:OUTPUT_DIR = Join-Path $topkRoot 'output'
$env:TEST_DIR = Join-Path $topkRoot 'verif\tdl'
$env:FILELIST_DIR = Join-Path $topkRoot 'verif\filelist'
$env:RTL_DIR = Join-Path $topkRoot 'rtl'
$env:IP_VERIFY_DIR = Join-Path $topkRoot 'verif'
$env:TOOLS_HOME = Join-Path $topkRoot 'xrun'
function global:xr { python (Join-Path $env:TOOLS_HOME 'xrun.py') @args }
Remove-Variable topkRoot
