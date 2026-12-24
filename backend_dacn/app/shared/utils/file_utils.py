from pathlib import Path
from uuid import uuid4

from app.core.config import settings


def validate_file_extension(filename: str) -> None:
    """Accept CSV files only."""
    if not filename or Path(filename).suffix.lower() != ".csv":
        raise ValueError("Only CSV files are supported.")


def validate_file_size(file_size: int) -> None:
    """Validate uploaded file size against the configured limit."""
    if file_size < 0:
        raise ValueError("File size cannot be negative.")

    if file_size > settings.max_upload_size_bytes:
        raise ValueError(
            f"File exceeds the maximum allowed size "
            f"of {settings.MAX_UPLOAD_SIZE_MB} MB."
        )


def get_safe_filename(filename: str) -> str:
    """Generate a unique storage filename without trusting user input."""
    validate_file_extension(filename)
    return f"{uuid4().hex}.csv"


def resolve_storage_path(filename: str, directory: Path | None = None) -> Path:
    """Resolve a safe storage path inside the configured storage directory."""
    if not filename or Path(filename).name != filename:
        raise ValueError("Invalid storage filename.")

    if Path(filename).suffix.lower() != ".csv":
        raise ValueError("Only CSV storage files are supported.")

    root = (directory or settings.storage_path).resolve()
    root.mkdir(parents=True, exist_ok=True)

    destination = (root / filename).resolve()

    if destination.parent != root:
        raise ValueError("Storage path is outside the storage directory.")

    return destination


def save_file(content: bytes, filename: str, directory: Path | None = None) -> Path:
    """Save file content after validating its size and storage name."""
    validate_file_size(len(content))

    safe_filename = get_safe_filename(filename)
    destination = resolve_storage_path(safe_filename, directory)

    try:
        destination.write_bytes(content)
    except OSError as exc:
        raise OSError(f"Could not save uploaded file: {exc}") from exc

    return destination


def delete_file(path: Path) -> None:
    """Delete a file if it exists."""
    if path.exists() and path.is_file():
        path.unlink()
