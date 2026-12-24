# SYSTEM USE CASE SPECIFICATION
**Clustering Algorithm Research & Benchmarking System**

---

## 1. Overview of Functional Groups

| No. | Functional Group | Use Cases | Count |
| :---: | :--- | :--- | :---: |
| 1 | Dataset & Benchmark Data Management | `UC01–UC08` | 8 |
| 2 | Preprocessing & Feature Selection | `UC09–UC15` | 7 |
| 3 | Core Algorithm Documentation | `UC16–UC19` | 4 |
| 4 | Experiment Configuration & Execution | `UC20–UC26` | 7 |
| 5 | Optimal K Search (Elbow / Silhouette) | `UC27–UC30` | 4 |
| 6 | Multi-Algorithm Comparison & Benchmark Suite | `UC31–UC35` | 5 |
| 7 | Parameter Sensitivity & Multi-Seed Stability | `UC36–UC40` | 5 |
| 8 | Clustering Quality Evaluation | `UC41–UC48` | 8 |
| 9 | Result Visualization & Solver Inspection | `UC49–UC54` | 6 |
| 10 | Experiment Management & Artifact Export | `UC55–UC60` | 6 |
| | **Total** | | **60** |

> Bank-specific modules (`Cluster Interpretation / Business Recommendations` and `Financial Data Privacy / Anonymization / Retention`) have been removed because they are outside the algorithm research and benchmarking scope.

---

## 2. Detailed Use Case List

### Group 1. Dataset & Benchmark Data Management

| ID | Use Case | Description |
| :--- | :--- | :--- |
| `UC01` | **Upload Dataset** | Upload a CSV dataset file with optional delimiter, encoding, header, and target-column settings. |
| `UC02` | **List Built-in Benchmarks** | Browse the built-in benchmark datasets exposed by `benchmark_data.py` (`iris`, `wine`, `cancer`, `yeast`). |
| `UC03` | **Import Benchmark Dataset** | Import and Min-Max normalize a built-in benchmark dataset into managed storage and automatically validate it. |
| `UC04` | **Import Dataset from URL** | Download a CSV dataset from an HTTP(S) URL (including GitHub blob URL normalization). |
| `UC05` | **List & View Datasets** | View dataset metadata, row/column counts, file size, and validation status. |
| `UC06` | **Preview Dataset** | Preview tabular records with pagination and column filtering. |
| `UC07` | **Validate Dataset** | Check duplicates, missing values, invalid values, data types, and identifier columns. |
| `UC08` | **Configure / Delete Dataset** | Update metadata (`description`, `target_column`) or soft-delete a dataset when inactive. |

---

### Group 2. Preprocessing & Feature Selection

| ID | Use Case | Description |
| :--- | :--- | :--- |
| `UC09` | **Inspect Features** | Inspect column types, missing counts, unique counts, identifier flags, and target flags. |
| `UC10` | **Rank Features by PCA** | Rank candidate features using variance-weighted PCA loadings and cumulative threshold recommendations. |
| `UC11` | **Handle Missing Values** | Apply numeric/categorical imputation or row dropping strategies. |
| `UC12` | **Handle Outliers** | Detect and clip or remove numeric outliers using IQR. |
| `UC13` | **Encode Categorical Features** | Apply one-hot encoding for categorical columns. |
| `UC14` | **Normalize Features** | Scale numeric features using Min-Max normalization with configurable range. |
| `UC15` | **Save, Run & Preview Pipeline** | Persist reusable preprocessing configs, execute asynchronously with row mapping, serialize `pipeline.joblib`, and preview processed rows. |

---

### Group 3. Core Algorithm Documentation

| ID | Use Case | Description |
| :--- | :--- | :--- |
| `UC16` | **List Core Algorithms** | View metadata for `IP_DCA`, `KMEANS`, `MW_KMEANS`, and `GK_RDCA`. |
| `UC17` | **View Algorithm Documentation** | Read principles, key properties, and implementation notes matched to `app/algorithms/model/`. |
| `UC18` | **View Objective Function** | Inspect mathematical objective formulas, symbols, and meanings. |
| `UC19` | **View Update Process & Parameters** | Inspect iterative steps, stopping criteria, parameter types, defaults, and domain constraints. |

---

### Group 4. Experiment Configuration & Execution

| ID | Use Case | Description |
| :--- | :--- | :--- |
| `UC20` | **Select Core Algorithm** | Choose `IP_DCA`, `KMEANS`, `MW_KMEANS`, or `GK_RDCA`. |
| `UC21` | **Configure Algorithm Parameters** | Configure shared (`n_clusters`, `max_iter`, `n_init`, `random_state`) and algorithm-specific parameters (`t`, `tol`, `beta`, `theta`, `remove_noise`, `sigma`, `rho`, `tau`). |
| `UC22` | **Execute Experiment** | Launch clustering asynchronously via the unified runner in `app/shared/utils/clustering.py`. |
| `UC23` | **Monitor Progress** | Poll execution status, runtime, and latest status logs. |
| `UC24` | **Cancel Execution** | Request cancellation for pending or running experiments. |
| `UC25` | **Inspect Solver Details** | View algorithm-specific diagnostics (`penalty`, `penalized_objective`, `rho`, `radius`, `inertia`, `converged`, `empty_clusters`, `noise_points`, `feature_weights`). |
| `UC26` | **Inspect Convergence History** | Retrieve iteration-by-iteration objective values for `IP_DCA` and `GK_RDCA`. |

---

### Group 5. Optimal K Search (Elbow / Silhouette)

| ID | Use Case | Description |
| :--- | :--- | :--- |
| `UC27` | **Configure K Sweep** | Choose algorithm (`IP_DCA`, `KMEANS`, `MW_KMEANS`, `GK_RDCA`), `k_min`, `k_max`, `step`, `sample_size`, `n_init`, `max_iter`, and curve criterion (`OBJECTIVE`, `MSSC`, `SILHOUETTE`). |
| `UC28` | **Execute K Sweep** | Run the selected algorithm across candidate K values on identical data/subsamples and record metrics and runtime. |
| `UC29` | **View Elbow Chart** | Inspect curve plot and automatically generated PNG artifact. |
| `UC30` | **Select Estimated K** | Confirm either the recommended K or a user-chosen K for downstream experiments. |

---

### Group 6. Multi-Algorithm Comparison & Benchmark Suite

| ID | Use Case | Description |
| :--- | :--- | :--- |
| `UC31` | **List Supported Algorithms** | Retrieve registered core algorithms and default parameters dynamically from the backend. |
| `UC32` | **Configure Fair Comparison** | Select 2–4 algorithms with identical dataset, preprocessing run, and cluster count `K`. |
| `UC33` | **Execute Comparison** | Run selected models asynchronously and register per-model labels plus combined CSV/PNG benchmark artifacts. |
| `UC34` | **Run Built-in Benchmark Suite** | Execute `evaluate_all_models.py` directly on `iris`, `wine`, `cancer`, `yeast`, or `all`. |
| `UC35` | **View & Download Comparison Results** | Inspect side-by-side internal and external metrics, iterations, noise points, runtimes, CSV exports, and PNG charts. |

---

### Group 7. Parameter Sensitivity & Multi-Seed Stability

| ID | Use Case | Description |
| :--- | :--- | :--- |
| `UC36` | **Configure Parameter Sweep** | Choose any core algorithm and sweep supported parameters (`t`, `tol`, `beta`, `theta`, `sigma`, `rho`, `tau`, `n_init`, `max_iter`, `n_clusters`). |
| `UC37` | **Configure Multi-Seed Stability Test** | Repeat a fixed algorithm configuration across multiple random seeds (`n_runs >= 2`). |
| `UC38` | **Execute Sensitivity / Stability Run** | Run Cartesian parameter grids or seed repetitions asynchronously. |
| `UC39` | **Aggregate Statistics** | Compute mean, standard deviation, min, max, and average runtime across repetitions. |
| `UC40` | **View Sensitivity Chart** | Plot metric variations versus parameter value or random seed. |

---

### Group 8. Clustering Quality Evaluation

| ID | Use Case | Description |
| :--- | :--- | :--- |
| `UC41` | **Evaluate Clustering** | Compute all requested internal and external metrics for a completed experiment. |
| `UC42` | **Calculate Silhouette Score** | Compute Silhouette Score (with optional cluster-preserving subsampling). |
| `UC43` | **Calculate Davies-Bouldin Index** | Compute full-dataset Davies-Bouldin Index. |
| `UC44` | **Calculate MSSC / Inertia** | Report algorithm MSSC or K-Means / MW-K-Means inertia when defined. |
| `UC45` | **Calculate Adjusted Rand Index (ARI)** | Compute ARI when ground-truth labels exist. |
| `UC46` | **Calculate Hungarian-Aligned Supervised Metrics** | Compute Accuracy %, Macro Precision %, Macro Recall %, and Macro F1 % via `linear_sum_assignment`. |
| `UC47` | **Count Noise Points** | Count points assigned label `-1` (e.g., `MW_KMEANS` with `remove_noise=True`). |
| `UC48` | **View Evaluation Report** | Inspect persisted evaluation results, evaluated sample counts, and warnings. |

---

### Group 9. Result Visualization & Solver Inspection

| ID | Use Case | Description |
| :--- | :--- | :--- |
| `UC49` | **Visualize PCA Projection** | Project clustered points and centroids into 2D or 3D PCA space. |
| `UC50` | **View Cluster Distribution** | Display sample counts and percentage share per cluster (including noise label `-1` if present). |
| `UC51` | **Compare Predicted vs True Labels** | Cross-tabulate predicted clusters against ground-truth labels when available. |
| `UC52` | **View Cluster Centers** | Display centroid coordinates in the experiment's feature space. |
| `UC53` | **View Convergence Curve** | Plot iteration-by-iteration objective trajectory for `IP_DCA` and `GK_RDCA`. |
| `UC54` | **View MW-K-Means Feature Weights** | Inspect normalized coefficient-of-variation feature weights for `MW_KMEANS` runs. |

---

### Group 10. Experiment Management & Artifact Export

| ID | Use Case | Description |
| :--- | :--- | :--- |
| `UC55` | **View Experiment History** | Filter experiments by dataset, algorithm, status, keyword, or date range. |
| `UC56` | **View Experiment Details & Logs** | Inspect configuration, execution logs, status transitions, and solver outputs. |
| `UC57` | **Compare Experiments** | Compare 2–20 completed experiments across metrics with dataset-mismatch warnings. |
| `UC58` | **Update / Delete Experiment** | Update metadata on pending experiments or delete inactive experiments and their artifacts. |
| `UC59` | **Export Experiment Results** | Export configuration, metrics, solver details, cluster centers, and labels as JSON or CSV. |
| `UC60` | **Manage & Download Artifacts** | List, inspect, download, or delete managed output files (`LABELS`, `CLUSTER_CENTERS`, `MEMBERSHIPS`, `OBJECTIVE_HISTORY`, `ELBOW_CHART`, `COMPARISON_CSV`, `COMPARISON_CHART`, `EXPORT_REPORT`). |
