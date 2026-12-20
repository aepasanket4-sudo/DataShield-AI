import math
import numpy as np
import pandas as pd
from scipy.stats import wasserstein_distance


_FLOAT_TOLERANCE = 1e-12


def _safe_distance(value):
    """Clamp distance to [0.0, 1.0] and prevent NaN/Inf."""
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return 1.0
    if not math.isfinite(numeric):
        return 1.0
    return max(0.0, min(1.0, numeric))


def evaluate_t_closeness(
    dataframe,
    quasi_columns,
    sensitive_column,
    t=0.2
):
    """
    Evaluate t-closeness across equivalence classes.

    - Numerical sensitive attributes (excluding booleans) use Normalized
      Wasserstein-1 Distance: W_1(P_global, P_group) / (max - min).
    - Categorical sensitive attributes (including booleans) use Total
      Variation Distance: 0.5 * sum(|P_global - P_group|).
    - Missing (NaN) sensitive values are excluded from distribution
      comparisons and reported per group. Equivalence classes with no
      observed sensitive values receive worst-case distance 1.0 and fail.
    """

    if dataframe is None or dataframe.empty:
        raise ValueError("Dataset cannot be empty.")

    if not quasi_columns:
        raise ValueError("Select at least one quasi-identifier.")

    if isinstance(t, bool):
        raise ValueError("t must be a number between 0 and 1.")

    try:
        t_float = float(t)
    except (TypeError, ValueError) as exc:
        raise ValueError("t must be a number between 0 and 1.") from exc

    if not math.isfinite(t_float) or t_float < 0.0 or t_float > 1.0:
        raise ValueError("t must be between 0 and 1.")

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

    sensitive_data = dataframe[sensitive_column]
    total_missing_sensitive = int(sensitive_data.isna().sum())
    observed_overall = sensitive_data.dropna()

    if observed_overall.empty:
        raise ValueError(
            "Sensitive attribute contains no non-missing values."
        )

    # Boolean columns are categorical, not numerical
    is_numeric = (
        pd.api.types.is_numeric_dtype(sensitive_data)
        and not pd.api.types.is_bool_dtype(sensitive_data)
    )

    if is_numeric:
        overall_values = observed_overall.to_numpy(dtype=float)

        if not np.isfinite(overall_values).all():
            raise ValueError(
                "Numerical sensitive attribute contains "
                "infinite or invalid values."
            )

        data_range = float(overall_values.max() - overall_values.min())

        if data_range == 0.0:
            raise ValueError(
                "Numerical sensitive attribute must have "
                "a non-zero range."
            )
    else:
        overall_distribution = observed_overall.value_counts(normalize=True)

    grouped = dataframe.groupby(
        list(quasi_columns),
        dropna=False,
        observed=True
    )

    group_report = []

    for group_values, group in grouped:
        if not isinstance(group_values, tuple):
            group_values = (group_values,)

        group_sensitive = group[sensitive_column]
        group_missing = int(group_sensitive.isna().sum())
        group_observed = group_sensitive.dropna()

        if group_observed.empty:
            distance = 1.0
            satisfies = False
            status = "No Observed Sensitive Values"
        elif is_numeric:
            group_values_numeric = group_observed.to_numpy(dtype=float)
            raw_distance = (
                wasserstein_distance(overall_values, group_values_numeric)
                / data_range
            )
            distance = _safe_distance(raw_distance)
            satisfies = bool(distance <= t_float + _FLOAT_TOLERANCE)
            status = "Compliant" if satisfies else "Non-Compliant"
        else:
            group_distribution = group_observed.value_counts(normalize=True)
            all_values = overall_distribution.index.union(group_distribution.index)
            overall = overall_distribution.reindex(all_values, fill_value=0.0)
            local = group_distribution.reindex(all_values, fill_value=0.0)
            raw_distance = 0.5 * (overall - local).abs().sum()
            distance = _safe_distance(raw_distance)
            satisfies = bool(distance <= t_float + _FLOAT_TOLERANCE)
            status = "Compliant" if satisfies else "Non-Compliant"

        group_report.append({
            **dict(zip(quasi_columns, group_values)),
            "Group Size": int(len(group)),
            "Missing Sensitive Values": group_missing,
            "t-Distance": round(float(distance), 4),
            "Required t": t_float,
            "Satisfies t-Closeness": satisfies,
            "Status": status,
        })

    report = pd.DataFrame(group_report)

    total_groups = int(len(report))
    compliant_groups = int(report["Satisfies t-Closeness"].sum()) if total_groups else 0
    non_compliant_groups = total_groups - compliant_groups

    return {
        "t": t_float,
        "is_t_close": (total_groups > 0) and (non_compliant_groups == 0),
        "total_groups": total_groups,
        "compliant_groups": compliant_groups,
        "non_compliant_groups": non_compliant_groups,
        "missing_sensitive_count": total_missing_sensitive,
        "sensitive_type": "Numerical" if is_numeric else "Categorical",
        "distance_method": (
            "Normalized Wasserstein Distance"
            if is_numeric
            else "Total Variation Distance"
        ),
        "group_report": report,
    }
