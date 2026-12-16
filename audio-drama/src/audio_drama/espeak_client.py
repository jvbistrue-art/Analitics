"""Lightweight local TTS for smoke tests when Fish Speech GPU is unavailable."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

VOICE_PRESETS = {
    "narrator_male": {"voice": "ru", "speed": 130, "pitch": 35},
    "young_female": {"voice": "ru", "speed": 150, "pitch": 55},
    "older_female": {"voice": "ru", "speed": 120, "pitch": 45},
    "old_male_soft": {"voice": "ru", "speed": 125, "pitch": 30},
    "stern_female_low": {"voice": "ru", "speed": 115, "pitch": 25},
    "chatty_female": {"voice": "ru", "speed": 155, "pitch": 60},
    "male_baritone": {"voice": "ru", "speed": 110, "pitch": 40},
}


class EspeakError(RuntimeError):
    pass


def _strip_tags(text: str) -> str:
    # Remove [emotion] tags — espeak cannot act them
    return re.sub(r"\[[^\]]+\]", "", text).strip()


def text_to_speech(
    *,
    text: str,
    voice_id: str,
    output_path: Path,
) -> Path:
    if not shutil.which("espeak-ng") and not shutil.which("espeak"):
        raise EspeakError("espeak-ng not installed")
    bin_name = "espeak-ng" if shutil.which("espeak-ng") else "espeak"
    preset = VOICE_PRESETS.get(voice_id, {"voice": "ru", "speed": 140, "pitch": 40})
    spoken = _strip_tags(text)
    if not spoken:
        spoken = "…"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "line.wav"
        cmd = [
            bin_name,
            "-v",
            preset["voice"],
            "-s",
            str(preset["speed"]),
            "-p",
            str(preset["pitch"]),
            "-w",
            str(wav),
            spoken,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise EspeakError(proc.stderr or "espeak failed")
        # Convert to mp3 for mix compatibility
        if output_path.suffix.lower() == ".mp3":
            ffmpeg = shutil.which("ffmpeg")
            if not ffmpeg:
                raise EspeakError("ffmpeg required to write mp3")
            subprocess.run(
                [ffmpeg, "-y", "-i", str(wav), "-codec:a", "libmp3lame", "-q:a", "4", str(output_path)],
                check=True,
                capture_output=True,
            )
        else:
            output_path.write_bytes(wav.read_bytes())
    return output_path
