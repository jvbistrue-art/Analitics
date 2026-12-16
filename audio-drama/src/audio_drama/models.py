from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


NarratorId = Literal["narrator"]


class Character(BaseModel):
    """Cast entry used to pick / design a voice before TTS."""

    id: str = Field(description="Stable id, e.g. narrator, anna, old_man")
    name: str
    role: Literal["narrator", "character"] = "character"
    voice_brief: str = Field(
        description="Human description for voice casting: age, gender, timbre, manner"
    )
    personality: str = ""
    accent_or_speech: str = ""
    notes: str = ""


class SceneSound(BaseModel):
    ambient: str = Field(description="Environment / background SFX brief")
    music: str = Field(description="Background music mood / style brief")
    ambient_tags: list[str] = Field(default_factory=list)
    music_tags: list[str] = Field(default_factory=list)


class Line(BaseModel):
    id: str
    speaker: str = Field(description="Character id; narrator for author text")
    text: str = Field(
        description="Spoken text; may include Fish tags like [laughing] / [whisper]"
    )
    emotion: str = Field(default="neutral", description="Acting emotion label")
    direction: str = Field(default="", description="Stage direction not spoken aloud")
    sfx: list[str] = Field(
        default_factory=list,
        description="One-shot sounds tied to the line, e.g. door_creak, glass_clink",
    )


class Scene(BaseModel):
    id: str
    title: str
    summary: str = ""
    sound: SceneSound
    lines: list[Line] = Field(default_factory=list)


class ChapterScript(BaseModel):
    """Machine-readable script produced before any audio generation."""

    title: str
    chapter_id: str
    language: str = "ru"
    characters: list[Character]
    scenes: list[Scene]
    notes: str = ""

    def narrator(self) -> Character:
        for c in self.characters:
            if c.id == "narrator" or c.role == "narrator":
                return c
        raise ValueError("Script must include a narrator character with id 'narrator'")


class VoiceCastEntry(BaseModel):
    character_id: str
    voice_id: str | None = None
    voice_name: str | None = None
    rationale: str = ""
    status: Literal["pending", "matched", "designed", "manual"] = "pending"


class CastSheet(BaseModel):
    chapter_id: str
    entries: list[VoiceCastEntry]


class SoundPick(BaseModel):
    scene_id: str
    ambient_asset: str | None = None
    music_asset: str | None = None
    rationale: str = ""


class SoundscapePlan(BaseModel):
    chapter_id: str
    picks: list[SoundPick]


class ChapterMarker(BaseModel):
    id: str
    title: str
    start_ms: int


class MixManifest(BaseModel):
    chapter_id: str
    output_file: str
    chapters: list[ChapterMarker]
