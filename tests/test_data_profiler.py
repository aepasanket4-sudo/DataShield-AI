import pandas as pd

from modules.data_profiler import (
    build_column_profile,
    get_dataset_summary,
    get_numeric_summary,
    get_categorical_summary,
)


def sample_df():
    return pd.DataFrame({
        "age": [30, 20, 30, None],
        "city": ["Chennai", "Madurai", "Chennai", "Delhi"],
    })


def test_dataset_summary():
    result = get_dataset_summary(sample_df())
    assert result["rows"] == 4
    assert result["columns"] == 2
    assert result["missing_cells"] == 1
    assert result["duplicate_rows"] == 1


def test_column_profile():
    result = build_column_profile(sample_df())
    age = result[result["Column"] == "age"].iloc[0]
    assert age["Missing"] == 1
    assert age["Unique values"] == 2


def test_numeric_summary():
    result = get_numeric_summary(sample_df())
    assert "median" in result.columns
    assert result.loc[result["Column"] == "age", "median"].iloc[0] == 30


def test_categorical_summary():
    result = get_categorical_summary(sample_df())
    assert result.loc[0, "Column"] == "city"
    assert result.loc[0, "Unique values"] == 3
