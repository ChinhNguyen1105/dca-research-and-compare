"use client";

import React, { useState } from "react";
import { Download, FileJson, FileSpreadsheet, Terminal, TrendingDown } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Button } from "@/components/ui/Button";
import { ErrorAlert } from "@/components/common/ErrorAlert";
import { formatNumber } from "@/lib/utils";
import {
  useExperimentConvergence,
  useExperimentFeatureWeights,
  useExperimentLogs,
  useExperimentResults,
  useExportExperiment,
} from "../hooks/useExperiments";

interface ExperimentResultsPanelProps {
  experimentId: string;
  isCompleted: boolean;
}

export function ExperimentResultsPanel({
  experimentId,
  isCompleted,
}: ExperimentResultsPanelProps) {
  const [exportMessage, setExportMessage] = useState<string | null>(null);

  const { data: results, isLoading, error } = useExperimentResults(experimentId, isCompleted);
  const { data: convergence } = useExperimentConvergence(experimentId, isCompleted);
  const { data: featureWeights } = useExperimentFeatureWeights(experimentId, isCompleted);
  const { data: logsRes } = useExperimentLogs(experimentId, { page: 1, page_size: 20 }, true);
  const exportMutation = useExportExperiment(experimentId);

  const handleExport = async (format: "CSV" | "JSON") => {
    setExportMessage(null);
    const res = await exportMutation.mutateAsync({ format });
    setExportMessage(
      res.export_id
        ? `Export (${format}) queued as ${res.export_id}. Check Artifacts after completion.`
        : `Export (${format}) completed.`
    );
  };

  if (!isCompleted) {
    return null;
  }

  if (isLoading) {
    return (
      <div className="py-6 text-center text-xs text-brand-indigo">
        Loading experiment results...
      </div>
    );
  }

  if (error) {
    return <ErrorAlert error={error} title="Failed to Load Results" />;
  }

  if (!results) return null;

  const logs = logsRes?.data ?? [];

  return (
    <div className="space-y-6 border-t border-brand-mist/45 pt-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-bold text-brand-navy">
            Results & Solver Diagnostics ({results.algorithm_code ?? "MODEL"})
          </h3>
          <p className="text-xs text-brand-indigo">
            Actual clusters: {results.actual_cluster_count ?? "—"} • Iterations: {results.iterations} • Runtime:{" "}
            {formatNumber(results.runtime_seconds, 4)}s
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Button size="sm" variant="outline" disabled={exportMutation.isPending} onClick={() => handleExport("CSV")}>
            <FileSpreadsheet className="h-3.5 w-3.5" />
            <span>Export CSV</span>
          </Button>
          <Button size="sm" variant="outline" disabled={exportMutation.isPending} onClick={() => handleExport("JSON")}>
            <FileJson className="h-3.5 w-3.5" />
            <span>Export JSON</span>
          </Button>
        </div>
      </div>

      {exportMessage && (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
          <Download className="h-3.5 w-3.5" />
          <span>{exportMessage}</span>
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-brand-mist/50 bg-brand-canvas/40 p-3">
          <p className="text-[11px] font-medium text-brand-indigo">Objective Value</p>
          <p className="mt-1 font-mono text-sm font-bold text-brand-navy">
            {formatNumber(results.objective_value ?? results.mssc, 6)}
          </p>
        </div>
        <div className="rounded-xl border border-brand-mist/50 bg-brand-canvas/40 p-3">
          <p className="text-[11px] font-medium text-brand-indigo">MSSC / Inertia</p>
          <p className="mt-1 font-mono text-sm font-bold text-brand-navy">
            {formatNumber(results.mssc ?? results.inertia, 6)}
          </p>
        </div>
        <div className="rounded-xl border border-brand-mist/50 bg-brand-canvas/40 p-3">
          <p className="text-[11px] font-medium text-brand-indigo">Noise Points</p>
          <p className="mt-1 font-mono text-sm font-bold text-brand-navy">
            {results.noise_points ?? 0}
          </p>
        </div>
        <div className="rounded-xl border border-brand-mist/50 bg-brand-canvas/40 p-3">
          <p className="text-[11px] font-medium text-brand-indigo">Empty Clusters</p>
          <p className="mt-1 font-mono text-sm font-bold text-brand-navy">
            {results.empty_clusters ?? 0}
          </p>
        </div>
      </div>

      {results.algorithm_code === "IP_DCA" && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="rounded-lg border border-brand-mist/40 bg-white p-2.5 text-xs">
            <span className="text-brand-indigo">Penalty p(U): </span>
            <span className="font-mono font-semibold text-brand-navy">{formatNumber(results.penalty, 6)}</span>
          </div>
          <div className="rounded-lg border border-brand-mist/40 bg-white p-2.5 text-xs">
            <span className="text-brand-indigo">Penalized F1: </span>
            <span className="font-mono font-semibold text-brand-navy">{formatNumber(results.penalized_objective, 6)}</span>
          </div>
          <div className="rounded-lg border border-brand-mist/40 bg-white p-2.5 text-xs">
            <span className="text-brand-indigo">Rho: </span>
            <span className="font-mono font-semibold text-brand-navy">{formatNumber(results.rho, 4)}</span>
          </div>
          <div className="rounded-lg border border-brand-mist/40 bg-white p-2.5 text-xs">
            <span className="text-brand-indigo">Ball Radius: </span>
            <span className="font-mono font-semibold text-brand-navy">{formatNumber(results.radius, 4)}</span>
          </div>
        </div>
      )}

      {results.algorithm_code === "GK_RDCA" && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          <div className="rounded-lg border border-brand-mist/40 bg-white p-2.5 text-xs">
            <span className="text-brand-indigo">Converged: </span>
            <span className="font-mono font-semibold text-brand-navy">
              {results.converged ? "YES" : "NO"}
            </span>
          </div>
          <div className="rounded-lg border border-brand-mist/40 bg-white p-2.5 text-xs">
            <span className="text-brand-indigo">Rho: </span>
            <span className="font-mono font-semibold text-brand-navy">{formatNumber(results.rho, 4)}</span>
          </div>
          <div className="rounded-lg border border-brand-mist/40 bg-white p-2.5 text-xs">
            <span className="text-brand-indigo">F_GK: </span>
            <span className="font-mono font-semibold text-brand-navy">{formatNumber(results.objective_value, 6)}</span>
          </div>
        </div>
      )}

      {convergence?.available && convergence.history.length > 0 && (
        <div className="rounded-xl border border-brand-mist/50 bg-white p-4">
          <div className="mb-3 flex items-center gap-2">
            <TrendingDown className="h-4 w-4 text-brand-indigo" />
            <h4 className="text-xs font-bold uppercase tracking-wider text-brand-navy">
              Objective Convergence History ({convergence.algorithm_code})
            </h4>
          </div>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={convergence.history}>
                <CartesianGrid strokeDasharray="3 3" stroke="#A9B5DF" strokeOpacity={0.35} />
                <XAxis dataKey="iteration" tick={{ fill: "#2D336B", fontSize: 11 }} />
                <YAxis tick={{ fill: "#2D336B", fontSize: 11 }} width={70} />
                <Tooltip />
                <Line type="monotone" dataKey="objective_value" stroke="#2D336B" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {featureWeights?.available && featureWeights.weights.length > 0 && (
        <div className="rounded-xl border border-brand-mist/50 bg-white p-4">
          <h4 className="mb-3 text-xs font-bold uppercase tracking-wider text-brand-navy">
            MW-K-Means Feature Weights (Coefficient of Variation)
          </h4>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={featureWeights.weights.slice(0, 15)}>
                <CartesianGrid strokeDasharray="3 3" stroke="#A9B5DF" strokeOpacity={0.35} />
                <XAxis dataKey="feature_name" tick={{ fill: "#2D336B", fontSize: 10 }} angle={-25} textAnchor="end" height={60} />
                <YAxis tick={{ fill: "#2D336B", fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="weight" fill="#4F46E5" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {logs.length > 0 && (
        <div className="rounded-xl border border-brand-mist/50 bg-slate-950 p-3 text-[11px] text-slate-200">
          <div className="mb-2 flex items-center gap-1.5 font-semibold text-slate-300">
            <Terminal className="h-3.5 w-3.5" />
            <span>Execution Logs</span>
          </div>
          <div className="max-h-40 space-y-1 overflow-y-auto font-mono">
            {logs.map((log, idx) => (
              <div key={String(log.log_id ?? idx)} className="flex gap-2">
                <span className="text-slate-500">[{log.level}]</span>
                <span>{log.message}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
