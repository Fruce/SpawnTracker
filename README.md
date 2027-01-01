# SpawnTracker

SpawnTracker is a Windows desktop application for documenting spawn locations across 15 waves in Ghost of Tsushima: Legends - Nightmare Survival.

## Features
- Six selectable maps with map-specific zones and defined spawn variants.
- One active recording at a time.
- Recording creation and editing with confirmation before replacing an existing recording.
- Fifteen waves per recording, with up to three ordered entries per wave.
- Wave entry addition, reordering, and removal.
- Three output formats: A, B, and C.
- Clipboard copying in the selected format.
- Independent pop-out window with pinning and expanded wave display.
- Persistent JSON storage.
- Unsaved-change protection when leaving the editor.

## Technology
- Python
- PySide6
- Qt Style Sheets (QSS)
- Lucide SVG icons
- JSON persistence
- NSIS per-user Windows web installer

## Run

From the project root:

```powershell
.\.venv\Scripts\python.exe main.py
```

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## Build the Windows app

The supported build environment is 64-bit CPython **3.11.9** on Windows.
Check that `python --version` prints `Python 3.11.9` before creating the
build environment. The project pins PySide6, PyInstaller, and the PyInstaller
hooks in its requirements files; use this interpreter version for consistent
bundle contents.

From the project root, create the build environment, install the pinned build
dependencies, and run the one-folder build script:

```powershell
python -m venv .build-venv
.\.build-venv\Scripts\python.exe --version
.\.build-venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\build.ps1
```

The script builds a no-UPX one-folder bundle at
`build/phase5-group4/dist/SpawnTracker/`. It refuses to overwrite an existing
bundle and removes `opengl32sw.dll` from the new bundle after PyInstaller
completes. To build another clean candidate, pass new output, work, and spec
directories, for example:

```powershell
.\build.ps1 -OutputDirectory 'build\release-candidate\dist' `
    -WorkDirectory 'build\release-candidate\work' `
    -SpecDirectory 'build\release-candidate\spec'
```

## Install and launch on Windows

Run `SpawnTracker-Setup.exe` to install the one-folder application. The
per-user default is `%LOCALAPPDATA%\Programs\SpawnTracker`; the installer
creates a Start Menu shortcut and offers an optional desktop shortcut. The
application is listed under Windows Settings → Apps → Installed apps and can
be removed there or with its uninstaller.

Application files, recordings, and settings are stored in the installation
folder. The packaged app saves recordings at
`<installation folder>\data\recordings.json`. On first launch, an existing
`%LOCALAPPDATA%\SpawnTracker\recordings.json` is copied to that location when
the destination does not exist; migration leaves the original in place. The
uninstaller warns before deleting the installation folder and legacy
`%LOCALAPPDATA%\SpawnTracker` data. Development runs continue to use
`data/recordings.json`.

## Project structure

- `main.py` - application entry point.
- `src/core/` - recording models, persistence, and output formatting.
- `src/ui/` - application windows, screens, and theme.
- `src/assets/` - application logo, icons, and stylesheet.
- `data/maps.json` - map catalog.
- `data/recordings.json` - development recording file.
- `tests/` - automated tests.
- `docs/` - project documentation.

See `AGENTS.md` for AI-assisted development instructions.
