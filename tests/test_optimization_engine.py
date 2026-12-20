
import pandas as pd

from modules.optimization_engine import (
    evaluate_strategy,
    rank_strategies,
    generate_strategies,
    evaluate_generated_strategies,
)


def test_evaluate_strategy():
    original = pd.DataFrame({
        "Age": [22, 24, 25],
        "City": ["Chennai", "Chennai", "Chennai"]
    })

    protected = pd.DataFrame({
        "Age": ["20-29", "20-29", "20-29"],
        "City": ["South India", "South India", "South India"]
    })

    result = evaluate_strategy(
        original,
        protected,
        ["Age", "City"],
        k=2
    )

    assert result["privacy"]["achieved_k"] == 3
    assert result["privacy"]["is_anonymous"] is True
    assert result["privacy"]["risk_percentage"] == 0

    assert 0 <= result["utility"]["overall_score"] <= 100


def test_rank_strategies():
    strategies = {
        "Strategy A": {
            "privacy": {
                "risk_percentage": 0,
                "achieved_k": 3,
                "at_risk_records": 0,
                "is_anonymous": True,
            },
            "utility": {
                "overall_score": 80,
            },
        },
        "Strategy B": {
            "privacy": {
                "risk_percentage": 50,
                "achieved_k": 1,
                "at_risk_records": 2,
                "is_anonymous": False,
            },
            "utility": {
                "overall_score": 90,
            },
        },
    }

    result = rank_strategies(strategies)

    assert result.iloc[0]["Strategy"] == "Strategy A"
    assert result.iloc[0]["Balance Score"] == 90


def test_generate_strategies():
    from modules.pii_detector import detect_pii

    df = pd.DataFrame({
        "Name": ["Rahul", "Priya", "Arjun"],
        "Email": [
            "rahul@gmail.com",
            "priya@gmail.com",
            "arjun@gmail.com"
        ],
        "Age": [22, 24, 25],
        "City": ["Chennai", "Hyderabad", "Bangalore"]
    })

    pii_results = detect_pii(df)

    strategies = generate_strategies(
        df,
        pii_results
    )

    assert len(strategies) == 6

    assert (
        strategies[
            "Strategy B - Age Generalization"
        ]["Age"].tolist()
        == ["20-29", "20-29", "20-29"]
    )

    assert (
        strategies[
            "Strategy C - State Generalization"
        ]["City"].tolist()
        == ["Tamil Nadu", "Telangana", "Karnataka"]
    )

    assert (
        strategies[
            "Strategy D - Region Generalization"
        ]["City"].tolist()
        == ["South India", "South India", "South India"]
    )

    assert (
        strategies[
            "Strategy E - Age + State Generalization"
        ]["Age"].tolist()
        == ["20-29", "20-29", "20-29"]
    )
    assert (
        strategies[
            "Strategy E - Age + State Generalization"
        ]["City"].tolist()
        == ["Tamil Nadu", "Telangana", "Karnataka"]
    )

    assert (
        strategies[
            "Strategy F - Age + Region Generalization"
        ]["Age"].tolist()
        == ["20-29", "20-29", "20-29"]
    )
    assert (
        strategies[
            "Strategy F - Age + Region Generalization"
        ]["City"].tolist()
        == ["South India", "South India", "South India"]
    )

    assert df["Age"].tolist() == [22, 24, 25]


def test_evaluate_generated_strategies():
    from modules.pii_detector import detect_pii

    df = pd.DataFrame({
        "Name": ["Rahul", "Priya", "Arjun"],
        "Email": [
            "rahul@gmail.com",
            "priya@gmail.com",
            "arjun@gmail.com"
        ],
        "Age": [22, 24, 25],
        "City": ["Chennai", "Hyderabad", "Bangalore"],
        "Salary": [25000, 30000, 35000]
    })

    pii_results = detect_pii(df)

    strategies = generate_strategies(
        df,
        pii_results
    )

    results, ranking = evaluate_generated_strategies(
        df,
        strategies,
        ["Age", "City"],
        k=2
    )

    assert len(results) == 6
    assert len(ranking) == 6

    assert "Strategy" in ranking.columns
    assert "Privacy Score" in ranking.columns
    assert "Utility Score" in ranking.columns
    assert "Balance Score" in ranking.columns
    assert "QI Utility Score" in ranking.columns
    assert "Rank" in ranking.columns
    assert "Retains QI Data" in ranking.columns
    assert "Score Explanation" in ranking.columns

    # Compliant strategies that retain QI data rank first, and Balance Score
    # is monotonic non-increasing within each (Satisfies k, Retains QI Data) tier.
    assert ranking["Balance Score"].is_monotonic_decreasing
    assert ranking.iloc[0]["Strategy"] == "Strategy F - Age + Region Generalization"

def test_rank_strategies_prioritizes_privacy_compliance():

    strategy_results = {
        "High Utility - Fails Privacy": {
            "privacy": {
                "risk_percentage": 50,
                "achieved_k": 1,
                "at_risk_records": 2,
                "is_anonymous": False,
            },
            "utility": {
                "overall_score": 95,
            },
        },

        "Lower Utility - Passes Privacy": {
            "privacy": {
                "risk_percentage": 0,
                "achieved_k": 3,
                "at_risk_records": 0,
                "is_anonymous": True,
            },
            "utility": {
                "overall_score": 60,
            },
        },
    }

    ranking = rank_strategies(strategy_results)

    assert (
        ranking.iloc[0]["Strategy"]
        == "Lower Utility - Passes Privacy"
    )

    assert ranking.iloc[0]["Satisfies k"] == True
    assert ranking.iloc[1]["Satisfies k"] == False


def test_generate_strategies_lowercase_columns():
    from modules.pii_detector import detect_pii

    df = pd.DataFrame({
        "name": ["Rahul", "Priya", "Arjun"],
        "age": [22, 24, 25],
        "city": ["Chennai", "Hyderabad", "Bangalore"],
    })
    pii_results = detect_pii(df)
    strategies = generate_strategies(df, pii_results)

    assert list(strategies["Strategy E - Age + State Generalization"].columns) == [
        "name", "age", "city"
    ]
    assert strategies["Strategy B - Age Generalization"]["age"].tolist() == [
        "20-29", "20-29", "20-29"
    ]
    assert strategies["Strategy C - State Generalization"]["city"].tolist() == [
        "Tamil Nadu", "Telangana", "Karnataka"
    ]
    assert strategies["Strategy F - Age + Region Generalization"]["age"].tolist() == [
        "20-29", "20-29", "20-29"
    ]
    assert strategies["Strategy F - Age + Region Generalization"]["city"].tolist() == [
        "South India", "South India", "South India"
    ]


def test_generate_strategies_mixed_case_columns():
    from modules.pii_detector import detect_pii

    df = pd.DataFrame({
        "aGe": [22, 24, 35, 38],
        "CiTy": ["Chennai", "Hyderabad", "Mumbai", "Pune"],
    })
    pii_results = detect_pii(df)
    strategies = generate_strategies(df, pii_results)

    combined_state = strategies["Strategy E - Age + State Generalization"]
    assert list(combined_state.columns) == ["aGe", "CiTy"]
    assert combined_state["aGe"].tolist() == ["20-29", "20-29", "30-39", "30-39"]
    assert combined_state["CiTy"].tolist() == [
        "Tamil Nadu", "Telangana", "Maharashtra", "Maharashtra"
    ]


def test_generate_strategies_missing_optional_columns():
    from modules.pii_detector import detect_pii

    df = pd.DataFrame({
        "Name": ["Rahul", "Priya"],
        "Salary": [25000, 30000],
    })
    pii_results = detect_pii(df)
    strategies = generate_strategies(df, pii_results)
    assert len(strategies) == 6
    for strat_df in strategies.values():
        assert list(strat_df.columns) == ["Name", "Salary"]


def test_rank_strategies_prefers_qi_retention_and_deterministic_ties():
    strategy_results = {
        "All Masked": {
            "privacy": {
                "risk_percentage": 0,
                "achieved_k": 4,
                "at_risk_records": 0,
                "is_anonymous": True,
            },
            "utility": {
                "overall_score": 50,
                "qi_utility_score": 0,
                "all_qis_masked": True,
            },
        },
        "Generalized B": {
            "privacy": {
                "risk_percentage": 0,
                "achieved_k": 2,
                "at_risk_records": 0,
                "is_anonymous": True,
            },
            "utility": {
                "overall_score": 50,
                "qi_utility_score": 40,
                "all_qis_masked": False,
            },
        },
        "Generalized A": {
            "privacy": {
                "risk_percentage": 0,
                "achieved_k": 2,
                "at_risk_records": 0,
                "is_anonymous": True,
            },
            "utility": {
                "overall_score": 50,
                "qi_utility_score": 40,
                "all_qis_masked": False,
            },
        },
    }

    ranking = rank_strategies(strategy_results)
    assert ranking["Strategy"].tolist() == [
        "Generalized A",
        "Generalized B",
        "All Masked",
    ]
    assert ranking["Rank"].tolist() == [1, 2, 3]
    assert bool(ranking.loc[2, "Retains QI Data"]) is False
    assert "masking/suppressing all quasi-identifier" in ranking.loc[2, "Score Explanation"]


def test_rank_non_compliant_prefers_higher_balance_over_qi_retention():
    """
    A non-compliant strategy with 0% privacy and lower Balance Score must not
    outrank another non-compliant strategy with a higher Balance Score simply
    because it retains QI data.
    """
    strategy_results = {
        "Non-Compliant QI Retained Low Balance": {
            "privacy": {
                "risk_percentage": 100,
                "achieved_k": 1,
                "at_risk_records": 4,
                "is_anonymous": False,
            },
            "utility": {
                "overall_score": 33.33,
                "qi_utility_score": 16.66,
                "all_qis_masked": False,
            },
        },
        "Non-Compliant Better Balance": {
            "privacy": {
                "risk_percentage": 50,
                "achieved_k": 1,
                "at_risk_records": 2,
                "is_anonymous": False,
            },
            "utility": {
                "overall_score": 20.0,
                "qi_utility_score": 0.0,
                "all_qis_masked": True,
            },
        },
    }

    ranking = rank_strategies(strategy_results)
    assert ranking["Strategy"].tolist() == [
        "Non-Compliant Better Balance",
        "Non-Compliant QI Retained Low Balance",
    ]
    assert ranking.loc[0, "Balance Score"] == 35.0
    assert ranking.loc[1, "Balance Score"] == round(33.33 * 0.5, 2)


def test_rank_compliant_always_above_non_compliant():
    strategy_results = {
        "Non-Compliant High Balance": {
            "privacy": {
                "risk_percentage": 20,
                "achieved_k": 1,
                "at_risk_records": 1,
                "is_anonymous": False,
            },
            "utility": {
                "overall_score": 90.0,
                "qi_utility_score": 85.0,
                "all_qis_masked": False,
            },
        },
        "Compliant Lower Balance": {
            "privacy": {
                "risk_percentage": 0,
                "achieved_k": 2,
                "at_risk_records": 0,
                "is_anonymous": True,
            },
            "utility": {
                "overall_score": 30.0,
                "qi_utility_score": 20.0,
                "all_qis_masked": False,
            },
        },
    }

    ranking = rank_strategies(strategy_results)
    assert ranking["Strategy"].tolist() == [
        "Compliant Lower Balance",
        "Non-Compliant High Balance",
    ]
    assert bool(ranking.loc[0, "Satisfies k"]) is True
    assert bool(ranking.loc[1, "Satisfies k"]) is False


def test_rank_equal_scores_deterministic_regardless_of_input_order():
    entry = lambda: {
        "privacy": {
            "risk_percentage": 0,
            "achieved_k": 2,
            "at_risk_records": 0,
            "is_anonymous": True,
        },
        "utility": {
            "overall_score": 60.0,
            "qi_utility_score": 50.0,
            "all_qis_masked": False,
        },
    }
    order1 = {"Strategy Z": entry(), "Strategy M": entry(), "Strategy A": entry()}
    order2 = {"Strategy M": entry(), "Strategy A": entry(), "Strategy Z": entry()}

    ranking1 = rank_strategies(order1)
    ranking2 = rank_strategies(order2)

    assert ranking1["Strategy"].tolist() == ["Strategy A", "Strategy M", "Strategy Z"]
    assert ranking2["Strategy"].tolist() == ["Strategy A", "Strategy M", "Strategy Z"]
    assert ranking1["Rank"].tolist() == [1, 2, 3]
