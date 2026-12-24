import { PaginationParams } from "@/types/api.types";
import { DatasetStatus } from "@/types/common.types";

export interface Dataset {
  dataset_id: string;
  name: string;
  description?: string | null;
  file_size: number;
  has_header: boolean;
  delimiter: string;
  encoding: string;
  target_column?: string | null;
  row_count: number | null;
  column_count: number | null;
  status: DatasetStatus;
  created_at: string;
}

export interface DatasetListParams extends PaginationParams {
  status?: DatasetStatus | "";
}

export interface UploadDatasetPayload {
  file: File;
  has_header?: boolean;
  delimiter?: string;
  encoding?: string;
  target_column?: string;
  description?: string;
}

export interface DatasetPreviewParams {
  limit?: number;
  offset?: number;
  columns?: string;
}

export type PreviewRow =
  | Array<string | number | boolean | null>
  | Record<string, string | number | boolean | null>;

export interface DatasetPreview {
  dataset_id?: string;
  columns: string[];
  rows: PreviewRow[];
  total_rows: number;
  limit?: number;
  offset?: number;
}

export interface ValidateDatasetPayload {
  target_column?: string | null;
  check_duplicates?: boolean;
  check_missing_values?: boolean;
  check_invalid_values?: boolean;
}

export interface DatasetValidationReport {
  dataset_id: string;
  is_valid: boolean;
  row_count: number;
  column_count: number;
  missing_values: Record<string, number>;
  duplicate_rows: number;
  warnings: string[];
  errors: string[];
}

export interface UpdateDatasetPayload {
  description?: string;
  target_column?: string | null;
}