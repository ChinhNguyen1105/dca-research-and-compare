import React from "react";
import { cn } from "@/lib/utils";
import { DatasetStatus, TaskStatus } from "@/types/common.types";

export function StatusBadge({ status }: { status: TaskStatus | DatasetStatus | string }) {
  const styles: Record<string, string> = {
    READY: "bg-emerald-50 text-emerald-700 border-emerald-200",
    COMPLETED: "bg-emerald-50 text-emerald-700 border-emerald-200",
    RUNNING: "bg-brand-indigo/15 text-brand-navy border-brand-indigo/40 animate-pulse",
    VALIDATING: "bg-brand-indigo/15 text-brand-navy border-brand-indigo/40",
    PENDING: "bg-brand-mist/25 text-brand-navy border-brand-mist",
    QUEUED: "bg-brand-mist/25 text-brand-navy border-brand-mist",
    UPLOADED: "bg-sky-50 text-sky-700 border-sky-200",
    FAILED: "bg-rose-50 text-rose-700 border-rose-200",
    INVALID: "bg-rose-50 text-rose-700 border-rose-200",
    CANCELLED: "bg-slate-100 text-slate-600 border-slate-200",
  };

  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium tracking-wide",
        styles[status] || "bg-brand-canvas text-brand-navy border-brand-mist"
      )}
    >
      {status}
    </span>
  );
}