# Data Structure

SpawnTracker stores its map catalog and active recording separately as JSON files.

## Map catalog

File: `data/maps.json`

The file contains an array of map objects. Each map has:
- `id`: stable map identifier.
- `name`: full display name.
- `zones`: an array of zone definitions.

Each zone contains:
- `id`: stable zone identifier.
- `name`: display name.
- `spawn_variants`: an array of defined spawn variants.

Each spawn variant contains:
- `id`: stable variant identifier.
- `name`: display name.

The catalog currently defines six maps:
1. The Shores of Vengeance
2. The Defense of Aoi Village
3. The Shadows of War
4. Blood in the Snow
5. Twilight & Ashes
6. Blood & Steel

Each map currently has three defined zones. An empty `spawn_variants` array means no variants are currently defined for that zone; it does not establish that no other variants exist.

## Recording

Development file: `data/recordings.json`

Packaged Windows file: `<installation folder>\data\recordings.json`

On first launch, if the packaged recording file does not exist and
`%LOCALAPPDATA%\SpawnTracker\recordings.json` exists, SpawnTracker copies the
legacy file into the installation folder. The original remains in place during
migration. The containing directory is created automatically when a recording
is saved.

SpawnTracker maintains one active recording. The JSON root is a single object containing:

- `id`: UUID string.
- `name`: recording name, currently based on the selected map.
- `map_id`: stable map identifier.
- `created_at`: ISO 8601 UTC timestamp.
- `modified_at`: ISO 8601 UTC timestamp.
- `waves`: array containing exactly 15 waves.

The displayed date is converted from UTC to the computer's local timezone.

## Wave

Each wave contains an ordered `entries` array.

A wave can contain zero to three entries. Array order determines the display order.

## Entry

Each entry contains exactly:
- `zone_id`
- `spawn_variant_id`

Zone and variant identifiers are stored separately. The `unknown` variant identifier represents an entry where a specific variant has not been selected or established.

Display names are resolved separately from stored identifiers.

## Output formats

Output formatting is handled by `src/core/output.py`.

- Format A: numbered entries separated by a middle dot.
- Format B: `Wave N:` labels with comma-separated zone names.
- Format C: numbered entries separated by slashes.

Output formatting does not modify persisted recording data.

## Storage and validation

The recording model is implemented in `src/core/models.py`.
JSON persistence is implemented in `src/core/repositories.py`.

Persistence behaviour:
- Missing or empty files load as no active recording.
- Invalid JSON and invalid recording contents raise `PersistenceError`.
- Recording data is validated before saving.
- Writes use a temporary file followed by atomic replacement.
- Legacy recording arrays remain readable.
- On migration from a legacy array, the original is backed up as `recordings.legacy-array.json`.
- Packaged installs migrate the prior LocalAppData recording by copying it only when the install-folder destination is absent.
- Only one active recording is permitted.

`JsonMapCatalog` provides JSON array storage for map definitions.

## Important rules

- A recording always contains exactly 15 waves.
- A wave cannot contain more than three entries.
- Entry order must be preserved.
- Zone IDs and spawn variant IDs must remain separate.
- Display names must not be used as permanent identifiers.
- Output formatting must not alter stored data.
- Existing recordings must not be silently overwritten.
