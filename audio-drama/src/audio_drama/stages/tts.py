from __future__ import annotations

import hashlib
import json
from pathlib import Path

from audio_drama.models import CastSheet
from audio_drama.project import ensure_dirs, require_script
from audio_drama.script_format import load_script
from audio_drama.tts_backend import get_backend
from audio_drama.voice_bank import load_voice_bank


def _load_cast(project: Path) -> CastSheet:
    path = project / "cast.json"
    if not path.exists():
        raise FileNotFoundError("cast.json missing — run `audio-drama cast` first")
    return CastSheet.model_validate_json(path.read_text(encoding="utf-8"))


def _line_payload(text: str, emotion: str) -> str:
    """Ensure emotion is reflected for expressive models when not already tagged."""
    t = text.strip()
    if emotion and emotion not in {"neutral", "calm"} and not t.startswith("["):
        return f"[{emotion}] {t}"
    return t


def _normalize_fish_tags(text: str) -> str:
    """Map common tags toward Fish Speech style ([laughing], [whisper], …)."""
    replacements = {
        "[laughs]": "[laughing]",
        "[laughs softly]": "[laughing]",
        "[laughs nervously]": "[laughing]",
        "[whispers]": "[whisper]",
        "[whispering]": "[whisper]",
        "[shouts]": "[angry]",
    }
    out = text
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    return out


def run_tts(
    project: Path,
    *,
    line_id: str | None = None,
    dry_run: bool = False,
) -> list[Path]:
    require_script(project)
    ensure_dirs(project)
    script = load_script(project)
    cast = _load_cast(project)
    voice_by_character = {e.character_id: e for e in cast.entries if e.voice_id}
    backend = get_backend()
    lines_dir = project / "lines"
    written: list[Path] = []
    manifest: list[dict] = []

    voice_samples = {s.id: s for s in load_voice_bank()} if backend == "fish" else {}

    for scene in script.scenes:
        for line in scene.lines:
            if line_id and line.id != line_id:
                continue
            entry = voice_by_character.get(line.speaker)
            if entry is None or not entry.voice_id:
                raise RuntimeError(
                    f"No voice_id in cast for speaker '{line.speaker}' (line {line.id})"
                )
            spoken = _line_payload(line.text, line.emotion)
            if backend == "fish":
                spoken = _normalize_fish_tags(spoken)
            digest = hashlib.sha256(
                f"{backend}|{entry.voice_id}|{spoken}|{line.emotion}".encode()
            ).hexdigest()[:12]
            ext = "mp3"
            out = lines_dir / f"{line.id}_{digest}.{ext}"
            meta = {
                "line_id": line.id,
                "speaker": line.speaker,
                "emotion": line.emotion,
                "sfx": line.sfx,
                "file": out.name,
                "voice_id": entry.voice_id,
                "backend": backend,
            }
            if dry_run:
                meta["dry_run"] = True
                manifest.append(meta)
                continue
            if not out.exists():
                for stale in lines_dir.glob(f"{line.id}_*.*"):
                    stale.unlink()
                if backend == "fish":
                    from audio_drama.fish_client import load_reference_file, text_to_speech

                    sample = voice_samples.get(entry.voice_id)
                    if sample is None:
                        raise RuntimeError(
                            f"Voice bank has no sample '{entry.voice_id}' for {line.speaker}"
                        )
                    ref = load_reference_file(sample.file, sample.transcript)
                    text_to_speech(
                        text=spoken,
                        references=[ref],
                        output_path=out,
                        audio_format="mp3",
                    )
                elif backend == "espeak":
                    from audio_drama.espeak_client import text_to_speech

                    text_to_speech(
                        text=spoken,
                        voice_id=entry.voice_id,
                        output_path=out,
                    )
                else:
                    from audio_drama.elevenlabs_client import model_for_role, text_to_speech

                    roles = {c.id: c.role for c in script.characters}
                    text_to_speech(
                        text=spoken,
                        voice_id=entry.voice_id,
                        model_id=model_for_role(roles.get(line.speaker, "character")),
                        output_path=out,
                    )
            written.append(out)
            manifest.append(meta)

    (lines_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return written
