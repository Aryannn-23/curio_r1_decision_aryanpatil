import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "starter"))
from decision import parse_mission as p

def test_brief_example():
    assert p("Find the cup next to the saucer, photograph it, and return to the start without entering the kitchen.") == {
        "goal": "find cup next to saucer", "required_evidence": "photo",
        "constraints": ["do not enter kitchen"],
        "finish": "return to start", "missing_or_ambiguous": []}

def test_missing_return_is_recorded():
    r = p("Find the red cup and take a photo.")
    assert r["finish"] is None
    assert r["missing_or_ambiguous"] == ["whether to return to start"]

def test_two_restrictions():
    r = p("Photograph the red cup. Do not enter the kitchen or the bedroom, then come back.")
    assert r["constraints"] == ["do not enter kitchen", "do not enter bedroom"]
    assert r["goal"] == "find red cup"

def test_place_mentioned_but_not_forbidden():
    r = p("Find the cup in the kitchen without entering the bedroom.")
    assert r["constraints"] == ["do not enter bedroom"]
    assert r["goal"] == "find cup in kitchen"

def test_do_not_return():
    r = p("Find the plant, photograph it, don\u2019t return.")
    assert r["finish"] == "stop where it is"

def test_no_goal():
    assert "what to find" in p("Return to the start.")["missing_or_ambiguous"]

def test_unfamiliar_rule_is_listed_as_unclear():
    r = p("Find the red cup, photograph it, return, and keep away from the kitchen.")
    assert r["constraints"] == []
    assert r["missing_or_ambiguous"] == ["unclear restriction: keep away from the kitchen"]

def test_unknown_place_is_listed_as_unclear():
    r = p("Find the red cup, photograph it, return. Do not enter the attic.")
    assert r["missing_or_ambiguous"] == ["unclear restriction: do not enter the attic"]

def test_which_cup_is_missing():
    r = p("Get a picture of the cup.")
    assert r["goal"] == "find cup"
    assert r["missing_or_ambiguous"] == ["which cup, if there is more than one", "whether to return to start"]
