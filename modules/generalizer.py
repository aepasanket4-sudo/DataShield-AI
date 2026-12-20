"""
Data generalization engine for DataShield AI.

Supports:
- Numeric age interval generalization with configurable bin width (default 10).
- Indian geographic hierarchy generalization: City -> State/UT -> Region,
  with normalization for case, whitespace, punctuation, and common aliases.
- Flexible, token-based column-name matching (e.g. `Customer_Age`, `age_years`,
  `city_name`, `Location`, `state_name`, `Province`) that rejects ambiguous
  or unrelated column names rather than guessing.
"""

import math
import re
import pandas as pd


_MISSING_TEXT_TOKENS = {"", "nan", "none", "null", "na", "n/a", "unknown"}

# Canonical Indian States & Union Territories -> Geographical Region
STATE_TO_REGION = {
    # South India
    "tamil nadu": "South India",
    "kerala": "South India",
    "karnataka": "South India",
    "andhra pradesh": "South India",
    "telangana": "South India",
    "puducherry": "South India",
    "lakshadweep": "South India",
    "andaman and nicobar islands": "South India",

    # West India
    "maharashtra": "West India",
    "gujarat": "West India",
    "goa": "West India",
    "rajasthan": "West India",
    "dadra and nagar haveli and daman and diu": "West India",

    # North India
    "delhi": "North India",
    "punjab": "North India",
    "haryana": "North India",
    "uttar pradesh": "North India",
    "himachal pradesh": "North India",
    "uttarakhand": "North India",
    "jammu and kashmir": "North India",
    "ladakh": "North India",
    "chandigarh": "North India",

    # Central India
    "madhya pradesh": "Central India",
    "chhattisgarh": "Central India",

    # East India
    "west bengal": "East India",
    "bihar": "East India",
    "jharkhand": "East India",
    "odisha": "East India",

    # North East India
    "assam": "North East India",
    "meghalaya": "North East India",
    "manipur": "North East India",
    "mizoram": "North East India",
    "nagaland": "North East India",
    "tripura": "North East India",
    "arunachal pradesh": "North East India",
    "sikkim": "North East India",
}

_CANONICAL_STATES = {
    key: key.title()
    .replace(" And ", " and ")
    for key in STATE_TO_REGION
}

# Common state spelling variations and legacy names -> canonical lowercase state key
STATE_ALIASES = {
    "orissa": "odisha",
    "uttaranchal": "uttarakhand",
    "pondicherry": "puducherry",
    "nct of delhi": "delhi",
    "new delhi": "delhi",
    "delhi ncr": "delhi",
    "j & k": "jammu and kashmir",
    "j&k": "jammu and kashmir",
    "jammu & kashmir": "jammu and kashmir",
    "andaman & nicobar": "andaman and nicobar islands",
    "andaman & nicobar islands": "andaman and nicobar islands",
    "daman and diu": "dadra and nagar haveli and daman and diu",
    "daman & diu": "dadra and nagar haveli and daman and diu",
    "dadra and nagar haveli": "dadra and nagar haveli and daman and diu",
    "dadra & nagar haveli": "dadra and nagar haveli and daman and diu",
    "tamilnadu": "tamil nadu",
    "uttarpradesh": "uttar pradesh",
    "madhyapradesh": "madhya pradesh",
    "andhrapradesh": "andhra pradesh",
    "westbengal": "west bengal",
    "himachalpradesh": "himachal pradesh",
    "arunachalpradesh": "arunachal pradesh",
    "tn": "tamil nadu",
    "mh": "maharashtra",
    "ka": "karnataka",
    "kl": "kerala",
    "ap": "andhra pradesh",
    "ts": "telangana",
    "gj": "gujarat",
    "rj": "rajasthan",
    "wb": "west bengal",
    "up": "uttar pradesh",
    "mp": "madhya pradesh",
}

# Structured State -> Cities mapping for maintainability, compiled into CITY_TO_STATE
_CITIES_BY_STATE = {
    "Tamil Nadu": [
        "chennai", "madras", "madurai", "coimbatore", "tiruchirappalli",
        "trichy", "salem", "tirunelveli", "erode", "vellore", "thoothukudi",
        "thanjavur", "hosur",
    ],
    "Kerala": [
        "kochi", "cochin", "thiruvananthapuram", "trivandrum", "kozhikode",
        "calicut", "thrissur", "kollam", "kannur", "kottayam",
    ],
    "Karnataka": [
        "bangalore", "bengaluru", "mysore", "mysuru", "mangalore", "mangaluru",
        "hubli", "hubballi", "dharwad", "belagavi", "belgaum", "kalaburagi",
        "udupi",
    ],
    "Andhra Pradesh": [
        "visakhapatnam", "vizag", "vijayawada", "guntur", "nellore",
        "tirupati", "kakinada", "rajahmundry", "amaravati", "kurnool",
    ],
    "Telangana": [
        "hyderabad", "warangal", "nizamabad", "karimnagar", "khammam",
        "secunderabad",
    ],
    "Maharashtra": [
        "mumbai", "bombay", "pune", "nagpur", "nashik", "thane",
        "navi mumbai", "aurangabad", "chhatrapati sambhajinagar", "solapur",
        "kolhapur", "amravati",
    ],
    "Gujarat": [
        "ahmedabad", "surat", "vadodara", "baroda", "rajkot", "bhavnagar",
        "jamnagar", "gandhinagar", "junagadh",
    ],
    "Goa": ["panaji", "panjim", "margao", "vasco da gama", "mapusa"],
    "Rajasthan": [
        "jaipur", "jodhpur", "udaipur", "kota", "bikaner", "ajmer",
        "alwar",
    ],
    "Delhi": ["delhi", "new delhi"],
    "Haryana": [
        "gurugram", "gurgaon", "faridabad", "panipat", "ambala", "karnal",
        "hisar", "rohtak",
    ],
    "Uttar Pradesh": [
        "noida", "greater noida", "ghaziabad", "lucknow", "kanpur",
        "varanasi", "banaras", "agra", "prayagraj", "allahabad", "meerut",
        "bareilly", "aligarh", "moradabad", "gorakhpur",
    ],
    "Punjab": ["amritsar", "ludhiana", "jalandhar", "patiala", "bathinda", "mohali"],
    "Chandigarh": ["chandigarh"],
    "Himachal Pradesh": ["shimla", "dharamshala", "manali", "solan"],
    "Uttarakhand": ["dehradun", "haridwar", "rishikesh", "haldwani", "nainital"],
    "Jammu and Kashmir": ["srinagar", "jammu", "anantnag"],
    "Ladakh": ["leh", "kargil"],
    "Madhya Pradesh": [
        "bhopal", "indore", "gwalior", "jabalpur", "ujjain", "sagar", "satna",
    ],
    "Chhattisgarh": ["raipur", "bilaspur", "bhilai", "durg", "korba"],
    "West Bengal": [
        "kolkata", "calcutta", "howrah", "siliguri", "durgapur", "asansol",
        "darjeeling",
    ],
    "Bihar": ["patna", "gaya", "bhagalpur", "muzaffarpur", "darbhanga"],
    "Jharkhand": ["ranchi", "jamshedpur", "dhanbad", "bokaro"],
    "Odisha": ["bhubaneswar", "cuttack", "rourkela", "puri", "sambalpur"],
    "Assam": ["guwahati", "silchar", "dibrugarh", "jorhat", "tezpur"],
    "Meghalaya": ["shillong", "tura"],
    "Manipur": ["imphal"],
    "Mizoram": ["aizawl"],
    "Nagaland": ["kohima", "dimapur"],
    "Tripura": ["agartala"],
    "Arunachal Pradesh": ["itanagar"],
    "Sikkim": ["gangtok"],
    "Puducherry": ["puducherry", "pondicherry", "karaikal"],
    "Andaman and Nicobar Islands": ["port blair"],
    "Lakshadweep": ["kavaratti"],
    "Dadra and Nagar Haveli and Daman and Diu": ["daman", "diu", "silvassa"],
}

CITY_TO_STATE = {
    city: state
    for state, cities in _CITIES_BY_STATE.items()
    for city in cities
}


def _normalize_geo_text(value):
    """Normalize geographic text (whitespace, case, trailing country/punctuation)."""
    text = str(value).strip()
    text = re.sub(r"\s+", " ", text)
    # Strip trailing ", India" if present
    text = re.sub(r",\s*india$", "", text, flags=re.IGNORECASE).strip()
    text = text.strip(".,;:- ")
    return text


def _is_missing_geo(value):
    if pd.isna(value):
        return True
    return _normalize_geo_text(value).lower() in _MISSING_TEXT_TOKENS


def generalize_age(value, interval=10):
    """Convert numeric age into an age range (e.g. `20-29`)."""
    if interval < 1:
        raise ValueError("Interval must be at least 1.")

    if pd.isna(value):
        return "Unknown"

    if isinstance(value, bool):
        return "Unknown"

    try:
        numeric = float(value)
        if not math.isfinite(numeric) or numeric < 0:
            return "Unknown"
        age = int(numeric)
        lower = (age // interval) * interval
        upper = lower + interval - 1
        return f"{lower}-{upper}"
    except (ValueError, TypeError, OverflowError):
        return "Unknown"


def generalize_city(value, level="state"):
    """
    Generalize an Indian city or state name to `exact`, `state`, or `region`.
    Unknown values map safely to `"Other"`; missing values map to `"Unknown"`.
    """
    if level not in ("exact", "state", "region"):
        raise ValueError("Level must be exact, state, or region.")

    if _is_missing_geo(value):
        return "Unknown"

    normalized = _normalize_geo_text(value)
    lower = normalized.lower()

    if level == "exact":
        return normalized

    # Resolve state from city dictionary, state aliases, or canonical state names
    if lower in CITY_TO_STATE:
        canonical_state = CITY_TO_STATE[lower]
    elif lower in STATE_ALIASES:
        canonical_state = _CANONICAL_STATES[STATE_ALIASES[lower]]
    elif lower in _CANONICAL_STATES:
        canonical_state = _CANONICAL_STATES[lower]
    else:
        return "Other"

    if level == "state":
        return canonical_state

    return STATE_TO_REGION.get(canonical_state.lower(), "Other")


def generalize_state(value, level="region"):
    """Generalize an Indian state/UT to `region` or canonical `state`/`exact`."""
    if level not in ("exact", "state", "region"):
        raise ValueError("Level must be exact, state, or region.")
    return generalize_city(value, level=level)


# ---------------------------------------------------------------------------
# Flexible Column-Name Identification
# ---------------------------------------------------------------------------

_AGE_EXACT_TOKENS = {"age"}
_AGE_QUALIFIERS = {
    "customer", "user", "person", "patient", "employee", "member",
    "applicant", "student", "client", "years", "yrs", "yr",
}
_AGE_DISQUALIFIERS = {"group", "range", "bucket", "bin", "bracket", "category", "limit", "min", "max"}

_CITY_EXACT_TOKENS = {"city", "town", "location"}
_CITY_QUALIFIERS = {"name", "customer", "user", "person", "home", "current", "residence"}

_STATE_EXACT_TOKENS = {"state", "province"}
_STATE_QUALIFIERS = {"name", "customer", "user", "home", "residence"}

_REGION_EXACT_TOKENS = {"region"}
_REGION_QUALIFIERS = {"name", "geo", "geographic", "geographical"}


def _tokenize_column(column_name):
    text = str(column_name).strip()
    # Preserve pure alphabetical words with alternating case (e.g. "aGe", "CiTy")
    if text.isalpha() and text.lower() in (_AGE_EXACT_TOKENS | _CITY_EXACT_TOKENS | _STATE_EXACT_TOKENS | _REGION_EXACT_TOKENS):
        return [text.lower()]
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    text = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", text)
    return [tok for tok in re.split(r"[^a-zA-Z0-9]+", text.lower()) if tok]


def classify_generalization_column(column_name):
    """
    Classify a column name for generalization support.

    Returns `(target_type, status)`:
    - `target_type`: `"age"`, `"city"`, `"state"`, `"region"`, or `None`
    - `status`: `"supported"`, `"ambiguous"`, or `"unsupported"`
    """
    tokens = _tokenize_column(column_name)
    if not tokens:
        return None, "unsupported"

    token_set = set(tokens)
    matches = []

    if (token_set & _AGE_EXACT_TOKENS) and not (token_set & _AGE_DISQUALIFIERS):
        other = token_set - _AGE_EXACT_TOKENS
        if not other or other.issubset(_AGE_QUALIFIERS):
            matches.append("age")

    if token_set & _CITY_EXACT_TOKENS:
        other = token_set - _CITY_EXACT_TOKENS
        if not other or other.issubset(_CITY_QUALIFIERS):
            matches.append("city")

    if token_set & _STATE_EXACT_TOKENS:
        other = token_set - _STATE_EXACT_TOKENS
        if not other or other.issubset(_STATE_QUALIFIERS):
            matches.append("state")

    if token_set & _REGION_EXACT_TOKENS:
        other = token_set - _REGION_EXACT_TOKENS
        if not other or other.issubset(_REGION_QUALIFIERS):
            matches.append("region")

    # Detect multi-concept ambiguity (e.g. "age_city", "city_state", "state_region")
    concept_hits = sum(
        1 for group in (
            _AGE_EXACT_TOKENS,
            _CITY_EXACT_TOKENS,
            _STATE_EXACT_TOKENS,
            _REGION_EXACT_TOKENS,
        )
        if token_set & group
    )
    if concept_hits > 1 or len(matches) > 1:
        return None, "ambiguous"

    if len(matches) == 1:
        return matches[0], "supported"

    return None, "unsupported"


def identify_generalization_column(column_name):
    """Return `"age"`, `"city"`, `"state"`, `"region"`, or `None` if unsupported/ambiguous."""
    target, status = classify_generalization_column(column_name)
    return target if status == "supported" else None


def get_generalization_support(columns):
    """
    Inspect `columns` and return a summary dict separating supported,
    ambiguous, and unsupported column names.
    """
    supported = {}
    ambiguous = []
    unsupported = []
    for col in columns:
        target, status = classify_generalization_column(col)
        if status == "supported":
            supported[col] = target
        elif status == "ambiguous":
            ambiguous.append(col)
        else:
            unsupported.append(col)
    return {
        "supported": supported,
        "ambiguous": ambiguous,
        "unsupported": unsupported,
    }


def apply_generalization(
    dataframe,
    columns,
    interval=10,
    city_level="state"
):
    """
    Generalize supported columns in a deep copy of `dataframe`, preserving
    original column names. Unsupported or ambiguous columns are left unchanged.
    """
    if dataframe is None or dataframe.empty:
        raise ValueError("Dataset cannot be empty.")

    if not columns:
        raise ValueError("Select at least one column.")

    if interval < 1:
        raise ValueError("Interval must be at least 1.")

    invalid_columns = [
        column for column in columns
        if column not in dataframe.columns
    ]

    if invalid_columns:
        raise ValueError("Selected columns do not exist.")

    if city_level not in ["exact", "state", "region"]:
        raise ValueError("Invalid city generalization level.")

    generalized_df = dataframe.copy(deep=True)

    for column in columns:
        target_type = identify_generalization_column(column)

        if target_type == "age":
            generalized_df[column] = generalized_df[column].apply(
                lambda value: generalize_age(value, interval)
            )

        elif target_type == "city":
            generalized_df[column] = generalized_df[column].apply(
                lambda value: generalize_city(value, city_level)
            )

        elif target_type == "state":
            state_target_level = "region" if city_level == "region" else (
                "exact" if city_level == "exact" else "state"
            )
            generalized_df[column] = generalized_df[column].apply(
                lambda value: generalize_state(value, state_target_level)
            )

        elif target_type == "region":
            generalized_df[column] = generalized_df[column].apply(
                lambda value: "Unknown" if _is_missing_geo(value) else _normalize_geo_text(value)
            )

    return generalized_df
