# UI Design

The original handwritten sketches are the primary layout reference.

## Homepage
The homepage follows `docs/design/home.png` and `docs/design/ui_preview.py`:
a 36px header with date, map name, and a bordered A/B/C segment; a broad recording
list; and a narrow right column with NEW and EDIT tiles. The collapsed fixed
window is 430x327 client pixels, sized to match the map-selection scene. The
initial recording list shows rows 1–7, so switching to map selection does not
resize the window. Show More reveals rows 8–15 and resizes the fixed window and
both panels to fit. At launch the window is positioned for the expanded height.
Expanding vertically recenters the resized window only when it would be below
the monitor center; collapsing keeps its new top position. Show More, Copy, and
Pop-out share the top-right of row 1. The NEW and EDIT tiles center each icon
and label together in one horizontal group without nested tile backgrounds.
Rows have no individual card background. Action tiles use the full available
column width.
Text in rows 1 and 3 is subtly blurred in the collapsed view. Compact sizes are
defined in `src/ui/theme.py`.

## Map Selection
The map scene has a padded, vertically centered SELECT MAP heading, a horizontal divider,
and the six supplied map names centered in uppercase with a light font weight,
arranged in a single vertical column with 8px row gaps inside a panel using the
Home screen surface and border. Hover adds faint gold gradients at both row
ends, gold text that grows slightly, and centered top and bottom gold rules
spanning 95% of the row with faded ends. A
full-height BACK tile fills the 120px right panel with the Home screen's gold
hover treatment. Zone and spawn variant data remain unpopulated. The fixed
window height is set to fit the full list.

## Wave Editor
The editor has a continuous full-width top strip with the current wave as a
`WAVE NN` label and adjacent chevron menu listing waves 01–15, plus NEXT and
PREV controls. Below it are two bordered vertical panels split evenly: the left
contains three numbered entry placeholders with up/down and remove controls,
and the right contains the available zones. Save and Back share a full-width
footer with equal-width tiles and a centered divider. Save writes all fifteen
waves to `data/recordings.json`. Back asks to Save or Cancel only when editor
entries changed; either choice returns Home. Slots begin as `---` with a blank
variant. Clicking a known right-side zone fills the topmost empty slot;
chevrons swap an entry with an adjacent slot and X clears it. Slots are tracked
per wave. Gold angled up/down chevrons sit beside each number, and an X appears
only while an occupied entry is hovered. Boundary
chevrons are disabled. The three equal-height entry rows line up with the right-side
zone rows, fill the space below the top strip through the footer divider, reach the
panel edges, touch with no gaps, and use a blue-gray hover fill without a border.
The three zone rows share the available panel height. The right panel reaches
the window sides and uses the app background color. Shores of
Vengeance shows CLIFF, BEACH, and BOAT; other maps keep placeholder labels.
Zone rows use the full-tile gold hover treatment from the Home actions. The
The homepage wave list shows each saved wave number and its ordered spawn names,
using `---` for empty waves. Edit Existing directly opens the one active saved
recording. Create New requires confirmation before replacing it. Saving edits or
new recordings updates or replaces the active recording rather than creating a
second recording. Until variant selection is implemented, newly entered zones
save with the `unknown` spawn variant ID and display only the zone name.

### Back behaviour
Ask the user whether to save or cancel before leaving.
Do not silently discard unsaved changes.

## Visual direction
- Near-black window background, charcoal panels, muted slate text, and gold icon
  accents from the supplied theme reference.
- Lucide SVG outline icons.
- One shared QSS stylesheet with understated borders and hover states.
- Bahnschrift typography with Aptos and Segoe UI fallbacks; the date and
  uppercase map title use regular weight.
- Shared dimensions and palette are defined in `src/ui/theme.py`; QSS tokens
  expand from these values at startup.
- 4px horizontal outer padding and panel/row gaps; 2px top, bottom, and vertical
  section gaps; 6px corner radius. The divider after the date uses a brighter
  slate tone.
- Keep the native Windows title bar. The Home window is fixed size and grows
  programmatically when Show More expands the list.

## Pop-out window
The pop-out is a separate, resizable Qt window that uses the active recording
and the currently selected A/B/C format. A pin control toggles
`WindowStaysOnTopHint`; a gold border provides the pinned visual state. Show
More reveals waves 8–15. Closing the pop-out does not change main-window state, and reopening it uses the latest saved recording.

## Application shell status
The PySide6 application is implemented in `main.py` and `src/ui/`. A
`QStackedWidget` switches among Home, Map Selection, and Wave Editor. Recording
data is loaded and saved through the JSON repository. Shared output formatting
is in `src/core/output.py`; Homepage and pop-out use the same output-format
rules. Shared styling is in `src/assets/style.qss` with
values in `src/ui/theme.py`.

## Reference sketches
The two original handwritten UI sketches are supplied in the
initial ChatGPT conversation. They should be retained as visual
references when available.
