"""Turns spoken Tamil, and Tamil typed in English letters, into the written Tamil the other patterns know.

"எனக்கு 45 வயசு, புருஷன் இறந்துட்டார்" becomes "எனக்கு 45 வயது, கணவர் இறந்துவிட்டார்", and "enaku 45 vayasu"
becomes "எனக்கு 45 வயது". Only the copy that is matched changes; the person's own words are never rewritten on the page.
"""
from __future__ import annotations

import re
import unicodedata

T = "\u0b80-\u0bff"
B, E = rf"(?<![{T}])", rf"(?![{T}])"

# Whole words: spoken form -> written form
_WORDS = {
    # numbers
    "ஒண்ணு": "1", "ஒன்னு": "1", "ரெண்டு": "2", "ரண்டு": "2", "மூணு": "3", "நாலு": "4", "அஞ்சு": "5", "ஆறு": "6", "ஏழு": "7", "எட்டு": "8", "ஒம்பது": "9", "பத்து": "10",
    "இருவது": "20", "முப்பத்தஞ்சு": "35", "நாப்பது": "40", "அம்பது": "50", "அறுவது": "60", "எழுவது": "70", "எம்பது": "80", "ரெண்டரை": "2.5", "ஒன்றரை": "1.5", "ஒண்ணரை": "1.5",
    "வாத்தியார்": "ஆசிரியர்", "டீச்சர்": "ஆசிரியர்", "நெல்லு": "நெல்", "புதுசா": "புதிதாக", "தங்கச்சிக்கு": "தங்கைக்கு", "கிடைக்குமாங்க": "கிடைக்குமா", "வருமாங்க": "வருமா", "முடியுமாங்க": "முடியுமா",
    "ரெண்டாவது": "இரண்டாவது", "ரெண்டாவதா": "இரண்டாவதாக", "மூணாவது": "மூன்றாவது", "மூணாவதா": "மூன்றாவதாக", "மொத": "முதல்", "மொதல்": "முதல்", "நாங்க": "நாங்கள்", "கர்ப்பமா": "கர்ப்பமாக", "தங்கச்சி": "தங்கை",
    "பத்தாயிரம்": "10000",
    # people
    "பொண்டாட்டி": "மனைவி", "சம்சாரம்": "மனைவி", "வீட்டம்மா": "மனைவி", "ஆம்பளை": "ஆண்", "ஆம்பள": "ஆண்", "பொம்பளை": "பெண்", "பொம்பள": "பெண்", "பொம்பளைங்க": "பெண்கள்",
    "எங்க": "எங்கள்", "உங்க": "உங்கள்", "அவங்க": "அவர்கள்", "எங்களுக்கும்": "எங்களுக்கு", "எனக்கும்": "எனக்கு", "அவருக்கும்": "அவருக்கு", "குழந்தைங்க": "குழந்தைகள்", "பசங்க": "மகன்கள்",
    "அம்மாவும்": "அம்மா", "அண்ணே": "", "சார்": "", "மேடம்": "", "ஐயா": "", "அய்யா": "",
    # school and work
    "ஸ்கூல்": "பள்ளி", "காலேஜ்": "கல்லூரி", "காலேஜு": "கல்லூரி", "கவர்மெண்ட்": "அரசு", "கவர்ன்மெண்ட்": "அரசு", "கவர்மென்ட்": "அரசு", "கவர்ன்மென்ட்": "அரசு", "அரசாங்க": "அரசு", "அரசாங்கம்": "அரசு",
    "பிரைவேட்": "தனியார்", "ப்ரைவேட்": "தனியார்", "மீடியம்": "வழி", "இங்கிலீஷ்": "ஆங்கில", "இங்லீஷ்": "ஆங்கில", "டிகிரி": "பட்டப்படிப்பு", "மார்க்": "மதிப்பெண்", "பரீட்சை": "தேர்வு", "எக்ஸாம்": "தேர்வு",
    "ஸ்காலர்ஷிப்": "உதவித்தொகை", "இன்ஜினியரிங்": "பொறியியல்", "என்ஜினியரிங்": "பொறியியல்", "ஃபீஸ்": "கட்டணம்", "பீஸ்": "கட்டணம்", "டிப்ளமா": "டிப்ளமோ", "ஹாஸ்டல்": "விடுதி",
    "டெய்லர்": "தையல்காரர்", "கார்பென்டர்": "தச்சர்", "டிரைவர்": "ஓட்டுநர்", "ஜாப்": "வேலை",
    # money, papers and things
    "பென்ஷன்": "ஓய்வூதியம்", "பென்சன்": "ஓய்வூதியம்", "பேங்க்": "வங்கி", "பேங்கு": "வங்கி", "அக்கவுண்ட்": "கணக்கு", "அக்கவுன்ட்": "கணக்கு", "லோன்": "கடன்", "லோனு": "கடன்", "இன்சூரன்ஸ்": "காப்பீடு",
    "டெபாசிட்": "வைப்புத்தொகை", "சப்சிடி": "மானியம்", "ட்ரிப்": "சொட்டுநீர்", "டாக்குமெண்ட்": "ஆவணம்", "பேப்பர்": "ஆவணம்", "பேப்பர்ஸ்": "ஆவணங்கள்", "கார்டு": "அட்டை", "கரண்ட்": "மின்சாரம்", "சிலிண்டரு": "சிலிண்டர்",
    "ஆபரேஷன்": "அறுவை சிகிச்சை", "ஆபரேசன்": "அறுவை சிகிச்சை", "ஆஸ்பத்திரி": "மருத்துவமனை", "ஹாஸ்பிடல்": "மருத்துவமனை", "டெலிவரி": "பிரசவம்", "கல்யாணம்": "திருமணம்", "டவுன்": "நகரம்", "சிட்டி": "நகரம்", "டவுன்ல": "நகரில்",
    "பேர்": "பெயர்", "பேரு": "பெயர்", "பேருல": "பெயரில்", "பேர்ல": "பெயரில்", "பெயர்ல": "பெயரில்", "பேரில": "பெயரில்", "நஞ்சை": "நன்செய்", "புஞ்சை": "புன்செய்", "ஊருல": "ஊரில்", "ஊர்ல": "ஊரில்",
    # question words
    "எவ்ளோ": "எவ்வளவு", "எவ்ளவு": "எவ்வளவு", "எத்தன": "எத்தனை", "எப்போ": "எப்போது", "எப்ப": "எப்போது", "எங்கே": "எங்கே", "என்னெல்லாம்": "என்னென்ன", "என்னவெல்லாம்": "என்னென்ன", "யாரு": "யார்",
    "வேணும்": "வேண்டும்", "வேணுமா": "வேண்டுமா", "வேணாம்": "வேண்டாம்", "குடுப்பாங்களா": "தருவார்களா", "தருவாங்களா": "தருவார்களா", "தருவாங்க": "தருவார்கள்", "குடுப்பாங்க": "தருவார்கள்", "கேப்பாங்க": "கேட்பார்கள்",
    "தருமா": "தருவார்களா", "கேக்கலாமா": "கேட்கலாமா", "எடுக்கலாமா": "பெறலாமா", "கெடைக்குமா": "கிடைக்குமா", "கிடைக்காதா": "கிடைக்குமா", "கெடைக்காதா": "கிடைக்குமா", "சேர்ப்பாங்களா": "சேர முடியுமா", "சேத்துப்பாங்களா": "சேர முடியுமா", "சேர்த்துப்பாங்களா": "சேர முடியுமா", "சேரலாங்களா": "சேரலாமா",
    # time and small words
    "இப்போ": "இப்போது", "இப்ப": "இப்போது", "இன்னைக்கு": "இன்று", "நாளைக்கு": "நாளை", "முன்னாடி": "முன்பு", "முன்னாடியே": "முன்பே", "அப்புறம்": "பிறகு", "பின்னாடி": "பிறகு", "வேற": "வேறு", "மட்டுந்தான்": "மட்டும்",
    "யாருமே": "யாரும்", "எதுவுமே": "எதுவும்", "ஒண்ணும்": "எதுவும்", "ஒன்னும்": "எதுவும்", "சொந்தமா": "சொந்தமாக", "சுயமா": "சுயமாக", "மாசாமாசம்": "மாதந்தோறும்", "ஏற்கனவே": "ஏற்கெனவே", "ரொம்ப": "மிகவும்",
    # being and having
    "இருக்கு": "உள்ளது", "இருக்குது": "உள்ளது", "இருக்குங்க": "உள்ளது", "கெடையாது": "கிடையாது", "இல்ல": "இல்லை", "இல்லீங்க": "இல்லை", "இல்லைங்க": "இல்லை", "இல்லங்க": "இல்லை", "இருக்கேன்": "இருக்கிறேன்",
    "இருக்கார்": "இருக்கிறார்", "இருக்காரு": "இருக்கிறார்", "இருக்காங்க": "இருக்கிறார்கள்", "இருக்கோம்": "இருக்கிறோம்", "இருக்கா": "இருக்கிறாள்", "இருக்கான்": "இருக்கிறான்",
    "கல்யாணமே": "திருமணம்", "ஆகல": "ஆகவில்லை", "ஆகலை": "ஆகவில்லை", "ஆவல": "ஆகவில்லை", "கிட்ட": "அருகில்",
    "முடிஞ்சிருச்சு": "ஆகிவிட்டது", "முடிஞ்சிடுச்சு": "ஆகிவிட்டது", "முடிஞ்சிட்டு": "முடிந்து", "முடிச்சுட்டு": "முடித்துவிட்டு", "முடிச்சிட்டு": "முடித்துவிட்டு", "முடிச்சிட்டேன்": "முடித்துவிட்டேன்", "ஆச்சு": "ஆகிறது", "ஆயிடுச்சு": "ஆகிவிட்டது", "ஆயிருச்சு": "ஆகிவிட்டது", "ஆகுது": "ஆகிறது",
    "செத்துட்டார்": "இறந்துவிட்டார்", "செத்துட்டாரு": "இறந்துவிட்டார்", "இறந்துட்டார்": "இறந்துவிட்டார்", "இறந்துட்டாரு": "இறந்துவிட்டார்", "இறந்துட்டாங்க": "இறந்துவிட்டார்", "தவறிட்டார்": "இறந்துவிட்டார்", "தவறிட்டாரு": "இறந்துவிட்டார்",
    "பண்றேன்": "செய்கிறேன்", "பண்ணுறேன்": "செய்கிறேன்", "செய்றேன்": "செய்கிறேன்", "செய்யறேன்": "செய்கிறேன்", "பாக்குறேன்": "செய்கிறேன்", "பார்க்கிறேன்": "செய்கிறேன்", "பாக்கறேன்": "செய்கிறேன்", "பண்றார்": "செய்கிறார்", "பண்றாரு": "செய்கிறார்", "பண்றோம்": "செய்கிறோம்",
    "படிக்கறேன்": "படிக்கிறேன்", "படிக்குறேன்": "படிக்கிறேன்", "படிக்கறான்": "படிக்கிறான்", "படிக்குறான்": "படிக்கிறான்", "படிக்கறா": "படிக்கிறாள்", "படிக்கிறா": "படிக்கிறாள்", "படிக்குறா": "படிக்கிறாள்", "படிக்கிற": "படிக்கும்", "படிக்கற": "படிக்கும்",
    "படிச்ச": "படித்த", "படிச்சேன்": "படித்தேன்", "படிச்சான்": "படித்தான்", "படிச்சா": "படித்தாள்", "படிச்சிருக்கேன்": "படித்தேன்", "சேர்ந்துட்டான்": "சேர்ந்தான்", "சேர்ந்துட்டா": "சேர்ந்தாள்", "சேர்ந்திருக்கேன்": "சேர்ந்து படிக்கிறேன்", "சேர்ந்திருக்கா": "சேர்ந்து படிக்கிறாள்", "சேர்ந்திருக்கான்": "சேர்ந்து படிக்கிறான்",
    "போறேன்": "போகிறேன்", "போறதில்ல": "போகவில்லை", "போறதில்லை": "போகவில்லை", "கட்டுறேன்": "கட்டுகிறேன்", "கட்டறேன்": "கட்டுகிறேன்", "கட்டுறதில்ல": "கட்டவில்லை", "கட்டறதில்ல": "கட்டவில்லை", "கட்டுறதில்லை": "கட்டவில்லை", "வாங்குறேன்": "வாங்குகிறேன்", "வாங்கறேன்": "வாங்குகிறேன்",
    "வாங்கிட்டோம்": "வாங்கினோம்", "வாங்கிட்டேன்": "வாங்கினேன்", "பார்த்துக்க": "பார்த்துக்கொள்ள", "பாத்துக்க": "பார்த்துக்கொள்ள", "பார்த்துக்கறாங்க": "பார்த்துக்கொள்கிறார்கள்", "பாத்துக்கறாங்க": "பார்த்துக்கொள்கிறார்கள்", "பார்த்துக்கிறாங்க": "பார்த்துக்கொள்கிறார்கள்",
    "பண்ணிக்கிட்டேன்": "செய்துகொண்டேன்", "பண்ணிக்கிட்டாங்க": "செய்துகொண்டார்", "பண்ணிட்டேன்": "செய்துகொண்டேன்", "பண்ணிட்டோம்": "செய்துகொண்டோம்", "விட்டுட்டுப்": "விட்டுவிட்டுப்", "விட்டுட்டு": "விட்டுவிட்டு", "போயிட்டார்": "போய்விட்டார்", "போயிட்டாரு": "போய்விட்டார்", "ஓடிட்டார்": "விட்டு ஓடிவிட்டார்",
    "கட்டிக்கல": "திருமணம் செய்யவில்லை", "ஒண்டியா": "தனியாக",
}
# Beginnings of words, so that case endings survive: பொண்ணுக்கு -> மகளுக்கு
_STEMS = (
    (rf"{B}வயி(?:த்துல|ற்றில்|த்தில்)(?=\s*(?:[.,]|$))", "கர்ப்பமாக உள்ளது"), (rf"{B}(?:வெ|வ)ச்சிருக்", "வைத்திருக்"), (rf"{B}செத்து{E}", "இறந்து"), (rf"{B}(?:பாத்து|பார்த்து)க்க?[றி]", "பார்த்துக்கொள்கிற"), (rf"{B}பாடுபட(?:ு)?[றகி][{T}]*", "விவசாயம் செய்கிறேன்"), (rf"{B}(?:மூத்தவ|பெரியவ)(?=[ளன]ுக்கு)", "மூத்தவ"),
    (rf"{B}(?:கல்யாணம்|திருமணம்) ஆகாத பொண்ணு{E}", "திருமணம் ஆகாத பெண்"), (rf"(?<=சதவீதம்)னு{E}", ""), (rf"{B}பி\.?எ(?:ச்|ஸ்)\.?டி\.?", "PhD"),
    (rf"{B}(மாசம்|மாதம்|மாசா|மாத)\s+ஆயிரம்{E}", r"\1 1000"), (rf"{B}லோன(?=[{T}])", "கடன"), (rf"{B}(?:ரிட்டயர்டு?|ரிட்டையர்டு?)(?: ஆன)?", "ஓய்வுபெற்ற"), (rf"{B}முடிஞ்சு{E}", "முடிந்து"), (rf"{B}(?:பிரிஞ்சு)", "பிரிந்து"),
    (r"(?<![\d.])(\d{1,2})th\b(?=[^.]*[\u0b80-\u0bff])", r"\1-ம் வகுப்பு"),
    (r"((?:19|20)\d\d) ?(?:ல|லே|இல|ல்ல)(?![\u0b80-\u0bff])", r"\1 இல்"), (rf"(?<!\d )(?<!\d){B}மாசமா(?:க)?(?= ?இருக்)", "கர்ப்பமாக"), (rf"{B}வயி(?:த்துல|ற்றில்|த்தில)\s*(?=இருக்|வளர|உள்ள)", "கர்ப்பமாக "),
    (rf"{B}பொறந்", "பிறந்"), (rf"{B}பிறந்து\s+(?:ஒரு|1)\s+வருஷ[{T}]*", "பிறந்து 12 மாதம்"), (rf"{B}(நெல்லு?|கரும்பு|வாழை|பருத்தி|கடலை|நிலக்கடலை|மஞ்சள்|சோளம்|மக்காச்சோளம்|பயிறு|உளுந்து)\s+(?:போட்ட?ி?ருக்|போட்டு ?இருக்|வெச்சிருக்|வச்சிருக்|போடுறே|போடறே)[{T}]*", r"\1 பயிர் செய்கிறேன்"),
    (rf"{B}அறிவி(?:ச்சி|த்தி)ருக்[{T}]*", "அறிவிக்கப்பட்டுள்ளது"), (rf"{B}இன்கம் ?டே?க்ஸ்", "வருமான வரி"), (rf"{B}போஸ்ட் ?ஆபீஸ்(?:ல|ுல)?", "அஞ்சலகத்தில்"), (rf"{B}ஆ[பஃ]+ீஸ்ல", "அலுவலகத்தில்"), (rf"{B}ஆபீஸ்", "அலுவலகம்"),
    (rf"{B}அடுத்தவங்க", "மற்றவர்"), (rf"{B}கூலிக்குப்? ?(?=போ)", "கூலி வேலைக்கு "), (rf"{B}கம்மி(?:யா|யாக)?", "குறைவாக"), (rf"{B}ஓட்ட?ு?ற(?=[ோோ])", "ஓட்டுகிற"), (rf"{B}(?:பாக்கு?ற|பார்க்கு?ற)(?=ா)", "பார்க்கிற"),
    (rf"{B}கல்யாணப் ?பொண்ணு", "மணமகளு"), (rf"{B}கல்யாண(?!ம்{E})", "திருமண"), (rf"{B}வயசுல{E}", "வயதில்"), (rf"{B}வயசு", "வயது"), (rf"{B}வருஷமா{E}", "வருடமாக"), (rf"{B}வருஷ", "வருட"), (rf"{B}மாசமா{E}", "மாதமாக"), (rf"{B}மாச", "மாத"),
    (rf"{B}தங்கச்சி", "தங்கை"), (rf"{B}புருஷன்", "கணவர்"), (rf"{B}புருஷ(?=[{T}])", "கணவர"), (rf"{B}வீட்டுக்கார(?:ர|ரு)", "கணவர"), (rf"{B}பொண்டாட்டி", "மனைவி"),
    (rf"{B}பொண்ணுங்க", "பெண்க"), (rf"{B}பையன(?=[ுா])", "மகன"), (rf"{B}பையன்{E}", "மகன்"), (rf"{B}பிள்ளைங்க", "பிள்ளைக"), (rf"{B}ஸ்கூல(?=[ிு])", "பள்ளிய"), (rf"{B}ஸ்கூல்ல", "பள்ளியில்"), (rf"{B}காலேஜ்ல", "கல்லூரியில்"), (rf"{B}காலேஜு?(?=க்கு)", "கல்லூரி"),
    (rf"{B}அரசுப் பள்ளியில{E}", "அரசுப் பள்ளியில்"), (rf"{B}பென்ஷனு", "ஓய்வூதியத்து"), (rf"{B}பேங்க்ல{E}", "வங்கியில்"), (rf"{B}பேங்க்", "வங்கி"), (rf"{B}கார்டுல{E}", "அட்டையில்"), (rf"{B}கவர்[மன்]+ெ[ண்ன்]+ட்", "அரசு"),
    (rf"{B}மீடிய(?=த்)", "வழிய"), (rf"{B}வழியத்தி?ல்?{E}", "வழியில்"), (rf"{B}வழியத்துல{E}", "வழியில்"), (rf"{B}அப்ளை ?பண்ண", "விண்ணப்பிக்க"), (rf"{B}அப்ளிகேஷன்", "விண்ணப்பம்"), (rf"{B}ஜாயின் ?பண்ண", "சேர"), (rf"{B}எழுதிப் ?போட", "விண்ணப்பிக்க"),
    (rf"{B}பிளஸ் ?(?:டூ|2)", "12-ம் வகுப்பு"), (rf"{B}பிளஸ் ?(?:ஒன்|1)", "11-ம் வகுப்பு"), (rf"{B}வயல்ல{E}", "வயலில்"), (rf"{B}காட்டு ?வேலை", "விவசாயக் கூலி வேலை"), (rf"{B}பண்ண(?=லாம)", "செய்ய"), (rf"{B}(?:ட்ரீட்மெ[ண்ன்]+ட்|வைத்தியம்)", "சிகிச்சை"), (rf"{B}(?:ஃப்ரீ|ப்ரீ|பிரீ)(?:யா)?{E}", "இலவசமாக"),
)
_ORDINAL = {"அஞ்சாவது": 5, "ஐந்தாவது": 5, "ஆறாவது": 6, "ஏழாவது": 7, "எட்டாவது": 8, "ஒன்பதாவது": 9, "ஒம்பதாவது": 9, "பத்தாவது": 10, "பதினொண்ணாவது": 11, "பன்னிரண்டாவது": 12, "பன்னெண்டாவது": 12}
# "பண்ணல", "வாங்கல": a spoken negative ends in -ல
_NEGATIVE = re.compile(rf"{B}(\S*?(?:பண்ண|செய்ய|வாங்க|கட்ட|ஆக|போக|படிக்க|எடுக்க|சேர|கிடைக்க|வர|தர|பெற|கொடுக்க|குடுக்க|இருக்க|திறக்க|தொடங்க|ஆரம்பிக்க|செஞ்சுக்க|பண்ணிக்க|கட்டிக்க|பார்க்க)){{1}}லை?{E}")


def _in_tamil(t: str) -> str:
    t = re.sub(rf"{B}ஐ\.\s?டி\.\s?ஐ\.?(?=ல{E})", "ஐடிஐ", t)
    for p, plain in _STEMS:
        t = re.sub(p, plain, t)
    t = re.sub(rf"{B}({'|'.join(sorted(_ORDINAL, key=len, reverse=True))[0:]})(?=ல{E}|{E})", lambda m: f"{_ORDINAL[m[1]]}-ம் வகுப்பு", t)
    t = _NEGATIVE.sub(lambda m: m[1].replace("பண்ணிக்க", "செய்துகொள்ள").replace("செஞ்சுக்க", "செய்துகொள்ள").replace("பண்ண", "செய்ய") + "வில்லை", t)
    t = re.sub(rf"[{T}]+", lambda m: _WORDS.get(m[0], m[0]), t)
    # Places: நிலத்துல, தமிழ்நாட்டுல, பள்ளியில
    t = re.sub(rf"(?<=[{T}])த்துல{E}", "த்தில்", t)
    t = re.sub(rf"(?<=[{T}])ட்டுல{E}", "ட்டில்", t)
    t = re.sub(rf"(?<=[{T}]{{3}})(?<!ஆங்க)(?<!மாந)ில{E}", "ில்", t)
    t = re.sub(rf"(?<=[{T}])ைல{E}", "ையில்", t)
    # வாங்குறார் -> வாங்குகிறார்
    t = re.sub(rf"(?<=[{T}])ுற(?=(?:ார்?|ேன்|ான்|ாள்|ோம்|ாங்க){E})", "ுகிற", t)
    t = re.sub(rf"தில்ல{E}", "தில்லை", t)
    t = re.sub(rf"{B}ஐடிஐல{E}", "ஐடிஐ", t)
    # From one class to another
    t = re.sub(rf"(\d+)-ம் வகுப்பு(?:ல|ில்|ுல)?\s*(?:இருந்து|லேர்ந்து|முதல்)\s*(\d+|பன்னிரண்டு|பன்னெண்டு)(?:-ம் வகுப்பு)?\s*(?:வரைக்கும்|வரை)?", lambda m: f"{m[1]} முதல் {m[2] if m[2].isdigit() else 12} வரை", t)
    # A bare girl or boy is the speaker or their child, depending on the words around it.
    t = re.sub(rf"(?:{B}பொண்ணு\s+நான்|{B}நான்\s+(?:ஒரு\s+)?பொண்ணு){E}|(?<=[.,]\s)பொண்ணு(?=\s*[.,])", "நான் மாணவி", t)
    t = re.sub(rf"{B}பொண்ணு{E}", "மகள்", t)
    t = re.sub(rf"{B}பொண்ணு(?=[{T}])", "மகளு", t)
    t = re.sub(rf"{B}(?:படிக்கும்|கல்லூரி படிக்கும்)\s+மகன்{E}(?=\s*[.,]|\s*$)", "படிக்கும் மாணவன்", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def _sound(w: str) -> str:
    """One spelling for the many ways a Tamil word is typed: kidaikkuma, kedaikuma and kidaikumaa agree."""
    w = w.lower()
    for a, b in (("zh", "l"), ("th", "t"), ("dh", "d"), ("sh", "s"), ("ch", "s"), ("ph", "p"), ("aa", "a"), ("ee", "i"), ("oo", "u"), ("ou", "u"), ("ai", "e"), ("ae", "e"), ("ey", "e"), ("w", "v"), ("g", "k"), ("d", "t"), ("b", "p"), ("j", "s"), ("i", "e"), ("o", "u")):
        w = w.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", w)


_LATIN = {
    "எனக்கு": "enaku enakku ennaku", "என்": "en ennoda ennudaya", "எங்கள்": "enga engal", "எங்களுக்கு": "engaluku engalukku", "நான்": "naan nan", "நாங்கள்": "naanga nanga", "வயது": "vayasu vayathu vayadhu vayasaaguthu", "வயதில்": "vayasula",
    "கிடைக்குமா": "kidaikuma kidaikkuma kedaikuma kidaikumaa kidaikaadha", "கிடைக்கும்": "kidaikum kedaikum", "இருக்கிறது": "iruku irukku irukkuthu", "இருக்கிறேன்": "iruken irukken", "இருக்கிறார்": "irukar irukkar irukaar", "இல்லை": "illa illai ille", "உண்டா": "undaa unda",
    "எவ்வளவு": "evlo evvalavu evalavu evlavu", "எப்போது": "eppo eppothu eppodhu", "எப்படி": "epdi eppadi", "எங்கே": "enga-ku engae engey", "என்ன": "enna ena", "எத்தனை": "ethana ethanai etthanai", "யார்": "yaaru yaar", "யாரும்": "yaarum yarum yaarume", "எந்த": "entha endha", "எதுவும்": "edhuvum ethuvum",
    "கணவர்": "kanavar purushan husband-u", "மனைவி": "manaivi pondatti", "மகன்": "magan paiyan payyan", "மகனுக்கு": "paiyanukku maganuku payanuku", "மகள்": "magal", "பொண்ணு": "ponnu", "மகளுக்கு": "ponnuku magaluku ponnukku", "அப்பா": "appa", "அப்பாவுக்கு": "appavuku appavukku", "அம்மா": "amma", "அம்மாவுக்கு": "ammavuku ammavukku",
    "தாத்தா": "thatha", "பாட்டி": "paati patti", "தாத்தாவுக்கு": "thathavuku", "பாட்டிக்கு": "paatiku", "குழந்தை": "kuzhandhai kulanthai kozhandhai", "குழந்தைக்கு": "kuzhandhaiku kulanthaiku", "பெண்கள்": "pombalainga ponnunga", "பெண்களுக்கு": "pombalaingaluku ponnungaluku pengaluku",
    "விவசாயி": "vivasayi", "விவசாயம்": "vivasayam vevasayam", "நிலம்": "nilam nelam", "நிலத்தில்": "nilathula", "ஏக்கர்": "yekkar", "பயிர்": "payir", "குத்தகை": "kuthagai kuththagai", "சொந்த": "sontha sondha", "சொந்தமாக": "sonthama sondhama", "கூலி": "kooli", "வேலை": "velai vela", "வேலைக்கு": "velaiku",
    "செய்கிறேன்": "pandren panren seiren seyren panran", "செய்யவில்லை": "pannala", "படிக்கிறேன்": "padikiren padikkiren padikaren", "படிக்கிறான்": "padikiran padikkiran", "படிக்கிறாள்": "padikira padikkira", "படிக்கும்": "padikkara padikkira-", "படித்தேன்": "padichen padithen", "படித்த": "padicha",
    "திருமணம்": "kalyanam thirumanam", "ஆகவில்லை": "aagala aagalai agala", "ஆகாத": "aagadha aagatha", "இறந்துவிட்டார்": "iranthutaar erandhutar irandhutar sethutar", "கர்ப்பமாக": "garbama karpama", "கர்ப்பம்": "karpam garbam", "பிறந்தது": "poranthathu porandhathu", "பிறந்து": "poranthu porandhu",
    "மாதம்": "maasam masam maadham", "மாதந்தோறும்": "maasamaasam", "வருடம்": "varusham varudam", "வருமானம்": "varumanam", "லட்சம்": "latcham laksham latsam", "ஆயிரம்": "aayiram ayiram", "பணம்": "panam", "உதவி": "udhavi uthavi", "உதவித்தொகை": "udhavithogai uthavithogai", "ஓய்வூதியம்": "oivoothiyam",
    "சேரலாமா": "seralama serallama", "சேர": "sera", "முடியுமா": "mudiyuma mudiuma", "பெறலாமா": "peralama", "வாங்கலாமா": "vaangalama vangalama", "விண்ணப்பிக்கலாமா": "vinnappikalama", "தருவார்களா": "tharuvangala kudupangala", "தருவார்கள்": "tharuvanga kudupanga", "வேண்டும்": "venum vendum vaenum", "வேண்டுமா": "venuma venduma",
    "உள்ளது": "ulladhu ullathu", "வீட்டில்": "veetla veettula", "வீடு": "veedu", "கிராமத்தில்": "gramathula kiramathula", "ஊரில்": "oorla ooril", "அரசு": "arasu", "பள்ளியில்": "palliyil", "கல்லூரி": "kalloori", "பிறகு": "apram appuram kazhichu kalichu", "தவணை": "thavanai", "இரண்டாவது": "rendavathu rendaavathu", "முதல்": "mudhal muthal",
    "1": "onnu", "2": "rendu", "3": "moonu", "4": "naalu", "5": "anju", "10": "pathu", "20": "iruvathu irubathu", "30": "muppathu", "40": "naapathu narpathu", "50": "ambathu aimbathu", "60": "aruvathu arubathu", "70": "eluvathu ezhubathu", "தவறான": "thappaana thappana", "கொடுத்து": "kuduthu koduthu", "வாங்கினால்": "vaangita vaangitta vanginal", "என்ன ஆகும்": "enna-aagum", "ஆகும்": "aagum agum",
    "வங்கி": "bank", "காப்பீடு": "insurance", "தனியார்": "private", "பள்ளி": "school schoolu", "பள்ளியில்": "schoolla", "கல்லூரி": "college collegeu", "கல்லூரியில்": "collegela", "அரசு": "government govt arasu", "இருந்து": "irundhu irunthu", "விபத்து": "vibathu vibaththu", "மழை": "mazhai", "போனால்": "pona-l ponaal", "கை": "kai", "கால்": "kaal", "மாற்றுத்திறனாளி": "maatruthiranali matruthiranali", "முதியோர்": "mudhiyor muthiyor",
    "கணக்கு": "account accountu", "கடன்": "loan loanu", "வாங்கினேன்": "vaanginen vanginen vangunen", "வாங்கிவிட்டேன்": "vaangiten vangiten", "போன": "pona", "வரை": "varaikum varaikkum", "செய்யலாமா": "pannalama panlama", "செய்யலாம்": "pannalam", "சம்பளம்": "sambalam", "கூலி ": "coolie", "வரும்": "varum", "வருமா": "varuma", "நடுவில்": "nadula naduvula", "வெளியே": "veliya veliye", "வர": "vara", "செல்வமகள்": "selvamagal", "தங்கம்": "thangam", "கார்": "caru", "அண்ணன்": "annan-", "தங்கைக்கு": "thangachiku thangaiku", "தம்பிக்கு": "thambiku thambikku", "மனைவிக்கு": "manaiviku pondattiku", "கணவருக்கு": "purushanuku", "கட்டுகிறோம்": "kattrom katturom", "கட்டுகிறேன்": "kattren katturen", "எல்லாரும்": "ellarum ellorum", "பார்த்து": "paathu parthu", "என்ன ஆச்சு": "ennaachu", "ஆனது": "aachu", "விண்ணப்பம்": "application", "சதவீதம்": "sathaveetham",
    "போக": "poga", "முடியவில்லை": "mudiyala mudiyalai", "ஊனம்": "disability oonam",
    "பாட்டிக்கு": "paatikku paatiku", "ஊனமுற்றோர்": "oonamutror oonamutror", "கடை": "kadai", "வைத்திருக்கிறேன்": "vachiruken vachirukken vechiruken", "நடத்துகிறேன்": "nadathuren", "அட்டை": "card cardu attai",
    "மருந்து": "marunthu", "மாத்திரை": "mathirai", "காய்ச்சல்": "kaichal", "இன்று": "innaiku inniku", "இப்போது": "ippo ippa", "சொல்லுங்கள்": "sollunga", "விதவை": "vidhavai vithavai", "ஊனம்": "oonam", "தையல்": "thaiyal thayal", "தச்சர்": "thachar", "மட்டும்": "mattum", "காப்பீட்டு": "kaapeetu kaappeettu kappeettu", "அட்டை": "attai", "மகள்கள்": "ponnunga-", "சரியாக": "sariyaa sariya",
}
_BY_SOUND = {_sound(w): ta for ta, words in _LATIN.items() for w in words.split() if "-" not in w}
_ENGLISH = set("a an i in on is it of to or no not so do go me my we he she the and for are was has had have can get any all one two ten men man own may who how what when am at as be by if us up out "
               "enter end ill all pan ration need under also money mother father son scheme much near ear era sir care are area mean main name nan ban van pay paper pal party".split())
# These never appear in an English question, so one is enough to know the message is Tamil.
_SURE = {_sound(w) for w in "varuma mazhai enaku vayasu vayathu kidaikuma iruku irukku illai evlo evvalavu epdi eppadi eppo naan venum panam maasam varusham mudiyuma seralama velai udhavi ponnu paiyan kalyanam padikiren iruken pandren poranthu porandhu yaarum pannala ethana".split()}


# Short replies to a question: one of these is enough, as the app already knows what was asked.
_REPLY = {
    "ஆமா": "ama aama amam aamaa aam", "இல்லை": "illa illai ille illainga illanga", "தான்": "dhan than thaan dhaan", "உள்ளது": "iruku irukku irukkunga irukunga", "இன்னும்": "innum", "கட்டவில்லை": "kattala kattalai", "வாங்கவில்லை": "vaangala vangala",
    "கிராமம்": "gramam kiramam graamam", "ஆண்": "aan aambala aambalai", "பெண்": "ponnu pen pombala pombalai", "நன்செய்": "nanjai nansei", "புன்செய்": "punjai punsei", "நானே": "naane nane", "செய்வேன்": "seiven seyven", "சொத்து": "sothu soththu", "கார்": "car", "குத்தகை": "kuthagai kuththagai",
    "எதுவும்": "edhuvum ethuvum edhum", "பள்ளி": "palli pallikoodam", "ஏக்கர்": "acre yekkar", "6": "aaru aru", "7": "ezhu elu yelu", "8": "ettu", "9": "onbathu ombathu", "வருடம்": "varusham", "ஒன்றரை": "onnarai onrarai", "அரை": "arai", "குழந்தை": "kuzhandhai kulanthai",
    "தெரியாது": "theriyathu theriyadhu theriyala theriyathunga", "கிடையாது": "kidaiyathu kidayadhu", "பெயரில்": "perla peyaril", "மகள்கள்": "ponnunga", "அரசு": "arasu", "போகவில்லை": "pogala pogalai", "தமிழ்நாட்டில்": "tamilnadula", "வங்கியில்": "bankla",
}


def in_english_letters(text: str) -> bool:
    words = [_sound(w) for w in re.findall(r"[A-Za-z]{3,}", text) if w.lower() not in _ENGLISH]
    return sum(w in _SURE for w in words) >= 1 and sum(w in _BY_SOUND for w in words) >= 2


def _reply_words(t: str) -> str:
    known = _BY_SOUND | {_sound(w): ta for ta, words in _REPLY.items() for w in words.split()}
    clear = {_sound(w) for w in "pombala aambala ama aama amam illa illai dhan dhaan iruku irukku naane rendu moonu ponnu kooli yaarum innum nanjai punjai gramam varusham vayasu latcham edhuvum seiven panren pandren kattala vaangala vanginen aagala mudhal kuthagai arasu palli sothu theriyathu theriyala kidaiyathu paiyan velai aan perla pogala sondhama sonthama onnu maasam rendavathu".split()}
    words = re.findall(r"[A-Za-z]+", t)
    if not any(_sound(w) in clear and w.lower() not in _ENGLISH for w in words):
        return t
    return re.sub(r"[A-Za-z]+", lambda m: m[0] if m[0].lower() in _ENGLISH - {"acre"} else known.get(_sound(m[0]), m[0]), t)


def written(text: str, reply: bool = False) -> str:
    """The message in written Tamil. English comes back unchanged. reply: it answers a question the app asked."""
    t = unicodedata.normalize("NFC", text).replace("\u200c", "").replace("\u200d", "")
    if not re.search(rf"[{T}]", t):  # quick typing: "im 41", "dont"
        for a, b in ((r"\bim\b", "I'm"), (r"\bive\b", "I've"), (r"\b(do|does|did|is|are|was|has|have|ca|wo)nt\b(?<!\bwont\b(?= ))", r"\1n't"), (r"\bcannot\b", "can not")):
            t = re.sub(a, b, t, flags=re.I)
    if reply and not re.search(rf"[{T}]", t):
        t = _reply_words(t)
    elif in_english_letters(t):
        t = re.sub(r"[A-Za-z]+", lambda m: m[0] if m[0].lower() in _ENGLISH - {"nan"} else _BY_SOUND.get(_sound(m[0]), m[0]), t)
        t = re.sub(r"-?\b(?:la|le)\b", " ", t)
    return _in_tamil(t) if re.search(rf"[{T}]", t) else t
