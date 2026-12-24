# DATABASE DESIGN
**Clustering Algorithm Research & Benchmarking System**

| Attribute | Value |
| :--- | :--- |
| **Version** | 2.0 |
| **DBMS** | MySQL 8.0 (InnoDB, `utf8mb4`) |
| **ORM / Migrations** | SQLAlchemy / Alembic (`l100_research_refactor`) |
| **Total Tables** | 18 |

---

## 1. Table Inventory

### Group 1: Dataset Management
1. `datasets` — dataset metadata, source file path, delimiter, encoding, target column, status
2. `dataset_columns` — column profiling metadata (`is_identifier`, `is_target`, `is_selected`, `missing_count`, `unique_count`)
3. `dataset_validation_reports` — validation execution history and JSON details

### Group 2: Preprocessing
4. `preprocessing_configs` — reusable feature selection, missing-value, outlier, encoding, and scaling configurations
5. `preprocessing_runs` — execution records, processed CSV path, serialized `pipeline.joblib`, processing summary

### Group 3: Experiment & Clustering
6. `experiments` — experiment metadata, `algorithm_code` (`IP_DCA`, `KMEANS`, `MW_KMEANS`, `GK_RDCA`), status, progress, runtime
7. `experiment_configs` — 1:1 configuration (`n_clusters`, `parameters` JSON, `random_state`)
8. `experiment_results` — 1:0..1 summary output and solver diagnostics
9. `experiment_metrics` — persisted evaluation metrics (`UNIQUE (experiment_id, metric_code)`)
10. `experiment_initializations` — initialization tracking records (retained for schema compatibility)
11. `experiment_status_logs` — experiment status transition history
12. `execution_logs` — structured experiment execution logs

### Group 4: Analysis & Benchmarking
13. `elbow_searches` — K-sweep configuration including `algorithm_code`, `algorithm_parameters`, `objective_type`, `estimated_k`, `selected_k`
14. `elbow_search_results` — per-K metrics (`objective_value`, `mssc`, `penalty`, `penalized_objective`, `silhouette_score`, `noise_points`, `clusters_found`, `iterations`, `runtime_seconds`)
15. `algorithm_comparisons` — multi-algorithm comparison metadata (`n_clusters`, `metrics`, `status`)
16. `comparison_runs` — per-algorithm run configuration, metrics JSON, runtime, labels path, centers JSON
17. `sensitivity_analyses` — parameter sweep or multi-seed `STABILITY` configuration (`algorithm`, `analysis_type`, `parameter_config`, `n_runs`, `metrics`)
18. `sensitivity_runs` — per-trial parameter values, random seed, metric results JSON, runtime

### Group 5: Managed Files
19. `artifacts` — single-owner file registry (`dataset_id`, `preprocessing_run_id`, `experiment_id`, `elbow_search_id`, `comparison_run_id`, `sensitivity_run_id`) with `CHECK` constraint enforcing exactly one owner

> **Removed Tables (Migration `l100_research_refactor`):**
> `cluster_profiles`, `cluster_profile_features`, `privacy_assessments`, `anonymization_runs`, `data_retention_policies`, `privacy_audits`.

---

## 2. Updated Key Table Schemas

### `experiment_results`

| Column | Type | Description |
| :--- | :--- | :--- |
| `id` | BIGINT PK | Result ID |
| `experiment_id` | BIGINT FK UNIQUE | Owning experiment |
| `actual_cluster_count` | INT NOT NULL | Non-noise cluster count found |
| `iterations` | INT NULL | Iteration count of best run |
| `mssc` | DOUBLE NULL | MSSC (`IP_DCA`) or inertia (`KMEANS`, `MW_KMEANS`) |
| `inertia` | DOUBLE NULL | Inertia for `KMEANS` and `MW_KMEANS` |
| `penalty` | DOUBLE NULL | Membership penalty `p(U)` for `IP_DCA` |
| `penalized_objective` | DOUBLE NULL | Penalized objective `F1(U, V)` for `IP_DCA` |
| `objective_value` | DOUBLE NULL | Primary native objective (`F1`, `inertia`, or `F_GK`) |
| `rho` | DOUBLE NULL | Final `rho` parameter (`IP_DCA`, `GK_RDCA`) |
| `radius` | DOUBLE NULL | Bounding ball radius `r` (`IP_DCA`) |
| `converged` | BOOLEAN NULL | Convergence flag (`GK_RDCA`) |
| `empty_clusters` | INT NULL | Empty cluster count after fit |
| `noise_points` | INT NULL | Count of points labeled `-1` (`MW_KMEANS`) |
| `feature_weights` | JSON NULL | Normalized CV feature weights (`MW_KMEANS`) |
| `solver_details` | JSON NULL | Structured per-algorithm diagnostic payload |
| `objective_history_path` | VARCHAR(1000) NULL | Path to JSON objective trajectory (`IP_DCA`, `GK_RDCA`) |
| `labels_path` | VARCHAR(1000) NULL | Path to `labels.npy` |
| `memberships_path` | VARCHAR(1000) NULL | Path to `memberships.npy` (`IP_DCA`) |
| `centers_data` | JSON NULL | Cluster centers matrix |
| `created_at` | DATETIME NOT NULL | Creation timestamp |

### `elbow_searches` (Added Columns)
- `algorithm_code VARCHAR(50) NOT NULL DEFAULT 'IP_DCA'`
- `algorithm_parameters JSON NULL`

### `elbow_search_results` (Updated Columns)
- `objective_value DOUBLE NULL`
- `mssc DOUBLE NULL`
- `penalty DOUBLE NULL`
- `penalized_objective DOUBLE NULL`
- `silhouette_score DOUBLE NULL`
- `noise_points INT NULL`
- `clusters_found INT NULL`
- `iterations INT NULL`
- `runtime_seconds DOUBLE NULL`

---

## 3. Supported `experiment_metrics.metric_code` Values

| `metric_code` | Type | Notes |
| :--- | :--- | :--- |
| `SILHOUETTE` | Internal | Uses cluster-preserving subsampling when `n > sample_size` |
| `DAVIES_BOULDIN` | Internal | Evaluated on full feature matrix `X` |
| `MSSC` | Internal | Reported when defined by the algorithm (`IP_DCA`, `KMEANS`, `MW_KMEANS`) |
| `NOISE_POINTS` | Internal | Count of label `-1` points |
| `ARI` | External | Computed when ground-truth labels exist |
| `ACCURACY` | External | Hungarian-aligned accuracy (%) |
| `PRECISION` | External | Hungarian-aligned macro precision (%) |
| `RECALL` | External | Hungarian-aligned macro recall (%) |
| `F1` | External | Hungarian-aligned macro F1 (%) |

---

## 4. Managed Artifact Types

`DATASET`, `PROCESSED_DATASET`, `PREPROCESSING_PIPELINE`, `LABELS`, `MEMBERSHIPS`, `CLUSTER_CENTERS`, `OBJECTIVE_HISTORY`, `ELBOW_CHART`, `COMPARISON_CSV`, `COMPARISON_CHART`, `EXPORT_REPORT`.
