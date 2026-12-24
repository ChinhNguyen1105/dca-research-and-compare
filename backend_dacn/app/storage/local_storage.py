
from pathlib import Path

from app.core.config import settings
from app.core.exceptions import StorageError
from app.shared.utils.file_utils import (
    delete_file as remove_file,
    save_file as write_file,
)


class LocalStorage:
    """Manage uploaded files in the configured local storage directory."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = (root or settings.storage_path).resolve()
        self.datasets_dir = (self.root / "datasets").resolve()

        self.datasets_dir.mkdir(parents=True, exist_ok=True)

    def save(self, content: bytes, original_filename: str) -> Path:
        """Save an uploaded dataset inside the datasets directory."""
        try:
            return write_file(
                content=content,
                filename=original_filename,
                directory=self.datasets_dir,
            )
        except (OSError, ValueError) as exc:
            if isinstance(exc, ValueError):
                raise

            raise StorageError(
                "Could not save the uploaded file."
            ) from exc

    def exists(self, path: str | Path) -> bool:
        """Check whether a file exists inside the configured storage directory."""
        try:
            safe_path = self._resolve_managed_path(path)
            return safe_path.is_file()
        except ValueError:
            return False

    def delete(self, path: str | Path) -> bool:
        """Delete a managed file."""
        try:
            safe_path = self._resolve_managed_path(path)

            if not safe_path.exists():
                return False

            if not safe_path.is_file():
                raise StorageError(
                    "Storage path does not reference a regular file."
                )

            remove_file(safe_path)
            return True

        except ValueError as exc:
            raise StorageError(
                "Cannot delete a file outside the configured storage directory."
            ) from exc
        except OSError as exc:
            raise StorageError(
                "Could not delete the stored file."
            ) from exc

    def _resolve_managed_path(self, path: str | Path) -> Path:
        """Resolve a path and ensure it belongs to this storage instance."""
        candidate = Path(path).resolve()
        root = self.root.resolve()

        try:
            candidate.relative_to(root)
        except ValueError as exc:
            raise ValueError(
                "Path is outside the configured storage directory."
            ) from exc

        if candidate == root:
            raise ValueError("Storage root cannot be used as a file.")

        return candidate
