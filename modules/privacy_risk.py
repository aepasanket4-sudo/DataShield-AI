
import pandas as pd


def assess_privacy_risk(dataframe, pii_results):
    """
    Calculate an explainable preliminary privacy risk score.

    Maximum score: 100

    Direct identifiers: 30 points
    Quasi-identifiers: 30 points
    Sensitive attributes: 20 points
    Quasi-identifier uniqueness: 20 points
    """

    # Validate inputs
    if dataframe is None or not isinstance(dataframe, pd.DataFrame):
        raise ValueError("A valid dataset DataFrame is required.")

    # Extract classified columns from PII results
    if pii_results is None or (
        isinstance(pii_results, pd.DataFrame) and pii_results.empty
    ):
        direct_columns = []
        quasi_columns = []
        sensitive_columns = []

    elif not isinstance(pii_results, pd.DataFrame):
        raise ValueError("PII results must be a DataFrame or None.")

    elif not {"Column", "Classification"}.issubset(pii_results.columns):
        raise ValueError("PII results must include 'Column' and 'Classification' columns.")

    else:
        classified = pii_results[
            ["Column", "Classification"]
        ].drop_duplicates()

        direct_columns = classified.loc[
            classified["Classification"] == "Direct Identifier",
            "Column"
        ].tolist()

        quasi_columns = classified.loc[
            classified["Classification"] == "Quasi-Identifier",
            "Column"
        ].tolist()

        sensitive_columns = classified.loc[
            classified["Classification"] == "Sensitive Attribute",
            "Column"
        ].tolist()

    # Avoid counting columns that are not in the dataset
    direct_columns = [
        c for c in direct_columns if c in dataframe.columns
    ]

    quasi_columns = [
        c for c in quasi_columns if c in dataframe.columns
    ]

    sensitive_columns = [
        c for c in sensitive_columns if c in dataframe.columns
    ]

    # Calculate risk components
    direct_score = min(len(direct_columns) * 10, 30)

    quasi_score = min(len(quasi_columns) * 10, 30)

    sensitive_score = min(len(sensitive_columns) * 10, 20)

    # Calculate uniqueness of combined quasi-identifiers
    uniqueness_score = 0
    unique_percentage = 0

    if quasi_columns and len(dataframe) > 0:

        group_sizes = dataframe.groupby(
            quasi_columns,
            dropna=False
        ).size()

        unique_records = int(
            group_sizes[group_sizes == 1].sum()
        )

        unique_percentage = round(
            unique_records / len(dataframe) * 100,
            2
        )

        uniqueness_score = round(
            unique_percentage / 100 * 20
        )

    # Total risk score
    total_score = min(
        direct_score
        + quasi_score
        + sensitive_score
        + uniqueness_score,
        100
    )

    # Risk classification
    if total_score >= 75:
        risk_level = "Critical"
    elif total_score >= 50:
        risk_level = "High"
    elif total_score >= 25:
        risk_level = "Moderate"
    else:
        risk_level = "Low"

    # Explainable risk breakdown
    factors = pd.DataFrame([
        {
            "Risk Factor": "Direct Identifiers",
            "Detected Columns": len(direct_columns),
            "Score": direct_score,
            "Maximum Score": 30,
            "Explanation": (
                ", ".join(direct_columns)
                if direct_columns else "No direct identifiers detected"
            )
        },
        {
            "Risk Factor": "Quasi-Identifiers",
            "Detected Columns": len(quasi_columns),
            "Score": quasi_score,
            "Maximum Score": 30,
            "Explanation": (
                ", ".join(quasi_columns)
                if quasi_columns else "No quasi-identifiers detected"
            )
        },
        {
            "Risk Factor": "Sensitive Attributes",
            "Detected Columns": len(sensitive_columns),
            "Score": sensitive_score,
            "Maximum Score": 20,
            "Explanation": (
                ", ".join(sensitive_columns)
                if sensitive_columns else "No sensitive attributes detected"
            )
        },
        {
            "Risk Factor": "Quasi-Identifier Uniqueness",
            "Detected Columns": len(quasi_columns),
            "Score": uniqueness_score,
            "Maximum Score": 20,
            "Explanation": (
                f"{unique_percentage}% of records have unique "
                "quasi-identifier combinations"
                if quasi_columns else "No quasi-identifiers available"
            )
        }
    ])

    return {
        "score": total_score,
        "level": risk_level,
        "factors": factors,
        "unique_percentage": unique_percentage,
        "direct_columns": direct_columns,
        "quasi_columns": quasi_columns,
        "sensitive_columns": sensitive_columns
    }
