# Development Progress

## Phase 1 - Foundation
- [ ] Create Python virtual environment.
- [ ] Install PySide6.
- [x] Establish application entry point.
- [x] Create main application window.
- [x] Implement scene navigation.

## Phase 2 - Data
- [ ] Define six map configurations.
- [ ] Define zones and spawn variants.
- [x] Implement recording model.
- [x] Implement JSON loading and saving.
- [x] Add built-in `unittest` coverage for model and persistence behavior.
- [x] Prepare empty map catalog JSON persistence without inventing map data.

## Phase 3 - User Interface
- [x] Compact homepage aligned with the supplied preview, including 3/15 Show
  More behavior, row-1 controls, and subtle row fades.
- [x] Map selection with six vertical, hover-highlighted placeholders and a
  scene-sized fixed window.
- [x] Compact wave editor matching the supplied reference sizing and alignment.
- [ ] Spawn variant selection.
- [x] Entry reordering and removal.
- [x] Save all 15 waves to JSON and show their ordered entries on Home.
- [x] Unsaved changes Save/Cancel prompt on Back.
- [x] Edit the one active recording directly, without a recording-selection dialog.
- [x] Create New requires confirmation before replacing the active recording.

## Phase 4 - Output
- [x] Define format A.
- [x] Define format B.
- [x] Define format C.
- [x] Clipboard integration.
- [x] Pop-out overlay with pin and Show More.

## Phase 5 - Finishing
- [ ] Styling and icon integration.
- [ ] Testing.
- [ ] Windows executable packaging.

Run the data tests from the project root with
`python -m unittest discover -s tests`.
