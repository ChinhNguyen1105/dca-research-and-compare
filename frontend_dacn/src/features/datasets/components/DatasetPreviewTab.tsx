"use client";

import React, { useState } from "react";
import { ChevronLeft, ChevronRight, Columns3 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { ErrorAlert } from "@/components/common/ErrorAlert";
import { useDatasetPreview } from "../hooks/useDatasets";
import { PreviewRow } from "../types/dataset.types";

interface DatasetPreviewTabProps {
  datasetId: string;
}

export function DatasetPreviewTab({ datasetId }: DatasetPreviewTabProps) {
  const [limit, setLimit] = useState(10);
  const [offset, setOffset] = useState(0);
  const [columnsFilter, setColumnsFilter] = useState("");
  const [appliedColumns, setAppliedColumns] = useState<string | undefined>(undefined);

  const { data, isLoading, error, refetch } = useDatasetPreview(datasetId, {
    limit,
    offset,
    columns: appliedColumns,
  });

  const totalRows = data?.total_rows ?? 0;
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
      {/* Toolbar */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 items-center gap-2">
          <div className="relative flex-1 max-w-md">
            <Columns3 className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-brand-indigo" />
            <input
              type="text"
              value={columnsFilter}
              onChange={(e) => setColumnsFilter(e.target.value)}
              placeholder="Filter columns (comma-separated, e.g., feature_1,feature_2)"
              className="h-9 w-full rounded-lg border border-brand-mist bg-white pl-9 pr-3 text-xs text-brand-navy placeholder:text-brand-indigo/60 focus:border-brand-indigo focus:outline-none"
            />
          </div>
          <Button
            size="sm"
            variant="outline"
            onClick={() => {
              setOffset(0);
              setAppliedColumns(columnsFilter.trim() || undefined);
            }}
          >
            Apply Columns
          </Button>
          {appliedColumns && (
            <Button
              size="sm"
              variant="ghost"
              onClick={() => {
                setColumnsFilter("");
                setAppliedColumns(undefined);
                setOffset(0);
              }}
            >
              Reset
            </Button>
          )}
        </div>

        <div className="flex items-center gap-2 text-xs text-brand-navy">
          <span>Rows per page:</span>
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

      {error && <ErrorAlert error={error} title="Preview Error" onRetry={() => refetch()} />}

      {/* Table */}
      <div className="overflow-x-auto rounded-xl border border-brand-mist/60 bg-white">
        <table className="w-full border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-brand-mist/60 bg-brand-canvas/70 text-brand-navy">
              <th className="w-12 px-3 py-2.5 font-semibold text-brand-indigo">#</th>
              {data?.columns.map((col) => (
                <th key={col} className="whitespace-nowrap px-4 py-2.5 font-semibold">
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-brand-mist/30">
            {isLoading ? (
              <tr>
                <td colSpan={10} className="px-4 py-8 text-center text-brand-indigo">
                  Loading dataset preview rows...
                </td>
              </tr>
            ) : !data || data.rows.length === 0 ? (
              <tr>
                <td colSpan={10} className="px-4 py-8 text-center text-brand-indigo">
                  No preview rows available.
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
                    const isNull = cell === null || cell === undefined || cell === "";
                    return (
                      <td
                        key={`${col}-${colIdx}`}
                        className="max-w-[220px] truncate whitespace-nowrap px-4 py-2 font-mono text-brand-navy"
                      >
                        {isNull ? (
                          <span className="rounded bg-rose-50 px-1.5 py-0.5 text-[10px] text-rose-600">
                            NULL
                          </span>
                        ) : (
                          String(cell)
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination Footer */}
      <div className="flex items-center justify-between text-xs text-brand-indigo">
        <span>
          Showing rows <strong className="text-brand-navy">{totalRows === 0 ? 0 : offset + 1}</strong>{" "}
          to <strong className="text-brand-navy">{Math.min(offset + limit, totalRows)}</strong> of{" "}
          <strong className="text-brand-navy">{totalRows.toLocaleString()}</strong>
        </span>
        <div className="flex items-center gap-2">
          <Button
            size="sm"
            variant="outline"
            disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - limit))}
          >
            <ChevronLeft className="h-3.5 w-3.5" />
            <span>Previous</span>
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