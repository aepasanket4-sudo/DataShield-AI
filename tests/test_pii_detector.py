
import pandas as pd
from modules.pii_detector import detect_pii


def test_email_detection():
    data = pd.DataFrame({
        "Email": ["rahul@gmail.com", "priya@gmail.com"]
    })

    results = detect_pii(data)

    assert "Email" in results["Detected Type"].values


def test_phone_detection():
    data = pd.DataFrame({
        "Phone": ["9876543210", "9876501234"]
    })

    results = detect_pii(data)

    assert "Indian Phone" in results["Detected Type"].values


def test_name_classification():
    data = pd.DataFrame({
        "Name": ["Rahul Sharma", "Priya Kumar"]
    })

    results = detect_pii(data)

    assert "Name" in results["Detected Type"].values
    assert "Direct Identifier" in results["Classification"].values


def test_age_and_city_classification():
    data = pd.DataFrame({
        "Age": [22, 24],
        "City": ["Chennai", "Mumbai"]
    })

    results = detect_pii(data)

    assert "Quasi-Identifier" in results["Classification"].values


def test_empty_dataset():
    data = pd.DataFrame()

    results = detect_pii(data)

    assert results.empty


def test_false_positive_ordinary_column_names():
    data = pd.DataFrame({
        "Stage": [1, 2],
        "Manager": ["Alice", "Bob"],
        "Usage": [10, 20],
        "Image": ["a.png", "b.png"],
        "Statement": ["ok", "ok"],
        "Company": ["Acme", "Globex"],
        "Rename": ["x", "y"],
        "Filename": ["a.csv", "b.csv"],
        "Zipper": [100, 200],
        "file_name": ["report.csv", "data.csv"],
        "product_name": ["Widget", "Gadget"],
    })

    results = detect_pii(data)
    assert results.empty, f"Unexpected false positives:\n{results}"


def test_valid_pii_column_names_case_and_separators():
    data = pd.DataFrame({
        "Name": ["A", "B"],
        "Full Name": ["A B", "C D"],
        "email_address": ["x", "y"],
        "Email Address": ["x", "y"],
        "Mobile Number": ["x", "y"],
        "PHONE_NUMBER": ["x", "y"],
        "Aadhaar": ["x", "y"],
        "PAN": ["x", "y"],
        "pan_number": ["x", "y"],
        "fullName": ["x", "y"],
        "Date_of_Birth": ["x", "y"],
        "user-age": [20, 30],
    })

    results = detect_pii(data)
    detected_cols = set(results["Column"].tolist())
    assert detected_cols == set(data.columns)

    by_col = results.set_index("Column")["Classification"].to_dict()
    assert by_col["Name"] == "Direct Identifier"
    assert by_col["Full Name"] == "Direct Identifier"
    assert by_col["email_address"] == "Direct Identifier"
    assert by_col["Email Address"] == "Direct Identifier"
    assert by_col["Mobile Number"] == "Direct Identifier"
    assert by_col["PHONE_NUMBER"] == "Direct Identifier"
    assert by_col["Aadhaar"] == "Direct Identifier"
    assert by_col["PAN"] == "Direct Identifier"
    assert by_col["pan_number"] == "Direct Identifier"
    assert by_col["fullName"] == "Direct Identifier"
    assert by_col["Date_of_Birth"] == "Quasi-Identifier"
    assert by_col["user-age"] == "Quasi-Identifier"


def test_pattern_coverage_does_not_exceed_100_percent():
    data = pd.DataFrame({
        "Notes": [
            "a@example.com and b@example.com",
            "c@example.com",
        ]
    })
    results = detect_pii(data)
    email_row = results[results["Detected Type"] == "Email"].iloc[0]
    assert email_row["Match Count"] == 3
    assert email_row["Coverage (%)"] == 100.0
