import math
import pandas as pd
import pytest

from modules.privacy_risk import assess_privacy_risk


def test_low_risk_dataset_no_pii():
    df = pd.DataFrame({
        "Product": ["Pen", "Book", "Lamp"],
        "Quantity": [10, 5, 2],
    })
    pii_empty = pd.DataFrame(columns=["Column", "Classification", "Detected Type"])

    result = assess_privacy_risk(df, pii_empty)
    assert result["score"] == 0
    assert result["level"] == "Low"
    assert result["direct_columns"] == []
    assert result["quasi_columns"] == []
    assert result["sensitive_columns"] == []
    assert result["unique_percentage"] == 0
    assert len(result["factors"]) == 4


def test_high_and_critical_risk_dataset():
    df = pd.DataFrame({
        "Name": ["A", "B", "C", "D"],
        "Email": ["a@x.com", "b@x.com", "c@x.com", "d@x.com"],
        "Phone": ["9876543210", "9876543211", "9876543212", "9876543213"],
        "Age": [21, 22, 23, 24],
        "City": ["Chennai", "Mumbai", "Delhi", "Pune"],
        "State": ["TN", "MH", "DL", "MH"],
        "Salary": [1000, 2000, 3000, 4000],
        "Health": ["OK", "Flu", "Cold", "OK"],
    })
    pii = pd.DataFrame([
        {"Column": "Name", "Classification": "Direct Identifier"},
        {"Column": "Email", "Classification": "Direct Identifier"},
        {"Column": "Phone", "Classification": "Direct Identifier"},
        {"Column": "Age", "Classification": "Quasi-Identifier"},
        {"Column": "City", "Classification": "Quasi-Identifier"},
        {"Column": "State", "Classification": "Quasi-Identifier"},
        {"Column": "Salary", "Classification": "Sensitive Attribute"},
        {"Column": "Health", "Classification": "Sensitive Attribute"},
    ])

    result = assess_privacy_risk(df, pii)
    # 30 (direct) + 30 (quasi) + 20 (sensitive) + 20 (100% unique) = 100
    assert result["score"] == 100
    assert result["level"] == "Critical"
    assert result["unique_percentage"] == 100.0
    assert math.isfinite(result["score"])


def test_missing_values_and_non_unique_quasi_identifiers():
    df = pd.DataFrame({
        "Age": [22, 22, None, None],
        "City": ["Chennai", "Chennai", None, None],
    })
    pii = pd.DataFrame([
        {"Column": "Age", "Classification": "Quasi-Identifier"},
        {"Column": "City", "Classification": "Quasi-Identifier"},
    ])

    result = assess_privacy_risk(df, pii)
    # Every row shares its equivalence class with another row -> 0% unique
    assert result["unique_percentage"] == 0.0
    assert result["score"] == 20  # 2 QIs * 10 + 0 uniqueness
    assert result["level"] == "Low"


def test_empty_dataset_with_and_without_pii():
    empty_df = pd.DataFrame({"Age": pd.Series(dtype=int)})
    pii = pd.DataFrame([{"Column": "Age", "Classification": "Quasi-Identifier"}])

    result = assess_privacy_risk(empty_df, pii)
    assert result["unique_percentage"] == 0
    assert 0 <= result["score"] <= 100
    assert math.isfinite(result["score"])

    result_none = assess_privacy_risk(pd.DataFrame(), None)
    assert result_none["score"] == 0
    assert result_none["level"] == "Low"


def test_extra_pii_columns_not_in_dataframe_ignored():
    df = pd.DataFrame({"Age": [22, 25]})
    pii = pd.DataFrame([
        {"Column": "Age", "Classification": "Quasi-Identifier"},
        {"Column": "GhostColumn", "Classification": "Direct Identifier"},
    ])

    result = assess_privacy_risk(df, pii)
    assert result["direct_columns"] == []
    assert result["quasi_columns"] == ["Age"]
    assert result["score"] == 30  # 10 QI + 20 uniqueness


def test_invalid_inputs_raise_value_error():
    with pytest.raises(ValueError):
        assess_privacy_risk(None, None)

    df = pd.DataFrame({"Age": [22]})
    with pytest.raises(ValueError):
        assess_privacy_risk(df, "not a dataframe")

    with pytest.raises(ValueError):
        assess_privacy_risk(df, pd.DataFrame({"Wrong": ["Age"]}))
