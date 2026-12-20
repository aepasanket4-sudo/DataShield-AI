import pandas as pd


def get_dataset_summary(df):
    """Return high-level dataset quality statistics."""
    return {
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "missing_cells": int(df.isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "memory_usage_bytes": int(df.memory_usage(deep=True).sum()),
    }


def build_column_profile(df):
    """Build one row of profiling information per column."""
    total_rows = len(df)
    records = []

    for column in df.columns:
        series = df[column]
        missing = int(series.isna().sum())
        unique = int(series.nunique(dropna=True))
        records.append({
            "Column": str(column),
            "Data type": str(series.dtype),
            "Missing": missing,
            "Missing (%)": round((missing / total_rows * 100), 2) if total_rows else 0.0,
            "Unique values": unique,
            "Unique (%)": round((unique / max(total_rows - missing, 1) * 100), 2),
        })

    return pd.DataFrame(records)


def get_numeric_summary(df):
    """Return descriptive statistics for numeric columns."""
    numeric = df.select_dtypes(include="number")
    if numeric.empty:
        return pd.DataFrame()

    summary = numeric.describe().T.reset_index()
    summary = summary.rename(columns={"index": "Column"})
    summary["median"] = numeric.median().values
    summary["missing"] = numeric.isna().sum().values

    ordered = ["Column", "count", "mean", "median", "std", "min", "max", "missing"]
    return summary[ordered].round(3)


def get_categorical_summary(df):
    """List text/category columns, excluding columns with no usable values."""
    categorical = df.select_dtypes(include=["object", "category", "string"])
    rows = []

    for column in categorical.columns:
        series = categorical[column]
        if series.notna().any():
            rows.append({
                "Column": str(column),
                "Non-missing values": int(series.notna().sum()),
                "Unique values": int(series.nunique(dropna=True)),
                "Most common value": str(series.mode(dropna=True).iloc[0])
                if not series.mode(dropna=True).empty else "",
            })

    return pd.DataFrame(
        rows,
        columns=["Column", "Non-missing values", "Unique values", "Most common value"],
    )
