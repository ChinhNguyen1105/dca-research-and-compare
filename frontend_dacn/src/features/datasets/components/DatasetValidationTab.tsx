"use client";

import React, { useState } from "react";
import { AlertTriangle, CheckCircle2, Play, XCircle } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { ErrorAlert } from "@/components/common/ErrorAlert";
import { useValidateDataset } from "../hooks/useDatasets";
import { Dataset, DatasetValidationReport } from "../types/dataset.types";

interface DatasetValidationTabProps {
  dataset: Dataset;
}

export function DatasetValidationTab({ dataset }: DatasetValidationTabProps) {
  const [checkDuplicates, setCheckDuplicates] = useState(true);
  const [checkMissing, setCheckMissing] = useState(true);
  const [checkInvalid, setCheckInvalid] = useState(true);
  const [report, setReport] = useState<DatasetValidationReport | null>(null);

  const validateMutation = useValidateDataset(dataset.dataset_id);

  const handleRunValidation = async () => {
    const res = await validateMutation.mutateAsync({
      target_column: dataset.target_column ?? null,
      check_duplicates: checkDuplicates,
      check_missing_values: checkMissing,
      check_invalid_values: checkInvalid,
    });
    setReport(res);
  };

  const errorsList = Array.isArray(report?.errors) ? report.errors : [];
  const warningsList = Array.isArray(report?.warnings) ? report.warnings : [];
  const missingValuesMap =
    report?.missing_values && typeof report.missing_values === "object"
      ? report.missing_values
      : {};
  const missingEntries = Object.entries(missingValuesMap);

  return (
    <div className="space-y-6">
      {/* Options Panel */}
      <div className="flex flex-col justify-between gap-4 rounded-xl border border-brand-mist/60 bg-brand-canvas/50 p-4 sm:flex-row sm:items-center">
        <div className="flex flex-wrap items-center gap-5 text-xs font-medium text-brand-navy">
          <label className="flex cursor-pointer items-center gap-2">
            <input
              type="checkbox"
              checked={checkMissing}
              onChange={(e) => setCheckMissing(e.target.checked)}
              className="h-4 w-4 rounded border-brand-mist text-brand-navy"
            />
            <span>Check Missing Values</span>
          </label>
          <label className="flex cursor-pointer items-center gap-2">
            <input
              type="checkbox"
              checked={checkDuplicates}
              onChange={(e) => setCheckDuplicates(e.target.checked)}
              className="h-4 w-4 rounded border-brand-mist text-brand-navy"
            />
            <span>Check Duplicate Rows</span>
          </label>
          <label className="flex cursor-pointer items-center gap-2">
            <input
              type="checkbox"
              checked={checkInvalid}
              onChange={(e) => setCheckInvalid(e.target.checked)}
              className="h-4 w-4 rounded border-brand-mist text-brand-navy"
            />
            <span>Check Invalid Types/Values</span>
          </label>
        </div>

        <Button
          size="sm"
          onClick={handleRunValidation}
          disabled={validateMutation.isPending}
        >
          <Play className="h-3.5 w-3.5" />
          <span>{validateMutation.isPending ? "Validating..." : "Run Validation"}</span>
        </Button>
      </div>

      {validateMutation.error && (
        <ErrorAlert error={validateMutation.error} title="Validation Execution Error" />
      )}

      {/* Report Output */}
      {report ? (
        <div className="space-y-5">
          {/* Summary Banner */}
          <div
            className={`flex items-center justify-between rounded-xl border p-4 ${
              report.is_valid
                ? "border-emerald-200 bg-emerald-50/70 text-emerald-900"
                : "border-rose-200 bg-rose-50/70 text-rose-900"
            }`}
          >
            <div className="flex items-center gap-3">
              {report.is_valid ? (
                <CheckCircle2 className="h-6 w-6 text-emerald-600" />
              ) : (
                <XCircle className="h-6 w-6 text-rose-600" />
              )}
              <div>
                <p className="text-sm font-bold">
                  {report.is_valid
                    ? "Dataset Passed Integrity Validation (READY)"
                    : "Dataset Validation Failed (INVALID)"}
                </p>
                <p className="text-xs opacity-80">
                  Evaluated {(report.row_count ?? dataset.row_count ?? 0).toLocaleString()} rows across{" "}
                  {report.column_count ?? dataset.column_count ?? 0} columns.
                </p>
              </div>
            </div>

            <div className="text-right text-xs">
              <span className="font-semibold">Duplicate Rows: </span>
              <span className="font-mono font-bold">{report.duplicate_rows ?? 0}</span>
            </div>
          </div>

          {/* Errors & Warnings */}
          {errorsList.length > 0 && (
            <div className="rounded-xl border border-rose-200 bg-white p-4">
              <p className="mb-2 text-xs font-bold uppercase tracking-wider text-rose-700">
                Critical Errors ({errorsList.length})
              </p>
              <ul className="list-inside list-disc space-y-1 text-xs text-rose-800">
                {errorsList.map((err, i) => (
                  <li key={i}>{typeof err === "string" ? err : JSON.stringify(err)}</li>
                ))}
              </ul>
            </div>
          )}

          {warningsList.length > 0 && (
            <div className="rounded-xl border border-amber-200 bg-amber-50/50 p-4">
              <div className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-amber-800">
                <AlertTriangle className="h-4 w-4 text-amber-600" />
                <span>Warnings ({warningsList.length})</span>
              </div>
              <ul className="list-inside list-disc space-y-1 text-xs text-amber-900">
                {warningsList.map((w, i) => (
                  <li key={i}>{typeof w === "string" ? w : JSON.stringify(w)}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Missing Values Breakdown Table */}
          {missingEntries.length > 0 && (
            <div className="overflow-hidden rounded-xl border border-brand-mist/60 bg-white">
              <div className="border-b border-brand-mist/45 bg-brand-canvas/60 px-4 py-2.5 text-xs font-semibold text-brand-navy">
                Missing Values Breakdown by Column
              </div>
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-brand-mist/45 text-brand-indigo">
                    <th className="px-4 py-2 font-semibold">Column Name</th>
                    <th className="px-4 py-2 font-semibold">Missing Count</th>
                    <th className="px-4 py-2 font-semibold">Missing Ratio</th>
                    <th className="px-4 py-2 font-semibold">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-brand-mist/30">
                  {missingEntries.map(([col, missingCount]) => {
                    const totalRows = report.row_count ?? dataset.row_count ?? 0;
                    const count = Number(missingCount ?? 0);
                    const pct =
                      totalRows > 0 ? ((count / totalRows) * 100).toFixed(2) : "0.00";
                    return (
                      <tr key={col}>
                        <td className="px-4 py-2 font-mono font-medium text-brand-navy">{col}</td>
                        <td className="px-4 py-2 font-mono">{count.toLocaleString()}</td>
                        <td className="px-4 py-2 font-mono">{pct}%</td>
                        <td className="px-4 py-2">
                          {count === 0 ? (
                            <span className="font-medium text-emerald-600">Complete</span>
                          ) : (
                            <span className="font-medium text-amber-600">Needs Imputation</span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      ) : (
        <div className="rounded-xl border border-dashed border-brand-mist py-10 text-center text-xs text-brand-indigo">
          Click <strong>Run Validation</strong> to inspect missing values, duplicates, and schema compliance.
        </div>
      )}
    </div>
  );
}