from modules.k_anonymity import evaluate_k_anonymity
from modules.l_diversity import evaluate_l_diversity
from modules.t_closeness import evaluate_t_closeness
from modules.disclosure_analyzer import analyze_sensitive_disclosure


def evaluate_privacy_compliance(
    dataframe,
    quasi_columns,
    sensitive_column,
    k=2,
    l=2,
    t=0.2
):
    """
    Evaluate k-anonymity, l-diversity, t-closeness, and sensitive-attribute
    disclosure risk in one unified report.

    Scoring note:
    - All four diagnostic checks are preserved individually in `checks`.
    - Because homogeneity disclosure (distinct sensitive values == 1) overlaps
      directly with distinct l-diversity (especially when l == 2), the overall
      `compliance_percentage` is computed over the three independent privacy
      models (k-Anonymity, l-Diversity, t-Closeness) to avoid double-counting.
    - `overall_status` is 'Compliant' only when all three independent models
      pass AND disclosure_percentage == 0.
    """

    if dataframe is None or dataframe.empty:
        raise ValueError("Dataset cannot be empty.")

    if not quasi_columns:
        raise ValueError(
            "Select at least one quasi-identifier."
        )

    if sensitive_column in quasi_columns:
        raise ValueError(
            "Sensitive attribute cannot be a quasi-identifier."
        )

    # Run k-Anonymity
    k_result = evaluate_k_anonymity(
        dataframe,
        quasi_columns,
        k=k
    )

    # Run l-Diversity
    l_result = evaluate_l_diversity(
        dataframe,
        quasi_columns,
        sensitive_column,
        l=l
    )

    # Run t-Closeness
    t_result = evaluate_t_closeness(
        dataframe,
        quasi_columns,
        sensitive_column,
        t=t
    )

    # Run Sensitive Attribute Disclosure Analysis
    disclosure_result = analyze_sensitive_disclosure(
        dataframe,
        quasi_columns,
        sensitive_column
    )

    disclosure_passed = disclosure_result["disclosure_percentage"] == 0

    # All 4 individual diagnostic checks preserved for reporting
    checks = {
        "k-Anonymity": bool(k_result["is_anonymous"]),
        "l-Diversity": bool(l_result["is_l_diverse"]),
        "t-Closeness": bool(t_result["is_t_close"]),
        "Disclosure Analysis": bool(disclosure_passed),
    }

    # Three independent formal models used for overall percentage (no double-counting)
    independent_checks = {
        "k-Anonymity": checks["k-Anonymity"],
        "l-Diversity": checks["l-Diversity"],
        "t-Closeness": checks["t-Closeness"],
    }

    passed_checks = sum(checks.values())
    total_checks = len(checks)

    scored_passed = sum(independent_checks.values())
    scored_total = len(independent_checks)

    overlap_detected = (
        (int(l) == 2)
        or (not checks["l-Diversity"] and not checks["Disclosure Analysis"])
    )

    if overlap_detected:
        scoring_explanation = (
            "Overall compliance percentage is calculated across the 3 independent "
            "privacy models (k-Anonymity, l-Diversity, t-Closeness). Disclosure "
            "Analysis is reported separately because homogeneity risk overlaps "
            "with distinct l-diversity (especially when l = 2) and is not double-counted."
        )
    else:
        scoring_explanation = (
            "Overall compliance percentage is calculated across the 3 independent "
            "privacy models (k-Anonymity, l-Diversity, t-Closeness). Disclosure "
            "Analysis is shown as a complementary homogeneity diagnostic."
        )

    return {
        "checks": checks,
        "passed_checks": passed_checks,
        "failed_checks": total_checks - passed_checks,
        "total_checks": total_checks,
        "scored_checks": independent_checks,
        "scored_passed": scored_passed,
        "scored_total": scored_total,
        "overlap_detected": overlap_detected,
        "scoring_explanation": scoring_explanation,
        "compliance_percentage": round(
            (scored_passed / scored_total) * 100.0,
            2
        ),
        "overall_status": (
            "Compliant"
            if all(checks.values())
            else "Non-Compliant"
        ),
        "k_result": k_result,
        "l_result": l_result,
        "t_result": t_result,
        "disclosure_result": disclosure_result,
    }
