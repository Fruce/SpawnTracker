"""Shared recording display and clipboard text generation."""

from __future__ import annotations

from .models import Recording

def zone_display_name(zone_id: str) -> str:
    """Return the established display label for a zone identifier."""
    known_zones = {"cliff": "Cliff", "beach": "Beach", "boat": "Boat"}
    return known_zones.get(zone_id, zone_id.replace("-", " ").title())


def entry_display_name(zone_id: str, spawn_variant_id: str) -> str:
    """Return one entry name using the zone until a variant is selected."""
    zone_name = zone_display_name(zone_id)
    if spawn_variant_id.casefold() == "unknown":
        return zone_name
    return spawn_variant_id.replace("-", " ").title()




def recording_wave_lines(recording: Recording, output_format: str) -> tuple[str, ...]:
    """Generate the visible wave lines for output formats A, B, and C."""
    normalized_format = output_format.upper()
    if normalized_format not in {"A", "B", "C"}:
        raise ValueError("output format must be A, B, or C")

    lines: list[str] = []

    for index, wave in enumerate(recording.waves, start=1):
        if normalized_format == "B":
            names = [
                zone_display_name(entry.zone_id)
                for entry in wave.entries
            ]
            detail = " | ".join(names) if names else "—"

        else:
            names = [
                entry_display_name(entry.zone_id, entry.spawn_variant_id)
                for entry in wave.entries
            ]
            separator = " • " if normalized_format == "A" else " / "
            detail = separator.join(names) if names else "—"

        lines.append(f"{index}. {detail}")

    return tuple(lines)
