from io import BytesIO
import pandas as pd
import pytest

from modules.file_handler import (
    MAX_FILE_SIZE_BYTES,
    load_dataset,
    validate_upload,
)


class FakeUploadedFile:
    """Minimal Streamlit UploadedFile test double."""

    def __init__(self, name, content, size=None):
        self.name = name
        self._content = content
        self.size = len(content) if size is None else size
        self._pos = 0

    def getvalue(self):
        return self._content

    def seek(self, pos):
        self._pos = pos

    def tell(self):
        return self._pos

    def read(self, size=-1):
        if size is None or size < 0:
            data = self._content[self._pos:]
            self._pos = len(self._content)
            return data
        data = self._content[self._pos:self._pos + size]
        self._pos += len(data)
        return data


def _make_xlsx_bytes(df):
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
    return buf.getvalue()


def test_valid_csv_upload_and_load():
    content = b"Name,Age,City\nRahul,25,Chennai\nPriya,30,Mumbai\n"
    f = FakeUploadedFile("customers.csv", content)

    valid, msg = validate_upload(f)
    assert valid is True
    assert "passed" in msg.lower()

    df = load_dataset(f)
    assert list(df.columns) == ["Name", "Age", "City"]
    assert len(df) == 2


def test_valid_csv_with_utf16_bom():
    text = "Name,City\nAsha,Pune\nVikram,Delhi\n"
    content = text.encode("utf-16")
    f = FakeUploadedFile("utf16.csv", content)

    valid, _ = validate_upload(f)
    assert valid is True

    df = load_dataset(f)
    assert df["City"].tolist() == ["Pune", "Delhi"]


def test_valid_csv_with_utf8_bom_and_cp1252():
    utf8_bom = "Name,Note\nJosé,Café\n".encode("utf-8-sig")
    f_bom = FakeUploadedFile("bom.csv", utf8_bom)
    assert validate_upload(f_bom)[0] is True
    assert load_dataset(f_bom).loc[0, "Note"] == "Café"

    cp1252 = "Name,Price\nItem,€10\n".encode("cp1252")
    f_cp = FakeUploadedFile("cp1252.csv", cp1252)
    assert validate_upload(f_cp)[0] is True
    assert load_dataset(f_cp).loc[0, "Price"] == "€10"


def test_valid_xlsx_upload_and_load():
    source = pd.DataFrame({"Age": [22, 35], "City": ["Chennai", "Delhi"]})
    xlsx_bytes = _make_xlsx_bytes(source)
    f = FakeUploadedFile("sample.xlsx", xlsx_bytes)

    valid, _ = validate_upload(f)
    assert valid is True

    df = load_dataset(f)
    assert df.equals(source)


def test_invalid_extension_rejected():
    f = FakeUploadedFile("script.exe", b"print('hi')")
    valid, msg = validate_upload(f)
    assert valid is False
    assert "unsupported" in msg.lower()

    with pytest.raises(ValueError):
        load_dataset(f)


def test_empty_file_and_whitespace_csv_rejected():
    empty = FakeUploadedFile("empty.csv", b"")
    valid, msg = validate_upload(empty)
    assert valid is False
    assert "empty" in msg.lower()

    with pytest.raises(ValueError):
        load_dataset(empty)

    ws = FakeUploadedFile("whitespace.csv", b"   \r\n  \n")
    assert validate_upload(ws)[0] is True
    with pytest.raises(ValueError, match="no data"):
        load_dataset(ws)


def test_oversized_file_rejected_without_reading_all():
    oversized = FakeUploadedFile(
        "huge.csv",
        b"a,b\n1,2\n",
        size=MAX_FILE_SIZE_BYTES + 1,
    )
    valid, msg = validate_upload(oversized)
    assert valid is False
    assert "too large" in msg.lower()

    with pytest.raises(ValueError, match="too large"):
        load_dataset(oversized)


@pytest.mark.parametrize(
    "payload",
    [
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDRfakeimage",
        b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\n",
        b"PK\x03\x04\x14\x00\x00\x00fakezipdata",
        b"MZ\x90\x00\x03\x00\x00\x00fakeexe",
        b"hello\x00world\x00binary\x00data",
    ],
)
def test_binary_content_disguised_as_csv_rejected(payload):
    f = FakeUploadedFile("fake.csv", payload)
    valid, msg = validate_upload(f)
    assert valid is False
    assert "binary" in msg.lower()

    with pytest.raises(ValueError, match="binary"):
        load_dataset(f)


def test_malformed_xlsx_and_xls_rejected():
    bad_xlsx = FakeUploadedFile("bad.xlsx", b"not really an excel file")
    assert validate_upload(bad_xlsx)[0] is False
    with pytest.raises(ValueError):
        load_dataset(bad_xlsx)

    # Valid ZIP signature but not an OOXML workbook
    fake_zip = FakeUploadedFile("not_xlsx.xlsx", b"PK\x03\x04" + b"\x00" * 50)
    with pytest.raises(ValueError, match="not a valid XLSX"):
        load_dataset(fake_zip)

    bad_xls = FakeUploadedFile("bad.xls", b"plain text pretending to be xls")
    assert validate_upload(bad_xls)[0] is False
    with pytest.raises(ValueError):
        load_dataset(bad_xls)


def test_malformed_csv_raises_safe_value_error():
    # Mismatched quotes / inconsistent columns that trigger ParserError
    malformed = b'a,b\n1,2\n3,4,5,6\n7,8,9\n'
    f = FakeUploadedFile("malformed.csv", malformed)
    assert validate_upload(f)[0] is True
    with pytest.raises(ValueError, match="malformed|could not be parsed|could not be read"):
        load_dataset(f)


def test_none_upload_rejected():
    valid, msg = validate_upload(None)
    assert valid is False
    assert "no file" in msg.lower()
    with pytest.raises(ValueError):
        load_dataset(None)


def test_corrupt_ole2_xls_raises_safe_value_error():
    # Starts with valid OLE2 XLS magic bytes but is not a valid BIFF workbook
    corrupt_xls = FakeUploadedFile(
        "corrupt.xls",
        b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 64,
    )
    # Header check passes validate_upload; full parse in load_dataset must reject safely
    assert validate_upload(corrupt_xls)[0] is True
    with pytest.raises(ValueError, match="XLS Excel file could not be read"):
        load_dataset(corrupt_xls)

