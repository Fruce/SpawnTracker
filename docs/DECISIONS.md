# Development Decisions

## Technology
1. Python is the application language.
2. PySide6 is the GUI framework.
3. Lucide SVG icons are used for interface icons.
4. Qt Style Sheets (QSS) provide application styling.
5. JSON is used for persistent data.

## Application structure
6. The application has three main scenes: Home, Map Selection, and Wave Editor.
7. The application maintains one active recording.
8. A recording is associated with one selected map.
9. The application supports a separate pop-out recording window.

## Map catalog
10. Six maps are currently defined in `data/maps.json`.
11. Each map currently has three defined zones.
12. Spawn variants are stored separately from zones.
13. Only confirmed map, zone, and variant information should be added.
14. An empty variant list means no variants are currently defined for that zone.

## Recording model
15. Each recording contains exactly 15 waves.
16. Each wave allows a maximum of three entries.
17. Entry order is significant.
18. Recording IDs use UUIDs.
19. Creation and modification timestamps use ISO 8601 UTC strings ending in `Z`.
20. The application displays timestamps in the computer's local timezone.
21. A new recording requires confirmation before replacing the active recording.
22. Editing opens the active recording directly.
23. Leaving the editor with unsaved changes requires a Save or Cancel decision.

## Persistence
24. Recording and persistence models live in `src/core/`.
25. JSON data is validated before saving.
26. Writes use atomic file replacement.
27. Invalid data must not silently overwrite valid data.
28. Legacy recording arrays remain readable.
29. The original legacy array is retained in `recordings.legacy-array.json` during migration.

## Output
30. Formats A, B, and C affect presentation only.
31. Clipboard copying uses the selected output format.
32. Home and pop-out use the shared output formatting implementation.
33. The pop-out supports pinning and expanded wave display.

## Maintenance
34. Keep the application lightweight and modular.
35. Preserve established UI behaviour when making changes.
36. Do not invent map names, zones, or spawn variants.
37. Update documentation when application behaviour or data definitions change.
38. Packaged Windows recordings use `<installation folder>\data\recordings.json`; development recordings remain in `data/recordings.json`.
39. On first packaged launch, an existing `%LOCALAPPDATA%\SpawnTracker\recordings.json` is copied to the install folder only if the destination does not exist. The original remains during migration.
40. The NSIS uninstaller removes the installation folder and `%LOCALAPPDATA%\SpawnTracker` only after the user confirms permanent deletion.
41. Packaged Windows builds use the multi-resolution icon generated from `src/assets/logo.png`; the app executable and installer carry Fruce publisher metadata.
