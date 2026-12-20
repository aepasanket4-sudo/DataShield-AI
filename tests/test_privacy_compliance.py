
import pandas as pd
import pytest

from modules.privacy_compliance import evaluate_privacy_compliance


def sample_dataset():

    return pd.DataFrame({
        "Age": [
            22, 22, 22, 22,
            25, 25, 25, 25
        ],
        "City": [
            "Chennai", "Chennai", "Chennai", "Chennai",
            "Mumbai", "Mumbai", "Mumbai", "Mumbai"
        ],
        "Salary": [
            25000, 30000, 35000, 40000,
            25000, 30000, 35000, 40000
        ]
    })


def test_privacy_compliance_basic():

    df = sample_dataset()

    result = evaluate_privacy_compliance(
        df,
        ["Age", "City"],
        "Salary",
        k=2,
        l=2,
        t=0.2
    )

    assert result["total_checks"] == 4
    assert result["passed_checks"] + result["failed_checks"] == 4
    assert 0 <= result["compliance_percentage"] <= 100


def test_privacy_compliance_result_structure():

    df = sample_dataset()

    result = evaluate_privacy_compliance(
        df,
        ["Age", "City"],
        "Salary"
    )

    assert "checks" in result
    assert "k_result" in result
    assert "l_result" in result
    assert "t_result" in result
    assert "disclosure_result" in result
    assert "overall_status" in result


def test_privacy_compliance_all_checks():

    df = sample_dataset()

    result = evaluate_privacy_compliance(
        df,
        ["Age", "City"],
        "Salary",
        k=2,
        l=2,
        t=0.2
    )

    assert result["checks"]["k-Anonymity"] is True
    assert result["checks"]["l-Diversity"] is True
    assert result["checks"]["t-Closeness"] is True
    assert result["checks"]["Disclosure Analysis"] is True

    assert result["overall_status"] == "Compliant"
    assert result["compliance_percentage"] == 100


def test_privacy_compliance_invalid_dataset():

    df = pd.DataFrame()

    with pytest.raises(ValueError):

        evaluate_privacy_compliance(
            df,
            ["Age"],
            "Salary"
        )


def test_privacy_compliance_invalid_sensitive_column():

    df = sample_dataset()

    with pytest.raises(ValueError):

        evaluate_privacy_compliance(
            df,
            ["Age", "City"],
            "Department"
        )


def test_privacy_compliance_sensitive_in_quasi():

    df = sample_dataset()

    with pytest.raises(ValueError):

        evaluate_privacy_compliance(
            df,
            ["Age", "Salary"],
            "Salary"
        )


def test_privacy_compliance_no_double_counting_on_homogeneity_overlap():
    """
    When k-Anonymity and t-Closeness pass but l-Diversity (l=2) and Disclosure
    Analysis both fail due to the same homogeneity condition, compliance
    percentage must be 2/3 (66.67%), not 2/4 (50.0%).
    """
    df = pd.DataFrame({
        "Age": [22, 22, 25, 25],
        "Salary": [30000, 30000, 30000, 30001],
    })

    result = evaluate_privacy_compliance(df, ["Age"], "Salary", k=2, l=2, t=0.5)

    # k passes (each group size 2); Age=22 fails l=2 AND disclosure
    assert result["checks"]["k-Anonymity"] is True
    assert result["checks"]["l-Diversity"] is False
    assert result["checks"]["Disclosure Analysis"] is False
    assert result["overlap_detected"] is True
    assert result["scored_total"] == 3
    assert result["total_checks"] == 4
    assert result["overall_status"] == "Non-Compliant"
    expected_pct = round(
        (sum(result["scored_checks"].values()) / 3) * 100.0,
        2,
    )
    assert result["compliance_percentage"] == expected_pct
    assert "not double-counted" in result["scoring_explanation"]


def test_privacy_compliance_boolean_sensitive_and_missing_values():

    df = pd.DataFrame({
        "Age": [22, 22, 25, 25],
        "Flag": [True, False, True, None],
    })

    result = evaluate_privacy_compliance(df, ["Age"], "Flag", k=2, l=2, t=0.5)
    assert result["t_result"]["sensitive_type"] == "Categorical"
    assert result["l_result"]["is_l_diverse"] is False  # Age=25 only has 1 non-null value
    assert result["checks"]["Disclosure Analysis"] is False
    assert result["overall_status"] == "Non-Compliant"

