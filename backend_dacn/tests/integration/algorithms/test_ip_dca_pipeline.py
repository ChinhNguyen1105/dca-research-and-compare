import numpy as np

from app.algorithms.benchmark_data import load_csv_file
from app.algorithms.model.dca import ip_dca


def test_ip_dca_pipeline_with_target_column(tmp_path):
    csv_path = tmp_path / "customers.csv"

    csv_path.write_text(
        "id,income,spending,target\n"
        "1,20,15,A\n"
        "2,22,18,A\n"
        "3,24,20,A\n"
        "4,25,17,A\n"
        "5,80,85,B\n"
        "6,82,88,B\n"
        "7,85,90,B\n"
        "8,88,87,B\n",
        encoding="utf-8",
    )

    features, true_labels = load_csv_file(csv_path)

    assert features.shape == (8, 2)
    assert true_labels is not None
    assert len(true_labels) == 8

    progress = []

    result = ip_dca(
        features,
        n_clusters=2,
        n_init=1,
        max_iter=100,
        random_state=42,
        vns_init=False,
        progress_callback=lambda completed, total: progress.append(
            (completed, total)
        ),
    )

    predicted_labels = result["labels"]

    assert predicted_labels.shape == (8,)
    assert len(np.unique(predicted_labels)) == 2
    assert np.isfinite(result["penalized_objective"])
    assert result["iterations"] > 0
    assert progress == [(1, 1)]


def test_ip_dca_pipeline_without_target_column(tmp_path):
    csv_path = tmp_path / "unlabeled.csv"

    csv_path.write_text(
        "income,spending\n"
        "20,15\n"
        "22,18\n"
        "24,20\n"
        "25,17\n"
        "80,85\n"
        "82,88\n"
        "85,90\n"
        "88,87\n",
        encoding="utf-8",
    )

    features, labels = load_csv_file(
        csv_path,
        include_target=False,
    )

    assert features.shape == (8, 2)
    assert labels is None

    result = ip_dca(
        features,
        n_clusters=2,
        n_init=1,
        max_iter=100,
        random_state=42,
        vns_init=False,
    )

    assert result["labels"].shape == (8,)
    assert len(np.unique(result["labels"])) == 2
    assert np.isfinite(result["penalized_objective"])


def test_ip_dca_pipeline_is_reproducible(tmp_path):
    csv_path = tmp_path / "reproducible.csv"

    csv_path.write_text(
        "x,y,target\n"
        "0.0,0.0,A\n"
        "0.1,0.1,A\n"
        "0.2,0.2,A\n"
        "0.3,0.3,A\n"
        "0.8,0.8,B\n"
        "0.9,0.9,B\n"
        "1.0,1.0,B\n"
        "1.1,1.1,B\n",
        encoding="utf-8",
    )

    features, _ = load_csv_file(csv_path)

    first = ip_dca(
        features,
        n_clusters=2,
        n_init=1,
        max_iter=100,
        random_state=42,
        vns_init=False,
    )

    second = ip_dca(
        features,
        n_clusters=2,
        n_init=1,
        max_iter=100,
        random_state=42,
        vns_init=False,
    )

    np.testing.assert_array_equal(
        first["labels"],
        second["labels"],
    )
    assert first["penalized_objective"] == second["penalized_objective"]
