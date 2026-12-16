from pathlib import Path

from audio_drama.stages.soundscape import load_manifest, pick_asset, run_soundscape
from audio_drama.script_format import load_script, save_script


def test_pick_rain_ambient() -> None:
    root = Path(__file__).resolve().parents[1] / "assets"
    manifest = load_manifest(root)
    item = pick_asset("ambient", ["rain", "street"], "дождливая улица", manifest)
    assert item is not None
    assert item["id"] == "rain_street"


def test_soundscape_copies_beds(tmp_path: Path) -> None:
    demo = Path(__file__).resolve().parents[1] / "examples" / "demo-chapter"
    script = load_script(demo)
    save_script(tmp_path, script)
    assets = Path(__file__).resolve().parents[1] / "assets"
    plan = run_soundscape(tmp_path, assets_root=assets)
    assert plan.picks
    assert plan.picks[0].ambient_asset
    assert (tmp_path / "beds" / plan.picks[0].ambient_asset).exists()
