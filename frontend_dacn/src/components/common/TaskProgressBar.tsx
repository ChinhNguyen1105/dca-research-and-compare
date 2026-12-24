import React from "react";
import { TaskStatus } from "@/types/common.types";
import { StatusBadge } from "@/components/ui/StatusBadge";

interface TaskProgressBarProps {
  status: TaskStatus;
  progress: number | null;
  message?: string | null;
  onCancel?: () => void;
  isCancelling?: boolean;
}

export function TaskProgressBar({
  status,
  progress,
  message,
  onCancel,
  isCancelling = false,
}: TaskProgressBarProps) {
  const canCancel = status === "PENDING" || status === "QUEUED" || status === "RUNNING";
  const pct = progress !== null && progress !== undefined ? Math.min(100, Math.max(0, progress)) : null;

  return (
    <div className="rounded-xl border border-brand-mist/60 bg-white p-4 shadow-minimal">
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <StatusBadge status={status} />
          <span className="text-sm font-medium text-brand-navy">
            {message || (status === "RUNNING" ? "Executing computation..." : `Task is ${status.toLowerCase()}`)}
          </span>
        </div>

        <div className="flex items-center gap-3">
          {pct !== null && (
            <span className="font-mono text-xs font-semibold text-brand-navy">
              {pct.toFixed(1)}%
            </span>
          )}
          {canCancel && onCancel && (
            <button
              type="button"
              onClick={onCancel}
              disabled={isCancelling}
              className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-1 text-xs font-medium text-rose-700 transition-colors hover:bg-rose-100 disabled:opacity-50"
            >
              {isCancelling ? "Cancelling..." : "Cancel Task"}
            </button>
          )}
        </div>
      </div>

      <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-brand-canvas">
        {pct !== null ? (
          <div
            className="h-full rounded-full bg-brand-navy transition-all duration-300"
            style={{ width: `${pct}%` }}
          />
        ) : (
          <div
            className={`h-full rounded-full bg-brand-indigo transition-all ${
              status === "COMPLETED" ? "w-full bg-emerald-500" : canCancel ? "w-1/3 animate-pulse" : "w-0"
            }`}
          />
        )}
      </div>
    </div>
  );
}