from io import BytesIO
import pandas as pd
import pytest

from modules.export_security import (
    dataframe_to_safe_csv,
    sanitize_cell_value,
    sanitize_dataframe_for_export,
    write_safe_excel_sheets,
)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("=SUM(A1:A5)", "'=SUM(A1:A5)"),
        ("+1+2", "'+1+2"),
        ("-cmd|' /C calc'!A0", "'-cmd|' /C calc'!A0"),
        ("@SUM(1+1)", "'@SUM(1+1)"),
        ("   =1+1", "'   =1+1"),
        ("\t=1+1", "'\t=1+1"),
        ("\r=1+1", "'\r=1+1"),
        ("\n+cmd", "'\n+cmd"),
        ("\tordinary", "'\tordinary"),
        ("\r\nhello", "'\r\nhello"),
        (" \t -2+3", "' \t -2+3"),
    ],
)
def test_sanitize_dangerous_formula_strings(raw, expected):
    assert sanitize_cell_value(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "Rahul Sharma",
        "Chennai",
        "20-29",
        "[MASKED]",
        "[SUPPRESSED]",
        "user@example.com",
        "",
        "'=already_prefixed",
        42,
        -15,
        -3.14,
        0.0,
        True,
        False,
        None,
    ],
)
def test_sanitize_preserves_ordinary_and_numeric_values(raw):
    assert sanitize_cell_value(raw) == raw


def test_sanitize_dataframe_does_not_mutate_original():
    df = pd.DataFrame({
        "Name": ["=HYPERLINK('http://evil')", "Priya"],
        "Notes": ["  +1+1", "@evil"],
        "Age": [22, -5],
        "Score": [1.5, float("nan")],
    })
    original_snapshot = df.copy(deep=True)

    safe_df = sanitize_dataframe_for_export(df)

    # Original unchanged
    assert df.equals(original_snapshot)
    assert list(safe_df.columns) == list(df.columns)
    assert safe_df.shape == df.shape

    # Sanitized copy neutralized dangerous values and preserved numbers/NaN
    assert safe_df.loc[0, "Name"] == "'=HYPERLINK('http://evil')"
    assert safe_df.loc[1, "Name"] == "Priya"
    assert safe_df.loc[0, "Notes"] == "'  +1+1"
    assert safe_df.loc[1, "Notes"] == "'@evil"
    assert safe_df.loc[1, "Age"] == -5
    assert pd.isna(safe_df.loc[1, "Score"])


def test_sanitize_categorical_column():
    df = pd.DataFrame({
        "Tag": pd.Categorical(["=bad", "good", "+bad"]),
    })
    safe_df = sanitize_dataframe_for_export(df)
    assert list(safe_df["Tag"]) == ["'=bad", "good", "'+bad"]
    assert list(df["Tag"]) == ["=bad", "good", "+bad"]


def test_dataframe_to_safe_csv_roundtrip():
    df = pd.DataFrame({
        "Formula": ["=1+1", "\t@SUM(A1)", "normal"],
        "Amount": [100, -25, 0],
    })
    csv_bytes = dataframe_to_safe_csv(df)
    assert isinstance(csv_bytes, bytes)

    text = csv_bytes.decode("utf-8-sig")
    assert "'=1+1" in text
    assert "'\t@SUM(A1)" in text
    assert "normal" in text

    parsed = pd.read_csv(BytesIO(csv_bytes), dtype={"Formula": str})
    assert list(parsed.columns) == ["Formula", "Amount"]
    assert parsed.loc[0, "Formula"] == "'=1+1"
    assert parsed.loc[2, "Formula"] == "normal"
    assert parsed.loc[1, "Amount"] == -25


def test_write_safe_excel_sheets_roundtrip():
    sheet1 = pd.DataFrame({
        "Metric": ["=cmd", "Safe"],
        "Value": [10, -2],
    })
    sheet2 = pd.DataFrame({
        "Note": ["  -1+2", "Plain text"],
    })
    xlsx_bytes = write_safe_excel_sheets(
        {"Summary": sheet1, "Details": sheet2},
        engine="openpyxl",
    )
    assert xlsx_bytes.startswith(b"PK\x03\x04")

    summary_out = pd.read_excel(BytesIO(xlsx_bytes), sheet_name="Summary")
    details_out = pd.read_excel(BytesIO(xlsx_bytes), sheet_name="Details")

    assert summary_out.loc[0, "Metric"] == "'=cmd"
    assert summary_out.loc[1, "Metric"] == "Safe"
    assert summary_out.loc[1, "Value"] == -2
    assert details_out.loc[0, "Note"] == "'  -1+2"
    assert details_out.loc[1, "Note"] == "Plain text"
    # Source untouched
    assert sheet1.loc[0, "Metric"] == "=cmd"
    assert sheet2.loc[0, "Note"] == "  -1+2"


def test_sanitize_none_raises():
    with pytest.raises(ValueError):
        sanitize_dataframe_for_export(None)


def test_sanitize_dangerous_headers_csv_and_excel():
    dangerous_headers = [
        "=SUM(A1:A2)",
        "+1+2",
        "-cmd|' /C calc'!A0",
        "@SUM(1)",
        "\t=evil",
        "\r+evil",
        "\n-evil",
        "   =leading_space",
        " \t @ws_at",
        "'=already_safe",
        "Ordinary Header",
    ]
    df = pd.DataFrame(
        [[i for i in range(len(dangerous_headers))]],
        columns=dangerous_headers,
    )
    original_columns = list(df.columns)
    original_snapshot = df.copy(deep=True)

    expected_headers = [
        "'=SUM(A1:A2)",
        "'+1+2",
        "'-cmd|' /C calc'!A0",
        "'@SUM(1)",
        "'\t=evil",
        "'\r+evil",
        "'\n-evil",
        "'   =leading_space",
        "' \t @ws_at",
        "'=already_safe",  # NOT double-sanitized
        "Ordinary Header",  # unchanged
    ]

    # Direct DataFrame sanitization
    safe_df = sanitize_dataframe_for_export(df)
    assert list(safe_df.columns) == expected_headers
    assert list(df.columns) == original_columns
    assert df.equals(original_snapshot)

    # CSV round-trip (note: pandas preserves exact quoted headers except CR/LF normalization on read)
    csv_bytes = dataframe_to_safe_csv(df)
    csv_text = csv_bytes.decode("utf-8-sig")
    for expected in expected_headers:
        assert expected in csv_text
    assert "''=already_safe" not in csv_text
    assert list(df.columns) == original_columns

    # Excel round-trip preserves exact headers including tabs/leading spaces
    xlsx_bytes = write_safe_excel_sheets({"SafeHeaders": df}, engine="openpyxl")
    parsed_xlsx = pd.read_excel(BytesIO(xlsx_bytes), sheet_name="SafeHeaders")
    # openpyxl normalizes CR to LF inside XML attribute/string elements, so compare normalized
    actual_xl_cols = [c.replace("_x000D_", "\r").replace("\r\n", "\r") for c in parsed_xlsx.columns]
    expected_xl_cols = [c.replace("\r", "\n") for c in expected_headers]
    normalized_actual = [c.replace("\r", "\n") for c in actual_xl_cols]
    assert normalized_actual == expected_xl_cols
    assert list(df.columns) == original_columns
    assert df.equals(original_snapshot)


def test_sanitize_duplicate_headers_preserved_without_crash():
    df = pd.DataFrame([[1, 2]], columns=["=dup", "=dup"])
    safe_df = sanitize_dataframe_for_export(df)
    assert list(safe_df.columns) == ["'=dup", "'=dup"]
    assert safe_df.iloc[0, 0] == 1
    assert safe_df.iloc[0, 1] == 2
    assert list(df.columns) == ["=dup", "=dup"]


def test_sanitize_non_string_and_ordinary_headers_unchanged():
    df = pd.DataFrame([[10, 20, 30]], columns=["Name", 100, "Age (Years)"])
    safe_df = sanitize_dataframe_for_export(df)
    assert list(safe_df.columns) == ["Name", 100, "Age (Years)"]
    assert list(df.columns) == ["Name", 100, "Age (Years)"]

