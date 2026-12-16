from __future__ import annotations

import shutil
from pathlib import Path

import yaml

from audio_drama.models import SoundPick, SoundscapePlan
from audio_drama.project import ensure_dirs, require_script
from audio_drama.script_format import load_script


def _repo_assets_root() -> Path:
    # src/audio_drama/stages/soundscape.py → audio-drama/
    return Path(__file__).resolve().parents[3]


def load_manifest(assets_root: Path | None = None) -> dict:
    root = assets_root or (_repo_assets_root() / "assets")
    path = root / "manifest.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Missing assets manifest: {path}")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _score(tags: list[str], item_tags: list[str], brief: str) -> float:
    item = {t.lower() for t in item_tags}
    want = {t.lower() for t in tags}
    brief_tokens = {t for t in brief.lower().replace(",", " ").split() if len(t) > 2}
    tag_score = len(want & item) / max(len(want), 1) if want else 0.0
    text_hits = sum(1 for t in item if t in brief_tokens)
    return tag_score * 2 + text_hits


def pick_asset(kind: str, tags: list[str], brief: str, manifest: dict) -> dict | None:
    items = manifest.get(kind) or []
    if not items:
        return None
    ranked = sorted(
        items,
        key=lambda it: _score(tags, it.get("tags") or [], brief),
        reverse=True,
    )
    return ranked[0]


def run_soundscape(project: Path, *, assets_root: Path | None = None) -> SoundscapePlan:
    require_script(project)
    ensure_dirs(project)
    script = load_script(project)
    root = assets_root or (_repo_assets_root() / "assets")
    manifest = load_manifest(root)
    beds = project / "beds"
    beds.mkdir(parents=True, exist_ok=True)

    picks: list[SoundPick] = []
    for scene in script.scenes:
        ambient = pick_asset(
            "ambient", scene.sound.ambient_tags, scene.sound.ambient, manifest
        )
        music = pick_asset(
            "music", scene.sound.music_tags, scene.sound.music, manifest
        )
        ambient_name = None
        music_name = None
        rationale_parts: list[str] = []
        if ambient:
            src = root / ambient["file"]
            dst = beds / f"{scene.id}__ambient{src.suffix}"
            if src.exists():
                shutil.copy2(src, dst)
                ambient_name = dst.name
            rationale_parts.append(f"ambient={ambient.get('id')}")
        if music:
            src = root / music["file"]
            dst = beds / f"{scene.id}__music{src.suffix}"
            if src.exists():
                shutil.copy2(src, dst)
                music_name = dst.name
            rationale_parts.append(f"music={music.get('id')}")
        picks.append(
            SoundPick(
                scene_id=scene.id,
                ambient_asset=ambient_name,
                music_asset=music_name,
                rationale="; ".join(rationale_parts),
            )
        )

    plan = SoundscapePlan(chapter_id=script.chapter_id, picks=picks)
    (project / "soundscape.json").write_text(
        plan.model_dump_json(indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return plan
