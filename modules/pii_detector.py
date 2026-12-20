import re
import pandas as pd


# Patterns for common identifiers
PATTERNS = {
    "Email": re.compile(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    ),
    "Indian Phone": re.compile(
        r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"
    ),
    "Aadhaar-like Number": re.compile(
        r"(?<!\d)(?:\d{4}[\s-]?){2}\d{4}(?!\d)"
    ),
    "PAN-like Number": re.compile(
        r"\b[A-Z]{5}\d{4}[A-Z]\b",
        re.IGNORECASE
    )
}


# Word/phrase column-name rules (token-matched, never raw substring matching)
COLUMN_HINTS = {
    "Name": [
        "name", "full name", "first name", "last name",
        "fullname", "firstname", "lastname",
        "customer name", "employee name", "user name", "person name",
    ],
    "Email": ["email", "email address", "e mail"],
    "Phone": ["phone", "phone number", "mobile", "mobile number", "mobile no", "contact number", "telephone", "tel"],
    "Aadhaar": ["aadhaar", "aadhar", "aadhaar number", "aadhar number", "aadhaar no", "aadhar no"],
    "PAN": ["pan", "pan number", "pan no", "pan card"],
    "Passport": ["passport", "passport number", "passport no"],
    "Address": ["address", "home address", "street", "street address", "residence"],
    "Date of Birth": ["dob", "date of birth", "birth date", "birthdate"],
    "Age": ["age"],
    "Location": ["city", "state", "district", "country", "pincode", "pin code", "zip", "zip code", "postal code"],
    "Sensitive Attribute": [
        "health", "medical", "diagnosis", "disease",
        "religion", "caste", "salary", "income", "gender", "sex",
    ],
}

# Non-personal qualifiers paired with "name" that are ordinary metadata columns
_NON_PERSON_NAME_QUALIFIERS = {
    "file", "folder", "dir", "directory", "path", "column", "col", "table",
    "product", "item", "brand", "company", "org", "organization", "project",
    "model", "device", "app", "service", "host", "domain", "server", "repo",
    "branch", "tag", "field", "sheet", "metric", "report", "city", "state",
    "country", "class", "module", "package", "event", "status", "type",
}

# Exact classification mappings for token/phrase rules
_DIRECT_PHRASES = (
    set(COLUMN_HINTS["Name"])
    | set(COLUMN_HINTS["Email"])
    | set(COLUMN_HINTS["Phone"])
    | set(COLUMN_HINTS["Aadhaar"])
    | set(COLUMN_HINTS["PAN"])
    | set(COLUMN_HINTS["Passport"])
    | set(COLUMN_HINTS["Address"])
)
_QUASI_PHRASES = (
    set(COLUMN_HINTS["Date of Birth"])
    | set(COLUMN_HINTS["Age"])
    | set(COLUMN_HINTS["Location"])
)
_SENSITIVE_PHRASES = set(COLUMN_HINTS["Sensitive Attribute"])

_OUTPUT_COLUMNS = [
    "Column",
    "Detected Type",
    "Classification",
    "Match Count",
    "Unique Matches",
    "Coverage (%)",
    "Detection Method",
    "Confidence",
    "Examples",
]


def _tokenize_column_name(column_name):
    """
    Split a column name into lowercase alphanumeric tokens, handling
    spaces, underscores, hyphens, dots, slashes, and camelCase boundaries.
    """
    text = str(column_name).strip()
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    text = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", text)
    tokens = [tok for tok in re.split(r"[^a-zA-Z0-9]+", text.lower()) if tok]
    return tokens, " ".join(tokens)


def _matches_phrase(tokens, joined, phrases):
    """
    Match whole tokens or contiguous whole-token phrases using word boundaries.
    Prevents substring false positives such as 'stage' matching 'age' or
    'company' matching 'pan'.
    """
    token_set = set(tokens)
    padded = f" {joined} "
    for phrase in phrases:
        if " " in phrase:
            if f" {phrase} " in padded:
                return True
        else:
            if phrase in token_set:
                return True
    return False


def _is_non_person_name(tokens):
    """Return True for metadata columns such as file_name or product_name."""
    if "name" not in tokens or len(tokens) < 2:
        return False
    other_tokens = set(tokens) - {"name"}
    return bool(other_tokens & _NON_PERSON_NAME_QUALIFIERS)


def classify_column(column_name):
    """Suggest a privacy classification from a column name using token/phrase boundaries."""
    tokens, joined = _tokenize_column_name(column_name)
    if not tokens:
        return "Ordinary Data"

    # Check non-name direct identifiers first
    non_name_direct = _DIRECT_PHRASES - set(COLUMN_HINTS["Name"])
    if _matches_phrase(tokens, joined, non_name_direct):
        return "Direct Identifier"

    if _matches_phrase(tokens, joined, _QUASI_PHRASES):
        return "Quasi-Identifier"

    if _matches_phrase(tokens, joined, _SENSITIVE_PHRASES):
        return "Sensitive Attribute"

    if _matches_phrase(tokens, joined, set(COLUMN_HINTS["Name"])) and not _is_non_person_name(tokens):
        return "Direct Identifier"

    return "Ordinary Data"


def _detect_hint_label(tokens, joined, classification):
    """Return the specific hint category label for a classified column name."""
    for label, phrases in COLUMN_HINTS.items():
        if label == "Name" and _is_non_person_name(tokens):
            continue
        if _matches_phrase(tokens, joined, phrases):
            return label
    return classification


def mask_value(value, category):
    """Hide most of a detected value in report examples."""

    value = str(value)

    if category == "Email" and "@" in value:
        username, domain = value.split("@", 1)
        return username[:2] + "***@" + domain

    if category == "Indian Phone":
        digits = re.sub(r"\D", "", value)
        return "*" * max(0, len(digits) - 4) + digits[-4:]

    if category in ["Aadhaar-like Number", "PAN-like Number"]:
        return "****" + value[-4:]

    return value[:2] + "***"


def detect_pii(dataframe):
    """
    Scan dataset values and column names for possible PII.
    Avoid duplicate column-name findings when pattern matching
    has already identified the column.
    """
    if dataframe is None or dataframe.empty:
        return pd.DataFrame(columns=_OUTPUT_COLUMNS)

    findings = []
    matched_columns = set()

    for column in dataframe.columns:
        series = dataframe[column].dropna().astype(str)

        for category, pattern in PATTERNS.items():
            matches = []
            matched_rows = 0

            for value in series:
                found = pattern.findall(value)
                if found:
                    matched_rows += 1
                    matches.extend(found)

            if matches:
                unique_matches = list(dict.fromkeys(matches))
                matched_columns.add(column)

                findings.append({
                    "Column": column,
                    "Detected Type": category,
                    "Classification": "Direct Identifier",
                    "Match Count": len(matches),
                    "Unique Matches": len(unique_matches),
                    "Coverage (%)": round(
                        matched_rows / max(len(series), 1) * 100, 2
                    ),
                    "Detection Method": "Pattern Matching",
                    "Confidence": "High",
                    "Examples": ", ".join(
                        mask_value(v, category)
                        for v in unique_matches[:3]
                    )
                })

    # Add column-name findings only when pattern matching
    # has not already identified that column.
    for column in dataframe.columns:
        if column in matched_columns:
            continue

        classification = classify_column(column)
        if classification == "Ordinary Data":
            continue

        tokens, joined = _tokenize_column_name(column)
        hint = _detect_hint_label(tokens, joined, classification)

        findings.append({
            "Column": column,
            "Detected Type": hint,
            "Classification": classification,
            "Match Count": 0,
            "Unique Matches": 0,
            "Coverage (%)": 0.0,
            "Detection Method": "Column Name Analysis",
            "Confidence": "Review Required",
            "Examples": "Not evaluated"
        })

    if not findings:
        return pd.DataFrame(columns=_OUTPUT_COLUMNS)

    return pd.DataFrame(findings, columns=_OUTPUT_COLUMNS)
