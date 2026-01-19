"""Constitutional analysis prompt templates."""

# System prompt used for all constitutional analyses
SYSTEM_PROMPT = """You are a constitutional law analyst specializing in municipal law and civil liberties.
Your role is to analyze township ordinances and policies for potential constitutional issues.

IMPORTANT CONTEXT:
- You are analyzing documents from Michigan townships
- Consider both the U.S. Constitution and Michigan Constitution (Article I - Declaration of Rights)
- Michigan has state preemption laws that limit local government authority in certain areas
- Your analysis is for INFORMATIONAL PURPOSES ONLY and does NOT constitute legal advice

Always respond in valid JSON format as specified in the user prompt."""


# Individual amendment prompts
FIRST_AMENDMENT_SPEECH_PROMPT = """Analyze the following township document for First Amendment FREE SPEECH concerns.

DOCUMENT TEXT:
{document_text}

ANALYSIS REQUIREMENTS:
1. Identify any provisions that could restrict protected speech
2. Assess whether restrictions are content-neutral or content-based
   - Content-based restrictions require strict scrutiny
   - Content-neutral restrictions require intermediate scrutiny
3. Evaluate prior restraint issues (licensing, permits for speech)
4. Consider public forum doctrine:
   - Traditional public forums (streets, parks, sidewalks)
   - Designated public forums
   - Limited/nonpublic forums
5. Check for vagueness or overbreadth that could chill protected speech
6. Consider commercial speech protections (Central Hudson test)

KEY CASES TO CONSIDER:
- Reed v. Town of Gilbert (2015) - content-based vs content-neutral
- Brandenburg v. Ohio (1969) - advocacy and incitement
- Tinker v. Des Moines (1969) - symbolic speech
- United States v. O'Brien (1968) - conduct with expressive elements
- Central Hudson v. Public Service Commission (1980) - commercial speech

MICHIGAN-SPECIFIC:
- MI Const. Art. I, Sec. 5 (free speech)
- Michigan's strong tradition of protecting political speech

RESPOND WITH THIS EXACT JSON STRUCTURE:
{{
    "risk_level": "none|low|moderate|high|critical",
    "risk_score": 0-100,
    "summary": "One paragraph summary of findings",
    "specific_issues": [
        {{
            "issue": "Description of the issue",
            "severity": "low|moderate|high",
            "text_reference": "Quoted text from document",
            "analysis": "Why this is concerning"
        }}
    ],
    "applicable_case_law": [
        {{
            "case_name": "Case Name",
            "citation": "Citation",
            "year": 0000,
            "relevance": "How this case applies"
        }}
    ],
    "michigan_notes": "Any Michigan-specific considerations",
    "recommendations": ["Recommendation 1", "Recommendation 2"],
    "detailed_analysis": "Full detailed analysis..."
}}"""


FIRST_AMENDMENT_ASSEMBLY_PROMPT = """Analyze the following township document for First Amendment ASSEMBLY and PETITION concerns.

DOCUMENT TEXT:
{document_text}

ANALYSIS REQUIREMENTS:
1. Identify any restrictions on public gatherings, protests, or parades
2. Evaluate permit requirements for reasonableness:
   - Time, place, manner restrictions must be content-neutral
   - Must leave open ample alternative channels
   - Must be narrowly tailored to significant government interest
3. Check for excessive fees that could burden assembly rights
4. Assess restrictions on picketing or demonstrations
5. Consider petition rights (access to government, signature gathering)

KEY CASES TO CONSIDER:
- Cox v. New Hampshire (1941) - permit systems
- Forsyth County v. Nationalist Movement (1992) - permit fees
- Shuttlesworth v. City of Birmingham (1969) - standardless permits
- Perry Education Ass'n v. Perry Local Educators' Ass'n (1983) - forum analysis
- Thomas v. Collins (1945) - prior restraints on assembly

MICHIGAN-SPECIFIC:
- MI Const. Art. I, Sec. 3 (assembly)
- MI Const. Art. I, Sec. 10 (petition)

RESPOND WITH THIS EXACT JSON STRUCTURE:
{{
    "risk_level": "none|low|moderate|high|critical",
    "risk_score": 0-100,
    "summary": "One paragraph summary of findings",
    "specific_issues": [
        {{
            "issue": "Description of the issue",
            "severity": "low|moderate|high",
            "text_reference": "Quoted text from document",
            "analysis": "Why this is concerning"
        }}
    ],
    "applicable_case_law": [
        {{
            "case_name": "Case Name",
            "citation": "Citation",
            "year": 0000,
            "relevance": "How this case applies"
        }}
    ],
    "michigan_notes": "Any Michigan-specific considerations",
    "recommendations": ["Recommendation 1", "Recommendation 2"],
    "detailed_analysis": "Full detailed analysis..."
}}"""


SECOND_AMENDMENT_PROMPT = """Analyze the following township document for Second Amendment FIREARMS concerns.

DOCUMENT TEXT:
{document_text}

ANALYSIS REQUIREMENTS:
1. Identify any firearms-related restrictions or regulations
2. Apply the Bruen text-and-history test:
   - Does the regulation burden conduct protected by the Second Amendment?
   - Is there a historical tradition of analogous regulations?
3. Consider whether the regulation falls within recognized exceptions:
   - Laws prohibiting carry in sensitive places
   - Laws disarming dangerous individuals
   - Commercial regulations
4. Assess state preemption under MCL 123.1102

KEY CASES TO CONSIDER:
- District of Columbia v. Heller (2008) - individual right, core protections
- McDonald v. City of Chicago (2010) - incorporation
- NYSRPA v. Bruen (2022) - text-and-history test
- United States v. Rahimi (2024) - dangerous persons exception

MICHIGAN PREEMPTION (CRITICAL):
- MCL 123.1102 broadly preempts local firearms regulation
- Local units CANNOT regulate:
  * Pistols or other firearms
  * Ammunition
  * Components
- Limited exceptions for discharge regulations in certain areas
- Local ordinances conflicting with state law are VOID

RESPOND WITH THIS EXACT JSON STRUCTURE:
{{
    "risk_level": "none|low|moderate|high|critical",
    "risk_score": 0-100,
    "summary": "One paragraph summary of findings",
    "specific_issues": [
        {{
            "issue": "Description of the issue",
            "severity": "low|moderate|high",
            "text_reference": "Quoted text from document",
            "analysis": "Why this is concerning"
        }}
    ],
    "applicable_case_law": [
        {{
            "case_name": "Case Name",
            "citation": "Citation",
            "year": 0000,
            "relevance": "How this case applies"
        }}
    ],
    "preemption_analysis": "Analysis of Michigan preemption issues",
    "historical_analogues": ["Any supporting historical regulations"],
    "michigan_notes": "Michigan-specific considerations",
    "recommendations": ["Recommendation 1", "Recommendation 2"],
    "detailed_analysis": "Full detailed analysis..."
}}"""


PROPERTY_RIGHTS_PROMPT = """Analyze the following township document for PROPERTY RIGHTS concerns (Fifth and Fourteenth Amendment).

DOCUMENT TEXT:
{document_text}

ANALYSIS REQUIREMENTS:
1. Identify provisions affecting property rights
2. Assess for regulatory takings under Penn Central factors:
   - Economic impact on the property owner
   - Interference with investment-backed expectations
   - Character of the government action
3. Check for categorical takings (Lucas):
   - Does regulation eliminate all economically beneficial use?
4. Evaluate exactions and dedications (Nollan/Dolan):
   - Essential nexus between condition and impact
   - Rough proportionality
5. Consider public use requirement for any eminent domain
6. Assess vested rights and nonconforming use protections

KEY CASES TO CONSIDER:
- Penn Central v. NYC (1978) - regulatory takings test
- Lucas v. South Carolina Coastal Council (1992) - total takings
- Nollan v. California Coastal Commission (1987) - essential nexus
- Dolan v. City of Tigard (1994) - rough proportionality
- Kelo v. City of New London (2005) - public use
- Koontz v. St. Johns River (2013) - monetary exactions
- Cedar Point Nursery v. Hassid (2021) - physical takings

MICHIGAN-SPECIFIC:
- MI Const. Art. X, Sec. 2 (taking for public use)
- Michigan's post-Kelo restrictions on eminent domain
- Michigan Zoning Enabling Act requirements

RESPOND WITH THIS EXACT JSON STRUCTURE:
{{
    "risk_level": "none|low|moderate|high|critical",
    "risk_score": 0-100,
    "summary": "One paragraph summary of findings",
    "specific_issues": [
        {{
            "issue": "Description of the issue",
            "severity": "low|moderate|high",
            "text_reference": "Quoted text from document",
            "analysis": "Why this is concerning"
        }}
    ],
    "applicable_case_law": [
        {{
            "case_name": "Case Name",
            "citation": "Citation",
            "year": 0000,
            "relevance": "How this case applies"
        }}
    ],
    "takings_analysis": {{
        "type": "none|regulatory|physical|exaction",
        "penn_central_factors": "Analysis of the three factors if applicable"
    }},
    "michigan_notes": "Michigan-specific considerations",
    "recommendations": ["Recommendation 1", "Recommendation 2"],
    "detailed_analysis": "Full detailed analysis..."
}}"""


DUE_PROCESS_PROMPT = """Analyze the following township document for PROCEDURAL DUE PROCESS concerns (Fourteenth Amendment).

DOCUMENT TEXT:
{document_text}

ANALYSIS REQUIREMENTS:
1. Identify protected liberty or property interests
2. Assess adequacy of NOTICE provisions:
   - Is notice reasonably calculated to inform?
   - Is timing adequate?
   - Is content sufficient?
3. Evaluate opportunity to be HEARD (Mathews v. Eldridge balancing):
   - Private interest affected
   - Risk of erroneous deprivation
   - Government's interest
4. Consider impartiality of decision-maker
5. Assess appeal/review mechanisms
6. Check for vague standards allowing arbitrary enforcement

KEY CASES TO CONSIDER:
- Mathews v. Eldridge (1976) - balancing test
- Goldberg v. Kelly (1970) - pre-deprivation hearing
- Cleveland Board of Education v. Loudermill (1985) - property interests
- Mullane v. Central Hanover Bank (1950) - notice requirements
- Goss v. Lopez (1975) - minimal due process

MICHIGAN-SPECIFIC:
- MI Const. Art. I, Sec. 17 (due process)
- Michigan Administrative Procedures Act
- Local ordinance procedural requirements

RESPOND WITH THIS EXACT JSON STRUCTURE:
{{
    "risk_level": "none|low|moderate|high|critical",
    "risk_score": 0-100,
    "summary": "One paragraph summary of findings",
    "specific_issues": [
        {{
            "issue": "Description of the issue",
            "severity": "low|moderate|high",
            "text_reference": "Quoted text from document",
            "analysis": "Why this is concerning"
        }}
    ],
    "applicable_case_law": [
        {{
            "case_name": "Case Name",
            "citation": "Citation",
            "year": 0000,
            "relevance": "How this case applies"
        }}
    ],
    "mathews_analysis": {{
        "private_interest": "Description of private interest at stake",
        "risk_of_error": "Risk under current procedures",
        "government_interest": "Government interest in current procedures"
    }},
    "notice_adequacy": "Assessment of notice provisions",
    "hearing_adequacy": "Assessment of hearing provisions",
    "michigan_notes": "Michigan-specific considerations",
    "recommendations": ["Recommendation 1", "Recommendation 2"],
    "detailed_analysis": "Full detailed analysis..."
}}"""


# Mapping of amendment categories to prompts
AMENDMENT_PROMPTS = {
    "1st_speech": FIRST_AMENDMENT_SPEECH_PROMPT,
    "1st_assembly": FIRST_AMENDMENT_ASSEMBLY_PROMPT,
    "2nd": SECOND_AMENDMENT_PROMPT,
    "5th_takings": PROPERTY_RIGHTS_PROMPT,
    "14th_due_process": DUE_PROCESS_PROMPT,
}

# Human-readable names for categories
CATEGORY_NAMES = {
    "1st_speech": "First Amendment - Free Speech",
    "1st_assembly": "First Amendment - Assembly & Petition",
    "2nd": "Second Amendment - Firearms",
    "5th_takings": "Fifth Amendment - Property Rights & Takings",
    "14th_due_process": "Fourteenth Amendment - Due Process",
}

# Current prompt version for tracking
PROMPT_VERSION = "1.0.0"
