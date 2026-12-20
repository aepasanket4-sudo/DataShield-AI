import math
import pandas as pd

from modules.utility_evaluator import (
    calculate_categorical_similarity,
    calculate_numeric_similarity,
    evaluate_utility,
)


def test_unchanged_dataset_has_full_utility():
    df = pd.DataFrame({
        "Age": [22, 35, 48],
        "City": ["Chennai", "Mumbai", "Delhi"],
        "Active": [True, False, True],
    })
    result = evaluate_utility(df, df.copy(deep=True))
    assert result["overall_score"] == 100.0
    assert result["structure_score"] == 100.0
    assert result["column_score"] == 100.0
    assert (result["column_report"]["Utility Score (%)"] == 100.0).all()


def test_age_generalization_utility_wide_range():
    orig = pd.DataFrame({"Age": [22, 24, 35, 48, 61]})
    gen = pd.DataFrame({"Age": ["20-29", "20-29", "30-39", "40-49", "60-69"]})
    result = evaluate_utility(orig, gen)
    score = result["column_report"].loc[0, "Utility Score (%)"]
    method = result["column_report"].loc[0, "Evaluation Method"]
    assert method == "Numerical Interval Generalization"
    assert 0.0 < score < 100.0
    assert score > 50.0  # wide range retains substantial signal


def test_age_generalization_utility_beats_masking_and_below_exact():
    orig = pd.DataFrame({"Age": [22, 24, 25, 23, 27]})
    gen = pd.DataFrame({"Age": ["20-29"] * 5})
    masked = pd.DataFrame({"Age": ["[MASKED]"] * 5})

    exact_score = evaluate_utility(orig, orig)["column_score"]
    gen_score = evaluate_utility(orig, gen)["column_score"]
    masked_score = evaluate_utility(orig, masked)["column_score"]

    assert masked_score == 0.0
    assert masked_score < gen_score < exact_score


def test_age_corrupted_interval_scores_zero():
    orig = pd.Series([22, 24, 25])
    bad = pd.Series(["80-89", "80-89", "80-89"])
    assert calculate_numeric_similarity(orig, bad) == 0.0


def test_city_generalization_hierarchy_monotonic():
    orig = pd.DataFrame({"City": ["Chennai", "Mumbai", "Delhi", "Hyderabad", "Bangalore"]})
    state = pd.DataFrame({"City": ["Tamil Nadu", "Maharashtra", "Delhi", "Telangana", "Karnataka"]})
    region = pd.DataFrame({"City": ["South India", "West India", "North India", "South India", "South India"]})
    masked = pd.DataFrame({"City": ["[MASKED]"] * 5})
    suppressed = pd.DataFrame({"City": ["[SUPPRESSED]"] * 5})

    exact_score = evaluate_utility(orig, orig)["column_score"]
    state_result = evaluate_utility(orig, state)
    region_result = evaluate_utility(orig, region)
    masked_score = evaluate_utility(orig, masked)["column_score"]
    suppressed_score = evaluate_utility(orig, suppressed)["column_score"]

    assert state_result["column_report"].loc[0, "Evaluation Method"] == "Categorical Hierarchy Generalization"
    assert region_result["column_report"].loc[0, "Evaluation Method"] == "Categorical Hierarchy Generalization"
    assert exact_score == 100.0
    assert masked_score == 0.0
    assert suppressed_score == 0.0
    assert exact_score > state_result["column_score"] > region_result["column_score"] > masked_score


def test_state_to_region_generalization():
    orig = pd.Series(["Tamil Nadu", "Maharashtra"])
    prot = pd.Series(["South India", "West India"])
    score = calculate_categorical_similarity(orig, prot)
    assert score == 50.0


def test_masking_patterns_score_zero():
    orig = pd.DataFrame({
        "Email": ["rahul@gmail.com", "priya@yahoo.com"],
        "Phone": ["9876543210", "9123456780"],
        "Name": ["Rahul Sharma", "Priya Kumar"],
    })
    masked = pd.DataFrame({
        "Email": ["ra***@gmail.com", "pr***@yahoo.com"],
        "Phone": ["******3210", "******6780"],
        "Name": ["R*** S***", "P*** K***"],
    })
    result = evaluate_utility(orig, masked)
    assert result["column_score"] == 0.0
    assert (result["column_report"]["Evaluation Method"] == "Masked / Suppressed").all()


def test_single_row_dataset_no_nan():
    orig = pd.DataFrame({"Age": [22], "City": ["Chennai"]})
    same = evaluate_utility(orig, orig)
    assert same["overall_score"] == 100.0
    assert math.isfinite(same["overall_score"])

    gen = pd.DataFrame({"Age": ["20-29"], "City": ["South India"]})
    gen_result = evaluate_utility(orig, gen)
    assert math.isfinite(gen_result["overall_score"])
    assert math.isfinite(gen_result["column_score"])
    assert 0.0 < gen_result["column_score"] < 100.0


def test_missing_values_handled_gracefully():
    orig = pd.DataFrame({
        "Age": [22, None, 35, 48],
        "City": ["Chennai", None, "Mumbai", "Delhi"],
    })
    gen = pd.DataFrame({
        "Age": ["20-29", "Unknown", "30-39", "40-49"],
        "City": ["Tamil Nadu", "Unknown", "Maharashtra", "Delhi"],
    })
    result = evaluate_utility(orig, gen)
    assert math.isfinite(result["overall_score"])
    assert 0.0 < result["column_score"] < 100.0


def test_empty_and_unmatched_columns():
    orig = pd.DataFrame({"Age": [22, 30], "City": ["Chennai", "Delhi"]})
    other = pd.DataFrame({"Foo": [1, 2], "Bar": ["a", "b"]})
    result = evaluate_utility(orig, other)
    assert result["column_score"] == 0.0
    assert result["column_report"].empty
    assert result["structure_score"] == 50.0  # rows match, 0/2 common cols
    assert result["overall_score"] == 10.0

    empty = pd.DataFrame()
    empty_result = evaluate_utility(empty, empty)
    assert empty_result["overall_score"] == 100.0

    one_empty = evaluate_utility(orig, empty)
    assert one_empty["overall_score"] == 0.0


def test_extra_protected_rows_reduce_structure_score():
    orig = pd.DataFrame({"Age": [22, 30], "City": ["Chennai", "Delhi"]})
    extra = pd.DataFrame({
        "Age": [22, 30, 30, 30],
        "City": ["Chennai", "Delhi", "Delhi", "Delhi"],
    })
    result = evaluate_utility(orig, extra)
    assert result["structure_score"] == 75.0  # (50% row ratio + 100% col ratio) / 2
    assert result["overall_score"] < 100.0


def test_infinite_numeric_values_produce_finite_scores():
    orig = pd.Series([10.0, float("inf"), 20.0])
    prot = pd.Series([10.0, 20.0, 30.0])
    score = calculate_numeric_similarity(orig, prot)
    assert math.isfinite(score)
    assert 0.0 <= score <= 100.0


def test_boolean_column_evaluated_as_categorical():
    orig = pd.DataFrame({"Subscribed": [True, False, True, True]})
    prot = pd.DataFrame({"Subscribed": [True, False, True, True]})
    result = evaluate_utility(orig, prot)
    assert result["column_report"].loc[0, "Evaluation Method"] == "Categorical Distribution"
    assert result["column_score"] == 100.0
