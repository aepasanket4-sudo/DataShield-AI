import pandas as pd

def analyze_column_privacy(dataframe, pii_results):

    if dataframe is None or dataframe.empty:
        raise ValueError("Dataset cannot be empty.")

    if pii_results is None:
        raise ValueError("PII results are required.")

    risk_weights = {
        "Direct Identifier": 40,
        "Quasi-Identifier": 25,
        "Sensitive Attribute": 35,
    }

    report = []

    for column in dataframe.columns:

        findings = pii_results[
            pii_results["Column"] == column
        ]

        if findings.empty:

            classification = "Unclassified"
            detected_type = "None"
            score = 0

        else:

            classifications = (
                findings["Classification"]
                .dropna()
                .tolist()
            )

            detected_types = (
                findings["Detected Type"]
                .dropna()
                .astype(str)
                .unique()
                .tolist()
            )

            priority = {
            "Direct Identifier": 3,
            "Sensitive Attribute": 2,
            "Quasi-Identifier": 1,
            }

            classification = max(
                classifications,
                key=lambda item: priority.get(item, 0),
                default="Unclassified"
            )

            detected_type = ", ".join(detected_types)

            score = risk_weights.get(classification, 10)

        if score >= 35:
            risk_level = "Critical"

        elif score >= 25:
            risk_level = "High"

        elif score >= 10:
            risk_level = "Moderate"

        else:
            risk_level = "Low"

        report.append({
            "Column": column,
            "Classification": classification,
            "Detected Type": detected_type,
            "Exposure Score": score,
            "Risk Level": risk_level,
        })

    return pd.DataFrame(report)
