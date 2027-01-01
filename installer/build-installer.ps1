param(
    [Parameter(Mandatory = $true)]
    [string]$PayloadUrl,
    [string]$BuildDirectory = "build\phase8-installer",
    [string]$InnoCompiler = "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe"
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$payloadSource = Join-Path $projectRoot "build\phase6-release\dist\SpawnTracker"
$phaseOutput = if ([System.IO.Path]::IsPathRooted($BuildDirectory)) {
    $BuildDirectory
} else {
    Join-Path $projectRoot $BuildDirectory
}
$payloadOutput = Join-Path $phaseOutput "payload"
$setupOutput = Join-Path $phaseOutput "output"
$installerPath = Join-Path $setupOutput "SpawnTracker-Setup.exe"
$installerScript = Join-Path $PSScriptRoot "SpawnTracker.iss"

$uri = $null
if (-not [System.Uri]::TryCreate($PayloadUrl, [System.UriKind]::Absolute, [ref]$uri)) {
    throw "Payload URL must be an absolute HTTPS URL."
}
if ($uri.Scheme -ne "https") {
    throw "Payload URL must use HTTPS."
}
if (-not (Test-Path -LiteralPath $InnoCompiler -PathType Leaf)) {
    throw "Inno Setup compiler not found: $InnoCompiler"
}
if (-not (Test-Path -LiteralPath (Join-Path $payloadSource "SpawnTracker.exe") -PathType Leaf)) {
    throw "Validated Lightweight Edition not found: $payloadSource"
}
if (Test-Path -LiteralPath $phaseOutput) {
    throw "Refusing to overwrite existing phase 8 files: $phaseOutput"
}

$payloadFiles = Get-ChildItem -LiteralPath $payloadSource -Recurse -File
$payloadSize = [int64](($payloadFiles | Measure-Object -Property Length -Sum).Sum)
if ($payloadSize -le 0) {
    throw "The application payload is empty: $payloadSource"
}

New-Item -ItemType Directory -Path $payloadOutput -Force | Out-Null
New-Item -ItemType Directory -Path $setupOutput -Force | Out-Null
$payloadArchive = Join-Path $payloadOutput "SpawnTracker-Payload.zip"

Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::CreateFromDirectory(
    $payloadSource,
    $payloadArchive,
    [System.IO.Compression.CompressionLevel]::Optimal,
    $false
)

$payloadHash = (Get-FileHash -LiteralPath $payloadArchive -Algorithm SHA256).Hash.ToLowerInvariant()
$arguments = @(
    "--output-dir=$setupOutput",
    "--define=PayloadURL=$PayloadUrl",
    "--define=PayloadSHA256=$payloadHash",
    "--define=PayloadSize=$payloadSize",
    $installerScript
)

& $InnoCompiler @arguments
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup compilation failed with exit code $LASTEXITCODE"
}
if (-not (Test-Path -LiteralPath $installerPath -PathType Leaf)) {
    throw "Inno Setup did not create the expected installer: $installerPath"
}

$archiveLength = (Get-Item -LiteralPath $payloadArchive).Length
$setupLength = (Get-Item -LiteralPath $installerPath).Length
Write-Output "Payload archive: $payloadArchive ($archiveLength bytes)"
Write-Output "Payload SHA-256: $payloadHash"
Write-Output "Installer: $installerPath ($setupLength bytes)"
