import React from "react";
import { TaskStatus } from "@/types/common.types";

interface StatusBadgeProps {
  status: TaskStatus | string;
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const normalized = String(status).toUpperCase();

  let styleClass =
    "border-brand-mist/70 bg-brand-canvas text-brand-navy";

  if (normalized === "COMPLETED" || normalized === "READY") {
    styleClass = "border-emerald-200 bg-emerald-50 text-emerald-700";
  } else if (
    normalized === "RUNNING" ||
    normalized === "PENDING" ||
    normalized === "QUEUED" ||
    normalized === "VALIDATING"
  ) {
    styleClass = "border-brand-indigo/40 bg-brand-mist/25 text-brand-navy";
  } else if (
    normalized === "FAILED" ||
    normalized === "INVALID" ||
    normalized === "CANCELLED"
  ) {
    styleClass = "border-rose-200 bg-rose-50 text-rose-700";
  }

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-semibold ${styleClass}`}
    >
      {normalized}
    </span>
  );
}