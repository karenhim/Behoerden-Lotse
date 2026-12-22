import json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit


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
