"use client";

import React, { useState } from "react";
import { AlertTriangle, GitCompare, Play } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ErrorAlert } from "@/components/common/ErrorAlert";
import { formatNumber } from "@/lib/utils";
import { Experiment } from "@/features/experiments/types/experiment.types";
import { useCompareExperiments } from "../hooks/useEvaluation";

interface ExperimentComparisonPanelProps {
  completedExperiments: Experiment[];
}

export function ExperimentComparisonPanel({ completedExperiments }: ExperimentComparisonPanelProps) {
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const compareMutation = useCompareExperiments();

  const toggleId = (id: string) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]));
  };

  const handleCompare = () => {
    if (selectedIds.length < 2) return;
    compareMutation.mutate({
      experiment_ids: selectedIds,
      metrics: ["SILHOUETTE", "DAVIES_BOULDIN", "ARI", "ACCURACY", "F1", "MSSC", "NOISE_POINTS", "RUNTIME"],
    });
  };

  const rows = compareMutation.data?.experiments ?? compareMutation.data?.comparison ?? [];
  const datasetWarning = compareMutation.data?.dataset_comparison?.warning;

  return (
    <Card className="space-y-5">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div className="flex items-center gap-2.5">
          <GitCompare className="h-5 w-5 text-brand-indigo" />
          <div>
            <h2 className="text-base font-bold text-brand-navy">Multi-Experiment Comparison</h2>
            <p className="text-xs text-brand-indigo">
              Select 2 or more completed runs to compare across internal and external metrics.
            </p>
          </div>
        </div>
        <Button size="sm" disabled={selectedIds.length < 2 || compareMutation.isPending} onClick={handleCompare}>
          <Play className="h-3.5 w-3.5" />
          <span>{compareMutation.isPending ? "Comparing..." : `Compare (${selectedIds.length})`}</span>
        </Button>
      </div>

      {completedExperiments.length === 0 ? (
        <p className="text-xs text-brand-indigo">Complete at least 2 experiments to compare them.</p>
      ) : (
        <div className="flex flex-wrap gap-2">
          {completedExperiments.map((exp) => {
            const checked = selectedIds.includes(exp.experiment_id);
            return (
              <button
                key={exp.experiment_id}
                type="button"
                onClick={() => toggleId(exp.experiment_id)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-medium ${
                  checked ? "border-brand-navy bg-brand-navy text-white" : "border-brand-mist bg-white text-brand-navy"
                }`}
              >
                {exp.name} [{exp.algorithm_code}] ({exp.experiment_id})
              </button>
            );
          })}
        </div>
      )}

      {compareMutation.error && <ErrorAlert error={compareMutation.error} title="Comparison Error" />}

      {datasetWarning && (
        <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-900">
          <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
          <span>{datasetWarning}</span>
        </div>
      )}

      {rows.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-brand-mist/50">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-brand-mist/50 bg-brand-canvas/70 text-brand-navy">
                <th className="px-3 py-2 font-semibold">Experiment</th>
                <th className="px-3 py-2 font-semibold">Algorithm</th>
                <th className="px-3 py-2 font-semibold">Silhouette</th>
                <th className="px-3 py-2 font-semibold">DBI</th>
                <th className="px-3 py-2 font-semibold">ARI</th>
                <th className="px-3 py-2 font-semibold">Acc %</th>
                <th className="px-3 py-2 font-semibold">F1 %</th>
                <th className="px-3 py-2 font-semibold">MSSC</th>
                <th className="px-3 py-2 font-semibold">Noise</th>
                <th className="px-3 py-2 font-semibold">Time (s)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-mist/30 bg-white">
              {rows.map((r) => (
                <tr key={r.experiment_id}>
                  <td className="px-3 py-2 font-mono">{r.experiment_id}</td>
                  <td className="px-3 py-2 font-mono font-bold text-brand-navy">{r.algorithm ?? r.algorithm_code}</td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.metrics?.SILHOUETTE, 4)}</td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.metrics?.DAVIES_BOULDIN, 4)}</td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.metrics?.ARI, 4)}</td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.metrics?.ACCURACY, 2)}</td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.metrics?.F1, 2)}</td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.metrics?.MSSC, 4)}</td>
                  <td className="px-3 py-2 font-mono">{r.metrics?.NOISE_POINTS ?? 0}</td>
                  <td className="px-3 py-2 font-mono text-brand-indigo">{formatNumber(r.metrics?.RUNTIME, 4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
