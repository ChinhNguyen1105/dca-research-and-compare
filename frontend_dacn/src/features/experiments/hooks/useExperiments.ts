import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/api/queryKeys";
import { useTaskPolling } from "@/hooks/useTaskPolling";
import { experimentApi } from "../api/experiment.api";
import {
  CreateExperimentPayload,
  ExperimentListParams,
  ExperimentProgress,
} from "../types/experiment.types";

export function useExperimentList(params?: ExperimentListParams) {
  return useQuery({
    queryKey: queryKeys.experiments.list(params as Record<string, unknown>),
    queryFn: () => experimentApi.list(params),
  });
}

export function useExperimentDetail(experimentId: string | null) {
  return useQuery({
    queryKey: queryKeys.experiments.detail(experimentId ?? ""),
    queryFn: () => experimentApi.getById(experimentId!),
    enabled: Boolean(experimentId),
  });
}

export function useCreateExperiment() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateExperimentPayload) => experimentApi.create(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.experiments.all });
    },
  });
}

export function useCancelExperiment(experimentId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => experimentApi.cancel(experimentId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.experiments.progress(experimentId) });
      queryClient.invalidateQueries({ queryKey: queryKeys.experiments.all });
    },
  });
}

export function useExperimentProgressPolling(
  experimentId: string | null,
  onComplete?: (progress: ExperimentProgress) => void
) {
  const queryClient = useQueryClient();
  return useTaskPolling<ExperimentProgress>({
    queryKey: queryKeys.experiments.progress(experimentId ?? ""),
    fetcher: () => experimentApi.getProgress(experimentId!),
    enabled: Boolean(experimentId),
    intervalMs: 1500,
    onComplete: (data) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.experiments.all });
      if (experimentId) {
        queryClient.invalidateQueries({ queryKey: queryKeys.experiments.results(experimentId) });
        queryClient.invalidateQueries({ queryKey: queryKeys.experiments.convergence(experimentId) });
        queryClient.invalidateQueries({ queryKey: queryKeys.experiments.featureWeights(experimentId) });
      }
      onComplete?.(data);
    },
  });
}

export function useExperimentResults(experimentId: string | null, enabled = true) {
  return useQuery({
    queryKey: queryKeys.experiments.results(experimentId ?? ""),
    queryFn: () => experimentApi.getResults(experimentId!),
    enabled: Boolean(experimentId) && enabled,
  });
}

export function useExperimentConvergence(experimentId: string | null, enabled = true) {
  return useQuery({
    queryKey: queryKeys.experiments.convergence(experimentId ?? ""),
    queryFn: () => experimentApi.getConvergence(experimentId!),
    enabled: Boolean(experimentId) && enabled,
  });
}

export function useExperimentFeatureWeights(experimentId: string | null, enabled = true) {
  return useQuery({
    queryKey: queryKeys.experiments.featureWeights(experimentId ?? ""),
    queryFn: () => experimentApi.getFeatureWeights(experimentId!),
    enabled: Boolean(experimentId) && enabled,
  });
}

export function useExperimentInitializations(experimentId: string | null, enabled = true) {
  return useQuery({
    queryKey: queryKeys.experiments.initializations(experimentId ?? ""),
    queryFn: () => experimentApi.getInitializations(experimentId!),
    enabled: Boolean(experimentId) && enabled,
  });
}

export function useExperimentLogs(
  experimentId: string | null,
  params?: { level?: string; page?: number; page_size?: number },
  enabled = true
) {
  return useQuery({
    queryKey: queryKeys.experiments.logs(experimentId ?? "", params as Record<string, unknown>),
    queryFn: () => experimentApi.getLogs(experimentId!, params),
    enabled: Boolean(experimentId) && enabled,
  });
}

export function useExportExperiment(experimentId: string) {
  return useMutation({
    mutationFn: (payload: { format: "CSV" | "JSON" | "csv" | "json"; include?: string[] }) =>
      experimentApi.exportArtifact(experimentId, payload),
  });
}
