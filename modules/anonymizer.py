
import re
import pandas as pd


def mask_value(value, detected_type):
    """Mask a value according to its detected information type."""

    if pd.isna(value):
        return value

    value = str(value)

    if detected_type == "Email" and "@" in value:
        username, domain = value.split("@", 1)
        return username[:2] + "***@" + domain

    if detected_type == "Indian Phone":
        digits = re.sub(r"\D", "", value)

        if len(digits) <= 4:
            return "*" * len(digits)

        return "*" * (len(digits) - 4) + digits[-4:]

    if detected_type == "Aadhaar-like Number":
        digits = re.sub(r"\D", "", value)

        if len(digits) <= 4:
            return "*" * len(digits)

        return "*" * (len(digits) - 4) + digits[-4:]

    if detected_type == "PAN-like Number":
        return "*" * max(0, len(value) - 4) + value[-4:]

    if detected_type == "Name":
        parts = value.split()
        return " ".join(
            part[0] + "***" if part else ""
            for part in parts
        )

    return "[MASKED]"


def apply_anonymization(dataframe, pii_results, actions):
    """
    Create a protected copy of the dataset.

    actions example:
    {
        "Email": "Mask",
        "Phone": "Suppress",
        "Name": "Keep"
    }
    """

    if dataframe is None or not isinstance(dataframe, pd.DataFrame):
        raise ValueError("A valid dataset DataFrame is required.")

    protected_df = dataframe.copy(deep=True)

    if actions is None:
        return protected_df

    # Get one detected type for each column.
    # Prefer pattern matching over column-name analysis.
    detection_info = {}

    if pii_results is not None and isinstance(pii_results, pd.DataFrame) and not pii_results.empty:
        if not {"Column", "Detected Type"}.issubset(pii_results.columns):
            raise ValueError(
                "PII results must include 'Column' and 'Detected Type' columns."
            )

        for _, row in pii_results.iterrows():

            column = row["Column"]

            if column not in dataframe.columns:
                continue

            method = row["Detection Method"] if "Detection Method" in pii_results.columns else ""

            if (
                column not in detection_info
                or method == "Pattern Matching"
            ):
                detection_info[column] = row["Detected Type"]

    for column, action in actions.items():

        if column not in protected_df.columns:
            continue

        if action == "Keep":
            continue

        if action == "Suppress":

            protected_df[column] = protected_df[column].map(
                lambda value: (
                    "[SUPPRESSED]"
                    if pd.notna(value)
                    else value
                )
            )

        elif action == "Mask":

            detected_type = detection_info.get(
                column,
                "Unknown"
            )

            protected_df[column] = protected_df[column].map(
                lambda value: mask_value(
                    value,
                    detected_type
                )
            )

    return protected_df
