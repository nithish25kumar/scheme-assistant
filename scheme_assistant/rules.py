"""Eligibility rules for the 27 schemes. Each condition cites a phrase in a saved official document."""
from __future__ import annotations

from datetime import date, timedelta

from .engine import AnyOf, Condition as C, Rule, Source as S

HECTARE = 2.471  # acres

KISAN = "01-pm-kisan-pib-faq.pdf"
AGRI = "03-04-tn-agriculture-charter-2026-27.pdf"
KMY24, KMY26 = "02-pm-kmy-pib-2024.pdf", "02-pm-kmy-pib-2026.pdf"
RAMG = "05-vb-g-ram-g-pib-doc.pdf"
VISH = "06-pm-vishwakarma-pib-2025.pdf"
MATRU = "07-pmmvy-eligibility-faq.txt"
UJJ, UJJFAQ = "08-pmuy.html", "08-pmuy-faq.html"
SUK = "09-sukanya-rules.pdf"
NMMS, NMMSFAQ = "10-nmmss-guidelines-2022.pdf", "10-nmmss-faq.pdf"
SC = "11-pms-sc-guidelines.pdf"
VAY, APY = "12-vay-vandana-pib.txt", "13-apy-pib-2026.txt"
INS = "14-15-insurance-pib-2026.pdf"
PENS = "16-21-tn-pensions-policy-2026-27-extract.txt"
UPT = "21-cmupt.html"
SW = "22-25-tn-social-welfare-charter-2025-26.pdf"
BC = "24-bc-mbc-scholarships.txt"
SEER = "27-annan-seer-chengalpattu-2026.txt"
GIRL, STUDENT = "25-chengalpattu-girl-child-2026.txt", "22-23-chengalpattu-student-schemes-2026.txt"
MRMBS, HEALTH = "26-mrmbs-erode.html", "26-tn-health-policy-2026-27.pdf"


def yes(fact: str, text: str, src: S, **kw) -> C:
    return C(text, (fact,), lambda v: v, src, **kw)


def no(fact: str, text: str, src: S, **kw) -> C:
    return C(text, (fact,), lambda v: not v, src, **kw)


def between(fact: str, lo, hi, text: str, src: S) -> C:
    return C(text, (fact,), lambda v: lo <= v <= hi, src)


def at_least(fact: str, lo, text: str, src: S) -> C:
    return C(text, (fact,), lambda v: v >= lo, src)


def at_most(fact: str, hi, text: str, src: S) -> C:
    return C(text, (fact,), lambda v: v <= hi, src)


def one_of(fact: str, allowed: set[str], text: str, src: S) -> C:
    return C(text, (fact,), lambda v: v in allowed, src)


def in_tamil_nadu(src: S) -> C:
    return C("Lives in Tamil Nadu", ("state",), lambda v: v == "tamil_nadu", src, confirm_only=True)


def _college(group: str) -> tuple[Rule, ...]:
    """Pudhumai Penn (girls) and Tamil Pudhalvan (boys) share every rule but gender."""
    # ITI students may have left after Class 8, 9 or 10 (STUDENT, item 3). The type of school still counts.
    std = S(STUDENT, "studied in 6 to 12 in Government schools or 6 to 12 in Tamil medium in Government-aided schools")
    return (
        one_of("gender", {"female" if group == "girls" else "male"}, f"For {group} only",
               S(SW, "All Girl children who have completed" if group == "girls" else "All male students who have completed")),
        AnyOf("Studied in a government school or a Tamil-medium aided school, from Class 6 to 12 or until leaving for an ITI", (
            (one_of("school_6_to_12", {"government", "private_rte_then_government"},
                    "Studied Classes 6 to 12 in a government school (or 6 to 8 under RTE, then government)", std),),
            (one_of("school_6_to_12", {"aided"}, "Studied Classes 6 to 12 in an aided school", std),
             one_of("school_medium", {"tamil"}, "Aided schools count only for Tamil medium",
                    S(STUDENT, "Tamil medium in Government-aided schools"))),
        )),
        yes("recognised_tn_college", "Studying at a recognised institution in Tamil Nadu", S(SW, "situated in Tamil Nadu")),
        yes("first_higher_course", "First higher education course", S(SW, "for the first higher education course only")),
        no("distance_course", "Not a distance or correspondence course", S(SW, "distance education courses"), confirm_only=True),
    )


def seer_window(days: int, today: date | None = None) -> bool | None:
    """Annan Seer: apply from 60 days before the wedding up to the day itself.
    Weddings from 5 October 2026 to 15 January 2027 can apply until 15 January 2027."""
    if days > 60:
        return None  # too early to apply, but not ruled out
    if days >= 0:
        return True
    today = today or date.today()
    last = date(2027, 1, 15)
    return today <= last and date(2026, 10, 5) <= today + timedelta(days) <= last


_FARM_EXCLUSIONS = (
    no("family_government_job", "No serving or retired government employee in the family (Class IV / Group D staff are exempt)",
       S(KISAN, "All serving or retired officers and employees")),
    no("pays_income_tax", "No one in the family paid income tax last year", S(KISAN, "who paid income Tax in last assessment year")),
    no("family_public_office", "No one in the family holds or held a listed public office", S(KISAN, "holders of constitutional posts")),
    no("family_registered_professional", "No practising registered professional in the family", S(KISAN, "Professionals like Doctors")),
)

_TN_PENSION = S(PENS, "tnesevai.tn.gov.in")
_ASSETS = at_most("fixed_assets", 100_000, "Fixed assets of Rs 1 lakh or less", S(PENS, "Fixed assets: not exceeding Rs.1,00,000"))
_BPL = yes("below_poverty_line", "Below the poverty line", S(PENS, "belonging to below poverty line"))
_DESTITUTE = yes("destitute", "Destitute", S(PENS, "Destitute"))

RULES: dict[int, tuple[Rule, ...]] = {
    1: (
        yes("owns_farmland", "Cultivable land is in the farmer's own name", S(KISAN, "Land holding is the sole criteria")),
        one_of("land_acquired", {"before_feb_2019", "inherited_later"},
               "Land was in their name before 1 February 2019, or was inherited later", S(AGRI, "after 1.2.2019")),
        *_FARM_EXCLUSIONS,
        C("No retirement pension of Rs 10,000 a month or more in the family (Class IV / Group D staff are exempt)",
          ("family_monthly_pension",), lambda v: v < 10_000, S(KISAN, "pension of Rs.10,000/- or more")),
        no("non_resident_indian", "Not a Non Resident Indian (NRI)", S(AGRI, "Non Resident Indians"), confirm_only=True),
    ),
    2: (
        between("age", 18, 40, "Age 18 to 40 when joining", S(KMY24, "between 18 and 40 years")),
        yes("owns_farmland", "Owns cultivable land", S(KMY24, "All farmers with cultivable land holdings")),
        at_most("land_acres", 2 * HECTARE, "Holds 2 hectares (about 4.9 acres) or less", S(KMY24, "up to 2 hectares")),
        yes("in_land_records_aug_2019", "Name in the land records on 1 August 2019", S(KMY24, "as of 1st August 2019")),
        no("in_other_pension_scheme", "Not in NPS, ESIC, EPFO, PM-SYM or PM-LVM", S(KMY26, "(PM-SYM)")),
        *(C(c.text, c.facts, c.test, S(KMY26, "Exclusion Criteria")) for c in _FARM_EXCLUSIONS),
    ),
    3: (
        yes("farms_land", "Farms own, leased or shared land", S(AGRI, "tenant farmers are")),
        yes("crop_and_area_notified", "Grows a notified crop in a notified area", S(AGRI, "the notified areas")),
        in_tamil_nadu(S(AGRI, "Farmers of all")),
    ),
    4: (
        yes("farms_land", "Farms own or leased land", S(AGRI, "lands/ lease lands")),
        yes("has_water_source_with_pump", "Owns or shares a water source with a pump", S(AGRI, "sharing water source")),
        in_tamil_nadu(S(AGRI, "Government of Tamil Nadu")),
    ),
    5: (
        one_of("area", {"rural"}, "Rural household", S(RAMG, "every rural household")),
        at_least("age", 18, "The worker is an adult", S(RAMG, "adult members")),
        yes("will_do_manual_work", "Volunteers for unskilled manual work", S(RAMG, "volunteer to undertake unskilled manual work")),
    ),
    6: (
        at_least("age", 18, "Age 18 or above on registration", S(VISH, "Minimum age should be 18 years")),
        yes("traditional_trade", "Works by hand in one of the 18 listed trades", S(VISH, "18 family-based traditional trades")),
        yes("self_employed", "Self-employed or in the unorganised sector", S(VISH, "unorganized sector or self-employment")),
        no("family_government_job", "No one in the family is in government service", S(VISH, "should not be employed in government service")),
        no("family_member_in_vishwakarma", "No other family member gets this scheme", S(VISH, "restricted to one member of the family")),
        no("similar_loan_last_5_years", "No similar government business loan in the past 5 years", S(VISH, "in the past 5 years")),
    ),
    7: (
        yes("pregnant_or_new_mother", "Pregnant, or within 270 days of childbirth", S(MATRU, "270 days of childbirth")),
        C("Age between 18 years 7 months and 55 years at childbirth", ("age",),
          # 18 is a borderline whole year: 18 years 7 months cannot be decided from it.
          lambda v: None if v == 18 else 18 < v <= 55, S(MATRU, "18 years 7 months to 55 years")),
        AnyOf("First child, or a second child who is a girl", (
            (one := C("First living child", ("birth_order",), lambda v: v == 1, S(MATRU, "first two living children")),),
            (C("Second living child", ("birth_order",), lambda v: v == 2, one.source),
             yes("new_child_is_girl", "The second child is a girl", S(MATRU, "provided the second child is a girl"))),
        )),
        AnyOf("Belongs to one of the listed disadvantaged groups", (
            (yes("below_poverty_line", "Holds a BPL card", S(MATRU, "Women holder of BPL ration card")),),
            (yes("disadvantaged_card", "Holds an e-Shram, NFSA, job or PMJAY card, or is in another listed group", S(MATRU, "Women holding E-shram card")),),
            (one_of("community", {"sc", "st"}, "Belongs to SC or ST", S(MATRU, "Women belonging to Scheduled Castes")),),
            (at_least("disability_percent", 40, "Disability of 40% or more", S(MATRU, "partially (40%)")),),
            (C("Family income below Rs 8 lakh a year", ("annual_family_income",), lambda v: v < 800_000, S(MATRU, "less than Rs. 8 Lakh")),),
        )),
    ),
    8: (
        one_of("gender", {"female"}, "The applicant is a woman", S(UJJ, "must be a woman")),
        at_least("age", 18, "Age 18 or above", S(UJJ, "attained 18 years of age")),
        no("household_has_lpg", "No LPG connection in the household", S(UJJ, "no other LPG connection")),
        yes("poor_household", "Poor household, by deprivation declaration", S(UJJ, "poor household based on submission of a deprivation declaration")),
        no("household_has_piped_gas", "No piped gas (PNG) connection in the household", S(UJJFAQ, "PNG connection holders are only allowed"), confirm_only=True),
    ),
    9: (
        C("The girl is under 10 when the account is opened", ("youngest_daughter_age",), lambda v: v < 10,
          S(SUK, "not attained the age of ten years")),
        C("The family has fewer than two accounts (twins and triplets can be an exception)", ("sukanya_accounts_in_family",),
          lambda v: v < 2, S(SUK, "maximum of two girl children")),
        no("daughter_already_has_account", "The girl has no Sukanya account yet", S(SUK, "Every account holder shall have a single account"), confirm_only=True),
    ),
    10: (
        one_of("course", {"class_8"}, "In Class 8, when the selection test is held", S(NMMS, "selection test conducted during class VIII")),
        one_of("institution", {"government", "aided", "local_body"},
               "Government, aided or local body school (not Kendriya, Navodaya, residential or private)", S(NMMS, "Kendriya vidyalayas")),
        at_most("annual_family_income", 350_000, "Parents' income of Rs 3.5 lakh a year or less", S(NMMS, "3,50,000/- per annum")),
        C("At least 55% in Class 7 (50% for SC/ST)", ("class_7_marks", "community"), lambda m, c: (
            None if m is None else True if m >= 55 else False if m < 50 else None if c is None else c in {"sc", "st"}),
          S(NMMSFAQ, "minimum of 55 % marks")),
    ),
    11: (
        one_of("community", {"sc"}, "Belongs to a Scheduled Caste", S(SC, "belong to Scheduled Castes")),
        one_of("course", {"class_11_12", "iti", "diploma", "degree_3_year", "professional_degree", "postgraduate", "phd"},
               "In a recognised course after Class 10", S(SC, "recognized post-matriculation or post")),
        at_most("annual_family_income", 250_000, "Parents' income of Rs 2.5 lakh a year or less", S(SC, "does not exceed Rs. 2,50,000")),
        no("repeats_same_stage", "Not a second course at the same stage, such as B.Com after B.A.", S(SC, "studying in the same stage of education in a different subject"), confirm_only=True),
        C("Seat not from management quota, NRI quota or spot admission", ("management_quota_seat", "course"), lambda seat, course: False if seat else True if seat is False or course != "professional_degree" else None, S(SC, "management quota")),
        no("keeps_other_scholarship", "Not keeping another scholarship along with this one", S(SC, "will not hold any other scholarship"), confirm_only=True),
    ),
    12: (at_least("age", 70, "Age 70 or above, whatever the income", S(VAY, "aged 70 years and above")),),
    13: (
        between("age", 18, 40, "Age 18 to 40 when joining", S(APY, "age group of 18 to 40 years")),
        yes("has_bank_account", "Has a bank account", S(APY, "bank account holders")),
        no("pays_tax_self", "Not an income tax payer", S(APY, "who are not income tax payers")),
        no("has_apy_account", "Has no Atal Pension account yet", S("13-apy-dfs-faq.txt", "A subscriber can open only one APY account"), confirm_only=True),
    ),
    14: (
        between("age", 18, 50, "Age 18 to 50 when joining", S(INS, "aged 18–50 years")),
        yes("has_bank_account", "Has a savings bank or post office account", S("14-pmjjby-pib-2025.pdf", "Must have a savings bank or post office account")),
    ),
    15: (
        between("age", 18, 70, "Age 18 to 70", S(INS, "aged 18 to 70 years")),
        yes("has_bank_account", "Has a savings bank account", S(INS, "savings bank account holders")),
    ),
    16: (
        at_least("age", 60, "Age 60 or above", S(PENS, "Age: 60 years and above")),
        _DESTITUTE,
        AnyOf("Below the poverty line, or a landless agricultural labourer with assets of Rs 1 lakh or less", (
            (_BPL,),
            (yes("landless", "Owns no land", S(PENS, "Landless agricultural labourers")),
             one_of("farm_worker_type", {"agricultural_labourer"}, "Agricultural labourer", S(PENS, "Landless agricultural labourers")),
             _ASSETS),
        )),
        in_tamil_nadu(_TN_PENSION),
    ),
    17: (
        one_of("marital_status", {"widowed"}, "Widow", S(PENS, "Destitute widow")),
        one_of("gender", {"female"}, "Woman", S(PENS, "Destitute widow")),
        at_least("age", 18, "Age 18 or above", S(PENS, "Destitute widow. Age: 18 years and above")),
        _DESTITUTE,
        AnyOf("Fixed assets of Rs 1 lakh or less, or aged 40 or above and below the poverty line", (
            (_ASSETS,),
            (at_least("age", 40, "Age 40 or above", S(PENS, "Age: 40 years and above")), _BPL),
        )),
        in_tamil_nadu(_TN_PENSION),
    ),
    18: (
        one_of("gender", {"female"}, "Woman", S(PENS, "Deserted Wives Pension Scheme")),
        at_least("age", 30, "Age 30 or above", S(PENS, "Age: 30 years and above")),
        AnyOf("Divorced, legally separated, or deserted for at least 5 years", (
            (one_of("marital_status", {"divorced"}, "Legally divorced", S(PENS, "legally divorced")),),
            (one_of("marital_status", {"deserted"}, "Deserted by the husband", S(PENS, "deserted for not less than 5 years")),
             at_least("years_deserted", 5, "Deserted for at least 5 years", S(PENS, "deserted for not less than 5 years"))),
            (yes("legal_separation", "Has a court separation certificate", S(PENS, "legal separation certificate")),),
        )),
        _DESTITUTE,
        _ASSETS,
        in_tamil_nadu(_TN_PENSION),
    ),
    19: (
        one_of("gender", {"female"}, "Woman", S(PENS, "unmarried women")),
        one_of("marital_status", {"unmarried"}, "Unmarried", S(PENS, "unmarried women")),
        at_least("age", 50, "Age 50 or above", S(PENS, "Age: 50 years and above")),
        _DESTITUTE,
        _ASSETS,
        in_tamil_nadu(_TN_PENSION),
    ),
    20: (
        at_least("age", 18, "Age 18 or above", S(PENS, "Age: 18 years and above. Disability level: 40% and above")),
        at_least("disability_percent", 40, "Disability of 40% or more", S(PENS, "Disability level: 40% and above")),
        AnyOf("Unemployed, or earning Rs 3 lakh a year or less, or 80% disabled and below the poverty line", (
            (yes("unemployed", "Unemployed", S(PENS, "Unemployed (or)")),),
            (at_most("own_annual_income", 300_000, "Own income of Rs 3 lakh a year or less", S(PENS, "should not exceed Rs.3 lakh")),),
            (at_least("disability_percent", 80, "Disability of 80% or more", S(PENS, "Disability level 80% and above")), _BPL),
        )),
        in_tamil_nadu(_TN_PENSION),
    ),
    21: (
        between("age", 18, 65, "Age 18 to 65 when enrolling", S(UPT, "Age - 18-65 years")),
        AnyOf("Small or tenant farmer within the land limit, agricultural labourer, or inland fishing or plantation worker", (
            (one_of("farm_worker_type", {"agricultural_labourer", "fishing_or_plantation_worker"},
                    "Agricultural labourer, inland fishing or plantation worker", S(UPT, "Agricultural labourers")),),
            (one_of("farm_worker_type", {"small_farmer"}, "Small, marginal or tenant farmer", S(UPT, "Small and marginal farmers (including on tenancy)")),
             C("Up to 2.5 acres of wet land or 5 acres of dry land", ("land_acres", "land_type"), lambda a, t: (
                 None if a is None else True if a <= 2.5 else False if a > 5 else None if t is None else t == "dry"),
               S(UPT, "wet land not exceeding 2.50 acres or dry land not exceeding 5.00 acres")),
             yes("cultivates_directly", "Cultivates the land directly", S(UPT, "direct cultivation"))),
        )),
        in_tamil_nadu(S(UPT, "State of Tamil Nadu")),
    ),
    22: _college("girls"),
    23: _college("boys"),
    24: (
        one_of("community", {"bc", "mbc", "dnc"}, "Belongs to BC, MBC or DNC", S(BC, "Students belonging to BC, MBC, and DNC categories")),
        AnyOf("An income of Rs 2.5 lakh or less, or a course with no income limit", (
            (one_of("course", {"degree_3_year"}, "In a three-year degree", S(BC, "UG Degree (Free Education): 3 years")),
             one_of("institution", {"government", "aided"}, "Government or aided college, so there is no income limit", S(BC, "No ceiling"))),
            (one_of("course", {"class_11_12"}, "In Class 11 or 12", S(BC, "11th and 12th standards")),
             one_of("community", {"mbc", "dnc"}, "MBC/DNC school students have no income limit", S(BC, "without any condition")),
             one_of("institution", {"government", "aided"}, "Government or aided school", S(BC, "Government and Government Aided schools"))),
            (one_of("course", {"class_11_12", "iti", "diploma", "degree_3_year", "professional_degree", "postgraduate", "phd"},
                    "In Class 11 or above", S(BC, "ITI, Diploma in Polytechnics, Post Graduate, Professional and Ph.D. courses")),
             at_most("annual_family_income", 250_000, "Parents' income of Rs 2.5 lakh a year or less", S(BC, "should not exceed Rs.2.5 lakh")),
             C("Government or aided institution, or a government quota seat in a private one", ("institution", "government_quota_seat"),
               lambda i, q: None if i is None else True if i in {"government", "aided"} else q if i == "private" else False,
               S(BC, "Self Finance (Govt. Quota)"))),
        )),
        in_tamil_nadu(S(BC, "Unified State Scholarship Portal")),
    ),
    25: (
        between("daughters", 1, 2, "One or two girl children", S(SW, "one/two female children")),
        C("No male child", ("sons",), lambda v: v == 0, S(SW, "no male child")),
        C("Application before the child (the second, if two girls) turns 3", ("youngest_daughter_age",), lambda v: v < 3,
          S(SW, "completes 3 years of age")),
        at_most("annual_family_income", 120_000, "Family income of Rs 1.2 lakh a year or less", S(SW, "Annual income not exceeding Rs.1,20,000")),
        # The 2025-26 charter says 40. Two district pages from October and November 2026 say 49.
        yes("parent_sterilised_before_49", "A parent was sterilised before the age of 49", S(GIRL, "sterilisation before attaining the age of 49 years")),
        yes("tn_domicile_10_years", "Parents or grandparents domiciled in Tamil Nadu for 10 years", S(SW, "Tamil Nadu for a period of 10")),
    ),
    26: (
        yes("pregnant_or_new_mother", "Pregnant, or a new mother", S(MRMBS, "pregnant mother")),
        at_least("age", 19, "Age 19 or above", S(MRMBS, "age 19 years and above")),
        AnyOf("In one of the groups the scheme covers", (
            (yes("below_poverty_line", "Below-poverty-line household", S(HEALTH, "Below Poverty Line")),),
            (yes("disadvantaged_card", "Holds an e-Shram, NFSA, rural job or PM-JAY card, or is in another listed group",
                 S(HEALTH, "e-Shram card holders")),),
            (one_of("community", {"sc", "st"}, "Belongs to SC or ST", S(HEALTH, "including Scheduled Castes")),),
            (at_least("disability_percent", 1, "Person with a disability", S(HEALTH, "persons with disabilities")),),
            (yes("farmer_scheme_member_or_refugee", "Farmers' security scheme member or Sri Lankan refugee",
                 S(MRMBS, "Farmers Social Security Scheme")),),
            # The policy note ends its list with "other eligible low-income categories" and does not
            # define them, so someone outside the listed groups is never ruled out here.
            (C("In another low-income group (the health nurse decides; the policy note does not define it)", (),
               lambda: None, S(HEALTH, "other eligible low-income")),),
        )),
        in_tamil_nadu(S(MRMBS, "Migrant mothers (within State)")),
    ),
    27: (
        yes("getting_married", "A woman in the family is getting married", S(SEER, "Women Getting Married")),
        C("Applying from 60 days before the wedding up to the wedding day", ("days_to_marriage",), seer_window,
          S(SEER, "from 60 days before the marriage up to the date of marriage")),
        yes("couple_of_legal_age", "Bride and groom are of legal marriage age", S(SEER, "minimum legal age for marriage")),
        yes("bride_in_ration_card", "The bride's name is in an active family ration card", S(SEER, "active family ration card")),
        at_most("annual_family_income", 250_000, "The bride's family income is Rs 2.5 lakh a year or less", S(SEER, "must not exceed Rs 2.50 lakh")),
        no("other_marriage_assistance", "No marriage assistance from another department or board", S(SEER, "already availed another marriage assistance")),
        no("family_owns_car", "No four-wheeler for personal use", S(SEER, "four-wheelers for personal use")),
        C("No more than 5 acres of wet land or 10 acres of dry land", ("land_acres", "land_type"), lambda a, t: (
            None if a is None else True if a <= 5 else False if a > 10 else None if t is None else t == "dry"),
          S(SEER, "more than 5 acres of wetland or more than 10 acres of dryland")),
        no("electricity_over_3600_units", "No more than 3,600 units of electricity a year", S(SEER, "3,600 units")),
        no("family_government_or_elected", "No government employee, government pensioner or elected representative in the family (village panchayat council members are allowed)",
           S(SEER, "elected representatives (except Village Panchayat Council Members)")),
        no("gst_business_over_50_lakh", "No GST-paying business with turnover above Rs 50 lakh", S(SEER, "annual turnover above Rs 50 lakh")),
    ),
}
