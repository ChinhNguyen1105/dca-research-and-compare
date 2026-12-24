# SERVICE CONTRACT
**Clustering Algorithm Research & Benchmarking System**

> **Version:** `2.0`  
> **Scope:** Backend Business Services and Core Algorithm Adapter (`app/shared/utils/clustering.py`)  
> **Core Algorithms:** `app/algorithms/model/dca.py`, `kmeans.py`, `mw_kmeans.py`, `gk_rdca.py`, `benchmark_data.py`, `evaluate_all_models.py`, `evaluate_classic_kmeans.py`, `evaluate_dca.py`, `evaluate_gk_rdca.py`, `evaluate_mw_kmeans.py`

---

## 1. Service Catalog

| No. | Service | Primary Responsibility |
| :---: | :--- | :--- |
| `1` | `DatasetService` | Upload, built-in benchmark import, URL import, preview, validation, metadata CRUD |
| `2` | `PreprocessingService` | Feature profiling, PCA feature ranking, imputation, IQR outliers, encoding, Min-Max scaling |
| `3` | `AlgorithmDocumentationService` | Specs, formulas, update steps, and parameters for `IP_DCA`, `KMEANS`, `MW_KMEANS`, `GK_RDCA` |
| `4` | `ExperimentService` | Unified async execution across all 4 core models, diagnostics, convergence, feature weights, comparison, export |
| `5` | `ElbowSearchService` | Multi-algorithm K sweep (`OBJECTIVE`, `MSSC`, `SILHOUETTE`), elbow estimation, chart rendering |
| `6` | `EvaluationService` | Internal (`SILHOUETTE`, `DAVIES_BOULDIN`, `MSSC`, `NOISE_POINTS`) and Hungarian-aligned external (`ARI`, `ACCURACY`, `PRECISION`, `RECALL`, `F1`) evaluation |
| `7` | `VisualizationService` | PCA projection, cluster distribution, label comparison, cluster centers |
| `8` | `AlgorithmComparisonService` | Fair multi-algorithm comparison and direct `evaluate_all_models.py` benchmark suite runner |
| `9` | `SensitivityAnalysisService` | Per-algorithm hyperparameter sweeps and multi-seed `STABILITY` analysis |
| `10` | `ArtifactService` | Managed artifact metadata, downloads, and safe deletion |

Removed services:
- `ClusterAnalysisService` (bank customer profiling & business recommendations)
- `DataPrivacyService` (anonymization, PII rules, retention policies)

---

## 2. Core Adapter Contract (`app/shared/utils/clustering.py`)

### 2.1. `SUPPORTED_ALGORITHMS`
- `IP_DCA` → `app/algorithms/model/dca.py:ip_dca`
  - Parameters: `t` (> 0, default `10.0`), `max_iter` (default `1000`), `tol` (>= 0, default `1e-6`), `n_init` (default `10`)
  - Diagnostics: `mssc`, `penalty`, `penalized_objective`, `rho`, `radius`, `objective_history`, `memberships`
- `KMEANS` → `app/algorithms/model/kmeans.py:kmeans` (multi-init minimum-inertia wrapper)
  - Parameters: `max_iter` (default `300`), `n_init` (default `10`)
  - Diagnostics: `inertia`, `mssc`
- `MW_KMEANS` → `app/algorithms/model/mw_kmeans.py:MWKMeans`
  - Parameters: `beta` (0 < beta < 1, default `0.05`), `theta` (> 0, default `0.5`), `max_iter` (default `300`), `tol` (>= 0, default `1e-5`), `remove_noise` (bool, default `False`), `n_init` (default `10`)
  - Diagnostics: `inertia`, `mssc`, `epsilon`, `min_pts`, `noise_points`, `feature_weights`
- `GK_RDCA` → `app/algorithms/model/gk_rdca.py:GKRDCA`
  - Parameters: `sigma` (> 0, default `1.0`), `rho` (null or >= `2/sigma^2`), `tau` (> 0, default `0.1`), `max_iter` (default `300`), `tol` (>= 0, default `1e-5`), `n_init` (default `10`)
  - Diagnostics: `objective_value` (`F_GK`), `rho`, `converged`, `empty_clusters`, `objective_history`

### 2.2. `compute_metrics()`
Wraps `app/algorithms/evaluate_mw_kmeans.py:score_clustering()` and adds full-dataset Davies-Bouldin Index, Adjusted Rand Index, and cluster-preserving Silhouette subsampling.

Returned keys:
- `SILHOUETTE`, `DAVIES_BOULDIN`, `ARI`, `ACCURACY`, `PRECISION`, `RECALL`, `F1`, `MSSC`, `NOISE_POINTS`, `CLUSTERS_FOUND`, `ITERATIONS`, `RUNTIME`.

---

## 3. Supported Sensitivity Parameters

| Algorithm | Sweepable Parameters |
| :--- | :--- |
| `IP_DCA` | `n_clusters`, `t`, `max_iter`, `tol`, `n_init` |
| `KMEANS` | `n_clusters`, `max_iter`, `n_init` |
| `MW_KMEANS` | `n_clusters`, `beta`, `theta`, `max_iter`, `tol`, `n_init` |
| `GK_RDCA` | `n_clusters`, `sigma`, `rho`, `tau`, `max_iter`, `tol`, `n_init` |

All algorithms also support `analysis_type="STABILITY"` with `n_runs >= 2` to measure variance across random seeds.

---

## 4. Storage & Error Principles

- Relational metadata, configurations, execution logs, and scalar metrics are stored in MySQL 8.0.
- Physical datasets, processed CSVs, fitted pipelines, label arrays, membership matrices, convergence histories, comparison CSVs, and PNG charts are stored under `STORAGE_ROOT` and tracked via `artifacts`.
- Standard error codes: `DATASET_NOT_READY`, `INVALID_BENCHMARK`, `INVALID_DATASET_URL`, `INVALID_ALGORITHM_PARAMETERS`, `UNSUPPORTED_ALGORITHM`, `INCOMPARABLE_CLUSTER_COUNTS`, `EXPERIMENT_NOT_COMPLETED`, `TASK_CANNOT_BE_CANCELLED`, `UNSUPPORTED_SENSITIVITY_PARAMETER`, `INVALID_CLUSTER_COUNT`, `RESULT_NOT_FOUND`.
