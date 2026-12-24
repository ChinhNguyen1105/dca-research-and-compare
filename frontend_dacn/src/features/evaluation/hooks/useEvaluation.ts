import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/api/queryKeys";
import { evaluationApi } from "../api/evaluation.api";
import {
  CompareExperimentsPayload,
  RunEvaluationPayload,
} from "../types/evaluation.types";

function isNotFoundError(err: unknown): boolean {
  const status =
    (err as { statusCode?: number; status?: number; response?: { status?: number } })?.statusCode ??
    (err as { status?: number })?.status ??
    (err as { response?: { status?: number } })?.response?.status;
  return (
    status === 404 ||
    (err instanceof Error && err.message.toLowerCase().includes("not found"))
  );
}

export function useExperimentEvaluations(experimentId: string | null) {
  return useQuery({
    queryKey: queryKeys.evaluation.metrics(experimentId ?? ""),
    queryFn: async () => {
      try {
        const res = await evaluationApi.getEvaluations(experimentId!);
        if (Array.isArray(res)) {
          return res.length > 0 ? res[res.length - 1] : null;
        }
        return res;
      } catch (err: unknown) {
        if (isNotFoundError(err)) return null;
        throw err;
      }
    },
    enabled: Boolean(experimentId),
    retry: false,
  });
}

export function useRunEvaluation(experimentId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload?: RunEvaluationPayload) =>
      evaluationApi.runEvaluation(experimentId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: queryKeys.evaluation.metrics(experimentId),
      });
    },
  });
}

export function useCompareExperiments() {
  return useMutation({
    mutationFn: (payload: CompareExperimentsPayload) =>
      evaluationApi.compareExperiments(payload),
  });
}
