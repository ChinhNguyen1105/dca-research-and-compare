export type TaskStatus =
  | "PENDING"
  | "QUEUED"
  | "RUNNING"
  | "CANCELLING"
  | "CANCELLED"
  | "COMPLETED"
  | "FAILED";

export type DatasetStatus =
  | "UPLOADED"
  | "VALIDATING"
  | "READY"
  | "INVALID"
  | "DELETED";

export const TERMINAL_TASK_STATUSES: TaskStatus[] = [
  "COMPLETED",
  "FAILED",
  "CANCELLED",
];

export const ACTIVE_TASK_STATUSES: TaskStatus[] = [
  "PENDING",
  "QUEUED",
  "RUNNING",
  "CANCELLING",
];