"""B5: content indicators (prototype rules) and the 2 x 2 hybrid panel on synthetic windows."""
import json

import pytest

from core.config import SAMPLE_DIR
from core.content import INDICATORS, build_cases, combined_level, content_indicators, fired


def test_each_indicator_fires_on_its_cue_and_not_on_ordinary_text():
    examples = {
        "financial_request": "pa-send naman sa gcash ko", "urgency": "emergency lang talaga",
        "otp_credential": "pasend ng code please", "link": "tingnan mo https://x.co/a",
        "new_payment_account": "dito mo na lang i-send sa 09181234567", "impersonation_cue": "na-lock yung account ko",
    }
    for key, text in examples.items():
        assert content_indicators([text])[key] == 1, key
    assert not any(content_indicators(["kumusta ka na? kain tayo mamaya", "hahaha grabe ka"]).values())


def test_indicators_never_return_text():
    out = content_indicators(["pa-send 2000 sa gcash 09181234567"])
    assert set(out) == set(INDICATORS) and all(isinstance(v, int) for v in out.values())


def test_combined_rule():
    cue = {"financial_request": 1}
    assert combined_level("Low", cue) == "Low"          # a cue alone does not raise a Low window
    assert combined_level("Medium", cue) == "High"
    assert combined_level("High", cue) == "High"
    assert combined_level("Medium", {}) == "Medium"


@pytest.fixture(scope="module")
def cells(load_a, load_b):
    from core.features import prepare_messages
    scam = json.loads((SAMPLE_DIR / "content_cases.json").read_text(encoding="utf-8"))
    return build_cases(prepare_messages(load_a.df), load_a.df, prepare_messages(load_b.df), load_b.df,
                       scam["different_writer_asking_for_money"])


def test_two_by_two_cells(cells):
    assert [c.title for c in cells] == ["Normal", "Owner really asking for money", "Takeover without scam words",
                                        "Both agree"]
    normal, owner_money, other_plain, both = cells
    assert normal.content_only == "No cue" and other_plain.content_only == "No cue"
    assert owner_money.content_only == "Cue found" and "Financial request" in fired(owner_money.cues)
    assert both.content_only == "Cue found"
    assert other_plain.result.simulated and both.result.simulated
    assert not normal.result.simulated and not owner_money.result.simulated
