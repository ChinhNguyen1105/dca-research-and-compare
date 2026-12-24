import csv
import io
from collections import Counter
from typing import Any


MISSING_VALUES = {"", "?", "na", "n/a", "null", "none", "nan"}
SUPPORTED_DELIMITERS = {",", ";", "\t", "|"}


def is_missing_value(value: str) -> bool:
    """Check whether a cell represents a missing value."""
    return value.strip().casefold() in MISSING_VALUES


def validate_delimiter(delimiter: str) -> None:
    if delimiter not in SUPPORTED_DELIMITERS:
        raise ValueError(
            "Delimiter must be one of comma, semicolon, tab or pipe."
        )


def validate_encoding(encoding: str) -> None:
    try:
        "".encode(encoding)
    except LookupError as exc:
        raise ValueError(f"Unsupported encoding: {encoding}") from exc


def validate_csv_content(
    content: bytes,
    *,
    encoding: str = "utf-8",
    delimiter: str = ",",
    has_header: bool = True,
    target_column: str | None = None,
    check_duplicates: bool = True,
    check_missing_values: bool = True,
    check_invalid_values: bool = True,
) -> dict[str, Any]:
    """
    Validate CSV structure and report missing and duplicate values.

    This function does not modify or preprocess the original dataset.
    """
    validate_delimiter(delimiter)
    validate_encoding(encoding)

    errors: list[str] = []
    warnings: list[str] = []

    try:
        text = content.decode(encoding)
    except UnicodeDecodeError:
        return {
            "is_valid": False,
            "row_count": 0,
            "column_count": 0,
            "missing_values": {},
            "duplicate_rows": 0,
            "warnings": [],
            "errors": ["File cannot be decoded using the selected encoding."],
        }

    try:
        reader = csv.reader(
            io.StringIO(text, newline=""),
            delimiter=delimiter,
            strict=True,
        )
        rows = [
            [cell.strip() for cell in row]
            for row in reader
            if any(cell.strip() for cell in row)
        ]
    except csv.Error as exc:
        return {
            "is_valid": False,
            "row_count": 0,
            "column_count": 0,
            "missing_values": {},
            "duplicate_rows": 0,
            "warnings": [],
            "errors": [f"Invalid CSV structure: {exc}"],
        }

    if not rows:
        return {
            "is_valid": False,
            "row_count": 0,
            "column_count": 0,
            "missing_values": {},
            "duplicate_rows": 0,
            "warnings": [],
            "errors": ["CSV file is empty."],
        }

    column_count = len(rows[0])

    if column_count == 0:
        errors.append("CSV must contain at least one column.")

    malformed_rows = [
        index + 1
        for index, row in enumerate(rows)
        if len(row) != column_count
    ]

    if malformed_rows and check_invalid_values:
        errors.append(
            f"Inconsistent column count in CSV rows: {malformed_rows[:10]}."
        )

    if malformed_rows:
        rows = [row for row in rows if len(row) == column_count]

    if has_header:
        headers = rows[0]
        data_rows = rows[1:]

        if any(not header for header in headers):
            errors.append("Column names must not be empty.")

        duplicated_headers = [
            name for name, count in Counter(headers).items() if count > 1
        ]
        if duplicated_headers:
            errors.append(
                f"Duplicate column names: {duplicated_headers}."
            )
    else:
        headers = [f"column_{index}" for index in range(column_count)]
        data_rows = rows

    if not data_rows:
        errors.append("CSV does not contain any data rows.")

    if target_column is not None:
        if not has_header:
            errors.append(
                "target_column requires a CSV file with a header."
            )
        elif target_column not in headers:
            errors.append(
                f"Target column '{target_column}' does not exist."
            )

    missing_values: dict[str, int] = {}

    if check_missing_values:
        for column_index, column_name in enumerate(headers):
            count = sum(
                is_missing_value(row[column_index])
                for row in data_rows
            )
            if count:
                missing_values[column_name] = count

        if missing_values:
            warnings.append("Dataset contains missing values.")

    duplicate_rows = 0

    if check_duplicates and data_rows:
        duplicate_rows = len(data_rows) - len(set(map(tuple, data_rows)))

        if duplicate_rows:
            warnings.append("Dataset contains duplicate rows.")

    return {
        "is_valid": len(errors) == 0,
        "row_count": len(data_rows),
        "column_count": column_count,
        "missing_values": missing_values,
        "duplicate_rows": duplicate_rows,
        "warnings": warnings,
        "errors": errors,
    }
