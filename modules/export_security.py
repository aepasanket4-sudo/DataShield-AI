"""
Export sanitization helpers to protect CSV and Excel downloads against
spreadsheet formula injection (CWE-1236).

Any string cell or column header that begins with a dangerous spreadsheet
formula prefix ('=', '+', '-', '@'), or with leading whitespace/control
characters such as tab, CR, LF, vertical tab, or form feed followed by one of
those prefixes (or beginning directly with tab/CR/LF), is prefixed with a
single quote (') so spreadsheet applications render it as literal text instead
of evaluating it as a formula.

Numeric values (int, float, bool), missing values (NaN/None), ordinary text,
ordinary headers, column order, and the original in-memory DataFrame remain
untouched.
"""

from io import BytesIO
import pandas as pd


_FORMULA_PREFIX_CHARS = ("=", "+", "-", "@")
_LEADING_WHITESPACE_CHARS = " \t\r\n\x0b\x0c"
_DANGEROUS_DIRECT_PREFIX_CHARS = ("\t", "\r", "\n")


def sanitize_cell_value(value):
    """
    Neutralize potential spreadsheet formula injection in a single cell or
    column-header value.

    Only string values are inspected and prefixed; numeric values, booleans,
    timestamps, and missing values are returned unchanged. Already-prefixed
    strings starting with a single quote are not double-prefixed.
    """
    if not isinstance(value, str):
        return value

    if value == "":
        return value

    # Tab, CR, or LF at the very start of a cell/header can trigger formula parsing
    if value.startswith(_DANGEROUS_DIRECT_PREFIX_CHARS):
        return "'" + value

    stripped = value.lstrip(_LEADING_WHITESPACE_CHARS)
    if stripped and stripped.startswith(_FORMULA_PREFIX_CHARS):
        return "'" + value

    return value


def _sanitize_columns(columns):
    """
    Return a sanitized copy of a DataFrame column index without mutating the
    input index, preserving order and non-string labels.
    """
    if isinstance(columns, pd.MultiIndex):
        return pd.MultiIndex.from_tuples(
            [tuple(sanitize_cell_value(level) for level in col) for col in columns],
            names=[sanitize_cell_value(name) for name in columns.names],
        )

    sanitized = [sanitize_cell_value(col) for col in columns]
    return pd.Index(sanitized, name=sanitize_cell_value(columns.name))


def sanitize_dataframe_for_export(dataframe):
    """
    Return a deep copy of `dataframe` with both column headers and string cells
    sanitized against spreadsheet formula injection. Row order, column order,
    numeric dtypes, and the original in-memory DataFrame remain untouched.
    """
    if dataframe is None:
        raise ValueError("Cannot export None as a dataset.")

    safe_df = dataframe.copy(deep=True)
    safe_df.columns = _sanitize_columns(safe_df.columns)

    for column_idx in range(len(safe_df.columns)):
        series = safe_df.iloc[:, column_idx]
        if (
            pd.api.types.is_object_dtype(series)
            or pd.api.types.is_string_dtype(series)
            or isinstance(series.dtype, pd.CategoricalDtype)
        ):
            if isinstance(series.dtype, pd.CategoricalDtype):
                sanitized_cats = [sanitize_cell_value(c) for c in series.cat.categories]
                if sanitized_cats != list(series.cat.categories):
                    safe_df.isetitem(
                        column_idx,
                        series.cat.rename_categories(sanitized_cats),
                    )
            else:
                safe_df.isetitem(column_idx, series.map(sanitize_cell_value))

    return safe_df


def dataframe_to_safe_csv(dataframe, index=False, encoding="utf-8-sig"):
    """
    Serialize `dataframe` to formula-injection-safe CSV bytes (headers and
    cells) without mutating the input DataFrame.
    """
    safe_df = sanitize_dataframe_for_export(dataframe)
    return safe_df.to_csv(index=index).encode(encoding)


def write_safe_excel_sheets(sheets, engine="openpyxl"):
    """
    Write a mapping of `{sheet_name: DataFrame}` to formula-injection-safe
    Excel (.xlsx) bytes (headers and cells) without mutating any input DataFrame.
    """
    report_buffer = BytesIO()
    with pd.ExcelWriter(report_buffer, engine=engine) as writer:
        for sheet_name, df in sheets.items():
            safe_df = sanitize_dataframe_for_export(df)
            safe_df.to_excel(
                writer,
                sheet_name=sheet_name,
                index=False,
            )
    return report_buffer.getvalue()
