import { ApiErrorDetail, BusinessErrorCode } from "@/types/api.types";

const ERROR_CODE_LABELS: Record<string, string> = {
  DATASET_NOT_FOUND: "The requested dataset could not be found.",
  DATASET_INVALID: "The dataset failed structural or content validation.",
  UNSUPPORTED_FILE_FORMAT: "Unsupported file format. Please upload a valid CSV file.",
  INVALID_PREPROCESSING_CONFIG: "The preprocessing configuration is invalid or incomplete.",
  PREPROCESSING_CONFIG_HAS_HISTORY:
    "This configuration already has execution history and cannot be deleted to preserve reproducibility. Click 'Load' to clone and modify it instead.",
  INVALID_ALGORITHM_CONFIG: "One or more algorithm hyperparameters violate domain constraints.",
  INVALID_CLUSTER_COUNT: "Cluster count K must be at least 2 and strictly less than the sample count.",
  EXPERIMENT_NOT_FOUND: "The requested experiment does not exist.",
  TASK_ALREADY_COMPLETED: "This task has already finished and can no longer be modified or cancelled.",
  TASK_CANNOT_BE_CANCELLED: "Task cancellation is only permitted while status is PENDING or RUNNING.",
  ALGORITHM_EXECUTION_FAILED: "The clustering algorithm encountered an error during computation.",
  EVALUATION_FAILED: "Failed to compute evaluation metrics for the selected experiment.",
  RESULT_NOT_FOUND: "Computation results are not available yet.",
  FILE_OPERATION_FAILED: "Storage service failed to read or write the requested artifact.",
  NETWORK_ERROR: "Cannot reach the backend server. Please verify FastAPI is running.",
  TIMEOUT_ERROR: "The server took too long to respond.",
};

export class AppApiError extends Error {
  public readonly statusCode: number;
  public readonly code: BusinessErrorCode | string;
  public readonly details: ApiErrorDetail[];

  constructor(
    message: string,
    statusCode = 500,
    code: BusinessErrorCode | string = "UNKNOWN_ERROR",
    details: ApiErrorDetail[] = []
  ) {
    super(message);
    this.name = "AppApiError";
    this.statusCode = statusCode;
    this.code = code;
    this.details = details;
    Object.setPrototypeOf(this, AppApiError.prototype);
  }

  public getFriendlyMessage(): string {
    if (this.details.length > 0) {
      const fieldMsgs = this.details
        .map((d) => (d.field ? `${d.field}: ${d.message}` : d.message))
        .join(" | ");
      return `${this.message} (${fieldMsgs})`;
    }
    return ERROR_CODE_LABELS[this.code] || this.message || "An unexpected error occurred.";
  }
}

export function normalizeError(error: unknown): AppApiError {
  if (error instanceof AppApiError) {
    return error;
  }
  if (error instanceof Error) {
    return new AppApiError(error.message, 500, "UNKNOWN_ERROR");
  }
  return new AppApiError("An unexpected unknown error occurred.", 500, "UNKNOWN_ERROR");
}