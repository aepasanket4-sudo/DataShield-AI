import pandas as pd
import pytest

from modules.anonymizer import apply_anonymization, mask_value


def _sample_pii():
    return pd.DataFrame([
        {"Column": "Name", "Detected Type": "Name", "Detection Method": "Column Name Analysis"},
        {"Column": "Email", "Detected Type": "Email", "Detection Method": "Pattern Matching"},
        {"Column": "Phone", "Detected Type": "Indian Phone", "Detection Method": "Pattern Matching"},
        {"Column": "Aadhaar", "Detected Type": "Aadhaar-like Number", "Detection Method": "Pattern Matching"},
        {"Column": "PAN", "Detected Type": "PAN-like Number", "Detection Method": "Pattern Matching"},
        {"Column": "City", "Detected Type": "Location", "Detection Method": "Column Name Analysis"},
    ])


def _sample_df():
    return pd.DataFrame({
        "Name": ["Rahul Sharma", "Priya Kumar", None],
        "Email": ["rahul@gmail.com", "priya@yahoo.com", None],
        "Phone": ["9876543210", "+91 9123456780", None],
        "Aadhaar": ["1234 5678 9012", "9876-5432-1098", None],
        "PAN": ["ABCDE1234F", "XYZAB9876K", None],
        "City": ["Chennai", "Mumbai", None],
    })


def test_mask_action_for_all_supported_types():
    df = _sample_df()
    orig = df.copy(deep=True)
    actions = {col: "Mask" for col in df.columns}

    protected = apply_anonymization(df, _sample_pii(), actions)

    # Original DataFrame strictly unchanged
    assert df.equals(orig)

    assert protected.loc[0, "Name"] == "R*** S***"
    assert protected.loc[0, "Email"] == "ra***@gmail.com"
    assert protected.loc[0, "Phone"] == "******3210"
    assert protected.loc[0, "Aadhaar"] == "********9012"
    assert protected.loc[0, "PAN"] == "******234F"
    assert protected.loc[0, "City"] == "[MASKED]"

    # Missing values preserved as missing
    for col in df.columns:
        assert pd.isna(protected.loc[2, col])


def test_suppress_and_keep_and_mixed_actions():
    df = _sample_df()
    actions = {
        "Name": "Suppress",
        "Email": "Mask",
        "Phone": "Keep",
        "City": "Suppress",
    }

    protected = apply_anonymization(df, _sample_pii(), actions)

    assert protected.loc[0, "Name"] == "[SUPPRESSED]"
    assert pd.isna(protected.loc[2, "Name"])
    assert protected.loc[0, "Email"] == "ra***@gmail.com"
    assert protected.loc[0, "Phone"] == "9876543210"
    assert protected.loc[0, "City"] == "[SUPPRESSED]"
    # Unlisted columns untouched
    assert protected.loc[0, "PAN"] == "ABCDE1234F"


def test_invalid_column_names_safely_ignored():
    df = pd.DataFrame({"Name": ["Alice"], "Age": [25]})
    pii = pd.DataFrame([
        {"Column": "Name", "Detected Type": "Name", "Detection Method": "Column Name Analysis"},
        {"Column": "MissingCol", "Detected Type": "Email", "Detection Method": "Pattern Matching"},
    ])
    protected = apply_anonymization(df, pii, {"MissingCol": "Suppress", "AlsoMissing": "Mask"})
    assert protected.equals(df)


def test_pattern_matching_preferred_over_column_name_hint():
    df = pd.DataFrame({"Contact": ["rahul@gmail.com"]})
    pii = pd.DataFrame([
        {"Column": "Contact", "Detected Type": "Name", "Detection Method": "Column Name Analysis"},
        {"Column": "Contact", "Detected Type": "Email", "Detection Method": "Pattern Matching"},
    ])
    protected = apply_anonymization(df, pii, {"Contact": "Mask"})
    assert protected.loc[0, "Contact"] == "ra***@gmail.com"


def test_short_phone_and_aadhaar_masked_completely():
    assert mask_value("1234", "Indian Phone") == "****"
    assert mask_value("12", "Aadhaar-like Number") == "**"
    assert pd.isna(mask_value(None, "Email"))


def test_empty_pii_results_still_supports_suppress_and_mask():
    df = pd.DataFrame({"Note": ["secret", None]})
    protected = apply_anonymization(df, None, {"Note": "Suppress"})
    assert protected.loc[0, "Note"] == "[SUPPRESSED]"
    assert pd.isna(protected.loc[1, "Note"])


def test_invalid_inputs_raise_value_error():
    with pytest.raises(ValueError):
        apply_anonymization(None, None, {})

    df = pd.DataFrame({"Name": ["A"]})
    with pytest.raises(ValueError):
        apply_anonymization(df, pd.DataFrame({"Wrong": ["Name"]}), {"Name": "Mask"})
