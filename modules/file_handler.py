from io import BytesIO
import zipfile
import pandas as pd
from pandas.errors import EmptyDataError, ParserError

MAX_FILE_SIZE_MB = 20
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}

# Binary file signatures (magic bytes)
_XLSX_MAGIC = b"PK\x03\x04"
_XLS_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_KNOWN_BINARY_SIGNATURES = (
    b"\x89PNG\r\n\x1a\n",  # PNG
    b"\xff\xd8\xff",        # JPEG
    b"GIF87a",              # GIF
    b"GIF89a",              # GIF
    b"%PDF-",               # PDF
    b"PK\x03\x04",          # ZIP / XLSX / DOCX
    b"PK\x05\x06",          # Empty ZIP
    b"PK\x07\x08",          # Spanned ZIP
    b"\xd0\xcf\x11\xe0",    # OLE2 / XLS / DOC
    b"MZ",                  # Windows PE/EXE
    b"\x7fELF",             # ELF binary
    b"\x1f\x8b",            # GZIP
    b"Rar!\x1a\x07",        # RAR
    b"7z\xbc\xaf\x27\x1c",  # 7-Zip
    b"SQLite format 3\x00", # SQLite DB
)
# UTF-16/UTF-32 BOMs legitimately contain null bytes in text files
_UNICODE_TEXT_BOMS = (
    b"\xff\xfe",
    b"\xfe\xff",
    b"\xff\xfe\x00\x00",
    b"\x00\x00\xfe\xff",
)


def _get_extension(filename):
    """Extract lowercase file extension including leading dot."""
    lower = str(filename).lower().strip()
    return "." + lower.rsplit(".", 1)[-1] if "." in lower else ""


def _read_sample_header(uploaded_file, size=32):
    """Read up to `size` bytes from an uploaded file without altering caller position."""
    if hasattr(uploaded_file, "getvalue"):
        return bytes(uploaded_file.getvalue()[:size])
    if hasattr(uploaded_file, "seek") and hasattr(uploaded_file, "read"):
        pos = uploaded_file.tell() if hasattr(uploaded_file, "tell") else 0
        try:
            uploaded_file.seek(0)
            return bytes(uploaded_file.read(size))
        finally:
            uploaded_file.seek(pos)
    return b""


def _looks_like_binary_csv(content):
    """
    Detect binary content disguised as a CSV file.
    Preserves legitimate UTF-8, UTF-16, UTF-32, and cp1252/latin-1 text CSVs.
    """
    if not content:
        return False

    header = content[:32]
    for sig in _KNOWN_BINARY_SIGNATURES:
        if header.startswith(sig):
            return True

    # Allow UTF-16 / UTF-32 BOM text encodings even though they include null bytes
    if header.startswith(_UNICODE_TEXT_BOMS):
        return False

    sample = content[:8192]
    if b"\x00" in sample:
        return True

    # Reject high ratio of non-printable ASCII control characters
    # (allow tab=9, LF=10, CR=13, and high-byte extended characters >= 128)
    control_bytes = sum(
        1 for b in sample
        if b < 32 and b not in (9, 10, 13)
    )
    if sample and (control_bytes / len(sample)) > 0.05:
        return True

    return False


def _is_valid_xlsx(content):
    """Verify bytes represent a valid OOXML (.xlsx) ZIP archive."""
    if not content.startswith(_XLSX_MAGIC):
        return False
    try:
        with zipfile.ZipFile(BytesIO(content), "r") as zf:
            names = set(zf.namelist())
            return (
                "[Content_Types].xml" in names
                and any(name.startswith("xl/") for name in names)
            )
    except (zipfile.BadZipFile, OSError, ValueError):
        return False


def _is_valid_xls(content):
    """Verify bytes start with the legacy Excel OLE2 compound document header."""
    return content.startswith(_XLS_MAGIC)


def validate_upload(uploaded_file):
    """
    Validate file extension, size, non-emptiness, and basic content signature
    before attempting to parse a dataset.
    """
    if uploaded_file is None:
        return False, "No file was uploaded."

    filename = getattr(uploaded_file, "name", None)
    if not filename or not isinstance(filename, str):
        return False, "Uploaded file is missing a valid filename."

    extension = _get_extension(filename)
    if extension not in ALLOWED_EXTENSIONS:
        return False, "Unsupported file type. Upload a CSV or Excel file."

    size_bytes = getattr(uploaded_file, "size", None)
    if size_bytes is None:
        return False, "Unable to determine uploaded file size."

    if size_bytes == 0:
        return False, "The uploaded file is empty."

    if size_bytes > MAX_FILE_SIZE_BYTES:
        return False, f"File is too large. Maximum size is {MAX_FILE_SIZE_MB} MB."

    # Lightweight header check without loading oversized files
    header_sample = _read_sample_header(uploaded_file, size=8192)
    if not header_sample:
        return False, "The uploaded file is empty."

    if extension == ".csv" and _looks_like_binary_csv(header_sample):
        return False, "The file appears to contain binary content and is not a valid CSV file."

    if extension == ".xlsx" and not header_sample.startswith(_XLSX_MAGIC):
        return False, "The file is not a valid XLSX Excel workbook."

    if extension == ".xls" and not header_sample.startswith(_XLS_MAGIC):
        return False, "The file is not a valid XLS Excel workbook."

    return True, "File validation passed."


def load_dataset(uploaded_file):
    """
    Read a validated CSV or Excel upload into a pandas DataFrame.
    Raises ValueError with a safe, user-friendly message on invalid content.
    """
    if uploaded_file is None:
        raise ValueError("No file was uploaded.")

    filename = getattr(uploaded_file, "name", "")
    extension = _get_extension(filename)
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type. Upload a CSV or Excel file.")

    size_bytes = getattr(uploaded_file, "size", None)
    if size_bytes is not None:
        if size_bytes == 0:
            raise ValueError("The uploaded file is empty.")
        if size_bytes > MAX_FILE_SIZE_BYTES:
            raise ValueError(f"File is too large. Maximum size is {MAX_FILE_SIZE_MB} MB.")

    content = uploaded_file.getvalue()
    if not content:
        raise ValueError("The uploaded file is empty.")

    if len(content) > MAX_FILE_SIZE_BYTES:
        raise ValueError(f"File is too large. Maximum size is {MAX_FILE_SIZE_MB} MB.")

    if extension == ".csv":
        if _looks_like_binary_csv(content):
            raise ValueError(
                "The file appears to contain binary content and cannot be read as a CSV file."
            )

        # Try common encodings without writing the uploaded file to disk.
        # Only attempt UTF-16 when a UTF-16 BOM is present so arbitrary even-length
        # single-byte encodings (e.g. cp1252) are not misdecoded as UTF-16.
        if content.startswith((b"\xff\xfe", b"\xfe\xff")):
            candidate_encodings = ("utf-16", "utf-8-sig", "utf-8", "cp1252", "latin-1")
        else:
            candidate_encodings = ("utf-8-sig", "utf-8", "cp1252", "latin-1")

        last_error = None
        for encoding in candidate_encodings:
            try:
                text = content.decode(encoding)
            except UnicodeDecodeError as exc:
                last_error = exc
                continue

            if not text.strip():
                raise ValueError("The uploaded CSV file contains no data.")

            try:
                return pd.read_csv(BytesIO(content), encoding=encoding)
            except UnicodeDecodeError as exc:
                last_error = exc
                continue
            except EmptyDataError as exc:
                raise ValueError("The uploaded CSV file contains no data.") from exc
            except ParserError as exc:
                raise ValueError(
                    "The CSV file is malformed and could not be parsed. "
                    "Check delimiters, quotes, and row formatting."
                ) from exc
            except Exception as exc:
                raise ValueError(
                    "The CSV file could not be read. Check that it is properly formatted."
                ) from exc

        raise ValueError("Unable to determine CSV text encoding.") from last_error

    if extension == ".xlsx":
        if not _is_valid_xlsx(content):
            raise ValueError("The uploaded file is not a valid XLSX Excel workbook.")
        try:
            return pd.read_excel(BytesIO(content), engine="openpyxl")
        except Exception as exc:
            raise ValueError(
                "The XLSX Excel file could not be read. Check that it is not corrupted or password-protected."
            ) from exc

    if extension == ".xls":
        if not _is_valid_xls(content):
            raise ValueError("The uploaded file is not a valid XLS Excel workbook.")
        try:
            return pd.read_excel(BytesIO(content), engine="xlrd")
        except Exception as exc:
            raise ValueError(
                "The XLS Excel file could not be read. Check that it is not corrupted or password-protected."
            ) from exc

    raise ValueError("Unsupported file type.")
