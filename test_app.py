import json

import pandas as pd
from streamlit.testing.v1 import AppTest

import candidates
from main import DEFAULT_STAGES, PENDING_STAGE, SankeyDiagram

APP = __file__.replace("test_app.py", "main.py")


def history(*stages):
    return [{"stage": s, "date": "2024-01-01"} for s in stages]


def run_app(tmp_path, monkeypatch, rows=()):
    monkeypatch.chdir(tmp_path)
    pd.DataFrame([[n, "", "2024-01-01", s, history(s)] for n, s in rows],
                 columns=["Name", "Application URL", "Date", "Stage", "Stage History"]
                 ).to_csv("job_applications.csv", index=False)
    return AppTest.from_file(APP, default_timeout=30).run()


def test_removing_an_application_leaves_other_stages_alone(tmp_path, monkeypatch):
    app = run_app(tmp_path, monkeypatch, [("A", "Rejected"), ("B", "Ghosted"), ("C", "Offer")])
    next(b for b in app.button if str(b.key).startswith("remove_0_")).click().run()
    app.run()
    assert pd.read_csv("job_applications.csv")[["Name", "Stage"]].values.tolist() == [["B", "Ghosted"], ["C", "Offer"]]


def test_changing_a_stage_appends_history(tmp_path, monkeypatch):
    app = run_app(tmp_path, monkeypatch, [("A", "Applied")])
    next(s for s in app.selectbox if str(s.key).startswith("stage_0_")).select("Offer").run()
    saved = pd.read_csv("job_applications.csv")
    assert saved["Stage"].tolist() == ["Offer"]
    assert saved["Stage History"][0].count("'stage'") == 2


def test_mark_applied_and_dismiss(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    rows = [dict.fromkeys(candidates.COLUMNS, "") | {"Company": c, "Title": "SWE", "Fit Score": f}
            for c, f in [("Low", "1"), ("High", "9")]]
    pd.DataFrame(rows).to_csv("candidates.csv", index=False)
    app = run_app(tmp_path, monkeypatch)
    assert pd.read_csv("job_applications.csv").empty  # Nothing applies on its own
    next(b for b in app.button if str(b.key).startswith("apply_1_")).click().run()
    next(b for b in app.button if str(b.key).startswith("dismiss_0_")).click().run()
    assert pd.read_csv("job_applications.csv")["Name"].tolist() == ["High SWE"]
    assert pd.read_csv("candidates.csv")["Status"].tolist() == ["Dismissed", "Applied"]


def test_app_works_with_missing_or_empty_candidates(tmp_path, monkeypatch):
    app = run_app(tmp_path, monkeypatch)
    assert not app.exception
    (tmp_path / "candidates.csv").touch()
    assert not app.run().exception


def test_profile_saves_edits_and_custom_questions(tmp_path, monkeypatch):
    app = run_app(tmp_path, monkeypatch)
    assert not app.exception and not (tmp_path / "profile.json").exists()
    next(t for t in app.text_input if str(t.key).startswith("profile_full_name_")).input("Test Person")
    app.text_input(key="new_question").input("Favorite color?")
    app.text_input(key="new_answer").input("Green")
    next(b for b in app.button if b.label == "Save profile").click().run()
    saved = json.loads((tmp_path / "profile.json").read_text())
    assert saved["full_name"] == "Test Person" and saved["Favorite color?"] == "Green"
    assert app.text_input(key="new_question").value == ""


def test_sankey_drops_loops_and_shows_unmoved_applications():
    nodes = DEFAULT_STAGES + [PENDING_STAGE]
    counts = SankeyDiagram.count_transitions(
        [history("Applied", "Phone Screen", "Applied"), history("Applied", "Offer")], nodes)
    assert counts == {(0, nodes.index(PENDING_STAGE)): 1, (0, nodes.index("Offer")): 1}
