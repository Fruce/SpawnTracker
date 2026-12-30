# Data Structure

The model and JSON repositories are implemented in `src/core/models.py` and
`src/core/repositories.py`. IDs are stable strings; timestamps are ISO 8601 UTC
strings ending in `Z`. JSON is UTF-8 and stores one active recording as an object.

## Recording
Each recording should contain:
- Unique ID.
- Map ID.
- Recording name or title.
- Creation and modification timestamps.
- Fifteen waves.

## Wave
Each wave contains an ordered list of entries. Entry order is preserved when
serializing and loading.

Maximum entries per wave: 3.

## Entry
Each entry contains separate `zone_id` and `spawn_variant_id` fields. Both are
non-empty catalog identifiers, never display names.

Until the UI has a spawn variant selector, entries created from a selected zone
persist the `unknown` variant ID. The Home screen displays that entry using its
zone name. This keeps the required variant field separate without inventing
map-specific variants.

Recording JSON shape:

```json
{
  "id": "UUID string",
  "name": "Recording name",
  "map_id": "map identifier",
  "created_at": "2026-01-01T12:00:00Z",
  "modified_at": "2026-01-01T12:00:00Z",
  "waves": [{"entries": [{"zone_id": "zone-id", "spawn_variant_id": "variant-id"}]}]
}
```

The `waves` array always has exactly 15 elements. Each wave has zero to three
entries. Empty waves are represented by `{"entries": []}`. Array position is
the wave number (first element is wave 1); no redundant wave number is stored.

## Map definitions
Map definitions should be stored separately from recordings.

Each future map object should define:
- Unique map ID.
- Display name.
- Three zones.
- Available spawn variants for each zone.

`data/maps.json` currently contains an empty array. `JsonMapCatalog` provides
array persistence without seeding unconfirmed map names, zones, or variants;
the exact object schema and validation will be finalized with authoritative data.

## Storage
- data/maps.json: map definitions.
- data/recordings.json: the single active recording, or an empty array when no recording exists.

Missing or zero-byte files load as no active recording. Legacy JSON arrays are
accepted for migration and the latest valid array entry becomes the active
recording. Invalid JSON or invalid recording contents raise `PersistenceError`.
Saves validate the recording and use a temporary file followed by atomic
replacement, so invalid input does not overwrite existing data.

## Important
Zone and spawn variant must remain separate fields.
Display names should not be used as permanent identifiers.
Output formatting must not alter stored recording data.

## Migration from Legacy Array Format
Recordings JSON previously stored recordings as arrays. The legacy format is
accepted by `load_all()` and `load_active()`. Saving creates the new object
format containing exactly one active recording. Before the first migration
save, the repository copies a legacy array to `recordings.legacy-array.json`.
This backup is created only once, so existing legacy recordings remain
recoverable while the active file contains only the active recording.
