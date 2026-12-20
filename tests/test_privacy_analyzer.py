
import pandas as pd

from modules.privacy_analyzer import analyze_column_privacy


def test_analyze_column_privacy_basic():

    df = pd.DataFrame({
        "Name": ["Rahul", "Priya"],
        "Age": [22, 24],
        "Salary": [25000, 30000],
    })

    pii_results = pd.DataFrame({
        "Column": ["Name", "Age"],
        "Classification": [
            "Direct Identifier",
            "Quasi-Identifier"
        ],
        "Detected Type": ["Name", "Age"],
    })

    report = analyze_column_privacy(df, pii_results)

    assert len(report) == 3
    assert report.loc[0, "Risk Level"] == "Critical"
    assert report.loc[1, "Risk Level"] == "High"
    assert report.loc[2, "Exposure Score"] == 0


def test_direct_identifier_has_highest_priority():

    df = pd.DataFrame({
        "Name": ["Rahul"],
    })

    pii_results = pd.DataFrame({
        "Column": ["Name", "Name", "Name"],
        "Classification": [
            "Quasi-Identifier",
            "Sensitive Attribute",
            "Direct Identifier"
        ],
        "Detected Type": ["Name", "Name", "Name"],
    })

    report = analyze_column_privacy(df, pii_results)

    assert report.loc[0, "Classification"] == "Direct Identifier"
    assert report.loc[0, "Exposure Score"] == 40
    assert report.loc[0, "Risk Level"] == "Critical"


def test_sensitive_attribute_priority():

    df = pd.DataFrame({
        "Health": ["A", "B"],
    })

    pii_results = pd.DataFrame({
        "Column": ["Health", "Health"],
        "Classification": [
            "Quasi-Identifier",
            "Sensitive Attribute"
        ],
        "Detected Type": ["Health", "Health"],
    })

    report = analyze_column_privacy(df, pii_results)

    assert report.loc[0, "Classification"] == "Sensitive Attribute"
    assert report.loc[0, "Exposure Score"] == 35
    assert report.loc[0, "Risk Level"] == "Critical"


def test_unclassified_column_has_zero_exposure():

    df = pd.DataFrame({
        "Salary": [25000, 30000],
    })

    pii_results = pd.DataFrame(
        columns=["Column", "Classification", "Detected Type"]
    )

    report = analyze_column_privacy(df, pii_results)

    assert report.loc[0, "Classification"] == "Unclassified"
    assert report.loc[0, "Exposure Score"] == 0
    assert report.loc[0, "Risk Level"] == "Low"


def test_report_contains_all_columns():

    df = pd.DataFrame({
        "Name": ["Rahul"],
        "Age": [22],
        "City": ["Chennai"],
        "Salary": [25000],
    })

    pii_results = pd.DataFrame({
        "Column": ["Name", "Age"],
        "Classification": [
            "Direct Identifier",
            "Quasi-Identifier"
        ],
        "Detected Type": ["Name", "Age"],
    })

    report = analyze_column_privacy(df, pii_results)

    assert report["Column"].tolist() == [
        "Name", "Age", "City", "Salary"
    ]
