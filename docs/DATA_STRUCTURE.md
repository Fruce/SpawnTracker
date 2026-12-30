# Data Structure

## Recording
Each recording should contain:
- Unique ID.
- Map ID.
- Recording name or title.
- Creation and modification timestamps.
- Fifteen waves.

## Wave
Each wave contains an ordered list of entries.

Maximum entries per wave: 3.

## Entry
Each entry contains:
- Zone ID.
- Spawn variant ID.

Example:

{
  "wave": 1,
  "entries": [
    {
      "zone": "cliff",
      "spawn": "cliff_forest"
    },
    {
      "zone": "beach",
      "spawn": "unknown"
    },
    {
      "zone": "boat",
      "spawn": "boat"
    }
  ]
}

## Map definitions
Map definitions should be stored separately from recordings.

Each map should define:
- Unique map ID.
- Display name.
- Three zones.
- Available spawn variants for each zone.

## Storage
- data/maps.json: map definitions.
- data/recordings.json: saved recordings.

## Important
Zone and spawn variant must remain separate fields.
Display names should not be used as permanent identifiers.
Output formatting must not alter stored recording data.
