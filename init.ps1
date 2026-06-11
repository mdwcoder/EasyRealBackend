$ErrorActionPreference = "Stop"

$Script = Join-Path $PSScriptRoot "scripts\init.ps1"
& $Script @args
