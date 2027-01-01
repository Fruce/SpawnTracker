"""JSON repositories for recordings and the future map catalog."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Iterable

from .models import Recording


class PersistenceError(Exception):
    """Raised when persisted JSON is unreadable or contains invalid data."""


def _read_json(path: Path) -> object:
    if not path.exists() or path.stat().st_size == 0:
        return None
    try:
        text = path.read_text(encoding="utf-8-sig")
        if not text.strip():
            return None
        return json.loads(text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PersistenceError(
            f"Could not read valid UTF-8 JSON from {path}: {exc}"
        ) from exc


def _read_json_array(path: Path) -> list[object]:
    data = _read_json(path)
    if data is None:
        return []
    if not isinstance(data, list):
        raise PersistenceError(f"Expected a JSON array in {path}")
    return data


def _recordings_from_data(data: object, path: Path) -> list[Recording]:
    if data is None:
        return []
    if isinstance(data, dict):
        raw_values = [data]
    elif isinstance(data, list):
        raw_values = data
    else:
        raise PersistenceError(f"Expected an object or JSON array in {path}")

    try:
        recordings = [Recording.from_dict(value) for value in raw_values]
        ids = [recording.id for recording in recordings]
        if len(ids) != len(set(ids)):
            raise ValueError("recording IDs must be unique")
        return recordings
    except (TypeError, ValueError, KeyError) as exc:
        raise PersistenceError(f"Invalid recording data in {path}: {exc}") from exc


def _atomic_write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            # Python's utf-8 codec writes standard UTF-8 without a BOM.
            "w", encoding="utf-8", dir=path.parent, delete=False, suffix=".tmp"
        ) as file:
            temporary_path = file.name
            json.dump(value, file, indent=2, ensure_ascii=False)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary_path, path)
    except OSError as exc:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)
        raise PersistenceError(f"Could not save JSON to {path}: {exc}") from exc


def _atomic_write_json_array(path: Path, values: list[object]) -> None:
    _atomic_write_json(path, values)


class JsonRecordingRepository:
    """Load and save the one active recording with legacy array compatibility."""

    def __init__(self, path: str | Path = "data/recordings.json") -> None:
        self.path = Path(path)

    def load_all(self) -> list[Recording]:
        """Return recordings from object or legacy-array JSON for compatibility."""
        return _recordings_from_data(_read_json(self.path), self.path)

    def load_active(self) -> Recording | None:
        """Return the latest recording during legacy array migration, otherwise the active recording."""
        recordings = self.load_all()
        return recordings[-1] if recordings else None

    def save_all(self, recordings: Iterable[Recording]) -> None:
        """Compatibility boundary that permits exactly zero or one recording."""
        values = list(recordings)
        if len(values) > 1:
            raise PersistenceError("SpawnTracker maintains only one active recording")
        if not values:
            if self.path.exists() and self.path.stat().st_size:
                self.load_all()
            _atomic_write_json(self.path, [])
            return
        self.save_active(values[0])

    def save_active(self, recording: Recording | None) -> None:
        """Save one active recording or clear the active recording safely."""
        if recording is None:
            if self.path.exists() and self.path.stat().st_size:
                self.load_all()
            _atomic_write_json(self.path, [])
            return
        if not isinstance(recording, Recording):
            raise PersistenceError("Refusing to save a non-Recording active value")

        if self.path.exists() and self.path.stat().st_size:
            existing = _read_json(self.path)
            if isinstance(existing, list):
                backup = self.path.with_name(f"{self.path.stem}.legacy-array.json")
                if not backup.exists():
                    try:
                        shutil.copy2(self.path, backup)
                    except OSError as exc:
                        raise PersistenceError(
                            f"Could not create legacy recording backup {backup}: {exc}"
                        ) from exc
            _recordings_from_data(existing, self.path)

        try:
            serialized = recording.to_dict()
            Recording.from_dict(serialized)
        except (TypeError, ValueError, KeyError) as exc:
            raise PersistenceError(f"Refusing to save invalid recording: {exc}") from exc
        _atomic_write_json(self.path, serialized)


class JsonMapCatalog:
    """Storage boundary for map definitions; the catalog starts empty."""

    def __init__(self, path: str | Path = "data/maps.json") -> None:
        self.path = Path(path)

    def load_all(self) -> list[dict[str, object]]:
        """Return raw definitions until the authoritative map catalog is supplied."""
        return _read_json_array(self.path)  # type: ignore[return-value]

    def save_all(self, maps: Iterable[dict[str, object]]) -> None:
        values = list(maps)
        # The schema is intentionally left open until actual map data is confirmed.
        if any(not isinstance(map_data, dict) for map_data in values):
            raise PersistenceError("each map definition must be a JSON object")
        _atomic_write_json_array(self.path, values)
