import pandas as pd
import pytest

from modules.generalizer import (
    apply_generalization,
    classify_generalization_column,
    generalize_age,
    generalize_city,
    generalize_state,
    get_generalization_support,
    identify_generalization_column,
)
from modules.optimization_engine import (
    evaluate_generated_strategies,
    generate_strategies,
)
from modules.pii_detector import detect_pii
from modules.utility_evaluator import evaluate_utility


def test_generalize_age():
    assert generalize_age(22) == "20-29"
    assert generalize_age(35) == "30-39"


def test_generalize_city():
    assert generalize_city("Chennai") == "Tamil Nadu"
    assert generalize_city("Mumbai") == "Maharashtra"


def test_apply_generalization():
    df = pd.DataFrame({
        "Age": [22, 24, 35],
        "City": ["Chennai", "Mumbai", "Delhi"]
    })

    result = apply_generalization(
        df,
        ["Age", "City"]
    )

    assert result["Age"].tolist() == [
        "20-29", "20-29", "30-39"
    ]

    assert result["City"].tolist() == [
        "Tamil Nadu", "Maharashtra", "Delhi"
    ]

    assert df["Age"].tolist() == [22, 24, 35]


def test_city_region_generalization():
    assert generalize_city(
        "Chennai", "region"
    ) == "South India"

    assert generalize_city(
        "Mumbai", "region"
    ) == "West India"


def test_apply_region_generalization():
    df = pd.DataFrame({
        "Age": [22, 24, 25],
        "City": ["Chennai", "Hyderabad", "Bangalore"]
    })

    result = apply_generalization(
        df,
        ["Age", "City"],
        city_level="region"
    )

    assert result["City"].tolist() == [
        "South India",
        "South India",
        "South India"
    ]


def test_additional_indian_cities_states_and_uts():
    assert generalize_city("Madurai", "state") == "Tamil Nadu"
    assert generalize_city("Kochi", "state") == "Kerala"
    assert generalize_city("Indore", "state") == "Madhya Pradesh"
    assert generalize_city("Indore", "region") == "Central India"
    assert generalize_city("Raipur", "region") == "Central India"
    assert generalize_city("Bhubaneswar", "region") == "East India"
    assert generalize_city("Guwahati", "region") == "North East India"
    assert generalize_city("Chandigarh", "region") == "North India"
    assert generalize_city("Port Blair", "state") == "Andaman and Nicobar Islands"
    assert generalize_state("Orissa", "region") == "East India"
    assert generalize_state("Pondicherry", "state") == "Puducherry"


def test_case_insensitive_whitespace_and_spelling_normalization():
    assert generalize_city("  bEnGaLuRu  ", "state") == "Karnataka"
    assert generalize_city("  trivandrum, India ", "state") == "Kerala"
    assert generalize_city("Gurgaon", "state") == "Haryana"
    assert generalize_city("Gurugram", "state") == "Haryana"
    assert generalize_city("Allahabad", "state") == "Uttar Pradesh"
    assert generalize_city("Prayagraj", "state") == "Uttar Pradesh"
    assert generalize_city("  new   delhi ", "exact") == "new delhi"


def test_unknown_and_missing_geographic_values():
    assert generalize_city("Atlantis", "state") == "Other"
    assert generalize_city("London", "region") == "Other"
    assert generalize_city(None, "state") == "Unknown"
    assert generalize_city(float("nan"), "region") == "Unknown"
    assert generalize_city("", "state") == "Unknown"
    assert generalize_city("N/A", "region") == "Unknown"


def test_alternative_column_names_and_original_names_preserved():
    df = pd.DataFrame({
        "Customer_Age": [22, 34, 48],
        "city_name": ["Kochi", "Indore", "Jaipur"],
        "Province": ["Maharashtra", "Orissa", "Assam"],
        "age_years": [19, 25, 61],
        "Location": ["Madurai", "Surat", "Patna"],
    })
    snap = df.copy(deep=True)

    result = apply_generalization(
        df,
        ["Customer_Age", "city_name", "Province", "age_years", "Location"],
        interval=5,
        city_level="region",
    )

    assert list(result.columns) == list(df.columns)
    assert result["Customer_Age"].tolist() == ["20-24", "30-34", "45-49"]
    assert result["age_years"].tolist() == ["15-19", "25-29", "60-64"]
    assert result["city_name"].tolist() == ["South India", "Central India", "West India"]
    assert result["Province"].tolist() == ["West India", "East India", "North East India"]
    assert result["Location"].tolist() == ["South India", "West India", "East India"]
    assert df.equals(snap)


def test_ambiguous_and_unrelated_column_matches_rejected():
    assert identify_generalization_column("Stage") is None
    assert identify_generalization_column("Manager") is None
    assert identify_generalization_column("Usage") is None
    assert identify_generalization_column("Age_Group") is None
    assert classify_generalization_column("age_city") == (None, "ambiguous")
    assert classify_generalization_column("city_state") == (None, "ambiguous")

    support = get_generalization_support(["Customer_Age", "city_state", "Salary"])
    assert support["supported"] == {"Customer_Age": "age"}
    assert support["ambiguous"] == ["city_state"]
    assert support["unsupported"] == ["Salary"]

    df = pd.DataFrame({"city_state": ["Chennai"], "Salary": [30000]})
    out = apply_generalization(df, ["city_state", "Salary"])
    assert out.equals(df)


def test_age_interval_validation_and_edge_cases():
    assert generalize_age(25, interval=5) == "25-29"
    assert generalize_age(-1) == "Unknown"
    assert generalize_age(None) == "Unknown"
    assert generalize_age(True) == "Unknown"
    with pytest.raises(ValueError):
        generalize_age(25, interval=0)


def test_optimization_and_utility_compatibility_with_flexible_columns():
    df = pd.DataFrame({
        "Name": ["A", "B", "C", "D"],
        "Customer_Age": [22, 24, 31, 35],
        "city_name": ["Kochi", "Madurai", "Indore", "Bhopal"],
        "Salary": [25000, 30000, 35000, 40000],
    })
    snap = df.copy(deep=True)
    pii = detect_pii(df)
    strategies = generate_strategies(df, pii)
    assert len(strategies) == 6

    strat_f = strategies["Strategy F - Age + Region Generalization"]
    assert list(strat_f.columns) == list(df.columns)
    assert strat_f["Customer_Age"].tolist() == ["20-29", "20-29", "30-39", "30-39"]
    assert strat_f["city_name"].tolist() == [
        "South India", "South India", "Central India", "Central India"
    ]

    _, ranking = evaluate_generated_strategies(
        df, strategies, ["Customer_Age", "city_name"], k=2
    )
    assert ranking.iloc[0]["Strategy"] == "Strategy F - Age + Region Generalization"
    assert bool(ranking.iloc[0]["Satisfies k"]) is True

    util = evaluate_utility(df, strat_f)
    age_util = util["column_report"].set_index("Column").loc["Customer_Age", "Utility Score (%)"]
    city_util = util["column_report"].set_index("Column").loc["city_name", "Utility Score (%)"]
    assert age_util > 0.0
    assert city_util > 0.0
    assert df.equals(snap)


def test_dnhdd_ut_and_state_aliases_and_region_column():
    assert generalize_city("Daman", "state") == "Dadra and Nagar Haveli and Daman and Diu"
    assert generalize_city("Diu", "region") == "West India"
    assert generalize_city("Silvassa", "region") == "West India"
    assert generalize_state("Daman & Diu", "region") == "West India"
    assert generalize_state("Dadra & Nagar Haveli", "region") == "West India"
    assert generalize_state("TamilNadu", "state") == "Tamil Nadu"
    assert generalize_state("WestBengal", "region") == "East India"

    df = pd.DataFrame({
        "region_name": ["  South   India ", None, "North India, India"],
        "state_name": ["Orissa", "Pondicherry", "TN"],
    })
    out = apply_generalization(df, ["region_name", "state_name"], city_level="region")
    assert out["region_name"].tolist() == ["South India", "Unknown", "North India"]
    assert out["state_name"].tolist() == ["East India", "South India", "South India"]


def test_utility_evaluator_recognizes_normalized_and_aliased_geo():
    orig = pd.DataFrame({
        "City": ["Mumbai, India", "  bEnGaLuRu  "],
        "State": ["Orissa", "TamilNadu"],
    })
    prot = apply_generalization(orig, ["City", "State"], city_level="region")
    util = evaluate_utility(orig, prot)
    report = util["column_report"].set_index("Column")
    assert report.loc["City", "Evaluation Method"] == "Categorical Hierarchy Generalization"
    assert report.loc["State", "Evaluation Method"] == "Categorical Hierarchy Generalization"
    assert report.loc["City", "Utility Score (%)"] == 33.33
    assert report.loc["State", "Utility Score (%)"] == 50.0


def test_generalize_age_non_finite_and_string_numeric():
    assert generalize_age(float("inf")) == "Unknown"
    assert generalize_age(float("-inf")) == "Unknown"
    assert generalize_age(float("nan")) == "Unknown"
    assert generalize_age("25", interval=10) == "20-29"
    assert generalize_age("not_a_number", interval=10) == "Unknown"
