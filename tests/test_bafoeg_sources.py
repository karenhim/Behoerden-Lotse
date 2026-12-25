import json
import shutil
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import pytest


DATA = Path(__file__).resolve().parents[1] / "resources" / "bafoeg"
IDS = [f"M{i}" for i in range(1, 9)]
DIGITAL = "https://bafoeg-digital.de/"
UPLOAD = "https://www.bafoeg-berlin.de/BAfoeGOnline/ABAfoeG/UploadPortalView.aspx"


def read(name):
    path = DATA / name
    assert path.is_file(), f"BAföG-Ressource fehlt: {name}"
    return json.loads(path.read_text(encoding="utf-8"))


def test_eight_ordered_milestones_with_dated_official_evidence():
    milestones = read("milestones.json")
    sources = read("source_excerpts.json")
    assert [step["id"] for step in milestones] == IDS
    assert {step["source_id"] for step in milestones} == set(sources)
    for step in milestones:
        source = sources[step["source_id"]]
        url = urlsplit(source["url"])
        assert url.scheme == "https"
        assert url.netloc in {
            "www.stw.berlin", "www.bafoeg-berlin.de", "www.gesetze-im-internet.de"
        }
        assert len(url.path) > 1
        assert date.fromisoformat(source["retrieved_on"]) <= date.today()
        assert source["section"].strip()
        assert step["title"].strip() and step["description"].strip()
        assert step["quote"].strip() and step["quote"] in source["excerpt"]


def test_submission_links_match_the_task():
    steps = {step["id"]: step for step in read("milestones.json")}
    assert {key: step["portal_url"] for key, step in steps.items() if "portal_url" in step} == {
        "M2": DIGITAL, "M3": UPLOAD, "M7": DIGITAL,
    }
    upload = steps["M3"]
    source = read("source_excerpts.json")[upload["source_id"]]
    assert source["url"] == upload["portal_url"]
    for field in ("Amt-Förderungsnummer", "Telenummer"):
        assert field in upload["description"] and field in source["excerpt"]


def test_real_review_matches_current_content():
    read("review.json")
    from check_bafoeg_approval import validate_review

    validate_review(DATA)


@pytest.fixture
def reviewed_copy(tmp_path):
    folder = tmp_path / "synthetic"
    shutil.copytree(DATA, folder)
    review = read("review.json")
    review.update(status="approved", reviewer="Testperson", reviewed_on=date.today().isoformat())
    for row in review["steps"]:
        row.update(result="approved", question=None)
    (folder / "review.json").write_text(json.dumps(review), encoding="utf-8")
    return folder


def test_approval_requires_all_eight_decisions(reviewed_copy):
    from check_bafoeg_approval import validate_review

    validate_review(reviewed_copy, require_approval=True)
    path = reviewed_copy / "review.json"
    review = json.loads(path.read_text(encoding="utf-8"))
    review["steps"][-1]["result"] = "pending"
    path.write_text(json.dumps(review), encoding="utf-8")
    with pytest.raises(AssertionError):
        validate_review(reviewed_copy, require_approval=True)


@pytest.mark.parametrize(("filename", "key", "field"), [
    ("source_excerpts.json", "nachweise", "url"),
    ("source_excerpts.json", "nachweise", "excerpt"),
    ("milestones.json", 2, "portal_url"),
    ("milestones.json", 2, "description"),
])
def test_change_invalidates_approval(reviewed_copy, filename, key, field):
    from check_bafoeg_approval import validate_review

    path = reviewed_copy / filename
    data = json.loads(path.read_text(encoding="utf-8"))
    data[key][field] += " (geändert)"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(AssertionError, match="M3"):
        validate_review(reviewed_copy, require_approval=True)


def test_reviewed_wording_for_application_steps():
    steps = {step["id"]: step for step in read("milestones.json")}
    assert "über den Link des Berliner Amts" not in steps["M2"]["description"]
    assert "Das Berliner BAföG-Amt verweist auf dieses Portal." in steps["M2"]["description"]
    assert "am besten zwei Monate vor Ablauf des Bewilligungszeitraums" in steps["M7"]["description"]
