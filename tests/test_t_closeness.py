
import pandas as pd
import pytest

from modules.t_closeness import evaluate_t_closeness


def sample_dataset():

    return pd.DataFrame({
        "Age": [22, 22, 25, 25, 30, 30],
        "City": [
            "Chennai", "Chennai",
            "Mumbai", "Mumbai",
            "Delhi", "Delhi"
        ],
        "Salary": [
            25000, 30000,
            25000, 30000,
            25000, 30000
        ],
        "Department": [
            "IT", "HR",
            "IT", "HR",
            "IT", "HR"
        ]
    })


def test_t_closeness_numerical_success():

    df = sample_dataset()

    result = evaluate_t_closeness(
        df,
        ["Age", "City"],
        "Salary",
        t=0.2
    )

    assert result["sensitive_type"] == "Numerical"
    assert result["is_t_close"] is True
    assert result["total_groups"] == 3
    assert result["non_compliant_groups"] == 0


def test_t_closeness_numerical_failure():

    df = pd.DataFrame({
        "Age": [22, 22, 25, 25],
        "City": ["Chennai", "Chennai", "Mumbai", "Mumbai"],
        "Salary": [25000, 25000, 40000, 40000]
    })

    result = evaluate_t_closeness(
        df,
        ["Age", "City"],
        "Salary",
        t=0.1
    )

    assert result["is_t_close"] is False
    assert result["non_compliant_groups"] > 0


def test_t_closeness_categorical():

    df = sample_dataset()

    result = evaluate_t_closeness(
        df,
        ["Age", "City"],
        "Department",
        t=0.2
    )

    assert result["sensitive_type"] == "Categorical"
    assert result["distance_method"] == "Total Variation Distance"
    assert result["is_t_close"] is True


def test_t_closeness_group_report():

    df = sample_dataset()

    result = evaluate_t_closeness(
        df,
        ["Age", "City"],
        "Salary",
        t=0.2
    )

    report = result["group_report"]

    assert len(report) == 3
    assert "Group Size" in report.columns
    assert "t-Distance" in report.columns
    assert "Satisfies t-Closeness" in report.columns


def test_t_closeness_invalid_t():

    df = sample_dataset()

    with pytest.raises(ValueError):

        evaluate_t_closeness(
            df,
            ["Age", "City"],
            "Salary",
            t=1.5
        )


def test_t_closeness_invalid_sensitive_column():

    df = sample_dataset()

    with pytest.raises(ValueError):

        evaluate_t_closeness(
            df,
            ["Age", "City"],
            "Age",
            t=0.2
        )


def test_t_closeness_empty_dataset():

    df = pd.DataFrame()

    with pytest.raises(ValueError):

        evaluate_t_closeness(
            df,
            ["Age"],
            "Salary",
            t=0.2
        )


def test_t_closeness_zero_range():

    df = pd.DataFrame({
        "Age": [22, 22, 25, 25],
        "Salary": [30000, 30000, 30000, 30000]
    })

    with pytest.raises(ValueError):

        evaluate_t_closeness(
            df,
            ["Age"],
            "Salary",
            t=0.2
        )


def test_t_closeness_boolean_treated_as_categorical():

    df = pd.DataFrame({
        "Age": [22, 22, 25, 25],
        "HasDisease": [True, False, True, False],
    })

    result = evaluate_t_closeness(df, ["Age"], "HasDisease", t=0.0)
    assert result["sensitive_type"] == "Categorical"
    assert result["distance_method"] == "Total Variation Distance"
    assert result["is_t_close"] is True
    assert (result["group_report"]["t-Distance"] == 0.0).all()


def test_t_closeness_missing_sensitive_values():

    df = pd.DataFrame({
        "Age": [22, 22, 25, 25, 30, 30],
        "Salary": [25000, 30000, 25000, None, None, None],
    })

    result = evaluate_t_closeness(df, ["Age"], "Salary", t=0.5)
    assert result["missing_sensitive_count"] == 3
    # Group Age=30 has no observed sensitive values -> worst-case 1.0, fails
    age30 = result["group_report"][result["group_report"]["Age"] == 30].iloc[0]
    assert age30["t-Distance"] == 1.0
    assert bool(age30["Satisfies t-Closeness"]) is False
    assert age30["Status"] == "No Observed Sensitive Values"
    assert result["is_t_close"] is False


def test_t_closeness_missing_column_and_all_nan_and_invalid_bool_t():

    df = sample_dataset()
    with pytest.raises(ValueError):
        evaluate_t_closeness(df, ["Age"], "NonExistent", t=0.2)

    all_nan = pd.DataFrame({"Age": [22, 25], "Salary": [None, None]})
    with pytest.raises(ValueError):
        evaluate_t_closeness(all_nan, ["Age"], "Salary", t=0.2)

    with pytest.raises(ValueError):
        evaluate_t_closeness(df, ["Age"], "Salary", t=True)
    with pytest.raises(ValueError):
        evaluate_t_closeness(df, ["Age"], "Salary", t=float("nan"))

