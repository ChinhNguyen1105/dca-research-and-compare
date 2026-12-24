import { http } from "@/lib/api/axios";
import { ENDPOINTS } from "@/lib/api/endpoints";
import { TaskStatus } from "@/types/common.types";
import {
  BenchmarkSuitePayload,
  BenchmarkSuiteResponse,
  ComparisonListParams,
  ComparisonProgress,
  ComparisonResults,
  ComparisonSummary,
  CreateComparisonPayload,
  SupportedAlgorithm,
} from "../types/comparison.types";

export const comparisonApi = {
  getSupportedAlgorithms: () =>
    http.get<SupportedAlgorithm[]>(ENDPOINTS.COMPARISON.SUPPORTED_ALGORITHMS),

  runBenchmarkSuite: (payload: BenchmarkSuitePayload) =>
    http.post<BenchmarkSuiteResponse, BenchmarkSuitePayload>(
      ENDPOINTS.COMPARISON.BENCHMARK_SUITE,
      payload
    ),

  list: (params?: ComparisonListParams) =>
    http.getPaginated<ComparisonSummary>(ENDPOINTS.COMPARISON.BASE, { params }),

  getById: (comparisonId: string) =>
    http.get<ComparisonSummary>(ENDPOINTS.COMPARISON.DETAIL(comparisonId)),

  create: (payload: CreateComparisonPayload) =>
    http.post<{ comparison_id: string; status: TaskStatus }, CreateComparisonPayload>(
      ENDPOINTS.COMPARISON.BASE,
      payload
    ),

  getProgress: (comparisonId: string) =>
    http.get<ComparisonProgress>(ENDPOINTS.COMPARISON.PROGRESS(comparisonId)),

  getResults: (comparisonId: string) =>
    http.get<ComparisonResults>(ENDPOINTS.COMPARISON.RESULTS(comparisonId)),

  cancel: (comparisonId: string) =>
    http.post<{ comparison_id: string; status: TaskStatus }>(
      ENDPOINTS.COMPARISON.CANCEL(comparisonId)
    ),
};
