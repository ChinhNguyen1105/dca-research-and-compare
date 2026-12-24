# API SERVICE CONTRACT
**Clustering Algorithm Research & Benchmarking System**

| Attribute | Value |
| :--- | :--- |
| **Version** | 2.0 |
| **API Prefix** | `/api/ip-dca` |
| **Core Algorithms** | `IP_DCA`, `KMEANS`, `MW_KMEANS`, `GK_RDCA` |
| **Data Format** | JSON (REST) / CSV & PNG downloads |
| **Authentication** | Not required |

Standard response envelope:
```json
{
  "success": true,
  "message": "...",
  "data": {}
}
```

---

## 1. Datasets & Benchmark Data API

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/datasets` | Upload CSV dataset (`multipart/form-data`) |
| `GET` | `/datasets` | Paginated dataset list |
| `GET` | `/datasets/benchmarks` | List built-in benchmark datasets (`iris`, `wine`, `cancer`, `yeast`) |
| `POST` | `/datasets/benchmarks/{benchmark_name}` | Import, Min-Max normalize, and validate a built-in benchmark dataset |
| `POST` | `/datasets/from-url` | Import CSV dataset from HTTP(S) URL (normalizes GitHub blob URLs) |
| `GET` | `/datasets/{dataset_id}` | Dataset details |
| `GET` | `/datasets/{dataset_id}/preview` | Preview CSV records |
| `POST` | `/datasets/{dataset_id}/validate` | Validate dataset and store report |
| `PATCH` | `/datasets/{dataset_id}` | Update `description` / `target_column` |
| `DELETE` | `/datasets/{dataset_id}` | Soft-delete dataset and remove file |

---

## 2. Preprocessing API

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/datasets/{dataset_id}/features` | Feature metadata enriched with PCA importance |
| `GET` | `/datasets/{dataset_id}/feature-ranking` | Variance-weighted PCA feature ranking (`variance_threshold`) |
| `POST` | `/datasets/{dataset_id}/preprocessing-configs` | Create preprocessing config |
| `GET` | `/datasets/{dataset_id}/preprocessing-configs` | List preprocessing configs |
| `GET` | `/preprocessing-configs/{config_id}` | Get config details |
| `PUT` | `/preprocessing-configs/{config_id}` | Update unused config |
| `DELETE` | `/preprocessing-configs/{config_id}` | Delete unused config |
| `POST` | `/datasets/{dataset_id}/preprocessing-runs` | Execute preprocessing asynchronously (`202`) |
| `GET` | `/datasets/{dataset_id}/preprocessing-runs` | List preprocessing runs for dataset |
| `GET` | `/preprocessing-runs/{run_id}` | Get run status and summary |
| `GET` | `/preprocessing-runs/{run_id}/preview` | Preview processed dataset |

---

## 3. Algorithm Documentation API

Supported `algorithm_code` values: `IP_DCA`, `KMEANS`, `MW_KMEANS`, `GK_RDCA`.

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/algorithms` | List all 4 core algorithms |
| `GET` | `/algorithms/{algorithm_code}/documentation` | Overview, properties, references |
| `GET` | `/algorithms/{algorithm_code}/objective-function` | Objective formula & components |
| `GET` | `/algorithms/{algorithm_code}/update-process` | Iterative steps & stopping criteria |
| `GET` | `/algorithms/{algorithm_code}/parameters` | Parameter types, defaults, constraints |

---

## 4. Experiments API

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/experiments` | Create & run experiment (`IP_DCA`, `KMEANS`, `MW_KMEANS`, `GK_RDCA`) (`202`) |
| `GET` | `/experiments` | List experiments with filters |
| `POST` | `/experiments/compare` | Compare 2–20 completed experiments |
| `GET` | `/experiments/{experiment_id}` | Experiment details |
| `GET` | `/experiments/{experiment_id}/progress` | Poll execution progress |
| `GET` | `/experiments/{experiment_id}/results` | Clustering results & solver diagnostics |
| `GET` | `/experiments/{experiment_id}/convergence` | Per-iteration objective history (`IP_DCA`, `GK_RDCA`) |
| `GET` | `/experiments/{experiment_id}/feature-weights` | Normalized CV feature weights (`MW_KMEANS`) |
| `GET` | `/experiments/{experiment_id}/execution-logs` | Execution logs |
| `GET` | `/experiments/{experiment_id}/initializations` | Initialization records |
| `GET` | `/experiments/{experiment_id}/assignments` | Paginated cluster assignments |
| `POST` | `/experiments/{experiment_id}/exports` | Export as `CSV` or `JSON` (`202`) |
| `POST` | `/experiments/{experiment_id}/cancel` | Cancel active experiment |
| `PATCH` | `/experiments/{experiment_id}` | Update pending experiment metadata |
| `DELETE` | `/experiments/{experiment_id}` | Delete inactive experiment & artifacts |

---

## 5. Elbow / Optimal K Search API

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/elbow-searches` | Launch K sweep for any core algorithm (`OBJECTIVE`, `MSSC`, `SILHOUETTE`) (`202`) |
| `GET` | `/elbow-searches` | List elbow searches |
| `GET` | `/elbow-searches/{search_id}` | Search details & per-K results |
| `GET` | `/elbow-searches/{search_id}/progress` | Poll K-sweep progress |
| `POST` | `/elbow-searches/{search_id}/cancel` | Cancel active search |
| `GET` | `/elbow-searches/{search_id}/results` | Per-K metrics, `estimated_k`, `selected_k` |
| `GET` | `/elbow-searches/{search_id}/chart` | Curve points & chart artifact id |
| `POST` | `/elbow-searches/{search_id}/select-k` | Confirm selected K |

---

## 6. Algorithm Comparison & Benchmark Suite API

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/comparison-algorithms` | List supported models and default hyperparameters |
| `POST` | `/algorithm-comparisons/benchmark-suite` | Run `evaluate_all_models.py` on `iris`, `wine`, `cancer`, `yeast`, or `all` |
| `GET` | `/algorithm-comparisons/benchmark-suite/{benchmark_id}/{filename}` | Download benchmark CSV or PNG chart |
| `POST` | `/algorithm-comparisons` | Launch async fair comparison (`202`) |
| `GET` | `/algorithm-comparisons` | List comparisons |
| `GET` | `/algorithm-comparisons/{comparison_id}` | Comparison details |
| `GET` | `/algorithm-comparisons/{comparison_id}/progress` | Poll comparison progress |
| `POST` | `/algorithm-comparisons/{comparison_id}/cancel` | Cancel comparison |
| `GET` | `/algorithm-comparisons/{comparison_id}/results` | Per-algorithm metrics (`SILHOUETTE`, `DAVIES_BOULDIN`, `ARI`, `ACCURACY`, `PRECISION`, `RECALL`, `F1`, `MSSC`, `NOISE_POINTS`, `solver_details`) |

---

## 7. Sensitivity & Stability API

`analysis_type`: `PARAMETER` or `STABILITY`.

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/sensitivity-analyses` | Create parameter sweep or multi-seed stability test (`202`) |
| `GET` | `/sensitivity-analyses` | List analyses |
| `GET` | `/sensitivity-analyses/{analysis_id}` | Analysis details & runs |
| `GET` | `/sensitivity-analyses/{analysis_id}/progress` | Poll progress |
| `POST` | `/sensitivity-analyses/{analysis_id}/cancel` | Cancel active analysis |
| `GET` | `/sensitivity-analyses/{analysis_id}/results` | Aggregated statistics (`mean`, `standard_deviation`, `min`, `max`) |
| `GET` | `/sensitivity-analyses/{analysis_id}/chart` | Plot points for selected `metric` and optional `group_by` |

---

## 8. Evaluation API

Supported metrics: `SILHOUETTE`, `DAVIES_BOULDIN`, `ARI`, `ACCURACY`, `PRECISION`, `RECALL`, `F1`, `MSSC`, `NOISE_POINTS`.

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/experiments/{experiment_id}/evaluations` | Compute requested metrics |
| `GET` | `/experiments/{experiment_id}/evaluations` | Get persisted evaluation report |
| `POST` | `/experiments/{experiment_id}/evaluations/silhouette` | Compute Silhouette Score |
| `POST` | `/experiments/{experiment_id}/evaluations/davies-bouldin` | Compute Davies-Bouldin Index |
| `POST` | `/experiments/{experiment_id}/evaluations/ari` | Compute Adjusted Rand Index |
| `POST` | `/experiments/{experiment_id}/evaluations/mssc` | Compute MSSC |
| `POST` | `/experiments/{experiment_id}/evaluations/supervised` | Compute `ARI`, `ACCURACY`, `PRECISION`, `RECALL`, `F1` |

---

## 9. Visualization API

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/experiments/{experiment_id}/visualizations/clusters` | Projected cluster scatter plot |
| `GET` | `/experiments/{experiment_id}/visualizations/pca` | 2D/3D PCA coordinates and projected centers |
| `GET` | `/experiments/{experiment_id}/visualizations/distribution` | Cluster sample counts and percentages |
| `GET` | `/experiments/{experiment_id}/visualizations/label-comparison` | Predicted vs ground-truth contingency table |
| `GET` | `/experiments/{experiment_id}/cluster-centers` | Cluster centers mapped to feature names |
| `GET` | `/experiments/{experiment_id}/visualizations/centroid-profile` | Mean feature values per cluster |
| `GET` | `/experiments/{experiment_id}/visualizations/cluster-sizes` | Cluster size summary |
| `GET` | `/experiments/{experiment_id}/visualizations/projection` | PCA projection payload |

---

## 10. Artifacts API

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/artifacts` | List managed artifacts (`artifact_type`, `owner_type`, `owner_id`) |
| `GET` | `/artifacts/{artifact_id}` | Get artifact metadata |
| `GET` | `/artifacts/{artifact_id}/download` | Download artifact binary |
| `DELETE` | `/artifacts/{artifact_id}` | Delete inactive artifact & file |

---

## 11. Removed Endpoints

The following bank-specific endpoint groups were removed:
- All `/privacy/*` and `/datasets/{dataset_id}/privacy/*` endpoints.
- All `/experiments/{experiment_id}/cluster-profiles*` endpoints.
