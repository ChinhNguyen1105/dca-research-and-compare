from __future__ import annotations

import time
from typing import Any

import numpy as np
from sklearn.metrics import adjusted_rand_score, davies_bouldin_score, silhouette_score
from threadpoolctl import threadpool_limits

from app.algorithms.evaluate_mw_kmeans import (
    SILHOUETTE_SAMPLE_SIZE,
    score_clustering as core_score_clustering,
)
from app.algorithms.model.dca import ip_dca
from app.algorithms.model.gk_rdca import GKRDCA
from app.algorithms.model.kmeans import kmeans
from app.algorithms.model.mw_kmeans import MWKMeans

SUPPORTED_ALGORITHMS = ("IP_DCA", "KMEANS", "MW_KMEANS", "GK_RDCA")

ALGORITHM_NAMES = {
    "IP_DCA": "IP-DCA",
    "KMEANS": "K-Means",
    "MW_KMEANS": "MW-K-Means",
    "GK_RDCA": "GK-RDCA",
}

DEFAULT_ALGORITHM_PARAMETERS: dict[str, dict[str, Any]] = {
    "IP_DCA": {
        "t": 10.0,
        "max_iter": 1000,
        "tol": 1e-6,
        "n_init": 10,
    },
    "KMEANS": {
        "max_iter": 300,
        "n_init": 10,
    },
    "MW_KMEANS": {
        "beta": 0.05,
        "theta": 0.5,
        "max_iter": 300,
        "tol": 1e-5,
        "remove_noise": False,
        "n_init": 10,
    },
    "GK_RDCA": {
        "sigma": 1.0,
        "rho": None,
        "tau": 0.1,
        "max_iter": 300,
        "tol": 1e-5,
        "n_init": 10,
    },
}

ALLOWED_ALGORITHM_PARAMETERS: dict[str, set[str]] = {
    code: set(params.keys()) for code, params in DEFAULT_ALGORITHM_PARAMETERS.items()
}

SUPPORTED_SENSITIVITY_PARAMETERS: dict[str, set[str]] = {
    "IP_DCA": {"n_clusters", "t", "max_iter", "tol", "n_init"},
    "KMEANS": {"n_clusters", "max_iter", "n_init"},
    "MW_KMEANS": {"n_clusters", "beta", "theta", "max_iter", "tol", "n_init"},
    "GK_RDCA": {"n_clusters", "sigma", "rho", "tau", "max_iter", "tol", "n_init"},
}

ALL_METRIC_CODES = (
    "SILHOUETTE",
    "DAVIES_BOULDIN",
    "ARI",
    "ACCURACY",
    "PRECISION",
    "RECALL",
    "F1",
    "MSSC",
    "NOISE_POINTS",
)


def normalize_algorithm_code(value: str) -> str:
    cleaned = str(value).strip().upper().replace("-", "_").replace(" ", "_")
    aliases = {
        "DCA": "IP_DCA",
        "IPDCA": "IP_DCA",
        "K_MEANS": "KMEANS",
        "CLASSIC_KMEANS": "KMEANS",
        "MWKMEANS": "MW_KMEANS",
        "MW_K_MEANS": "MW_KMEANS",
        "GKRDCA": "GK_RDCA",
        "GK_R_DCA": "GK_RDCA",
    }
    return aliases.get(cleaned, cleaned)


def validate_algorithm_parameters(algorithm_code: str, parameters: dict[str, Any]) -> dict[str, Any]:
    code = normalize_algorithm_code(algorithm_code)
    if code not in SUPPORTED_ALGORITHMS:
        raise ValueError(f"Unsupported algorithm: {algorithm_code}. Choose from {list(SUPPORTED_ALGORITHMS)}.")
    allowed = ALLOWED_ALGORITHM_PARAMETERS[code]
    unknown = set(parameters.keys()) - allowed
    if unknown:
        raise ValueError(f"Unsupported {code} parameters: {sorted(unknown)}")
    merged = {**DEFAULT_ALGORITHM_PARAMETERS[code], **parameters}

    max_iter = merged.get("max_iter")
    if isinstance(max_iter, bool) or not isinstance(max_iter, (int, np.integer)) or int(max_iter) < 1:
        raise ValueError("max_iter must be a positive integer.")
    merged["max_iter"] = int(max_iter)

    n_init = merged.get("n_init")
    if isinstance(n_init, bool) or not isinstance(n_init, (int, np.integer)) or int(n_init) < 1:
        raise ValueError("n_init must be a positive integer.")
    merged["n_init"] = int(n_init)

    if code == "IP_DCA":
        t = merged["t"]
        if isinstance(t, bool) or not isinstance(t, (int, float)) or not np.isfinite(t) or float(t) <= 0:
            raise ValueError("t must be a finite number greater than 0.")
        merged["t"] = float(t)
        tol = merged["tol"]
        if isinstance(tol, bool) or not isinstance(tol, (int, float)) or not np.isfinite(tol) or float(tol) < 0:
            raise ValueError("tol must be a finite non-negative number.")
        merged["tol"] = float(tol)

    elif code == "MW_KMEANS":
        beta = merged["beta"]
        if isinstance(beta, bool) or not isinstance(beta, (int, float)) or not np.isfinite(beta) or not 0 < float(beta) < 1:
            raise ValueError("beta must be strictly between 0 and 1.")
        merged["beta"] = float(beta)
        theta = merged["theta"]
        if isinstance(theta, bool) or not isinstance(theta, (int, float)) or not np.isfinite(theta) or float(theta) <= 0:
            raise ValueError("theta must be a finite number greater than 0.")
        merged["theta"] = float(theta)
        tol = merged["tol"]
        if isinstance(tol, bool) or not isinstance(tol, (int, float)) or not np.isfinite(tol) or float(tol) < 0:
            raise ValueError("tol must be a finite non-negative number.")
        merged["tol"] = float(tol)
        if not isinstance(merged["remove_noise"], bool):
            raise ValueError("remove_noise must be a boolean.")

    elif code == "GK_RDCA":
        sigma = merged["sigma"]
        if isinstance(sigma, bool) or not isinstance(sigma, (int, float)) or not np.isfinite(sigma) or float(sigma) <= 0:
            raise ValueError("sigma must be a finite number greater than 0.")
        merged["sigma"] = float(sigma)
        tau = merged["tau"]
        if isinstance(tau, bool) or not isinstance(tau, (int, float)) or not np.isfinite(tau) or float(tau) <= 0:
            raise ValueError("tau must be a finite number greater than 0.")
        merged["tau"] = float(tau)
        rho = merged["rho"]
        if rho is not None:
            if isinstance(rho, bool) or not isinstance(rho, (int, float)) or not np.isfinite(rho):
                raise ValueError("rho must be null or a finite number.")
            min_rho = 2.0 / (merged["sigma"] ** 2)
            if float(rho) < min_rho:
                raise ValueError(f"rho must be at least 2 / sigma^2 ({min_rho:.6g}).")
            merged["rho"] = float(rho)
        tol = merged["tol"]
        if isinstance(tol, bool) or not isinstance(tol, (int, float)) or not np.isfinite(tol) or float(tol) < 0:
            raise ValueError("tol must be a finite non-negative number.")
        merged["tol"] = float(tol)

    return merged


def run_algorithm(
    algorithm_code: str,
    X: np.ndarray,
    *,
    n_clusters: int,
    parameters: dict[str, Any] | None = None,
    random_state: int = 42,
) -> dict[str, Any]:
    code = normalize_algorithm_code(algorithm_code)
    params = validate_algorithm_parameters(code, dict(parameters or {}))
    started = time.perf_counter()

    if code == "IP_DCA":
        raw = ip_dca(
            X,
            n_clusters=n_clusters,
            t=params["t"],
            max_iter=params["max_iter"],
            tol=params["tol"],
            random_state=random_state,
            n_init=params["n_init"],
        )
        runtime_seconds = time.perf_counter() - started
        labels = np.asarray(raw["labels"], dtype=int)
        return {
            "algorithm_code": code,
            "labels": labels,
            "centers": np.asarray(raw["centers"], dtype=float),
            "memberships": np.asarray(raw["memberships"], dtype=float),
            "objective_history": [float(v) for v in raw["objective_history"]],
            "iterations": int(raw["iterations"]),
            "runtime_seconds": float(runtime_seconds),
            "mssc": float(raw["mssc"]),
            "inertia": None,
            "penalty": float(raw["penalty"]),
            "penalized_objective": float(raw["penalized_objective"]),
            "objective_value": float(raw["penalized_objective"]),
            "rho": float(raw["rho"]),
            "radius": float(raw["radius"]),
            "converged": None,
            "empty_clusters": int(n_clusters - len(np.unique(labels))),
            "noise_points": 0,
            "feature_weights": None,
            "solver_details": {
                "t": params["t"],
                "rho": float(raw["rho"]),
                "radius": float(raw["radius"]),
                "penalty": float(raw["penalty"]),
                "penalized_objective": float(raw["penalized_objective"]),
            },
            "parameters": params,
        }

    if code == "KMEANS":
        best_result = None
        with threadpool_limits(limits=1):
            for init_index in range(params["n_init"]):
                candidate = kmeans(
                    X,
                    k=n_clusters,
                    max_iter=params["max_iter"],
                    random_state=random_state + init_index,
                )
                if best_result is None or candidate["inertia"] < best_result["inertia"]:
                    best_result = candidate
        runtime_seconds = time.perf_counter() - started
        if best_result is None:
            raise RuntimeError("K-Means did not produce a result.")
        labels = np.asarray(best_result["labels"], dtype=int)
        inertia = float(best_result["inertia"])
        return {
            "algorithm_code": code,
            "labels": labels,
            "centers": np.asarray(best_result["centers"], dtype=float),
            "memberships": None,
            "objective_history": None,
            "iterations": int(best_result["iterations"]),
            "runtime_seconds": float(runtime_seconds),
            "mssc": inertia,
            "inertia": inertia,
            "penalty": None,
            "penalized_objective": None,
            "objective_value": inertia,
            "rho": None,
            "radius": None,
            "converged": None,
            "empty_clusters": int(n_clusters - len(np.unique(labels))),
            "noise_points": 0,
            "feature_weights": None,
            "solver_details": {
                "inertia": inertia,
                "n_init": params["n_init"],
            },
            "parameters": params,
        }

    if code == "MW_KMEANS":
        model = MWKMeans(
            n_clusters=n_clusters,
            beta=params["beta"],
            theta=params["theta"],
            max_iter=params["max_iter"],
            tol=params["tol"],
            remove_noise=params["remove_noise"],
            n_init=params["n_init"],
            random_state=random_state,
        )
        labels = np.asarray(model.fit_predict(X), dtype=int)
        runtime_seconds = time.perf_counter() - started
        inertia = float(model.inertia_)
        noise_points = int(np.count_nonzero(labels == -1))
        non_noise = labels[labels >= 0]
        return {
            "algorithm_code": code,
            "labels": labels,
            "centers": np.asarray(model.cluster_centers_, dtype=float),
            "memberships": None,
            "objective_history": None,
            "iterations": int(model.n_iter_),
            "runtime_seconds": float(runtime_seconds),
            "mssc": inertia,
            "inertia": inertia,
            "penalty": None,
            "penalized_objective": None,
            "objective_value": inertia,
            "rho": None,
            "radius": None,
            "converged": None,
            "empty_clusters": int(n_clusters - len(np.unique(non_noise))),
            "noise_points": noise_points,
            "feature_weights": [float(w) for w in model.weights_],
            "solver_details": {
                "beta": params["beta"],
                "theta": params["theta"],
                "remove_noise": params["remove_noise"],
                "epsilon": float(model.epsilon_),
                "min_pts": int(model.min_pts_),
                "noise_points": noise_points,
                "weights": [float(w) for w in model.weights_],
                "inertia": inertia,
            },
            "parameters": params,
        }

    if code == "GK_RDCA":
        model = GKRDCA(
            n_clusters=n_clusters,
            sigma=params["sigma"],
            rho=params["rho"],
            tau=params["tau"],
            max_iter=params["max_iter"],
            tol=params["tol"],
            n_init=params["n_init"],
            random_state=random_state,
        )
        labels = np.asarray(model.fit_predict(X), dtype=int)
        runtime_seconds = time.perf_counter() - started
        return {
            "algorithm_code": code,
            "labels": labels,
            "centers": np.asarray(model.cluster_centers_, dtype=float),
            "memberships": None,
            "objective_history": [float(v) for v in model.objective_history_],
            "iterations": int(model.n_iter_),
            "runtime_seconds": float(runtime_seconds),
            "mssc": None,
            "inertia": None,
            "penalty": None,
            "penalized_objective": None,
            "objective_value": float(model.objective_value_),
            "rho": float(model.rho_),
            "radius": None,
            "converged": bool(model.converged_),
            "empty_clusters": int(model.empty_clusters_),
            "noise_points": 0,
            "feature_weights": None,
            "solver_details": {
                "sigma": float(model.sigma),
                "rho": float(model.rho_),
                "tau": float(model.tau),
                "converged": bool(model.converged_),
                "empty_clusters": int(model.empty_clusters_),
                "objective_value": float(model.objective_value_),
            },
            "parameters": params,
        }

    raise ValueError(f"Unsupported algorithm: {algorithm_code}")


def compute_metrics(
    X: np.ndarray,
    labels: np.ndarray,
    true_labels: np.ndarray | None = None,
    *,
    dataset_name: str = "dataset",
    runtime_seconds: float = 0.0,
    iterations: int = 0,
    mssc: float | None = None,
    sample_size: int | None = SILHOUETTE_SAMPLE_SIZE,
    random_state: int = 42,
) -> dict[str, Any]:
    unique_labels = np.unique(labels)
    core = core_score_clustering(
        dataset_name,
        true_labels,
        labels,
        features=X,
        n_features=X.shape[1],
        n_clusters=len(unique_labels),
        runtime_seconds=runtime_seconds,
        iterations=iterations,
    )

    silhouette_val = core["silhouette_score"]
    if sample_size is not None and len(X) > sample_size and 2 <= len(unique_labels) < len(X):
        idx = sample_indices_preserving_clusters(labels, sample_size, random_state)
        if idx is not None and 2 <= len(np.unique(labels[idx])) < len(idx):
            silhouette_val = float(silhouette_score(X[idx], labels[idx]))

    dbi_val = None
    if 2 <= len(unique_labels) < len(X):
        dbi_val = float(davies_bouldin_score(X, labels))
        if not np.isfinite(dbi_val):
            dbi_val = None

    ari_val = None
    if true_labels is not None:
        ari_val = float(adjusted_rand_score(true_labels, labels))
        if not np.isfinite(ari_val):
            ari_val = None

    return {
        "SILHOUETTE": silhouette_val if silhouette_val is None or np.isfinite(silhouette_val) else None,
        "DAVIES_BOULDIN": dbi_val,
        "ARI": ari_val,
        "ACCURACY": core["accuracy_percent"],
        "PRECISION": core["precision_macro_percent"],
        "RECALL": core["recall_macro_percent"],
        "F1": core["f1_macro_percent"],
        "MSSC": float(mssc) if mssc is not None and np.isfinite(mssc) else None,
        "NOISE_POINTS": int(core["noise_points"]),
        "CLUSTERS_FOUND": int(core["clusters"]),
        "ITERATIONS": int(core["iterations"]),
        "RUNTIME": float(runtime_seconds),
    }


def sample_indices_preserving_clusters(
    labels: np.ndarray,
    sample_size: int,
    random_state: int = 42,
) -> np.ndarray | None:
    arr = np.asarray(labels)
    n = len(arr)
    if sample_size >= n:
        return np.arange(n, dtype=int)
    unique_labels, counts = np.unique(arr, return_counts=True)
    if sample_size < len(unique_labels):
        return None
    rng = np.random.default_rng(random_state)
    quotas = np.ones(len(unique_labels), dtype=int)
    remaining = sample_size - len(unique_labels)
    if remaining > 0:
        spare = counts - 1
        total_spare = int(spare.sum())
        if total_spare > 0:
            raw_alloc = remaining * (spare / total_spare)
            extra = np.floor(raw_alloc).astype(int)
            extra = np.minimum(extra, spare)
            quotas += extra
            leftover = sample_size - int(quotas.sum())
            if leftover > 0:
                frac = raw_alloc - extra
                order = np.argsort(-frac)
                for idx in order:
                    if leftover <= 0:
                        break
                    room = int(counts[idx] - quotas[idx])
                    if room > 0:
                        take = min(room, leftover)
                        quotas[idx] += take
                        leftover -= take
    selected: list[np.ndarray] = []
    for label, quota in zip(unique_labels, quotas):
        candidates = np.flatnonzero(arr == label)
        if quota >= len(candidates):
            selected.append(candidates)
        else:
            selected.append(rng.choice(candidates, size=int(quota), replace=False))
    return np.sort(np.concatenate(selected))


