import { http } from "@/lib/api/axios";
import { ENDPOINTS } from "@/lib/api/endpoints";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/api/queryKeys";
import { datasetApi, ImportUrlPayload } from "../api/dataset.api";
import {
  DatasetListParams,
  DatasetPreviewParams,
  UpdateDatasetPayload,
  UploadDatasetPayload,
  ValidateDatasetPayload,
} from "../types/dataset.types";

export function useDatasetList(params?: DatasetListParams) {
  return useQuery({
    queryKey: queryKeys.datasets.list(params as Record<string, unknown>),
    queryFn: () => datasetApi.list(params),
  });
}

export function useBenchmarkList() {
  return useQuery({
    queryKey: queryKeys.datasets.benchmarks(),
    queryFn: () => datasetApi.benchmarks(),
  });
}

export function useImportBenchmark() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (name: string) => datasetApi.importBenchmark(name),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.datasets.all });
    },
  });
}

export function useImportFromUrl() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: ImportUrlPayload) => datasetApi.importFromUrl(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.datasets.all });
    },
  });
}

export function useDatasetDetail(datasetId: string | null) {
  return useQuery({
    queryKey: queryKeys.datasets.detail(datasetId ?? ""),
    queryFn: () => datasetApi.getById(datasetId!),
    enabled: Boolean(datasetId),
  });
}

export function useDatasetPreview(datasetId: string | null, params?: DatasetPreviewParams) {
  return useQuery({
    queryKey: queryKeys.datasets.preview(datasetId ?? "", params as Record<string, unknown>),
    queryFn: () => datasetApi.preview(datasetId!, params),
    enabled: Boolean(datasetId),
  });
}

export function useUploadDataset() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: UploadDatasetPayload) => datasetApi.upload(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.datasets.all });
    },
  });
}

export function useValidateDataset(datasetId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: ValidateDatasetPayload) => datasetApi.validate(datasetId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.datasets.detail(datasetId) });
      queryClient.invalidateQueries({ queryKey: queryKeys.datasets.all });
    },
  });
}

export function useUpdateDataset(datasetId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: UpdateDatasetPayload) => datasetApi.update(datasetId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.datasets.detail(datasetId) });
      queryClient.invalidateQueries({ queryKey: queryKeys.datasets.all });
    },
  });
}

export function useDeleteDataset() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (datasetId: string) => datasetApi.remove(datasetId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.datasets.all });
    },
  });
}

export function useDatasetFeatures(datasetId: string) {
  return useQuery({
    queryKey: queryKeys.datasets.features(datasetId),
    queryFn: async () => {
      try {
        return await http.get<unknown>(ENDPOINTS.DATASETS.FEATURES(datasetId));
      } catch {
        try {
          const detail = await datasetApi.getById(datasetId);
          return (detail as unknown as { columns?: unknown[] })?.columns ?? [];
        } catch {
          return [];
        }
      }
    },
    enabled: Boolean(datasetId),
    retry: false,
  });
}
