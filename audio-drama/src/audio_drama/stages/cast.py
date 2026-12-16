from __future__ import annotations

from pathlib import Path

from audio_drama.elevenlabs_client import ElevenLabsError, best_matches
from audio_drama.models import CastSheet, VoiceCastEntry
from audio_drama.project import require_script
from audio_drama.script_format import load_script


def run_cast(project: Path, *, dry_run: bool = False) -> CastSheet:
    require_script(project)
    script = load_script(project)
    entries: list[VoiceCastEntry] = []

    for character in script.characters:
        if dry_run:
            entries.append(
                VoiceCastEntry(
                    character_id=character.id,
                    voice_id=None,
                    voice_name=None,
                    rationale=f"dry-run: {character.voice_brief[:120]}",
                    status="pending",
                )
            )
            continue
        try:
            matches = best_matches(character.voice_brief, limit=3)
        except ElevenLabsError:
            raise
        if not matches:
            entries.append(
                VoiceCastEntry(
                    character_id=character.id,
                    rationale="No voices returned from ElevenLabs",
                    status="pending",
                )
            )
            continue
        voice, score = matches[0]
        entries.append(
            VoiceCastEntry(
                character_id=character.id,
                voice_id=voice.voice_id,
                voice_name=voice.name,
                rationale=f"score={score:.2f}; {voice.description[:160]}",
                status="matched",
            )
        )

    sheet = CastSheet(chapter_id=script.chapter_id, entries=entries)
    out = project / "cast.json"
    out.write_text(sheet.model_dump_json(indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return sheet
