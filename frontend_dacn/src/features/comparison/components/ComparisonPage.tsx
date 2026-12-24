"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  BarChart3,
  CheckSquare,
  Download,
  History,
  Play,
  Square,
  StopCircle,
  Trophy,
  Zap,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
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
import { ENDPOINTS } from "@/lib/api/endpoints";
import { formatNumber } from "@/lib/utils";
import { useTaskPolling } from "@/hooks/useTaskPolling";
import { useWorkspaceStore } from "@/stores/useWorkspaceStore";
import { useDatasetList } from "@/features/datasets/hooks/useDatasets";
import { usePreprocessingRuns } from "@/features/preprocessing/hooks/usePreprocessing";
import { comparisonApi } from "../api/comparison.api";
import {
  useCancelComparison,
  useComparisonList,
  useComparisonResults,
  useCreateComparison,
  useRunBenchmarkSuite,
  useSupportedAlgorithms,
} from "../hooks/useComparison";
import { BenchmarkSuiteResponse, ComparisonResultRow } from "../types/comparison.types";

const METRIC_OPTIONS = [
  { code: "SILHOUETTE", label: "Silhouette (↑)" },
  { code: "DAVIES_BOULDIN", label: "Davies-Bouldin (↓)" },
  { code: "ARI", label: "ARI (↑)" },
  { code: "ACCURACY", label: "Accuracy % (↑)" },
  { code: "PRECISION", label: "Precision % (↑)" },
  { code: "RECALL", label: "Recall % (↑)" },
  { code: "F1", label: "Macro F1 % (↑)" },
  { code: "MSSC", label: "MSSC / Inertia (↓)" },
  { code: "NOISE_POINTS", label: "Noise Points" },
];

export function ComparisonPage() {
  const queryClient = useQueryClient();
  const {
    activeDatasetId,
    setActiveDatasetId,
    activePreprocessingRunId,
    setActivePreprocessingRunId,
    selectedOptimalK,
  } = useWorkspaceStore();

  const [name, setName] = useState("4-Model Core Benchmark");
  const [nClusters, setNClusters] = useState<number>(selectedOptimalK ?? 3);
  const [tParam, setTParam] = useState<number>(10.0);
  const [tolParam, setTolParam] = useState<number>(1e-6);
  const [nInitParam, setNInitParam] = useState<number>(10);
  const [maxIterParam, setMaxIterParam] = useState<number>(300);
  const [betaParam, setBetaParam] = useState<number>(0.05);
  const [thetaParam, setThetaParam] = useState<number>(0.5);
  const [removeNoise, setRemoveNoise] = useState<boolean>(false);
  const [sigmaParam, setSigmaParam] = useState<number>(1.0);
  const [tauParam, setTauParam] = useState<number>(0.1);

  const [suiteDataset, setSuiteDataset] = useState<"iris" | "wine" | "cancer" | "yeast" | "all">("iris");
  const [suiteResult, setSuiteResult] = useState<BenchmarkSuiteResponse | null>(null);

  const [selectedAlgos, setSelectedAlgos] = useState<string[]>([]);
  const [selectedMetrics, setSelectedMetrics] = useState<string[]>([
    "SILHOUETTE",
    "DAVIES_BOULDIN",
    "ARI",
    "ACCURACY",
    "PRECISION",
    "RECALL",
    "F1",
    "MSSC",
    "NOISE_POINTS",
  ]);
  const [activeComparisonId, setActiveComparisonId] = useState<string | null>(null);

  const { data: datasetListRes } = useDatasetList({ page: 1, page_size: 50 });
  const { data: preprocessingRuns = [] } = usePreprocessingRuns(activeDatasetId ?? "");
  const datasets = datasetListRes?.data ?? [];

  useEffect(() => {
    if (!activeDatasetId) return;
    const completedRuns = preprocessingRuns.filter((r) => r.status === "COMPLETED");
    if (
      completedRuns.length > 0 &&
      (!activePreprocessingRunId || !completedRuns.some((r) => r.run_id === activePreprocessingRunId))
    ) {
      setActivePreprocessingRunId(completedRuns[0].run_id);
    }
  }, [activeDatasetId, preprocessingRuns, activePreprocessingRunId, setActivePreprocessingRunId]);

  const { data: supportedAlgorithms = [] } = useSupportedAlgorithms();
  const benchmarkSuiteMutation = useRunBenchmarkSuite();

  useEffect(() => {
    if (supportedAlgorithms.length > 0 && selectedAlgos.length === 0) {
      setSelectedAlgos(supportedAlgorithms.filter((a) => a.supported !== false).map((a) => a.algorithm_code));
    }
  }, [supportedAlgorithms, selectedAlgos.length]);

  const { data: historyRes, isLoading: isHistoryLoading, refetch: refetchHistory } = useComparisonList({
    page: 1,
    page_size: 15,
    dataset_id: activeDatasetId || undefined,
  });

  const createMutation = useCreateComparison();
  const cancelMutation = useCancelComparison();

  const { data: progressData } = useTaskPolling({
    queryKey: queryKeys.comparison.progress(activeComparisonId ?? ""),
    fetcher: () => comparisonApi.getProgress(activeComparisonId!),
    enabled: Boolean(activeComparisonId),
    intervalMs: 1500,
    onComplete: () => {
      if (activeComparisonId) {
        queryClient.invalidateQueries({ queryKey: queryKeys.comparison.results(activeComparisonId) });
        refetchHistory();
      }
    },
  });

  const selectedHistoryItem = historyRes?.data?.find((c) => c.comparison_id === activeComparisonId);
  const effectiveStatus = progressData?.status ?? selectedHistoryItem?.status ?? "PENDING";
  const isCompleted = effectiveStatus === "COMPLETED";
  const isRunning = effectiveStatus === "PENDING" || effectiveStatus === "QUEUED" || effectiveStatus === "RUNNING";

  const { data: resultsData, isLoading: isResultsLoading } = useComparisonResults(activeComparisonId ?? "", isCompleted);

  const toggleAlgo = (code: string) => {
    setSelectedAlgos((prev) => (prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code]));
  };

  const toggleMetric = (code: string) => {
    setSelectedMetrics((prev) => (prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code]));
  };

  const handleRunSuite = async () => {
    const res = await benchmarkSuiteMutation.mutateAsync({
      dataset: suiteDataset,
      beta: betaParam,
      theta: thetaParam,
      n_init: nInitParam,
      max_iter: maxIterParam,
      dca_t: tParam,
      gk_sigma: sigmaParam,
      gk_tau: tauParam,
      tol: tolParam,
      random_state: 42,
    });
    setSuiteResult(res);
  };

  const handleRunComparison = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeDatasetId || selectedAlgos.length < 2) return;

    const algorithmsPayload = selectedAlgos.map((code) => {
      if (code === "IP_DCA") {
        return {
          algorithm_code: code,
          parameters: {
            n_clusters: nClusters,
            t: tParam,
            tol: tolParam,
            n_init: nInitParam,
            max_iter: maxIterParam,
            random_state: 42,
          },
        };
      }
      if (code === "MW_KMEANS") {
        return {
          algorithm_code: code,
          parameters: {
            n_clusters: nClusters,
            beta: betaParam,
            theta: thetaParam,
            remove_noise: removeNoise,
            tol: tolParam,
            n_init: nInitParam,
            max_iter: maxIterParam,
            random_state: 42,
          },
        };
      }
      if (code === "GK_RDCA") {
        return {
          algorithm_code: code,
          parameters: {
            n_clusters: nClusters,
            sigma: sigmaParam,
            tau: tauParam,
            tol: tolParam,
            n_init: nInitParam,
            max_iter: maxIterParam,
            random_state: 42,
          },
        };
      }
      return {
        algorithm_code: code,
        parameters: {
          n_clusters: nClusters,
          n_init: nInitParam,
          max_iter: maxIterParam,
          random_state: 42,
        },
      };
    });

    const created = await createMutation.mutateAsync({
      name: name.trim() || `Comparison K=${nClusters}`,
      dataset_id: activeDatasetId,
      preprocessing_run_id:
        activePreprocessingRunId ||
        preprocessingRuns.find((r) => r.status === "COMPLETED")?.run_id ||
        null,
      algorithms: algorithmsPayload,
      evaluation_metrics: selectedMetrics,
    });
    setActiveComparisonId(created.comparison_id);
  };

  const normalizedRows = useMemo(() => {
    const raw = resultsData?.results ?? [];
    return raw.map((row: ComparisonResultRow) => ({
      algorithm_code: row.algorithm_code,
      clusters_found: row.clusters_found ?? null,
      silhouette: row.silhouette_score ?? null,
      davies_bouldin: row.davies_bouldin_index ?? null,
      ari: row.ari_score ?? row.ari ?? null,
      accuracy: row.accuracy_percent ?? null,
      precision: row.precision_macro_percent ?? null,
      recall: row.recall_macro_percent ?? null,
      f1: row.f1_macro_percent ?? null,
      mssc: row.mssc ?? null,
      noise_points: row.noise_points ?? 0,
      iterations: row.iterations ?? null,
      runtime_seconds: row.runtime_seconds ?? null,
    }));
  }, [resultsData]);

  const bestSilhouetteAlgo = useMemo(() => {
    const valid = normalizedRows.filter((r) => r.silhouette !== null);
    if (valid.length === 0) return null;
    return valid.reduce((best, cur) => ((cur.silhouette ?? -1) > (best.silhouette ?? -1) ? cur : best)).algorithm_code;
  }, [normalizedRows]);

  const historyList = historyRes?.data ?? [];
  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/ip-dca";

  return (
    <div className="space-y-8">
      <PageHeader
        title="Model Comparison & Benchmark Suite"
        description="Compare IP-DCA, K-Means, MW-K-Means, and GK-RDCA on uploaded datasets or execute the unified evaluate_all_models benchmark suite."
        badge="4 Core Models"
      />

      <Card className="space-y-4 border-brand-indigo/30">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Zap className="h-5 w-5 text-brand-indigo" />
            <div>
              <h2 className="text-sm font-bold text-brand-navy">Quick Benchmark Suite (evaluate_all_models.py)</h2>
              <p className="text-xs text-brand-indigo">
                Runs MW-K-Means, K-Means, IP-DCA, and GK-RDCA on built-in benchmarks and exports CSV + PNG chart.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <select
              value={suiteDataset}
              onChange={(e) => setSuiteDataset(e.target.value as typeof suiteDataset)}
              className="h-9 rounded-lg border border-brand-mist bg-white px-3 text-xs font-semibold text-brand-navy"
            >
              <option value="iris">Iris</option>
              <option value="wine">Wine</option>
              <option value="cancer">Breast Cancer</option>
              <option value="yeast">Yeast (OpenML 181)</option>
              <option value="all">All 4 Datasets</option>
            </select>
            <Button size="sm" disabled={benchmarkSuiteMutation.isPending} onClick={handleRunSuite}>
              <Play className="h-3.5 w-3.5" />
              <span>{benchmarkSuiteMutation.isPending ? "Running..." : "Run Suite"}</span>
            </Button>
          </div>
        </div>

        {benchmarkSuiteMutation.error && (
          <ErrorAlert error={benchmarkSuiteMutation.error} title="Benchmark Suite Failed" />
        )}

        {suiteResult && (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center gap-3 text-xs">
              <span className="font-mono text-brand-indigo">ID: {suiteResult.benchmark_id}</span>
              <a
                href={`${apiBase}${ENDPOINTS.COMPARISON.BENCHMARK_DOWNLOAD(suiteResult.benchmark_id, suiteResult.csv_file)}`}
                className="inline-flex items-center gap-1 font-semibold text-brand-navy underline"
              >
                <Download className="h-3.5 w-3.5" /> Download CSV
              </a>
              <a
                href={`${apiBase}${ENDPOINTS.COMPARISON.BENCHMARK_DOWNLOAD(suiteResult.benchmark_id, suiteResult.chart_file)}`}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 font-semibold text-brand-navy underline"
              >
                <Download className="h-3.5 w-3.5" /> View Chart PNG
              </a>
            </div>
            <div className="overflow-x-auto rounded-xl border border-brand-mist/50">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-brand-mist/50 bg-brand-canvas/70 text-brand-navy">
                    <th className="px-3 py-2 font-semibold">Dataset</th>
                    <th className="px-3 py-2 font-semibold">Model</th>
                    <th className="px-3 py-2 font-semibold">Silhouette</th>
                    <th className="px-3 py-2 font-semibold">Acc %</th>
                    <th className="px-3 py-2 font-semibold">Prec %</th>
                    <th className="px-3 py-2 font-semibold">Rec %</th>
                    <th className="px-3 py-2 font-semibold">F1 %</th>
                    <th className="px-3 py-2 font-semibold">Noise</th>
                    <th className="px-3 py-2 font-semibold">Iter</th>
                    <th className="px-3 py-2 font-semibold">Time (s)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-brand-mist/30 bg-white">
                  {suiteResult.results.map((r, i) => (
                    <tr key={`${r.dataset}-${r.model}-${i}`}>
                      <td className="px-3 py-2 font-mono">{r.dataset}</td>
                      <td className="px-3 py-2 font-mono font-bold text-brand-navy">{r.model}</td>
                      <td className="px-3 py-2 font-mono">{formatNumber(r.silhouette_score, 4)}</td>
                      <td className="px-3 py-2 font-mono">{formatNumber(r.accuracy_percent, 2)}</td>
                      <td className="px-3 py-2 font-mono">{formatNumber(r.precision_macro_percent, 2)}</td>
                      <td className="px-3 py-2 font-mono">{formatNumber(r.recall_macro_percent, 2)}</td>
                      <td className="px-3 py-2 font-mono">{formatNumber(r.f1_macro_percent, 2)}</td>
                      <td className="px-3 py-2 font-mono">{r.noise_points}</td>
                      <td className="px-3 py-2 font-mono">{r.iterations}</td>
                      <td className="px-3 py-2 font-mono text-brand-indigo">{formatNumber(r.runtime_seconds, 4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Card>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <div className="mb-4 flex items-center gap-2">
            <BarChart3 className="h-5 w-5 text-brand-indigo" />
            <h2 className="text-base font-bold text-brand-navy">Custom Dataset Comparison</h2>
          </div>

          {createMutation.error && (
            <div className="mb-4">
              <ErrorAlert error={createMutation.error} title="Failed to Create Comparison" />
            </div>
          )}

          <form onSubmit={handleRunComparison} className="space-y-4">
            <div>
              <label className="mb-1 block text-xs font-semibold text-brand-navy">Comparison Name</label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
                className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 text-xs text-brand-navy"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-brand-navy">Target Dataset</label>
              <select
                value={activeDatasetId ?? ""}
                onChange={(e) => setActiveDatasetId(e.target.value || null)}
                className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 text-xs text-brand-navy"
              >
                <option value="">-- Select Dataset --</option>
                {datasets.map((ds) => (
                  <option key={ds.dataset_id} value={ds.dataset_id}>
                    {ds.name} ({ds.dataset_id})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-brand-navy">Preprocessing Run</label>
              <select
                value={activePreprocessingRunId ?? ""}
                onChange={(e) => setActivePreprocessingRunId(e.target.value || null)}
                className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs text-brand-navy"
              >
                <option value="">None (Raw Dataset)</option>
                {preprocessingRuns.map((run) => (
                  <option key={run.run_id} value={run.run_id}>
                    {run.run_id} ({run.status})
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-3 gap-2">
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-brand-navy">K</label>
                <input type="number" min={2} max={50} value={nClusters} onChange={(e) => setNClusters(Number(e.target.value))} className="h-8 w-full rounded-lg border border-brand-mist bg-white px-2 font-mono text-xs" />
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-brand-navy">n_init</label>
                <input type="number" min={1} max={50} value={nInitParam} onChange={(e) => setNInitParam(Number(e.target.value))} className="h-8 w-full rounded-lg border border-brand-mist bg-white px-2 font-mono text-xs" />
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-brand-navy">max_iter</label>
                <input type="number" min={1} value={maxIterParam} onChange={(e) => setMaxIterParam(Number(e.target.value))} className="h-8 w-full rounded-lg border border-brand-mist bg-white px-2 font-mono text-xs" />
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-brand-navy">DCA t</label>
                <input type="number" step="any" value={tParam} onChange={(e) => setTParam(Number(e.target.value))} className="h-8 w-full rounded-lg border border-brand-mist bg-white px-2 font-mono text-xs" />
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-brand-navy">MW beta</label>
                <input type="number" step="0.01" value={betaParam} onChange={(e) => setBetaParam(Number(e.target.value))} className="h-8 w-full rounded-lg border border-brand-mist bg-white px-2 font-mono text-xs" />
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-brand-navy">MW theta</label>
                <input type="number" step="0.05" value={thetaParam} onChange={(e) => setThetaParam(Number(e.target.value))} className="h-8 w-full rounded-lg border border-brand-mist bg-white px-2 font-mono text-xs" />
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-brand-navy">GK sigma</label>
                <input type="number" step="0.1" value={sigmaParam} onChange={(e) => setSigmaParam(Number(e.target.value))} className="h-8 w-full rounded-lg border border-brand-mist bg-white px-2 font-mono text-xs" />
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-brand-navy">GK tau</label>
                <input type="number" step="0.05" value={tauParam} onChange={(e) => setTauParam(Number(e.target.value))} className="h-8 w-full rounded-lg border border-brand-mist bg-white px-2 font-mono text-xs" />
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-brand-navy">tol</label>
                <input type="number" step="any" value={tolParam} onChange={(e) => setTolParam(Number(e.target.value))} className="h-8 w-full rounded-lg border border-brand-mist bg-white px-2 font-mono text-xs" />
              </div>
            </div>

            <label className="flex items-center gap-2 text-xs font-medium text-brand-navy">
              <input type="checkbox" checked={removeNoise} onChange={(e) => setRemoveNoise(e.target.checked)} className="h-4 w-4 rounded border-brand-mist" />
              <span>MW-K-Means remove_noise</span>
            </label>

            <div className="space-y-1.5">
              <span className="block text-xs font-semibold text-brand-navy">Algorithms ({selectedAlgos.length})</span>
              <div className="space-y-1.5">
                {supportedAlgorithms.map((algo) => {
                  const checked = selectedAlgos.includes(algo.algorithm_code);
                  return (
                    <button
                      key={algo.algorithm_code}
                      type="button"
                      onClick={() => toggleAlgo(algo.algorithm_code)}
                      className={`flex w-full items-center justify-between rounded-lg border px-3 py-2 text-left text-xs ${
                        checked
                          ? "border-brand-navy bg-brand-canvas font-semibold text-brand-navy"
                          : "border-brand-mist/60 bg-white text-brand-navy/80"
                      }`}
                    >
                      <div className="flex items-center gap-2">
                        {checked ? <CheckSquare className="h-4 w-4" /> : <Square className="h-4 w-4 text-brand-mist" />}
                        <span>{algo.name}</span>
                      </div>
                      <span className="font-mono text-[10px] text-brand-indigo">{algo.algorithm_code}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="space-y-1.5">
              <span className="block text-xs font-semibold text-brand-navy">Metrics ({selectedMetrics.length})</span>
              <div className="flex flex-wrap gap-1.5">
                {METRIC_OPTIONS.map((m) => {
                  const active = selectedMetrics.includes(m.code);
                  return (
                    <button
                      key={m.code}
                      type="button"
                      onClick={() => toggleMetric(m.code)}
                      className={`rounded-lg border px-2 py-1 text-[11px] ${
                        active ? "border-brand-navy bg-brand-navy text-white" : "border-brand-mist bg-white text-brand-navy"
                      }`}
                    >
                      {m.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <Button
              type="submit"
              className="w-full"
              disabled={!activeDatasetId || selectedAlgos.length < 2 || selectedMetrics.length === 0 || createMutation.isPending}
            >
              <Play className="h-4 w-4" />
              <span>{createMutation.isPending ? "Starting..." : "Run Comparison"}</span>
            </Button>
          </form>
        </Card>

        <div className="space-y-6 lg:col-span-2">
          {activeComparisonId && (
            <Card className="space-y-6 border-brand-indigo/40">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <span className="text-xs font-medium text-brand-indigo">Comparison Results</span>
                  <h2 className="font-mono text-base font-bold text-brand-navy">{activeComparisonId}</h2>
                </div>
                {isRunning && (
                  <Button size="sm" variant="danger" disabled={cancelMutation.isPending} onClick={() => cancelMutation.mutate(activeComparisonId)}>
                    <StopCircle className="h-3.5 w-3.5" />
                    <span>Cancel</span>
                  </Button>
                )}
              </div>

              <TaskProgressBar status={effectiveStatus} progress={progressData?.progress ?? (isCompleted ? 100 : null)} />

              {isResultsLoading && <p className="text-xs text-brand-indigo">Fetching results...</p>}

              {isCompleted && normalizedRows.length > 0 && (
                <>
                  <div className="rounded-xl border border-brand-mist/50 bg-white p-4">
                    <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-brand-navy">
                      Quality Metrics Comparison (K = {nClusters})
                    </h3>
                    <div className="h-64 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={normalizedRows}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#A9B5DF" strokeOpacity={0.35} />
                          <XAxis dataKey="algorithm_code" tick={{ fill: "#2D336B", fontSize: 12 }} />
                          <YAxis tick={{ fill: "#2D336B", fontSize: 12 }} />
                          <Tooltip formatter={(val: unknown) => formatNumber(Number(val), 4)} />
                          <Legend />
                          <Bar dataKey="silhouette" name="Silhouette (↑)" fill="#2D336B" radius={[4, 4, 0, 0]} />
                          <Bar dataKey="davies_bouldin" name="Davies-Bouldin (↓)" fill="#7886C7" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>

                  <div className="overflow-x-auto rounded-xl border border-brand-mist/50">
                    <table className="w-full border-collapse text-left text-xs">
                      <thead>
                        <tr className="border-b border-brand-mist/50 bg-brand-canvas/70 text-brand-navy">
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
                        {normalizedRows.map((r) => {
                          const isWinner = bestSilhouetteAlgo === r.algorithm_code;
                          return (
                            <tr key={r.algorithm_code} className={isWinner ? "bg-emerald-50/40" : undefined}>
                              <td className="px-3 py-2 font-mono font-bold text-brand-navy">
                                {r.algorithm_code}
                                {isWinner && (
                                  <span className="ml-1.5 inline-flex items-center gap-0.5 rounded bg-emerald-100 px-1.5 py-0.5 text-[10px] text-emerald-800">
                                    <Trophy className="h-3 w-3" /> Best
                                  </span>
                                )}
                              </td>
                              <td className="px-3 py-2 font-mono">{formatNumber(r.silhouette, 4)}</td>
                              <td className="px-3 py-2 font-mono">{formatNumber(r.davies_bouldin, 4)}</td>
                              <td className="px-3 py-2 font-mono">{formatNumber(r.ari, 4)}</td>
                              <td className="px-3 py-2 font-mono">{formatNumber(r.accuracy, 2)}</td>
                              <td className="px-3 py-2 font-mono">{formatNumber(r.f1, 2)}</td>
                              <td className="px-3 py-2 font-mono">{formatNumber(r.mssc, 4)}</td>
                              <td className="px-3 py-2 font-mono">{r.noise_points}</td>
                              <td className="px-3 py-2 font-mono text-brand-indigo">{formatNumber(r.runtime_seconds, 3)}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
            </Card>
          )}

          <Card className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <History className="h-4 w-4 text-brand-indigo" />
                <h2 className="text-base font-bold text-brand-navy">Comparison History</h2>
              </div>
              <Button size="sm" variant="outline" onClick={() => refetchHistory()}>Refresh</Button>
            </div>

            {isHistoryLoading ? (
              <p className="text-xs text-brand-indigo">Loading history...</p>
            ) : historyList.length === 0 ? (
              <p className="text-xs text-brand-indigo">No comparison runs yet.</p>
            ) : (
              <div className="overflow-x-auto rounded-xl border border-brand-mist/50">
                <table className="w-full border-collapse text-left text-xs">
                  <thead>
                    <tr className="border-b border-brand-mist/50 bg-brand-canvas/70 text-brand-navy">
                      <th className="px-4 py-2 font-semibold">ID / Name</th>
                      <th className="px-4 py-2 font-semibold">Dataset</th>
                      <th className="px-4 py-2 font-semibold">Status</th>
                      <th className="px-4 py-2 text-right font-semibold">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-brand-mist/30 bg-white">
                    {historyList.map((item) => (
                      <tr key={item.comparison_id}>
                        <td className="px-4 py-2">
                          <p className="font-semibold text-brand-navy">{item.name}</p>
                          <p className="font-mono text-[11px] text-brand-indigo">{item.comparison_id}</p>
                        </td>
                        <td className="px-4 py-2 font-mono text-brand-indigo">{item.dataset_id}</td>
                        <td className="px-4 py-2"><StatusBadge status={item.status} /></td>
                        <td className="px-4 py-2 text-right">
                          <Button
                            size="sm"
                            variant={activeComparisonId === item.comparison_id ? "primary" : "outline"}
                            onClick={() => setActiveComparisonId(item.comparison_id)}
                          >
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
