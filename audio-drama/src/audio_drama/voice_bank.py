from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass
class VoiceSample:
    id: str
    file: Path
    transcript: str
    tags: list[str]
    description: str


def _repo_assets() -> Path:
    return Path(__file__).resolve().parents[2] / "assets" / "voices"


def load_voice_bank(root: Path | None = None) -> list[VoiceSample]:
    base = root or _repo_assets()
    manifest_path = base / "manifest.yaml"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Voice bank manifest missing: {manifest_path}")
    data = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
    samples: list[VoiceSample] = []
    for item in data.get("voices") or []:
        samples.append(
            VoiceSample(
                id=item["id"],
                file=base / item["file"],
                transcript=item.get("transcript") or "",
                tags=[t.lower() for t in (item.get("tags") or [])],
                description=item.get("description") or "",
            )
        )
    return samples


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-zA-Zа-яА-ЯёЁ0-9]+", text.lower()) if len(t) > 2}


def score_sample(brief: str, sample: VoiceSample) -> float:
    tokens = _tokens(brief)
    hay = " ".join([sample.id, sample.description, *sample.tags]).lower()
    # Gender / role hints
    bonus = 0.0
    brief_l = brief.lower()
    if ("жен" in brief_l or "девуш" in brief_l) and "female" in sample.tags:
        bonus += 1.0
    if ("муж" in brief_l or "баритон" in brief_l) and "male" in sample.tags:
        bonus += 1.0
    if ("автор" in brief_l or "рассказ" in brief_l) and "narrator" in sample.tags:
        bonus += 1.5
    if ("стар" in brief_l or "60" in brief_l or "пожи" in brief_l) and (
        "old" in sample.tags or "older" in sample.tags
    ):
        bonus += 0.8
    if ("молод" in brief_l or "20" in brief_l) and "young" in sample.tags:
        bonus += 0.8
    if ("строг" in brief_l or "холод" in brief_l) and "stern" in sample.tags:
        bonus += 0.6
    if ("тих" in brief_l or "покор" in brief_l) and "meek" in sample.tags:
        bonus += 0.6
    hits = sum(1 for t in tokens if t in hay) if tokens else 0
    return hits + bonus


def best_voice(brief: str, samples: list[VoiceSample], used: set[str] | None = None) -> tuple[VoiceSample, float]:
    used = used or set()
    ranked = sorted(
        ((s, score_sample(brief, s)) for s in samples if s.id not in used),
        key=lambda x: x[1],
        reverse=True,
    )
    if not ranked:
        # fall back to any sample
        ranked = sorted(
            ((s, score_sample(brief, s)) for s in samples),
            key=lambda x: x[1],
            reverse=True,
        )
    return ranked[0]
