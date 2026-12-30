# AI Agent Instructions

## Project
SpawnTracker is a Windows desktop application for recording spawn
locations across 15 waves in Ghost of Tsushima Legends Nightmare Survival.

## Before working
1. Read this file.
2. Read docs/PROJECT_SPEC.md.
3. Read docs/UI_DESIGN.md.
4. Read docs/DATA_STRUCTURE.md.
5. Read docs/DECISIONS.md and docs/TODO.md.
6. Inspect the existing source code before modifying anything.

## Technology
- Python
- PySide6 for the GUI
- Lucide SVG icons
- QSS for styling
- JSON for persistent data

## Development principles
- Keep the application lightweight and modular.
- Preserve the established UI layout and interaction design.
- Do not invent map names, zones or spawn variants.
- Keep zone and spawn variant as separate data fields.
- A wave must never contain more than three entries.
- Keep output formats A, B and C independent of stored recording data.
- Do not overwrite user recordings without confirmation.
- Keep documentation updated when decisions or features change.
- Prefer small, understandable changes over unnecessary complexity.

## Workflow
Before implementing a feature, inspect its dependencies and existing behaviour.
After implementing it, update docs/TODO.md and relevant documentation.
