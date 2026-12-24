import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/api/queryKeys";
import { comparisonApi } from "../api/comparison.api";
import {
  BenchmarkSuitePayload,
  ComparisonListParams,
  CreateComparisonPayload,
  SupportedAlgorithm,
} from "../types/comparison.types";

const DEFAULT_SUPPORTED_ALGORITHMS: SupportedAlgorithm[] = [
  {
    algorithm_code: "IP_DCA",
    name: "IP-DCA",
    supported: true,
    default_parameters: { t: 10.0, max_iter: 1000, tol: 1e-6, n_init: 10, random_state: 42 },
  },
  {
    algorithm_code: "KMEANS",
    name: "K-Means",
    supported: true,
    default_parameters: { max_iter: 300, n_init: 10, random_state: 42 },
  },
  {
    algorithm_code: "MW_KMEANS",
    name: "MW-K-Means",
    supported: true,
    default_parameters: { beta: 0.05, theta: 0.5, max_iter: 300, tol: 1e-5, remove_noise: false, n_init: 10, random_state: 42 },
  },
  {
    algorithm_code: "GK_RDCA",
    name: "GK-RDCA",
    supported: true,
    default_parameters: { sigma: 1.0, rho: null, tau: 0.1, max_iter: 300, tol: 1e-5, n_init: 10, random_state: 42 },
  },
];

export function useSupportedAlgorithms() {
  return useQuery({
    queryKey: queryKeys.comparison.supported(),
    queryFn: async () => {
      try {
        const res = await comparisonApi.getSupportedAlgorithms();
        return Array.isArray(res) && res.length > 0 ? res : DEFAULT_SUPPORTED_ALGORITHMS;
      } catch {
        return DEFAULT_SUPPORTED_ALGORITHMS;
      }
    },
    retry: false,
  });
}

export function useRunBenchmarkSuite() {
  return useMutation({
    mutationFn: (payload: BenchmarkSuitePayload) => comparisonApi.runBenchmarkSuite(payload),
  });
}

export function useComparisonList(params?: ComparisonListParams) {
  return useQuery({
    queryKey: queryKeys.comparison.list(params as Record<string, unknown>),
    queryFn: () => comparisonApi.list(params),
    retry: false,
  });
}

export function useCreateComparison() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateComparisonPayload) => comparisonApi.create(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.comparison.all });
    },
  });
}

export function useCancelComparison() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (comparisonId: string) => comparisonApi.cancel(comparisonId),
    onSuccess: (_, comparisonId) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.comparison.progress(comparisonId) });
      queryClient.invalidateQueries({ queryKey: queryKeys.comparison.all });
    },
  });
}

export function useComparisonResults(comparisonId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.comparison.results(comparisonId),
    queryFn: () => comparisonApi.getResults(comparisonId),
    enabled: Boolean(comparisonId) && enabled,
  });
}
