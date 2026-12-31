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

## Run

From the project root:

```powershell
.\.venv\Scripts\python.exe main.py
```

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

## Project structure

- `main.py` - application entry point.
- `src/core/` - recording models, persistence, and output formatting.
- `src/ui/` - application windows, screens, and theme.
- `src/assets/` - application logo, icons, and stylesheet.
- `data/maps.json` - map catalog.
- `data/recordings.json` - active recording.
- `tests/` - automated tests.
- `docs/` - project documentation.

See `AGENTS.md` for AI-assisted development instructions.
