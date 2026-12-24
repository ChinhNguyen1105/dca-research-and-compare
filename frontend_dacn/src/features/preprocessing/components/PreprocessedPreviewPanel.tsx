"use client";

import React, { useState } from "react";
import { ChevronLeft, ChevronRight, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { ErrorAlert } from "@/components/common/ErrorAlert";
import { PreviewRow } from "@/features/datasets/types/dataset.types";
import { usePreprocessedPreview } from "../hooks/usePreprocessing";
import { PreprocessingRun } from "../types/preprocessing.types";

interface PreprocessedPreviewPanelProps {
  run: PreprocessingRun;
}

export function PreprocessedPreviewPanel({ run }: PreprocessedPreviewPanelProps) {
  const [limit, setLimit] = useState(10);
  const [offset, setOffset] = useState(0);

  const isCompleted = run.status === "COMPLETED";

  const { data, isLoading, error, refetch } = usePreprocessedPreview(
    run.preprocessing_run_id,
    isCompleted,
    { limit, offset }
  );

  if (!isCompleted) return null;

  const totalRows = data?.total_rows ?? run.output_rows ?? 0;
  const currentPage = Math.floor(offset / limit) + 1;
  const totalPages = Math.max(1, Math.ceil(totalRows / limit));

  const getCellValue = (
    row: PreviewRow,
    colName: string,
    colIndex: number
  ): string | number | boolean | null | undefined => {
    if (Array.isArray(row)) {
      return row[colIndex];
    }
    if (row && typeof row === "object") {
      if (colName in row) return row[colName];
      const trimmedKey = Object.keys(row).find((k) => k.trim() === colName.trim());
      if (trimmedKey) return row[trimmedKey];
    }
    return undefined;
  };

  return (
    <div className="space-y-4">
      {/* Summary KPI Bar */}
      <div className="grid grid-cols-2 gap-4 rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 text-xs sm:grid-cols-4">
        <div>
          <span className="text-emerald-700">Run ID</span>
          <p className="mt-0.5 font-mono font-bold text-brand-navy">
            {run.preprocessing_run_id}
          </p>
        </div>
        <div>
          <span className="text-emerald-700">Rows (In → Out)</span>
          <p className="mt-0.5 font-mono font-bold text-brand-navy">
            {(run.input_rows ?? 0).toLocaleString()} → {(run.output_rows ?? 0).toLocaleString()}
          </p>
        </div>
        <div>
          <span className="text-emerald-700">Features (In → Out)</span>
          <p className="mt-0.5 font-mono font-bold text-brand-navy">
            {run.input_features ?? "—"} → {run.output_features ?? "—"}
          </p>
        </div>
        <div>
          <span className="text-emerald-700">Output Artifact</span>
          <p className="mt-0.5 font-mono font-bold text-brand-navy">
            {run.output_artifact_id ?? "Generated"}
          </p>
        </div>
      </div>

      {/* Header & Page Size */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm font-bold text-brand-navy">
          <Sparkles className="h-4 w-4 text-brand-indigo" />
          <span>Transformed Feature Matrix Preview</span>
        </div>

        <div className="flex items-center gap-2 text-xs text-brand-navy">
          <span>Rows:</span>
          <select
            value={limit}
            onChange={(e) => {
              setLimit(Number(e.target.value));
              setOffset(0);
            }}
            className="h-8 rounded-lg border border-brand-mist bg-white px-2 text-xs text-brand-navy"
          >
            <option value={10}>10</option>
            <option value={25}>25</option>
            <option value={50}>50</option>
          </select>
        </div>
      </div>

      {error && (
        <ErrorAlert
          error={error}
          title="Failed to Preview Preprocessed Data"
          onRetry={() => refetch()}
        />
      )}

      {/* Preview Table */}
      <div className="overflow-x-auto rounded-xl border border-brand-mist/60 bg-white">
        <table className="w-full border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-brand-mist/60 bg-brand-canvas/70 text-brand-navy">
              <th className="w-12 px-3 py-2.5 font-semibold text-brand-indigo">#</th>
              {(data?.columns ?? run.feature_names ?? []).map((col) => (
                <th key={col} className="whitespace-nowrap px-4 py-2.5 font-semibold">
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-brand-mist/30">
            {isLoading ? (
              <tr>
                <td colSpan={12} className="px-4 py-8 text-center text-brand-indigo">
                  Loading transformed rows...
                </td>
              </tr>
            ) : !data || data.rows.length === 0 ? (
              <tr>
                <td colSpan={12} className="px-4 py-8 text-center text-brand-indigo">
                  No transformed preview rows returned.
                </td>
              </tr>
            ) : (
              data.rows.map((row, idx) => (
                <tr key={idx} className="hover:bg-brand-canvas/40">
                  <td className="px-3 py-2 font-mono text-[11px] text-brand-indigo">
                    {offset + idx + 1}
                  </td>
                  {data.columns.map((col, colIdx) => {
                    const cell = getCellValue(row, col, colIdx);
                    const formatted =
                      typeof cell === "number"
                        ? Number.isInteger(cell)
                          ? String(cell)
                          : cell.toFixed(4)
                        : cell === null || cell === undefined
                        ? "NULL"
                        : String(cell);
                    return (
                      <td
                        key={`${col}-${colIdx}`}
                        className="whitespace-nowrap px-4 py-2 font-mono text-brand-navy"
                      >
                        {formatted}
                      </td>
                    );
                  })}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between text-xs text-brand-indigo">
        <span>
          Showing <strong className="text-brand-navy">{totalRows === 0 ? 0 : offset + 1}</strong>–
          <strong className="text-brand-navy">{Math.min(offset + limit, totalRows)}</strong> of{" "}
          <strong className="text-brand-navy">{totalRows.toLocaleString()}</strong> rows
        </span>
        <div className="flex items-center gap-2">
          <Button
            size="sm"
            variant="outline"
            disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - limit))}
          >
            <ChevronLeft className="h-3.5 w-3.5" />
            <span>Prev</span>
          </Button>
          <span className="px-2 font-medium text-brand-navy">
            Page {currentPage} / {totalPages}
          </span>
          <Button
            size="sm"
            variant="outline"
            disabled={offset + limit >= totalRows}
            onClick={() => setOffset(offset + limit)}
          >
            <span>Next</span>
            <ChevronRight className="h-3.5 w-3.5" />
          </Button>
        </div>
      </div>
    </div>
  );
}