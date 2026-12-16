from audio_drama.voice_bank import best_voice, load_voice_bank, score_sample


def test_load_bank() -> None:
    samples = load_voice_bank()
    assert len(samples) >= 5
    assert all(s.file.exists() for s in samples)


def test_cast_prefers_narrator_and_unique() -> None:
    samples = load_voice_bank()
    used: set[str] = set()
    narr, _ = best_voice(
        "Мужчина рассказчик литературный баритон спокойный",
        samples,
        used,
    )
    used.add(narr.id)
    assert "narrator" in narr.tags or "male" in narr.tags

    female, _ = best_voice(
        "Девушка 20–25 светлый голос живая уличная интонация",
        samples,
        used,
    )
    assert female.id != narr.id
    assert "female" in female.tags


def test_score_gender() -> None:
    samples = load_voice_bank()
    female = next(s for s in samples if "female" in s.tags)
    male = next(s for s in samples if "male" in s.tags)
    assert score_sample("молодая женщина", female) > score_sample("молодая женщина", male)
