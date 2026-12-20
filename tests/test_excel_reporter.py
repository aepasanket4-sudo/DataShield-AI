from datetime import datetime
from io import BytesIO

import pandas as pd
from openpyxl import load_workbook

from modules.anonymizer import apply_anonymization
from modules.disclosure_analyzer import analyze_sensitive_disclosure
from modules.excel_reporter import build_comprehensive_excel_report
from modules.generalizer import apply_generalization
from modules.k_anonymity import evaluate_k_anonymity
from modules.l_diversity import evaluate_l_diversity
from modules.optimization_engine import (
    evaluate_generated_strategies,
    generate_strategies,
)
from modules.pii_detector import detect_pii
from modules.privacy_compliance import evaluate_privacy_compliance
from modules.privacy_risk import assess_privacy_risk
from modules.t_closeness import evaluate_t_closeness
from modules.utility_evaluator import evaluate_utility


EXPECTED_SHEETS = [
    "Executive Summary",
    "Dataset Profile",
    "PII Detection",
    "Privacy Risk Assessment",
    "Anonymization Details",
    "Privacy Utility Evaluation",
    "k-Anonymity Analysis",
    "Advanced Privacy Analysis",
    "Optimization Results",
    "Privacy Compliance",
    "Compliance Summary",
    "K Anonymity",
    "L Diversity",
    "T Closeness",
    "Disclosure Analysis",
]


def _full_sample_context():
    df = pd.DataFrame({
        "Name": ["Rahul Sharma", "Priya Kumar", "Arjun Patel", "Sneha Reddy"],
        "Email": ["rahul@gmail.com", "priya@gmail.com", "arjun@yahoo.com", "sneha@gmail.com"],
        "Age": [22, 24, 25, 23],
        "City": ["Chennai", "Hyderabad", "Bangalore", "Chennai"],
        "Salary": [25000, 30000, 35000, 40000],
    })
    pii = detect_pii(df)
    risk = assess_privacy_risk(df, pii)
    actions = {"Name": "Suppress", "Email": "Mask", "Age": "Generalize", "City": "Generalize", "Salary": "Keep"}
    protected = apply_anonymization(df, pii, actions)
    protected = apply_generalization(protected, ["Age", "City"], city_level="region")
    utility = evaluate_utility(df, protected)
    k_res = evaluate_k_anonymity(protected, ["Age", "City"], k=2)
    k_res["analyzed_source"] = "Protected Dataset"
    ld_res = evaluate_l_diversity(protected, ["Age", "City"], "Salary", l=2)
    tc_res = evaluate_t_closeness(protected, ["Age", "City"], "Salary", t=0.2)
    disc_res = analyze_sensitive_disclosure(protected, ["Age", "City"], "Salary")
    strategies = generate_strategies(df, pii)
    _, ranking = evaluate_generated_strategies(df, strategies, ["Age", "City"], k=2)
    comp = evaluate_privacy_compliance(protected, ["Age", "City"], "Salary", k=2, l=2, t=0.2)
    comp["analyzed_source"] = "Protected Dataset"
    return {
        "dataset": df,
        "dataset_name": "synthetic_customers.csv",
        "protected_dataset": protected,
        "pii_results": pii,
        "risk_results": risk,
        "anonymization_actions": actions,
        "anonymization_city_level": "region",
        "utility_results": utility,
        "k_results": k_res,
        "ld_result": ld_res,
        "tc_result": tc_res,
        "disclosure_result": disc_res,
        "optimization_ranking": ranking,
        "applied_strategy_name": "Strategy F - Age + Region Generalization",
        "compliance_result": comp,
        "generated_at": datetime(2026, 12, 20, 18, 30, 0),
    }


def _sheet_text(ws):
    return "\n".join(
        str(cell.value)
        for row in ws.iter_rows()
        for cell in row
        if cell.value is not None
    )


def test_full_comprehensive_report_all_15_sheets_and_formatting():
    ctx = _full_sample_context()
    orig_snapshot = ctx["dataset"].copy(deep=True)
    prot_snapshot = ctx["protected_dataset"].copy(deep=True)

    xlsx_bytes = build_comprehensive_excel_report(**ctx)
    assert xlsx_bytes.startswith(b"PK\x03\x04")

    wb = load_workbook(BytesIO(xlsx_bytes))
    assert wb.sheetnames == EXPECTED_SHEETS

    # Executive Summary reflects actual metrics & timestamp
    exec_text = _sheet_text(wb["Executive Summary"])
    assert "synthetic_customers.csv" in exec_text
    assert "Strategy F - Age + Region Generalization" in exec_text
    assert "Compliant" in exec_text

    # PII redaction in Dataset Profile categorical summary
    profile_text = _sheet_text(wb["Dataset Profile"])
    assert "[REDACTED - Sensitive/PII]" in profile_text
    assert "rahul@gmail.com" not in profile_text
    assert "Rahul Sharma" not in profile_text

    # Legacy 5-sheet export compatibility
    comp_summary = pd.read_excel(BytesIO(xlsx_bytes), sheet_name="Compliance Summary")
    assert list(comp_summary.columns) == ["Privacy Metric", "Status"]
    assert "Overall Compliance" in comp_summary["Privacy Metric"].tolist()
    assert len(comp_summary) == 5

    k_legacy = pd.read_excel(BytesIO(xlsx_bytes), sheet_name="K Anonymity")
    assert "Group Size" in k_legacy.columns

    # Styling & freeze panes present
    assert wb["Executive Summary"].freeze_panes is not None
    assert wb["Optimization Results"].auto_filter.ref is not None

    # Original and protected DataFrames strictly unchanged
    assert ctx["dataset"].equals(orig_snapshot)
    assert ctx["protected_dataset"].equals(prot_snapshot)


def test_report_with_no_analysis_results_marks_not_run():
    xlsx_bytes = build_comprehensive_excel_report()
    wb = load_workbook(BytesIO(xlsx_bytes))
    assert wb.sheetnames == EXPECTED_SHEETS

    exec_text = _sheet_text(wb["Executive Summary"])
    assert "Not Run" in exec_text
    assert "Not Available" in exec_text
    # Missing results must NOT be reported as Failed
    assert "Failed" not in exec_text

    for sheet_name in [
        "PII Detection",
        "Privacy Risk Assessment",
        "Anonymization Details",
        "Privacy Utility Evaluation",
        "k-Anonymity Analysis",
        "Optimization Results",
        "Privacy Compliance",
    ]:
        text = _sheet_text(wb[sheet_name])
        assert "Not Run" in text


def test_report_with_partial_analysis_results():
    df = pd.DataFrame({
        "Age": [22, 24, 30],
        "City": ["Chennai", "Mumbai", "Delhi"],
    })
    pii = detect_pii(df)
    risk = assess_privacy_risk(df, pii)

    xlsx_bytes = build_comprehensive_excel_report(
        dataset=df,
        dataset_name="partial.csv",
        pii_results=pii,
        risk_results=risk,
    )
    wb = load_workbook(BytesIO(xlsx_bytes))
    assert wb.sheetnames == EXPECTED_SHEETS

    assert "partial.csv" in _sheet_text(wb["Executive Summary"])
    assert "Quasi-Identifier" in _sheet_text(wb["PII Detection"])
    assert str(risk["score"]) in _sheet_text(wb["Privacy Risk Assessment"])
    # Unrun pages clearly marked Not Run (not Failed)
    assert "Not Run" in _sheet_text(wb["Anonymization Details"])
    assert "Not Run" in _sheet_text(wb["Privacy Utility Evaluation"])
    assert "Not Run" in _sheet_text(wb["k-Anonymity Analysis"])
    assert "Not Run" in _sheet_text(wb["Optimization Results"])
    assert "Not Run" in _sheet_text(wb["Privacy Compliance"])


def test_report_formula_injection_sanitized_in_headers_and_cells():
    df = pd.DataFrame({
        "=SUM(A1:A2)": ["=cmd|' /C calc'!A0", "  +1+1"],
        "City": ["Chennai", "Mumbai"],
    })
    pii = pd.DataFrame([{
        "Column": "=SUM(A1:A2)",
        "Detected Type": "+EvilType",
        "Classification": "Direct Identifier",
        "Match Count": 1,
        "Unique Matches": 1,
        "Coverage (%)": 50.0,
        "Detection Method": "Pattern Matching",
        "Confidence": "High",
        "Examples": "@bad_example",
    }])

    xlsx_bytes = build_comprehensive_excel_report(
        dataset=df,
        dataset_name="=evil_dataset.csv",
        pii_results=pii,
    )
    wb = load_workbook(BytesIO(xlsx_bytes))

    # Ensure zero raw formula cells exist in ANY worksheet
    for name in wb.sheetnames:
        ws = wb[name]
        for row in ws.iter_rows():
            for cell in row:
                assert cell.data_type != "f", f"Formula cell found in {name}!{cell.coordinate}: {cell.value!r}"
                if isinstance(cell.value, str):
                    stripped = cell.value.lstrip(" \t\r\n\x0b\x0c")
                    assert not stripped.startswith(("=", "+", "-", "@")), (
                        f"Unsanitized value in {name}!{cell.coordinate}: {cell.value!r}"
                    )

    # Confirm dangerous header & values are safely prefixed
    profile_text = _sheet_text(wb["Dataset Profile"])
    assert "'=SUM(A1:A2)" in profile_text
    pii_text = _sheet_text(wb["PII Detection"])
    assert "'+EvilType" in pii_text
    assert "'@bad_example" in pii_text
    assert "'=evil_dataset.csv" in _sheet_text(wb["Executive Summary"])


def test_report_handles_missing_values_and_non_finite_scores():
    df = pd.DataFrame({
        "Age": [22.0, None, 35.0],
        "City": ["Chennai", None, "Delhi"],
    })
    utility = {
        "overall_score": float("nan"),
        "structure_score": 100.0,
        "column_score": float("inf"),
        "row_count_original": 3,
        "row_count_protected": 3,
        "column_count_original": 2,
        "column_count_protected": 2,
        "column_report": pd.DataFrame([{
            "Column": "Age",
            "Original Data Type": "float64",
            "Protected Data Type": "object",
            "Utility Score (%)": float("nan"),
            "Evaluation Method": "Numerical Statistics",
        }]),
    }
    xlsx_bytes = build_comprehensive_excel_report(
        dataset=df,
        dataset_name="missing_vals.csv",
        utility_results=utility,
    )
    wb = load_workbook(BytesIO(xlsx_bytes))
    util_text = _sheet_text(wb["Privacy Utility Evaluation"])
    assert "Not Available" in util_text
