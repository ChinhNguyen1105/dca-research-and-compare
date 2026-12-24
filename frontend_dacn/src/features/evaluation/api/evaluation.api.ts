import { http } from "@/lib/api/axios";
import { ENDPOINTS } from "@/lib/api/endpoints";
import {
  CompareExperimentsPayload,
  CompareExperimentsResponse,
  EvaluationMetricsPayload,
  RunEvaluationPayload,
} from "../types/evaluation.types";

export const evaluationApi = {
  runEvaluation: (experimentId: string, payload?: RunEvaluationPayload) =>
    http.post<EvaluationMetricsPayload, RunEvaluationPayload>(
      ENDPOINTS.EXPERIMENTS.EVALUATIONS(experimentId),
      payload ?? {
        metrics: [
          "SILHOUETTE",
          "DAVIES_BOULDIN",
          "ARI",
          "ACCURACY",
          "PRECISION",
          "RECALL",
          "F1",
          "MSSC",
          "NOISE_POINTS",
        ],
        sample_size: 2000,
        random_state: 42,
      }
    ),

  getEvaluations: (experimentId: string) =>
    http.get<EvaluationMetricsPayload | EvaluationMetricsPayload[]>(
      ENDPOINTS.EXPERIMENTS.EVALUATIONS(experimentId)
    ),

  compareExperiments: (payload: CompareExperimentsPayload) =>
    http.post<CompareExperimentsResponse, CompareExperimentsPayload>(
      ENDPOINTS.EXPERIMENTS.COMPARE,
      payload
    ),
};
