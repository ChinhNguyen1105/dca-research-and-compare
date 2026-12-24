import { PaginationParams } from "@/types/api.types";
import { TaskStatus } from "@/types/common.types";

export type SensitivityAnalysisType = "PARAMETER" | "STABILITY";

export interface SensitivityBaseConfig {
  n_clusters: number;
  max_iter?: number;
  n_init?: number;
  random_state?: number;
  [key: string]: unknown;
}

export interface ParameterSensitivityPayload {
  name: string;
  dataset_id: string;
  preprocessing_run_id?: string | null;
  analysis_type: "PARAMETER";
  algorithm: string;
  base_configuration: SensitivityBaseConfig;
  parameter_name: string;
  parameter_values: number[];
  n_runs?: number;
  evaluation_metrics: string[];
}

export interface StabilitySensitivityPayload {
  name: string;
  dataset_id: string;
  preprocessing_run_id?: string | null;
  analysis_type: "STABILITY";
  algorithm: string;
  base_configuration: SensitivityBaseConfig;
  n_runs: number;
  evaluation_metrics: string[];
}

export type CreateSensitivityPayload =
  | ParameterSensitivityPayload
  | StabilitySensitivityPayload;

export interface SensitivitySummary {
  analysis_id: string;
  name: string;
  dataset_id: string;
  preprocessing_run_id?: string | null;
  analysis_type: SensitivityAnalysisType;
  algorithm?: string;
  n_runs?: number;
  status: TaskStatus;
  progress?: number | null;
  created_at: string;
}

export interface SensitivityProgress {
  analysis_id: string;
  status: TaskStatus;
  progress: number | null;
  completed_runs?: number;
  total_runs?: number;
  error_message?: string | null;
}

export interface MetricStatValue {
  mean: number | null;
  standard_deviation?: number | null;
  min?: number | null;
  max?: number | null;
}

export interface SensitivityResultRow {
  parameter_values?: Record<string, number | string>;
  parameter_value?: number | string;
  random_seed?: number;
  run_number?: number;
  runtime_seconds?: number | null;
  successful_runs?: number | null;
  requested_runs?: number | null;
  metrics?: Record<string, number | MetricStatValue | null>;
  [key: string]: unknown;
}

export interface SensitivityResultsPayload {
  analysis_id: string;
  status: TaskStatus;
  analysis_type: SensitivityAnalysisType;
  algorithm?: string;
  parameter_name?: string | null;
  summary?: Record<string, MetricStatValue>;
  mean_runtime_seconds?: number | null;
  results: SensitivityResultRow[];
}

export interface SensitivityChartPayload {
  algorithm?: string;
  x_axis: string;
  y_axis: string;
  points: Array<{ x: number | string; y: number; standard_deviation?: number | null }>;
  chart_artifact_id?: string | number | null;
}

export interface SensitivityListParams extends PaginationParams {
  dataset_id?: string;
  analysis_type?: SensitivityAnalysisType;
  status?: TaskStatus;
}
