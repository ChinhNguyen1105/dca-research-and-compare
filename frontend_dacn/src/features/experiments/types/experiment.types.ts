import { PaginationParams } from "@/types/api.types";
import { TaskStatus } from "@/types/common.types";

export type CoreAlgorithmCode = "IP_DCA" | "KMEANS" | "MW_KMEANS" | "GK_RDCA";

export interface ExperimentParameters {
  t?: number;
  tol?: number;
  max_iter?: number;
  n_init?: number;
  beta?: number;
  theta?: number;
  remove_noise?: boolean;
  sigma?: number;
  rho?: number | null;
  tau?: number;
}

export interface CreateExperimentPayload {
  name: string;
  description?: string;
  dataset_id: string;
  preprocessing_run_id?: string | null;
  algorithm_code: CoreAlgorithmCode | string;
  n_clusters: number;
  random_state?: number;
  parameters?: ExperimentParameters;
}

export interface Experiment {
  experiment_id: string;
  name: string;
  dataset_id: string;
  preprocessing_run_id?: string | null;
  algorithm_code: string;
  n_clusters?: number;
  parameters?: ExperimentParameters;
  configuration?: Record<string, unknown>;
  runtime_seconds?: number | null;
  status: TaskStatus;
  progress?: number | null;
  created_at: string;
  completed_at?: string | null;
}

export interface ExperimentListParams extends PaginationParams {
  dataset_id?: string;
  algorithm_code?: string;
  algorithm?: string;
  status?: TaskStatus | "";
}

export interface ExperimentProgress {
  experiment_id: string;
  algorithm_code?: string;
  status: TaskStatus;
  progress: number | null;
  max_initializations?: number | null;
  message?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  runtime_seconds?: number | null;
  error_message?: string | null;
}

export interface ExperimentResult {
  experiment_id: string;
  algorithm_code?: string;
  status?: TaskStatus;
  actual_cluster_count?: number;
  iterations: number;
  mssc?: number | null;
  inertia?: number | null;
  penalty?: number | null;
  penalized_objective?: number | null;
  objective_value?: number | null;
  rho?: number | null;
  radius?: number | null;
  converged?: boolean | null;
  empty_clusters?: number | null;
  noise_points?: number | null;
  feature_weights?: number[] | null;
  solver_details?: Record<string, unknown> | null;
  has_convergence_history?: boolean;
  runtime_seconds?: number | null;
  cluster_sizes?: Record<string, number> | null;
  centers?: number[][] | null;
  centroids?: number[][] | null;
  feature_names?: string[] | null;
}

export interface ExperimentInitialization {
  initialization_index?: number;
  initialization_method?: string;
  objective_value: number;
  mssc?: number;
  iterations: number;
  runtime_seconds?: number;
  is_selected?: boolean;
  is_best?: boolean;
  created_at?: string;
}

export interface ConvergenceResponse {
  experiment_id: string;
  algorithm_code: string;
  available: boolean;
  history: Array<{ iteration: number; objective_value: number }>;
}

export interface FeatureWeightsResponse {
  experiment_id: string;
  algorithm_code: string;
  available: boolean;
  weights: Array<{ feature_name: string; weight: number }>;
}

export interface ExperimentLog {
  log_id?: string | number;
  created_at?: string;
  level: string;
  message: string;
  details?: Record<string, unknown> | null;
}

export interface ExperimentExportResponse {
  export_id?: string;
  status?: string;
  supported_formats?: string[];
}
