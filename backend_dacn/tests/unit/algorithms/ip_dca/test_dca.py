import numpy as np
import pytest

from app.algorithms.model.dca import (
    ip_dca,
    mssc_objective,
    hard_mssc_objective,
    penalty,
)


@pytest.fixture
def sample_data():
    return np.array([
        [0.0, 0.0],
        [0.1, 0.2],
        [0.2, 0.1],
        [0.15, 0.15],
        [0.8, 0.9],
        [0.9, 0.8],
        [0.85, 0.95],
        [1.0, 1.0],
    ])


def test_ip_dca_returns_valid_result(sample_data):
    result = ip_dca(
        sample_data,
        n_clusters=2,
        n_init=2,
        max_iter=30,
        random_state=42,
        vns_init=False,
    )

    assert result["labels"].shape == (len(sample_data),)
    assert result["memberships"].shape == (2, len(sample_data))
    assert result["centers"].shape == (2, sample_data.shape[1])

    assert np.isfinite(result["labels"]).all()
    assert np.isfinite(result["memberships"]).all()
    assert np.isfinite(result["centers"]).all()

    assert set(np.unique(result["labels"])).issubset({0, 1})


def test_memberships_satisfy_simplex_constraints(sample_data):
    result = ip_dca(
        sample_data,
        n_clusters=2,
        n_init=1,
        max_iter=20,
        random_state=42,
        vns_init=False,
    )

    memberships = result["memberships"]

    assert np.all(memberships >= -1e-10)
    assert np.allclose(memberships.sum(axis=0), 1.0)


def test_ip_dca_is_reproducible(sample_data):
    kwargs = {
        "n_clusters": 2,
        "n_init": 2,
        "max_iter": 30,
        "random_state": 123,
        "vns_init": False,
    }

    first = ip_dca(sample_data, **kwargs)
    second = ip_dca(sample_data, **kwargs)

    assert np.array_equal(first["labels"], second["labels"])
    assert np.allclose(first["centers"], second["centers"])
    assert np.isclose(
        first["penalized_objective"],
        second["penalized_objective"],
    )


def test_objective_values_are_non_negative(sample_data):
    result = ip_dca(
        sample_data,
        n_clusters=2,
        n_init=1,
        max_iter=20,
        random_state=42,
        vns_init=False,
    )

    assert result["mssc"] >= 0
    assert result["soft_mssc"] >= 0
    assert result["hard_mssc"] >= 0
    assert result["penalty"] >= 0
    assert result["penalized_objective"] >= 0


def test_objective_history_does_not_increase_significantly(sample_data):
    result = ip_dca(
        sample_data,
        n_clusters=2,
        n_init=1,
        max_iter=30,
        random_state=42,
        vns_init=False,
    )

    history = np.asarray(result["objective_history"])

    assert len(history) >= 1
    assert np.isfinite(history).all()
    assert np.all(np.diff(history) <= 1e-8)


def test_ip_dca_rejects_invalid_cluster_count(sample_data):
    with pytest.raises(ValueError):
        ip_dca(sample_data, n_clusters=1)


def test_ip_dca_rejects_nan_values(sample_data):
    invalid_data = sample_data.copy()
    invalid_data[0, 0] = np.nan

    with pytest.raises(ValueError):
        ip_dca(invalid_data, n_clusters=2)


def test_ip_dca_rejects_invalid_n_init(sample_data):
    with pytest.raises(ValueError):
        ip_dca(sample_data, n_clusters=2, n_init=0)


def test_ip_dca_rejects_invalid_t(sample_data):
    with pytest.raises(ValueError):
        ip_dca(sample_data, n_clusters=2, t=0)


def test_mssc_objective_is_non_negative(sample_data):
    centers = np.array([
        [0.1, 0.1],
        [0.9, 0.9],
    ])

    memberships = np.zeros((2, len(sample_data)))
    memberships[0, :4] = 1.0
    memberships[1, 4:] = 1.0

    assert mssc_objective(sample_data, memberships, centers) >= 0


def test_hard_mssc_objective_is_non_negative(sample_data):
    labels = np.array([0, 0, 0, 0, 1, 1, 1, 1])

    assert hard_mssc_objective(sample_data, labels) >= 0


def test_penalty_is_zero_for_hard_memberships():
    memberships = np.array([
        [1.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 1.0],
    ])

    assert penalty(memberships) == 0.0
