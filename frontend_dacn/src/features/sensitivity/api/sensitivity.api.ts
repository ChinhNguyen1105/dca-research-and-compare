import { http } from "@/lib/api/axios";
import { ENDPOINTS } from "@/lib/api/endpoints";
import { TaskStatus } from "@/types/common.types";
import {
  CreateSensitivityPayload,
  SensitivityChartPayload,
  SensitivityListParams,
  SensitivityProgress,
  SensitivityResultsPayload,
  SensitivitySummary,
} from "../types/sensitivity.types";

export const sensitivityApi = {
  list: (params?: SensitivityListParams) =>
    http.getPaginated<SensitivitySummary>(ENDPOINTS.SENSITIVITY.BASE, { params }),

  getById: (analysisId: string) =>
    http.get<SensitivitySummary>(ENDPOINTS.SENSITIVITY.DETAIL(analysisId)),

  create: (payload: CreateSensitivityPayload) =>
    http.post<{ analysis_id: string; status: TaskStatus }, CreateSensitivityPayload>(
      ENDPOINTS.SENSITIVITY.BASE,
      payload
    ),

  getProgress: (analysisId: string) =>
    http.get<SensitivityProgress>(ENDPOINTS.SENSITIVITY.PROGRESS(analysisId)),

  cancel: (analysisId: string) =>
    http.post<{ analysis_id: string; status: TaskStatus }>(
      ENDPOINTS.SENSITIVITY.CANCEL(analysisId)
    ),

  getResults: (analysisId: string) =>
    http.get<SensitivityResultsPayload>(ENDPOINTS.SENSITIVITY.RESULTS(analysisId)),

  getChart: (analysisId: string, params: { metric: string; group_by?: string }) =>
    http.get<SensitivityChartPayload>(ENDPOINTS.SENSITIVITY.CHART(analysisId), {
      params,
    }),
};