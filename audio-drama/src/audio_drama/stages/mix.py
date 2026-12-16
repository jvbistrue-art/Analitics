from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from audio_drama.models import ChapterMarker, MixManifest, SoundscapePlan
from audio_drama.project import ensure_dirs, require_script
from audio_drama.script_format import load_script


def _have_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def _duration_ms(path: Path) -> int:
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return int(float(proc.stdout.strip()) * 1000)


def _concat_speech(files: list[Path], out: Path) -> None:
    """Concatenate audio files, re-encoding to a stable format for the extension."""
    list_file = out.parent / f"{out.stem}.concat.txt"
    list_file.write_text(
        "".join(f"file '{f.resolve()}'\n" for f in files),
        encoding="utf-8",
    )
    suffix = out.suffix.lower()
    if suffix == ".mp3":
        codec_args = ["-c:a", "libmp3lame", "-q:a", "4"]
    elif suffix in {".m4a", ".aac"}:
        codec_args = ["-c:a", "aac", "-b:a", "192k"]
    else:
        codec_args = ["-c:a", "pcm_s16le"]
    proc = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(list_file),
            *codec_args,
            str(out),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg concat failed: {proc.stderr[-800:]}")


def _mix_with_beds(
    speech: Path,
    ambient: Path | None,
    music: Path | None,
    out: Path,
) -> None:
    # Simple ducking via volume filters; beds looped to speech length.
    dur_s = _duration_ms(speech) / 1000.0
    inputs = ["-i", str(speech)]
    filter_parts = ["[0:a]volume=1.0[speech]"]
    amix_inputs = ["[speech]"]
    idx = 1
    if ambient and ambient.exists():
        inputs += ["-stream_loop", "-1", "-t", str(dur_s), "-i", str(ambient)]
        filter_parts.append(f"[{idx}:a]volume=0.18[amb]")
        amix_inputs.append("[amb]")
        idx += 1
    if music and music.exists():
        inputs += ["-stream_loop", "-1", "-t", str(dur_s), "-i", str(music)]
        filter_parts.append(f"[{idx}:a]volume=0.10[mus]")
        amix_inputs.append("[mus]")
        idx += 1

    if len(amix_inputs) == 1:
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(speech), "-c:a", "aac", "-b:a", "192k", str(out)],
            check=True,
            capture_output=True,
        )
        return

    filter_complex = (
        ";".join(filter_parts)
        + f";{''.join(amix_inputs)}amix=inputs={len(amix_inputs)}:normalize=0[out]"
    )
    cmd = [
        "ffmpeg",
        "-y",
        *inputs,
        "-filter_complex",
        filter_complex,
        "-map",
        "[out]",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        str(out),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def run_mix(project: Path) -> MixManifest:
    require_script(project)
    ensure_dirs(project)
    if not _have_ffmpeg():
        raise RuntimeError("ffmpeg and ffprobe are required for mix")

    script = load_script(project)
    lines_manifest_path = project / "lines" / "manifest.json"
    if not lines_manifest_path.exists():
        raise FileNotFoundError("lines/manifest.json missing — run tts first")
    line_rows = json.loads(lines_manifest_path.read_text(encoding="utf-8"))
    by_id = {row["line_id"]: project / "lines" / row["file"] for row in line_rows}

    soundscape = SoundscapePlan.model_validate_json(
        (project / "soundscape.json").read_text(encoding="utf-8")
    ) if (project / "soundscape.json").exists() else None
    beds_by_scene = {p.scene_id: p for p in (soundscape.picks if soundscape else [])}

    output_dir = project / "output"
    scene_files: list[Path] = []
    markers: list[ChapterMarker] = []
    cursor_ms = 0

    for scene in script.scenes:
        speech_files = []
        for line in scene.lines:
            path = by_id.get(line.id)
            if path is None or not path.exists():
                raise FileNotFoundError(f"Missing rendered line audio for {line.id}")
            speech_files.append(path)
        scene_speech = output_dir / f"{scene.id}_speech.mp3"
        _concat_speech(speech_files, scene_speech)

        pick = beds_by_scene.get(scene.id)
        ambient = project / "beds" / pick.ambient_asset if pick and pick.ambient_asset else None
        music = project / "beds" / pick.music_asset if pick and pick.music_asset else None
        scene_out = output_dir / f"{scene.id}.m4a"
        _mix_with_beds(scene_speech, ambient, music, scene_out)
        markers.append(
            ChapterMarker(id=scene.id, title=scene.title, start_ms=cursor_ms)
        )
        cursor_ms += _duration_ms(scene_out)
        scene_files.append(scene_out)

    final = output_dir / f"{script.chapter_id}.m4a"
    if len(scene_files) == 1:
        shutil.copy2(scene_files[0], final)
    else:
        _concat_speech(scene_files, final)

    # Chapter markers sidecar (players that support ffmetadata can use it later)
    chapters_path = output_dir / "chapters.json"
    manifest = MixManifest(
        chapter_id=script.chapter_id,
        output_file=final.name,
        chapters=markers,
    )
    chapters_path.write_text(
        manifest.model_dump_json(indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    ffmeta = output_dir / "ffmetadata.txt"
    meta_lines = [";FFMETADATA1", f"title={script.title}"]
    for marker in markers:
        end = next(
            (m.start_ms for m in markers if m.start_ms > marker.start_ms),
            cursor_ms,
        )
        meta_lines.extend(
            [
                "[CHAPTER]",
                "TIMEBASE=1/1000",
                f"START={marker.start_ms}",
                f"END={end}",
                f"title={marker.title}",
            ]
        )
    ffmeta.write_text("\n".join(meta_lines) + "\n", encoding="utf-8")

    tagged = output_dir / f"{script.chapter_id}_chapters.m4a"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(final),
            "-i",
            str(ffmeta),
            "-map_metadata",
            "1",
            "-codec",
            "copy",
            str(tagged),
        ],
        check=True,
        capture_output=True,
    )
    manifest.output_file = tagged.name
    chapters_path.write_text(
        manifest.model_dump_json(indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return manifest
