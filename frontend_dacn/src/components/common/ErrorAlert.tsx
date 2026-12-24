import React from "react";
import { AlertCircle, RefreshCw } from "lucide-react";
import { AppApiError, normalizeError } from "@/lib/api/errors";
import { Button } from "@/components/ui/Button";

interface ErrorAlertProps {
  error: unknown;
  title?: string;
  onRetry?: () => void;
}

export function ErrorAlert({ error, title = "Operation Failed", onRetry }: ErrorAlertProps) {
  if (!error) return null;
  const apiErr: AppApiError = normalizeError(error);

  return (
    <div className="rounded-xl border border-rose-200 bg-rose-50/80 p-4 text-rose-900">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <p className="text-sm font-semibold">{title}</p>
              <span className="rounded bg-rose-100 px-1.5 py-0.5 font-mono text-[11px] font-medium text-rose-700">
                {apiErr.code}
              </span>
            </div>
            <p className="text-xs leading-relaxed text-rose-800">{apiErr.message}</p>
            {apiErr.details.length > 0 && (
              <ul className="mt-2 list-inside list-disc space-y-0.5 text-xs text-rose-700">
                {apiErr.details.map((detail, idx) => (
                  <li key={idx}>
                    {detail.field ? <strong className="font-semibold">{detail.field}: </strong> : null}
                    {detail.message}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
        {onRetry && (
          <Button variant="outline" size="sm" onClick={onRetry} className="shrink-0 bg-white">
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Retry</span>
          </Button>
        )}
      </div>
    </div>
  );
}