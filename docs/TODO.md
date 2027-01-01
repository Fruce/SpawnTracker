# Development Status

## Application
- [x] Python and PySide6 application foundation.
- [x] Main window and three-scene navigation.
- [x] Home screen with recording list and Show More behaviour.
- [x] Map selection screen.
- [x] Wave editor.
- [x] Dark theme and gold-accent styling.
- [x] Application logo and SVG icon integration.
- [x] Native window title and application icon.

## Map catalog
- [x] Six map definitions.
- [x] Three zones defined for each map.
- [x] Confirmed spawn variant definitions stored separately from zones.
- [x] Blood & Steel zones: Camp, Cliff, and Island.

## Recording
- [x] Recording creation and editing.
- [x] Fifteen waves per recording.
- [x] Maximum of three entries per wave.
- [x] Entry reordering and removal.
- [x] JSON persistence.
- [x] Save and Cancel handling for unsaved changes.
- [x] Confirmation before replacing the active recording.
- [x] Modification timestamps.
- [x] Legacy recording format compatibility and backup.

## Output
- [x] Format A.
- [x] Format B.
- [x] Format C.
- [x] Clipboard integration.
- [x] Pop-out window.
- [x] Pop-out pinning and expanded view.

## Maintenance
- [x] Automated model and persistence tests.
- [x] Automated output and UI tests.
- [x] GUI geometry checks and review screenshots for all four screens.
- [x] Pytest-Qt workflow tests for navigation, editing, saving, clipboard, and pop-out behavior.
- [x] Repeatable PyInstaller one-folder build configuration.
- [x] Isolated no-UPX build configuration with the software OpenGL DLL excluded.
- [x] Packaged save, reopen, navigation, map loading, and clipboard smoke test using isolated user data.
- [x] Packaged recordings use the install folder, with first-launch copy migration from the prior LocalAppData location.
- [x] NSIS uninstall requires confirmation before removing installation files and per-user SpawnTracker data.
- [x] Windows application icon, version metadata, Fruce developer credit, and per-user Installed Apps registration.
- [x] Clean release-candidate build, full pytest suite, and packaged workflow smoke tests using isolated data.
- [ ] Manual installation, GUI, and compatibility testing on the target Windows environment.
- [ ] Final release review and approval.

## Future work
- Review whether additional spawn variants need to be added as they are confirmed.
- Avoid changing established UI behaviour without a specific requirement.
