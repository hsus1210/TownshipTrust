"""Reference database of landmark constitutional cases."""

from typing import Optional

# Landmark cases organized by constitutional area
LANDMARK_CASES = {
    "first_amendment_speech": {
        "Brandenburg v. Ohio": {
            "citation": "395 U.S. 444 (1969)",
            "year": 1969,
            "court": "supreme_court",
            "holding": "Advocacy of illegal conduct is protected unless directed to and likely to incite imminent lawless action.",
            "keywords": ["incitement", "advocacy", "imminent lawless action"]
        },
        "Tinker v. Des Moines": {
            "citation": "393 U.S. 503 (1969)",
            "year": 1969,
            "court": "supreme_court",
            "holding": "Students retain First Amendment rights in schools; speech cannot be prohibited unless it materially disrupts education.",
            "keywords": ["symbolic speech", "schools", "armband", "disruption"]
        },
        "Reed v. Town of Gilbert": {
            "citation": "576 U.S. 155 (2015)",
            "year": 2015,
            "court": "supreme_court",
            "holding": "Content-based speech restrictions are subject to strict scrutiny. Sign code treating different signs differently based on content is content-based.",
            "keywords": ["content-based", "strict scrutiny", "signs", "content-neutral"]
        },
        "United States v. O'Brien": {
            "citation": "391 U.S. 367 (1968)",
            "year": 1968,
            "court": "supreme_court",
            "holding": "Intermediate scrutiny for regulations that incidentally burden speech when regulating non-speech conduct.",
            "keywords": ["symbolic conduct", "intermediate scrutiny", "draft card"]
        },
        "Central Hudson v. Public Service Commission": {
            "citation": "447 U.S. 557 (1980)",
            "year": 1980,
            "court": "supreme_court",
            "holding": "Four-part test for commercial speech: lawful activity, substantial government interest, directly advances interest, not more extensive than necessary.",
            "keywords": ["commercial speech", "advertising", "four-part test"]
        },
        "Ward v. Rock Against Racism": {
            "citation": "491 U.S. 781 (1989)",
            "year": 1989,
            "court": "supreme_court",
            "holding": "Time, place, manner restrictions valid if content-neutral, narrowly tailored, and leave open alternative channels.",
            "keywords": ["time place manner", "public forum", "sound amplification"]
        },
    },

    "first_amendment_assembly": {
        "Cox v. New Hampshire": {
            "citation": "312 U.S. 569 (1941)",
            "year": 1941,
            "court": "supreme_court",
            "holding": "Permit systems for parades are constitutional if they regulate time, place, manner without content discrimination.",
            "keywords": ["parade permit", "time place manner", "licensing"]
        },
        "Forsyth County v. Nationalist Movement": {
            "citation": "505 U.S. 123 (1992)",
            "year": 1992,
            "court": "supreme_court",
            "holding": "Variable permit fees based on anticipated crowd reaction are unconstitutional content-based restrictions.",
            "keywords": ["permit fees", "hostile audience", "content discrimination"]
        },
        "Shuttlesworth v. City of Birmingham": {
            "citation": "394 U.S. 147 (1969)",
            "year": 1969,
            "court": "supreme_court",
            "holding": "Permit ordinances with standardless discretion are unconstitutional prior restraints.",
            "keywords": ["prior restraint", "unfettered discretion", "permits"]
        },
        "Thomas v. Collins": {
            "citation": "323 U.S. 516 (1945)",
            "year": 1945,
            "court": "supreme_court",
            "holding": "Prior restraints on assembly and speech require compelling justification.",
            "keywords": ["prior restraint", "labor organizing", "registration"]
        },
    },

    "second_amendment": {
        "District of Columbia v. Heller": {
            "citation": "554 U.S. 570 (2008)",
            "year": 2008,
            "court": "supreme_court",
            "holding": "Second Amendment protects individual right to possess firearms for lawful purposes such as self-defense in the home.",
            "keywords": ["individual right", "self-defense", "handgun ban", "home"]
        },
        "McDonald v. City of Chicago": {
            "citation": "561 U.S. 742 (2010)",
            "year": 2010,
            "court": "supreme_court",
            "holding": "Second Amendment applies to states through Fourteenth Amendment incorporation.",
            "keywords": ["incorporation", "states", "fourteenth amendment"]
        },
        "New York State Rifle & Pistol Ass'n v. Bruen": {
            "citation": "597 U.S. 1 (2022)",
            "year": 2022,
            "court": "supreme_court",
            "holding": "Text-and-history test for Second Amendment. Government must show regulation is consistent with historical tradition of firearms regulation.",
            "keywords": ["text and history", "public carry", "may issue", "shall issue"]
        },
        "United States v. Rahimi": {
            "citation": "602 U.S. ___ (2024)",
            "year": 2024,
            "court": "supreme_court",
            "holding": "Applying Bruen, disarming individuals found by court to pose credible threat is consistent with historical tradition.",
            "keywords": ["dangerous persons", "domestic violence", "historical tradition"]
        },
    },

    "property_rights": {
        "Penn Central v. New York City": {
            "citation": "438 U.S. 104 (1978)",
            "year": 1978,
            "court": "supreme_court",
            "holding": "Three-factor test for regulatory takings: economic impact, interference with investment-backed expectations, character of government action.",
            "keywords": ["regulatory taking", "three factors", "landmark preservation"]
        },
        "Lucas v. South Carolina Coastal Council": {
            "citation": "505 U.S. 1003 (1992)",
            "year": 1992,
            "court": "supreme_court",
            "holding": "Regulation that deprives owner of all economically beneficial use is a taking unless justified by background principles of property law.",
            "keywords": ["total taking", "economically beneficial use", "categorical"]
        },
        "Nollan v. California Coastal Commission": {
            "citation": "483 U.S. 825 (1987)",
            "year": 1987,
            "court": "supreme_court",
            "holding": "Permit conditions must have essential nexus to legitimate state interest.",
            "keywords": ["essential nexus", "permit condition", "exaction", "easement"]
        },
        "Dolan v. City of Tigard": {
            "citation": "512 U.S. 374 (1994)",
            "year": 1994,
            "court": "supreme_court",
            "holding": "Permit conditions must be roughly proportional to impact of proposed development.",
            "keywords": ["rough proportionality", "dedication", "exaction"]
        },
        "Kelo v. City of New London": {
            "citation": "545 U.S. 469 (2005)",
            "year": 2005,
            "court": "supreme_court",
            "holding": "Economic development can constitute public use for eminent domain, but states can provide greater protection.",
            "keywords": ["public use", "eminent domain", "economic development"]
        },
        "Koontz v. St. Johns River": {
            "citation": "570 U.S. 595 (2013)",
            "year": 2013,
            "court": "supreme_court",
            "holding": "Nollan/Dolan applies to monetary exactions and when government denies permit.",
            "keywords": ["monetary exaction", "permit denial", "mitigation fees"]
        },
        "Cedar Point Nursery v. Hassid": {
            "citation": "594 U.S. 139 (2021)",
            "year": 2021,
            "court": "supreme_court",
            "holding": "Government-authorized physical invasion is per se taking regardless of duration or impact.",
            "keywords": ["physical taking", "access regulation", "per se"]
        },
    },

    "due_process": {
        "Mathews v. Eldridge": {
            "citation": "424 U.S. 319 (1976)",
            "year": 1976,
            "court": "supreme_court",
            "holding": "Three-factor balancing test for procedural due process: private interest, risk of error, government interest.",
            "keywords": ["balancing test", "procedural due process", "hearing", "disability"]
        },
        "Goldberg v. Kelly": {
            "citation": "397 U.S. 254 (1970)",
            "year": 1970,
            "court": "supreme_court",
            "holding": "Pre-termination hearing required before discontinuing welfare benefits.",
            "keywords": ["pre-deprivation hearing", "welfare", "property interest"]
        },
        "Cleveland Board of Education v. Loudermill": {
            "citation": "470 U.S. 532 (1985)",
            "year": 1985,
            "court": "supreme_court",
            "holding": "State cannot define away due process protections for property interests it creates.",
            "keywords": ["property interest", "employment", "bitter with the sweet"]
        },
        "Mullane v. Central Hanover Bank": {
            "citation": "339 U.S. 306 (1950)",
            "year": 1950,
            "court": "supreme_court",
            "holding": "Notice must be reasonably calculated to inform interested parties.",
            "keywords": ["notice", "reasonably calculated", "publication"]
        },
        "Goss v. Lopez": {
            "citation": "419 U.S. 565 (1975)",
            "year": 1975,
            "court": "supreme_court",
            "holding": "Even minimal deprivations require some form of hearing; student suspension requires notice and opportunity to respond.",
            "keywords": ["minimal due process", "student suspension", "notice"]
        },
    },
}


def get_case(case_name: str) -> Optional[dict]:
    """
    Look up a case by name.

    Args:
        case_name: Name of the case (e.g., "Heller" or "District of Columbia v. Heller")

    Returns:
        Case dict with citation, year, court, holding, keywords, or None if not found
    """
    case_name_lower = case_name.lower()

    for category, cases in LANDMARK_CASES.items():
        for name, data in cases.items():
            if case_name_lower in name.lower():
                return {"name": name, **data}

    return None


def get_cases_for_category(category: str) -> dict:
    """
    Get all cases for a constitutional category.

    Args:
        category: Category key (e.g., "second_amendment", "property_rights")

    Returns:
        Dict of cases for that category
    """
    return LANDMARK_CASES.get(category, {})


def validate_citation(case_name: str, citation: str) -> bool:
    """
    Validate that a citation matches our reference.

    Args:
        case_name: Name of the case
        citation: Citation to validate

    Returns:
        True if citation matches or case not in database, False if mismatch
    """
    case = get_case(case_name)
    if case is None:
        return True  # Can't validate unknown cases

    return case["citation"] == citation


def search_by_keyword(keyword: str) -> list:
    """
    Search for cases by keyword.

    Args:
        keyword: Keyword to search for

    Returns:
        List of matching cases
    """
    keyword_lower = keyword.lower()
    results = []

    for category, cases in LANDMARK_CASES.items():
        for name, data in cases.items():
            if keyword_lower in name.lower() or \
               keyword_lower in data.get("holding", "").lower() or \
               any(keyword_lower in kw for kw in data.get("keywords", [])):
                results.append({
                    "name": name,
                    "category": category,
                    **data
                })

    return results


# Michigan-specific legal references
MICHIGAN_REFERENCES = {
    "constitution": {
        "Art. I, Sec. 3": "Assembly - The people have the right peaceably to assemble",
        "Art. I, Sec. 5": "Free speech - Every person may freely speak, write, express and publish",
        "Art. I, Sec. 10": "Petition - The people have the right to petition for redress of grievances",
        "Art. I, Sec. 17": "Due process - No person shall be compelled to be a witness against himself",
        "Art. X, Sec. 2": "Eminent domain - Private property shall not be taken for public use without just compensation",
    },
    "statutes": {
        "MCL 123.1102": "Firearms preemption - Local units of government shall not regulate pistols or other firearms",
        "MCL 15.261-275": "Open Meetings Act - Requirements for public body meetings",
        "MCL 15.231-246": "Freedom of Information Act - Public records access",
    }
}
