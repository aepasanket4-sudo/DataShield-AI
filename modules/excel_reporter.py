"""
Comprehensive Excel Privacy Assessment Report generator for DataShield AI.

Generates a multi-sheet .xlsx workbook containing:
  1. Executive Summary
  2. Dataset Profile
  3. PII Detection
  4. Privacy Risk Assessment
  5. Anonymization Details
  6. Privacy Utility Evaluation
  7. k-Anonymity Analysis
  8. Advanced Privacy Analysis
  9. Optimization Results
 10. Privacy Compliance
 11. Compliance Summary          (legacy preserved sheet)
 12. K Anonymity                 (legacy preserved sheet)
 13. L Diversity                 (legacy preserved sheet)
 14. T Closeness                 (legacy preserved sheet)
 15. Disclosure Analysis         (legacy preserved sheet)

Security guarantees:
- Reuses `modules.export_security.sanitize_cell_value` and
  `sanitize_dataframe_for_export` on every header and cell value to prevent
  spreadsheet formula injection (CWE-1236).
- Never mutates input DataFrames or result dictionaries.
- Never fabricates missing metrics or reports unavailable analyses as 0/Failed.
- Redacts raw sensitive/PII example values in categorical profiling summaries.
"""

from datetime import datetime
from io import BytesIO
import math

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from modules.data_profiler import (
    build_column_profile,
    get_categorical_summary,
    get_dataset_summary,
    get_numeric_summary,
)
from modules.export_security import (
    sanitize_cell_value,
    sanitize_dataframe_for_export,
)
from modules.generalizer import identify_generalization_column


NOT_RUN = "Not Run"
NOT_AVAILABLE = "Not Available"
NOT_APPLICABLE = "Not Applicable"
NOT_APPLIED = "Not Applied"

# DataShield AI emerald brand palette
_BRAND_GREEN = "059669"
_HEADER_BG = "D1FAE5"
_HEADER_FG = "064E3B"
_SECTION_BG = "F1F5F9"
_SECTION_FG = "0F172A"
_PASS_BG = "DCFCE7"
_PASS_FG = "166534"
_FAIL_BG = "FEE2E2"
_FAIL_FG = "991B1B"
_MUTED_BG = "F8FAFC"
_MUTED_FG = "475569"
_BORDER_COLOR = "CBD5E1"

_THIN_SIDE = Side(style="thin", color=_BORDER_COLOR)
_CELL_BORDER = Border(
    left=_THIN_SIDE,
    right=_THIN_SIDE,
    top=_THIN_SIDE,
    bottom=_THIN_SIDE,
)
_TITLE_FONT = Font(bold=True, size=14, color="FFFFFF")
_TITLE_FILL = PatternFill("solid", fgColor=_BRAND_GREEN)
_SUBTITLE_FONT = Font(italic=True, size=10, color=_MUTED_FG)
_SECTION_FONT = Font(bold=True, size=11, color=_SECTION_FG)
_SECTION_FILL = PatternFill("solid", fgColor=_SECTION_BG)
_HEADER_FONT = Font(bold=True, size=10, color=_HEADER_FG)
_HEADER_FILL = PatternFill("solid", fgColor=_HEADER_BG)
_PASS_FILL = PatternFill("solid", fgColor=_PASS_BG)
_PASS_FONT = Font(bold=True, color=_PASS_FG)
_FAIL_FILL = PatternFill("solid", fgColor=_FAIL_BG)
_FAIL_FONT = Font(bold=True, color=_FAIL_FG)
_MUTED_FILL = PatternFill("solid", fgColor=_MUTED_BG)
_MUTED_FONT = Font(italic=True, color=_MUTED_FG)

_WRAP_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
_WRAP_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
_RIGHT_ALIGN = Alignment(horizontal="right", vertical="center")


def _safe_excel_value(value):
    """Convert pandas/numpy scalars safely and neutralize formula injection."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return value
    if isinstance(value, datetime):
        return value
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            return NOT_AVAILABLE
        return value
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    if isinstance(value, str):
        return sanitize_cell_value(value)
    # Convert numpy scalars / other objects cleanly
    item = getattr(value, "item", None)
    if callable(item):
        try:
            return _safe_excel_value(item())
        except Exception:
            pass
    return sanitize_cell_value(str(value))


def _style_status_cell(cell, raw_value):
    """Apply subtle status fill/font for readability."""
    if not isinstance(raw_value, str):
        return
    lower = raw_value.strip().lower()
    if lower in {"passed", "compliant", "pass", "yes", "applied", "true"}:
        cell.fill = _PASS_FILL
        cell.font = _PASS_FONT
    elif lower in {"failed", "non-compliant", "fail", "high", "critical", "at risk"}:
        cell.fill = _FAIL_FILL
        cell.font = _FAIL_FONT
    elif lower in {"not run", "not available", "not applicable", "not applied"}:
        cell.fill = _MUTED_FILL
        cell.font = _MUTED_FONT


def _add_banner(ws, title, subtitle=None, min_cols=4):
    """Add DataShield AI emerald title banner at the top of a sheet."""
    ws.cell(row=1, column=1, value=_safe_excel_value(title))
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=min_cols)
    for col in range(1, min_cols + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = _TITLE_FONT
        cell.fill = _TITLE_FILL
        cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 28

    next_row = 2
    if subtitle:
        ws.cell(row=2, column=1, value=_safe_excel_value(subtitle))
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=min_cols)
        cell = ws.cell(row=2, column=1)
        cell.font = _SUBTITLE_FONT
        cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[2].height = 18
        next_row = 3
    return next_row + 1


def _add_section_heading(ws, row, text, span_cols=4):
    ws.cell(row=row, column=1, value=_safe_excel_value(text))
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=span_cols)
    for col in range(1, span_cols + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = _SECTION_FONT
        cell.fill = _SECTION_FILL
        cell.border = _CELL_BORDER
        cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[row].height = 21
    return row + 1


def _write_dataframe_table(ws, start_row, df, add_filter=False):
    """
    Write a sanitized DataFrame starting at `start_row`.
    Returns `(next_empty_row, header_row_index, col_count)`.
    """
    safe_df = sanitize_dataframe_for_export(df)
    headers = [col for col in safe_df.columns]
    if not headers:
        headers = ["Status"]
        rows = [[NOT_AVAILABLE]]
    else:
        rows = safe_df.values.tolist()

    # Header row
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=start_row, column=col_idx, value=_safe_excel_value(header))
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL
        cell.border = _CELL_BORDER
        cell.alignment = _WRAP_CENTER
    ws.row_dimensions[start_row].height = 22

    # Data rows
    curr_row = start_row + 1
    for row_vals in rows:
        for col_idx, val in enumerate(row_vals, start=1):
            safe_val = _safe_excel_value(val)
            cell = ws.cell(row=curr_row, column=col_idx, value=safe_val)
            cell.border = _CELL_BORDER
            if isinstance(safe_val, datetime):
                cell.number_format = "yyyy-mm-dd hh:mm:ss"
                cell.alignment = _WRAP_CENTER
            elif isinstance(safe_val, bool):
                cell.value = "True" if safe_val else "False"
                cell.alignment = _WRAP_CENTER
                _style_status_cell(cell, "Yes" if safe_val else "No")
            elif isinstance(safe_val, int):
                cell.number_format = "#,##0"
                cell.alignment = _RIGHT_ALIGN
            elif isinstance(safe_val, float):
                cell.number_format = "0.00"
                cell.alignment = _RIGHT_ALIGN
            else:
                cell.alignment = _WRAP_LEFT
                _style_status_cell(cell, safe_val)
        curr_row += 1

    last_data_row = max(curr_row - 1, start_row)
    if add_filter and len(headers) >= 1 and last_data_row >= start_row:
        ws.auto_filter.ref = (
            f"A{start_row}:{get_column_letter(len(headers))}{last_data_row}"
        )

    return curr_row + 1, start_row, len(headers)


def _auto_fit_columns(ws, min_width=12, max_width=48):
    """Estimate readable column widths while capping long wrapped text."""
    col_widths = {}
    for row in ws.iter_rows():
        for cell in row:
            # Skip merged banner/section cells except column 1 when narrow
            if cell.value is None:
                continue
            if cell.coordinate in ws.merged_cells:
                continue
            text = str(cell.value)
            longest_line = max((len(part) for part in text.splitlines()), default=0)
            col_widths[cell.column] = max(col_widths.get(cell.column, 0), longest_line + 3)

    for col_idx, width in col_widths.items():
        clamped = max(min_width, min(max_width, width))
        ws.column_dimensions[get_column_letter(col_idx)].width = clamped


def _classify_dtype_group(dtype_str):
    lower = str(dtype_str).lower()
    if "bool" in lower:
        return "Boolean"
    if any(tok in lower for tok in ("int", "float", "decimal", "number")):
        return "Numeric"
    if any(tok in lower for tok in ("datetime", "date", "time")):
        return "Datetime"
    return "Categorical / Text"


def _status_df(message=NOT_RUN, detail="This analysis was not executed before report generation."):
    return pd.DataFrame([{"Status": message, "Details": detail}])


def _sensitive_or_direct_columns(pii_results):
    """Return set of column names classified as Direct Identifier or Sensitive Attribute."""
    if pii_results is None or not isinstance(pii_results, pd.DataFrame) or pii_results.empty:
        return set()
    if not {"Column", "Classification"}.issubset(pii_results.columns):
        return set()
    mask = pii_results["Classification"].isin(["Direct Identifier", "Sensitive Attribute"])
    return set(pii_results.loc[mask, "Column"].tolist())


def _build_executive_summary_df(
    *,
    dataset,
    dataset_name,
    protected_dataset,
    pii_results,
    risk_results,
    anonymization_actions,
    utility_results,
    eff_k,
    eff_ld,
    eff_tc,
    eff_disc,
    optimization_ranking,
    applied_strategy_name,
    compliance_result,
    generated_at,
):
    pii_summary = NOT_RUN
    if pii_results is not None and isinstance(pii_results, pd.DataFrame):
        if pii_results.empty:
            pii_summary = "0 findings detected"
        else:
            direct_cnt = int((pii_results["Classification"] == "Direct Identifier").sum())
            quasi_cnt = int((pii_results["Classification"] == "Quasi-Identifier").sum())
            sens_cnt = int((pii_results["Classification"] == "Sensitive Attribute").sum())
            pii_summary = (
                f"{len(pii_results)} findings "
                f"(Direct: {direct_cnt}, Quasi: {quasi_cnt}, Sensitive: {sens_cnt})"
            )

    if protected_dataset is not None and isinstance(protected_dataset, pd.DataFrame):
        anon_status = "Applied"
        if applied_strategy_name:
            anon_status = f"Applied ({applied_strategy_name})"
        elif anonymization_actions:
            anon_status = "Applied (Custom Anonymization)"
        prot_rows = int(len(protected_dataset))
        prot_cols = int(len(protected_dataset.columns))
    else:
        anon_status = NOT_RUN
        prot_rows = NOT_AVAILABLE
        prot_cols = NOT_AVAILABLE

    rows = [
        ("Report Metadata", "Report Title", "DataShield AI Privacy Assessment Report", "Generated"),
        ("Report Metadata", "Dataset Name", dataset_name or NOT_AVAILABLE, "Info"),
        ("Report Metadata", "Generated Date & Time", generated_at, "Info"),
        ("Dataset Overview", "Original Rows", int(len(dataset)) if dataset is not None else NOT_AVAILABLE, "Info"),
        ("Dataset Overview", "Original Columns", int(len(dataset.columns)) if dataset is not None else NOT_AVAILABLE, "Info"),
        ("Dataset Overview", "Protected Rows", prot_rows, "Info" if protected_dataset is not None else NOT_AVAILABLE),
        ("Dataset Overview", "Protected Columns", prot_cols, "Info" if protected_dataset is not None else NOT_AVAILABLE),
        ("Detection & Risk", "Detected PII Summary", pii_summary, "Completed" if pii_results is not None else NOT_RUN),
        (
            "Detection & Risk",
            "Privacy Risk Level",
            f"{risk_results['level']} ({risk_results['score']}/100)" if risk_results is not None else NOT_RUN,
            risk_results["level"] if risk_results is not None else NOT_RUN,
        ),
        ("Protection", "Anonymization Status", anon_status, "Applied" if protected_dataset is not None else NOT_RUN),
        (
            "Protection",
            "Selected Optimization Strategy",
            applied_strategy_name if applied_strategy_name else (
                "Evaluated (None Applied)" if optimization_ranking is not None else NOT_RUN
            ),
            "Applied" if applied_strategy_name else (
                "Not Applied" if optimization_ranking is not None else NOT_RUN
            ),
        ),
        (
            "Utility",
            "Overall Utility Score",
            f"{utility_results['overall_score']:.2f}%" if utility_results is not None else NOT_RUN,
            "Completed" if utility_results is not None else NOT_RUN,
        ),
        (
            "Privacy Models",
            "k-Anonymity Status",
            ("Passed" if eff_k["is_anonymous"] else "Failed") if eff_k is not None else NOT_RUN,
            ("Passed" if eff_k["is_anonymous"] else "Failed") if eff_k is not None else NOT_RUN,
        ),
        (
            "Privacy Models",
            "l-Diversity Status",
            ("Passed" if eff_ld["is_l_diverse"] else "Failed") if eff_ld is not None else NOT_RUN,
            ("Passed" if eff_ld["is_l_diverse"] else "Failed") if eff_ld is not None else NOT_RUN,
        ),
        (
            "Privacy Models",
            "t-Closeness Status",
            ("Passed" if eff_tc["is_t_close"] else "Failed") if eff_tc is not None else NOT_RUN,
            ("Passed" if eff_tc["is_t_close"] else "Failed") if eff_tc is not None else NOT_RUN,
        ),
        (
            "Privacy Models",
            "Sensitive Disclosure Status",
            ("Passed" if eff_disc["disclosure_percentage"] == 0 else "Failed") if eff_disc is not None else NOT_RUN,
            ("Passed" if eff_disc["disclosure_percentage"] == 0 else "Failed") if eff_disc is not None else NOT_RUN,
        ),
        (
            "Compliance",
            "Overall Privacy Compliance",
            (
                f"{compliance_result['overall_status']} ({compliance_result['compliance_percentage']:.2f}%)"
                if compliance_result is not None else NOT_RUN
            ),
            compliance_result["overall_status"] if compliance_result is not None else NOT_RUN,
        ),
    ]
    return pd.DataFrame(rows, columns=["Section", "Metric", "Value", "Status"])


def _build_legacy_sheets(compliance_result):
    """Build the 5 original report sheets verbatim for full backwards compatibility."""
    if compliance_result is not None:
        summary_data = pd.DataFrame([
            {
                "Privacy Metric": metric,
                "Status": "Passed" if passed else "Failed",
            }
            for metric, passed in compliance_result["checks"].items()
        ])
        summary_data.loc[len(summary_data)] = {
            "Privacy Metric": "Overall Compliance",
            "Status": f"{compliance_result['compliance_percentage']}%",
        }
        return {
            "Compliance Summary": summary_data,
            "K Anonymity": compliance_result["k_result"]["group_report"],
            "L Diversity": compliance_result["l_result"]["group_report"],
            "T Closeness": compliance_result["t_result"]["group_report"],
            "Disclosure Analysis": compliance_result["disclosure_result"]["group_report"],
        }

    not_run = _status_df(NOT_RUN, "Run Unified Privacy Analysis to populate this sheet.")
    return {
        "Compliance Summary": not_run.copy(),
        "K Anonymity": not_run.copy(),
        "L Diversity": not_run.copy(),
        "T Closeness": not_run.copy(),
        "Disclosure Analysis": not_run.copy(),
    }


def _infer_generalization_detail(column, action, city_level):
    if action != "Generalize":
        return NOT_APPLICABLE
    target_type = identify_generalization_column(column)
    if target_type == "age":
        return "Numeric interval bucketing (age ranges)"
    if target_type in {"city", "state"}:
        level = (city_level or "state").strip().capitalize()
        return f"Geographic hierarchy generalization ({level} level)"
    if target_type == "region":
        return "Geographic region normalization"
    return "Generalization selected (column unchanged if no hierarchy rule)"


def build_comprehensive_excel_report(
    *,
    dataset=None,
    dataset_name=None,
    protected_dataset=None,
    pii_results=None,
    risk_results=None,
    anonymization_actions=None,
    anonymization_city_level=None,
    utility_results=None,
    k_results=None,
    ld_result=None,
    tc_result=None,
    disclosure_result=None,
    optimization_ranking=None,
    applied_strategy_name=None,
    compliance_result=None,
    generated_at=None,
):
    """
    Build the comprehensive 15-sheet DataShield AI Excel Privacy Assessment Report
    (10 structured assessment sheets + 5 preserved legacy detail sheets).

    Returns `.xlsx` bytes ready for download or inspection.
    """
    timestamp = generated_at if isinstance(generated_at, datetime) else datetime.now()
    subtitle = (
        f"Dataset: {sanitize_cell_value(str(dataset_name or NOT_AVAILABLE))} | "
        f"Generated: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
    )

    # Prefer standalone results; fall back to unified compliance sub-results when present
    eff_k = k_results if k_results is not None else (
        compliance_result.get("k_result") if compliance_result is not None else None
    )
    eff_ld = ld_result if ld_result is not None else (
        compliance_result.get("l_result") if compliance_result is not None else None
    )
    eff_tc = tc_result if tc_result is not None else (
        compliance_result.get("t_result") if compliance_result is not None else None
    )
    eff_disc = disclosure_result if disclosure_result is not None else (
        compliance_result.get("disclosure_result") if compliance_result is not None else None
    )

    wb = Workbook()
    # Remove default sheet after creating first named sheet
    default_ws = wb.active

    # ---------------------------------------------------------
    # Sheet 1 — Executive Summary
    # ---------------------------------------------------------
    ws = wb.create_sheet("Executive Summary")
    row = _add_banner(ws, "DataShield AI — Executive Summary", subtitle, min_cols=4)
    exec_df = _build_executive_summary_df(
        dataset=dataset,
        dataset_name=dataset_name,
        protected_dataset=protected_dataset,
        pii_results=pii_results,
        risk_results=risk_results,
        anonymization_actions=anonymization_actions,
        utility_results=utility_results,
        eff_k=eff_k,
        eff_ld=eff_ld,
        eff_tc=eff_tc,
        eff_disc=eff_disc,
        optimization_ranking=optimization_ranking,
        applied_strategy_name=applied_strategy_name,
        compliance_result=compliance_result,
        generated_at=timestamp,
    )
    _, hdr_row, _ = _write_dataframe_table(ws, row, exec_df, add_filter=True)
    ws.freeze_panes = f"A{hdr_row + 1}"
    _auto_fit_columns(ws)

    # ---------------------------------------------------------
    # Sheet 2 — Dataset Profile
    # ---------------------------------------------------------
    ws = wb.create_sheet("Dataset Profile")
    row = _add_banner(ws, "Dataset Profile", subtitle, min_cols=7)
    if dataset is not None and isinstance(dataset, pd.DataFrame) and not dataset.empty:
        ds_summary = get_dataset_summary(dataset)
        summary_df = pd.DataFrame([
            {"Metric": "Rows", "Value": ds_summary["rows"]},
            {"Metric": "Columns", "Value": ds_summary["columns"]},
            {"Metric": "Missing Cells", "Value": ds_summary["missing_cells"]},
            {"Metric": "Duplicate Rows", "Value": ds_summary["duplicate_rows"]},
            {"Metric": "Memory Usage (Bytes)", "Value": ds_summary["memory_usage_bytes"]},
        ])
        row = _add_section_heading(ws, row, "Dataset-Level Summary", span_cols=7)
        row, _, _ = _write_dataframe_table(ws, row, summary_df)

        col_profile = build_column_profile(dataset)
        col_profile["Classification Type"] = col_profile["Data type"].map(_classify_dtype_group)
        row = _add_section_heading(ws, row, "Column Profile", span_cols=7)
        row, hdr_row, _ = _write_dataframe_table(ws, row, col_profile, add_filter=True)
        ws.freeze_panes = f"A{hdr_row + 1}"

        num_summary = get_numeric_summary(dataset)
        if not num_summary.empty:
            row = _add_section_heading(ws, row, "Numerical Descriptive Statistics", span_cols=max(7, len(num_summary.columns)))
            row, _, _ = _write_dataframe_table(ws, row, num_summary)

        cat_summary = get_categorical_summary(dataset)
        if not cat_summary.empty:
            # Redact raw most-common values from detected Direct Identifier / Sensitive columns
            redact_cols = _sensitive_or_direct_columns(pii_results)
            if redact_cols and "Most common value" in cat_summary.columns:
                cat_summary = cat_summary.copy()
                cat_summary.loc[
                    cat_summary["Column"].isin(redact_cols),
                    "Most common value",
                ] = "[REDACTED - Sensitive/PII]"
            row = _add_section_heading(ws, row, "Categorical Column Summary (PII Values Redacted)", span_cols=7)
            _write_dataframe_table(ws, row, cat_summary)
    else:
        _, hdr_row, _ = _write_dataframe_table(
            ws, row, _status_df(NOT_AVAILABLE, "No dataset is currently loaded.")
        )
        ws.freeze_panes = f"A{hdr_row + 1}"
    _auto_fit_columns(ws)

    # ---------------------------------------------------------
    # Sheet 3 — PII Detection
    # ---------------------------------------------------------
    ws = wb.create_sheet("PII Detection")
    row = _add_banner(ws, "PII Detection Findings", subtitle, min_cols=9)
    if pii_results is not None and isinstance(pii_results, pd.DataFrame):
        if pii_results.empty:
            row = _add_section_heading(ws, row, "Detection Summary", span_cols=4)
            _, hdr_row, _ = _write_dataframe_table(
                ws,
                row,
                _status_df("Completed (0 Findings)", "No PII patterns or sensitive column names were detected."),
            )
            ws.freeze_panes = f"A{hdr_row + 1}"
        else:
            cls_summary = (
                pii_results["Classification"]
                .value_counts()
                .rename_axis("Classification")
                .reset_index(name="Finding Count")
            )
            row = _add_section_heading(ws, row, "PII Classification Summary", span_cols=4)
            row, _, _ = _write_dataframe_table(ws, row, cls_summary)

            row = _add_section_heading(ws, row, "Detailed Findings (Examples Masked)", span_cols=len(pii_results.columns))
            _, hdr_row, _ = _write_dataframe_table(ws, row, pii_results, add_filter=True)
            ws.freeze_panes = f"A{hdr_row + 1}"
    else:
        _, hdr_row, _ = _write_dataframe_table(ws, row, _status_df(NOT_RUN))
        ws.freeze_panes = f"A{hdr_row + 1}"
    _auto_fit_columns(ws)

    # ---------------------------------------------------------
    # Sheet 4 — Privacy Risk Assessment
    # ---------------------------------------------------------
    ws = wb.create_sheet("Privacy Risk Assessment")
    row = _add_banner(ws, "Privacy Risk Assessment", subtitle, min_cols=5)
    if risk_results is not None and isinstance(risk_results, dict):
        risk_overview = pd.DataFrame([
            {"Metric": "Overall Risk Score", "Value": f"{risk_results['score']}/100"},
            {"Metric": "Overall Risk Level", "Value": risk_results["level"]},
            {"Metric": "Direct Identifiers", "Value": ", ".join(risk_results.get("direct_columns", [])) or "None"},
            {"Metric": "Quasi-Identifiers", "Value": ", ".join(risk_results.get("quasi_columns", [])) or "None"},
            {"Metric": "Sensitive Attributes", "Value": ", ".join(risk_results.get("sensitive_columns", [])) or "None"},
            {"Metric": "Unique Quasi-Identifier Records (%)", "Value": risk_results.get("unique_percentage", NOT_AVAILABLE)},
        ])
        row = _add_section_heading(ws, row, "Risk Overview", span_cols=5)
        row, _, _ = _write_dataframe_table(ws, row, risk_overview)

        row = _add_section_heading(ws, row, "Risk Factor Breakdown", span_cols=5)
        _, hdr_row, _ = _write_dataframe_table(ws, row, risk_results["factors"], add_filter=True)
        ws.freeze_panes = f"A{hdr_row + 1}"
    else:
        _, hdr_row, _ = _write_dataframe_table(ws, row, _status_df(NOT_RUN))
        ws.freeze_panes = f"A{hdr_row + 1}"
    _auto_fit_columns(ws)

    # ---------------------------------------------------------
    # Sheet 5 — Anonymization Details
    # ---------------------------------------------------------
    ws = wb.create_sheet("Anonymization Details")
    row = _add_banner(ws, "Anonymization Details", subtitle, min_cols=5)
    if protected_dataset is not None and isinstance(protected_dataset, pd.DataFrame):
        anon_summary = pd.DataFrame([
            {"Metric": "Anonymization Status", "Value": "Applied"},
            {"Metric": "Applied Strategy", "Value": applied_strategy_name or "Custom Anonymization"},
            {"Metric": "Original Rows", "Value": len(dataset) if dataset is not None else NOT_AVAILABLE},
            {"Metric": "Protected Rows", "Value": len(protected_dataset)},
            {"Metric": "Original Columns", "Value": len(dataset.columns) if dataset is not None else NOT_AVAILABLE},
            {"Metric": "Protected Columns", "Value": len(protected_dataset.columns)},
            {"Metric": "City Generalization Level", "Value": (anonymization_city_level or NOT_APPLICABLE)},
        ])
        row = _add_section_heading(ws, row, "Protected Dataset Summary (Raw Values Omitted)", span_cols=5)
        row, _, _ = _write_dataframe_table(ws, row, anon_summary)

        all_cols = list(dataset.columns) if dataset is not None else list(protected_dataset.columns)
        for col in protected_dataset.columns:
            if col not in all_cols:
                all_cols.append(col)

        actions_map = anonymization_actions or {}
        detail_rows = []
        for col in all_cols:
            in_orig = dataset is not None and col in dataset.columns
            in_prot = col in protected_dataset.columns
            action = actions_map.get(
                col,
                "Applied via Strategy" if applied_strategy_name else "Keep / Unchanged",
            )
            detail_rows.append({
                "Original Column": col if in_orig else NOT_AVAILABLE,
                "Protected Column": col if in_prot else "Removed",
                "Applied Method": action,
                "Generalization Details": _infer_generalization_detail(
                    col, action, anonymization_city_level
                ),
                "Protected Missing Count": int(protected_dataset[col].isna().sum()) if in_prot else NOT_APPLICABLE,
            })
        row = _add_section_heading(ws, row, "Column-Level Protection Mapping", span_cols=5)
        _, hdr_row, _ = _write_dataframe_table(ws, row, pd.DataFrame(detail_rows), add_filter=True)
        ws.freeze_panes = f"A{hdr_row + 1}"
    else:
        _, hdr_row, _ = _write_dataframe_table(ws, row, _status_df(NOT_RUN))
        ws.freeze_panes = f"A{hdr_row + 1}"
    _auto_fit_columns(ws)

    # ---------------------------------------------------------
    # Sheet 6 — Privacy Utility Evaluation
    # ---------------------------------------------------------
    ws = wb.create_sheet("Privacy Utility Evaluation")
    row = _add_banner(ws, "Privacy-Utility Evaluation", subtitle, min_cols=5)
    if utility_results is not None and isinstance(utility_results, dict):
        unmatched_count = 0
        if dataset is not None and protected_dataset is not None:
            orig_set = set(dataset.columns)
            prot_set = set(protected_dataset.columns)
            unmatched_count = len(orig_set ^ prot_set)
        util_summary = pd.DataFrame([
            {"Metric": "Overall Utility Score (%)", "Value": utility_results["overall_score"]},
            {"Metric": "Structure Score (%)", "Value": utility_results["structure_score"]},
            {"Metric": "Column Utility Score (%)", "Value": utility_results["column_score"]},
            {"Metric": "Original Rows", "Value": utility_results["row_count_original"]},
            {"Metric": "Protected Rows", "Value": utility_results["row_count_protected"]},
            {"Metric": "Original Columns", "Value": utility_results["column_count_original"]},
            {"Metric": "Protected Columns", "Value": utility_results["column_count_protected"]},
            {"Metric": "Unmatched Columns", "Value": unmatched_count},
        ])
        row = _add_section_heading(ws, row, "Utility Summary", span_cols=5)
        row, _, _ = _write_dataframe_table(ws, row, util_summary)

        row = _add_section_heading(ws, row, "Column-Level Utility Report", span_cols=5)
        _, hdr_row, _ = _write_dataframe_table(ws, row, utility_results["column_report"], add_filter=True)
        ws.freeze_panes = f"A{hdr_row + 1}"
    else:
        _, hdr_row, _ = _write_dataframe_table(ws, row, _status_df(NOT_RUN))
        ws.freeze_panes = f"A{hdr_row + 1}"
    _auto_fit_columns(ws)

    # ---------------------------------------------------------
    # Sheet 7 — k-Anonymity Analysis
    # ---------------------------------------------------------
    ws = wb.create_sheet("k-Anonymity Analysis")
    row = _add_banner(ws, "k-Anonymity Analysis", subtitle, min_cols=5)
    if eff_k is not None and isinstance(eff_k, dict):
        k_summary = pd.DataFrame([
            {"Metric": "Selected Quasi-Identifiers", "Value": ", ".join(eff_k.get("quasi_columns", []))},
            {"Metric": "Requested k", "Value": eff_k["requested_k"]},
            {"Metric": "Achieved k", "Value": eff_k["achieved_k"]},
            {"Metric": "Equivalence Classes", "Value": eff_k["total_groups"]},
            {"Metric": "Total Records", "Value": eff_k["total_records"]},
            {"Metric": "Protected Records", "Value": eff_k["protected_records"]},
            {"Metric": "At-Risk Records", "Value": eff_k["at_risk_records"]},
            {"Metric": "At-Risk Percentage (%)", "Value": eff_k["risk_percentage"]},
            {"Metric": "Compliance Status", "Value": "Passed" if eff_k["is_anonymous"] else "Failed"},
            {"Metric": "Analyzed Dataset Source", "Value": eff_k.get("analyzed_source", NOT_AVAILABLE)},
        ])
        row = _add_section_heading(ws, row, "k-Anonymity Summary", span_cols=5)
        row, _, _ = _write_dataframe_table(ws, row, k_summary)

        row = _add_section_heading(ws, row, "Equivalence Class Details", span_cols=len(eff_k["group_report"].columns))
        _, hdr_row, _ = _write_dataframe_table(ws, row, eff_k["group_report"], add_filter=True)
        ws.freeze_panes = f"A{hdr_row + 1}"
    else:
        _, hdr_row, _ = _write_dataframe_table(ws, row, _status_df(NOT_RUN))
        ws.freeze_panes = f"A{hdr_row + 1}"
    _auto_fit_columns(ws)

    # ---------------------------------------------------------
    # Sheet 8 — Advanced Privacy Analysis
    # ---------------------------------------------------------
    ws = wb.create_sheet("Advanced Privacy Analysis")
    row = _add_banner(ws, "Advanced Privacy Analysis (l-Diversity, t-Closeness, Disclosure)", subtitle, min_cols=6)

    # l-Diversity section
    row = _add_section_heading(ws, row, "l-Diversity Analysis", span_cols=6)
    if eff_ld is not None and isinstance(eff_ld, dict):
        ld_sum = pd.DataFrame([{
            "Required l": eff_ld["l"],
            "Total Groups": eff_ld["total_groups"],
            "Compliant Groups": eff_ld["compliant_groups"],
            "Non-Compliant Groups": eff_ld["non_compliant_groups"],
            "Missing Sensitive Values": eff_ld.get("missing_sensitive_count", NOT_AVAILABLE),
            "Status": "Passed" if eff_ld["is_l_diverse"] else "Failed",
        }])
        row, _, _ = _write_dataframe_table(ws, row, ld_sum)
        row, _, _ = _write_dataframe_table(ws, row, eff_ld["group_report"])
    else:
        row, _, _ = _write_dataframe_table(ws, row, _status_df(NOT_RUN, "l-Diversity was not executed."))

    # t-Closeness section
    row = _add_section_heading(ws, row, "t-Closeness Analysis", span_cols=6)
    if eff_tc is not None and isinstance(eff_tc, dict):
        tc_sum = pd.DataFrame([{
            "Required t": eff_tc["t"],
            "Sensitive Type": eff_tc["sensitive_type"],
            "Distance Method": eff_tc["distance_method"],
            "Compliant Groups": eff_tc["compliant_groups"],
            "Non-Compliant Groups": eff_tc["non_compliant_groups"],
            "Status": "Passed" if eff_tc["is_t_close"] else "Failed",
        }])
        row, _, _ = _write_dataframe_table(ws, row, tc_sum)
        row, _, _ = _write_dataframe_table(ws, row, eff_tc["group_report"])
    else:
        row, _, _ = _write_dataframe_table(ws, row, _status_df(NOT_RUN, "t-Closeness was not executed."))

    # Disclosure section
    row = _add_section_heading(ws, row, "Sensitive Attribute Disclosure Analysis", span_cols=6)
    if eff_disc is not None and isinstance(eff_disc, dict):
        disc_sum = pd.DataFrame([{
            "Total Records": eff_disc["total_records"],
            "Total Groups": eff_disc["total_groups"],
            "Exposed Records": eff_disc["exposed_records"],
            "Records Without Homogeneity": eff_disc["safe_records"],
            "Disclosure Percentage (%)": eff_disc["disclosure_percentage"],
            "Status": "Passed" if eff_disc["disclosure_percentage"] == 0 else "Failed",
        }])
        row, _, _ = _write_dataframe_table(ws, row, disc_sum)
        _write_dataframe_table(ws, row, eff_disc["group_report"])
    else:
        _write_dataframe_table(ws, row, _status_df(NOT_RUN, "Disclosure analysis was not executed."))

    ws.freeze_panes = "A4"
    _auto_fit_columns(ws)

    # ---------------------------------------------------------
    # Sheet 9 — Optimization Results
    # ---------------------------------------------------------
    ws = wb.create_sheet("Optimization Results")
    row = _add_banner(ws, "Privacy-Utility Optimization Results", subtitle, min_cols=8)
    if optimization_ranking is not None and isinstance(optimization_ranking, pd.DataFrame) and not optimization_ranking.empty:
        opt_df = optimization_ranking.copy()
        opt_df["Selected / Applied"] = [
            "Yes" if (applied_strategy_name and name == applied_strategy_name) else (
                "No" if applied_strategy_name else NOT_APPLIED
            )
            for name in opt_df["Strategy"]
        ]
        _, hdr_row, _ = _write_dataframe_table(ws, row, opt_df, add_filter=True)
        ws.freeze_panes = f"A{hdr_row + 1}"
    else:
        _, hdr_row, _ = _write_dataframe_table(ws, row, _status_df(NOT_RUN))
        ws.freeze_panes = f"A{hdr_row + 1}"
    _auto_fit_columns(ws)

    # ---------------------------------------------------------
    # Sheet 10 — Privacy Compliance
    # ---------------------------------------------------------
    ws = wb.create_sheet("Privacy Compliance")
    row = _add_banner(ws, "Unified Privacy Compliance Summary", subtitle, min_cols=4)
    if compliance_result is not None and isinstance(compliance_result, dict):
        scored_checks = compliance_result.get("scored_checks", {})
        comp_overview = pd.DataFrame([
            {"Metric": "Overall Status", "Value": compliance_result["overall_status"]},
            {"Metric": "Compliance Score (%)", "Value": compliance_result["compliance_percentage"]},
            {"Metric": "Passed Checks (All 4 Diagnostics)", "Value": f"{compliance_result['passed_checks']}/{compliance_result['total_checks']}"},
            {
                "Metric": "Passed Formal Models (Scored)",
                "Value": f"{compliance_result.get('scored_passed', NOT_AVAILABLE)}/{compliance_result.get('scored_total', NOT_AVAILABLE)}",
            },
            {"Metric": "Homogeneity Overlap Detected", "Value": "Yes" if compliance_result.get("overlap_detected") else "No"},
            {"Metric": "Scoring Explanation", "Value": compliance_result.get("scoring_explanation", NOT_AVAILABLE)},
            {"Metric": "Analyzed Dataset Source", "Value": compliance_result.get("analyzed_source", NOT_AVAILABLE)},
        ])
        row = _add_section_heading(ws, row, "Overall Compliance", span_cols=4)
        row, _, _ = _write_dataframe_table(ws, row, comp_overview)

        check_rows = []
        for metric, passed in compliance_result["checks"].items():
            check_rows.append({
                "Check Name": metric,
                "Result": "Passed" if passed else "Failed",
                "Included in Compliance %": "Yes" if metric in scored_checks else "No (Diagnostic)",
                "Notes": (
                    "Independent formal privacy model"
                    if metric in scored_checks
                    else "Complementary homogeneity check (excluded from % to avoid double-counting)"
                ),
            })
        row = _add_section_heading(ws, row, "Individual Check Results", span_cols=4)
        _, hdr_row, _ = _write_dataframe_table(ws, row, pd.DataFrame(check_rows), add_filter=True)
        ws.freeze_panes = f"A{hdr_row + 1}"
    else:
        unavailable = []
        if eff_k is None:
            unavailable.append("k-Anonymity")
        if eff_ld is None:
            unavailable.append("l-Diversity")
        if eff_tc is None:
            unavailable.append("t-Closeness")
        if eff_disc is None:
            unavailable.append("Sensitive Disclosure Analysis")
        detail = (
            "Unified compliance analysis was not executed. "
            + (f"Unavailable checks: {', '.join(unavailable)}." if unavailable else "Individual checks are available on other sheets.")
        )
        _, hdr_row, _ = _write_dataframe_table(ws, row, _status_df(NOT_RUN, detail))
        ws.freeze_panes = f"A{hdr_row + 1}"
    _auto_fit_columns(ws)

    # ---------------------------------------------------------
    # Sheets 11–15 — Preserved Legacy Detail Sheets
    # ---------------------------------------------------------
    legacy_sheets = _build_legacy_sheets(compliance_result)
    for sheet_name, df in legacy_sheets.items():
        ws = wb.create_sheet(sheet_name)
        safe_df = sanitize_dataframe_for_export(df)
        headers = list(safe_df.columns)
        for col_idx, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col_idx, value=_safe_excel_value(header))
            cell.font = _HEADER_FONT
            cell.fill = _HEADER_FILL
            cell.border = _CELL_BORDER
            cell.alignment = _WRAP_CENTER
        for r_idx, row_vals in enumerate(safe_df.values.tolist(), start=2):
            for col_idx, val in enumerate(row_vals, start=1):
                safe_val = _safe_excel_value(val)
                cell = ws.cell(row=r_idx, column=col_idx, value=safe_val)
                cell.border = _CELL_BORDER
                if isinstance(safe_val, bool):
                    cell.value = "True" if safe_val else "False"
                    cell.alignment = _WRAP_CENTER
                elif isinstance(safe_val, int):
                    cell.number_format = "#,##0"
                    cell.alignment = _RIGHT_ALIGN
                elif isinstance(safe_val, float):
                    cell.number_format = "0.00"
                    cell.alignment = _RIGHT_ALIGN
                else:
                    cell.alignment = _WRAP_LEFT
                    _style_status_cell(cell, safe_val)
        ws.freeze_panes = "A2"
        if headers:
            last_row = max(len(safe_df) + 1, 1)
            ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{last_row}"
        _auto_fit_columns(ws)

    # Remove initial blank sheet
    wb.remove(default_ws)

    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
