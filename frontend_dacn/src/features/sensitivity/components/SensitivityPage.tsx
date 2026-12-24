"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { History, Play, SlidersHorizontal, StopCircle, TrendingUp } from "lucide-react";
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
import { PageHeader } from "@/components/common/PageHeader";
import { ErrorAlert } from "@/components/common/ErrorAlert";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { TaskProgressBar } from "@/components/common/TaskProgressBar";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { queryKeys } from "@/lib/api/queryKeys";
import { formatNumber } from "@/lib/utils";
import { useTaskPolling } from "@/hooks/useTaskPolling";
import { useWorkspaceStore } from "@/stores/useWorkspaceStore";
import { useDatasetList } from "@/features/datasets/hooks/useDatasets";
import { usePreprocessingRuns } from "@/features/preprocessing/hooks/usePreprocessing";
import { sensitivityApi } from "../api/sensitivity.api";
import {
  useCancelSensitivity,
  useCreateSensitivity,
  useSensitivityChart,
  useSensitivityList,
  useSensitivityResults,
} from "../hooks/useSensitivity";
import { MetricStatValue, SensitivityAnalysisType, SensitivityResultRow } from "../types/sensitivity.types";

const ALGO_PARAMETERS: Record<string, Record<string, string>> = {
  IP_DCA: {
    t: "1, 5, 10, 20, 50",
    n_init: "1, 3, 5, 10",
    tol: "0.001, 0.0001, 0.00001, 0.000001",
    max_iter: "100, 300, 500, 1000",
    n_clusters: "2, 3, 4, 5, 6",
  },
  KMEANS: {
    n_init: "1, 3, 5, 10, 20",
    max_iter: "50, 100, 300, 500",
    n_clusters: "2, 3, 4, 5, 6",
  },
  MW_KMEANS: {
    beta: "0.02, 0.05, 0.1, 0.15",
    theta: "0.3, 0.5, 0.7, 1.0",
    n_init: "1, 5, 10",
    max_iter: "100, 300, 500",
    n_clusters: "2, 3, 4, 5, 6",
  },
  GK_RDCA: {
    sigma: "0.5, 1.0, 2.0, 5.0",
    tau: "0.01, 0.1, 0.5, 1.0",
    n_init: "1, 5, 10",
    max_iter: "100, 300, 500",
    n_clusters: "2, 3, 4, 5, 6",
  },
};

const METRIC_OPTIONS = [
  { code: "SILHOUETTE", label: "Silhouette (↑)" },
  { code: "DAVIES_BOULDIN", label: "Davies-Bouldin (↓)" },
  { code: "MSSC", label: "MSSC (↓)" },
  { code: "ARI", label: "ARI (↑)" },
  { code: "ACCURACY", label: "Accuracy % (↑)" },
  { code: "F1", label: "F1 % (↑)" },
];

export function SensitivityPage() {
  const queryClient = useQueryClient();
  const {
    activeDatasetId,
    setActiveDatasetId,
    activePreprocessingRunId,
    setActivePreprocessingRunId,
    selectedOptimalK,
  } = useWorkspaceStore();

  const [analysisType, setAnalysisType] = useState<SensitivityAnalysisType>("PARAMETER");
  const [algorithm, setAlgorithm] = useState<string>("IP_DCA");
  const [name, setName] = useState("IP_DCA Sensitivity Analysis");
  const [nClusters, setNClusters] = useState<number>(selectedOptimalK ?? 3);
  const [nRuns, setNRuns] = useState<number>(3);
  const [paramName, setParamName] = useState<string>("t");
  const [paramValuesText, setParamValuesText] = useState<string>("1, 5, 10, 20, 50");
  const [selectedMetrics, setSelectedMetrics] = useState<string[]>(["SILHOUETTE", "DAVIES_BOULDIN", "MSSC"]);
  const [chartMetric, setChartMetric] = useState<string>("SILHOUETTE");
  const [activeAnalysisId, setActiveAnalysisId] = useState<string | null>(null);

  const { data: datasetListRes } = useDatasetList({ page: 1, page_size: 50 });
  const { data: preprocessingRuns = [] } = usePreprocessingRuns(activeDatasetId ?? "");
  const datasets = datasetListRes?.data ?? [];

  useEffect(() => {
    const params = ALGO_PARAMETERS[algorithm];
    if (params && !params[paramName]) {
      const firstKey = Object.keys(params)[0];
      setParamName(firstKey);
      setParamValuesText(params[firstKey]);
    }
  }, [algorithm, paramName]);

  const { data: historyRes, isLoading: isHistoryLoading, refetch: refetchHistory } = useSensitivityList({
    page: 1,
    page_size: 15,
    dataset_id: activeDatasetId || undefined,
  });

  const createMutation = useCreateSensitivity();
  const cancelMutation = useCancelSensitivity();

  const { data: progressData } = useTaskPolling({
    queryKey: queryKeys.sensitivity.progress(activeAnalysisId ?? ""),
    fetcher: () => sensitivityApi.getProgress(activeAnalysisId!),
    enabled: Boolean(activeAnalysisId),
    intervalMs: 1500,
    onComplete: () => {
      if (activeAnalysisId) {
        queryClient.invalidateQueries({ queryKey: queryKeys.sensitivity.results(activeAnalysisId) });
        queryClient.invalidateQueries({ queryKey: queryKeys.sensitivity.chart(activeAnalysisId, chartMetric) });
        refetchHistory();
      }
    },
  });

  const selectedHistoryItem = historyRes?.data?.find((item) => item.analysis_id === activeAnalysisId);
  const effectiveStatus = progressData?.status ?? selectedHistoryItem?.status ?? "PENDING";
  const isCompleted = effectiveStatus === "COMPLETED";
  const isRunning = effectiveStatus === "PENDING" || effectiveStatus === "RUNNING";

  const { data: resultsData } = useSensitivityResults(activeAnalysisId ?? "", isCompleted);
  const { data: chartEndpointData } = useSensitivityChart(activeAnalysisId ?? "", chartMetric, isCompleted);

  const parsedValues = useMemo(
    () =>
      paramValuesText
        .split(",")
        .map((s) => Number(s.trim()))
        .filter((n) => !Number.isNaN(n) && Number.isFinite(n)),
    [paramValuesText]
  );

  const toggleMetric = (code: string) => {
    setSelectedMetrics((prev) => (prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code]));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeDatasetId) return;
    const base_configuration = { n_clusters: nClusters, n_init: 5, max_iter: 300, random_state: 42 };
    if (analysisType === "PARAMETER") {
      if (parsedValues.length < 2) return;
      const created = await createMutation.mutateAsync({
        name: name.trim() || `${algorithm} ${paramName} Sweep`,
        dataset_id: activeDatasetId,
        preprocessing_run_id: activePreprocessingRunId || null,
        analysis_type: "PARAMETER",
        algorithm,
        base_configuration,
        parameter_name: paramName,
        parameter_values: parsedValues,
        n_runs: nRuns,
        evaluation_metrics: selectedMetrics,
      });
      setActiveAnalysisId(created.analysis_id);
    } else {
      const created = await createMutation.mutateAsync({
        name: name.trim() || `${algorithm} Multi-Seed Stability`,
        dataset_id: activeDatasetId,
        preprocessing_run_id: activePreprocessingRunId || null,
        analysis_type: "STABILITY",
        algorithm,
        base_configuration,
        n_runs: Math.max(2, nRuns),
        evaluation_metrics: selectedMetrics,
      });
      setActiveAnalysisId(created.analysis_id);
    }
  };

  const chartSeries = useMemo(() => {
    if (chartEndpointData?.points?.length) {
      return chartEndpointData.points.map((pt) => ({ x: pt.x, y: Number(pt.y) }));
    }
    return [];
  }, [chartEndpointData]);

  const effectiveType = resultsData?.analysis_type ?? selectedHistoryItem?.analysis_type ?? analysisType;
  const rows: SensitivityResultRow[] = resultsData?.results ?? [];

  const getStat = (row: SensitivityResultRow, key: string): string => {
    const entry = row.metrics?.[key.toLowerCase()] ?? row.metrics?.[key.toUpperCase()];
    if (entry === null || entry === undefined) return "—";
    if (typeof entry === "number") return formatNumber(entry, 4);
    const stat = entry as MetricStatValue;
    if (stat.mean === null) return "—";
    return stat.standard_deviation != null && stat.standard_deviation > 0
      ? `${formatNumber(stat.mean, 4)} ± ${formatNumber(stat.standard_deviation, 4)}`
      : formatNumber(stat.mean, 4);
  };

  return (
    <div className="space-y-8">
      <PageHeader
        title="Sensitivity & Multi-Seed Stability"
        description="Sweep hyperparameters across IP-DCA, K-Means, MW-K-Means, and GK-RDCA or quantify multi-seed variance."
        badge="Research Analysis"
      />

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <div className="mb-4 flex items-center gap-2">
            <SlidersHorizontal className="h-5 w-5 text-brand-indigo" />
            <h2 className="text-base font-bold text-brand-navy">Configure Analysis</h2>
          </div>

          {createMutation.error && <ErrorAlert error={createMutation.error} title="Analysis Failed" />}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-2 gap-1.5 rounded-xl border border-brand-mist/60 bg-brand-canvas p-1">
              <button
                type="button"
                onClick={() => setAnalysisType("PARAMETER")}
                className={`rounded-lg py-1.5 text-xs font-semibold ${analysisType === "PARAMETER" ? "bg-brand-navy text-white" : "text-brand-navy/75"}`}
              >
                Parameter Sweep
              </button>
              <button
                type="button"
                onClick={() => {
                  setAnalysisType("STABILITY");
                  if (nRuns < 2) setNRuns(5);
                }}
                className={`rounded-lg py-1.5 text-xs font-semibold ${analysisType === "STABILITY" ? "bg-brand-navy text-white" : "text-brand-navy/75"}`}
              >
                Stability (Seeds)
              </button>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-brand-navy">Algorithm</label>
              <select value={algorithm} onChange={(e) => setAlgorithm(e.target.value)} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 text-xs font-semibold text-brand-navy">
                <option value="IP_DCA">IP-DCA</option>
                <option value="KMEANS">Classic K-Means</option>
                <option value="MW_KMEANS">MW-K-Means</option>
                <option value="GK_RDCA">GK-RDCA</option>
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-brand-navy">Name</label>
              <input type="text" value={name} onChange={(e) => setName(e.target.value)} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 text-xs" />
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-brand-navy">Dataset</label>
              <select value={activeDatasetId ?? ""} onChange={(e) => setActiveDatasetId(e.target.value || null)} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 text-xs">
                <option value="">-- Select Dataset --</option>
                {datasets.map((ds) => (
                  <option key={ds.dataset_id} value={ds.dataset_id}>{ds.name} ({ds.dataset_id})</option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-brand-navy">Preprocessing Run</label>
              <select value={activePreprocessingRunId ?? ""} onChange={(e) => setActivePreprocessingRunId(e.target.value || null)} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs">
                <option value="">None (Raw Dataset)</option>
                {preprocessingRuns.map((run) => (
                  <option key={run.run_id} value={run.run_id}>{run.run_id} ({run.status})</option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-brand-navy">Base K</label>
                <input type="number" min={2} value={nClusters} onChange={(e) => setNClusters(Number(e.target.value))} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-brand-navy">Runs per point</label>
                <input type="number" min={analysisType === "STABILITY" ? 2 : 1} max={50} value={nRuns} onChange={(e) => setNRuns(Number(e.target.value))} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
              </div>
            </div>

            {analysisType === "PARAMETER" && (
              <div className="space-y-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-brand-navy">Parameter</label>
                  <select
                    value={paramName}
                    onChange={(e) => {
                      const k = e.target.value;
                      setParamName(k);
                      setParamValuesText(ALGO_PARAMETERS[algorithm]?.[k] ?? "");
                    }}
                    className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs"
                  >
                    {Object.keys(ALGO_PARAMETERS[algorithm] ?? {}).map((k) => (
                      <option key={k} value={k}>{k}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-brand-navy">Values ({parsedValues.length})</label>
                  <input type="text" value={paramValuesText} onChange={(e) => setParamValuesText(e.target.value)} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
                </div>
              </div>
            )}

            <div className="flex flex-wrap gap-1.5">
              {METRIC_OPTIONS.map((m) => (
                <button
                  key={m.code}
                  type="button"
                  onClick={() => toggleMetric(m.code)}
                  className={`rounded-lg border px-2 py-1 text-[11px] ${
                    selectedMetrics.includes(m.code) ? "border-brand-navy bg-brand-navy text-white" : "border-brand-mist bg-white text-brand-navy"
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>

            <Button type="submit" className="w-full" disabled={!activeDatasetId || selectedMetrics.length === 0 || createMutation.isPending}>
              <Play className="h-4 w-4" />
              <span>{createMutation.isPending ? "Starting..." : "Run Analysis"}</span>
            </Button>
          </form>
        </Card>

        <div className="space-y-6 lg:col-span-2">
          {activeAnalysisId && (
            <Card className="space-y-6 border-brand-indigo/40">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <span className="text-xs font-medium text-brand-indigo">
                    Results ({resultsData?.algorithm ?? ""})
                  </span>
                  <h2 className="font-mono text-base font-bold text-brand-navy">{activeAnalysisId}</h2>
                </div>
                <div className="flex items-center gap-2">
                  {isCompleted && (
                    <select value={chartMetric} onChange={(e) => setChartMetric(e.target.value)} className="h-8 rounded-lg border border-brand-mist bg-white px-2.5 font-mono text-xs">
                      {selectedMetrics.map((m) => (
                        <option key={m} value={m}>Plot: {m}</option>
                      ))}
                    </select>
                  )}
                  {isRunning && (
                    <Button size="sm" variant="danger" onClick={() => cancelMutation.mutate(activeAnalysisId)}>
                      <StopCircle className="h-3.5 w-3.5" />
                      <span>Cancel</span>
                    </Button>
                  )}
                </div>
              </div>

              <TaskProgressBar status={effectiveStatus} progress={progressData?.progress ?? (isCompleted ? 100 : null)} />

              {isCompleted && chartSeries.length > 0 && (
                <div className="rounded-xl border border-brand-mist/50 bg-white p-4">
                  <div className="mb-3 flex items-center gap-2">
                    <TrendingUp className="h-4 w-4 text-brand-indigo" />
                    <h3 className="text-xs font-bold uppercase tracking-wider text-brand-navy">
                      {chartMetric} vs {chartEndpointData?.x_axis ?? effectiveType}
                    </h3>
                  </div>
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      {effectiveType === "PARAMETER" ? (
                        <LineChart data={chartSeries}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#A9B5DF" strokeOpacity={0.35} />
                          <XAxis dataKey="x" tick={{ fill: "#2D336B", fontSize: 12 }} />
                          <YAxis tick={{ fill: "#2D336B", fontSize: 12 }} />
                          <Tooltip formatter={(val: unknown) => formatNumber(Number(val), 4)} />
                          <Line type="monotone" dataKey="y" stroke="#2D336B" strokeWidth={2.5} dot={{ r: 4 }} />
                        </LineChart>
                      ) : (
                        <BarChart data={chartSeries}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#A9B5DF" strokeOpacity={0.35} />
                          <XAxis dataKey="x" tick={{ fill: "#2D336B", fontSize: 12 }} />
                          <YAxis tick={{ fill: "#2D336B", fontSize: 12 }} />
                          <Tooltip formatter={(val: unknown) => formatNumber(Number(val), 4)} />
                          <Bar dataKey="y" fill="#2D336B" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      )}
                    </ResponsiveContainer>
                  </div>
                </div>
              )}

              {isCompleted && rows.length > 0 && (
                <div className="overflow-x-auto rounded-xl border border-brand-mist/50">
                  <table className="w-full border-collapse text-left text-xs">
                    <thead>
                      <tr className="border-b border-brand-mist/50 bg-brand-canvas/70 text-brand-navy">
                        <th className="px-3 py-2 font-semibold">
                          {effectiveType === "PARAMETER" ? resultsData?.parameter_name ?? "Param" : "Seed"}
                        </th>
                        {selectedMetrics.map((m) => (
                          <th key={m} className="px-3 py-2 font-semibold">{m}</th>
                        ))}
                        <th className="px-3 py-2 font-semibold">Runtime (s)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-brand-mist/30 bg-white">
                      {rows.map((r, i) => (
                        <tr key={i}>
                          <td className="px-3 py-2 font-mono font-bold text-brand-navy">
                            {effectiveType === "PARAMETER" ? String(r.parameter_value ?? "—") : String(r.random_seed ?? r.run_number ?? i + 1)}
                          </td>
                          {selectedMetrics.map((m) => (
                            <td key={m} className="px-3 py-2 font-mono">{getStat(r, m)}</td>
                          ))}
                          <td className="px-3 py-2 font-mono text-brand-indigo">{formatNumber(r.runtime_seconds, 4)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>
          )}

          <Card className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <History className="h-4 w-4 text-brand-indigo" />
                <h2 className="text-base font-bold text-brand-navy">Analysis History</h2>
              </div>
              <Button size="sm" variant="outline" onClick={() => refetchHistory()}>Refresh</Button>
            </div>

            {isHistoryLoading ? (
              <p className="text-xs text-brand-indigo">Loading...</p>
            ) : (historyRes?.data ?? []).length === 0 ? (
              <p className="text-xs text-brand-indigo">No sensitivity analyses recorded yet.</p>
            ) : (
              <div className="overflow-x-auto rounded-xl border border-brand-mist/50">
                <table className="w-full border-collapse text-left text-xs">
                  <thead>
                    <tr className="border-b border-brand-mist/50 bg-brand-canvas/70 text-brand-navy">
                      <th className="px-4 py-2 font-semibold">Name</th>
                      <th className="px-4 py-2 font-semibold">Algorithm</th>
                      <th className="px-4 py-2 font-semibold">Type</th>
                      <th className="px-4 py-2 font-semibold">Status</th>
                      <th className="px-4 py-2 text-right font-semibold">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-brand-mist/30 bg-white">
                    {(historyRes?.data ?? []).map((item) => (
                      <tr key={item.analysis_id}>
                        <td className="px-4 py-2">
                          <p className="font-semibold text-brand-navy">{item.name}</p>
                          <p className="font-mono text-[11px] text-brand-indigo">{item.analysis_id}</p>
                        </td>
                        <td className="px-4 py-2 font-mono font-bold text-brand-navy">{item.algorithm ?? "IP_DCA"}</td>
                        <td className="px-4 py-2 font-mono">{item.analysis_type}</td>
                        <td className="px-4 py-2"><StatusBadge status={item.status} /></td>
                        <td className="px-4 py-2 text-right">
                          <Button size="sm" variant={activeAnalysisId === item.analysis_id ? "primary" : "outline"} onClick={() => setActiveAnalysisId(item.analysis_id)}>
                            View
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}
