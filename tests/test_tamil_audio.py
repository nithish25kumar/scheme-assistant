"""Every Tamil sentence that can be read aloud has an up-to-date recording. Run scripts/record_tamil.py if this fails."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from record_tamil import OUT, SPEAKER, clip_id  # noqa: E402
from say_tamil import say  # noqa: E402
from tamil_lines import lines  # noqa: E402


def test_every_sentence_is_recorded():
    clips = json.loads((OUT / "clips.json").read_text(encoding="utf-8"))
    assert clips == {s: clip_id(s, SPEAKER) for s in lines()}
    assert {p.stem for p in OUT.glob("*.mp3")} - {"silence"} == set(clips.values())


@pytest.mark.parametrize("written, spoken", [
    ("மாதம் ரூ.1,200", "மாதம் ஆயிரத்து இருநூறு ரூபாய்"),
    ("ரூ.2.5 லட்சம் வரை", "இரண்டரை லட்சம் ரூபாய் வரை"),
    ("ரூ.1.2 லட்சத்துக்கு மேல்", "ஒரு லட்சத்து இருபதாயிரத்துக்கு மேல்"),
    ("1.8.2019 அன்று", "இரண்டாயிரத்து பத்தொன்பது ஆகஸ்ட் ஒன்றாம் தேதி அன்று"),
    ("8-ம் வகுப்பில் 55%", "எட்டாம் வகுப்பில் ஐம்பத்தைந்து சதவீதம்"),
    ("108-ஐ அழையுங்கள்", "ஒன்று பூஜ்ஜியம் எட்டு என்ற எண்ணை அழையுங்கள்"),
    ("umis.tn.gov.in", "யூ எம் ஐ எஸ் டாட் டி என் டாட் கவ் டாட் இன்"),
])
def test_numbers_and_short_forms_are_said_in_tamil(written, spoken):
    assert say(written) == spoken


def test_nothing_is_left_that_a_tamil_voice_cannot_say():
    assert [s for s in lines() if any(c.isascii() and c.isalnum() or c in "%/()" for c in say(s))] == []
