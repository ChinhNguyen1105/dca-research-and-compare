import { TaskStatus } from "./common.types";

export interface ApiResponse<T> {
  success: true;
  message?: string;
  data: T;
}

export interface PaginationMeta {
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
}

export interface PaginatedResponse<T> {
  success: true;
  message?: string;
  data: T[];
  pagination: PaginationMeta;
}

export interface ApiErrorDetail {
  field?: string;
  message: string;
}

export interface ApiErrorPayload {
  success: false;
  message: string;
  error?: {
    code: BusinessErrorCode | string;
    details?: ApiErrorDetail[];
  };
}

export type BusinessErrorCode =
  | "DATASET_NOT_FOUND"
  | "DATASET_INVALID"
  | "UNSUPPORTED_FILE_FORMAT"
  | "INVALID_PREPROCESSING_CONFIG"
  | "PREPROCESSING_CONFIG_HAS_HISTORY"
  | "INVALID_ALGORITHM_CONFIG"
  | "INVALID_CLUSTER_COUNT"
  | "EXPERIMENT_NOT_FOUND"
  | "TASK_ALREADY_COMPLETED"
  | "TASK_CANNOT_BE_CANCELLED"
  | "ALGORITHM_EXECUTION_FAILED"
  | "EVALUATION_FAILED"
  | "RESULT_NOT_FOUND"
  | "FILE_OPERATION_FAILED"
  | "NETWORK_ERROR"
  | "TIMEOUT_ERROR"
  | "UNKNOWN_ERROR";

export interface PaginationParams {
  page?: number;
  page_size?: number;
  keyword?: string;
  sort_by?: string;
  sort_order?: "asc" | "desc";
}

export interface TaskStatusPayload {
  id?: string;
  status: TaskStatus;
  progress: number | null;
  started_at?: string | null;
  completed_at?: string | null;
  error_message?: string | null;
}