import pytest

from app.core.exceptions import StorageError
from app.storage.local_storage import LocalStorage


def test_save_file(tmp_path):
    storage = LocalStorage(root=tmp_path / "storage")

    path = storage.save(b"name,age\nAlice,20", "data.csv")

    assert path.exists()
    assert path.read_bytes() == b"name,age\nAlice,20"


def test_exists_returns_true_for_saved_file(tmp_path):
    storage = LocalStorage(root=tmp_path / "storage")
    path = storage.save(b"hello", "data.csv")

    assert storage.exists(path) is True


def test_exists_returns_false_for_missing_file(tmp_path):
    storage = LocalStorage(root=tmp_path / "storage")

    assert storage.exists(tmp_path / "storage" / "missing.csv") is False


def test_delete_file(tmp_path):
    storage = LocalStorage(root=tmp_path / "storage")
    path = storage.save(b"hello", "data.csv")

    assert storage.delete(path) is True
    assert path.exists() is False


def test_delete_missing_file_returns_false(tmp_path):
    storage = LocalStorage(root=tmp_path / "storage")

    assert storage.delete(
        tmp_path / "storage" / "missing.csv"
    ) is False


def test_reject_path_outside_storage(tmp_path):
    storage = LocalStorage(root=tmp_path / "storage")
    outside_file = tmp_path / "outside.csv"
    outside_file.write_text("hello", encoding="utf-8")

    with pytest.raises(StorageError):
        storage.delete(outside_file)

    assert outside_file.exists()


def test_exists_returns_false_for_outside_path(tmp_path):
    storage = LocalStorage(root=tmp_path / "storage")
    outside_file = tmp_path / "outside.csv"

    assert storage.exists(outside_file) is False
