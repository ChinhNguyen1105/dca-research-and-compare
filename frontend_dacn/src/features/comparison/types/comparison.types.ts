import { PaginationParams } from "@/types/api.types";
import { TaskStatus } from "@/types/common.types";

export interface SupportedAlgorithm {
  algorithm_code: string;
  name: string;
  description?: string;
  supported: boolean;
  default_parameters?: Record<string, unknown>;
}

export interface ComparisonAlgorithmConfig {
  algorithm_code: string;
  parameters: Record<string, unknown>;
}

export interface CreateComparisonPayload {
  name: string;
  dataset_id: string;
  preprocessing_run_id?: string | null;
  algorithms: ComparisonAlgorithmConfig[];
  evaluation_metrics: string[];
}

export interface BenchmarkSuitePayload {
  dataset: "iris" | "wine" | "cancer" | "yeast" | "all";
  n_clusters?: number | null;
  beta?: number;
  theta?: number;
  n_init?: number;
  max_iter?: number;
  dca_t?: number;
  gk_sigma?: number;
  gk_tau?: number;
  tol?: number;
  random_state?: number;
}

export interface BenchmarkSuiteRow {
  model: string;
  dataset: string;
  samples: number;
  features: number;
  clusters: number;
  silhouette_score: number | null;
  accuracy_percent: number | null;
  precision_macro_percent: number | null;
  recall_macro_percent: number | null;
  f1_macro_percent: number | null;
  noise_points: number;
  runtime_seconds: number;
  iterations: number;
}

export interface BenchmarkSuiteResponse {
  benchmark_id: string;
  datasets: string[];
  results: BenchmarkSuiteRow[];
  csv_file: string;
  chart_file: string;
}

export interface ComparisonSummary {
  comparison_id: string;
  name: string;
  dataset_id: string;
  preprocessing_run_id?: string | null;
  status: TaskStatus;
  progress?: number | null;
  algorithms?: ComparisonAlgorithmConfig[];
  created_at: string;
  completed_at?: string | null;
}

export interface ComparisonProgress {
  comparison_id: string;
  status: TaskStatus;
  progress: number | null;
  completed_runs?: number;
  total_runs?: number;
  error_message?: string | null;
}

export interface ComparisonResultRow {
  algorithm_code: string;
  n_clusters?: number;
  clusters_found?: number | null;
  status?: TaskStatus;
  silhouette_score?: number | null;
  davies_bouldin_index?: number | null;
  mssc?: number | null;
  objective_value?: number | null;
  ari?: number | null;
  ari_score?: number | null;
  accuracy_percent?: number | null;
  precision_macro_percent?: number | null;
  recall_macro_percent?: number | null;
  f1_macro_percent?: number | null;
  noise_points?: number | null;
  runtime_seconds?: number | null;
  iterations?: number | null;
  solver_details?: Record<string, unknown> | null;
  metrics?: Record<string, unknown>;
  error_message?: string | null;
}

export interface ComparisonResults {
  comparison_id: string;
  status: TaskStatus;
  results: ComparisonResultRow[];
}

export interface ComparisonListParams extends PaginationParams {
  dataset_id?: string;
  status?: TaskStatus;
}
