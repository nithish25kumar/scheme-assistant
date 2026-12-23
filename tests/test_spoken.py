"""Spoken Tamil, and Tamil in English letters, read the same as written Tamil."""
import pytest

from scheme_assistant.facts import read_facts
from scheme_assistant.spoken import in_english_letters, written


@pytest.mark.parametrize("text,want", [
    ("எனக்கு 45 வயசு", "எனக்கு 45 வயது"), ("என் புருஷன்", "என் கணவர்"), ("பொண்ணுக்கு", "மகளுக்கு"), ("அப்ளை பண்ணலாமா", "விண்ணப்பிக்கலாமா"),
    ("பென்ஷன் வாங்கல", "ஓய்வூதியம் வாங்கவில்லை"), ("enaku 45 vayasu", "எனக்கு 45 வயது"), ("மாசம் 30 ஆயிரம்", "மாதம் 30 ஆயிரம்"),
])
def test_written(text, want):
    assert written(text) == want


@pytest.mark.parametrize("text", ["Can I get the pension?", "I am 45 and own 2 acres.", "How much is the premium for paddy?", "My son is in Class 8. Is he eligible?"])
def test_english_is_left_alone(text):
    assert not in_english_letters(text) and written(text) == text


@pytest.mark.parametrize("spoken,plain", [
    ("எனக்கு 46 வயசு, ரெண்டு ஏக்கர் சொந்த நிலம் இருக்கு", "எனக்கு 46 வயது, 2 ஏக்கர் சொந்த நிலம் உள்ளது"),
    ("Enaku 40 vayasu, bank account iruku", "எனக்கு 40 வயது, வங்கி கணக்கு இருக்கிறது"),
    ("மொத குழந்தைக்கு மாசமா இருக்கேன்", "முதல் குழந்தைக்கு கர்ப்பமாக இருக்கிறேன்"),
])
def test_same_facts(spoken, plain):
    assert read_facts(spoken) == read_facts(plain) != {}
