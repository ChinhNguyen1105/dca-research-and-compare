export interface EvaluationMetricsPayload {
  evaluation_id?: string;
  experiment_id: string;
  silhouette_score?: number | null;
  davies_bouldin_index?: number | null;
  calinski_harabasz_index?: number | null;
  mssc?: number | null;
  inertia?: number | null;
  adjusted_rand_index?: number | null;
  ari?: number | null;
  ari_score?: number | null;
  accuracy_percent?: number | null;
  precision_macro_percent?: number | null;
  recall_macro_percent?: number | null;
  f1_macro_percent?: number | null;
  noise_points?: number | null;
  normalized_mutual_info?: number | null;
  nmi?: number | null;
  purity?: number | null;
  has_ground_truth?: boolean;
  evaluated_at?: string;
  created_at?: string;
  metrics?: Record<string, number | null>;
}

export interface RunEvaluationPayload {
  metrics?: string[];
  target_column?: string | null;
  sample_size?: number | null;
  random_state?: number;
  include_external?: boolean;
  ground_truth_column?: string | null;
}

export interface ClusterSizeItem {
  cluster: number | string;
  label?: string;
  count: number;
  percentage?: number;
}

export interface ClusterSizesResponse {
  experiment_id?: string;
  total_samples?: number;
  clusters?: ClusterSizeItem[];
  cluster_sizes?: Record<string, number>;
}

export interface CentroidProfileItem {
  cluster: number | string;
  label?: string;
  features: Record<string, number>;
}

export interface CentroidProfileResponse {
  experiment_id?: string;
  feature_names?: string[];
  profiles?: CentroidProfileItem[];
  centroids?: number[][];
}

export interface ClusterAssignmentItem {
  record_number?: number;
  row_index?: number;
  cluster_label?: number;
  cluster?: number;
  membership?: number | number[] | null;
  confidence?: number | null;
  distance_to_centroid?: number | null;
  membership_probability?: number | null;
  features?: Record<string, string | number | null>;
}

export interface CompareExperimentsPayload {
  experiment_ids: string[];
  metrics?: string[];
}

export interface ComparedExperimentRow {
  experiment_id: string;
  name?: string;
  algorithm?: string;
  algorithm_code?: string;
  dataset_id?: string;
  n_clusters?: number;
  mssc?: number | null;
  penalized_objective?: number | null;
  silhouette_score?: number | null;
  davies_bouldin_index?: number | null;
  calinski_harabasz_index?: number | null;
  adjusted_rand_index?: number | null;
  normalized_mutual_info?: number | null;
  iterations?: number | null;
  runtime_seconds?: number | null;
  metrics?: {
    SILHOUETTE?: number | null;
    DAVIES_BOULDIN?: number | null;
    ARI?: number | null;
    ACCURACY?: number | null;
    PRECISION?: number | null;
    RECALL?: number | null;
    F1?: number | null;
    MSSC?: number | null;
    NOISE_POINTS?: number | null;
    RUNTIME?: number | null;
    [key: string]: number | null | undefined;
  };
  unavailable_metrics?: string[];
}

export interface CompareExperimentsResponse {
  experiments?: ComparedExperimentRow[];
  comparison?: ComparedExperimentRow[];
  dataset_comparison?: {
    same_dataset: boolean;
    dataset_ids: string[];
    warning: string | null;
  };
}
