"""Validated data models used by the application and JSON persistence."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4

WAVE_COUNT = 15
MAX_ENTRIES_PER_WAVE = 3


def utc_timestamp() -> str:
    """Return an ISO 8601 UTC timestamp with an explicit Z suffix."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _require_text(value: object, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


def _require_uuid(value: object, field_name: str) -> None:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a UUID string")
    try:
        UUID(value)
    except (ValueError, AttributeError) as exc:
        raise ValueError(f"{field_name} must be a valid UUID") from exc


def _require_utc_timestamp(value: object, field_name: str) -> None:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be an ISO 8601 UTC timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field_name} must be an ISO 8601 UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"{field_name} must use UTC")


@dataclass(frozen=True)
class SpawnEntry:
    """One ordered spawn observation; IDs are independent catalog identifiers."""

    zone_id: str
    spawn_variant_id: str

    def __post_init__(self) -> None:
        _require_text(self.zone_id, "zone_id")
        _require_text(self.spawn_variant_id, "spawn_variant_id")

    def to_dict(self) -> dict[str, str]:
        return {"zone_id": self.zone_id, "spawn_variant_id": self.spawn_variant_id}

    @classmethod
    def from_dict(cls, data: object) -> SpawnEntry:
        if not isinstance(data, dict) or set(data) != {"zone_id", "spawn_variant_id"}:
            raise ValueError("entry must contain exactly zone_id and spawn_variant_id")
        return cls(zone_id=data["zone_id"], spawn_variant_id=data["spawn_variant_id"])


@dataclass(frozen=True)
class Wave:
    """A wave's entries, where list order is significant."""

    entries: tuple[SpawnEntry, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not isinstance(self.entries, (tuple, list)):
            raise ValueError("wave entries must be an ordered sequence")
        if len(self.entries) > MAX_ENTRIES_PER_WAVE:
            raise ValueError(f"a wave can contain at most {MAX_ENTRIES_PER_WAVE} entries")
        if any(not isinstance(entry, SpawnEntry) for entry in self.entries):
            raise ValueError("wave entries must be SpawnEntry values")
        object.__setattr__(self, "entries", tuple(self.entries))

    def to_dict(self) -> dict[str, list[dict[str, str]]]:
        return {"entries": [entry.to_dict() for entry in self.entries]}

    @classmethod
    def from_dict(cls, data: object) -> Wave:
        if not isinstance(data, dict) or set(data) != {"entries"} or not isinstance(data["entries"], list):
            raise ValueError("wave must contain an entries list")
        return cls(entries=tuple(SpawnEntry.from_dict(entry) for entry in data["entries"]))


@dataclass(frozen=True)
class Recording:
    """A named map recording containing exactly fifteen waves."""

    id: str
    name: str
    map_id: str
    created_at: str
    modified_at: str
    waves: tuple[Wave, ...]

    def __post_init__(self) -> None:
        _require_uuid(self.id, "id")
        _require_text(self.name, "name")
        _require_text(self.map_id, "map_id")
        _require_utc_timestamp(self.created_at, "created_at")
        _require_utc_timestamp(self.modified_at, "modified_at")
        if not isinstance(self.waves, (tuple, list)) or len(self.waves) != WAVE_COUNT:
            raise ValueError(f"recording must contain exactly {WAVE_COUNT} waves")
        if any(not isinstance(wave, Wave) for wave in self.waves):
            raise ValueError("recording waves must be Wave values")
        object.__setattr__(self, "waves", tuple(self.waves))

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "map_id": self.map_id,
            "created_at": self.created_at,
            "modified_at": self.modified_at,
            "waves": [wave.to_dict() for wave in self.waves],
        }

    @classmethod
    def from_dict(cls, data: object) -> Recording:
        required = {"id", "name", "map_id", "created_at", "modified_at", "waves"}
        if not isinstance(data, dict) or set(data) != required:
            raise ValueError("recording must contain exactly the documented fields")
        if not isinstance(data["waves"], list):
            raise ValueError("recording waves must be a list")
        return cls(
            id=data["id"], name=data["name"], map_id=data["map_id"],
            created_at=data["created_at"], modified_at=data["modified_at"],
            waves=tuple(Wave.from_dict(wave) for wave in data["waves"]),
        )


def create_recording(name: str, map_id: str) -> Recording:
    """Create a new empty recording with a UUID and UTC timestamps."""
    now = utc_timestamp()
    return Recording(
        id=str(uuid4()), name=name, map_id=map_id,
        created_at=now, modified_at=now,
        waves=tuple(Wave() for _ in range(WAVE_COUNT)),
    )
