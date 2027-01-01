"""Unit tests for SpawnTracker models and JSON persistence."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

import src.core.repositories as repositories_module
from src.core import JsonMapCatalog, JsonRecordingRepository, PersistenceError, Recording, SpawnEntry, Wave, create_recording


class RecordingModelTests(unittest.TestCase):
    def test_create_recording_has_uuid_utc_times_and_fifteen_waves(self) -> None:
        recording = create_recording("Nightmare run", "pending_map_id")
        UUID(recording.id)
        self.assertEqual(len(recording.waves), 15)
        self.assertTrue(recording.created_at.endswith("Z"))
        self.assertEqual(recording.created_at, recording.modified_at)

    def test_entry_order_is_preserved_in_round_trip(self) -> None:
        recording = create_recording("Run", "map-id")
        ordered = (SpawnEntry("zone-a", "spawn-2"), SpawnEntry("zone-a", "spawn-1"))
        changed = Recording(recording.id, recording.name, recording.map_id, recording.created_at,
                            recording.modified_at, (Wave(ordered),) + recording.waves[1:])
        self.assertEqual(Recording.from_dict(changed.to_dict()).waves[0].entries, ordered)

    def test_rejects_invalid_wave_count_entry_limit_and_name(self) -> None:
        with self.assertRaises(ValueError):
            Wave((SpawnEntry("z", "a"),) * 4)
        recording = create_recording("Run", "map-id")
        with self.assertRaises(ValueError):
            Recording(recording.id, recording.name, recording.map_id, recording.created_at,
                      recording.modified_at, recording.waves[:-1])
        with self.assertRaises(ValueError):
            create_recording(" ", "map-id")


class JsonPersistenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "recordings.json"
        self.repository = JsonRecordingRepository(self.path)

    def test_missing_and_empty_files_load_as_empty(self) -> None:
        self.assertEqual(self.repository.load_all(), [])
        self.path.write_text("", encoding="utf-8")
        self.assertEqual(self.repository.load_all(), [])

    def test_save_and_load_round_trip(self) -> None:
        recording = create_recording("Run", "map-id")
        self.repository.save_all([recording])
        self.assertFalse(self.path.read_bytes().startswith(b"\xef\xbb\xbf"))
        reopened_repository = JsonRecordingRepository(self.path)
        self.assertEqual(reopened_repository.load_all(), [recording])

    def test_saving_existing_recording_reads_existing_json_once(self) -> None:
        recording = create_recording("Run", "map-id")
        self.repository.save_active(recording)

        with patch.object(
            repositories_module,
            "_read_json",
            wraps=repositories_module._read_json,
        ) as read_json:
            self.repository.save_active(recording)

        self.assertEqual(read_json.call_count, 1)

    def test_save_active_still_validates_before_overwriting(self) -> None:
        original = create_recording("Saved", "map-id")
        self.repository.save_active(original)
        original_bytes = self.path.read_bytes()

        invalid = create_recording("Invalid", "map-id")
        object.__setattr__(invalid, "name", "")
        with self.assertRaisesRegex(PersistenceError, "Refusing to save invalid recording"):
            self.repository.save_active(invalid)

        self.assertEqual(self.path.read_bytes(), original_bytes)

    def test_bom_recordings_load_and_migrate_to_object_without_bom(self) -> None:
        original = create_recording("Existing", "map-id")
        self.path.write_bytes(
            b"\xef\xbb\xbf"
            + json.dumps([original.to_dict()], ensure_ascii=False).encode("utf-8")
        )

        self.assertEqual(self.repository.load_active(), original)
        self.repository.save_active(original)

        self.assertFalse(self.path.read_bytes().startswith(b"\xef\xbb\xbf"))
        persisted = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertIsInstance(persisted, dict)
        self.assertEqual(JsonRecordingRepository(self.path).load_active(), original)

    def test_legacy_multiple_recordings_choose_latest_and_create_backup_on_save(self) -> None:
        first = create_recording("Old", "old-map")
        latest = create_recording("Latest", "latest-map")
        self.path.write_text(
            json.dumps([first.to_dict(), latest.to_dict()], ensure_ascii=False),
            encoding="utf-8",
        )

        self.assertEqual(self.repository.load_active(), latest)
        self.repository.save_active(latest)

        backup = self.path.with_name("recordings.legacy-array.json")
        self.assertTrue(backup.exists())
        self.assertEqual(
            json.loads(backup.read_text(encoding="utf-8")),
            [first.to_dict(), latest.to_dict()],
        )
        persisted = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertIsInstance(persisted, dict)
        self.assertEqual(persisted["id"], latest.id)

    def test_save_rejects_multiple_distinct_recordings(self) -> None:
        first = create_recording("First", "first-map")
        second = create_recording("Second", "second-map")

        with self.assertRaisesRegex(PersistenceError, "only one active recording"):
            self.repository.save_all([first, second])

    def test_invalid_utf8_is_reported_without_overwriting_existing_bytes(self) -> None:
        original = b"\xff\xfe{bad json}"
        self.path.write_bytes(original)

        with self.assertRaisesRegex(PersistenceError, "valid UTF-8 JSON"):
            self.repository.load_all()
        with self.assertRaisesRegex(PersistenceError, "valid UTF-8 JSON"):
            self.repository.save_all([])
        self.assertEqual(self.path.read_bytes(), original)

    def test_malformed_json_is_not_overwritten(self) -> None:
        original = "{ not json"
        self.path.write_text(original, encoding="utf-8")
        with self.assertRaises(PersistenceError):
            self.repository.load_all()
        with self.assertRaises(PersistenceError):
            self.repository.save_all([])
        self.assertEqual(self.path.read_text(encoding="utf-8"), original)

    def test_invalid_recordings_are_rejected_without_overwriting(self) -> None:
        self.path.write_text('[{"bad": true}]', encoding="utf-8")
        with self.assertRaises(PersistenceError):
            self.repository.load_all()
        with self.assertRaises(PersistenceError):
            self.repository.save_all([object()])  # type: ignore[list-item]
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), [{"bad": True}])

    def test_duplicate_ids_are_rejected(self) -> None:
        recording = create_recording("Run", "map-id")
        with self.assertRaises(PersistenceError):
            self.repository.save_all([recording, recording])

    def test_map_catalog_is_empty_and_can_hold_future_definitions(self) -> None:
        catalog = JsonMapCatalog(Path(self.temp_dir.name) / "maps.json")
        self.assertEqual(catalog.load_all(), [])
        definition = {"id": "future-map", "name": "confirmed later"}
        catalog.save_all([definition])
        self.assertEqual(catalog.load_all(), [definition])

    def test_map_catalog_loads_bom_and_writes_utf8_without_bom(self) -> None:
        path = Path(self.temp_dir.name) / "bom-maps.json"
        catalog = JsonMapCatalog(path)
        definition = {"id": "future-map", "name": "Map café"}
        path.write_bytes(
            b"\xef\xbb\xbf"
            + json.dumps([definition], ensure_ascii=False).encode("utf-8")
        )

        self.assertEqual(catalog.load_all(), [definition])
        catalog.save_all([definition])
        self.assertFalse(path.read_bytes().startswith(b"\xef\xbb\xbf"))
        self.assertEqual(JsonMapCatalog(path).load_all(), [definition])

    def test_updating_active_recording_does_not_create_duplicate(self) -> None:
        recording = create_recording("Original", "map-id")
        self.repository.save_active(recording)
        updated = Recording(
            recording.id,
            "Updated",
            recording.map_id,
            recording.created_at,
            recording.modified_at,
            recording.waves,
        )

        self.repository.save_active(updated)

        persisted = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertIsInstance(persisted, dict)
        self.assertEqual(persisted["name"], "Updated")
        self.assertEqual(self.repository.load_all(), [updated])


if __name__ == "__main__":
    unittest.main()
