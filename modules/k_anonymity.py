
import numpy as np
import pandas as pd


def evaluate_k_anonymity(dataframe, quasi_columns, k=2):
    """
    Evaluate k-anonymity using selected quasi-identifier columns.

    Each equivalence class contains records with identical
    quasi-identifier combinations.
    """

    if dataframe is None or not isinstance(dataframe, pd.DataFrame) or dataframe.empty:
        raise ValueError("The dataset is empty.")

    if not quasi_columns:
        raise ValueError("Select at least one quasi-identifier.")

    if isinstance(k, bool) or not isinstance(k, (int, np.integer)) or k < 1:
        raise ValueError("k must be an integer of at least 1.")

    k = int(k)

    invalid_columns = [
        column for column in quasi_columns
        if column not in dataframe.columns
    ]

    if invalid_columns:
        raise ValueError(
            f"Invalid columns: {', '.join(invalid_columns)}"
        )

    # Create groups using the selected quasi-identifiers.
    # Missing values are treated as a groupable value.
    group_sizes = (
        dataframe.groupby(
            quasi_columns,
            dropna=False
        )
        .size()
        .reset_index(name="Group Size")
    )

    # Map each record to its equivalence class size.
    record_sizes = (
        dataframe.groupby(
            quasi_columns,
            dropna=False
        )[quasi_columns[0]]
        .transform("size")
    )

    # Records belonging to groups smaller than k
    at_risk_mask = record_sizes < k

    at_risk_records = int(at_risk_mask.sum())
    total_records = len(dataframe)

    achieved_k = int(record_sizes.min())

    is_anonymous = achieved_k >= k

    risk_percentage = round(
        at_risk_records / total_records * 100,
        2
    )

    protected_percentage = round(
        100 - risk_percentage,
        2
    )

    # Add record-level results for inspection.
    record_report = dataframe[quasi_columns].copy()

    record_report["Equivalence Class Size"] = (
        record_sizes.to_numpy()
    )

    record_report["Status"] = [
        "At Risk" if size < k else "Protected Group"
        for size in record_sizes
    ]

    # Summary of equivalence classes
    group_sizes["Status"] = group_sizes["Group Size"].apply(
        lambda size: (
            "At Risk" if size < k else "Protected Group"
        )
    )

    return {
        "requested_k": k,
        "achieved_k": achieved_k,
        "is_anonymous": is_anonymous,
        "total_records": total_records,
        "total_groups": len(group_sizes),
        "at_risk_records": at_risk_records,
        "protected_records": total_records - at_risk_records,
        "risk_percentage": risk_percentage,
        "protected_percentage": protected_percentage,
        "quasi_columns": quasi_columns,
        "group_report": group_sizes,
        "record_report": record_report
    }
