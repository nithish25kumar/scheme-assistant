"""Writes scheme_assistant/data/schemes.json: the plain facts shown for each scheme.

Edit the entries here, then run:  python scripts/make_schemes.py
"Not stated in the saved documents" is used where the official files on hand do not say.
"""
import json
from pathlib import Path

NS = ["Not stated in the saved documents"]
PENSION_DOC_NOTE = ("Meeting the rules does not mean the pension starts at once. Approved applicants are paid by seniority, "
                    "as beneficiary vacancies arise.")
ITI_NOTE = "ITI students who left school after Class 8, 9 or 10 can also qualify."
TNE = "https://www.tnesevai.tn.gov.in"


def s(id, en, ta, level, group, benefit_en, benefit_ta, docs, how, url, aliases, note=None):
    return dict(id=id, name_en=en, name_ta=ta, level=level, group=group, benefit_en=benefit_en, benefit_ta=benefit_ta,
                documents_needed=docs, how_to_apply=how, apply_url=url, aliases=aliases, note=note)


SCHEMES = [
    s(1, "PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)", "பிஎம் கிசான் (பிரதமரின் விவசாயிகள் உதவித்தொகை)", "central", "farmers",
      "Rs 6,000 a year per farmer family, in three instalments of Rs 2,000.", "விவசாயக் குடும்பத்துக்கு ஆண்டுக்கு ரூ.6,000, மூன்று தவணைகளில் ரூ.2,000 வீதம்.",
      ["Aadhaar", "Bank account number and IFSC", "Land record in own name"], "Register at pmkisan.gov.in or through the Village Level Assistant Agricultural Officer.",
      "https://pmkisan.gov.in", ["pm kisan", "kisan samman nidhi", "பிஎம் கிசான்", "கிசான் சம்மான்"]),
    s(2, "PM Kisan Maandhan Yojana (PM-KMY)", "பிஎம் கிசான் மான்தன் விவசாயி ஓய்வூதியம்", "central", "farmers",
      "Pension of Rs 3,000 a month from age 60. The farmer pays Rs 55 to Rs 200 a month until 60 and the government pays the same.",
      "60 வயதிலிருந்து மாதம் ரூ.3,000 ஓய்வூதியம். விவசாயி மாதம் ரூ.55 முதல் ரூ.200 வரை கட்ட வேண்டும்; அரசும் அதே தொகை கட்டும்.",
      ["Aadhaar", "Bank account number and IFSC", "Mobile number", "Date of birth of farmer and spouse"], "Visit the nearest Common Service Centre or register at pmkmy.gov.in.",
      "https://pmkmy.gov.in", ["pm-kmy", "kisan maandhan", "farmer pension", "கிசான் மான்தன்", "விவசாயி ஓய்வூதியம்"]),
    s(3, "PM Fasal Bima Yojana (crop insurance)", "பிரதமரின் பயிர் காப்பீட்டுத் திட்டம்", "central", "farmers",
      "Insurance for crop loss. The farmer pays 2% of the sum insured for kharif crops, 1.5% for rabi and 5% for cotton, sugarcane and horticulture crops.",
      "பயிர் இழப்புக்குக் காப்பீடு. காரீஃப் பயிருக்கு 2%, ராபி பயிருக்கு 1.5%, பருத்தி, கரும்பு, தோட்டக்கலைப் பயிருக்கு 5% பிரீமியம்.",
      NS, "Contact the Village Level Assistant Agricultural Officer or Assistant Horticultural Officer.", None,
      ["pmfby", "fasal bima", "crop insurance", "பயிர் காப்பீடு"]),
    s(4, "Per Drop More Crop (drip and sprinkler subsidy)", "நுண்ணீர்ப் பாசனத் திட்டம் (சொட்டுநீர், தெளிப்புநீர் மானியம்)", "central", "farmers",
      "Drip or sprinkler irrigation at 100% subsidy for small and marginal farmers (up to 2 hectares) and 75% for other farmers (up to 5 hectares).",
      "சிறு, குறு விவசாயிகளுக்கு 100% மானியம் (2 ஹெக்டேர் வரை), மற்ற விவசாயிகளுக்கு 75% மானியம் (5 ஹெக்டேர் வரை).",
      NS, "Contact the Village Level Assistant Horticulture Officer.", None,
      ["micro irrigation", "drip irrigation", "sprinkler", "pdmc", "சொட்டுநீர்", "தெளிப்புநீர்", "நுண்ணீர்ப் பாசனம்"]),
    s(5, "VB-G RAM G rural job guarantee (replaced MGNREGA on 1 July 2026)", "ஊரக வேலை உறுதித் திட்டம் (100 நாள் வேலைக்குப் பதிலாக 125 நாள்)", "central", "workers",
      "125 days of paid work a year for each rural household, or an unemployment allowance if work is not given in time.",
      "ஒவ்வொரு கிராமக் குடும்பத்துக்கும் ஆண்டுக்கு 125 நாள் கூலி வேலை; உரிய நேரத்தில் வேலை தராவிட்டால் வேலையில்லா படி.",
      ["Job card (existing e-KYC verified cards stay valid until new cards are issued)"], "Ask for work or a job card at the Gram Panchayat, orally, in writing or online.", None,
      ["vb-g ram g", "mgnrega", "nrega", "100 days work", "job card", "100 நாள் வேலை", "125 நாள் வேலை", "நூறு நாள் வேலை"]),
    s(6, "PM Vishwakarma", "பிஎம் விஸ்வகர்மா கைவினைஞர் திட்டம்", "central", "workers",
      "Rs 15,000 for tools, training with Rs 500 a day, and loans of Rs 1 lakh and then Rs 2 lakh at 5% interest.",
      "கருவிகள் வாங்க ரூ.15,000, பயிற்சி நாளுக்கு ரூ.500, 5% வட்டியில் ரூ.1 லட்சம், பிறகு ரூ.2 லட்சம் கடன்.",
      ["Aadhaar (biometric check)"], "Register through a Common Service Centre.", "https://pmvishwakarma.gov.in",
      ["vishwakarma", "artisan", "விஸ்வகர்மா", "கைவினைஞர்"]),
    s(7, "PM Matru Vandana Yojana (maternity benefit)", "பிரதமரின் மாத்ரு வந்தனா மகப்பேறு உதவித் திட்டம்", "central", "women",
      "Rs 5,000 for the first child and Rs 6,000 for a second child who is a girl.", "முதல் குழந்தைக்கு ரூ.5,000; இரண்டாவது குழந்தை பெண்ணாக இருந்தால் ரூ.6,000.",
      ["Aadhaar", "Mother and Child Protection (MCP) or RCHI card", "One document proving the eligibility group"], "Apply through the Anganwadi or ASHA worker, or at pmmvy.wcd.gov.in, within 270 days of childbirth.",
      "https://pmmvy.wcd.gov.in", ["pmmvy", "matru vandana", "மாத்ரு வந்தனா"]),
    s(8, "PM Ujjwala Yojana (free gas connection)", "பிரதமரின் உஜ்வலா இலவச கேஸ் இணைப்புத் திட்டம்", "central", "women",
      "A deposit-free LPG connection with the first refill and a two burner stove free.", "வைப்புத்தொகை இல்லாத கேஸ் இணைப்பு, முதல் சிலிண்டர், இரண்டு பர்னர் அடுப்பு இலவசம்.",
      ["KYC form", "Aadhaar of the applicant and adult family members", "Ration card or family document", "Bank details", "Deprivation declaration"],
      "Apply at any LPG distributor or online at pmuy.gov.in.", "https://www.pmuy.gov.in", ["pmuy", "ujjwala", "lpg", "gas connection", "உஜ்வலா", "கேஸ் இணைப்பு"]),
    s(9, "Sukanya Samriddhi Account", "செல்வமகள் சேமிப்புத் திட்டம் (சுகன்யா சம்ரிதி)", "central", "girls",
      "A savings account for a girl under 10. Deposits run from Rs 250 to Rs 1.5 lakh a year for 15 years, and it matures 21 years after opening.",
      "10 வயதுக்குட்பட்ட பெண் குழந்தைக்கான சேமிப்புக் கணக்கு. ஆண்டுக்கு ரூ.250 முதல் ரூ.1.5 லட்சம் வரை, 15 ஆண்டுகள் கட்டலாம்.",
      ["Form 1", "Girl's birth certificate", "Guardian's documents"], "Apply with Form 1 at an office that opens these accounts.", None,
      ["ssa", "sukanya", "selvamagal", "செல்வமகள்", "சுகன்யா"], "The saved rules give the 2020 interest rate. The current rate is not in the documents."),
    s(10, "National Means-cum-Merit Scholarship (NMMSS)", "தேசிய வருவாய் வழி மற்றும் தகுதி உதவித்தொகை (NMMS)", "central", "students",
      "Rs 12,000 a year for up to four years, from Class 9.", "9-ம் வகுப்பு முதல் நான்கு ஆண்டுகள் வரை, ஆண்டுக்கு ரூ.12,000.",
      ["Income certificate", "Caste certificate"], "Pass the state selection test in Class 8, then apply on the National Scholarship Portal.", "https://scholarships.gov.in",
      ["nmms", "nmmss", "means cum merit", "வருவாய் வழி தகுதி உதவித்தொகை"], "Meeting these rules lets a student sit the selection test. The scholarship depends on passing it. The saved guidelines cover up to 2025-26."),
    s(11, "Post-Matric Scholarship for SC students", "எஸ்சி மாணவர்களுக்கான பத்தாம் வகுப்புக்குப் பிந்தைய கல்வி உதவித்தொகை", "central", "students",
      "Compulsory fees plus a yearly academic allowance that depends on the course and on hostel stay.", "கட்டாயக் கட்டணங்களும், படிப்பு மற்றும் விடுதியைப் பொறுத்து ஆண்டு உதவித்தொகையும்.",
      ["Caste certificate", "Income certificate"], "Apply through the state scholarship portal or the college.", None,
      ["pms-sc", "sc scholarship", "adi dravidar scholarship", "எஸ்சி உதவித்தொகை", "ஆதிதிராவிடர்"], "The saved guidelines cover 2020-21 to 2025-26. Rules for later years are not confirmed."),
    s(12, "Ayushman Vay Vandana (health cover from age 70)", "ஆயுஷ்மான் வய வந்தனா (70 வயதுக்கு மேற்பட்டோர் மருத்துவக் காப்பீடு)", "central", "elderly",
      "Free hospital treatment up to Rs 5 lakh a year, whatever the income.", "வருமானம் எதுவாக இருந்தாலும் ஆண்டுக்கு ரூ.5 லட்சம் வரை இலவச மருத்துவமனை சிகிச்சை.",
      NS, "Not stated in the saved documents.", None, ["vay vandana", "ayushman", "pmjay 70", "வய வந்தனா", "ஆயுஷ்மான்"]),
    s(13, "Atal Pension Yojana", "அடல் ஓய்வூதியத் திட்டம்", "central", "savings and insurance",
      "A guaranteed pension of Rs 1,000 to Rs 5,000 a month after 60, based on the contributions.", "கட்டும் தொகையைப் பொறுத்து 60 வயதுக்குப் பிறகு மாதம் ரூ.1,000 முதல் ரூ.5,000 வரை.",
      NS, "Go to the bank branch or post office where the savings account is held.", None, ["apy", "atal pension", "அடல்"]),
    s(14, "PM Jeevan Jyoti Bima Yojana (life insurance)", "பிஎம் ஜீவன் ஜோதி ஆயுள் காப்பீடு", "central", "savings and insurance",
      "Life cover of Rs 2 lakh for Rs 436 a year.", "ஆண்டுக்கு ரூ.436 கட்டினால் ரூ.2 லட்சம் ஆயுள் காப்பீடு.",
      ["Savings bank or post office account", "Aadhaar (KYC)"], "Enrol at a bank branch, post office or online.", None, ["pmjjby", "jeevan jyoti", "ஜீவன் ஜோதி"]),
    s(15, "PM Suraksha Bima Yojana (accident insurance)", "பிஎம் சுரக்ஷா விபத்துக் காப்பீடு", "central", "savings and insurance",
      "Accident cover of Rs 2 lakh for death or full disability and Rs 1 lakh for partial disability, for Rs 20 a year.", "ஆண்டுக்கு ரூ.20 கட்டினால் விபத்து மரணம் அல்லது முழு ஊனத்துக்கு ரூ.2 லட்சம், பகுதி ஊனத்துக்கு ரூ.1 லட்சம்.",
      ["Savings bank account"], "Enrol through the bank where the savings account is held.", None, ["pmsby", "suraksha bima", "சுரக்ஷா"]),
    s(16, "Old Age Pension (Tamil Nadu)", "முதியோர் உதவித்தொகை", "state", "pensions", "Rs 1,200 a month.", "மாதம் ரூ.1,200.",
      NS, "Apply online at tnesevai.tn.gov.in. Applications are to be decided within 30 days.", TNE, ["oap", "ignoaps", "old age pension", "முதியோர் ஓய்வூதியம்"], PENSION_DOC_NOTE),
    s(17, "Widow Pension (Tamil Nadu)", "விதவை உதவித்தொகை", "state", "pensions", "Rs 1,200 a month.", "மாதம் ரூ.1,200.",
      NS, "Apply online at tnesevai.tn.gov.in. Applications are to be decided within 30 days.", TNE, ["destitute widow pension", "ignwps", "விதவை ஓய்வூதியம்", "கணவரை இழந்தோர்"], PENSION_DOC_NOTE),
    s(18, "Deserted Wives Pension (Tamil Nadu)", "கணவனால் கைவிடப்பட்ட பெண்கள் உதவித்தொகை", "state", "pensions", "Rs 1,200 a month.", "மாதம் ரூ.1,200.",
      NS, "Apply online at tnesevai.tn.gov.in. Applications are to be decided within 30 days.", TNE, ["deserted wife pension", "divorced women pension", "கைவிடப்பட்ட பெண்கள்"], PENSION_DOC_NOTE),
    s(19, "Pension for Poor Unmarried Women aged 50 and above (Tamil Nadu)", "50 வயதுக்கு மேற்பட்ட திருமணமாகாத ஏழைப் பெண்கள் உதவித்தொகை", "state", "pensions", "Rs 1,200 a month.", "மாதம் ரூ.1,200.",
      NS, "Apply online at tnesevai.tn.gov.in. Applications are to be decided within 30 days.", TNE, ["unmarried women pension", "திருமணமாகாத பெண்கள்"], PENSION_DOC_NOTE),
    s(20, "Differently Abled Pension (Tamil Nadu)", "மாற்றுத்திறனாளி உதவித்தொகை", "state", "pensions", "Rs 1,500 a month.", "மாதம் ரூ.1,500.",
      NS, "Apply online at tnesevai.tn.gov.in. Applications are to be decided within 30 days.", TNE, ["disability pension", "handicapped pension", "மாற்றுத்திறனாளி", "ஊனமுற்றோர்"], PENSION_DOC_NOTE),
    s(21, "Chief Minister's Uzhavar Pathukappu Thittam (farmers' security)", "முதலமைச்சரின் உழவர் பாதுகாப்புத் திட்டம்", "state", "farmers",
      "Help for farmer and farm labourer families: marriage Rs 8,000 to Rs 10,000, education Rs 1,250 to Rs 6,750 a year, accident, natural death, funeral and illness support.",
      "விவசாயி, விவசாயத் தொழிலாளர் குடும்பங்களுக்கு: திருமண உதவி ரூ.8,000 முதல் ரூ.10,000, கல்வி உதவி, விபத்து, இயற்கை மரணம், ஈமச்சடங்கு, நோய்க்கால உதவி.",
      NS, "Apply through the Village Administrative Officer or the Special Tahsildar (SSS) at the taluk office.", None, ["cmupt", "uzhavar pathukappu", "farmers security scheme", "உழவர் பாதுகாப்பு"]),
    s(22, "Pudhumai Penn", "புதுமைப் பெண் திட்டம்", "state", "students", "Rs 1,000 a month for girls in college until the first course is finished.", "கல்லூரி மாணவிகளுக்கு முதல் படிப்பு முடியும் வரை மாதம் ரூ.1,000.",
      NS, "Apply on the UMIS portal through the college.", "https://umis.tn.gov.in", ["pudhumai penn", "moovalur ramamirtham", "புதுமைப் பெண்"],
      ITI_NOTE),
    s(23, "Tamil Pudhalvan", "தமிழ்ப் புதல்வன் திட்டம்", "state", "students", "Rs 1,000 a month for boys in college until the first course is finished.", "கல்லூரி மாணவர்களுக்கு முதல் படிப்பு முடியும் வரை மாதம் ரூ.1,000.",
      NS, "Apply on the UMIS portal through the college.", "https://umis.tn.gov.in", ["tamil pudhalvan", "தமிழ்ப் புதல்வன்"], ITI_NOTE),
    s(24, "BC, MBC and DNC post-matric scholarship (Tamil Nadu)", "பிற்படுத்தப்பட்டோர், மிகப் பிற்படுத்தப்பட்டோர், சீர்மரபினர் கல்வி உதவித்தொகை", "state", "students",
      "Tuition, special and exam fees and book money. Hostel students also get Rs 400 a month.", "கல்விக் கட்டணம், சிறப்பு மற்றும் தேர்வுக் கட்டணம், புத்தகத் தொகை. விடுதி மாணவர்களுக்கு மாதம் ரூ.400.",
      ["Aadhaar-linked bank account", "UMIS ID"], "Apply on the Unified State Scholarship Portal at umis.tn.gov.in.", "https://umis.tn.gov.in", ["bc scholarship", "mbc scholarship", "dnc scholarship", "பிற்படுத்தப்பட்டோர் உதவித்தொகை"]),
    s(25, "Chief Minister's Girl Child Protection Scheme", "முதலமைச்சரின் பெண் குழந்தை பாதுகாப்புத் திட்டம்", "state", "girls",
      "A fixed deposit of Rs 50,000 for one girl, or Rs 25,000 each for two girls, paid with interest at 18.", "ஒரு பெண் குழந்தைக்கு ரூ.50,000, இரு பெண் குழந்தைகளுக்கு தலா ரூ.25,000 வைப்புத்தொகை; 18 வயதில் வட்டியுடன் கிடைக்கும்.",
      ["Birth certificate", "Parents' age proof", "Sterilisation certificate", "Income certificate", "No male child certificate", "Residence certificate", "Community certificate", "Aadhaar of parent or guardian"],
      "Apply through an e-Sevai centre. Ask the Extension Officer (Social Welfare).", None, ["girl child protection", "பெண் குழந்தை பாதுகாப்பு"]),
    s(26, "Dr Muthulakshmi Reddy Maternity Benefit Scheme", "டாக்டர் முத்துலட்சுமி ரெட்டி மகப்பேறு உதவித் திட்டம்", "state", "women",
      "Up to Rs 18,000 for a first or second child: Rs 14,000 in three instalments and two nutrition kits worth Rs 2,000 each. This includes the PM Matru Vandana money. Third and later births get Rs 8,000.",
      "முதல் அல்லது இரண்டாவது குழந்தைக்கு ரூ.18,000 வரை: மூன்று தவணைகளில் ரூ.14,000, தலா ரூ.2,000 மதிப்புள்ள இரண்டு ஊட்டச்சத்துப் பெட்டகங்கள். இதில் மாத்ரு வந்தனா தொகையும் அடங்கும். மூன்றாவது குழந்தை முதல் ரூ.8,000.",
      ["Aadhaar (one-time check)", "Savings bank account"], "Register the pregnancy with the Village or Urban Health Nurse.", None, ["mrmbs", "muthulakshmi reddy", "முத்துலட்சுமி ரெட்டி", "மகப்பேறு உதவி"],
      "The age limit of 19 comes from the Erode district page. The state policy note gives no minimum age."),
    s(27, "Annan Seer (wedding gold coin)", "அண்ணன் சீர் திட்டம் (திருமணத் தங்க நாணயம்)", "state", "women",
      "An 8 gram gold coin and a silk saree for a woman getting married.", "திருமணமாகும் பெண்ணுக்கு 8 கிராம் தங்க நாணயமும் பட்டுப் புடவையும்.",
      NS, "Apply at an e-Sevai centre or tnesevai.tn.gov.in, from 60 days before the wedding up to the wedding day. Register the marriage in Tamil Nadu within 15 days.",
      TNE, ["annan seer", "gold coin", "அண்ணன் சீர்", "தங்க நாணயம்"],
      "These rules come from a district government page (Chengalpattu, updated 25 November 2026). The state notice confirms the scheme but does not list who qualifies."),
]

ON_HOLD = [
    dict(id="H1", name_en="Magalir Urimai Thogai (women's monthly assistance)", name_ta="மகளிர் உரிமைத் தொகை", names=["magalir urimai", "மகளிர் உரிமைத்", "மகளிர் உரிமை தொகை", "kalaignar magalir"], url="https://kmut.tn.gov.in",
         why_en="The rules, amount and payment dates could not be confirmed on an official page.", why_ta="விதிகள், தொகை, தேதி ஆகியவை அதிகாரப்பூர்வப் பக்கத்தில் உறுதி செய்யப்படவில்லை."),
    dict(id="H2", name_en="Chief Minister's Comprehensive Health Insurance", name_ta="முதலமைச்சரின் விரிவான மருத்துவக் காப்பீட்டுத் திட்டம்",
         names=["cmchis", "chief minister's health insurance", "chief minister's comprehensive health", "chief minister health insurance", "cm health insurance", "kalaignar insurance", "kalaignar kaap", "முதலமைச்சர் காப்பீ", "முதல்வர் காப்பீ", "முதலமைச்சர் மருத்துவ", "முதல்வர் மருத்துவ", "முதலமைச்சரின் மருத்துவ", "முதலமைச்சரின் காப்பீ", "கலைஞர் காப்பீ"], url="https://www.cmchistn.com",
         why_en="The official documents give an income limit of Rs 1.2 lakh, but a later change has been reported and is not confirmed officially.",
         why_ta="அதிகாரப்பூர்வ ஆவணங்களில் வருமான வரம்பு ரூ.1.2 லட்சம். பின்னர் மாற்றப்பட்டதாக வந்த செய்தி அதிகாரப்பூர்வமாக உறுதியாகவில்லை."),
]

# Documents found after the first pass, each with where the list comes from and how old it is.
DOCUMENT_NOTES = {
    3: "One district's page from 2020 asks for these. Check with your local agriculture office.",
    4: "One district's page from 2020 asks for these. Check with your local horticulture office.",
    21: "These are for the scheme's old age pension. The papers for enrolling as a new member are not stated in the saved documents.",
    22: "One district's notice from 2022 asks for these. Check with your college.",
    23: "The official page mentions only the bank account. A full list is not stated in the saved documents.",
}
for d in json.loads((Path(__file__).parent / "documents_needed.json").read_text(encoding="utf-8"))["documents"]:
    n = d["scheme_number"]
    note = DOCUMENT_NOTES.get(n) or ("From the state e-Sevai list, last updated in April 2023." if 16 <= n <= 20 else None)
    SCHEMES[n - 1] |= {"documents_needed": d["documents_needed"],
                       "documents_source": {"url": d["source_url"], "source_updated": d["source_updated"]},
                       "documents_note": note}

out = Path(__file__).parent.parent / "scheme_assistant/data/schemes.json"
out.write_text(json.dumps({"schemes": SCHEMES, "on_hold": ON_HOLD}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(len(SCHEMES), "schemes ->", out)
