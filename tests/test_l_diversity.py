
import pandas as pd
import pytest

from modules.l_diversity import evaluate_l_diversity



def sample_dataset():

    return pd.DataFrame({
        "Age": [22, 22, 25, 25, 30, 30],
        "City": [
            "Chennai", "Chennai",
            "Mumbai", "Mumbai",
            "Delhi", "Delhi"
        ],
        "Disease": [
            "Flu", "Cold",
            "Flu", "Cold",
            "Cold", "Flu"
        ]
    })



def test_l_diversity_success():

    df = sample_dataset()

    result = evaluate_l_diversity(
        df,
        ["Age", "City"],
        "Disease",
        l=2
    )

    assert result["is_l_diverse"] is True
    assert result["total_groups"] == 3
    assert result["compliant_groups"] == 3
    assert result["non_compliant_groups"] == 0


def test_l_diversity_failure():

    df = sample_dataset()

    result = evaluate_l_diversity(
        df,
        ["Age", "City"],
        "Disease",
        l=3
    )

    assert result["is_l_diverse"] is False
    assert result["non_compliant_groups"] == 3


def test_l_diversity_group_report():

    df = sample_dataset()

    result = evaluate_l_diversity(
        df,
        ["Age", "City"],
        "Disease",
        l=2
    )

    report = result["group_report"]

    assert len(report) == 3
    assert "Group Size" in report.columns
    assert "Distinct Sensitive Values" in report.columns
    assert "Satisfies l-Diversity" in report.columns


def test_l_diversity_invalid_l():

    df = sample_dataset()

    with pytest.raises(ValueError):

        evaluate_l_diversity(
            df,
            ["Age", "City"],
            "Disease",
            l=1
        )


def test_l_diversity_invalid_sensitive_column():

    df = sample_dataset()

    with pytest.raises(ValueError):

        evaluate_l_diversity(
            df,
            ["Age", "City"],
            "Salary",
            l=2
        )


def test_l_diversity_empty_dataset():

    df = pd.DataFrame()

    with pytest.raises(ValueError):

        evaluate_l_diversity(
            df,
            ["Age"],
            "Disease",
            l=2
        )


def test_l_diversity_missing_sensitive_value_not_counted_as_distinct():

    df = pd.DataFrame({
        "Age": [22, 22, 25, 25],
        "Disease": ["Flu", None, "Flu", "Cold"],
    })

    result = evaluate_l_diversity(df, ["Age"], "Disease", l=2)
    assert result["is_l_diverse"] is False
    assert result["compliant_groups"] == 1
    assert result["non_compliant_groups"] == 1
    assert result["missing_sensitive_count"] == 1

    age22 = result["group_report"][result["group_report"]["Age"] == 22].iloc[0]
    assert age22["Distinct Sensitive Values"] == 1
    assert age22["Missing Sensitive Values"] == 1
    assert bool(age22["Satisfies l-Diversity"]) is False


def test_l_diversity_invalid_boolean_l_and_quasi_missing():

    df = pd.DataFrame({
        "Age": [22, 22, None, None],
        "Disease": ["Flu", "Cold", "Asthma", "Cold"],
    })
    result = evaluate_l_diversity(df, ["Age"], "Disease", l=2)
    assert result["total_groups"] == 2
    assert result["is_l_diverse"] is True

    with pytest.raises(ValueError):
        evaluate_l_diversity(df, ["Age"], "Disease", l=True)
    with pytest.raises(ValueError):
        evaluate_l_diversity(df, [], "Disease", l=2)
    with pytest.raises(ValueError):
        evaluate_l_diversity(df, ["Age", "Disease"], "Disease", l=2)

