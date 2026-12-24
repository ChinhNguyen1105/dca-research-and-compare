from copy import deepcopy

from app.core.exceptions import ResourceNotFoundError
from app.shared.utils.clustering import normalize_algorithm_code

IP_DCA = {
    "algorithm_code": "IP_DCA",
    "name": "Improved Proximal Difference-of-Convex Algorithm",
    "category": "PARTITIONAL_CLUSTERING",
    "description": (
        "Proximal Difference-of-Convex Algorithm (IP-DCA) for penalized Minimum "
        "Sum-of-Squares Clustering (MSSC) with multi-start k-means++ initialization, "
        "simplex projection for memberships U, and Euclidean ball projection for centers V."
    ),
    "documentation": {
        "algorithm_code": "IP_DCA",
        "algorithm_name": "Improved Proximal Difference-of-Convex Algorithm",
        "description": (
            "Optimizes a soft column-simplex membership matrix U (c x n) and cluster-center "
            "matrix V (c x d) over the penalized MSSC objective F1(U, V) = F(U, V) + t * p(U). "
            "Starts from the convexity bound rho_max, runs adaptive warmup reduction by "
            "tau = 0.9, guards monotonicity by restoring rho when F1 increases, and selects "
            "the best solution across n_init k-means++ starts."
        ),
        "key_properties": [
            "Penalized DC formulation drives simplex memberships toward binary 0/1 hard assignments.",
            "Adaptive proximal parameter rho with warmup reduction (tau = 0.9) and safe increase fallback.",
            "Multi-start k-means++ initialization selecting the lowest penalized objective F1(U, V).",
        ],
        "objective_function": "F1(U, V) = F(U, V) + t * p(U)",
        "references": [
            "Le Thi Hoai An, Le Hoai Minh, Pham Dinh Tao (2014). Pattern Recognition 47."
        ],
        "implementation_notes": "Matches app/algorithms/model/dca.py.",
    },
    "objective_function": {
        "algorithm_code": "IP_DCA",
        "name": "Penalized MSSC objective",
        "formula": "F1(U, V) = F(U, V) + t * p(U)",
        "components": [
            {"symbol": "F(U, V)", "formula": "sum_k sum_i u_ik^2 * ||x_k - v_i||^2", "meaning": "Weighted sum-of-squares clustering objective."},
            {"symbol": "p(U)", "formula": "sum_i sum_k u_ik * (1 - u_ik)", "meaning": "Concave penalty enforcing near-binary memberships (0 when U is 0/1)."},
            {"symbol": "t", "formula": "t > 0", "meaning": "Penalty weight controlling hardness of U (default 10.0)."},
            {"symbol": "r", "formula": "sqrt(sum_k ||x_k||^2)", "meaning": "Euclidean ball radius constraining optimal cluster centers V."},
        ],
        "additional_metrics": [
            {"name": "rho", "formula": "n[(xi^2/n + 1) + sqrt((xi^2/n + 1)^2 + 12 xi^2/n)]", "meaning": "Proximal convexity bound where xi = r + max_k ||x_k||."},
        ],
    },
    "update_process": {
        "algorithm_code": "IP_DCA",
        "steps": [
            "Validate finite 2D matrix X, integer 2 <= n_clusters <= n, and positive hyperparameters.",
            "Compute ball radius r = ||X||_F and initial convexity bound rho_max.",
            "For each of n_init starts, initialize V with k-means++ and set hard nearest-center matrix U.",
            "Warmup phase: attempt up to min(200, max_iter) reductions rho <- 0.9 * rho while F1 does not increase.",
            "Compute proximal DC step: Y = rho*U - 2*U*D + 2*t*U - t and Z = rho*V - 2*(V * sum_k(U^2) - U^2 @ X).",
            "Project Y / rho onto the column probability simplex and Z / rho onto the Euclidean ball B(0, r).",
            "If F1 increases beyond 1e-12 tolerance, increase rho = min(rho / 0.9, rho_max) and retry.",
            "Stop when sqrt(||Un - U||_F^2 + ||Vn - V||_F^2) <= tol or max_iter is reached.",
            "Retain the initialization with minimum penalized_objective F1(U, V) and output labels = argmax(U, axis=0).",
        ],
        "stopping_criteria": [
            "Joint Frobenius norm change sqrt(||Un - U||_F^2 + ||Vn - V||_F^2) <= tol.",
            "Iteration counter reaches max_iter.",
        ],
    },
    "parameters": [
        {"name": "n_clusters", "type": "integer", "required": True, "default_value": None, "min_value": 2, "constraints": "2 <= n_clusters <= n_samples", "description": "Number of clusters c."},
        {"name": "t", "type": "number", "required": False, "default_value": 10.0, "min_value": 0, "exclusive_minimum": True, "constraints": "t > 0", "description": "Penalty weight for p(U)."},
        {"name": "max_iter", "type": "integer", "required": False, "default_value": 1000, "min_value": 1, "constraints": "max_iter >= 1", "description": "Maximum DCA iterations per initialization."},
        {"name": "tol", "type": "number", "required": False, "default_value": 1e-6, "min_value": 0, "constraints": "tol >= 0", "description": "Convergence tolerance on joint (U, V) step norm."},
        {"name": "n_init", "type": "integer", "required": False, "default_value": 10, "min_value": 1, "constraints": "n_init >= 1", "description": "Number of independent k-means++ initializations."},
        {"name": "random_state", "type": "integer", "required": False, "default_value": 42, "constraints": "integer seed", "description": "Random seed for reproducible starts."},
    ],
}

KMEANS = {
    "algorithm_code": "KMEANS",
    "name": "K-Means",
    "category": "PARTITIONAL_CLUSTERING",
    "description": (
        "Classical Lloyd K-Means baseline implemented in pure NumPy with multi-start "
        "minimum-inertia selection."
    ),
    "documentation": {
        "algorithm_code": "KMEANS",
        "algorithm_name": "Classic K-Means",
        "description": (
            "Samples k distinct rows from X as initial centroids, alternates squared "
            "Euclidean nearest-center assignment and arithmetic-mean updates until exact "
            "centroid stationarity or max_iter, and keeps the lowest-inertia run across "
            "n_init deterministic seeds."
        ),
        "key_properties": [
            "Pure NumPy baseline implementation matching the reference formulation.",
            "Exact centroid equality convergence criterion (np.array_equal).",
            "Multi-start wrapper retains the solution with minimum inertia (WCSS / MSSC).",
        ],
        "objective_function": "J(C, V) = sum_{i=1}^N ||x_i - v_{label(i)}||^2",
        "references": [],
        "implementation_notes": "Matches app/algorithms/model/kmeans.py and app/algorithms/evaluate_classic_kmeans.py.",
    },
    "objective_function": {
        "algorithm_code": "KMEANS",
        "name": "Within-cluster sum of squares (Inertia)",
        "formula": "J(C, V) = sum_{i=1}^N ||x_i - v_{label(i)}||^2",
        "components": [
            {"symbol": "x_i", "formula": "x_i in R^d", "meaning": "Feature vector of sample i."},
            {"symbol": "v_j", "formula": "mean({x_i : label(i) = j})", "meaning": "Centroid of cluster j."},
            {"symbol": "label(i)", "formula": "argmin_j ||x_i - v_j||^2", "meaning": "Nearest-centroid assignment."},
        ],
        "additional_metrics": [],
    },
    "update_process": {
        "algorithm_code": "KMEANS",
        "steps": [
            "Validate finite 2D matrix X and 1 <= k <= N.",
            "Sample k distinct data points as initial centers using random_state + init_index.",
            "Compute squared Euclidean distances from all samples to all centers.",
            "Assign each sample to its nearest cluster center.",
            "Update each non-empty cluster center as the arithmetic mean of its members.",
            "Stop when centers are unchanged or max_iter is reached, then compute final inertia.",
            "Repeat n_init times and keep the minimum-inertia solution.",
        ],
        "stopping_criteria": [
            "Cluster centers equal previous iteration centers exactly.",
            "Maximum iterations max_iter reached.",
        ],
    },
    "parameters": [
        {"name": "n_clusters", "type": "integer", "required": True, "default_value": None, "min_value": 2, "constraints": "2 <= n_clusters <= n_samples", "description": "Number of clusters k."},
        {"name": "max_iter", "type": "integer", "required": False, "default_value": 300, "min_value": 1, "constraints": "max_iter >= 1", "description": "Maximum iterations per start."},
        {"name": "n_init", "type": "integer", "required": False, "default_value": 10, "min_value": 1, "constraints": "n_init >= 1", "description": "Number of independent random starts."},
        {"name": "random_state", "type": "integer", "required": False, "default_value": 42, "constraints": "integer seed", "description": "Base seed incremented per start."},
    ],
}

MW_KMEANS = {
    "algorithm_code": "MW_KMEANS",
    "name": "MW-K-Means",
    "category": "WEIGHTED_PARTITIONAL_CLUSTERING",
    "description": (
        "Density-aware, max-min initialized, coefficient-of-variation weighted K-Means "
        "(MW-K-Means) with optional noise point filtering."
    ),
    "documentation": {
        "algorithm_code": "MW_KMEANS",
        "algorithm_name": "MW-K-Means (Multi-Improvement Weighted K-Means)",
        "description": (
            "Enhances classic K-Means with three improvements: (1) density estimation via "
            "epsilon = theta * mean_pairwise_distance and min_pts = ceil(beta * n) to "
            "optionally exclude low-density noise points (label = -1), (2) max-min distance "
            "center initialization seeded from highest-density points (first run) and "
            "random starts (subsequent runs), and (3) normalized coefficient-of-variation "
            "feature weights applied in weighted Euclidean distance clustering."
        ),
        "key_properties": [
            "Automatic density radius epsilon and threshold min_pts derived from pairwise distances.",
            "Optional noise removal flags low-density outliers with label -1.",
            "Coefficient-of-variation (std / |mean|) feature weighting emphasizes informative dimensions.",
            "Max-min distance initialization spreads starting centers across the data manifold.",
        ],
        "objective_function": "J_w(C, V) = sum_{i in active} sum_{f=1}^d w_f * (x_{i,f} - v_{label(i),f})^2",
        "references": [
            "K-means Clustering Algorithm and Its Improvement Research."
        ],
        "implementation_notes": "Matches app/algorithms/model/mw_kmeans.py.",
    },
    "objective_function": {
        "algorithm_code": "MW_KMEANS",
        "name": "Weighted Euclidean sum of squares",
        "formula": "J_w(C, V) = sum_{i in active} sum_{f=1}^d w_f * (x_{i,f} - v_{label(i),f})^2",
        "components": [
            {"symbol": "w_f", "formula": "CV_f / sum_j CV_j, CV_f = std(X_f) / |mean(X_f)|", "meaning": "Normalized coefficient-of-variation weight per feature."},
            {"symbol": "epsilon", "formula": "theta * mean_pairwise_distance(X)", "meaning": "Neighborhood radius used to compute local point density."},
            {"symbol": "min_pts", "formula": "max(1, ceil(beta * n))", "meaning": "Minimum neighbor count distinguishing dense points from noise."},
        ],
        "additional_metrics": [
            {"name": "noise_points", "formula": "count(label == -1)", "meaning": "Number of points classified as noise when remove_noise=True."},
        ],
    },
    "update_process": {
        "algorithm_code": "MW_KMEANS",
        "steps": [
            "Compute chunked mean pairwise Euclidean distance and derive epsilon = theta * d_avg, min_pts = ceil(beta * n).",
            "Count neighbors within epsilon for every sample; optionally filter dense points when remove_noise=True.",
            "Compute normalized coefficient-of-variation feature weights w from active samples.",
            "Select the first center as highest-density (init 0) or random active sample (subsequent starts), then expand via max-min distance.",
            "Alternate weighted Euclidean nearest-center assignment and arithmetic-mean centroid updates.",
            "Stop when max center shift < tol or max_iter is reached.",
            "Retain the best weighted inertia run across n_init starts; label removed noise points as -1.",
        ],
        "stopping_criteria": [
            "Maximum Euclidean shift across cluster centers < tol.",
            "Maximum iterations max_iter reached.",
        ],
    },
    "parameters": [
        {"name": "n_clusters", "type": "integer", "required": True, "default_value": None, "min_value": 2, "constraints": "2 <= n_clusters <= n_samples", "description": "Number of clusters."},
        {"name": "beta", "type": "number", "required": False, "default_value": 0.05, "min_value": 0, "max_value": 1, "exclusive_minimum": True, "constraints": "0 < beta < 1", "description": "Fraction of samples determining min_pts density threshold."},
        {"name": "theta", "type": "number", "required": False, "default_value": 0.5, "min_value": 0, "exclusive_minimum": True, "constraints": "theta > 0", "description": "Multiplier of mean pairwise distance defining epsilon radius."},
        {"name": "remove_noise", "type": "boolean", "required": False, "default_value": False, "constraints": "true | false", "description": "Filter low-density points and label them as -1 (default False in unified benchmark evaluators)."},
        {"name": "max_iter", "type": "integer", "required": False, "default_value": 300, "min_value": 1, "constraints": "max_iter >= 1", "description": "Maximum iterations per start."},
        {"name": "tol", "type": "number", "required": False, "default_value": 1e-5, "min_value": 0, "constraints": "tol >= 0", "description": "Convergence tolerance on max center shift."},
        {"name": "n_init", "type": "integer", "required": False, "default_value": 10, "min_value": 1, "constraints": "n_init >= 1", "description": "Number of initializations."},
        {"name": "random_state", "type": "integer", "required": False, "default_value": 42, "constraints": "integer seed", "description": "Random seed for additional starts."},
    ],
}

GK_RDCA = {
    "algorithm_code": "GK_RDCA",
    "name": "GK-RDCA",
    "category": "KERNEL_DC_CLUSTERING",
    "description": (
        "Regularized Difference-of-Convex Algorithm for Gaussian-kernel MSSC (GK-RDCA) "
        "operating directly in center space V constrained to the data bounding box."
    ),
    "documentation": {
        "algorithm_code": "GK_RDCA",
        "algorithm_name": "Gaussian-Kernel Regularized DCA (GK-RDCA)",
        "description": (
            "Minimizes the robust Gaussian-kernel clustering objective F_GK(V) using "
            "DC decomposition F_GK = G2 - H2 with quadratic regularization (tau/2)||V||^2, "
            "data-aware k-means++ center initialization, box projection onto [min(X), max(X)], "
            "and automatic empty-cluster repair."
        ),
        "key_properties": [
            "Bounded Gaussian kernel distance 2 - 2 exp(-||x - v||^2 / (2 sigma^2)) reduces outlier sensitivity.",
            "Optimizes directly over cluster centers V (c x d) inside the data bounding box T.",
            "Regularization parameter tau stabilizes DC subgradient updates.",
            "Reports convergence flag, empty cluster count, and full F_GK objective history.",
        ],
        "objective_function": "F_GK(V) = sum_k min_i (2 - 2 * exp(-||x_k - v_i||^2 / (2 * sigma^2)))",
        "references": [
            "Le Thi Hoai An, Le Hoai Minh, Pham Dinh Tao (2014). Pattern Recognition 47, Sections 4.1-4.4."
        ],
        "implementation_notes": "Matches app/algorithms/model/gk_rdca.py.",
    },
    "objective_function": {
        "algorithm_code": "GK_RDCA",
        "name": "Gaussian-kernel MSSC objective",
        "formula": "F_GK(V) = sum_k min_i f_ki(V), f_ki(V) = 2 - 2 * exp(-||x_k - v_i||^2 / (2 * sigma^2))",
        "components": [
            {"symbol": "sigma", "formula": "sigma > 0", "meaning": "Gaussian kernel bandwidth controlling locality (default 1.0)."},
            {"symbol": "rho", "formula": "rho >= 2 / sigma^2", "meaning": "DC decomposition parameter (defaults to 2 / sigma^2)."},
            {"symbol": "tau", "formula": "tau > 0", "meaning": "Regularization parameter stabilizing center updates (default 0.1)."},
            {"symbol": "T", "formula": "[min(X), max(X)]", "meaning": "Bounding box constraining cluster centers V."},
        ],
        "additional_metrics": [
            {"name": "converged", "formula": "||V^{l+1} - V^l||_F <= tol", "meaning": "Whether the best start converged before max_iter."},
            {"name": "empty_clusters", "formula": "c - |{i : |C_i| > 0}|", "meaning": "Count of empty clusters after farthest-point repair."},
        ],
    },
    "update_process": {
        "algorithm_code": "GK_RDCA",
        "steps": [
            "Validate finite 2D matrix X, sigma > 0, tau > 0, and rho >= 2 / sigma^2.",
            "Compute per-feature box bounds (zeta, beta) = (min(X), max(X)).",
            "Initialize centers V using data-aware k-means++ selection.",
            "Assign each sample to its nearest center and compute active Gaussian kernel weights e_ki.",
            "Compute subgradient W in dH2(V) = n * rho * V - (2 / sigma^2) * sum_{k: i*(k)=q} e_kq (v_q - x_k).",
            "Update V_next = Proj_T((W + tau * V) / (n * rho + tau)).",
            "Stop when ||V_next - V||_F <= tol or max_iter is reached.",
            "Repair any empty clusters by reseeding to farthest samples, then keep best F_GK across n_init starts.",
        ],
        "stopping_criteria": [
            "Frobenius norm of center update ||V^{l+1} - V^l||_F <= tol.",
            "Maximum iterations max_iter reached.",
        ],
    },
    "parameters": [
        {"name": "n_clusters", "type": "integer", "required": True, "default_value": None, "min_value": 2, "constraints": "2 <= n_clusters <= n_samples", "description": "Number of clusters."},
        {"name": "sigma", "type": "number", "required": False, "default_value": 1.0, "min_value": 0, "exclusive_minimum": True, "constraints": "sigma > 0", "description": "Gaussian kernel width."},
        {"name": "rho", "type": "number", "required": False, "default_value": None, "constraints": "null or rho >= 2 / sigma^2", "description": "DC parameter; defaults to 2 / sigma^2 when omitted."},
        {"name": "tau", "type": "number", "required": False, "default_value": 0.1, "min_value": 0, "exclusive_minimum": True, "constraints": "tau > 0", "description": "Regularization coefficient."},
        {"name": "max_iter", "type": "integer", "required": False, "default_value": 300, "min_value": 1, "constraints": "max_iter >= 1", "description": "Maximum iterations per start."},
        {"name": "tol", "type": "number", "required": False, "default_value": 1e-5, "min_value": 0, "constraints": "tol >= 0", "description": "Convergence tolerance on center matrix change."},
        {"name": "n_init", "type": "integer", "required": False, "default_value": 10, "min_value": 1, "constraints": "n_init >= 1", "description": "Number of independent starts."},
        {"name": "random_state", "type": "integer", "required": False, "default_value": 42, "constraints": "integer seed", "description": "Random seed for reproducible starts."},
    ],
}


class AlgorithmDocumentationService:
    def __init__(self):
        self._catalog = {
            "IP_DCA": IP_DCA,
            "KMEANS": KMEANS,
            "MW_KMEANS": MW_KMEANS,
            "GK_RDCA": GK_RDCA,
        }

    def list_algorithms(self):
        return [
            {k: deepcopy(item[k]) for k in ("algorithm_code", "name", "category", "description")}
            for item in self._catalog.values()
        ]

    def _get(self, algorithm_code: str):
        code = normalize_algorithm_code(algorithm_code)
        if code not in self._catalog:
            raise ResourceNotFoundError("Algorithm", algorithm_code)
        return self._catalog[code]

    def documentation(self, algorithm_code: str):
        return deepcopy(self._get(algorithm_code)["documentation"])

    def objective_function(self, algorithm_code: str):
        return deepcopy(self._get(algorithm_code)["objective_function"])

    def update_process(self, algorithm_code: str):
        return deepcopy(self._get(algorithm_code)["update_process"])

    def parameters(self, algorithm_code: str):
        item = self._get(algorithm_code)
        return {
            "algorithm_code": item["algorithm_code"],
            "parameters": deepcopy(item["parameters"]),
        }
