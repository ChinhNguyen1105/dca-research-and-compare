"use client";

import React, { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { ArrowRight, CheckCircle, Play, PlayCircle } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { ErrorAlert } from "@/components/common/ErrorAlert";
import { TaskProgressBar } from "@/components/common/TaskProgressBar";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { formatNumber } from "@/lib/utils";
import { useWorkspaceStore } from "@/stores/useWorkspaceStore";
import { useDatasetList } from "@/features/datasets/hooks/useDatasets";
import {
  useCancelExperiment,
  useCreateExperiment,
  useExperimentList,
  useExperimentProgressPolling,
} from "../hooks/useExperiments";
import {
  CreateExperimentFormValues,
  createExperimentSchema,
} from "../schemas/experiment.schema";
import { CoreAlgorithmCode, ExperimentParameters } from "../types/experiment.types";
import { ExperimentResultsPanel } from "./ExperimentResultsPanel";

const ALGO_OPTIONS: Array<{ code: CoreAlgorithmCode; label: string }> = [
  { code: "IP_DCA", label: "IP-DCA" },
  { code: "KMEANS", label: "Classic K-Means" },
  { code: "MW_KMEANS", label: "MW-K-Means" },
  { code: "GK_RDCA", label: "GK-RDCA" },
];

export function ExperimentsPage() {
  const {
    activeDatasetId,
    setActiveDatasetId,
    activePreprocessingRunId,
    setActivePreprocessingRunId,
    activeExperimentId,
    selectedOptimalK,
    setActiveExperimentId,
  } = useWorkspaceStore();

  const { data: datasetListRes } = useDatasetList({ page: 1, page_size: 50 });
  const datasets = datasetListRes?.data ?? [];

  const {
    data: experimentsRes,
    isLoading: isListLoading,
    error: listError,
    refetch: refetchExperiments,
  } = useExperimentList({
    page: 1,
    page_size: 20,
    dataset_id: activeDatasetId || undefined,
  });

  const experiments = experimentsRes?.data ?? [];

  const createMutation = useCreateExperiment();
  const cancelMutation = useCancelExperiment(activeExperimentId ?? "");
  const { data: progressData } = useExperimentProgressPolling(activeExperimentId);

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors },
  } = useForm<CreateExperimentFormValues>({
    resolver: zodResolver(createExperimentSchema),
    defaultValues: {
      name: "IP-DCA Experiment",
      dataset_id: activeDatasetId ?? "",
      preprocessing_run_id: activePreprocessingRunId ?? "",
      algorithm_code: "IP_DCA",
      n_clusters: selectedOptimalK ?? 3,
      max_iter: 300,
      n_init: 10,
      random_state: 42,
      t: 10.0,
      tol: 1e-6,
      beta: 0.05,
      theta: 0.5,
      remove_noise: false,
      sigma: 1.0,
      rho: null,
      tau: 0.1,
    },
  });

  const selectedAlgorithm = watch("algorithm_code");

  useEffect(() => {
    if (selectedOptimalK && selectedOptimalK >= 2) {
      setValue("n_clusters", selectedOptimalK);
    }
  }, [selectedOptimalK, setValue]);

  useEffect(() => {
    if (activeDatasetId) setValue("dataset_id", activeDatasetId);
  }, [activeDatasetId, setValue]);

  useEffect(() => {
    if (activePreprocessingRunId) {
      setValue("preprocessing_run_id", activePreprocessingRunId);
    }
  }, [activePreprocessingRunId, setValue]);

  const onSubmit = async (values: CreateExperimentFormValues) => {
    setActiveDatasetId(values.dataset_id);
    let parameters: ExperimentParameters = {
      max_iter: values.max_iter,
      n_init: values.n_init,
    };
    if (values.algorithm_code === "IP_DCA") {
      parameters = { ...parameters, t: values.t, tol: values.tol };
    } else if (values.algorithm_code === "MW_KMEANS") {
      parameters = {
        ...parameters,
        beta: values.beta,
        theta: values.theta,
        tol: values.tol,
        remove_noise: values.remove_noise,
      };
    } else if (values.algorithm_code === "GK_RDCA") {
      parameters = {
        ...parameters,
        sigma: values.sigma,
        rho: values.rho ?? null,
        tau: values.tau,
        tol: values.tol,
      };
    }

    const created = await createMutation.mutateAsync({
      name: values.name.trim(),
      dataset_id: values.dataset_id,
      preprocessing_run_id: values.preprocessing_run_id?.trim() || null,
      algorithm_code: values.algorithm_code,
      n_clusters: values.n_clusters,
      random_state: values.random_state,
      parameters,
    });
    setActiveExperimentId(created.experiment_id);
  };

  const selectedExperiment = experiments.find((e) => e.experiment_id === activeExperimentId);
  const currentStatus = progressData?.status ?? selectedExperiment?.status ?? "PENDING";
  const isCompleted = currentStatus === "COMPLETED";

  return (
    <div className="space-y-8">
      <PageHeader
        title="Algorithm Experiments"
        description="Execute IP-DCA, Classic K-Means, MW-K-Means, and GK-RDCA with full solver diagnostics, convergence history, and feature weights."
        badge="4 Core Models"
        actions={
          isCompleted ? (
            <Link
              href="/evaluation"
              className="inline-flex h-10 items-center gap-2 rounded-lg bg-brand-navy px-4 text-sm font-medium text-white shadow-sm hover:bg-brand-navy/90"
            >
              <span>Evaluate Quality</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
          ) : undefined
        }
      />

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <div className="mb-4 flex items-center gap-2">
            <PlayCircle className="h-5 w-5 text-brand-indigo" />
            <h2 className="text-base font-bold text-brand-navy">New Experiment</h2>
          </div>

          {createMutation.error && (
            <div className="mb-4">
              <ErrorAlert error={createMutation.error} title="Failed to Start Experiment" />
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div>
              <label className="mb-1 block text-xs font-semibold text-brand-navy">Algorithm</label>
              <select
                {...register("algorithm_code")}
                onChange={(e) => {
                  const code = e.target.value as CoreAlgorithmCode;
                  setValue("algorithm_code", code);
                  setValue("name", `${code} Experiment`);
                  if (code === "IP_DCA") {
                    setValue("max_iter", 1000);
                    setValue("tol", 1e-6);
                  } else {
                    setValue("max_iter", 300);
                    setValue("tol", 1e-5);
                  }
                }}
                className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 text-xs font-semibold text-brand-navy"
              >
                {ALGO_OPTIONS.map((opt) => (
                  <option key={opt.code} value={opt.code}>
                    {opt.label} ({opt.code})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-brand-navy">Experiment Name</label>
              <input
                type="text"
                {...register("name")}
                className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 text-xs text-brand-navy"
              />
              {errors.name && <p className="mt-1 text-xs text-rose-600">{errors.name.message}</p>}
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-brand-navy">Dataset</label>
              <select
                {...register("dataset_id")}
                onChange={(e) => {
                  setValue("dataset_id", e.target.value);
                  setActiveDatasetId(e.target.value || null);
                }}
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
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-semibold text-brand-navy">Preprocessing Run ID</label>
                <button
                  type="button"
                  onClick={() => {
                    setValue("preprocessing_run_id", "");
                    setActivePreprocessingRunId(null);
                  }}
                  className="text-[11px] font-medium text-brand-indigo underline"
                >
                  Clear
                </button>
              </div>
              <input
                type="text"
                placeholder="Optional (leave empty for raw)"
                {...register("preprocessing_run_id")}
                className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs text-brand-navy"
              />
            </div>

            <div className="grid grid-cols-2 gap-3 pt-1">
              <div>
                <label className="mb-1 block text-xs font-semibold text-brand-navy">Clusters (K)</label>
                <input type="number" {...register("n_clusters", { valueAsNumber: true })} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-brand-navy">n_init</label>
                <input type="number" {...register("n_init", { valueAsNumber: true })} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-brand-navy">max_iter</label>
                <input type="number" {...register("max_iter", { valueAsNumber: true })} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-brand-navy">Seed</label>
                <input type="number" {...register("random_state", { valueAsNumber: true })} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
              </div>

              {selectedAlgorithm === "IP_DCA" && (
                <>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-brand-navy">Penalty (t)</label>
                    <input type="number" step="any" {...register("t", { valueAsNumber: true })} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-brand-navy">tol</label>
                    <input type="number" step="any" {...register("tol", { valueAsNumber: true })} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
                  </div>
                </>
              )}

              {selectedAlgorithm === "MW_KMEANS" && (
                <>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-brand-navy">beta (0-1)</label>
                    <input type="number" step="0.01" {...register("beta", { valueAsNumber: true })} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-brand-navy">theta (&gt;0)</label>
                    <input type="number" step="0.05" {...register("theta", { valueAsNumber: true })} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-brand-navy">tol</label>
                    <input type="number" step="any" {...register("tol", { valueAsNumber: true })} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
                  </div>
                  <label className="flex items-center gap-2 pt-5 text-xs font-semibold text-brand-navy">
                    <input type="checkbox" {...register("remove_noise")} className="h-4 w-4 rounded border-brand-mist" />
                    <span>remove_noise</span>
                  </label>
                </>
              )}

              {selectedAlgorithm === "GK_RDCA" && (
                <>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-brand-navy">sigma (&gt;0)</label>
                    <input type="number" step="0.1" {...register("sigma", { valueAsNumber: true })} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-brand-navy">tau (&gt;0)</label>
                    <input type="number" step="0.05" {...register("tau", { valueAsNumber: true })} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-brand-navy">tol</label>
                    <input type="number" step="any" {...register("tol", { valueAsNumber: true })} className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs" />
                  </div>
                </>
              )}
            </div>

            <Button type="submit" className="w-full" disabled={createMutation.isPending}>
              <Play className="h-4 w-4" />
              <span>{createMutation.isPending ? "Submitting..." : `Run ${selectedAlgorithm}`}</span>
            </Button>
          </form>
        </Card>

        <div className="space-y-6 lg:col-span-2">
          {activeExperimentId && (
            <Card className="space-y-6 border-brand-indigo/40">
              <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
                <div>
                  <span className="text-[11px] font-semibold uppercase tracking-wider text-brand-indigo">
                    Active Experiment Monitor
                  </span>
                  <h2 className="text-base font-bold text-brand-navy">
                    {selectedExperiment?.name ?? activeExperimentId}
                  </h2>
                </div>
                <span className="font-mono text-xs text-brand-indigo">
                  {selectedExperiment?.algorithm_code ?? ""} • {activeExperimentId}
                </span>
              </div>

              <TaskProgressBar
                status={currentStatus}
                progress={progressData?.progress ?? (isCompleted ? 100 : null)}
                message={progressData?.message || progressData?.error_message || undefined}
                onCancel={() => cancelMutation.mutate()}
                isCancelling={cancelMutation.isPending}
              />

              {cancelMutation.error && <ErrorAlert error={cancelMutation.error} title="Cancellation Failed" />}

              <ExperimentResultsPanel experimentId={activeExperimentId} isCompleted={isCompleted} />
            </Card>
          )}

          <Card>
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h2 className="text-base font-bold text-brand-navy">Experiment History</h2>
                <p className="text-xs text-brand-indigo">Inspect any run across all 4 core models.</p>
              </div>
              <Button size="sm" variant="outline" onClick={() => refetchExperiments()}>
                Refresh
              </Button>
            </div>

            {listError && (
              <div className="mb-4">
                <ErrorAlert error={listError} title="Failed to Load Experiments" />
              </div>
            )}

            <div className="overflow-x-auto rounded-xl border border-brand-mist/50">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-brand-mist/50 bg-brand-canvas/70 text-brand-navy">
                    <th className="px-4 py-2.5 font-semibold">Experiment</th>
                    <th className="px-4 py-2.5 font-semibold">Algorithm</th>
                    <th className="px-4 py-2.5 font-semibold">K / Runtime</th>
                    <th className="px-4 py-2.5 font-semibold">Status</th>
                    <th className="px-4 py-2.5 text-right font-semibold">Select</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-brand-mist/30 bg-white">
                  {isListLoading ? (
                    <tr>
                      <td colSpan={5} className="px-4 py-8 text-center text-brand-indigo">
                        Loading experiments...
                      </td>
                    </tr>
                  ) : experiments.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-4 py-8 text-center text-brand-indigo">
                        No experiments recorded yet.
                      </td>
                    </tr>
                  ) : (
                    experiments.map((exp) => {
                      const isSelected = activeExperimentId === exp.experiment_id;
                      return (
                        <tr
                          key={exp.experiment_id}
                          onClick={() => setActiveExperimentId(exp.experiment_id)}
                          className={`cursor-pointer transition-colors ${
                            isSelected ? "bg-brand-mist/20" : "hover:bg-brand-canvas/40"
                          }`}
                        >
                          <td className="px-4 py-3">
                            <p className="font-semibold text-brand-navy">{exp.name}</p>
                            <p className="font-mono text-[11px] text-brand-indigo">
                              {exp.experiment_id} • {exp.dataset_id}
                            </p>
                          </td>
                          <td className="px-4 py-3 font-mono font-bold text-brand-navy">
                            {exp.algorithm_code}
                          </td>
                          <td className="px-4 py-3 font-mono text-brand-navy/85">
                            K={String(exp.configuration?.n_clusters ?? "—")} •{" "}
                            {exp.runtime_seconds != null ? `${formatNumber(exp.runtime_seconds, 3)}s` : "—"}
                          </td>
                          <td className="px-4 py-3">
                            <StatusBadge status={exp.status} />
                          </td>
                          <td className="px-4 py-3 text-right">
                            <Button
                              size="sm"
                              variant={isSelected ? "primary" : "outline"}
                              onClick={(e) => {
                                e.stopPropagation();
                                setActiveExperimentId(exp.experiment_id);
                              }}
                            >
                              {isSelected ? (
                                <>
                                  <CheckCircle className="h-3.5 w-3.5" />
                                  <span>Active</span>
                                </>
                              ) : (
                                <span>Inspect</span>
                              )}
                            </Button>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
