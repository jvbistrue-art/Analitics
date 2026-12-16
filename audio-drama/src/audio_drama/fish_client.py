"""Client for a local Fish Speech API server (S2-Pro / Drama 3).

Docs: https://speech.fish.audio/inference/
POST /v1/tts with application/msgpack body.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
import ormsgpack

DEFAULT_FISH_URL = os.getenv("FISH_SPEECH_URL", "http://127.0.0.1:8080")


class FishSpeechError(RuntimeError):
    pass


@dataclass
class ReferenceClip:
    audio: bytes
    text: str
    speaker: int | None = None


def _base_url() -> str:
    return os.getenv("FISH_SPEECH_URL", DEFAULT_FISH_URL).rstrip("/")


def _headers() -> dict[str, str]:
    headers = {"content-type": "application/msgpack"}
    key = os.getenv("FISH_SPEECH_API_KEY", "").strip()
    if key:
        headers["authorization"] = f"Bearer {key}"
    return headers


def healthcheck() -> bool:
    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.get(f"{_base_url()}/v1/health")
        return resp.status_code == 200 and resp.json().get("status") == "ok"
    except Exception:
        return False


def text_to_speech(
    *,
    text: str,
    reference_id: str | None = None,
    references: list[ReferenceClip] | None = None,
    output_path: Path | None = None,
    audio_format: str = "mp3",
    temperature: float | None = 0.7,
    top_p: float | None = 0.7,
) -> bytes:
    """Synthesize speech via local Fish Speech server."""
    refs_payload: list[dict[str, Any]] = []
    for ref in references or []:
        item: dict[str, Any] = {"audio": ref.audio, "text": ref.text}
        if ref.speaker is not None:
            item["speaker"] = ref.speaker
        refs_payload.append(item)

    payload: dict[str, Any] = {
        "text": text,
        "references": refs_payload,
        "format": audio_format,
        "streaming": False,
        "use_memory_cache": "on",
    }
    if reference_id:
        payload["reference_id"] = reference_id
    if temperature is not None:
        payload["temperature"] = temperature
    if top_p is not None:
        payload["top_p"] = top_p

    url = f"{_base_url()}/v1/tts"
    with httpx.Client(timeout=300.0) as client:
        resp = client.post(
            url,
            params={"format": "msgpack"},
            content=ormsgpack.packb(payload),
            headers=_headers(),
        )
    if resp.status_code >= 400:
        detail = resp.text
        try:
            detail = str(resp.json())
        except Exception:
            pass
        raise FishSpeechError(
            f"Fish TTS failed ({resp.status_code}) at {url}: {detail}. "
            "Start the local server (see README / docker-compose.fish.yml)."
        )

    audio = resp.content
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(audio)
    return audio


def load_reference_file(path: Path, transcript: str) -> ReferenceClip:
    if not path.exists():
        raise FishSpeechError(f"Reference audio missing: {path}")
    return ReferenceClip(audio=path.read_bytes(), text=transcript)
