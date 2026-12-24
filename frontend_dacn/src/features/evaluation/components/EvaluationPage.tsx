"use client";

import React, { useEffect } from "react";
import Link from "next/link";
import { Activity, Award, Calculator, CheckCircle2, Layers, Sparkles } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { ErrorAlert } from "@/components/common/ErrorAlert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { formatNumber } from "@/lib/utils";
import { useWorkspaceStore } from "@/stores/useWorkspaceStore";
import { useExperimentList, useExperimentResults } from "@/features/experiments/hooks/useExperiments";
import { useExperimentEvaluations, useRunEvaluation } from "../hooks/useEvaluation";
import { ExperimentComparisonPanel } from "./ExperimentComparisonPanel";

const ALL_METRICS = [
  "SILHOUETTE",
  "DAVIES_BOULDIN",
  "ARI",
  "ACCURACY",
  "PRECISION",
  "RECALL",
  "F1",
  "MSSC",
  "NOISE_POINTS",
];

export function EvaluationPage() {
  const { activeDatasetId, activeExperimentId, setActiveExperimentId } = useWorkspaceStore();

  const { data: experimentsRes } = useExperimentList({
    page: 1,
    page_size: 50,
    dataset_id: activeDatasetId || undefined,
  });

  const completedExperiments = (experimentsRes?.data ?? []).filter((e) => e.status === "COMPLETED");

  useEffect(() => {
    if (!activeExperimentId && completedExperiments.length > 0) {
      setActiveExperimentId(completedExperiments[0].experiment_id);
    }
  }, [activeExperimentId, completedExperiments, setActiveExperimentId]);

  const { data: expResults } = useExperimentResults(activeExperimentId, Boolean(activeExperimentId));
  const { data: evalMetrics, isLoading: evalLoading } = useExperimentEvaluations(activeExperimentId);
  const runEvalMutation = useRunEvaluation(activeExperimentId ?? "");

  const metrics = evalMetrics?.metrics ?? {};
  const silhouette = metrics.silhouette_score ?? evalMetrics?.silhouette_score ?? null;
  const daviesBouldin = metrics.davies_bouldin_index ?? evalMetrics?.davies_bouldin_index ?? null;
  const msscVal = metrics.mssc ?? evalMetrics?.mssc ?? expResults?.mssc ?? expResults?.inertia ?? null;
  const noisePoints = metrics.noise_points ?? expResults?.noise_points ?? 0;
  const ariVal = metrics.ari_score ?? evalMetrics?.ari ?? null;
  const accVal = metrics.accuracy_percent ?? null;
  const precVal = metrics.precision_macro_percent ?? null;
  const recVal = metrics.recall_macro_percent ?? null;
  const f1Val = metrics.f1_macro_percent ?? null;

  return (
    <div className="space-y-8">
      <PageHeader
        title="Clustering Quality Evaluation"
        description="Compute internal indices (Silhouette, Davies-Bouldin, MSSC) and Hungarian-aligned supervised metrics (Accuracy, Precision, Recall, F1, ARI)."
        badge="Evaluation Metrics"
      />

      <Card>
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-canvas text-brand-navy">
              <Layers className="h-5 w-5" />
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-brand-indigo">
                Evaluated Experiment
              </p>
              <p className="text-sm font-bold text-brand-navy">
                {activeExperimentId ?? "Select a completed experiment"}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <select
              value={activeExperimentId ?? ""}
              onChange={(e) => setActiveExperimentId(e.target.value || null)}
              className="h-10 min-w-[260px] rounded-lg border border-brand-mist bg-white px-3 text-xs font-medium text-brand-navy"
            >
              <option value="">-- Choose Completed Experiment --</option>
              {completedExperiments.map((exp) => (
                <option key={exp.experiment_id} value={exp.experiment_id}>
                  {exp.name} [{exp.algorithm_code}] ({exp.experiment_id})
                </option>
              ))}
            </select>

            {activeExperimentId && (
              <Button
                size="sm"
                disabled={runEvalMutation.isPending}
                onClick={() =>
                  runEvalMutation.mutate({
                    metrics: ALL_METRICS,
                    sample_size: 2000,
                    random_state: 42,
                  })
                }
              >
                <Calculator className="h-4 w-4" />
                <span>{runEvalMutation.isPending ? "Computing..." : "Compute / Refresh Metrics"}</span>
              </Button>
            )}
          </div>
        </div>
      </Card>

      {!activeExperimentId ? (
        <Card>
          <div className="py-12 text-center">
            <Activity className="mx-auto h-8 w-8 text-brand-indigo" />
            <p className="mt-3 text-sm font-semibold text-brand-navy">No Completed Experiment Selected</p>
            <p className="mt-1 text-xs text-brand-indigo">
              Run an experiment on the{" "}
              <Link href="/experiments" className="font-semibold text-brand-navy underline">
                Experiments page
              </Link>
              .
            </p>
          </div>
        </Card>
      ) : (
        <>
          {runEvalMutation.error && (
            <ErrorAlert error={runEvalMutation.error} title="Evaluation Computation Failed" />
          )}

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card className="space-y-1.5">
              <div className="flex items-center justify-between text-xs text-brand-indigo">
                <span>Silhouette Score</span>
                <Sparkles className="h-4 w-4 text-emerald-600" />
              </div>
              <p className="font-mono text-2xl font-bold text-brand-navy">
                {evalLoading ? "..." : formatNumber(silhouette, 4)}
              </p>
              <p className="text-[11px] text-brand-navy/70">Higher = better cohesion & separation</p>
            </Card>

            <Card className="space-y-1.5">
              <div className="flex items-center justify-between text-xs text-brand-indigo">
                <span>Davies-Bouldin Index</span>
                <Activity className="h-4 w-4 text-brand-indigo" />
              </div>
              <p className="font-mono text-2xl font-bold text-brand-navy">
                {evalLoading ? "..." : formatNumber(daviesBouldin, 4)}
              </p>
              <p className="text-[11px] text-brand-navy/70">Lower = better separation</p>
            </Card>

            <Card className="space-y-1.5">
              <div className="flex items-center justify-between text-xs text-brand-indigo">
                <span>MSSC / Inertia</span>
                <CheckCircle2 className="h-4 w-4 text-brand-navy" />
              </div>
              <p className="font-mono text-2xl font-bold text-brand-navy">
                {formatNumber(msscVal, 4)}
              </p>
              <p className="text-[11px] text-brand-navy/70">Within-cluster sum of squares</p>
            </Card>

            <Card className="space-y-1.5">
              <div className="flex items-center justify-between text-xs text-brand-indigo">
                <span>Noise Points</span>
                <Award className="h-4 w-4 text-brand-navy" />
              </div>
              <p className="font-mono text-2xl font-bold text-brand-navy">
                {noisePoints ?? 0}
              </p>
              <p className="text-[11px] text-brand-navy/70">Points labeled -1 (MW-K-Means)</p>
            </Card>
          </div>

          {(ariVal !== null || accVal !== null || f1Val !== null) && (
            <Card className="border-emerald-200 bg-emerald-50/50">
              <div className="mb-3">
                <span className="text-xs font-bold uppercase tracking-wider text-emerald-800">
                  Ground-Truth Aligned Metrics (Hungarian Assignment)
                </span>
              </div>
              <div className="grid grid-cols-2 gap-4 sm:grid-cols-5">
                <div>
                  <span className="text-[11px] text-emerald-700">ARI</span>
                  <p className="font-mono text-lg font-bold text-emerald-950">{formatNumber(ariVal, 4)}</p>
                </div>
                <div>
                  <span className="text-[11px] text-emerald-700">Accuracy %</span>
                  <p className="font-mono text-lg font-bold text-emerald-950">{formatNumber(accVal, 2)}</p>
                </div>
                <div>
                  <span className="text-[11px] text-emerald-700">Macro Precision %</span>
                  <p className="font-mono text-lg font-bold text-emerald-950">{formatNumber(precVal, 2)}</p>
                </div>
                <div>
                  <span className="text-[11px] text-emerald-700">Macro Recall %</span>
                  <p className="font-mono text-lg font-bold text-emerald-950">{formatNumber(recVal, 2)}</p>
                </div>
                <div>
                  <span className="text-[11px] text-emerald-700">Macro F1 %</span>
                  <p className="font-mono text-lg font-bold text-emerald-950">{formatNumber(f1Val, 2)}</p>
                </div>
              </div>
            </Card>
          )}

          <ExperimentComparisonPanel completedExperiments={completedExperiments} />
        </>
      )}
    </div>
  );
}
