# SYSTEM ARCHITECTURE
**Clustering Algorithm Research & Benchmarking System**

---

## 1. Architecture Overview

- **Backend:** Modular Monolith using FastAPI (`backend_dacn/`).
- **Frontend:** Feature-based Architecture using Next.js App Router and TypeScript (`frontend_dacn/`).
- **Database:** MySQL 8.0 (SQLAlchemy ORM + Alembic migrations).
- **Communication:** REST API over JSON under `/api/ip-dca`.
- **Storage:** Managed local file storage (`STORAGE_ROOT`).

### 1.1. Core Algorithm Suite (`backend_dacn/app/algorithms/`)

| File | Responsibility |
| :--- | :--- |
| `model/dca.py` | `ip_dca()` — Penalized MSSC via Proximal DCA with k-means++ starts, simplex & Euclidean ball projections, adaptive `rho` |
| `model/kmeans.py` | `kmeans()` — Pure NumPy Lloyd K-Means baseline |
| `model/mw_kmeans.py` | `MWKMeans` — Density-aware, max-min initialized, coefficient-of-variation weighted K-Means with optional noise removal |
| `model/gk_rdca.py` | `GKRDCA` — Regularized Gaussian-kernel DCA operating in center space with box projection and empty-cluster repair |
| `benchmark_data.py` | Built-in benchmark loaders (`iris`, `wine`, `cancer`, `yeast`), URL/local CSV ingestion, GitHub raw URL normalization |
| `evaluate_mw_kmeans.py` | Shared `score_clustering()` (Silhouette + Hungarian-aligned Accuracy, Macro Precision, Macro Recall, Macro F1 + noise count), CSV/PNG exporters |
| `evaluate_classic_kmeans.py` | Multi-start classic K-Means evaluator |
| `evaluate_dca.py` | IP-DCA evaluator |
| `evaluate_gk_rdca.py` | GK-RDCA evaluator with solver diagnostics |
| `evaluate_all_models.py` | Unified 4-model benchmark runner with combined CSV and 3×2 subplot PNG chart generation |

A single shared adapter `backend_dacn/app/shared/utils/clustering.py` wraps all 4 models, parameter validation, metric calculation (`SILHOUETTE`, `DAVIES_BOULDIN`, `ARI`, `ACCURACY`, `PRECISION`, `RECALL`, `F1`, `MSSC`, `NOISE_POINTS`), cluster-preserving subsampling, PCA feature ranking, and Elbow estimation/plotting.

---

## 2. Backend Module Structure

```text
backend_dacn/app/
├── main.py
├── core/
│   ├── config.py
│   ├── database.py
│   ├── exceptions.py
│   └── logging.py
├── shared/
│   ├── dependencies/
│   ├── schemas/
│   └── utils/
│       ├── clustering.py
│       ├── file_utils.py
│       └── validation.py
├── algorithms/
│   ├── benchmark_data.py
│   ├── evaluate_all_models.py
│   ├── evaluate_classic_kmeans.py
│   ├── evaluate_dca.py
│   ├── evaluate_gk_rdca.py
│   ├── evaluate_mw_kmeans.py
│   └── model/
│       ├── dca.py
│       ├── gk_rdca.py
│       ├── kmeans.py
│       └── mw_kmeans.py
├── modules/
│   ├── algorithm_documentation/
│   ├── artifacts/
│   ├── comparison/
│   ├── datasets/
│   ├── elbow/
│   ├── evaluation/
│   ├── experiments/
│   ├── preprocessing/
│   ├── sensitivity/
│   └── visualization/
├── storage/
└── workers/
```

Removed modules (outside research scope):
- `modules/privacy/`
- `modules/cluster_analysis/`

### 2.1. Backend Modules Summary

| Module | Primary Responsibility |
| :--- | :--- |
| `datasets` | CSV upload, built-in benchmark import, URL import, preview, validation, metadata CRUD |
| `preprocessing` | Feature inspection, PCA feature ranking, missing-value & outlier handling, encoding, Min-Max scaling, pipeline persistence |
| `algorithm_documentation` | Documentation, objective functions, update steps, and parameter specs for `IP_DCA`, `KMEANS`, `MW_KMEANS`, `GK_RDCA` |
| `experiments` | Unified async execution across all 4 models, solver diagnostics, convergence history, feature weights, comparison, export |
| `elbow` | Multi-algorithm K sweep (`OBJECTIVE`, `MSSC`, `SILHOUETTE`), elbow estimation, chart rendering, K confirmation |
| `evaluation` | Internal (`SILHOUETTE`, `DAVIES_BOULDIN`, `MSSC`, `NOISE_POINTS`) and external (`ARI`, `ACCURACY`, `PRECISION`, `RECALL`, `F1`) metrics |
| `visualization` | 2D/3D PCA projections, cluster distributions, label cross-tabulations, cluster centers |
| `comparison` | Fair multi-algorithm comparison on uploaded datasets and direct `evaluate_all_models.py` benchmark suite runner |
| `sensitivity` | Hyperparameter sweeps per algorithm and multi-seed `STABILITY` analysis |
| `artifacts` | Managed artifact listing, metadata inspection, download, and deletion |

---

## 3. Frontend Feature Structure

```text
frontend_dacn/src/
├── app/(dashboard)/
│   ├── page.tsx
│   ├── datasets/
│   ├── preprocessing/
│   ├── algorithms/
│   ├── experiments/
│   ├── elbow/
│   ├── comparison/
│   ├── evaluation/
│   ├── sensitivity/
│   ├── visualization/
│   └── artifacts/
├── features/
│   ├── datasets/
│   ├── preprocessing/
│   ├── algorithms/
│   ├── experiments/
│   ├── elbow/
│   ├── comparison/
│   ├── evaluation/
│   ├── sensitivity/
│   ├── visualization/
│   └── artifacts/
├── components/
├── constants/navigation.ts
├── hooks/
├── lib/api/
├── stores/useWorkspaceStore.ts
└── types/
```

Removed features:
- `features/privacy/`, `app/(dashboard)/privacy/`
- `features/cluster-analysis/`, `app/(dashboard)/cluster-analysis/`

---

## 4. Backend–Frontend Mapping

| Domain | Backend Module | Frontend Feature |
| :--- | :--- | :--- |
| Datasets & Benchmarks | `datasets` | `datasets` |
| Preprocessing | `preprocessing` | `preprocessing` |
| Algorithm Docs | `algorithm_documentation` | `algorithms` |
| Experiments | `experiments` | `experiments` |
| Elbow / K Sweep | `elbow` | `elbow` |
| Model Comparison & Suite | `comparison` | `comparison` |
| Evaluation | `evaluation` | `evaluation` |
| Sensitivity & Stability | `sensitivity` | `sensitivity` |
| Visualization | `visualization` | `visualization` |
| Artifacts | `artifacts` | `artifacts` |
