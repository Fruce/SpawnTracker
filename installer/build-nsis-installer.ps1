param(
    [Parameter(Mandatory = $true)]
    [string]$PayloadUrl,
    [Parameter(Mandatory = $true)]
    [string]$PayloadSHA256,
    [Parameter(Mandatory = $true)]
    [string]$BuildDirectory,
    [switch]$AllowLoopbackHttpForTests,
    [string]$NSISCompiler = "C:\Program Files (x86)\NSIS\makensis.exe",
    [string]$PayloadArchive = "build\phase8-installer-v8\payload\SpawnTracker-Payload.zip"
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$phaseOutput = if ([System.IO.Path]::IsPathRooted($BuildDirectory)) {
    [System.IO.Path]::GetFullPath($BuildDirectory)
} else {
    [System.IO.Path]::GetFullPath((Join-Path $projectRoot $BuildDirectory))
}
$archivePath = if ([System.IO.Path]::IsPathRooted($PayloadArchive)) {
    $PayloadArchive
} else {
    Join-Path $projectRoot $PayloadArchive
}

$uri = $null
if (-not [System.Uri]::TryCreate($PayloadUrl, [System.UriKind]::Absolute, [ref]$uri)) {
    throw "Payload URL must be absolute."
}
if ($uri.Scheme -ne "https") {
    if (-not ($AllowLoopbackHttpForTests -and $uri.Scheme -eq "http" -and $uri.IsLoopback)) {
        throw "Payload URL must use HTTPS. For local HTTP tests, specify -AllowLoopbackHttpForTests and a loopback address."
    }
}
if ($PayloadSHA256 -notmatch '^[A-Fa-f0-9]{64}$') {
    throw "PayloadSHA256 must contain exactly 64 hexadecimal characters."
}
if (-not (Test-Path -LiteralPath $NSISCompiler -PathType Leaf)) {
    throw "NSIS compiler not found: $NSISCompiler"
}
if (-not (Test-Path -LiteralPath $archivePath -PathType Leaf)) {
    throw "Validated payload archive not found: $archivePath"
}
if (Test-Path -LiteralPath $phaseOutput) {
    throw "Refusing to overwrite existing phase 8 files: $phaseOutput"
}

$actualHash = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash
if (-not [string]::Equals($actualHash, $PayloadSHA256, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Payload archive hash does not match PayloadSHA256."
}

$outputDirectory = Join-Path $phaseOutput "output"
New-Item -ItemType Directory -Path $outputDirectory -Force | Out-Null
$installerPath = Join-Path $outputDirectory "SpawnTracker-Setup.exe"
$scriptPath = Join-Path $PSScriptRoot "SpawnTracker.nsi"
$compilerArgs = @(
    "/DOUTPUT=$installerPath",
    "/DPAYLOAD_URL=$PayloadUrl",
    "/DPAYLOAD_SHA256=$PayloadSHA256",
    $scriptPath
)

& $NSISCompiler @compilerArgs
if ($LASTEXITCODE -ne 0) {
    throw "NSIS compilation failed with exit code $LASTEXITCODE."
}
if (-not (Test-Path -LiteralPath $installerPath -PathType Leaf)) {
    throw "NSIS did not create the expected installer: $installerPath"
}

[pscustomobject]@{
    Installer = $installerPath
    InstallerBytes = (Get-Item -LiteralPath $installerPath).Length
    Payload = $archivePath
    PayloadBytes = (Get-Item -LiteralPath $archivePath).Length
    PayloadSHA256 = $actualHash.ToLowerInvariant()
}
