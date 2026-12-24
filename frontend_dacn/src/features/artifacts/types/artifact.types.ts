import { PaginationParams } from "@/types/api.types";

export interface ArtifactOwner {
  type: "experiment" | "preprocessing_run" | string;
  id: number | string;
}

export interface WorkspaceArtifact {
  artifact_id: number | string;
  artifact_type:
    | "CLUSTER_CENTERS"
    | "OBJECTIVE_HISTORY"
    | "MEMBERSHIPS"
    | "LABELS"
    | "INITIALIZATION_RESULT"
    | "LABELS_CSV"
    | "CENTROIDS_CSV"
    | "SUMMARY_JSON"
    | string;
  file_name: string;
  file_format?: string;
  mime_type?: string;
  size_bytes?: number | null;
  file_size_bytes?: number | null;
  download_url?: string | null;
  created_at: string;
  owner?: ArtifactOwner | null;
  experiment_id?: string | number | null;
  metadata?: Record<string, unknown> | null;
}

export interface ArtifactListParams extends PaginationParams {
  experiment_id?: string;
  artifact_type?: string;
  owner_type?: string;
  owner_id?: string | number;
}
