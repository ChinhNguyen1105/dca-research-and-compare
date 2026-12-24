import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/api/queryKeys";
import { sensitivityApi } from "../api/sensitivity.api";
import {
  CreateSensitivityPayload,
  SensitivityListParams,
} from "../types/sensitivity.types";

function is404(err: unknown): boolean {
  const status =
    (err as { statusCode?: number; status?: number; response?: { status?: number } })?.statusCode ??
    (err as { status?: number })?.status ??
    (err as { response?: { status?: number } })?.response?.status;
  return (
    status === 404 ||
    (err instanceof Error && err.message.toLowerCase().includes("not found"))
  );
}

export function useSensitivityList(params?: SensitivityListParams) {
  return useQuery({
    queryKey: queryKeys.sensitivity.list(params as Record<string, unknown>),
    queryFn: async () => {
      try {
        return await sensitivityApi.list(params);
      } catch (err) {
        if (is404(err)) {
          return {
            success: true as const,
            data: [],
            pagination: { page: 1, page_size: 15, total_items: 0, total_pages: 1 },
          };
        }
        throw err;
      }
    },
    retry: false,
  });
}

export function useCreateSensitivity() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateSensitivityPayload) =>
      sensitivityApi.create(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.sensitivity.all });
    },
  });
}

export function useCancelSensitivity() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (analysisId: string) => sensitivityApi.cancel(analysisId),
    onSuccess: (_, analysisId) => {
      queryClient.invalidateQueries({
        queryKey: queryKeys.sensitivity.progress(analysisId),
      });
      queryClient.invalidateQueries({ queryKey: queryKeys.sensitivity.all });
    },
  });
}

export function useSensitivityResults(analysisId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.sensitivity.results(analysisId),
    queryFn: () => sensitivityApi.getResults(analysisId),
    enabled: Boolean(analysisId) && enabled,
  });
}

export function useSensitivityChart(
  analysisId: string,
  metric: string,
  enabled = true
) {
  return useQuery({
    queryKey: queryKeys.sensitivity.chart(analysisId, metric),
    queryFn: async () => {
      try {
        return await sensitivityApi.getChart(analysisId, { metric });
      } catch (err) {
        if (is404(err)) return null;
        throw err;
      }
    },
    enabled: Boolean(analysisId) && Boolean(metric) && enabled,
    retry: false,
  });
}