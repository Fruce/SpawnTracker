param(
    [string]$Python = ".build-venv\Scripts\python.exe",
    [string]$OutputDirectory = "build\phase5-group4\dist",
    [string]$WorkDirectory = "build\phase5-group4\work",
    [string]$SpecDirectory = "build\phase5-group4\spec"
)

$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
$pythonPath = if ([System.IO.Path]::IsPathRooted($Python)) {
    $Python
} else {
    Join-Path $projectRoot $Python
}

if (-not (Test-Path -LiteralPath $pythonPath -PathType Leaf)) {
    throw "Python executable not found: $pythonPath"
}

$outputPath = if ([System.IO.Path]::IsPathRooted($OutputDirectory)) {
    $OutputDirectory
} else {
    Join-Path $projectRoot $OutputDirectory
}
$workPath = if ([System.IO.Path]::IsPathRooted($WorkDirectory)) {
    $WorkDirectory
} else {
    Join-Path $projectRoot $WorkDirectory
}
$specPath = if ([System.IO.Path]::IsPathRooted($SpecDirectory)) {
    $SpecDirectory
} else {
    Join-Path $projectRoot $SpecDirectory
}
$bundlePath = Join-Path $outputPath "SpawnTracker"
$applicationIcon = Join-Path $projectRoot "src\assets\logo.ico"
$versionInfo = Join-Path $projectRoot "src\assets\version_info.txt"
if (Test-Path -LiteralPath $bundlePath) {
    throw "Refusing to overwrite an existing bundle: $bundlePath"
}
foreach ($requiredFile in @($applicationIcon, $versionInfo)) {
    if (-not (Test-Path -LiteralPath $requiredFile -PathType Leaf)) {
        throw "Required Windows application resource not found: $requiredFile"
    }
}

$iconNames = @(
    "arrow-left-gold.svg",
    "chevron-down.svg",
    "chevron-up.svg",
    "chevrons-down.svg",
    "chevrons-up.svg",
    "copy.svg",
    "edit-gold.svg",
    "external-link.svg",
    "pin.svg",
    "plus-gold.svg",
    "save-gold.svg",
    "triangle-down-disabled.svg",
    "triangle-down.svg",
    "triangle-up-disabled.svg",
    "triangle-up.svg",
    "x-hover.svg",
    "x.svg"
)

$arguments = @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--clean",
    "--onedir",
    "--windowed",
    "--name", "SpawnTracker",
    "--icon", $applicationIcon,
    "--version-file", $versionInfo,
    "--noupx",
    "--distpath", $outputPath,
    "--workpath", $workPath,
    "--specpath", $specPath
)

$dataFiles = @(
    @{ Source = "src\assets\logo.png"; Destination = "src\assets" },
    @{ Source = "src\assets\logo.ico"; Destination = "src\assets" },
    @{ Source = "src\assets\style.qss"; Destination = "src\assets" },
    @{ Source = "data\maps.json"; Destination = "data" }
)
foreach ($iconName in $iconNames) {
    $dataFiles += @{
        Source = "src\assets\icons\$iconName"
        Destination = "src\assets\icons"
    }
}

foreach ($item in $dataFiles) {
    $sourcePath = Join-Path $projectRoot $item.Source
    if (-not (Test-Path -LiteralPath $sourcePath -PathType Leaf)) {
        throw "Required packaging asset not found: $sourcePath"
    }
    $arguments += @(
        "--add-data",
        "$sourcePath;$($item.Destination)"
    )
}

$arguments += (Join-Path $projectRoot "main.py")
Push-Location $projectRoot
try {
    & $pythonPath @arguments
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller failed with exit code $LASTEXITCODE"
    }

    $softwareOpenGlPath = Join-Path $bundlePath "_internal\PySide6\opengl32sw.dll"
    if (-not (Test-Path -LiteralPath $softwareOpenGlPath -PathType Leaf)) {
        throw "Expected Qt software OpenGL library was not collected: $softwareOpenGlPath"
    }
    Remove-Item -LiteralPath $softwareOpenGlPath
} finally {
    Pop-Location
}
