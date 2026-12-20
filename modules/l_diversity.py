import numpy as np
import pandas as pd


def evaluate_l_diversity(
    dataframe,
    quasi_columns,
    sensitive_column,
    l=2
):
    """
    Evaluate distinct l-diversity across equivalence classes.

    Missing (NaN) sensitive values are excluded from distinct-value counts so
    missing data cannot falsely satisfy diversity requirements.
    """

    if dataframe is None or dataframe.empty:
        raise ValueError("Dataset cannot be empty.")

    if not quasi_columns:
        raise ValueError("Select at least one quasi-identifier.")

    if isinstance(l, bool) or not isinstance(l, (int, np.integer)) or l < 2:
        raise ValueError("l must be an integer of at least 2.")

    if sensitive_column in quasi_columns:
        raise ValueError(
            "Sensitive attribute cannot be a quasi-identifier."
        )

    required_columns = list(quasi_columns) + [sensitive_column]

    missing_columns = [
        column for column in required_columns
        if column not in dataframe.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Columns not found: {missing_columns}"
        )

    grouped = dataframe.groupby(
        list(quasi_columns),
        dropna=False,
        observed=True
    )

    group_report = []
    total_missing_sensitive = 0

    for group_values, group in grouped:
        if not isinstance(group_values, tuple):
            group_values = (group_values,)

        sensitive_series = group[sensitive_column]
        missing_count = int(sensitive_series.isna().sum())
        total_missing_sensitive += missing_count

        # Exclude NaN so missing entries are never counted as distinct values
        distinct_values = int(sensitive_series.nunique(dropna=True))

        group_report.append({
            **dict(zip(quasi_columns, group_values)),
            "Group Size": int(len(group)),
            "Distinct Sensitive Values": distinct_values,
            "Missing Sensitive Values": missing_count,
            "Required l": int(l),
            "Satisfies l-Diversity": bool(distinct_values >= l),
        })

    report = pd.DataFrame(group_report)

    total_groups = int(len(report))
    compliant_groups = int(report["Satisfies l-Diversity"].sum()) if total_groups else 0
    non_compliant_groups = total_groups - compliant_groups
    is_l_diverse = (total_groups > 0) and (non_compliant_groups == 0)

    return {
        "l": int(l),
        "is_l_diverse": is_l_diverse,
        "total_groups": total_groups,
        "compliant_groups": compliant_groups,
        "non_compliant_groups": non_compliant_groups,
        "missing_sensitive_count": total_missing_sensitive,
        "group_report": report,
    }
