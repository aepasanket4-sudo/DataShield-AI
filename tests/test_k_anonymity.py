import math
import pandas as pd
import pytest

from modules.k_anonymity import evaluate_k_anonymity


def test_k_anonymity_satisfied():
    df = pd.DataFrame({
        "Age": ["20-29", "20-29", "30-39", "30-39"],
        "City": ["South", "South", "North", "North"],
    })
    result = evaluate_k_anonymity(df, ["Age", "City"], k=2)

    assert result["requested_k"] == 2
    assert result["achieved_k"] == 2
    assert result["is_anonymous"] is True
    assert result["total_records"] == 4
    assert result["total_groups"] == 2
    assert result["at_risk_records"] == 0
    assert result["protected_records"] == 4
    assert result["risk_percentage"] == 0.0
    assert result["protected_percentage"] == 100.0
    assert len(result["group_report"]) == 2
    assert len(result["record_report"]) == 4


def test_k_anonymity_failed_with_mixed_groups():
    df = pd.DataFrame({
        "Age": ["20-29", "20-29", "20-29", "40-49"],
        "City": ["South", "South", "South", "West"],
    })
    result = evaluate_k_anonymity(df, ["Age", "City"], k=2)

    assert result["is_anonymous"] is False
    assert result["achieved_k"] == 1
    assert result["at_risk_records"] == 1
    assert result["protected_records"] == 3
    assert result["risk_percentage"] == 25.0
    assert result["protected_percentage"] == 75.0
    assert result["risk_percentage"] + result["protected_percentage"] == 100.0
    assert math.isfinite(result["risk_percentage"])


def test_k_anonymity_missing_quasi_identifier_values():
    df = pd.DataFrame({
        "Age": [22, 22, None, None, 35],
        "City": ["Chennai", "Chennai", None, None, "Delhi"],
    })
    result = evaluate_k_anonymity(df, ["Age", "City"], k=2)

    # (22, Chennai) size 2, (NaN, NaN) size 2, (35, Delhi) size 1
    assert result["total_groups"] == 3
    assert result["achieved_k"] == 1
    assert result["at_risk_records"] == 1
    assert result["protected_records"] == 4
    assert result["is_anonymous"] is False


def test_k_anonymity_duplicate_equivalence_classes_merged():
    df = pd.DataFrame({
        "Age": [20, 20, 20, 20, 20],
        "City": ["Chennai"] * 5,
    })
    result = evaluate_k_anonymity(df, ["Age", "City"], k=3)
    assert result["total_groups"] == 1
    assert result["achieved_k"] == 5
    assert result["is_anonymous"] is True
    assert result["group_report"].loc[0, "Group Size"] == 5


def test_k_anonymity_empty_and_invalid_inputs():
    with pytest.raises(ValueError):
        evaluate_k_anonymity(pd.DataFrame(), ["Age"], k=2)

    with pytest.raises(ValueError):
        evaluate_k_anonymity(None, ["Age"], k=2)

    df = pd.DataFrame({"Age": [20, 20], "City": ["A", "A"]})
    with pytest.raises(ValueError):
        evaluate_k_anonymity(df, [], k=2)

    with pytest.raises(ValueError):
        evaluate_k_anonymity(df, ["Age"], k=0)

    with pytest.raises(ValueError):
        evaluate_k_anonymity(df, ["Age"], k=-2)

    with pytest.raises(ValueError):
        evaluate_k_anonymity(df, ["Age"], k=True)

    with pytest.raises(ValueError):
        evaluate_k_anonymity(df, ["NonExistent"], k=2)
