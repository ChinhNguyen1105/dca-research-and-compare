import numpy as np
import pytest

from app.algorithms.benchmark_data import (
    load_csv_file,
    load_csv_file_with_feature_names,
    sample_indices_preserving_clusters,
)


def test_load_csv_with_header_and_target_column(tmp_path):
    csv_file = tmp_path / "dataset.csv"
    csv_file.write_text(
        "feature_a,feature_b,label\n"
        "1,10,A\n"
        "2,20,B\n"
        "3,30,A\n",
        encoding="utf-8",
    )

    X, labels = load_csv_file(
        csv_file,
        target_column="label",
        has_header=True,
    )

    assert X.shape == (3, 2)
    assert labels.tolist() == ["A", "B", "A"]
    assert np.isfinite(X).all()
    assert np.all(X >= 0)
    assert np.all(X <= 1)


def test_load_csv_excludes_identifier_column(tmp_path):
    csv_file = tmp_path / "dataset.csv"
    csv_file.write_text(
        "id,feature_a,feature_b,label\n"
        "101,1,10,A\n"
        "102,2,20,B\n"
        "103,3,30,A\n",
        encoding="utf-8",
    )

    X, labels = load_csv_file(
        csv_file,
        target_column="label",
        has_header=True,
    )

    # Cột id bị loại khỏi tập đặc trưng.
    assert X.shape == (3, 2)
    assert labels.tolist() == ["A", "B", "A"]


def test_load_csv_normalizes_numeric_features(tmp_path):
    csv_file = tmp_path / "numeric.csv"
    csv_file.write_text(
        "x,y,label\n"
        "10,100,A\n"
        "20,200,B\n"
        "30,300,A\n",
        encoding="utf-8",
    )

    X, _ = load_csv_file(
        csv_file,
        target_column="label",
        has_header=True,
    )

    assert np.allclose(X.min(axis=0), 0.0)
    assert np.allclose(X.max(axis=0), 1.0)


def test_load_csv_handles_missing_numeric_values(tmp_path):
    csv_file = tmp_path / "missing.csv"
    csv_file.write_text(
        "x,y,label\n"
        "1,10,A\n"
        "?,20,B\n"
        "3,30,A\n",
        encoding="utf-8",
    )

    X, labels = load_csv_file(
        csv_file,
        target_column="label",
        has_header=True,
    )

    assert X.shape == (3, 2)
    assert labels.tolist() == ["A", "B", "A"]
    assert np.isfinite(X).all()


def test_load_csv_encodes_categorical_features(tmp_path):
    csv_file = tmp_path / "categorical.csv"
    csv_file.write_text(
        "color,weight,label\n"
        "red,1,A\n"
        "blue,2,B\n"
        "red,3,A\n",
        encoding="utf-8",
    )

    X, labels = load_csv_file(
        csv_file,
        target_column="label",
        has_header=True,
    )

    # Một cột categorical được OneHotEncoder mở rộng thành hai cột.
    assert X.shape == (3, 3)
    assert labels.tolist() == ["A", "B", "A"]
    assert np.isfinite(X).all()


def test_load_csv_without_target_returns_none_labels(tmp_path):
    csv_file = tmp_path / "features.csv"
    csv_file.write_text(
        "x,y\n"
        "1,10\n"
        "2,20\n"
        "3,30\n",
        encoding="utf-8",
    )

    X, labels = load_csv_file(
        csv_file,
        include_target=False,
        has_header=True,
    )

    assert X.shape == (3, 2)
    assert labels is None


def test_load_csv_rejects_target_column_when_target_is_disabled(tmp_path):
    csv_file = tmp_path / "dataset.csv"
    csv_file.write_text(
        "x,y,label\n"
        "1,10,A\n"
        "2,20,B\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="target_column"):
        load_csv_file(
            csv_file,
            target_column="label",
            include_target=False,
            has_header=True,
        )


def test_load_csv_rejects_inconsistent_row_lengths(tmp_path):
    csv_file = tmp_path / "invalid.csv"
    csv_file.write_text(
        "x,y,label\n"
        "1,10,A\n"
        "2,B\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="same number of columns"):
        load_csv_file(csv_file, has_header=True)


def test_load_csv_rejects_missing_target_labels(tmp_path):
    csv_file = tmp_path / "missing_label.csv"
    csv_file.write_text(
        "x,y,label\n"
        "1,10,A\n"
        "2,20,?\n"
        "3,30,B\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="missing labels"):
        load_csv_file(
            csv_file,
            target_column="label",
            has_header=True,
        )


def test_load_csv_rejects_target_with_only_one_class(tmp_path):
    csv_file = tmp_path / "one_class.csv"
    csv_file.write_text(
        "x,y,label\n"
        "1,10,A\n"
        "2,20,A\n"
        "3,30,A\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="at least two distinct labels"):
        load_csv_file(
            csv_file,
            target_column="label",
            has_header=True,
        )


def test_load_csv_rejects_nonexistent_target_column(tmp_path):
    csv_file = tmp_path / "dataset.csv"
    csv_file.write_text(
        "x,y,label\n"
        "1,10,A\n"
        "2,20,B\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="was not found uniquely"):
        load_csv_file(
            csv_file,
            target_column="unknown",
            has_header=True,
        )


def test_load_csv_rejects_dataset_with_too_few_rows(tmp_path):
    csv_file = tmp_path / "small.csv"
    csv_file.write_text(
        "x,y\n"
        "1,10\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="at least two data rows"):
        load_csv_file(
            csv_file,
            include_target=False,
            has_header=True,
        )


def test_load_csv_supports_semicolon_delimiter(tmp_path):
    csv_file = tmp_path / "semicolon.csv"
    csv_file.write_text(
        "x;y;label\n"
        "1;10;A\n"
        "2;20;B\n"
        "3;30;A\n",
        encoding="utf-8",
    )

    X, labels = load_csv_file(
        csv_file,
        target_column="label",
        has_header=True,
    )

    assert X.shape == (3, 2)
    assert labels.tolist() == ["A", "B", "A"]
