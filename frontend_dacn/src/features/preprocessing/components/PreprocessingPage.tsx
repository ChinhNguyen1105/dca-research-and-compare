"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import {
  ArrowRight,
  CheckCircle2,
  Database,
  Play,
  Save,
  SlidersHorizontal,
  Trash2,
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { ErrorAlert } from "@/components/common/ErrorAlert";
import { TaskProgressBar } from "@/components/common/TaskProgressBar";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { useWorkspaceStore } from "@/stores/useWorkspaceStore";
import { useDatasetDetail, useDatasetList } from "@/features/datasets/hooks/useDatasets";
import {
  useCreatePreprocessingConfig,
  useDatasetFeatures,
  useDeletePreprocessingConfig,
  useExecutePreprocessingRun,
  usePreprocessingConfigs,
  usePreprocessingRunPolling,
} from "../hooks/usePreprocessing";
import {
  PreprocessingConfigFormValues,
  preprocessingConfigSchema,
} from "../schemas/preprocessing.schema";
import { PreprocessingConfig } from "../types/preprocessing.types";
import { PreprocessedPreviewPanel } from "./PreprocessedPreviewPanel";

const IDENTIFIER_HINTS = ["id", "uuid", "index", "rowid", "recordid"];

export function PreprocessingPage() {
  const {
    activeDatasetId,
    setActiveDatasetId,
    activePreprocessingRunId,
    setActivePreprocessingRunId,
  } = useWorkspaceStore();

  const [selectedConfigId, setSelectedConfigId] = useState<string | null>(null);
  const [savedBanner, setSavedBanner] = useState<string | null>(null);

  // Load Datasets for switcher
  const { data: datasetListRes } = useDatasetList({ page: 1, page_size: 50 });
  const datasets = datasetListRes?.data ?? [];

  const { data: dataset } = useDatasetDetail(activeDatasetId);
  const {
    data: features,
    isLoading: isFeaturesLoading,
    error: featuresError,
    refetch: refetchFeatures,
  } = useDatasetFeatures(activeDatasetId);

  const { data: savedConfigs, refetch: refetchConfigs } = usePreprocessingConfigs(activeDatasetId);

  const createConfigMutation = useCreatePreprocessingConfig(activeDatasetId ?? "");
  const deleteConfigMutation = useDeletePreprocessingConfig(activeDatasetId ?? "");
  const executeRunMutation = useExecutePreprocessingRun(activeDatasetId ?? "");

  const { data: runStatus } = usePreprocessingRunPolling(activePreprocessingRunId);

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    reset,
    formState: { errors },
  } = useForm<PreprocessingConfigFormValues>({
    resolver: zodResolver(preprocessingConfigSchema),
    defaultValues: {
      name: "Standard Tabular Preprocessing Pipeline",
      selected_features: [],
      excluded_features: [],
      numeric_missing: "median",
      categorical_missing: "most_frequent",
      outlier_method: "NONE",
      outlier_threshold: 1.5,
      outlier_action: "clip",
      encoding_method: "ONE_HOT",
      scaling_method: "MIN_MAX",
      range_min: 0,
      range_max: 1,
    },
  });

  const selectedFeatures = watch("selected_features");
  const outlierMethod = watch("outlier_method");
  const scalingMethod = watch("scaling_method");

  // Auto-select analytical features (excluding target_column & obvious identifier columns)
  useEffect(() => {
    if (!features || features.length === 0) return;

    const targetCol = dataset?.target_column?.toLowerCase();
    const recommendedSelected: string[] = [];
    const recommendedExcluded: string[] = [];

    for (const f of features) {
      const lower = f.name.toLowerCase();
      const isIdentifier =
        Boolean(f.is_identifier) ||
        IDENTIFIER_HINTS.some(
          (hint) => lower === hint || lower.endsWith("_id")
        );
      const isTarget =
        Boolean(f.is_target) || Boolean(targetCol && lower === targetCol);

      if (isIdentifier || isTarget) {
        recommendedExcluded.push(f.name);
      } else {
        recommendedSelected.push(f.name);
      }
    }

    setValue("selected_features", recommendedSelected);
    setValue("excluded_features", recommendedExcluded);
  }, [features, dataset?.target_column, setValue]);

  const toggleFeature = (featureName: string) => {
    if (!features) return;
    const isCurrentlySelected = selectedFeatures.includes(featureName);
    const nextSelected = isCurrentlySelected
      ? selectedFeatures.filter((f) => f !== featureName)
      : [...selectedFeatures, featureName];

    const nextExcluded = features
      .map((f) => f.name)
      .filter((name) => !nextSelected.includes(name));

    setValue("selected_features", nextSelected, { shouldValidate: true });
    setValue("excluded_features", nextExcluded);
  };

  const applySavedConfigToForm = (cfg: PreprocessingConfig) => {
    const cfgId = cfg.preprocessing_config_id ?? cfg.id ?? null;
    setSelectedConfigId(cfgId);

    const outlierParams = (cfg.outlier_strategy?.parameters ?? {}) as Record<string, unknown>;
    const resolvedEncoding =
      typeof cfg.categorical_encoding === "object" && cfg.categorical_encoding
        ? cfg.categorical_encoding.method
        : "ONE_HOT";
    const resolvedScaling =
      cfg.scaling?.method ??
      (cfg.normalization_method === "NONE" ? "NONE" : "MIN_MAX");
    const resolvedRange =
      cfg.scaling?.feature_range ??
      cfg.normalization_parameters?.feature_range ??
      [0, 1];
    reset({
      name: `${cfg.name} (Copy)`,
      selected_features: cfg.selected_features ?? [],
      excluded_features: cfg.excluded_features ?? [],
      numeric_missing: cfg.missing_value_strategy?.numeric ?? "median",
      categorical_missing: cfg.missing_value_strategy?.categorical ?? "most_frequent",
      outlier_method: cfg.outlier_strategy?.method === "IQR" ? "IQR" : "NONE",
      outlier_threshold: Number(
        outlierParams.factor ?? outlierParams.threshold ?? outlierParams.multiplier ?? 1.5
      ),
      outlier_action:
        (cfg.outlier_strategy?.action as "clip" | "remove") ??
        (outlierParams.action as "clip" | "remove") ??
        "clip",
      encoding_method: resolvedEncoding === "ONE_HOT" ? "ONE_HOT" : "ONE_HOT",
      scaling_method: resolvedScaling === "NONE" ? "NONE" : "MIN_MAX",
      range_min: resolvedRange[0] ?? 0,
      range_max: resolvedRange[1] ?? 1,
    });
  };

  const buildPayload = (values: PreprocessingConfigFormValues) => ({
    name: values.name.trim(),
    selected_features: values.selected_features,
    excluded_features: values.excluded_features,
    missing_value_strategy: {
      numeric: values.numeric_missing,
      categorical: values.categorical_missing,
    },
    outlier_strategy: {
      method: values.outlier_method,
      action: values.outlier_action,
      parameters:
        values.outlier_method === "NONE"
          ? {}
          : {
              factor: values.outlier_threshold,
            },
    },
    categorical_encoding: {
      method: values.encoding_method,
    },
    scaling: {
      method: values.scaling_method,
      ...(values.scaling_method === "MIN_MAX"
        ? { feature_range: [values.range_min, values.range_max] as [number, number] }
        : {}),
    },
  });

  const handleSaveOnly = async (values: PreprocessingConfigFormValues) => {
    if (!activeDatasetId) return;
    setSavedBanner(null);
    const created = await createConfigMutation.mutateAsync(buildPayload(values));
    setSelectedConfigId(created.preprocessing_config_id);
    setSavedBanner(`Configuration "${created.name}" (${created.preprocessing_config_id}) saved.`);
    refetchConfigs();
  };

  const handleSaveAndRun = async (values: PreprocessingConfigFormValues) => {
    if (!activeDatasetId) return;
    setSavedBanner(null);
    const created = await createConfigMutation.mutateAsync(buildPayload(values));
    setSelectedConfigId(created.preprocessing_config_id);
    const run = await executeRunMutation.mutateAsync(created.preprocessing_config_id);
    setActivePreprocessingRunId(run.preprocessing_run_id);
    refetchConfigs();
  };

  const handleRunExistingConfig = async (configId: string) => {
    if (!activeDatasetId) return;
    setSelectedConfigId(configId);
    const run = await executeRunMutation.mutateAsync(configId);
    setActivePreprocessingRunId(run.preprocessing_run_id);
  };

  const featureStats = useMemo(() => {
    const list = features ?? [];
    return {
      total: list.length,
      selected: selectedFeatures.length,
      numeric: list.filter((f) => f.is_numeric).length,
      categorical: list.filter((f) => !f.is_numeric).length,
    };
  }, [features, selectedFeatures]);

  return (
    <div className="space-y-8">
      <PageHeader
        title="Preprocessing & Feature Selection"
        description="Select analytical features, handle missing values & outliers, encode categories, and scale features for any tabular dataset."
        badge="Preprocessing"
        actions={
          runStatus?.status === "COMPLETED" ? (
            <Link
              href="/experiments"
              className="inline-flex h-10 items-center gap-2 rounded-lg bg-brand-navy px-4 text-sm font-medium text-white shadow-sm hover:bg-brand-navy/90"
            >
              <span>Proceed to IP-DCA</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
          ) : undefined
        }
      />

      {/* Dataset Context Bar */}
      <Card className="bg-white">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-canvas text-brand-navy">
              <Database className="h-5 w-5" />
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-brand-indigo">
                Target Dataset Context
              </p>
              <p className="text-sm font-bold text-brand-navy">
                {dataset ? `${dataset.name} (${dataset.dataset_id})` : "Select a Dataset to configure preprocessing"}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <select
              value={activeDatasetId ?? ""}
              onChange={(e) => {
                setActiveDatasetId(e.target.value || null);
                setSelectedConfigId(null);
              }}
              className="h-10 min-w-[240px] rounded-lg border border-brand-mist bg-white px-3 text-xs font-medium text-brand-navy focus:border-brand-indigo focus:outline-none"
            >
              <option value="">-- Choose Dataset --</option>
              {datasets.map((ds) => (
                <option key={ds.dataset_id} value={ds.dataset_id}>
                  {ds.name} ({ds.dataset_id}) — {ds.status}
                </option>
              ))}
            </select>
          </div>
        </div>
      </Card>

      {!activeDatasetId ? (
        <Card>
          <div className="py-12 text-center">
            <SlidersHorizontal className="mx-auto h-8 w-8 text-brand-indigo" />
            <p className="mt-3 text-sm font-semibold text-brand-navy">No Dataset Selected</p>
            <p className="mt-1 text-xs text-brand-indigo">
              Choose an uploaded dataset from the dropdown above or{" "}
              <Link href="/datasets" className="font-semibold text-brand-navy underline">
                go to Datasets
              </Link>{" "}
              to upload one first.
            </p>
          </div>
        </Card>
      ) : (
        <>
          {/* Errors & Success Notifications */}
          {featuresError && (
            <ErrorAlert
              error={featuresError}
              title="Failed to Inspect Dataset Features"
              onRetry={() => refetchFeatures()}
            />
          )}
          {createConfigMutation.error && (
            <ErrorAlert error={createConfigMutation.error} title="Configuration Error" />
          )}
          {executeRunMutation.error && (
            <ErrorAlert error={executeRunMutation.error} title="Execution Error" />
          )}
          {deleteConfigMutation.error && (
            <ErrorAlert
              error={deleteConfigMutation.error}
              title="Cannot Delete Configuration"
            />
          )}
          {savedBanner && (
            <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-semibold text-emerald-800">
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              <span>{savedBanner}</span>
            </div>
          )}

          {/* Active Preprocessing Run Monitor & Preview */}
          {activePreprocessingRunId && runStatus && (
            <Card className="space-y-6 border-brand-indigo/40">
              <TaskProgressBar
                status={runStatus.status}
                progress={runStatus.progress ?? (runStatus.status === "COMPLETED" ? 100 : null)}
                message={
                  runStatus.status === "COMPLETED"
                    ? `Preprocessing run ${runStatus.preprocessing_run_id} completed successfully.`
                    : runStatus.error_message || `Executing preprocessing run ${runStatus.preprocessing_run_id}...`
                }
              />

              {runStatus.status === "FAILED" && runStatus.error_message && (
                <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
                  <strong>Failure Reason:</strong> {runStatus.error_message}
                </div>
              )}

              <PreprocessedPreviewPanel run={runStatus} />
            </Card>
          )}

          {/* Main Grid: Left = Feature Selection + Pipeline Config, Right = Saved Configs */}
          <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
            {/* Left 2 Columns: Builder Form */}
            <form
              onSubmit={handleSubmit(handleSaveAndRun)}
              className="space-y-6 lg:col-span-2"
            >
              {/* Step 1: Feature Selection */}
              <Card>
                <div className="mb-4 flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
                  <div>
                    <h2 className="text-base font-bold text-brand-navy">
                      1. Feature Selection
                    </h2>
                    <p className="text-xs text-brand-indigo">
                      Exclude direct identifiers (e.g., ID, UUID) and ground-truth target labels.
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <span className="rounded-md bg-brand-canvas px-2.5 py-1 font-semibold text-brand-navy">
                      Selected: {featureStats.selected}/{featureStats.total}
                    </span>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={() => {
                        if (!features) return;
                        const nonIdTarget = features
                          .filter((f) => !f.is_identifier && !f.is_target)
                          .map((f) => f.name);
                        const nextSel =
                          nonIdTarget.length > 0
                            ? nonIdTarget
                            : features.map((f) => f.name);
                        const nextExcl = features
                          .map((f) => f.name)
                          .filter((n) => !nextSel.includes(n));
                        setValue("selected_features", nextSel, {
                          shouldValidate: true,
                        });
                        setValue("excluded_features", nextExcl);
                      }}
                    >
                      Select All Features
                    </Button>
                  </div>
                </div>

                {errors.selected_features && (
                  <p className="mb-3 text-xs font-medium text-rose-600">
                    {errors.selected_features.message}
                  </p>
                )}

                <div className="overflow-x-auto rounded-xl border border-brand-mist/50">
                  <table className="w-full border-collapse text-left text-xs">
                    <thead>
                      <tr className="border-b border-brand-mist/50 bg-brand-canvas/70 text-brand-navy">
                        <th className="w-12 px-4 py-2.5 font-semibold">Use</th>
                        <th className="px-4 py-2.5 font-semibold">Feature Name</th>
                        <th className="px-4 py-2.5 font-semibold">Detected Type</th>
                        <th className="px-4 py-2.5 font-semibold">Missing</th>
                        <th className="px-4 py-2.5 font-semibold">Unique</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-brand-mist/30 bg-white">
                      {isFeaturesLoading ? (
                        <tr>
                          <td colSpan={5} className="px-4 py-8 text-center text-brand-indigo">
                            Inspecting dataset columns...
                          </td>
                        </tr>
                      ) : !features || features.length === 0 ? (
                        <tr>
                          <td colSpan={5} className="px-4 py-8 text-center text-brand-indigo">
                            No features available for this dataset.
                          </td>
                        </tr>
                      ) : (
                        features.map((feat) => {
                          const checked = selectedFeatures.includes(feat.name);
                          const isTarget =
                            Boolean(feat.is_target) ||
                            dataset?.target_column?.toLowerCase() === feat.name.toLowerCase();
                          const isId = Boolean(feat.is_identifier);
                          return (
                            <tr
                              key={feat.name}
                              onClick={() => toggleFeature(feat.name)}
                              className={`cursor-pointer transition-colors ${
                                checked ? "bg-white hover:bg-brand-canvas/40" : "bg-slate-50/70 opacity-70"
                              }`}
                            >
                              <td className="px-4 py-2.5" onClick={(e) => e.stopPropagation()}>
                                <input
                                  type="checkbox"
                                  checked={checked}
                                  onChange={() => toggleFeature(feat.name)}
                                  className="h-4 w-4 rounded border-brand-mist text-brand-navy focus:ring-brand-indigo"
                                />
                              </td>
                              <td className="px-4 py-2.5 font-mono font-semibold text-brand-navy">
                                {feat.name}
                                {isTarget && (
                                  <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 font-sans text-[10px] font-semibold text-amber-800">
                                    TARGET
                                  </span>
                                )}
                                {isId && !isTarget && (
                                  <span className="ml-2 rounded bg-slate-200 px-1.5 py-0.5 font-sans text-[10px] font-semibold text-slate-700">
                                    ID
                                  </span>
                                )}
                              </td>
                              <td className="px-4 py-2.5">
                                <span
                                  className={`rounded-md px-2 py-0.5 text-[11px] font-medium ${
                                    feat.is_numeric
                                      ? "bg-brand-mist/25 text-brand-navy"
                                      : "bg-purple-50 text-purple-700"
                                  }`}
                                >
                                  {feat.data_type}
                                </span>
                              </td>
                              <td className="px-4 py-2.5 font-mono">
                                {feat.missing_count > 0 ? (
                                  <span className="font-semibold text-amber-600">
                                    {feat.missing_count}
                                  </span>
                                ) : (
                                  "0"
                                )}
                              </td>
                              <td className="px-4 py-2.5 font-mono text-brand-navy/80">
                                {feat.unique_count.toLocaleString()}
                              </td>
                            </tr>
                          );
                        })
                      )}
                    </tbody>
                  </table>
                </div>
              </Card>

              {/* Step 2: Transformation Pipeline */}
              <Card className="space-y-5">
                <div>
                  <h2 className="text-base font-bold text-brand-navy">
                    2. Transformation Pipeline
                  </h2>
                  <p className="text-xs text-brand-indigo">
                    Configure imputation, outlier treatment, categorical encoding, and scaling.
                  </p>
                </div>

                <div>
                  <label className="mb-1 block text-xs font-semibold text-brand-navy">
                    Configuration Name <span className="text-rose-500">*</span>
                  </label>
                  <input
                    type="text"
                    {...register("name")}
                    className="h-10 w-full rounded-lg border border-brand-mist bg-white px-3 text-sm text-brand-navy focus:border-brand-indigo focus:outline-none"
                  />
                  {errors.name && (
                    <p className="mt-1 text-xs text-rose-600">{errors.name.message}</p>
                  )}
                </div>

                {/* Missing Values */}
                <div className="grid grid-cols-1 gap-4 rounded-xl border border-brand-mist/45 bg-brand-canvas/40 p-4 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-brand-navy">
                      Numeric Missing Strategy
                    </label>
                    <select
                      {...register("numeric_missing")}
                      className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 text-xs text-brand-navy"
                    >
                      <option value="median">Median Imputation</option>
                      <option value="mean">Mean Imputation</option>
                      <option value="most_frequent">Most Frequent</option>
                      <option value="constant">Constant (0)</option>
                      <option value="drop">Drop Rows with Missing</option>
                    </select>
                  </div>

                  <div>
                    <label className="mb-1 block text-xs font-semibold text-brand-navy">
                      Categorical Missing Strategy
                    </label>
                    <select
                      {...register("categorical_missing")}
                      className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 text-xs text-brand-navy"
                    >
                      <option value="most_frequent">Most Frequent (Mode)</option>
                      <option value="constant">Constant ("UNKNOWN")</option>
                      <option value="drop">Drop Rows with Missing</option>
                    </select>
                  </div>
                </div>

                {/* Outlier Strategy */}
                <div className="grid grid-cols-1 gap-4 rounded-xl border border-brand-mist/45 bg-brand-canvas/40 p-4 sm:grid-cols-3">
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-brand-navy">
                      Outlier Handling
                    </label>
                    <select
                      {...register("outlier_method")}
                      className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 text-xs text-brand-navy"
                    >
                      <option value="NONE">None (Keep Raw)</option>
                      <option value="IQR">IQR (Interquartile Range)</option>
                    </select>
                  </div>

                  {outlierMethod !== "NONE" && (
                    <>
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-brand-navy">
                          {outlierMethod === "IQR" ? "IQR Multiplier" : "Z-Score Threshold"}
                        </label>
                        <input
                          type="number"
                          step="0.1"
                          {...register("outlier_threshold", { valueAsNumber: true })}
                          className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 text-xs font-mono text-brand-navy"
                        />
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-brand-navy">
                          Treatment Action
                        </label>
                        <select
                          {...register("outlier_action")}
                          className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 text-xs text-brand-navy"
                        >
                          <option value="clip">Clip / Winsorize Bounds</option>
                          <option value="remove">Remove Outlier Rows</option>
                        </select>
                      </div>
                    </>
                  )}
                </div>

                {/* Encoding & Scaling */}
                <div className="grid grid-cols-1 gap-4 rounded-xl border border-brand-mist/45 bg-brand-canvas/40 p-4 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-brand-navy">
                      Categorical Encoding
                    </label>
                    <select
                      {...register("encoding_method")}
                      className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 text-xs text-brand-navy"
                    >
                      <option value="ONE_HOT">One-Hot Encoding</option>
                    </select>
                  </div>

                  <div>
                    <label className="mb-1 block text-xs font-semibold text-brand-navy">
                      Feature Scaling / Normalization
                    </label>
                    <select
                      {...register("scaling_method")}
                      className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 text-xs text-brand-navy"
                    >
                      <option value="MIN_MAX">Min-Max Scaler</option>
                      <option value="NONE">None</option>
                    </select>
                  </div>

                  {scalingMethod === "MIN_MAX" && (
                    <div className="sm:col-span-2 grid grid-cols-2 gap-4 pt-1">
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-brand-navy">
                          Min-Max Lower Bound
                        </label>
                        <input
                          type="number"
                          step="0.1"
                          {...register("range_min", { valueAsNumber: true })}
                          className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs text-brand-navy"
                        />
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-brand-navy">
                          Min-Max Upper Bound
                        </label>
                        <input
                          type="number"
                          step="0.1"
                          {...register("range_max", { valueAsNumber: true })}
                          className="h-9 w-full rounded-lg border border-brand-mist bg-white px-3 font-mono text-xs text-brand-navy"
                        />
                        {errors.range_max && (
                          <p className="mt-1 text-xs text-rose-600">{errors.range_max.message}</p>
                        )}
                      </div>
                    </div>
                  )}
                </div>

                {/* Submit Actions */}
                <div className="flex flex-wrap items-center justify-end gap-3 border-t border-brand-mist/45 pt-4">
                  <Button
                    type="button"
                    variant="outline"
                    disabled={createConfigMutation.isPending}
                    onClick={handleSubmit(handleSaveOnly)}
                  >
                    <Save className="h-4 w-4" />
                    <span>Save Configuration</span>
                  </Button>
                  <Button
                    type="submit"
                    disabled={createConfigMutation.isPending || executeRunMutation.isPending}
                  >
                    <Play className="h-4 w-4" />
                    <span>
                      {createConfigMutation.isPending || executeRunMutation.isPending
                        ? "Starting Run..."
                        : "Save & Execute Preprocessing"}
                    </span>
                  </Button>
                </div>
              </Card>
            </form>

            {/* Right Column: Saved Preprocessing Configurations */}
            <div className="space-y-4">
              <Card>
                <h2 className="text-base font-bold text-brand-navy">
                  Saved Configurations
                </h2>
                <p className="mt-0.5 text-xs text-brand-indigo">
                  Reuse or execute persisted pipelines for reproducible experiments.
                </p>

                <div className="mt-4 space-y-3">
                  {!savedConfigs || savedConfigs.length === 0 ? (
                    <div className="rounded-xl border border-dashed border-brand-mist py-8 text-center text-xs text-brand-indigo">
                      No saved configurations for this dataset yet.
                    </div>
                  ) : (
                    savedConfigs.map((cfg) => {
                      const cfgId = cfg.preprocessing_config_id ?? cfg.id ?? "";
                      const isCurrent = selectedConfigId === cfgId;
                      return (
                        <div
                          key={cfgId}
                          className={`rounded-xl border p-3.5 transition-all ${
                            isCurrent
                              ? "border-brand-navy bg-brand-canvas/60"
                              : "border-brand-mist/60 bg-white hover:border-brand-indigo"
                          }`}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <div>
                              <p className="text-xs font-bold text-brand-navy">{cfg.name}</p>
                              <p className="font-mono text-[11px] text-brand-indigo">{cfgId}</p>
                            </div>
                            <button
                              type="button"
                              title="Delete configuration"
                              onClick={() => deleteConfigMutation.mutate(cfgId)}
                              className="rounded p-1 text-rose-500 hover:bg-rose-50"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </div>

                          <div className="mt-2.5 flex flex-wrap gap-1.5 text-[10px] font-medium text-brand-navy">
                            <span className="rounded bg-brand-canvas px-2 py-0.5">
                              {cfg.selected_features?.length ?? 0} features
                            </span>
                            <span className="rounded bg-brand-canvas px-2 py-0.5">
                              {cfg.scaling?.method ?? "MIN_MAX"}
                            </span>
                            <span className="rounded bg-brand-canvas px-2 py-0.5">
                              {cfg.categorical_encoding?.method ?? "ONE_HOT"}
                            </span>
                          </div>

                          <div className="mt-3 flex items-center gap-2">
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              className="flex-1"
                              onClick={() => applySavedConfigToForm(cfg)}
                            >
                              Load
                            </Button>
                            <Button
                              type="button"
                              size="sm"
                              className="flex-1"
                              disabled={executeRunMutation.isPending}
                              onClick={() => handleRunExistingConfig(cfgId)}
                            >
                              <Play className="h-3 w-3" />
                              <span>Run</span>
                            </Button>
                          </div>
                        </div>
                      );
                    })
                  )}
                </div>
              </Card>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
