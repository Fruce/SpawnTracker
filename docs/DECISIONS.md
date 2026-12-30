# Development Decisions

## Confirmed
1. Python is the programming language.
2. PySide6 is the GUI framework.
3. Lucide SVG is the icon library.
4. QSS is used for styling.
5. JSON is used for persistence.
6. The application has three main scenes.
7. There are six selectable maps.
8. Each recording contains 15 waves.
9. Each wave allows a maximum of three entries.
10. Each map has three unique zones.
11. Each zone can have multiple spawn variants.
12. Unknown spawn variant is represented by ??.
13. Entries can be reordered and removed.
14. Formats A, B and C affect output presentation.
15. The application supports clipboard copying and pop-out.
16. Back requires a Save or Cancel decision.
17. Recording and persistence models live in `src/core/` and use only the
    Python standard library.
18. Recording IDs use UUIDs; creation and modification timestamps are ISO 8601
    UTC strings ending in `Z`.
19. Recording JSON uses a fixed 15-element waves array, with ordered entry
    arrays and a maximum of three entries per wave.
20. Missing or empty JSON files load as empty arrays. Malformed or invalid data
    raises an error and is not silently replaced.
21. JSON saves validate first and use atomic file replacement.
22. SpawnTracker maintains one active recording; Create New requires confirmation
    before replacement and Edit Existing opens it directly.
23. Legacy array JSON is readable and saved through the active-recording format,
    with the original array retained in a backup file during migration.
24. Format A uses `1. Cliff · Boat` style wave lines.
25. Format B uses `Wave 1: Cliff, Boat` style wave lines.
26. Format C uses `1 — Cliff / Boat` style wave lines.

## Pending decisions
- Exact map definitions.
- Exact spawn variants.
- Recording naming and duplicate handling.
- The final map object schema and its validation, pending authoritative map
  names, zones, and spawn variants.
