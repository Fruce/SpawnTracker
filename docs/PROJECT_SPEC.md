# Project Specification

## Objective
Create a lightweight desktop tool to document the three spawn locations
across the 15 waves of Ghost of Tsushima Legends Nightmare Survival.

## Main features
- Create and save recordings.
- Edit existing recordings.
- Select from six maps.
- Record spawn information for 15 waves.
- Maximum of three entries per wave.
- Copy recordings to clipboard.
- Display recordings in an always-on-top pop-out overlay.
- Three output formats: A, B and C.
- Expand the homepage recording list using Show More.

## Application scenes

### 1. Homepage
Features:
- List saved recordings.
- Show More.
- Copy.
- Pop-out.
- Create New.
- Edit Existing.
- Output format selection: A, B and C.

The selected format controls the presentation of copied and popped-out data.
It must not modify the underlying recording.

### 2. Map Selection
Display six available maps.
Selecting a map opens the wave editor.

### 3. Wave Editor
- Display the selected map.
- Display its three map-specific zones.
- Display the current wave, with a dropdown listing waves 1 through 15.
- Next and Previous navigation.
- Save.
- Back to homepage.
- Three maximum spawn entries per wave.

Each entry:
- Displays its selected zone.
- Provides a spawn variant selector.
- Provides an X control on hover to remove the entry.
- Provides up/down controls to change entry order.

The Back action must offer Save or Cancel.
Save commits the recording and returns home.
Cancel returns home without saving pending changes.

The Save button also saves the recording.

## Spawn selection
Zones can have multiple spawn variants.

Example:
Zone: Cliff
- Cliff Forest
- Cliff Hut
- ?? (Unknown)

The available spawn variants depend on the selected zone.

The actual six maps, zone names and spawn variants remain to be defined.

## Pop-out overlay
- Compact, independently movable and resizable window.
- Pin button toggles always-on-top behaviour and shows its active state.
- Show More reveals waves 8–15.
- Copy uses the selected output format and copies only visible wave rows.
- The window reads the latest active recording and selected format.
- Designed for use alongside the game and testable with borderless fullscreen.

## Output formats
- Format A: `1. Cliff · Boat`.
- Format B: `Wave 1: Cliff, Boat`.
- Format C: `1 — Cliff / Boat`.
- Empty waves use `---` in every format.

## Unspecified
- Map names and their zones.
