import json, subprocess, sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
import ebook_builder as eb

def sample():
    return json.loads((ROOT/"inputs"/"brief.example.json").read_text(encoding="utf-8"))

def test_read_brief():
    assert eb.load_json(ROOT/"inputs"/"brief.example.json")["chapters"] == 6

def test_schema_validation():
    eb.validate_brief(sample(), ROOT/"schemas"/"brief.schema.json")

def test_missing_required_field_fails():
    data = sample(); data.pop("title")
    with pytest.raises(eb.BriefError, match="title"):
        eb.validate_brief(data)

def test_chapter_generation(tmp_path):
    data = sample(); outline = eb.build_outline(data)
    assert len(outline["chapters"]) == data["chapters"]
    assert "Chamada para ação" in eb.render_chapter(outline["chapters"][0], data)

def test_image_prompts_generation():
    data = sample(); prompts = eb.build_prompts(data, eb.build_outline(data))
    assert len(prompts["prompts"]) == data["chapters"]
    assert "--ar 3:2" in prompts["prompts"][0]["prompt"]

def test_dry_run_cli_generates_all_artifacts(tmp_path):
    brief = tmp_path/"brief.json"; brief.write_text(json.dumps(sample()), encoding="utf-8")
    result = subprocess.run([sys.executable, str(ROOT/"scripts"/"ebook_builder.py"), "--brief", str(brief), "--output", str(tmp_path/"out"), "--dry-run", "--validate"], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert (tmp_path/"out"/"01_outline.json").exists()
    assert len(list((tmp_path/"out"/"02_chapters").glob("*.md"))) == sample()["chapters"]

def test_cli_missing_field_returns_controlled_error(tmp_path):
    data = sample(); data["title"] = ""
    brief = tmp_path/"bad.json"; brief.write_text(json.dumps(data), encoding="utf-8")
    result = subprocess.run([sys.executable, str(ROOT/"scripts"/"ebook_builder.py"), "--brief", str(brief), "--output", str(tmp_path/"out"), "--dry-run"], capture_output=True, text=True)
    assert result.returncode == 2
    assert "title" in result.stderr
