from __future__ import annotations

from pathlib import Path

from audio_drama.models import CastSheet, VoiceCastEntry
from audio_drama.project import require_script
from audio_drama.script_format import load_script
from audio_drama.tts_backend import get_backend
from audio_drama.voice_bank import best_voice, load_voice_bank


def run_cast(project: Path, *, dry_run: bool = False) -> CastSheet:
    require_script(project)
    script = load_script(project)
    backend = get_backend()

    if backend == "elevenlabs":
        return _cast_elevenlabs(project, script.chapter_id, script.characters, dry_run=dry_run)
    # fish and espeak share the local voice bank
    return _cast_fish(project, script.chapter_id, script.characters, dry_run=dry_run)


def _cast_fish(project: Path, chapter_id: str, characters, *, dry_run: bool) -> CastSheet:
    samples = load_voice_bank()
    used: set[str] = set()
    entries: list[VoiceCastEntry] = []
    for character in characters:
        if dry_run:
            sample, score = best_voice(character.voice_brief, samples, used)
            entries.append(
                VoiceCastEntry(
                    character_id=character.id,
                    voice_id=sample.id,
                    voice_name=sample.id,
                    rationale=f"dry-run fish score={score:.2f}; {sample.description}",
                    status="pending",
                )
            )
            used.add(sample.id)
            continue
        sample, score = best_voice(character.voice_brief, samples, used)
        used.add(sample.id)
        entries.append(
            VoiceCastEntry(
                character_id=character.id,
                voice_id=sample.id,
                voice_name=sample.file.name,
                rationale=(
                    f"fish voice-bank score={score:.2f}; {sample.description}; "
                    f"file={sample.file.name}"
                ),
                status="matched",
            )
        )

    sheet = CastSheet(chapter_id=chapter_id, entries=entries)
    (project / "cast.json").write_text(
        sheet.model_dump_json(indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return sheet


def _cast_elevenlabs(project: Path, chapter_id: str, characters, *, dry_run: bool) -> CastSheet:
    from audio_drama.elevenlabs_client import ElevenLabsError, best_matches

    entries: list[VoiceCastEntry] = []
    for character in characters:
        if dry_run:
            entries.append(
                VoiceCastEntry(
                    character_id=character.id,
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

    sheet = CastSheet(chapter_id=chapter_id, entries=entries)
    (project / "cast.json").write_text(
        sheet.model_dump_json(indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return sheet
