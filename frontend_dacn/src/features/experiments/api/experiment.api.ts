import { http } from "@/lib/api/axios";
import { ENDPOINTS } from "@/lib/api/endpoints";
import { TaskStatus } from "@/types/common.types";
import {
  ConvergenceResponse,
  CreateExperimentPayload,
  Experiment,
  ExperimentExportResponse,
  ExperimentInitialization,
  ExperimentListParams,
  ExperimentLog,
  ExperimentProgress,
  ExperimentResult,
  FeatureWeightsResponse,
} from "../types/experiment.types";

export const experimentApi = {
  create: (payload: CreateExperimentPayload) =>
    http.post<
      { experiment_id: string; status: TaskStatus; created_at: string },
      CreateExperimentPayload
    >(ENDPOINTS.EXPERIMENTS.BASE, payload),

  list: (params?: ExperimentListParams) =>
    http.getPaginated<Experiment>(ENDPOINTS.EXPERIMENTS.BASE, { params }),

  getById: (experimentId: string) =>
    http.get<Experiment>(ENDPOINTS.EXPERIMENTS.DETAIL(experimentId)),

  getProgress: (experimentId: string) =>
    http.get<ExperimentProgress>(ENDPOINTS.EXPERIMENTS.PROGRESS(experimentId)),

  cancel: (experimentId: string) =>
    http.post<{ experiment_id: string; status: TaskStatus }>(
      ENDPOINTS.EXPERIMENTS.CANCEL(experimentId)
    ),

  getResults: (experimentId: string) =>
    http.get<ExperimentResult>(ENDPOINTS.EXPERIMENTS.RESULTS(experimentId)),

  getConvergence: (experimentId: string) =>
    http.get<ConvergenceResponse>(ENDPOINTS.EXPERIMENTS.CONVERGENCE(experimentId)),

  getFeatureWeights: (experimentId: string) =>
    http.get<FeatureWeightsResponse>(ENDPOINTS.EXPERIMENTS.FEATURE_WEIGHTS(experimentId)),

  getInitializations: (experimentId: string) =>
    http.get<ExperimentInitialization[]>(ENDPOINTS.EXPERIMENTS.INITIALIZATIONS(experimentId)),

  getLogs: (experimentId: string, params?: { page?: number; page_size?: number }) =>
    http.getPaginated<ExperimentLog>(ENDPOINTS.EXPERIMENTS.LOGS(experimentId), {
      params: { page: params?.page ?? 1, page_size: params?.page_size ?? 50 },
    }),

  exportArtifact: (
    experimentId: string,
    payload: { format: "CSV" | "JSON" | "csv" | "json"; include?: string[] }
  ) =>
    http.post<ExperimentExportResponse>(
      ENDPOINTS.EXPERIMENTS.EXPORTS(experimentId),
      payload
    ),
};
