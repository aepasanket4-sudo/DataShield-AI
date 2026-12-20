
import pandas as pd
import pytest

from modules.disclosure_analyzer import analyze_sensitive_disclosure


def sample_dataset():

    return pd.DataFrame({
        "Age": [22, 22, 25, 25, 30, 30],
        "City": [
            "Chennai", "Chennai",
            "Mumbai", "Mumbai",
            "Delhi", "Delhi"
        ],
        "Salary": [
            25000, 25000,
            30000, 35000,
            40000, 40000
        ]
    })


def test_disclosure_analysis_basic():

    df = sample_dataset()

    result = analyze_sensitive_disclosure(
        df,
        ["Age", "City"],
        "Salary"
    )

    assert result["total_records"] == 6
    assert result["total_groups"] == 3
    assert result["exposed_records"] == 4
    assert result["safe_records"] == 2


def test_disclosure_percentage():

    df = sample_dataset()

    result = analyze_sensitive_disclosure(
        df,
        ["Age", "City"],
        "Salary"
    )

    assert result["disclosure_percentage"] == 66.67


def test_disclosure_group_report():

    df = sample_dataset()

    result = analyze_sensitive_disclosure(
        df,
        ["Age", "City"],
        "Salary"
    )

    report = result["group_report"]

    assert len(report) == 3
    assert "Group Size" in report.columns
    assert "Disclosure Risk" in report.columns
    assert "Sensitive Attribute Disclosed" in report.columns


def test_disclosure_no_exposure():

    df = pd.DataFrame({
        "Age": [22, 22, 25, 25],
        "Salary": [25000, 30000, 35000, 40000]
    })

    result = analyze_sensitive_disclosure(
        df,
        ["Age"],
        "Salary"
    )

    assert result["exposed_records"] == 0
    assert result["disclosure_percentage"] == 0


def test_disclosure_invalid_sensitive_column():

    df = sample_dataset()

    with pytest.raises(ValueError):

        analyze_sensitive_disclosure(
            df,
            ["Age", "City"],
            "Department"
        )


def test_disclosure_sensitive_column_in_quasi():

    df = sample_dataset()

    with pytest.raises(ValueError):

        analyze_sensitive_disclosure(
            df,
            ["Age", "Salary"],
            "Salary"
        )


def test_disclosure_empty_dataset():

    df = pd.DataFrame()

    with pytest.raises(ValueError):

        analyze_sensitive_disclosure(
            df,
            ["Age"],
            "Salary"
        )


def test_disclosure_missing_values_handling():

    df = pd.DataFrame({
        "Age": [22, 22, 25, 25, 30, 30],
        "Salary": [25000, None, None, None, 30000, 40000],
    })

    result = analyze_sensitive_disclosure(df, ["Age"], "Salary")
    report = result["group_report"].set_index("Age")

    # Age=22: [25000, None] -> only 1 known value -> EXPOSED!
    assert report.loc[22, "Distinct Sensitive Values"] == 1
    assert report.loc[22, "Disclosure Risk"] == "High"
    assert bool(report.loc[22, "Sensitive Attribute Disclosed"]) is True

    # Age=25: [None, None] -> 0 known values -> NOT falsely flagged as disclosed
    assert report.loc[25, "Distinct Sensitive Values"] == 0
    assert report.loc[25, "Disclosure Risk"] == "No Observed Values"
    assert bool(report.loc[25, "Sensitive Attribute Disclosed"]) is False

    # Age=30: [30000, 40000] -> 2 distinct known values -> Lower risk
    assert report.loc[30, "Distinct Sensitive Values"] == 2
    assert report.loc[30, "Disclosure Risk"] == "Lower"

    assert result["exposed_records"] == 2
    assert result["safe_records"] == 4
    assert result["missing_sensitive_count"] == 3
    assert result["disclosure_percentage"] == 33.33

