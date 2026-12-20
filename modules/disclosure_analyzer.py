import pandas as pd


def analyze_sensitive_disclosure(
    dataframe,
    quasi_columns,
    sensitive_column
):
    """
    Identify equivalence classes where all observed (non-missing) sensitive
    attribute values are identical (homogeneity disclosure risk).

    Missing (NaN) sensitive values are excluded from distinct-value counts so
    a single known value mixed with NaN is properly flagged as exposed, and an
    all-missing group is reported as 'No Observed Values' rather than falsely
    claiming disclosure.
    """

    if dataframe is None or dataframe.empty:
        raise ValueError("Dataset cannot be empty.")

    if not quasi_columns:
        raise ValueError("Select at least one quasi-identifier.")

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

    total_records = int(len(dataframe))
    exposed_records = 0
    total_missing_sensitive = 0

    for group_values, group in grouped:
        if not isinstance(group_values, tuple):
            group_values = (group_values,)

        sensitive_series = group[sensitive_column]
        missing_count = int(sensitive_series.isna().sum())
        total_missing_sensitive += missing_count

        # Exclude NaN so missing data never masks homogeneity risk
        distinct_values = int(sensitive_series.nunique(dropna=True))
        group_size = int(len(group))

        if distinct_values == 1:
            is_disclosed = True
            risk_label = "High"
            exposed_records += group_size
        elif distinct_values == 0:
            is_disclosed = False
            risk_label = "No Observed Values"
        else:
            is_disclosed = False
            risk_label = "Lower"

        group_report.append({
            **dict(zip(quasi_columns, group_values)),
            "Group Size": group_size,
            "Distinct Sensitive Values": distinct_values,
            "Missing Sensitive Values": missing_count,
            "Disclosure Risk": risk_label,
            "Sensitive Attribute Disclosed": is_disclosed,
        })

    report = pd.DataFrame(group_report)

    disclosure_percentage = (
        round((exposed_records / total_records) * 100.0, 2)
        if total_records > 0
        else 0.0
    )

    return {
        "total_records": total_records,
        "total_groups": int(len(report)),
        "exposed_records": exposed_records,
        "safe_records": total_records - exposed_records,
        "missing_sensitive_count": total_missing_sensitive,
        "disclosure_percentage": disclosure_percentage,
        "group_report": report,
    }
