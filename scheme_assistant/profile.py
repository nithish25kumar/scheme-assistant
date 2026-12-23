"""The facts the eligibility rules can use. Every field is optional: unknown stays unknown.

The profile describes the person who would receive the benefit (for a child's scheme, the
child's details have their own fields). It never holds names, Aadhaar, phone or account numbers.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


def _f(en: str, ta: str, **kw):
    return Field(default=None, description=en, json_schema_extra={"ask_ta": ta}, **kw)


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    age: int | None = _f("Age in completed years", "உங்கள் வயது என்ன?", ge=0, le=120)
    gender: Literal["female", "male", "other"] | None = _f("Gender", "பாலினம் என்ன?")
    state: Literal["tamil_nadu", "other"] | None = _f("State of residence", "எந்த மாநிலத்தில் வசிக்கிறீர்கள்?")
    area: Literal["rural", "urban"] | None = _f("Lives in a village (rural) or town (urban)", "கிராமத்தில் வசிக்கிறீர்களா, நகரத்திலா?")
    community: Literal["sc", "st", "bc", "mbc", "dnc", "other"] | None = _f("Community: SC, ST, BC, MBC, DNC or other", "உங்கள் சமூகப் பிரிவு என்ன (SC, ST, BC, MBC, DNC)?")
    annual_family_income: int | None = _f("Family (or parents') income in rupees a year", "குடும்பத்தின் ஆண்டு வருமானம் எவ்வளவு ரூபாய்?", ge=0)
    below_poverty_line: bool | None = _f("Family is below the poverty line (BPL card or certificate)", "வறுமைக் கோட்டுக்குக் கீழ் உள்ள குடும்பமா (BPL)?")
    pays_tax_self: bool | None = _f("The person pays income tax", "நீங்கள் வருமான வரி கட்டுகிறீர்களா?")
    has_bank_account: bool | None = _f("Has a savings bank account", "வங்கி சேமிப்புக் கணக்கு உள்ளதா?")
    pays_income_tax: bool | None = _f("Anyone in the family paid income tax last year", "குடும்பத்தில் யாராவது கடந்த ஆண்டு வருமான வரி கட்டினார்களா?")

    # Farming
    owns_farmland: bool | None = _f("Owns cultivable land in their own name", "உங்கள் பெயரில் விவசாய நிலம் உள்ளதா?")
    farms_land: bool | None = _f("Farms own or leased land", "சொந்த அல்லது குத்தகை நிலத்தில் விவசாயம் செய்கிறீர்களா?")
    land_acres: float | None = _f("Total cultivable land in acres (1 hectare = 2.47 acres)", "மொத்த விவசாய நிலம் எத்தனை ஏக்கர்?", ge=0)
    land_type: Literal["wet", "dry"] | None = _f("Wet land or dry land", "நன்செய் நிலமா, புன்செய் நிலமா?")
    land_acquired: Literal["before_feb_2019", "inherited_later", "bought_later"] | None = _f("When the land came into their name: before 1 February 2019, inherited later, or bought later", "நிலம் எப்போது உங்கள் பெயருக்கு வந்தது: 1.2.2019-க்கு முன்பா, பிறகு வாரிசாகவா, பிறகு வாங்கியதா?")
    in_land_records_aug_2019: bool | None = _f("Name was in the land records on 1 August 2019", "1.8.2019 அன்று நில ஆவணங்களில் உங்கள் பெயர் இருந்ததா?")
    cultivates_directly: bool | None = _f("Cultivates the land directly", "நிலத்தில் நேரடியாகப் பயிர் செய்கிறீர்களா?")
    crop_and_area_notified: bool | None = _f("The crop and village are notified for crop insurance this season (the Agricultural Officer can confirm)", "இந்தப் பருவத்தில் உங்கள் பயிரும் ஊரும் பயிர் காப்பீட்டுக்கு அறிவிக்கப்பட்டுள்ளதா?")
    has_water_source_with_pump: bool | None = _f("Owns or shares a water source with a pump", "பம்பு உள்ள நீர் ஆதாரம் சொந்தமாகவோ பகிர்ந்தோ உள்ளதா?")
    farm_worker_type: Literal["small_farmer", "agricultural_labourer", "fishing_or_plantation_worker", "none"] | None = _f("Small or tenant farmer, agricultural labourer, inland fishing or plantation worker, or none of these", "சிறு/குத்தகை விவசாயியா, விவசாயத் தொழிலாளியா, மீன்பிடி/தோட்டத் தொழிலாளியா?")
    landless: bool | None = _f("Owns no land", "நிலம் எதுவும் இல்லாதவரா?")

    # Exclusions shared by the farmer schemes
    family_government_job: bool | None = _f("A family member (self, spouse, unmarried child) serves in or retired from a government job, other than Class IV / Group D", "குடும்பத்தில் யாராவது அரசுப் பணியில் உள்ளார்களா அல்லது ஓய்வு பெற்றவர்களா (நான்காம் நிலை தவிர)?")
    family_monthly_pension: int | None = _f("Largest retirement pension in the family, rupees a month; 0 if none", "குடும்பத்தில் யாருக்காவது மாத ஓய்வூதியம் எவ்வளவு? இல்லை என்றால் 0", ge=0)
    family_public_office: bool | None = _f("A family member holds or held a constitutional post, or was a minister, MP, MLA, mayor or district panchayat chair", "குடும்பத்தில் யாராவது அமைச்சர், எம்.பி., எம்.எல்.ஏ., மேயர் போன்ற பதவியில் இருந்தார்களா?")
    family_registered_professional: bool | None = _f("A family member practises as a registered doctor, engineer, lawyer, chartered accountant or architect", "குடும்பத்தில் யாராவது பதிவு பெற்ற மருத்துவர், பொறியாளர், வழக்கறிஞர், கணக்காயர், கட்டடக் கலைஞராகத் தொழில் செய்கிறார்களா?")
    non_resident_indian: bool | None = _f("Is a Non Resident Indian (NRI)", "வெளிநாடு வாழ் இந்தியரா (NRI)?")
    has_apy_account: bool | None = _f("Already has an Atal Pension Yojana account", "ஏற்கெனவே அடல் ஓய்வூதியக் கணக்கு உள்ளதா?")
    in_other_pension_scheme: bool | None = _f("Already in NPS, ESIC, EPFO, PM-SYM or PM-LVM", "NPS, ESIC, EPFO, PM-SYM போன்ற வேறு ஓய்வூதியத் திட்டத்தில் உள்ளீர்களா?")

    # Work
    will_do_manual_work: bool | None = _f("An adult in the household is ready to do unskilled manual work", "உடலுழைப்பு வேலை செய்யத் தயாரா?")
    traditional_trade: bool | None = _f("Works with hands and tools in a listed traditional trade (carpenter, blacksmith, potter, tailor, mason, barber, washerman, cobbler, garland maker and others)", "கைவினைத் தொழில் செய்கிறீர்களா (தச்சர், கொல்லர், குயவர், தையல், கொத்தனார், சலவை போன்றவை)?")
    self_employed: bool | None = _f("Self-employed or in the unorganised sector", "சுயதொழில் அல்லது அமைப்புசாராத் தொழில் செய்கிறீர்களா?")
    similar_loan_last_5_years: bool | None = _f("Took a loan under a similar government self-employment scheme in the past 5 years", "கடந்த 5 ஆண்டுகளில் இதேபோன்ற அரசு சுயதொழில் கடன் வாங்கினீர்களா?")
    family_member_in_vishwakarma: bool | None = _f("Husband, wife or unmarried child already gets PM Vishwakarma", "குடும்பத்தில் வேறு யாராவது விஸ்வகர்மா திட்டப் பயன் பெறுகிறார்களா?")
    unemployed: bool | None = _f("Unemployed", "வேலை இல்லாதவரா?")
    own_annual_income: int | None = _f("The person's own income in rupees a year", "உங்கள் சொந்த ஆண்டு வருமானம் எவ்வளவு?", ge=0)

    # Household
    poor_household: bool | None = _f("Poor household, ready to sign the deprivation declaration", "ஏழைக் குடும்பம் என்ற உறுதிமொழிப் படிவம் தர முடியுமா?")
    household_has_lpg: bool | None = _f("Someone in the household already has an LPG connection", "வீட்டில் யாருக்காவது ஏற்கெனவே கேஸ் இணைப்பு உள்ளதா?")

    household_has_piped_gas: bool | None = _f("The household has a piped gas (PNG) connection", "வீட்டில் குழாய் எரிவாயு (PNG) இணைப்பு உள்ளதா?")

    # Pregnancy and children
    pregnant_or_new_mother: bool | None = _f("Pregnant, or gave birth within the last 270 days", "கர்ப்பமாக உள்ளீர்களா, அல்லது கடந்த 270 நாட்களில் குழந்தை பிறந்ததா?")
    birth_order: int | None = _f("Which living child this pregnancy or birth is: 1 for the first, 2 for the second", "இது எத்தனையாவது குழந்தை?", ge=1)
    new_child_is_girl: bool | None = _f("The newborn is a girl", "பிறந்த குழந்தை பெண்ணா?")
    disadvantaged_card: bool | None = _f("Holds any one of: e-Shram card, NFSA ration card, rural job card, PMJAY card, or is a PM-KISAN beneficiary or Anganwadi/ASHA worker", "இ-ஷ்ரம், NFSA ரேஷன், வேலை அட்டை, PMJAY அட்டை ஆகியவற்றில் ஏதாவது உள்ளதா?")
    farmer_scheme_member_or_refugee: bool | None = _f("Member of the state farmers' security scheme, or a Sri Lankan refugee", "உழவர் பாதுகாப்புத் திட்ட உறுப்பினரா, அல்லது இலங்கை அகதியா?")
    daughters: int | None = _f("Number of daughters", "எத்தனை பெண் குழந்தைகள்?", ge=0)
    sons: int | None = _f("Number of sons", "எத்தனை ஆண் குழந்தைகள்?", ge=0)
    youngest_daughter_age: int | None = _f("Age of the daughter concerned (the youngest), in completed years", "(இளைய) மகளின் வயது என்ன?", ge=0)
    daughter_already_has_account: bool | None = _f("This girl already has a Sukanya account", "இந்த மகளுக்கு ஏற்கெனவே செல்வமகள் கணக்கு உள்ளதா?")
    sukanya_accounts_in_family: int | None = _f("Sukanya Samriddhi accounts the family already has", "குடும்பத்தில் ஏற்கெனவே எத்தனை செல்வமகள் கணக்குகள் உள்ளன?", ge=0)
    parent_sterilised_before_49: bool | None = _f("Either parent was sterilised before the age of 49", "பெற்றோரில் ஒருவர் 49 வயதுக்கு முன் குடும்பக் கட்டுப்பாடு அறுவை சிகிச்சை செய்துள்ளாரா?")
    tn_domicile_10_years: bool | None = _f("Parents or grandparents have lived in Tamil Nadu for 10 years", "பெற்றோர் அல்லது தாத்தா பாட்டி 10 ஆண்டுகளாகத் தமிழ்நாட்டில் வசிக்கிறார்களா?")

    # Study
    course: Literal["class_8", "class_9_to_10", "class_11_12", "iti", "diploma", "degree_3_year", "professional_degree", "postgraduate", "phd", "other"] | None = _f("Current class or course", "இப்போது என்ன படிக்கிறீர்கள்?")
    institution: Literal["government", "aided", "local_body", "kendriya_or_navodaya", "government_residential", "private"] | None = _f("Type of school or college now", "இப்போது படிப்பது அரசு, அரசு உதவி பெறும், அல்லது தனியார் நிறுவனமா?")
    government_quota_seat: bool | None = _f("Seat in a private college is under the government quota", "தனியார் கல்லூரியில் அரசு ஒதுக்கீட்டு இடமா?")
    class_7_marks: float | None = _f("Class 7 marks, in percent", "7-ம் வகுப்பில் எத்தனை சதவீத மதிப்பெண்?", ge=0, le=100)
    school_6_to_12: Literal["government", "aided", "private", "private_rte_then_government"] | None = _f("School attended for Classes 6 to 12 (ITI students who left after Class 8, 9 or 10: until they left)", "6 முதல் 12 வரை (ஐடிஐ சேர 8, 9 அல்லது 10-ம் வகுப்புடன் நின்றிருந்தால் அதுவரை) எந்த வகைப் பள்ளியில் படித்தீர்கள்?")
    school_medium: Literal["tamil", "english"] | None = _f("Medium of study at school", "பள்ளியில் தமிழ் வழியா, ஆங்கில வழியா?")
    recognised_tn_college: bool | None = _f("College or institute is recognised and in Tamil Nadu", "தமிழ்நாட்டில் உள்ள அங்கீகரிக்கப்பட்ட கல்லூரியா?")
    first_higher_course: bool | None = _f("This is the first course after school", "பள்ளிக்குப் பிறகு இது முதல் படிப்பா?")
    management_quota_seat: bool | None = _f("The seat came through management quota, NRI quota or spot admission", "நிர்வாக ஒதுக்கீட்டில் (management quota) இடம் கிடைத்ததா?")
    repeats_same_stage: bool | None = _f("Already finished another course at the same stage, such as B.Com after B.A.", "இதே நிலைப் படிப்பை (பி.ஏ. முடித்து பி.காம். போல) ஏற்கெனவே முடித்தவரா?")
    keeps_other_scholarship: bool | None = _f("Holds another scholarship and wants to keep it too", "வேறு கல்வி உதவித்தொகையும் பெறுகிறீர்களா?")
    distance_course: bool | None = _f("Distance or correspondence course", "தொலைதூரக் கல்வியா?")

    # Social security pensions
    marital_status: Literal["married", "widowed", "unmarried", "deserted", "divorced"] | None = _f("Marital status", "திருமண நிலை என்ன?")
    destitute: bool | None = _f("Destitute: no regular income or family support", "வருமானமோ குடும்ப ஆதரவோ இல்லாதவரா?")
    fixed_assets: int | None = _f("Value of land, house and other fixed assets in rupees (leave out a free government house)", "நிலம், வீடு போன்ற சொத்துகளின் மதிப்பு எவ்வளவு ரூபாய்?", ge=0)
    years_deserted: float | None = _f("Years since the husband left", "கணவர் விட்டுச் சென்று எத்தனை ஆண்டுகள்?", ge=0)
    legal_separation: bool | None = _f("Has a legal separation certificate from a court", "நீதிமன்றப் பிரிவுச் சான்று உள்ளதா?")
    disability_percent: int | None = _f("Disability in percent; 0 if none", "ஊனத்தின் அளவு எத்தனை சதவீதம்? இல்லை என்றால் 0", ge=0, le=100)

    # Marriage assistance (the family here is the bride's)
    getting_married: bool | None = _f("A woman in the family is getting married", "குடும்பத்தில் ஒரு பெண்ணுக்குத் திருமணம் நடக்க உள்ளதா?")
    days_to_marriage: int | None = _f("Days until the wedding; negative if it has already taken place", "திருமணத்துக்கு இன்னும் எத்தனை நாட்கள் உள்ளன?")
    couple_of_legal_age: bool | None = _f("Bride and groom are both of legal marriage age", "மணமகன், மணமகள் இருவருக்கும் சட்டப்படியான திருமண வயது ஆகிவிட்டதா?")
    bride_in_ration_card: bool | None = _f("The bride's name is in an active family ration card", "மணமகளின் பெயர் செயலில் உள்ள குடும்ப அட்டையில் உள்ளதா?")
    other_marriage_assistance: bool | None = _f("Already received marriage assistance from another department or board", "வேறு துறை அல்லது வாரியத்திடம் திருமண உதவி பெற்றுள்ளீர்களா?")
    family_owns_car: bool | None = _f("The family owns a four-wheeler for personal use", "குடும்பத்தில் சொந்தப் பயன்பாட்டுக்கான நான்கு சக்கர வாகனம் உள்ளதா?")
    electricity_over_3600_units: bool | None = _f("The house uses more than 3,600 units of electricity a year", "வீட்டில் ஆண்டுக்கு 3,600 யூனிட்டுக்கு மேல் மின்சாரம் பயன்படுத்துகிறீர்களா?")
    family_government_or_elected: bool | None = _f("A family member works for the government at any level, draws a government pension, or is an elected representative (village panchayat council members do not count)", "குடும்பத்தில் யாராவது அரசு ஊழியர், அரசு ஓய்வூதியர் அல்லது மக்கள் பிரதிநிதியா (ஊராட்சி மன்ற உறுப்பினர் தவிர)?")
    gst_business_over_50_lakh: bool | None = _f("The family has a GST-paying business with turnover above Rs 50 lakh a year", "குடும்பத்துக்கு ஆண்டுக்கு ரூ.50 லட்சத்துக்கு மேல் வருவாய் உள்ள, ஜிஎஸ்டி கட்டும் தொழில் உள்ளதா?")


def question(field: str) -> dict:
    info = Profile.model_fields[field]
    return {"field": field, "ask_en": info.description, "ask_ta": info.json_schema_extra["ask_ta"]}


_AFTER_SCHOOL = {"iti", "diploma", "degree_3_year", "professional_degree", "postgraduate", "phd"}


def with_implied(p: Profile) -> Profile:
    """Adds what the stated facts already settle, so nobody is asked twice. Never changes a stated fact."""
    known = p.model_dump(exclude_none=True)
    more: dict = {}
    if known.get("pays_income_tax") is False:
        more["pays_tax_self"] = False
    if known.get("pays_tax_self"):
        more["pays_income_tax"] = True
    if known.get("land_acquired") == "before_feb_2019":
        more["in_land_records_aug_2019"] = True
    elif known.get("land_acquired") in ("bought_later", "inherited_later"):
        more["in_land_records_aug_2019"] = False
    if known.get("landless") and not known.get("farms_land"):
        more["land_acres"] = 0
    if known.get("own_annual_income"):
        more["unemployed"] = False
    if known.get("farms_land") and known.get("land_acres"):
        more["farm_worker_type"] = "small_farmer"  # the land limit is then checked by its own rule
    if known.get("course") in ("postgraduate", "phd"):
        more["first_higher_course"] = False
    if (known.get("course") in _AFTER_SCHOOL or known.get("first_higher_course")) and known.get("institution") == "government":
        more["recognised_tn_college"] = True
    if known.get("family_government_job"):
        more["family_government_or_elected"] = True
    elif known.get("family_government_job") is False and known.get("family_public_office") is False and known.get("family_monthly_pension") == 0:
        more["family_government_or_elected"] = False
    return Profile(**{**more, **known})
