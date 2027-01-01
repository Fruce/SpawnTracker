param(
    [Parameter(Mandatory = $true)]
    [string]$PayloadUrl,
    [Parameter(Mandatory = $true)]
    [string]$ExpectedSha256,
    [Parameter(Mandatory = $true)]
    [string]$InstallDir
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$archivePath = $null
$stagingPath = $null

try {
    $uri = [System.Uri]$PayloadUrl
    if (-not $uri.IsAbsoluteUri -or $uri.Scheme -ne "https") {
        if (-not ($uri.IsAbsoluteUri -and $uri.Scheme -eq "http" -and $uri.IsLoopback)) {
            throw "Payload URL must use HTTPS. HTTP is allowed only for local loopback tests."
        }
    }
    if ($ExpectedSha256 -notmatch '^[A-Fa-f0-9]{64}$') {
        throw "The configured SHA-256 value is invalid."
    }

    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $token = [Guid]::NewGuid().ToString("N")
    $archivePath = Join-Path $env:TEMP "SpawnTracker-$token.zip"
    $stagingPath = Join-Path $env:TEMP "SpawnTracker-$token-stage"
    Invoke-WebRequest -Uri $uri -OutFile $archivePath -UseBasicParsing

    $actualHash = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash
    if (-not [string]::Equals($actualHash, $ExpectedSha256, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Payload SHA-256 mismatch. Expected $ExpectedSha256; received $actualHash."
    }

    New-Item -ItemType Directory -Path $stagingPath | Out-Null
    Expand-Archive -LiteralPath $archivePath -DestinationPath $stagingPath -Force
    if (-not (Test-Path -LiteralPath (Join-Path $stagingPath "SpawnTracker.exe") -PathType Leaf)) {
        throw "The verified ZIP did not contain SpawnTracker.exe at its root."
    }

    New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
    Copy-Item -Path (Join-Path $stagingPath "*") -Destination $InstallDir -Recurse -Force
    exit 0
}
catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
finally {
    if ($archivePath -and (Test-Path -LiteralPath $archivePath)) {
        Remove-Item -LiteralPath $archivePath -Force -ErrorAction SilentlyContinue
    }
    if ($stagingPath -and (Test-Path -LiteralPath $stagingPath)) {
        Remove-Item -LiteralPath $stagingPath -Recurse -Force -ErrorAction SilentlyContinue
    }
}
