# UI Design

SpawnTracker uses a compact dark interface with charcoal panels, muted text, and gold accents.

Shared dimensions and theme values are defined in `src/ui/theme.py`. Shared styling is in `src/assets/style.qss`.

## Main window

The main window uses the native Windows title bar and displays the SpawnTracker application identity.

The application contains three scenes managed by a stacked widget.

## Home

The Home screen displays:
- The active recording date.
- The selected map's abbreviated display name.
- Output format selection (A, B, or C).
- The recording's 15 waves.
- NEW and EDIT actions.
- Copy and Pop-out actions.
- Show More and Show Less controls.

The recording list initially shows a compact set of waves. Show More expands the list to show all 15.

The displayed date is derived from the recording timestamp and converted to local time.

## Map Selection

The Map Selection screen displays the six maps defined in `data/maps.json`.

The Home screen uses abbreviated map labels for presentation. The full map names remain the canonical catalog names.

## Wave Editor

The Wave Editor provides:
- A selector for waves 01 through 15.
- Previous and Next wave navigation.
- Three ordered entry slots per wave.
- Zone selection from the selected map.
- Entry reordering and removal.
- Save and Back actions.

A wave can contain no more than three entries. Entries are stored in order.

Leaving with unsaved changes prompts the user to Save or Cancel.

## Output formats

The application supports three presentation formats:
- A: numbered lines with middle-dot separators.
- B: `Wave N:` labels with comma-separated zone names.
- C: numbered lines with slash separators.

The selected format is shared by the Home screen and Pop-out window. Copy uses the selected format and includes the recording header.

## Pop-out window

The pop-out is a separate, movable Qt window displaying the active recording.

It supports:
- Pinning above other windows.
- Expanding and collapsing the displayed waves.
- The selected output format.

Closing the pop-out does not change the active recording.

## Visual direction

- Near-black application background.
- Charcoal panels.
- Muted blue-gray text.
- Gold accents for important icons and interactions.
- Lucide SVG icons.
- Bahnschrift typography with system fallbacks.
- Shared QSS styling and theme metrics.

## Assets

Application assets are stored in `src/assets/`:
- `logo.png`
- `logo.ico` (multi-resolution Windows application icon generated from `logo.png`)
- `icons/`
- `style.qss`
