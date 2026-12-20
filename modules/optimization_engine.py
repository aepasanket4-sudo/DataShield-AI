import pandas as pd

from modules.k_anonymity import evaluate_k_anonymity
from modules.utility_evaluator import evaluate_utility, _is_placeholder
from modules.anonymizer import apply_anonymization
from modules.generalizer import (
    apply_generalization,
    identify_generalization_column,
)


def _all_quasi_values_masked(protected_df, quasi_columns):
    """
    Return True when every non-null value across all selected quasi-identifier
    columns is a masked or suppressed placeholder.
    """
    has_any_non_null = False
    for column in quasi_columns:
        non_null = protected_df[column].dropna()
        if non_null.empty:
            continue
        has_any_non_null = True
        if not non_null.map(_is_placeholder).all():
            return False
    return has_any_non_null


def _compute_qi_utility(utility_results, quasi_columns):
    """Return mean retained utility (%) across selected quasi-identifiers."""
    report = utility_results.get("column_report")
    if report is None or report.empty:
        return 0.0
    qi_rows = report[report["Column"].isin(quasi_columns)]
    if qi_rows.empty:
        return 0.0
    return round(float(qi_rows["Utility Score (%)"].mean()), 2)


def evaluate_strategy(
    original_df,
    protected_df,
    quasi_columns,
    k=2
):
    """Evaluate privacy and utility of a protection strategy."""

    if original_df is None or original_df.empty:
        raise ValueError("Original dataset cannot be empty.")

    if protected_df is None or protected_df.empty:
        raise ValueError("Protected dataset cannot be empty.")

    if len(original_df) != len(protected_df):
        raise ValueError("Dataset row counts must match.")

    if list(original_df.columns) != list(protected_df.columns):
        raise ValueError("Dataset columns must match.")

    if not quasi_columns:
        raise ValueError("Select quasi-identifier columns.")

    missing = [
        column for column in quasi_columns
        if column not in protected_df.columns
    ]

    if missing:
        raise ValueError("Invalid quasi-identifier columns.")

    k_results = evaluate_k_anonymity(
        protected_df,
        quasi_columns,
        k
    )

    utility_results = evaluate_utility(
        original_df,
        protected_df
    )

    qi_utility_score = _compute_qi_utility(utility_results, quasi_columns)
    all_qis_masked = _all_quasi_values_masked(protected_df, quasi_columns)

    return {
        "privacy": {
            "requested_k": k_results["requested_k"],
            "achieved_k": k_results["achieved_k"],
            "is_anonymous": k_results["is_anonymous"],
            "total_groups": k_results["total_groups"],
            "at_risk_records": k_results["at_risk_records"],
            "risk_percentage": k_results["risk_percentage"],
        },
        "utility": {
            "overall_score": utility_results["overall_score"],
            "structure_score": utility_results["structure_score"],
            "column_score": utility_results["column_score"],
            "qi_utility_score": qi_utility_score,
            "all_qis_masked": all_qis_masked,
        },
    }


def _build_score_explanation(
    is_compliant,
    all_qis_masked,
    privacy_score,
    utility_score,
    balance_score,
    qi_utility_score,
):
    """Build a concise, explainable justification for a strategy's score."""
    if not is_compliant:
        return (
            f"Does not satisfy requested k-anonymity "
            f"(Privacy {privacy_score:.2f}%, Utility {utility_score:.2f}%, "
            f"Balance {balance_score:.2f}%)."
        )
    if all_qis_masked:
        return (
            f"Meets k-anonymity only by masking/suppressing all quasi-identifier values "
            f"(QI Utility {qi_utility_score:.2f}%, Utility {utility_score:.2f}%)."
        )
    return (
        f"Meets k-anonymity while retaining quasi-identifier data "
        f"(Privacy {privacy_score:.2f}%, Utility {utility_score:.2f}%, "
        f"QI Utility {qi_utility_score:.2f}%, Balance {balance_score:.2f}%)."
    )


def rank_strategies(strategy_results):
    """
    Rank strategies by:
    1. k-anonymity compliance (compliant strategies first)
    2. Balance Score (50% Privacy Score + 50% Utility Score, descending)
    3. QI Utility Score (descending)
    4. Retains QI Data (descending)
    5. Utility Score (descending)
    6. Privacy Score (descending)
    7. Strategy name (alphabetical ascending, deterministic tie-breaker)
    """

    if not strategy_results:
        raise ValueError("No strategies provided.")

    ranked = []

    for name, result in strategy_results.items():
        privacy = result["privacy"]
        utility = result["utility"]

        privacy_score = round(100.0 - float(privacy["risk_percentage"]), 2)
        utility_score = round(float(utility["overall_score"]), 2)
        is_compliant = bool(privacy["is_anonymous"])
        all_qis_masked = bool(utility.get("all_qis_masked", False))
        qi_utility_score = round(
            float(utility.get("qi_utility_score", utility_score)),
            2,
        )

        balance_score = round(
            privacy_score * 0.5 + utility_score * 0.5,
            2,
        )

        explanation = _build_score_explanation(
            is_compliant=is_compliant,
            all_qis_masked=all_qis_masked,
            privacy_score=privacy_score,
            utility_score=utility_score,
            balance_score=balance_score,
            qi_utility_score=qi_utility_score,
        )

        ranked.append({
            "Strategy": name,
            "Privacy Score": privacy_score,
            "Utility Score": utility_score,
            "QI Utility Score": qi_utility_score,
            "Balance Score": balance_score,
            "Achieved k": privacy["achieved_k"],
            "At-Risk Records": privacy["at_risk_records"],
            "Satisfies k": is_compliant,
            "Retains QI Data": not all_qis_masked,
            "Score Explanation": explanation,
        })

    report = pd.DataFrame(ranked)

    report = report.sort_values(
        by=[
            "Satisfies k",
            "Balance Score",
            "QI Utility Score",
            "Retains QI Data",
            "Utility Score",
            "Privacy Score",
            "Strategy",
        ],
        ascending=[False, False, False, False, False, False, True],
    ).reset_index(drop=True)

    report.insert(0, "Rank", range(1, len(report) + 1))

    return report


def _base_actions(columns, pii_columns):
    """Build default masking actions for detected PII columns."""
    return {
        column: (
            "Mask"
            if column in pii_columns
            else "Keep"
        )
        for column in columns
    }


def generate_strategies(original_df, pii_results):
    """
    Generate anonymization strategies with case-insensitive detection of
    Age and City columns while preserving original column names.
    """

    if original_df is None or original_df.empty:
        raise ValueError("Dataset cannot be empty.")

    if pii_results is None:
        raise ValueError("PII results cannot be empty.")

    if not isinstance(pii_results, pd.DataFrame):
        raise ValueError("PII results must be a DataFrame.")

    required_columns = {"Column", "Classification"}

    if not required_columns.issubset(pii_results.columns):
        raise ValueError("Invalid PII results format.")

    columns = original_df.columns.tolist()
    pii_columns = set(pii_results["Column"].tolist())

    # Flexible, case-insensitive matching while preserving original column names
    age_columns = [
        column for column in columns
        if identify_generalization_column(column) == "age"
    ]
    city_columns = [
        column for column in columns
        if identify_generalization_column(column) in {"city", "state"}
    ]

    strategies = {
        "Strategy A - Basic Masking": _base_actions(columns, pii_columns),
        "Strategy B - Age Generalization": _base_actions(columns, pii_columns),
        "Strategy C - State Generalization": _base_actions(columns, pii_columns),
        "Strategy D - Region Generalization": _base_actions(columns, pii_columns),
        "Strategy E - Age + State Generalization": _base_actions(columns, pii_columns),
        "Strategy F - Age + Region Generalization": _base_actions(columns, pii_columns),
    }

    for column in age_columns:
        strategies["Strategy B - Age Generalization"][column] = "Generalize"
        strategies["Strategy E - Age + State Generalization"][column] = "Generalize"
        strategies["Strategy F - Age + Region Generalization"][column] = "Generalize"

    for column in city_columns:
        strategies["Strategy C - State Generalization"][column] = "Generalize"
        strategies["Strategy D - Region Generalization"][column] = "Generalize"
        strategies["Strategy E - Age + State Generalization"][column] = "Generalize"
        strategies["Strategy F - Age + Region Generalization"][column] = "Generalize"

    region_strategies = {
        "Strategy D - Region Generalization",
        "Strategy F - Age + Region Generalization",
    }

    protected_datasets = {}

    for name, actions in strategies.items():
        protected_df = apply_anonymization(
            original_df,
            pii_results,
            actions
        )

        generalize_columns = [
            column for column, action in actions.items()
            if action == "Generalize"
        ]

        if generalize_columns:
            city_level = "region" if name in region_strategies else "state"
            protected_df = apply_generalization(
                protected_df,
                generalize_columns,
                city_level=city_level
            )

        protected_datasets[name] = protected_df

    return protected_datasets


def evaluate_generated_strategies(
    original_df,
    protected_datasets,
    quasi_columns,
    k=2
):
    """Evaluate and rank all generated strategies."""

    if not protected_datasets:
        raise ValueError("No strategies provided.")

    strategy_results = {}

    for name, protected_df in protected_datasets.items():
        results = evaluate_strategy(
            original_df,
            protected_df,
            quasi_columns,
            k
        )
        strategy_results[name] = results

    ranking_report = rank_strategies(strategy_results)

    return strategy_results, ranking_report
